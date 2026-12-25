# Phase 0 Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every decision below was made from the specification and from reading the current code; each names the code it relies on. Items marked **Verify during implementation** are assumptions about existing behaviour that were not fully traced.

There are no remaining `NEEDS CLARIFICATION` items.

---

## R1. Where the feature lives: core, not a plugin

- **Decision**: Build in core (`app/`, `lib/`, `frontend/discourse/`), with one small change in the bundled `plugins/discourse-presence`.
- **Rationale**: The feature has to sit at core choke points that plugins can only partly reach: `Auth::DefaultCurrentUserProvider#log_on_user` and `#current_user`, `UserAuthToken#user`, `PostCreator`, `PostRevisor`, `Reviewable.viewable_by`, the credential models, and the email sender. A sign-in lockout implemented by plugin hooks could be bypassed by any path the plugin did not anticipate.
- **Alternatives considered**: A bundled plugin using the `posts_controller_create_user` modifier and `NewPostManager.add_handler`. Rejected: it cannot enforce "no credentials" at model level, cannot change token resolution, and would silently stop enforcing if disabled.

## R2. What marks an account as a team account

- **Decision**: A row in a new `team_accounts` table (`user_id` unique, `group_id` unique). `User#team_account?` is true when the row exists. No flag column on `users`.
- **Rationale**: One source of truth; the two unique indexes enforce FR-004 in the database; reverting is deleting the row. The sign-in lockout depends on the row only, never on the site setting, so turning the feature off cannot reopen direct sign-in (edge case "Feature turned off site-wide").
- **Alternatives considered**: A boolean on `users` (two places to keep in step); a user custom field (no constraints, readable by generic custom-field surfaces).

## R3. Roles are read from the group at the time of each action

- **Decision**: `TeamAccounts::Role.for(user, team_account)` returns `:manager`, `:writer` or `nil` from `group_users` (`owner` column) on every call. Nothing is cached in the session, the token, the serialized current user or Redis. Standing checks (active, approved, not suspended, not silenced, not itself a team account, not an anonymous-mode shadow) are part of the same call.
- **Rationale**: FR-013, FR-014, FR-015, FR-018, SC-004. The client-side list of teams in `CurrentUserSerializer` is display only; every server action re-resolves.
- **Alternatives considered**: Caching role per request cycle across requests (stale after removal); a separate membership table (the spec forbids a separate team list).

## R4. Switching reuses the delegated-token mechanism, not a new login

- **Decision**: Switching sets `team_account_user_id` on the manager's **own** `user_auth_tokens` row. `UserAuthToken#user` already returns `impersonated_user || acting_user` and re-checks `can_impersonate?` on every request; it gains a third branch that returns the team account only while `TeamAccounts::SwitchPolicy` passes. When the policy fails the columns are cleared, the session record is closed with a reason, and the request continues as the manager (or as nobody, if the manager is suspended or inactive, through the provider's existing safeguard).
- **Rationale**:
  - FR-040 / SC-009: the cookie, rotation and "remember me" are the manager's ordinary session, so its lifetime is identical by construction.
  - FR-014 / FR-040: the policy runs on every request, so loss of ownership, FR-036, suspension, revert or feature-off end the switch on the next request.
  - FR-037: "switch back" clears the column; the only account it can return to is the token's owner.
  - "Signs out everywhere" destroys the manager's tokens and therefore every switch.
  - FR-009: `log_on_user` can refuse team accounts unconditionally (same pattern as the existing `anonymous_shadow?` refusal), because no feature path ever logs a team account in.
- **Alternatives considered**: Issuing a token owned by the team account (as anonymous mode does through `AnonymousModeSession.exchange!`). Rejected: it is a credential of the team account that outlives the manager's role unless separately tracked and revoked. Reusing the `impersonated_user_id` column: rejected, it carries a time limit and admin-only semantics, and the spec says impersonation is unchanged.
- **Consequence**: `User#team_actor` (a request-scoped `attr_accessor`, like `is_impersonating`) carries the real person on the team-account user object. It is set for switched browser sessions, team app connections (R9) and admin impersonation of a team account.

## R5. "A team account has no credentials" is a model-level invariant

- **Decision**: Besides purging at conversion (R6), each credential model refuses to create a record for a team account: `UserPassword`, `UserSecondFactor`, `UserSecurityKey`, `UserAssociatedAccount`, `SingleSignOnRecord`, `EmailToken`, `EmailChangeRequest`, `UserEmail` (any address other than the placeholder), `ApiKey` (owned by the account), `UserApiKey` (unless it carries a manager, R9), `McpOauthAuthorization`, `UserAuthToken`. In addition, controller actions listed in FR-039 are refused for a switched principal by one shared `before_action`.
- **Rationale**: FR-007, FR-009, FR-039. A deny list of routes alone would miss plugin routes and future core routes; the invariant does not depend on enumerating them. Existing precedent: actions already refuse `current_user.is_impersonating` (for example `UsersController#send_confirm_session_email_code`, `McpOauthAuthorizationsController`).
- **Recovery paths that send mail** (`SessionController#forgot_password`, email login): return the usual generic response and send nothing for a team account (acceptance 1.2). The placeholder address ends in `.invalid`, which `Email::Sender` already drops.
- **Global admin API key with `Api-Username` of a team account**: refused in `lookup_api_user`. FR-009 lists the only permitted uses, and such use could not be attributed to a person (SC-006).
- **Alternatives considered**: Route-level blocking only (incomplete); leaving credentials in place but ignoring them (fails FR-007 on revert, and any forgotten path would work).

## R6. Conversion and revert are services run under the credential lock

- **Decision**: `TeamAccounts::Convert`, `TeamAccounts::Revert` and `TeamAccounts::ConversionSummary` as `Service::Base` services, called from `Admin::TeamAccountsController`. Conversion runs inside `user.with_credential_lock` and a `DistributedMutex` on the site-wide count.
  - **Purged** (FR-007): password, TOTP and backup codes, security keys and passkeys, associated accounts, single sign-on record, email tokens, email change requests, secondary emails, all `user_auth_tokens`, user API keys, MCP authorizations, API keys owned by the account, push subscriptions, and anonymous-mode shadows of the account (through the existing `revoke_credentials!(family:, include_connected_apps: true)` plus the extra tables).
  - **Email** (FR-008): replaced by `team-<user id>@team-account.invalid`.
  - **Confirmation** (FR-005): the summary endpoint returns the facts and a digest of them; conversion requires the digest and recomputes it under the lock. If membership or joining options changed after the admin read the summary, conversion is refused and the summary is shown again.
  - **Team account as team member** (FR-018): if the account is a member of the chosen group, that membership is removed at conversion and named in the summary.
- **Ways of joining shown and restricted** (FR-005, FR-006, FR-017): open joining (`public_admission`), membership requests (`allow_membership_requests`), email-domain membership (`automatic_membership_email_domains`), **and** membership synchronised from identity-provider groups (`GroupAssociatedGroup`). The last is not named in the spec but is a way to join "without a manager or admin adding them"; it is treated exactly like email-domain membership.
- **Revert** (FR-011): deletes the link (which ends every role, switch and app connection on the next request), closes session records, rejects pending `ReviewableTeamPost` items with a system message to each writer, optionally sets an admin-supplied address and sends a password reset to it. The account is left with no password and `active: false`. **Verify during implementation**: that confirming a password-reset token activates the account; if it does not, revert must mark the supplied address unconfirmed by another existing means so that sign-in is impossible before confirmation.
- **Alternatives considered**: Doing this in the controller (violates the service convention); a background job (the admin needs a synchronous result, and the purge must be atomic with the link).

## R7. Posting as the team: two guardians with a default of "both must agree"

- **Decision**: `POST /posts` and `PUT /posts/:id` accept `as_team_account_id`. `current_user` stays the writer. `TeamAccounts::ActingContext` resolves the role (R3) and returns a `TeamAccounts::ActingGuardian` that is passed to `NewPostManager` / `PostCreator` / `TopicCreator` / `PostRevisor` through their existing `guardian:` option, with the team account as author/editor.
  - A short explicit allowlist of predicates is answered by the **team account's** guardian: may a post be created in this topic, may a topic be created in this category, slow-mode treatment, may this post be edited (time limit, grace period, locked).
  - Every other boolean predicate returns true only if **both** the writer's and the team account's guardians return true.
  - Every non-boolean lookup (visible categories, tag visibility, and so on) is answered by the **writer's** guardian.
- **Rationale**: FR-021 needs the team account's posting permission (closed topic, higher trust level). FR-023 forbids every other power of the account, and `TopicCreator`/`PostCreator` consult the guardian for staff-only options (`can_moderate?` for pinning, `can_create_unlisted_topic?`, staff tags, private-message membership sync). A conjunction by default means a predicate added to core later cannot widen what a writer gets. Controller parameter checks (`whisper`, `no_bump`, `shared_draft`, `is_warning`) already run against `current_user`, the writer.
- **Privilege reads that bypass the guardian**: `PostValidator` reads `post.acting_user.staff?` and trust level; `PostCreator` reads `@user.staff?`. For team posts `post.acting_user` is set to a clamped view (the lower of the writer's and the account's standing) and direct reads are routed through the acting guardian. These call sites are an explicit audit task.
- **Preconditions checked before any creator runs** (FR-020, FR-024): feature on; role present; team account not suspended, silenced or inactive; destination is a regular topic or new topic in a team category; never a personal message (archetype, `target_recipients`); `current_user.guardian.can_see?` the topic or category.
- **Uniform refusal**: unknown team, no role, feature off, and switched or team-account callers all get the same `403 invalid_access` body. A topic the writer cannot see gets the same response an unseen topic gets today.
- **Alternatives considered**: Swapping `current_user` for the team account through the `posts_controller_create_user` modifier (hands the writer every power of the account and loses the writer); a subclass of `Guardian` for the team account with selected overrides to "false" (allow-by-default: unsafe as core grows).

## R8. Attribution has its own table and is written inside the creators

- **Decision**: `team_post_attributions` (one row per create and per edit). `PostCreator` and `PostRevisor` write the row in their own transaction when the author/editor is a team account. The writer comes from the `team_writer:` option (post-as, approval) or from `user.team_actor` on the user object passed in (switched session, app connection, admin impersonation). Non-interactive creation as a team account (jobs, automation) records a row with no person and `via: system`.
- **Rationale**: FR-043 requires a record for grace-period edits, which create no `post_revisions` row. `post_revisions.user_id` and `posts.last_editor_id` are public surfaces, so the editor passed to `PostRevisor` is the team account and the person is stored only in the new table (FR-045). Writing inside the creators covers every caller that passes the request's `current_user`, including plugin routes.
- **Queued by the site's ordinary approval rules** (`ReviewableQueuedPost` with the team account as target): the writer is stored as an attribution row keyed by `reviewable_id` with no post yet, and attached to the post on approval. It is not put in the reviewable payload, which category group moderators can read.
- **Removed writer** (FR-046): no cascading foreign key; `UserDestroyer` nulls `user_id`; `UserMerger` re-points it.
- **Alternatives considered**: Post custom fields (cannot hold edit history, no integrity, exposed by generic custom-field serialization); `user_histories` (wrong audience and retention; not joinable per post efficiently).

## R9. Who can see the writer, and every surface that could leak it

- **Decision**: One guardian predicate, `can_see_team_post_writer?(post)`: staff, or current writer/manager of the team that owns the post (for a reverted account: staff only, acceptance 10.4). It does not consult group member visibility (FR-044).
- **Surfaces reviewed**:

| Surface | Outcome |
|---|---|
| `PostSerializer` | New `team_writer` attribute, included only when the predicate passes; attributions preloaded in `TopicView` to avoid N+1 |
| Public revision history | `post_revisions.user_id` is the team account; `team_editor` added to `PostRevisionSerializer` under the same predicate |
| Webhooks | Payloads are built once with a **system** guardian (`WebHook.generate_payload`), so `team_writer` would otherwise go to every hook. `WebHookPostSerializer` always omits it; the emit job adds it per hook only when `web_hooks.include_team_post_writer` is true (FR-047, default false) |
| Writer's profile, activity, stats, trust level | `UserAction`, `user_stats`, `topic_users` follow `posts.user_id` (the team account). No writer rows are created |
| Search, user export | Keyed on `posts.user_id` |
| Notifications and emails to others | Generated from the post author |
| MessageBus post events | Carry ids only; clients refetch through the serializer |
| Presence | Client does not join the reply/edit presence channel while the team identity is selected (bundled presence plugin) |
| Review queue | `ReviewableTeamPost` is hidden from category group moderators who are neither staff nor managers of the team |
| JSON:API endpoint `/api/groups/:id` | Admin only, exposes `name` only. No change |
| Drafts | Stored under the writer, private to the writer |

- **Alternatives considered**: Tying visibility to `members_visibility_level` as the PRD proposed (rejected in the spec).

## R10. Review before publish

- **Decision**: A new reviewable type, `ReviewableTeamPost`, with exactly two actions (approve, reject). `created_by` is the writer, `target_created_by` is the team account, `payload` holds the submission. It is created by `TeamAccounts::ActingContext` before `NewPostManager` when the team has review on and the actor is a writer (FR-030, FR-032).
  - **Visibility** (FR-030, FR-034): `Reviewable.viewable_by` and `Guardian#can_see_review_queue?` are extended so a manager sees `ReviewableTeamPost` rows whose target is a team they currently own. Staff see them through `reviewable_by_moderator`. Acting on one requires `can_review_team_post?`.
  - **Approval** (FR-033): `PostCreator.new(team_account, payload, guardian: team account's guardian, team_writer: writer)` **without** `skip_guardian`, created at approval time. If the link is gone or the account may no longer post there, nothing is published and the reviewer gets the reason.
  - **Edits** (FR-031): held as a `ReviewableTeamPost` of kind `edit` with the post id and the base version in the payload; the published post is untouched. At most one pending edit per post; a second writer submission is refused with a message. Approval applies the change through `PostRevisor` as the team account, attributed to the writer, and is refused if the post changed since submission.
  - **Rejection**: never publishes; sends the writer a system message.
  - **Review turned off**: queued items stay queued.
- **Rationale**: `ReviewableQueuedPost` offers "reject and suspend/silence/delete user" against `target_created_by`, approves with `skip_guardian: true`, and is visible to category moderators. All three are wrong here.
- **Alternatives considered**: Subclassing `ReviewableQueuedPost` and removing actions (inherits allow-by-default behaviour); a dedicated table and UI (duplicates the review queue).

## R11. Rate limits

- **Decision**: The author is the team account, so its limits and slow-mode treatment apply unchanged (FR-022). In addition, `RateLimiter.new(writer, "team-account-act", …, apply_limit_to_staff: true)` applies per person per minute and per day, on create and edit, including while switched. Two site settings hold the values (see R15).
- **Rationale**: `RateLimiter` exempts staff users unless `apply_limit_to_staff` is set; a moderator team account has no limit of its own.

## R12. Team notifications

- **Decision**: New endpoints under `/team-accounts/:username/notifications`.
  - **Limited viewers** (writers, and managers who may not switch): only notification types that point at a topic; the topic must not be a personal message and must pass the viewer's own topic security scope; the post must be visible to the viewer (whispers). Everything else is neither listed nor counted. The same SQL condition is used for the list and for the count.
  - **Full viewers**: managers for whom `SwitchPolicy` passes.
  - **Live updates**: a contentless ping on a MessageBus channel restricted to the team group; each client then asks for its own filtered totals. Counts are never broadcast, because a writer's count must exclude what they cannot see.
  - **Mark read** (FR-049): only for notifications the caller can see; updates the team account's rows.
- **Alternatives considered**: Copying notifications to every member (duplicates, breaks "read for the team"); publishing counts to the group (leaks existence of hidden notifications).

## R13. Notification email to the shared mailbox

- **Decision**: "Shared mailbox" means the team group's `email_username` when group SMTP is enabled, otherwise the first address in the group's `incoming_email`. When present, `Jobs::UserEmail` hands team-account notifications to a dedicated `TeamAccountNotificationMailer` instead of `UserNotifications`. The message contains title, excerpt and a plain link; it has no reply key, no unsubscribe or preference link, no email-login link, a no-reply `Reply-To`, and the headers `Auto-Submitted: auto-generated` and `X-Discourse-Team-Notification`. `Email::Receiver` discards any incoming message carrying that header or one of these message ids, regardless of `block_auto_generated_emails`.
- **Rationale**: FR-050. `UserNotifications` templates embed reply-by-email keys and unsubscribe keys that act as the user; reusing them would require stripping, which fails open.
- **Alternatives considered**: Setting the account's email to the mailbox (rejected in the spec: recovery and loop risk).

## R14. Mobile app connection for a team

- **Decision**: `user_api_keys.acting_user_id` (nullable). A key authorised while switched is owned by the team account and records the manager. Allowed scopes: `notifications`, `push`, `session_info`, `message_bus`, `read`, `write`; `one_time_password` and any other scope are refused. `DefaultCurrentUserProvider` and the push senders run `SwitchPolicy` for the recorded manager on every request and before every push; on failure the key is revoked. `user.team_actor` is set, so FR-039 restrictions and attribution apply as for a browser switch.
- **Rationale**: FR-042. Push delivery is server-initiated, so "stops on the next request" has to be enforced at send time as well.
- **Dependency**: any change needed in the DiscourseHub app itself is outside this repository and is coordinated with the Mobile team (spec assumption).

## R15. Site settings

- **Decision** (in `config/site_settings.yml`, area `users`):

| Setting | Default | Client | Purpose |
|---|---|---|---|
| `team_accounts_enabled` | `false` | yes | FR-010 master switch |
| `max_team_accounts` | `10` | no | FR-010 limit |
| `team_account_writer_actions_per_minute` | `5` | no | FR-022 safeguard |
| `team_account_writer_actions_per_day` | `200` | no | FR-022 safeguard |

- **Rationale**: FR-010 asks for an admin-editable setting, off during beta and switched on by default at general availability (a one-line default change). The "upcoming changes" mechanism was considered and not used, because the spec asks for a plain setting.

## R16. Staff action log and session records

- **Decision**: New `UserHistory` actions `convert_to_team_account`, `revert_team_account`, `change_team_account_review`, `change_team_account_categories` (next free ids after `approve_account_review: 140`), written through `StaffActionLogger` with the acting person (FR-012; `StaffActionLogger` accepts any `User`, so a non-staff manager's change is recorded under their name). Switches are recorded in a new `team_account_sessions` table with manager, start, end, end reason and device (FR-041), which also backs the team account's session list.
- **Alternatives considered**: Logging every switch in the staff action log (managers are not staff; the session list needs device and end data that `user_histories` does not hold).

## R17. Group and account lifecycle guards

- **Decision**:
  - `Group`: cannot be destroyed while it backs a team account; `automatic` groups cannot back one. A group backing a **moderator** team account cannot have open joining, email-domain or identity-provider membership (model validation, independent of who asks). Turning those on for any team group requires an admin (`GroupsController#update`, admin group endpoints).
  - `Guardian#can_grant_admin?` is false for a team account; `can_grant_moderation?` is false while the team group has an automatic joining option.
  - `GroupUser`: a team account cannot be added to a group that backs a team account.
  - `UserMerger`: refused in either direction while the link exists. `UserDestroyer` and `UserAnonymizer` (admin-initiated): remove the link first, with the same cleanup as revert.
  - Team category deleted: database cascade on `team_account_categories`. Category restricted: nothing is removed; the runtime checks in R7 stop new posts there and the Team tab hides categories the viewer cannot see.
- **Rationale**: FR-004, FR-006, FR-017, FR-018 and the edge cases.

## R18. JSON:API Kit

- **Decision**: No change to the Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`). New endpoints are conventional controllers with `Service::Base` services and ActiveModel serializers, which is what every surface this feature extends already uses (`PostsController`, `GroupsController`, `NotificationsController`, `ReviewablesController`, admin user endpoints). The existing Kit resources (`GroupResource`: `name`; `UserResource`: `username`, `avatar_template`) are left as they are and expose no team data.
- **Rationale**: Project rules reserve Kit changes for its owner. This feature does not need one.
- **If that changes**: exposing team accounts or attributions through the Kit would need new resource declarations and possibly Kit capabilities. That is not planned here; an engineer who wants it must ask `@discourse/dev-xp` to coordinate with the owner listed in `CODEOWNERS`.

## R19. Frontend approach

- **Decision**: Glimmer components in `.gjs`, built from ui-kit primitives; FormKit for the conversion and Team-tab forms; BEM class names; all strings translatable in sentence case. New current-user, post and group fields get their `Fields` interface and type-test updates in the same change. New read models for the Team tab, sessions and team notifications use plain `ajax` plus tracked state; no new WarpDrive schema is introduced unless the affected existing model is already WarpDrive-backed, in which case the WarpDrive skill applies.
- **Author picker memory** (FR-019): the last choice per topic is kept in the browser's key-value store under the person's own account; it is a preference only and is re-validated by the server on submit.
- **Lost access between opening and submitting**: the server refuses, the composer keeps the draft, switches the picker to *Me* and shows the reason.

## R20. Constitution

- **Finding**: `.specify/memory/constitution.md` is the unfilled template; no principles are ratified.
- **Decision**: Gates for this plan are taken from the checked-in project instructions (`CLAUDE.md` / `AGENTS.md`), listed in plan.md. Ratifying a constitution is a separate Spec Kit step and was not done here.
