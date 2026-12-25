# Research: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Each entry gives the decision, the rationale, and the alternatives considered. Existing code paths are cited as `path:line` in the Discourse checkout at the time of planning. Where a decision depends on an unverified behaviour it is marked **spike**, and the named task must verify it before dependent work starts.

Decisions the reviewer may want to change are gathered in "Decisions taken without a product answer" at the end.

---

## R-1: Where the feature lives

**Decision**: Implement in Discourse core, behind `enable_team_accounts` (default off) and `max_team_accounts` (default 10). Not a plugin.

**Rationale**: The feature changes sign-in refusal (`lib/auth/default_current_user_provider.rb`, `app/controllers/session_controller.rb`), session issuance, post creation and editing (`lib/post_creator.rb`, `lib/post_revisor.rb`), the guardian (`lib/guardian/post_guardian.rb`), review visibility (`app/models/reviewable.rb`) and the user-facing composer and user menu. Plugins can hook some of these, but the auth and token exchange are core-only, and the spec requires that anonymous mode is unchanged.

**Alternatives considered**:
- *Plugin (`plugins/discourse-team-accounts`)*: rejected. The plugin registry does not expose the token-exchange or the `log_on_user` refusal point, so it would have to prepend core classes, which makes the switch path fragile across core upgrades.
- *Upcoming change instead of a plain setting*: deferred. The spec says the feature is off during beta and on at GA. A plain site setting satisfies that. If product wants per-site GA rollout, the `discourse-upcoming-changes` skill can wrap the same setting later without schema change.

---

## R-2: Team account identity and the link to a group

**Decision**: A team account is an ordinary `users` row, converted in place, with a `team_accounts` row (`user_id` unique, `group_id` unique). Writers are `group_users` members of `group_id`; managers are `group_users` rows with `owner = true`.

**Rationale**: FR-002 requires identity, history and badges to be unchanged, which in-place conversion gives for free. FR-007 and FR-008 require group membership features to work unchanged, so membership must remain the group's own `group_users` data rather than a parallel table. `Group#add_owner` (`app/models/group.rb:964`) and `GroupUser` (`app/models/group_user.rb`) already define owner semantics.

**Alternatives considered**:
- *Separate team membership table*: rejected. It would duplicate membership and break FR-008, and it would need its own sync with the group's membership requests and email-domain automatic membership.
- *Flag on `users` (`team_account` boolean)*: rejected in favour of a link table, because the link must be unique per group and carries settings (review flag, categories) that do not belong on `users`.

---

## R-3: Sign-in refusal for team accounts (FR-003, FR-004)

**Decision**:
1. Refuse at each entry point with the existing invalid-credentials response: password sign-in (`SessionController#create`, `app/controllers/session_controller.rb:390`), email login, social login and DiscourseConnect.
2. Defence in depth: `DefaultCurrentUserProvider#log_on_user` (`lib/auth/default_current_user_provider.rb:370`) raises `Discourse::InvalidAccess` for a team account unless the call comes from the team switch (`opts[:team_switch_exchange]`). This mirrors the existing line `raise Discourse::InvalidAccess if !opts[:anonymous_mode_exchange] && user.anonymous_shadow?` at the top of the same method.
3. Conversion clears `password_hash`, second-factor methods and replaces the primary email (`UserEmail`) with a non-deliverable address using the same pattern as shadow accounts (`app/services/anonymous_shadow_creator.rb:33`).

**Rationale**: The `log_on_user` guard is the single choke point every login path goes through, so it covers any entry point the enumeration misses. The per-entry refusal gives the user a clean message rather than a generic error.

**Alternatives considered**:
- *Only per-entry checks*: rejected. A new login path would silently bypass the rule.
- *Only `log_on_user`*: rejected. It produces an unfriendly error after a password has been verified, and it does not clear credentials.

---

## R-4: Ending sessions on conversion (FR-003, edge case "converted while password sessions active")

**Decision**: Conversion ends all of the account's sessions inside the conversion transaction, using the existing revocation path (`User#revoke_all_auth_tokens` or the equivalent `UserAuthToken` destroy used by password change). **Spike** to confirm the exact method name and that it does not run the `log_out_strict` branch used for browser logout (`default_current_user_provider.rb:603`).

**Rationale**: Reusing the existing revocation keeps session semantics consistent with password change, which is the closest existing analogue.

**Alternatives considered**: Directly deleting `user_auth_tokens` rows was rejected because it skips the logging and retired-token handling that the revocation path performs.

### R-4 spike outcome

- **Method**: `User#revoke_family_sessions!` (public, `app/models/user.rb`). It runs under the credential lock, then calls the private `revoke_credentials!`, which destroys the account's `UserAuthToken` rows (and those of its anonymous shadows), revokes shadow API keys and deletes push subscriptions. Password change reaches the same `revoke_credentials!` through `with_password_change_revocation`, so the conversion uses the same token-destroy path. There is no `revoke_all_auth_tokens` method.
- **Not the `log_out_strict` branch**: that branch is in `DefaultCurrentUserProvider#revoke_browser_login` (`lib/auth/default_current_user_provider.rb`, around line 603). It runs only when the signed-in browser logs itself out. Password change does not run it, and `revoke_family_sessions!` is not that branch. The branch calls it, not the other way round.
- **Conversion usage**: call `user.revoke_family_sessions!` inside the conversion transaction, then `user.logged_out` after commit so open tabs drop the session (the same pair as `Admin::UsersController#log_out`).

---

## R-5: Switching: the token exchange (FR-024 to FR-028, SC-005, SC-006)

**Decision**: Reuse the anonymous-mode exchange.

- *Switch in*: the manager's current token is the source. `TeamAccounts::SwitchTo` calls `log_on_user(team_user, session, cookie_jar, team_switch_exchange: manager, remember: <manager's remember setting>)`. This creates a successor token for the team user, retires the manager's token into `retired_user_auth_tokens`, and points the existing `anonymous_mode_sessions` link row (same id as the manager's device) at the successor, so the browser's login ID is unchanged. The manager's other devices are not touched (SC-006).
- *Switch back*: `TeamAccounts::SwitchBack` exchanges the team token back to a successor for the manager, using the same link row, so the device ID stays the manager's.
- *Per-request validation*: in `DefaultCurrentUserProvider#current_user`, after the token lookup, if the token's link row has a `master_user_id` that differs from the token's user, and that master is no longer an owner of the team group (or the team feature is disabled), the request is treated as a switch-back: the link is exchanged back to the manager and the request continues as the manager. This satisfies the edge case "returned to their own account" and SC-005 on every request, including API calls, because it is in the auth provider.

**Rationale**: `AnonymousModeSession.exchange!` (`app/models/anonymous_mode_session.rb:12`) already solves retirement, cookie-replacement marks (`retire_exchanged_session!`, `default_current_user_provider.rb:627`), the stable device ID and push-subscription transfer. The browser login-ID helpers (`with_login_id`, `revoke_login!`, `user_auth_token.rb:25` and `:193`) already key on this table. Reusing it means the switched session automatically inherits logout, device revocation and the sessions list.

**Alternatives considered**:
- *A new `team_switch_sessions` table*: rejected, see Complexity Tracking in plan.md. It would duplicate five call sites on the auth path.
- *Impersonation (`UserAuthToken#impersonated_user`, `user_auth_token.rb:62`)*: rejected. Impersonation is staff-only, has a time limit (`experimental_impersonation_time_limit_minutes`), and sets `is_impersonating`, which the spec does not want. The spec explicitly replaces the impersonation workaround.
- *Using the team account's password or a shared API key*: rejected. Violates FR-004.

**Consequences to note in tasks**:
- The manager's device list (`UserAuthToken.for_device_list`, `user_auth_token.rb:168`) will show the switched login, because it includes `anonymous_mode_sessions` rows where `master_user_id` is the manager. This is wanted: the manager can revoke it. The row must be labelled as a team login, not an anonymous one.
- `User#anonymous?` (`app/models/user.rb:1748`) and `lock_credential_identity` (`app/models/user.rb:2291`) key on `anonymous_users` (shadow rows), not on `anonymous_mode_sessions`, so team switching does not trigger anonymous behaviour. A unit test must assert this.
- **Spike (R-5a)**: confirm that `remember` is carried through `log_on_user` for the switched token, so FR-027 "remember me" holds. Confirm `UserAuthToken.enforce_session_count_limit!` (`default_current_user_provider.rb:387`) does not end the manager's own sessions when the switch adds one.
- **R-5a spike outcome**: see the "R-5a spike outcome" section below.

---

## R-6: Posting as the team (FR-010 to FR-013, SC-002)

**Decision**: `TeamAccounts::CreatePost` runs `PostCreator.new(team_user, opts.merge(team_writer: writer))`. The creator is the team user, so `Guardian`, trust level, rate limits, slow mode and notifications all apply to the team (FR-011, FR-012). The `team_writer` option is new; when present, `PostCreator` inserts a `team_post_authorships` row inside the same transaction as the post.

Before creation, the service checks:
- `writer` is a member of the team group (`Group#users` membership, not cached).
- the category is one of the team's categories, for the picker and for new topics (FR-010). For replies to an existing topic outside team categories, the server accepts only if `Guardian.new(team_user).can_create_post?(topic)` (FR-013 and the edge case).
- the team is not suspended.

The composer offers the team as an author only when the topic's category is a team category and the user is a writer (SC-002: one extra selection). The choice is remembered per topic in local storage only (spec Assumptions, picker memory).

**Rationale**: Creating the post as the team user is the only way to satisfy "counts toward the team account" and "subject to the team account's permissions" without special cases in the post pipeline. The writer is recorded separately, so every post-related query keeps working.

**Alternatives considered**:
- *Create as the writer and reassign `user_id` afterwards*: rejected. Two writes, a window where rate limits and notifications are wrong, and it breaks `acting_user` semantics.
- *`skip_guardian: true`* as used by review approval (`app/models/reviewable_queued_post.rb:133`): rejected for direct posting. The team guardian must run, because the team account's own permissions decide (FR-011).

---

## R-7: Editing as the team (FR-014 to FR-017, FR-022)

**Decision**: For a post whose `user_id` is a team account, a writer or manager calls `PostRevisor#revise!(writer, fields, guardian: team_user.guardian)`. The existing `opts[:guardian]` hook (`lib/post_revisor.rb:286`) lets the team guardian decide edit permission (FR-015). The revision row records `user_id = writer` (FR-017). `post.last_editor_id` is set to the team account for everyone (R-14).

Edits to team posts never go to the review queue. `lib/post_revisor.rb:444` calls `ReviewablePost.queue_for_review_if_possible(@post, @editor)`, which must be skipped for team posts (FR-022). Small edits within the grace period fold into the post as usual.

The edit form raw text (FR-016) is served by the existing post raw endpoint, with the permission check extended to team writers via `Guardian.new(team_user).can_edit_post?`, not `can_see_raw`.

**Rationale**: `PostRevisor` already distinguishes the editor from the post owner (`@editor`, `@post.acting_user`) and already takes a guardian override. This reuses the edit rules and the revision history without a new edit pipeline.

**Alternatives considered**: Making the writer the owner of the edit by moving `post.user_id` to the writer was rejected because it breaks FR-011 and the post's authorship.

---

## R-8: Review before publish (FR-018 to FR-023)

**Decision**:
- Team setting: `team_accounts.review_before_publish` (boolean, default false). Changed by managers and staff through the team settings endpoint, recorded in `UserHistory` (FR-043).
- Holding: register a `NewPostManager.add_handler` (`lib/new_post_manager.rb:33`) with a priority that runs only when the post has `team_writer` and the team has review on, and the writer is not a manager. The handler creates a `ReviewableQueuedPost` with `target_created_by` = team user and payload holding `raw`, `topic` options and `team_writer_id`, and returns the existing queued result so the writer gets the usual "queued" response.
- Approval: `ReviewableQueuedPost#perform_approve_post` (`app/models/reviewable_queued_post.rb:121`) already calls `PostCreator.new(target_created_by, opts)`. It needs `team_writer` added from the payload so the authorship is recorded (FR-020). The post is published at approval time, not at submission (FR-020).
- Who can see and act: widen `Reviewable.list_for` (`app/models/reviewable.rb:622`) with one `OR` branch for reviewables whose `target_created_by_id` is a team account the user owns (managers), in addition to the existing moderator and category-moderation branches. Writers are group members but not owners, so they do not see the queue (FR-019). Staff already see everything.
- Manager posts publish immediately (FR-021): the handler is skipped when the writer is an owner of the group.
- Edits are never queued (R-7). Turning review off leaves held items in place (FR-023); they are approved or rejected by managers or staff only.
- Rejection notifies the writer (spec Assumptions): the existing `reject_post` path (`reviewable_queued_post.rb:196`) notifies `target_created_by` (the team), so the writer notification is a new `Notification` to the writer with a team-scoped title. Tasks decide the exact type.

**Rationale**: Reusing `ReviewableQueuedPost` and the approval path gives moderation UI, history, claim and notes for free. The visibility branch is the only widening, and it is limited to team managers.

**Alternatives considered**:
- *Setting `reviewable_by_group_id` to the team group*: rejected. `reviewables.reviewable_by_group_id` is an ignored column (`app/models/reviewable.rb:12`), and group visibility would expose the queue to writers as well as managers (FR-019).
- *A separate team queue table*: rejected. It duplicates the moderation UI and history.

---

## R-9: Group lifecycle edge cases

**Decision**: Refuse to destroy a team group while a team account is linked to it. The admin must revert the team account first. This departs from the spec's edge case "A team group is deleted", which allows deletion and then says writers can still post. A deleted group has no members, so writers cannot be enforced, so the spec case is not coherent. Emptying a group of owners is allowed; the team then has no managers, which is the edge case the spec describes.

**Rationale**: Keeping the link valid avoids a team account with no group, which would have no writers or manager rules and could not be enforced under FR-009.

**Alternatives considered**: `ON DELETE SET NULL` on `team_accounts.group_id` was rejected because it leaves a converted account with no authority model at all.

**Flagged for product**: the spec's edge case wording differs from this decision. The reviewer should confirm before tasks.

---

## R-10: Attribution visibility (FR-035, FR-036, FR-037; spec Assumptions "Attribution visibility")

**Decision**:
- Writer is visible to team managers, team writers and staff, regardless of the group's member-list setting (spec decision, G2). Implemented as `Guardian#can_see_team_writer?(post)` (new, in `lib/guardian/team_account_guardian.rb`): true for staff, or for a user who is a member of the post's team group.
- `PostSerializer` adds `team_written_by` only when that guardian check passes.
- The group's Team tab data (writers, managers, categories, review setting, recent team posts with writers) is served by a new endpoint, guarded by the same check.

**Rationale**: Keeps the writer out of community responses at the serializer level rather than by hiding it in the frontend, which an API consumer could still read.

**Alternatives considered**: Using the group's `members_visibility_level` was rejected, because the spec says the group's member-list setting is not changed at conversion and must not expose writers.

---

## R-11: Notifications: Team tab and badge (FR-030 to FR-032)

**Decision**:
- Team notifications are ordinary `Notification` rows for the team user. The Team tab lists them through a team-scoped endpoint guarded by `Guardian#can_access_team_notifications?(team)` (members of the team group).
- Mark as read: a team-scoped endpoint updates the team's rows, so every writer and manager sees them as read (FR-031).
- Badge: `User#all_unread_notifications_count` (`app/models/user.rb:796`) adds the team user's unread count for each team the user belongs to (FR-032). The count is computed once per request and capped using the existing `MAX_UNREAD_NOTIFICATIONS` logic.

**Rationale**: Reusing `Notification` keeps title and excerpt rendering identical (FR-030) and avoids a second notification store.

**Alternatives considered**: Copying team notifications into each writer's own rows was rejected. It would need fan-out on every notification and would not sync read state (FR-031).

---

## R-12: DiscourseHub mobile switching (FR-026 to FR-029) **spike**

**Decision (direction)**: Switching works in the app through a team-scoped user API key minted by the existing user API key flow (`app/controllers/user_api_keys_controller.rb`) for the team user, linked to the manager's key, and revoked on the same per-request ownership check as R-5. Connecting the team account to the app (FR-026) reuses the existing hub registration path (`lib/discourse_hub.rb`).

**Rationale**: The app authenticates with user API keys, not cookies, so the cookie exchange in R-5 does not reach it. The user API key path is the app's own session mechanism.

**R-12 spike outcome: fails as-is.** The key model has no field that can name a master. `user_api_keys` holds `user_id`, `key_hash`, `expires_at`, `revoked_at`, `last_used_at`, `push_url` and the client association, and the `user_api_key` lookup in `default_current_user_provider.rb` reads only `user_id` through the key. Minting a team-scoped key for the team user is possible through the existing `UserApiKey` and `UserApiKeyScope` models, but the link to the manager needs a new table. The table was added as `team_user_api_key_links` (`db/migrate/20261223130000_create_team_user_api_key_links.rb`, described in `data-model.md`), and the switch service and per-request check use it (T090, T091). The web switch (T071 to T089) does not depend on it.

**Risk**: The per-request ownership check must run on the user-API-key lookup as well (`default_current_user_provider.rb`, the `user_api_key` branch), not only on cookie tokens. Whether the existing key model can carry a master link without a new table is unverified.

**Spike task**: confirm the key model and lookup path can hold the master link; if not, add `team_user_api_key_links` in the data model. Must complete before the DiscourseHub tasks start. Not blocking for the web flow.

---

## R-5a spike outcome

- **`remember`**: there is no per-login remember option in this codebase. `log_on_user` takes no remember flag, and the cookie lifetime comes from `SiteSetting.persistent_sessions` and `maximum_session_age` for every login. The switched cookie therefore has the same lifetime as the manager's own login, so FR-027 holds without passing a remember value. `TeamAccounts::SwitchTo` does not pass `remember:`.
- **Session count limit**: `log_on_user` runs `enforce_session_count_limit!` for the user it logs on. A switch-in runs it for the team user, so only team-user tokens beyond the 60 most recent are removed. The manager's source token is destroyed by the exchange and no manager token is added, so the manager's other sessions are not touched. A switch-back runs it for the manager after the exchange has replaced the source, so the manager's count is unchanged. Known effect: with more than 60 active switched logins for one team, the oldest of them can be ended by the team account's own limit.

---

## R-13: Team notification email (FR-033) **spike**

**Decision**: When the team group has an `incoming_email` (`app/models/group.rb:63`), team notification emails are sent to that address via the existing `Jobs::UserEmail` `to_address` argument (`app/jobs/regular/user_email.rb:53`). When there is none, no team email is sent and in-site notifications continue (spec edge case).

**Rationale**: `to_address` already overrides recipients. The team user's own email is non-deliverable after conversion (R-3), so it cannot be used.

**Spike task**: confirm that the notification mailers (`UserNotifications`) honour `to_address` for `user_notification` types, and that the team user's `email_messages_level` setting gates the emails. Set the team user's notification defaults at conversion.

**R-13 spike outcome: `to_address` is honoured, but the gate is not `email_messages_level` for most types.**
- `Jobs::UserEmail#send_user_email` builds the message with `UserNotifications.public_send(type, user, ...)` and then sets `message.to = to_address` (`app/jobs/regular/user_email.rb`, after `message_for_email`). The mailer itself does not choose the recipient, so this override applies to every notification type. `Email::Sender` then checks `message.to` for blank and invalid values, so it sends to the override.
- The mailer does not gate sending. Gating is in `NotificationEmailer` (`app/services/notification_emailer.rb`): mention, reply, like and similar types are gated by the user's `email_level` (`enqueue`), and only private messages are gated by `email_messages_level` (`enqueue_private`). The job repeats the `email_level` check for the read and seen-recently rules.
- Consequence: the spec's premise that `email_messages_level` gates team mention emails holds only for private messages. Conversion therefore sets both `email_level` and `email_messages_level` to only-when-away, and disables digests. Only-when-away keeps the read check, so a team notification read in-site before the send window is not emailed, and the team never logs in, so `last_seen_at` is empty and the seen-recently rule does not suppress it.
- Without `to_address` the team user's primary address is the reserved `.invalid` address from conversion (R-3), so the job must route team mail to the group's `incoming_email` and skip when it is unset (T116).

---

## R-14: Writer leakage audit (FR-035) **spike**

**Decision**: Treat the following as the leak list, to be checked by tests and by reviewing each serializer and endpoint:

| Surface | Risk | Mitigation |
|---|---|---|
| `PostSerializer` `last_editor` / last-edited-by (`app/serializers/post_serializer.rb`, `can_view_edit_history` at line 498) | Writer becomes "last edited by" | Set `last_editor_id` to the team account for team posts (R-7); keep the writer only in `post_revisions.user_id` |
| Post revision list and `show_revision` (`app/controllers/posts_controller.rb:553`) | Revision shows the writer | Mask `user` in revision responses for non-team viewers |
| `UserAction` rows (`app/models/user_action.rb:5` `acting_user`) | Writer appears as actor on the team's activity or the writer's activity | Record team as acting user for team posts; no writer in `UserAction` |
| Webhook post payloads (`app/serializers/web_hook_post_serializer.rb`) | Writer exposed to API consumers | Include `written_by` only when the consumer's access includes the writer's visibility (FR-038) |
| Notifications for the team | Display of writer in mention or reply data | Team notifications never carry the writer |
| Search, directory, user cards | The writer's own profile counts posts | Team posts counted on the team account, not the writer |
| Drafts and `DraftSequence` | Writer's drafts keyed on writer | Drafts remain the writer's (private to writer); the post is created from them as the team |

**Spike task**: run the audit with a request spec that fetches a team post as an anonymous user, a normal user, a team writer, a manager and staff, and asserts the writer name appears only for the last three.

---

## R-15: Team account limit and settings

**Decision**: `max_team_accounts` (default 10) is checked inside the conversion service under a row lock on the site-level count. `enable_team_accounts` (default false) gates every entry point, including the per-request switch check (switching ends if the setting is turned off).

**Rationale**: Matches FR-042 and the spec's edge case for the cap.

---

## R-16: Frontend approach

**Decision**:
- Composer author picker: a small component under `frontend/discourse/app/components/composer/` built from ui-kit primitives (`d-*`), reading the user's team memberships from the current-user payload. No FormKit needed for the picker; it is a control, not a form.
- Team settings (review toggle, categories) and the admin convert/revert forms use FormKit (`frontend/discourse/app/form-kit`) and the admin page header patterns (`discourse-admin-ui` skill).
- Switch banner and "Switch to" menu entry: `frontend/discourse/app/components/user-menu/` with a `team-account` banner component.
- Team tab on the group page: new route under `frontend/discourse/app/routes/group*` and a component under `components/team-account/`.
- Styles: BEM and the existing colour custom properties (`discourse-writing-html-css` skill).
- Strings: sentence case, placeholders, no split strings (`CLAUDE.md`).
- Types: platform-level pieces (the switch state service, if any) in TypeScript; business components in JavaScript, per `CLAUDE.md`.

**Rationale**: Uses only the repo's existing frontend conventions. No new npm dependency, so no `load-*` wrapper is needed.

---

## R-17: Response codes and HTTP surface

**Decision**: Follows `CLAUDE.md`:
- Convert: `POST /admin/users/:user_id/team-account` returns `201` with the team account (creates a resource).
- Revert: `DELETE /admin/users/:user_id/team-account` returns `204`.
- Settings update: `PUT /team-accounts/:id` returns `200` with the team account (returns modified data).
- Switch in: `POST /team-accounts/:id/session` returns `201` (creates a login) with the team user JSON and sets the cookie.
- Switch back: `DELETE /team-accounts/session` returns `204`.
- Team notifications mark-as-read: `PUT /team-accounts/:id/notifications/read` returns `204`.
- Team tab data: `GET /g/:name/team.json` returns `200`.
- Posting and editing as team use the existing `POST /posts.json`, `POST /t.json` and `PUT /posts/:id.json` with `team_account_id` where needed (see contracts).

Full contracts are in [contracts/](./contracts/).

---

## Decisions taken without a product answer

These are decisions the spec left open or that this plan resolves on its own. The reviewer should confirm them before tasks:

1. **Core, not plugin** (R-1).
2. **Reuse `anonymous_mode_sessions` for switched logins** rather than a new table (R-5). Rename deferred.
3. **Group destruction refused while backing a team account** (R-9). This departs from the spec's edge-case wording.
4. **Per-request switch-back on lost ownership** (R-5): the request continues as the manager, not as a logout.
5. **Team notification email only to the group's incoming address** (R-13), per FR-033.
6. **Team tab shows writers to team members and staff regardless of the member-list setting** (R-10), per the spec's G2 decision.
7. **Team setting default for review is off** (R-8).
8. **Admin conversion requires one team group and an explicit list of categories** (may be empty, which means no posting until categories are added).

## Open spikes (blocking only their own tasks)

| ID | Question | Blocks |
|---|---|---|
| R-5a | `remember` and session-count limit behaviour for the switched token | Switching tasks |
| R-4 | Exact session revocation method used by password change (resolved, see R-4 spike outcome) | Conversion tasks |
| R-12 | Team-scoped user API key for DiscourseHub switching | DiscourseHub tasks only |
| R-13 | `UserNotifications` honours `to_address` and `email_messages_level` | Team email tasks only |
| R-14 | Writer leakage audit passes | Attribution tasks (must pass before release) |

## R-14 audit outcome

Audit run in Phase 10 (T121) by reading code only. `spec/requests/team_accounts_leakage_spec.rb` was not executed (no Ruby here).

**Checked, no writer reaches a community viewer:**

- `last_editor` / last-edited-by: `PostRevisor` sets `last_editor_id` to the team account for team edits (`lib/post_revisor.rb`). `PostSerializer` has no writer field.
- Revisions: `PostRevisionSerializer` masks `username`, `display_username`, `acting_user_name`, `avatar_template` and `user_changes` through `revision_user` and `masks_team_writer?`. `show_revision` and the latest revision use this serializer.
- `UserAction`: topic and reply rows use the team account's id (`app/services/user_action_manager.rb`). Edit rows take their acting user from the notification, which `Jobs::Regular::NotifyPostRevision` sets to the team account.
- Notification payloads: edit notifications name the team account. Team notifications are served only to members and staff (`TeamAccountsController#notifications`).
- Notification mail: `UserNotifications` replaces the stored original username with the post author's for team recipients. Team mail goes to the group's incoming address.
- Webhooks: `written_by` is added only when the explicit consumer's guardian can see the writer. Payloads built with the system guardian omit it. Edit events name the latest revision's editor.
- Held posts: `team_writer` on the reviewable is returned only when `can_review_team_post?` (managers and staff). Writers cannot act on them.

**Fixed in this pass:** nothing. No leak was found that a minimal change could fix without a product decision.

**Open, needs a product decision:**

- Group member list (`GroupsController#members`). The team group's members are its writers. If the group's member list is public (FR-044 keeps the setting), anonymous viewers see the writers. This is the open question already recorded in `spec.md` (Attribution visibility). It is not changed here because it alters FR-008 browsing behaviour for team groups.

**Not traced in this pass (unverified):**

- Search results and user cards. Reasoned to use the post's `user` (the team account), but no code path was traced end to end and no test covers them.
- Draft and `DraftSequence` behaviour, which is writer-private by design.

**Observed, not changed:** `BasicReviewableQueuedPostSerializer#team_writer` calls `writer.id` without a nil check. A deleted writer would raise for reviewers. This is a robustness issue, not a leak.

## Quickstart verification

Mapping of `quickstart.md` scenarios to automated checks, done by grep in Phase 10 (T124). Nothing here was executed. "Exists" means the check is in the repository. Status of each run is unknown until someone runs it.

| Scenario | Automated check (exists) | Gap |
|---|---|---|
| 1 Convert and revert | `spec/services/team_accounts/convert_spec.rb`, `spec/services/team_accounts/revert_spec.rb`, `spec/requests/admin/team_accounts_controller_spec.rb` (group already linked, already a team account) | Password-sign-in refusal is in `spec/requests/session_controller_team_spec.rb`. The password reset to a new address after revert (step 5) has no test. Admin UI conversion has no frontend test. |
| 2 Writer posts as the team | `spec/lib/post_creator_team_spec.rb`, `spec/requests/posts_controller_team_spec.rb`, `spec/services/team_accounts/create_post_spec.rb` (post count, closed topic), `frontend/discourse/tests/integration/components/composer/team-author-picker-test.gjs` (offer by category, not for non-members), `frontend/discourse/tests/integration/components/post/team-written-by-test.gjs`, `spec/requests/team_accounts_leakage_spec.rb` (anonymous view) | None of these is a system spec. `spec/system/team_accounts_spec.rb` (named in quickstart) does not exist. |
| 3 Edit a team post | `spec/lib/post_revisor_team_spec.rb`, `spec/requests/posts_controller_team_edit_spec.rb` (raw text, locked post refused), `spec/requests/team_accounts_leakage_spec.rb` (revision editor, last editor) | Staff view of the revision editor is covered by the leakage spec. |
| 4 Review before publish | `spec/lib/new_post_manager_team_spec.rb`, `spec/models/reviewable_queued_post_team_spec.rb`, `spec/requests/reviewables_controller_team_spec.rb` (writers cannot list or act) | No spec found that anonymous visitors cannot see held posts (SC-004). Step 2 of this scenario is a gap. |
| 5 Switch into the team | `spec/requests/team_accounts_switch_spec.rb`, `spec/services/team_accounts/switch_to_spec.rb` (other sessions kept), `spec/lib/auth/default_current_user_provider_team_spec.rb` (removal of ownership), `spec/models/user_auth_token_team_spec.rb` (`started_by`), `spec/requests/team_accounts_switched_settings_spec.rb`, `frontend/discourse/tests/integration/components/user-menu/switch-to-team-test.gjs`, `frontend/discourse/tests/acceptance/team-accounts-test.js` (banner, switch back) | Avatar change while switched (step 3) is not asserted by any spec. |
| 6 Team notifications | `spec/requests/team_accounts_controller_spec.rb` (list, read, 404 for non-members), `spec/models/user_team_notifications_spec.rb` (badge count), `frontend/discourse/tests/integration/components/user-menu/team-notifications-test.gjs` | None noted. |
| 7 Group Team tab | `spec/requests/groups_controller_team_spec.rb`, `frontend/discourse/tests/integration/components/team-account/group-team-tab-test.gjs` (including the Team tab offered only to members and staff) | None noted. |
| Leakage audit (R-14) | `spec/requests/team_accounts_leakage_spec.rb` | Group member list is not covered (see R-14 audit outcome). |
| Feature gate (all endpoints) | `spec/requests/team_accounts_feature_gate_spec.rb` (added in T120) | None noted. |

Lint step: `bin/lint --fix --recent` was not run (see T125 in `tasks.md`).
