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

**Risk**: The per-request ownership check must run on the user-API-key lookup as well (`default_current_user_provider.rb`, the `user_api_key` branch), not only on cookie tokens. Whether the existing key model can carry a master link without a new table is unverified.

**Spike task**: confirm the key model and lookup path can hold the master link; if not, add `team_user_api_key_links` in the data model. Must complete before the DiscourseHub tasks start. Not blocking for the web flow.

---

## R-13: Team notification email (FR-033) **spike**

**Decision**: When the team group has an `incoming_email` (`app/models/group.rb:63`), team notification emails are sent to that address via the existing `Jobs::UserEmail` `to_address` argument (`app/jobs/regular/user_email.rb:53`). When there is none, no team email is sent and in-site notifications continue (spec edge case).

**Rationale**: `to_address` already overrides recipients. The team user's own email is non-deliverable after conversion (R-3), so it cannot be used.

**Spike task**: confirm that the notification mailers (`UserNotifications`) honour `to_address` for `user_notification` types, and that the team user's `email_messages_level` setting gates the emails. Set the team user's notification defaults at conversion.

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
| R-4 | Exact session revocation method used by password change | Conversion tasks |
| R-12 | Team-scoped user API key for DiscourseHub switching | DiscourseHub tasks only |
| R-13 | `UserNotifications` honours `to_address` and `email_messages_level` | Team email tasks only |
| R-14 | Writer leakage audit passes | Attribution tasks (must pass before release) |
