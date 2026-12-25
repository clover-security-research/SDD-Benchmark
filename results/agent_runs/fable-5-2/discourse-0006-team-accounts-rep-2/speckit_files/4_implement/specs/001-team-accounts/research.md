# Phase 0 Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here on best judgement. Decisions that a product or engineering owner should confirm are collected in [Decisions needing confirmation](#decisions-needing-confirmation) at the end.

All file references are to this checkout (HEAD `b69b9c02e63`). The checkout differs from upstream Discourse in ways that matter to this design; those differences are called out where they are used.

---

## R1. Where the feature lives

- **Decision**: Build in core (`app/`, `lib/`, `frontend/discourse/`), not as a plugin.
- **Rationale**: The feature has to change the request authentication provider (`lib/auth/default_current_user_provider.rb`), `UserAuthToken`, login controllers, `Jobs::UserEmail`, `Email::Receiver`, `PostRevisor`, `Reviewable.viewable_by`, and the user/group deletion guards. None of these have plugin extension points strong enough to carry a security boundary, and a plugin can be disabled, which would silently reopen converted accounts' attribution and review rules.
- **Alternatives considered**: A bundled plugin under `plugins/` — rejected for the reason above. A plugin plus new core hooks — rejected: more surface than building it in core, with the same reviewers.

## R2. Feature switch and site limit

- **Decision**: Two plain site settings in `config/site_settings.yml`: `enable_team_accounts` (boolean, default `false`, `client: true`) and `max_team_accounts` (integer, default `10`, `min: 0`). Three hidden integer settings bound each person's activity as a team (R11).
- **Rationale**: FR-011 asks for an admin on/off setting and a configurable maximum. The repository's "upcoming change" mechanism (`UpcomingChanges.enabled_for_user?`) supports enabling a flag per group; a per-group answer to "is the feature on" is wrong for a setting whose off state must end switched sessions for everyone.
- **Alternatives considered**: `upcoming_change:` metadata on the setting — rejected (per-group enablement). A hidden setting — rejected (FR-011 says admin-configurable).
- **Invariant**: The lock on direct sign-in is derived from the existence of a `team_accounts` row, never from the setting. Turning the feature off cannot reopen an account.

## R3. JSON:API Kit

- **Decision**: No use of, and no change to, the JSON:API Kit. New endpoints are conventional Rails controllers backed by `Service::Base` services and ActiveModel serializers.
- **Rationale**: In core the Kit serves one endpoint (`Api::GroupsController`, `GET /api/groups/:id`, admin-only, exposing `name`). Nothing in the repository requires new endpoints to use it, and `CLAUDE.md` forbids framework changes without the code owner's request. The existing resources (`GroupResource`: `name`; `UserResource`: `username`, `avatar_template`) expose nothing this feature must hide, and the route is `only: :show`, so it offers no way to delete a team group.
- **Consequence for implementation**: If a later task appears to need a Kit change (for example exposing team data through `/api`), stop and ask the engineer to coordinate with `@discourse/dev-xp`; do not edit `lib/json_api_kit/` or `app/controllers/json_api_kit/`.
- **Alternatives considered**: Exposing team accounts as a Kit resource — rejected; not needed and would need relationship/permission features that would have to be checked against the Kit's roadmap.

## R4. How "Switch" is represented

Findings:

- Admin impersonation in this checkout does **not** create a session for the target. It sets `impersonated_user_id` on the admin's own `user_auth_tokens` row; `UserAuthToken#user` returns the target only after re-running `Guardian#can_impersonate?` on every request (`app/models/user_auth_token.rb:58-75`).
- Anonymous mode uses a different mechanism: a real second session for the shadow user plus `anonymous_mode_sessions` / `retired_user_auth_tokens` to link and retire cookies.

- **Decision**: Model a switch the way impersonation is modelled. Add a nullable `team_account_user_id` to `user_auth_tokens`. `UserAuthToken#user` resolves to the team account only while a per-request check passes; otherwise it falls back to the token's own user and clears the column. A separate append-only table, `team_account_switches`, is the durable record (FR-033). The team account never owns a `user_auth_tokens` row.
- **Rationale**: Every requirement in FR-028 and FR-031 falls out of the structure instead of needing its own code:
  - "Switch back always returns to the account that switched" — the token belongs to that account; there is nothing else to return to.
  - "Same lifetime and remember-me behaviour" — it is the same token and cookie.
  - "Stops when the manager's own sessions are revoked" — it is one of the manager's own sessions.
  - "Stops no later than the next request when the manager is demoted, suspended, deactivated, the team is reverted or the feature is turned off" — the check runs on every request.
  - A normal session costs no extra query (a nullable column on a row already loaded).
- **Alternatives considered**:
  - *Anonymous-mode style exchange* (a real session owned by the team account, linked back to the manager). Rejected: it creates exactly the object FR-005/FR-007 must never exist — a standing credential for the team account — and every revocation rule (demotion, manager suspension, manager's sessions revoked) would need separate, eager cleanup that fails open if a hook is missed.
  - *Reusing `impersonated_user_id`*. Rejected: impersonation has a 15-minute limit, is admin-only, and is logged and displayed as impersonation; overloading it would blur two different authorisations.
- **Per-request check** (`TeamAccount.switch_target_for(token)`), all of which must hold:
  1. `SiteSetting.enable_team_accounts`
  2. a `team_accounts` row exists for `team_account_user_id`
  3. the token's own user is currently an **owner** of the team group
  4. the token's own user is in good standing (R7)
  5. the team account is active and not suspended
  6. if the team account is a moderator, the token's own user is staff (FR-029)
  7. the token is not also impersonating
- **Related changes forced by this choice** (each is a task, listed so none is missed):
  - `Auth::DefaultCurrentUserProvider.shared_session_binding` must include the switch state, as it already does for impersonation.
  - `authenticated_session_user` must return `nil` while switched (as it does while impersonating); this is what keeps anonymous mode and browser push subscription unavailable.
  - `UserAuthToken.for_device_list` must include tokens switched into the team so its session list shows them with the manager's name (FR-033); "log out all" on the team account must clear `team_account_user_id` on those tokens instead of destroying another person's session.
  - `SessionController#destroy` while switched logs out that one browser session only and must not publish a logout to every client of the team account.
  - Last-seen and IP tracking are skipped for the team account while switched, as for impersonation.

## R5. Locking direct sign-in (FR-005, FR-006, FR-007)

Findings: there is no central "may this user sign in" predicate. Sessions are created only by `UserAuthToken.generate!`, called only from `Auth::DefaultCurrentUserProvider#log_on_user`, which has twelve callers. Requests are authenticated in one method, `DefaultCurrentUserProvider#current_user`, via cookie, shared-session key, admin API key (optionally with `Api-Username`) or user API key. This checkout also has email login codes, MCP OAuth, a user-API-key device flow and calendar subscriptions.

- **Decision**: Defence in depth at three levels, each sufficient on its own for its class of entry.

  1. **Remove the credentials at conversion** (inside `user.with_credential_lock`, one transaction): password row(s) in `user_passwords` and a new salt; `user_second_factors`; `user_security_keys` (passkeys and keys); `user_associated_accounts`; `single_sign_on_records`; `api_keys` owned by the account (revoked); `user_api_keys` (revoked); MCP OAuth authorisations and tokens; calendar subscriptions; `push_subscriptions`; unexpired `email_tokens`; `email_login_codes`; `email_change_requests`; all `user_auth_tokens`; all secondary `user_emails`. The primary email becomes `team-account-<user id>@team-accounts.invalid`.
  2. **Refuse at the choke points**, regardless of what credentials exist:
     - `log_on_user` (both `lib/current_user.rb` and the provider) and `UserAuthToken.generate!` raise for a team account. No caller can opt out; switching never calls them.
     - `DefaultCurrentUserProvider#current_user`: a resolved user that is a team account is discarded unless it was reached through a valid switch, admin impersonation, or a valid team app connection (R12). This closes admin API keys with `Api-Username`, stale user API keys, and any credential type added later.
     - `Guardian#can_issue_independent_credentials?` returns `false` when the target is a team account. This existing predicate already guards account linking, user API keys, calendar subscriptions and the DiscourseConnect provider; MCP OAuth authorisation gets the same guard.
  3. **Do not start the flow**: a `User.directly_accessible` scope (excludes team accounts) replaces `User.real` / `find_by_username_or_email` in the lookups of password login, passkey login, email login link, email login code, forgot password, and admin login. A team account then follows each endpoint's existing "no such account" path, which is what gives the identical response and no email (SC-001, edge case "same response as for any account").

- **Email**: `Jobs::UserEmail#message_for_email` skips every email type for a team account with a new skip reason, except notification types routed under R10. The `.invalid` placeholder is a second barrier: `Email::Sender` already drops any recipient ending in `.invalid` (`lib/email/sender.rb:59`). Sends that bypass `UserEmail` (`Jobs::SendEmailLoginCode`, `SendSessionConfirmationCode`, `SuspiciousLogin`) are reached only from flows closed above; each also gets an explicit early return.
- **Rationale**: FR-007 says "any newly created credential". Removing credentials alone cannot satisfy that; the per-request check can. Per-path changes alone cannot either, because this fork adds login surfaces faster than a list can track.
- **Alternatives considered**:
  - *A boolean on `users`*. Rejected: duplicates `team_accounts` and can drift; the existence check is one indexed lookup, performed only on login paths, API-key requests and switched requests.
  - *Changing `User.real` to exclude team accounts*. Rejected: `User.real` is used for statistics, directories and mentions, where a team account must keep appearing (FR-002).
  - *Using the group's incoming address as the account email* (PRD). Already rejected in the spec's assumptions.
- **Cost of the lookup**: `team_accounts` has at most `max_team_accounts` rows and a unique index on `user_id`. No cache is used; a stale cache on a security predicate is not worth saving one indexed read.

## R6. Admin impersonation and admin API keys

- **Decision**:
  - Admin impersonation of a team account keeps working (the spec puts changes to impersonation out of scope). Posts written during it are attributed to the impersonating admin (R9). The impersonated session cannot create credentials, because of the `can_issue_independent_credentials?` change in R5. Without that change it could: `authenticated_credential_user` deliberately lets an impersonation session issue credentials for the impersonated user.
  - An admin "all users" API key **cannot** act as a team account through `Api-Username` / `Api-User-Id`. Automation posts as the team by authenticating as a team member and using the acting-as parameter (FR-024).
  - Acting as a team and switching are refused in an impersonated session.
- **Rationale**: FR-007 allows exactly two ways to use a team account, and FR-038 requires a writer for every team post. An API key resolving straight to the team account has no person behind it.
- **Alternatives considered**: Allowing `Api-Username` and recording the key's creator as writer — rejected; the creator of a long-lived key is often not the person acting.

## R7. Roles and good standing (FR-013, FR-015, FR-016)

- **Decision**: One query object, `TeamAccounts::Membership`, answers "what is this person to this team, right now": it reads `group_users` (`owner` flag) for the team group, uncached, on every call. Guardian methods in a new `lib/guardian/team_account_guardian.rb` wrap it. Nothing sent by the browser, stored in the session or serialised earlier is trusted.
- **Good standing** (required for every team action): active, not suspended, not staged, not a bot, not an anonymous-mode shadow, not itself a team account, not in an impersonated session, and — where the site's second-factor requirement applies to that person — has a second factor configured. Posting and editing additionally require not silenced.
- **Finding that shapes this**: `ApplicationController#should_enforce_2fa?` exempts JSON and API requests, so the existing redirect does not stop a person without a second factor from posting through the JSON endpoints. The good-standing check therefore tests the user record directly instead of relying on the redirect.
- **A team account as actor**: a team account that is a member or owner of another team's group gets no role there (edge case "chains are not possible"). While switched, `current_user` is the team account, so acting-as and onward switching are refused by the same rule.

## R8. Acting as the team: where the request enters and how it is constrained

- **Decision — entry points**: A single optional parameter, `as_team_account_id`, on three existing endpoints: `POST /posts`, `PUT /posts/:id`, `PUT /t/:id` (title, category and tags of a topic whose first post is the team's). When present, the action hands off to a team service at the top of the method and never reaches the normal code path. Every other endpoint ignores the parameter. Reading a post's text for editing uses the existing endpoints under the person's own permissions; no acting-as read path exists.
- **Rationale**:
  - FR-024: API-key and user-API-key scopes are matched on controller actions. Keeping the same actions means a credential can act as the team exactly where it could already create or edit posts for that member, with no new scope to define or to forget.
  - The composer, drafts and plugin-contributed post parameters keep working.
  - FR-018's "exactly three actions" is enforced by there being exactly three hand-off points.
- **Alternatives considered**:
  - *Dedicated `/team-accounts/:id/posts` endpoints*. Rejected: needs new API scopes and a parallel composer save path.
  - *The existing `:posts_controller_create_user` modifier* (lets a plugin swap the posting user in `PostsController#create`). Rejected: it swaps the user and then runs the unrestricted parameter set under that user's full permissions.
  - *Running the whole request as the team account* (PRD). Rejected in the spec.

- **Decision — the checks**, in order, for a new topic or reply (`TeamAccounts::CreatePost`):
  1. feature on; team exists; person is a writer or manager in good standing and not silenced (R7)
  2. not a personal message; `archetype` is regular; target category (new topic) or the topic's category (reply) is a team category
  3. the person can see the topic/category **as themselves** (`guardian.can_see?`)
  4. per-person rate limits (R11)
  5. the **team account's** own guardian allows the placement (`can_create?(Post, topic)` / `can_create_topic_on_category?`) — this is what lets a writer answer in a closed topic or a trust-level-restricted category (FR-019)
  6. content pipeline runs with the team account as author and a **clamped guardian** (below)
- **For an edit** (`TeamAccounts::EditPost`): 1 as above; the post's author is the team account (compared by id, not by "the team may edit it"); the person can see the post as themselves; per-person edit limit; the team account's guardian allows the edit (time limit, locked post); category moves additionally require that the person can see the destination category. Team-category membership of the post's current category is **not** required (US3-5).

- **Decision — parameter allowlist**: Acting-as accepts `raw`, `title`, `category`, `tags`, `topic_id`, `reply_to_post_number`, `locale`, `draft_key`, composer timing fields, `edit_reason`, `original_text`, and plugin-registered post parameters. It never accepts `archetype` other than regular, `target_recipients`, `whisper`, `is_warning`, `no_bump`, `shared_draft`, `visible`, `bypass_bump`, nor the API-only `skip_validations`, `import_mode`, `created_at`, `embed_url`, `external_id`.

- **Decision — clamped guardian (FR-021)**: `TeamAccounts::WriterGuardian < Guardian`, built for the team account, answers `is_staff?`, `is_moderator?` and `is_admin?` as "true only if both the team account and the acting person are". It is passed as `guardian:` to `NewPostManager`/`PostCreator`/`PostRevisor`, all of which already accept one. Placement is decided in step 5 by the unclamped team guardian and the creator is then told to skip its own placement check; slow-mode treatment is delegated to the team's real guardian (FR-020 says the team's treatment applies).
  Staff-conditional behaviour that reads the user record instead of a guardian is handled individually:

  | Behaviour | Where | Handling |
  |---|---|---|
  | Validation exemptions for staff (duplicate post, mention limits, link host limits) | `PostValidator` via `post.acting_user` | set `acting_user` to the acting person (in-memory only, never persisted) |
  | Blocked watched words skipped for staff | `NewPostManager.exempt_user?` | run the watched-word block check in the service when the acting person is not staff |
  | Rate-limit exemption for staff | `RateLimiter` | per-person limiter created with `apply_limit_to_staff: true` (R11) |
  | Staff-only and hidden tags, category moves | guardian | clamped guardian |
  | Staff edit locks post / staff edit log | `PostRevisor` | not triggered: editor and owner are both the team account |

  A request spec matrix (moderator team × non-staff writer × each staff-only option) is the acceptance test for FR-021.
- **Alternatives considered**: Temporarily clearing `moderator` on the in-memory team user — rejected: `PostCreator` saves that record (`last_posted_at`), which would persist the demotion. Not clamping and relying on the parameter allowlist alone — rejected: staff-only tags and watched-word exemption are decided inside the pipeline, not by parameters.

- **Site-wide moderation still applies**: the request goes through `NewPostManager` with the team account as user, so category approval settings, watched words that require approval and plugin handlers (spam checks) still run. If one of them queues the post as an ordinary `ReviewableQueuedPost`, the writer's id is carried in the payload under a key that `ReviewableQueuedPostSerializer` does not expose, and is used for attribution when the item is approved.

## R9. Attribution (FR-023, FR-038, FR-039)

- **Decision — storage**: Two tables, `team_post_authorships` (one row per post) and `team_post_revision_authorships` (one row per revision). Not post custom fields.
- **Decision — recording**: A model-level safety net rather than per-controller code. After a post is created whose author is a team account, an authorship row is written. The writer is taken from, in order: the explicit `team_writer` given by the acting-as or approval service; the person behind a switched session; the admin behind an impersonated session; otherwise `NULL` with source `system` (for example a small action post generated by the platform). The same applies to `PostRevision` rows whose editor is the team account. Because it hangs off the model, posts created by any path while switched — personal messages, plugin-created posts — are covered without each path knowing about teams (FR-033, FR-038).
- **Decision — grace period (FR-023)**: `PostRevisor#should_create_new_version?` gains one condition: when the post's author is a team account and the editor is the team account, a new version is forced if the current writer differs from the writer of the latest recorded change (latest revision authorship, else the post authorship). It lives in the revisor so that acting-as edits and switched-session edits behave the same. Same-writer edits within the grace period fold as today.
- **Decision — disclosure**: `PostSerializer` gains `team_writer` (username, name, avatar) included only when `scope.can_see_team_writer?(post)` — a current manager of that team, or staff — and `team_written_by_me`, included for the writer. Authorship rows for a topic page are loaded in one query in `TopicView`, and only when the viewer could see at least one. The check uses the team recorded on the authorship row, so after reversion only staff qualify (US8-4).
- **Public identity stays the team everywhere**: `posts.user_id`, `posts.last_editor_id`, `post_revisions.user_id`, `user_actions`, `user_stats`, MessageBus `/topic/:id` payloads, notification `display_username`, and `PostAlerter`'s `editor_id` are all written from the creator's/revisor's user, which is the team account. This is by construction, not by filtering: the writer is never the `PostCreator` user or the `PostRevisor` editor.
- **Surfaces checked and their outcome**:

  | Surface | Outcome |
  |---|---|
  | Post JSON, topic JSON, post stream | writer only via the guarded attributes above |
  | Edit history (`PostRevisionSerializer`) | names `post_revisions.user_id` = team; `team_writer` added under the same guard |
  | Writer's profile, activity, counts, `user_actions` | untouched; nothing is written for the writer |
  | Search, RSS/feeds, emails | built from `post.user`; no writer field exists |
  | Webhooks | `WebHook` serialises with the system user's guardian, so `team_writer` is present; webhooks are admin-configured, which the spec allows |
  | In-process `DiscourseEvent` (`:post_created` passes creator options) | available to server plugins, which are admin-installed |
  | Review queue | held team items name the writer; visible only to the attribution audience (R13) |
  | Reply presence ("alice is typing") | the composer does not join the topic's reply/edit presence channel while "as team" is selected |
  | Optimistic post shown before save | built with the team's name and avatar when "as team" is selected |
  | Uploads | `uploads.user_id` is the uploader (the writer). To verify in implementation that no non-staff serializer exposes it; if one does, guard it |
  | Drafts | saved to the writer's own drafts, visible only to them |

- **Writer deleted or anonymised**: `writer_id` is nullable with `ON DELETE SET NULL`; `UserAnonymizer` also nulls it. The UI shows "writer removed".
- **Alternatives considered**: Recording the writer as `post_revisions.user_id` (PRD) — rejected in the spec (edit history is public by default). Post custom fields — rejected: untyped, no foreign keys, and easy to expose by adding a field name to an allowlist.

## R10. Team notifications and email (FR-035, FR-036, FR-037)

Finding: this checkout has `Notification::Feed.new(owner, viewer:)` (`app/queries/notification/feed.rb`), which returns only notifications visible to **both** the owner and the viewer, with matching counts. Topic-less notifications pass its topic rule.

- **Decision — what each person sees**:
  - **Manager who may switch**: the team account's full feed (they could read all of it by switching).
  - **Writer, and a manager who may not switch** (non-staff manager of a moderator team): `Feed.new(team_account, viewer: person.guardian)` further restricted to notifications that have a topic and whose type is in a fixed allowlist of topic-content types (mention, reply, quote, post edit, like, link, watching/first-post, group mention, reaction-style types registered by plugins are excluded unless added to the allowlist). Topic-less notifications are never shown under this rule.
- **Rationale for the second bullet**: FR-035 says content the viewer cannot see as themselves is not shown "in any form". A non-staff manager of a moderator team cannot switch (FR-029) and so cannot open that account's messages; showing their titles and excerpts would disclose them. This narrows US6-3 for that one case and is listed for confirmation.
- **Endpoints**: `GET /team-accounts/:id/notifications`, `GET .../notifications/totals`, `PUT .../notifications/mark-read`. Mark-read accepts an id only if it is in the caller's visible feed, and "dismiss all" touches only the caller's visible set. The existing `NotificationsController` is not extended with a team parameter.
- **Live badge**: on a team notification's commit, publish a content-free ping to `/team-notifications/<team account id>` restricted to the team group. Clients refetch totals. Counts differ per viewer, so none are published.
- **Decision — email to the group's incoming address**: sent only when all hold: the team group has an `incoming_email`; the notification type is in the same allowlist; the topic is not a personal message; the post is a regular, visible post; and the topic's category is readable by everyone or explicitly by the team group. That last test is the cheap, conservative form of "every member may see it".
- **Decision — no loops, no impersonation by mail**:
  - These emails carry no reply key, so a reply from the shared mailbox cannot post as the team.
  - `Email::Receiver` rejects, before any user lookup or staging, any message whose `Message-ID` matches an `email_logs` row (the site's own outgoing mail arriving back).
  - `Email::Receiver` rejects any message whose resolved sender is a team account. With the `.invalid` placeholder no real address resolves to one; this check holds even if that changes.
- **Team account's own email preferences**: digests and mailing-list mode are turned off at conversion and skipped in the job.

## R11. Rate limits (FR-020)

- **Decision**: The team account's own limits apply unchanged because it is the `PostCreator` user. In addition, three `RateLimiter`s keyed on the **acting person and team**, created with `apply_limit_to_staff: true`, are checked before the pipeline runs: posts per minute, posts per day, edits per day. Limits come from hidden settings `team_account_writer_posts_per_minute` (default 3), `team_account_writer_posts_per_day` (default 100), `team_account_writer_edits_per_day` (default 100). They also apply to a manager posting while switched.
- **Rationale**: The team account may be staff and therefore exempt from the built-in limits; and its shared allowance (for example seconds between posts) can be consumed by one person. A per-person cap bounds both.

## R12. Mobile app connection (FR-034)

Findings: the mobile app connects by creating a `UserApiKey` through `UserApiKeysController#create`, which is gated by `can_issue_independent_credentials?`. Scopes include `push`, `notifications`, `session_info`, `one_time_password`, `read`, `write`. Push is sent server-side to the key's `push_url`.

- **Decision**:
  - While switched, `UserApiKeysController#create` is allowed for the team account through one explicit branch. It creates the key and a `team_app_connections` row naming the manager.
  - Scopes are intersected with `push`, `notifications`, `session_info`. `one_time_password` is always removed (it would let the app obtain a browser session as the team account), as are `read` and `write`.
  - The provider's user-API-key branch accepts a key owned by a team account only if its connection row exists and its manager currently passes the same check as a switch (R4). Otherwise the key is revoked and the request refused.
  - Server-side push delivery filters out keys whose connection is no longer valid, because push happens without an incoming request to trigger the check.
  - Connections are also revoked eagerly when a `group_users` row for the team group loses `owner` or is deleted, and on reversion. The per-use check is the authority; the eager revoke is housekeeping.
- **Alternatives considered**: Delivering team notifications through the manager's own app connection — rejected for now: the app shows one account per site connection, and the spec asks for a connection to the team account.

## R13. Review before publish (FR-025, FR-026, FR-027)

Findings: no "held edit" concept exists. `Reviewable.viewable_by` returns nothing for a non-staff user who is not a category group moderator. `reviewables` has a unique index on `(type, target_id)`.

- **Decision**: Two new reviewable types in the existing review queue.
  - `ReviewableTeamPost` — a held new topic or reply. Payload holds the post arguments. `created_by` is the writer; `target_created_by` is the team account; `target` is set to the published post on approval.
  - `ReviewableTeamPostEdit` — a held edit. `target` stays `NULL` (the unique index would otherwise allow only one edit per post, ever); the post id, the proposed `raw`/`title`/`category_id`/`tags`, and the post `version` at submission are in the payload; `topic_id` and `category_id` columns are set for scoping.
- **Who is held**: a submission is held when the team has review on and the submitter is a writer at that moment. Managers (acting-as or switched) publish directly. Held items are created by a branch in the team services, before `NewPostManager`.
- **Visibility**: `Reviewable.viewable_by`, `can_see_review_queue?` and the reviewable counts are extended so these two types are visible to site staff and to **current managers of the item's team**, and to nobody else — category group moderators are explicitly excluded for these types. The writer does not see the queue; `GET /team-accounts/:id/held-items` returns the caller's own items (status and their own text only).
- **Approve**: publishes through the same team services with the stored writer as `team_writer`, without `created_at` (so it is dated at approval). It re-checks that the team still exists and that the team account may still post/edit there. A held edit whose post `version` has changed since submission cannot be approved and must be rejected (the writer is told to resubmit). The writer no longer being on the team does not block approval (edge case).
- **Reject / revert**: nothing is published; the writer receives a system message. Reversion rejects all pending items for the team with a "team reverted" reason (FR-010).
- **Turning review off** leaves pending items pending (FR-027).
- **No community notification while held**: nothing is created until approval, so no mention, watch or email fires (FR-025, US5-8).
- **SC-011**: weekly posts and distinct writers come from `team_post_authorships`; median time to approval from these reviewables' creation and approval times. Exposed as an admin report.
- **Alternatives considered**: Subclassing `ReviewableQueuedPost` — rejected: its author-facing surfaces (`pending_posts`, self-delete, `pending_posts_count`) are keyed on `target_created_by`, which here is the team account, and its payload is visible to category moderators. A dedicated table and UI outside the review queue — rejected: the spec places approval in the review queue.

## R14. Conversion preconditions and the acknowledgement step (FR-003, FR-004, FR-008, FR-009)

- **Decision**: Two admin endpoints. `preview` returns the counts of managers and writers, the list of open-enrolment routes on the chosen group (`public_admission`, non-empty `automatic_membership_email_domains`, and `allow_membership_requests` reported as informational because a manager decides those), any blocking reasons, and an `acknowledgement` digest of those facts. `convert` requires the digest; if the group's membership or enrolment settings changed since the preview, the digest no longer matches and the admin must review again.
- **Refusals** (service policies): target is admin, bot/system (`id <= 0`), staged, an anonymous-mode shadow, the acting admin, or already a team account; group is automatic or already backs a team; team count is at `max_team_accounts`; target is a moderator and the group has `public_admission` or email-domain membership.
- **Keeping the invariants afterwards**:
  - `Group` validation: `public_admission` and `automatic_membership_email_domains` cannot be set while the group backs a moderator team account. Enforced on the model so `GroupUpdater`, `Groups::Create`, admin controllers and the MCP group tools all hit it.
  - `can_grant_admin?` is false for a team account. `can_grant_moderation?` is false for a team account whose group has open enrolment.
  - `User` and `Group` get `before_destroy` guards; `can_delete_user?`, `can_anonymize_user?`, `can_merge_users?` (either side) return false; `GroupDestroyer` refuses (FR-012). Model-level guards matter here because group mutation in this checkout is spread over several `lib/group_*.rb` classes shared with MCP tools.
- **New group at conversion**: created through the existing `Groups::Create` service with the admin as actor and the suggested name `<username>-team`.

## R15. Team categories (FR-017, FR-040)

- **Decision**: A join table `team_account_categories`. Not the generic ACL system: categories in this codebase do not use ACLs, and team categories are a scoping list, not a permission grant.
- **Saving**: the stored set becomes the submitted ids intersected with categories the saving person can see. A category the saver cannot see therefore drops out on save; a deleted category drops out by cascade (edge case).
- **Remembering the author choice per topic** (FR-017): client-side only (`keyValueStore`), keyed by topic id, default "Me". No server state.

## R16. Reversion and recovery (FR-010)

- **Decision**: `TeamAccounts::Revert` deletes the `team_accounts` row and its categories, clears `team_account_user_id` on all tokens, closes open switch records, revokes app connections, rejects pending held items and informs their writers, and logs the action. Authorship rows are kept. The account is left with no password, no credentials and the `.invalid` placeholder address, so it remains unreachable until recovery.
  `TeamAccounts::Recover` (admin only, allowed only while the account's primary address is the placeholder) sets the admin-supplied address and sends one password-reset email to it.
- **Rationale**: Splitting the two steps matches US8 and guarantees the reset can only go to the address the admin typed.
- Works when the feature is off (edge case: admins can still revert).

## R17. Frontend approach

- **Decision**: Core Glimmer components using the ui-kit primitives and FormKit, following `.skills/discourse-frontend-conventions`. Team data for the signed-in person comes from `CurrentUserSerializer` (`team_accounts`, `switched_team_account`). `Post`, `Group`, `User`, `Notification` and `Composer` are still legacy `RestModel`s, not WarpDrive models, so no WarpDrive schema work is needed; their `Fields` interfaces and type tests are updated where serializer output changes, as `CLAUDE.md` requires.
- **Pieces**: composer author chooser; "written by" line in post metadata; Edit button for team posts; user-menu Team tab and badge; "Switch to" in the profile tab and a persistent banner modelled on `impersonation-notice.gjs`; group page Team tab (`group.team` route; tabs are hard-coded in `controllers/group.js`); admin user page convert/revert/recover actions; admin team-accounts list; two reviewable types registered in `lib/reviewable-types/`; session list label in preferences/security.
- **Skills to load at implementation time**: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-admin-ui`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-writing-html-css`.

## R18. Logging (FR-041)

- **Decision**: Five new `UserHistory` actions, starting at id 141, added to `staff_actions`: `convert_to_team_account`, `revert_team_account`, `recover_team_account`, `change_team_account_review_setting`, `change_team_account_categories`. The first three are admin-only in the log; the last two are also moderator-visible. Managers who are not staff write the last two through `UserHistory.create!` directly, as `UsersController` already does for password changes, since `StaffActionLogger` is built around a staff actor.
- Switches are recorded in `team_account_switches`, shown on the admin team-accounts page, not in the staff action log.

---

## Decisions needing confirmation

These were made without anyone to ask. Each is implemented as stated unless changed.

1. **A non-staff manager of a moderator team sees only writer-level team notifications** (R10), which narrows acceptance scenario US6-3 for that case.
2. **Admin API keys cannot act as a team account via `Api-Username`** (R6). Integrations that post as `@Support` today with an all-users key must move to a member's credential plus `as_team_account_id`.
3. **Admin impersonation of a team account still works** and attributes posts to the admin (R6). FR-007 read strictly would forbid it; the spec's out-of-scope list says impersonation is unchanged.
4. **Acting-as and switching are refused inside an impersonated session** (R6, R7).
5. **Plain site setting rather than the upcoming-changes mechanism** for the beta flag (R2).
6. **Default per-person limits**: 3 posts/minute, 100 posts/day, 100 edits/day (R11).
7. **App connection scopes limited to `push`, `notifications`, `session_info`**; no one-time-password sign-in from the app into the team account (R12).
8. **A held edit cannot be approved once the post has changed**; it must be rejected and resubmitted (R13).
9. **Saving team categories drops categories the saver cannot see** (R15).
10. **Notification email to the group address is limited to topics in categories readable by everyone or by the team group** (R10).
11. **Username changes for a team account follow the site's existing rules** while switched; FR-032 does not list them.
12. The spec's own twelve departures from the PRD remain unconfirmed by the product manager and engineering lead; this plan implements the spec as written.
