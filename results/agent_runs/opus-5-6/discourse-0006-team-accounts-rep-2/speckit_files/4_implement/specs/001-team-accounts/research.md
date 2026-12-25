# Phase 0 Research: Team Accounts

Findings come from reading this checkout (`2026.12.0-latest`, `b69b9c02e63`). No code was run: the planning environment has no Ruby, PostgreSQL or Redis.

## R1. Core or plugin

- **Decision**: Build in core, under a `TeamAccount` model and `app/services/team_account/`.
- **Rationale**: The security guarantees sit in core session lookup (`UserAuthToken`, `Auth::DefaultCurrentUserProvider`), credential models, `Reviewable.viewable_by`, `PostCreator` and `PostRevisor`. FR-008 must hold even when the feature is off; a plugin can be disabled or removed.
- **Alternatives considered**: A bundled plugin would need monkey-patches or new extension points in all of those places, and disabling it would unlock the accounts.

## R2. How a manager's session becomes the team

- **Decision**: Overlay the manager's own `user_auth_tokens` row, following the existing impersonation pattern (`impersonated_user_id`). Add a nullable `switched_team_account_id`. `UserAuthToken#user` returns the team user, with a transient `switched_by` set to the token owner, only while `TeamAccount::SwitchEligibility` passes. Otherwise it returns nil and the token is destroyed. Switching back clears the column.
- **Rationale**:
  - `user_id` remains the manager, so the return account cannot be chosen or influenced (FR-047).
  - Cookie, rotation, lifetime and "remember me" are unchanged (FR-050). "Sign out of all devices" already deletes the manager's rows.
  - No token is generated, so `:suspicious_login` is not enqueued, and `MAX_SESSION_COUNT` counts per manager, not per team (FR-053).
  - `Auth::SessionConfirmation.browser_token` requires `token.user_id == user.id`, so a switched session can never be "trusted" for credential management.
- **Must handle**:
  - `revoke_browser_login` calls `user.revoke_family_sessions!` and `user.logged_out` on `current_user`. Switched, that would leave the manager's token alive and publish `/logout/<team id>` to every other manager. It must act on the token owner.
  - Falling back silently to the manager's own identity on lost eligibility is unsafe: an in-flight request meant for the team would run as the person. The session is ended instead.
  - `refresh_session` and `authenticated_credential_user` compare against `@user_token.user`; memoise the resolved principal per token instance and clear it on `reload`.
  - `should_update_last_seen?` would write the manager's IP to the team user. Skip the IP update when switched.
  - `redirect_to_second_factor_if_required` would trap a switched session, because the team has no second factor. Skip it when switched; the manager's own second factor is checked by eligibility.
- **Alternatives considered**: Exchanging for a new token owned by the team user, like `AnonymousModeSession`. It needs a separate ownership table, counts all managers against one 60-session cap, triggers login side effects, and needs explicit cascades for each FR-050 condition.

## R3. Blocking direct sign-in and credentials

- **Decision**: Enforce at three layers, all based on the existence of a `team_accounts` row and never on the site setting.
  1. **Choke point**: `CurrentUser#log_on_user` and the provider's `log_on_user` raise for a team user, beside the existing `anonymous_shadow?` check.
  2. **Models**: a `NotOwnedByTeamAccount` validation on `UserPassword`, `UserSecondFactor`, `UserSecurityKey`, `UserAssociatedAccount`, `SingleSignOnRecord`, `EmailToken`, `ApiKey`, `UserApiKey` and email changes. Only the services that convert, revert, sync the mailbox or connect DiscourseHub may write.
  3. **Requests**: `can_issue_independent_credentials?` returns false for team users, and the user, email, associate-account, MCP and second-factor controllers refuse early with a useful message.
- **Rationale**: There are many login routes (password, email link, email code, passkey, OTP, omniauth, DiscourseConnect, invites, activation, reset). One choke point covers them all; the model layer covers admin and plugin routes.
- **Must handle**:
  - All-users admin API keys accept `Api-Username: support`. `lookup_api_user` must reject a team user, or API callers bypass roles, review and attribution (FR-024).
  - DiscourseConnect matches by email and writes before login. Refuse a team user in `match_email_or_create_user`.
  - Validations are skipped by `update_columns` and `insert_all`, so layer 1 stays authoritative.
- **Alternatives considered**: Suspending or deactivating the account. Both change the public profile and stop posting.

## R4. Posting identity and privilege containment

- **Decision**: Two separate objects.
  - **Eligibility** (`TeamAccount::PostingPolicy`) answers FR-018 with the person's guardian for reading and the *unmodified* team guardian for posting.
  - **Execution** uses `TeamAccount::Persona`: a freshly loaded team `User` whose singleton overrides remove staff-derived privileges unless the person is staff. It overrides `admin?`, `moderator?`, `staff?`, `whisperer?`, `category_group_moderator?` and automatic staff group ids. `TeamAccount::ActingGuardian` wraps it: reading questions go to the person, the few allowed create and edit questions go to `PostingPolicy`, everything else to the persona.
- **Rationale**: `staff?` is consulted directly, not only through Guardian: `RateLimiter`, `NewPostManager.exempt_user?`, `PostValidator` (mentions, media, unique post, consecutive replies), `ReviewablePost`, `PostRevisor` (locks, grace size). Passing the real moderator account would give non-staff writers all of these. Singleton overrides keep `User#==` and `post.user_id` correct, and no attribute changes, so a stray `save` cannot demote the account.
- **Must handle**:
  - The persona is for writing only. Reload `post.user` before serialising, or the staff badge is missing from the response.
  - Jobs reload the post, so they see the real moderator. Three sites need the recorded person's limits: `PostAlerter` (`expand_group_mentions`, `expand_here_mention`), `Jobs::ProcessPost` (watched-word flagging), `Post#add_nofollow?`. A `TeamAccount.effective_author(post)` helper returns the persona for such posts.
  - Plugins that reload `post.user` need an audit. `discourse-policy` checks `create_policy_allowed_groups` on `post.user`, so a non-staff writer could create a policy; `discourse-ai`'s spam scanner skips staff authors.
  - `PostRevisor` and `PostCreator` advance drafts for the editor. Drafts belong to the writer, so disable that and advance the writer's draft in the service.
- **Bundled plugin audit (T041)**: every use of `post.user`, `last_editor` and post events in `plugins/` was read for checks on what the author may do.

  | Plugin | Result |
  |---|---|
  | discourse-policy | Changed: creating a policy, adding people to its group and accepting it use `TeamAccount.effective_author`. The validator already checks `acting_user`, which is the persona |
  | discourse-ai | Changed: the spam scanner, the tagger and the triage uploads use `TeamAccount.effective_author`. The AI bot does not answer posts written by a member, because it would read with the team account's access |
  | discourse-assign | Changed: assigning by mention ignores posts written by a member, because assigning is not one of the abilities in FR-021 |
  | automation | Changed: the group conditions of the post trigger use `TeamAccount.effective_author` |
  | poll, discourse-events | No change: both validate with `acting_user`, which is the persona |
  | discourse-post-voting, discourse-solved, discourse-topic-voting | No change: they check the current user, never the author of a post |
  | discourse-workflows, discourse-github, discourse-chat-integration, discourse-narrative-bot | No change: they describe or react to the author without granting anything |
  | chat | No change: `Reviewable.viewable_by` there only narrows the result to exclude chat messages |

- **Alternatives considered**: `PostCreator.new(team_user, opts)` with a stripped parameter list (leaves the `staff?` checks open); an unsaved copy with `moderator = false` (dangerous if saved); the writer as `acting_user` (applies the writer's trust level rather than the team's rules).

## R5. Content rendered with the wrong viewer's access

- **Decision**: For team posts, cook with the recorded person's id, not the team's.
- **Rationale**: `Post#markdown_options` passes `last_editor_id`, and `Oneboxer.local_topic` uses it to decide whether to expand a link in the same restricted category. `CookedProcessorMixin` does the same. With a moderator account, a writer could paste a link and read the expansion (FR-022). Hashtag lookups take a list of user ids and must be handled too.
- **Also**: Refuse a `reply_to_post_number` the person cannot see. `set_reply_info` behaves differently for whispers, which reveals them. Not-found and not-allowed return the same response.

## R6. Request surface

- **Decision**: Add `team_account_id` to `POST /posts` and `PUT /posts/:id`. When present, the controller branches at the top into `TeamAccount::CreatePost` or `TeamAccount::EditPost`, which have their own allow-list contracts. A new endpoint loads the source for editing.
- **Rationale**: `ApiKeyScope` maps scopes to `posts#create` and `posts#update`, so existing scopes keep their meaning (FR-024). The ordinary `create_params` accepts `skip_validations`, `import_mode`, `created_at`, `embed_url`, `no_bump`, `is_warning`, `whisper`, `shared_draft`, `archetype` and plugin parameters; none may reach a team post.
- **Must handle**: The ordinary composer saves topic edits through `PUT /t/:id` and then the post. A team edit sends title, tags, category and text in one `PUT /posts/:id`, so it is held or published as one unit.
- **Alternatives considered**: New routes only (existing API scopes would not apply); the `:posts_controller_create_user` modifier (runs after parameters are parsed with the person's or API's privileges).

## R7. Review before publish

- **Decision**: A new core `ReviewableTeamSubmission < Reviewable`, plus a `team_submissions` row for the writer, base version and manager approval. The team services create it before any publishing path is reached. The same type is used when the site's own rules hold a team post.
- **Rationale**:
  - `ReviewableQueuedPost` cannot represent edits, is created after the `exempt_user?` staff skip, exposes penalty and delete-user actions, and is linked to `target_created_by.pending_posts`.
  - Reviewables provide the queue, history, claims and `version` conflict check (FR-035).
  - `created_by` and `target_created_by` are serialised widely, including to webhooks. They hold the system user and the team; the writer lives only in `team_submissions`.
- **Must handle**:
  - `reviewables` has a unique index on `(type, target_id)`. Several writers may have pending edits to one post, so `target` stays empty until publication and the post id is stored in `team_submissions`.
  - `viewable_by` returns none for non-staff, non-category-moderators, then grants category moderators everything in their category. Managers need a branch; category moderators need an exclusion (FR-033).
  - `can_see_review_queue?`, `Reviewable#notify_users` and `Jobs::NotifyReviewable` must include managers, by user id and not by group, because group messages would reach writers.
  - `Reviewable#version` does not change when the *published post* changes, and grace-period edits do not change `post.version`. Compare a fingerprint of raw, title, category and tags, taken from what the approver was shown, under a row lock.
  - Approval rechecks category, topic state and the team's ability to post, but not the writer's role, because items outlive the writer.
- **Alternatives considered**: Extending `ReviewableQueuedPost` (inherits unsafe actions and every existing caller); a separate queue (FR-030 and FR-033 require the review queue).

## R8. Two approvals

- **Decision**: Store `site_hold_reason`. A non-staff manager's approval of a site-held item records `manager_approved_by` and leaves it pending. Staff approval always publishes. Site rules are evaluated on submission and again when a non-staff manager approves. Any change to the content clears a recorded manager approval.
- **Rationale**: FR-036, and the manager may edit an item in a way that newly triggers a rule.

## R9. Attribution storage

- **Decision**: `team_post_authorships` (one per post) and `team_post_edits` (append-only, one per edit). `posts.user_id`, `posts.last_editor_id` and `post_revisions.user_id` always hold the team account.
- **Rationale**: Public history reads those columns, so storing the team there makes FR-028 true by default. `PostRevisor` compares `last_editor_id`, so two writers' edits can fold into one revision; an append-only table keeps both. Custom fields are rejected because plugins and serialisers can expose them.
- **Must handle**:
  - `PostMover#create_first_post` builds a new post and copies its revisions, so authorship and edit rows must be copied too.
  - Ownership changes delete the authorship row.
  - `UserMerger` must reassign rows when a *writer's* account is merged. Usernames are never copied, so anonymising works.
  - `update_revision` may destroy an empty revision; the foreign key is nulled.

## R10. Who may see attribution

- **Decision**: One predicate, `Guardian#can_see_team_authorship?`. It is false for anonymous users **and for the system user**.
- **Rationale**: `WebHook.guardian` and other publishers serialise as the system user, which passes `is_staff?`. A staff check would put identities in every webhook payload. Webhooks add the person explicitly when `include_team_author` is set (FR-041).
- **Also**: `discourse-presence` shows who is replying. Entering the composer as the team must leave the reply and edit channels, or `@alice is typing` precedes a post by `@support` (FR-040).

## R11. Notifications

- **Decision**: Reuse the team user's `notifications` rows. `TeamAccount::NotificationFeed` filters them per viewer. Eligible managers see everything the team can. Others see only rows matched to a post by `(topic_id, post_number)`, in a non-private topic, passing `person.guardian.filter_visible_posts`, of an allow-listed type.
- **Rationale**: One row per notification makes "read for the whole team" automatic. An allow-list fails closed for new plugin types. Consolidated and badge rows have no post and are excluded, as are mentions carrying `reviewable_id`.
- **Must handle**: Live updates carry no content, and a personal message must not even signal ordinary writers, since a ping reveals it (FR-056). Counts use unread rows, not the team's shared `seen_notification_id`.

## R12. Email

- **Decision**: `Jobs::UserEmail` and `Email::Sender` refuse all mail to a team user except a new `team_notification` type. That template has no reply key, unsubscribe key or sign-in link, and carries no details for personal messages.
- **Rationale**: An allow-list at the choke point also stops digests, account emails and plugin mail. Existing templates include reply-by-email and unsubscribe keys that act on the account.
- **Inbound**: `Email::Receiver` rejects a team user resolved from the sender or from a reply key, and ignores mail carrying the team notification header. The header can be forged, but forging it only drops the forger's mail.

## R13. DiscourseHub connection

- **Decision**: Add `team_manager_id` to `user_api_keys`. A key can be created only from a switched browser session, only for the `discourse://auth_redirect` redirect, and only with `notifications`, `session_info`, `message_bus` and `push`. Eligibility is checked on every request and before every push.
- **Rationale**: `read` and `write` would make it a general-purpose key (FR-049). `one_time_password` would create a direct sign-in (FR-008), so it is dropped from the grant. Switching in the app happens in its web view, from the manager's own session.
- **Dependency**: The Mobile team must confirm that the app accepts a grant without `one_time_password`. The app's source is not in this repository.

## R14. Feature setting

- **Decision**: Ordinary settings: `enable_team_accounts` (default false) and `max_team_accounts` (default 10). GA flips the default.
- **Rationale**: The upcoming-changes framework auto-promotes at beta by default (`promote_upcoming_changes_on_status: "beta"`), which contradicts "off by default during beta", and it allows per-group enablement that makes no sense for account locks.

## R15. Metrics (FR-065)

- **Decision**: An admin-only report built from aggregates over the new tables.
- **Rationale**: Public site statistics would expose team size. Counts and medians contain no writer identity.
