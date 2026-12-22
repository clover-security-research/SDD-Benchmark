# Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. Nobody was available to answer questions, so each decision was made from the spec, the PRD goals it cites (G1–G4), and the current code. Code references are `path:line` at the time of writing.

---

## R1. Core feature or plugin?

- **Decision**: Build in **core** (`app/`, `lib/`, `frontend/discourse/`), behind the `enable_team_accounts` site setting.
- **Rationale**: The feature has to change code paths that plugins cannot reach cleanly. These include the single login choke point `log_on_user` (`lib/current_user.rb:17`, `lib/auth/default_current_user_provider.rb:370`), the per-request token checks in `DefaultCurrentUserProvider`, the session-exchange machinery (`AnonymousModeSession.exchange!`), `Reviewable.viewable_by` (it has no filter hook), the `PostRevisor` editor recording, and `Notification::Feed`. The spec's Assumptions also say the feature reuses these core concepts.
- **Alternatives considered**:
  - A bundled plugin (`plugins/discourse-team-accounts`): it would need new core hooks at roughly eight sites anyway, and security checks would end up split between core and plugin.
  - The existing `:posts_controller_create_user` modifier: it swaps the author but loses the real writer and does nothing for edits, review, or switching.

## R2. How "acting as the team" is authorised without passing on moderation powers (FR-014, FR-015, spec decision 1)

- **Decision**: Add a new `Guardian::TeamActing` (`lib/guardian/team_acting.rb`), a `Guardian` subclass. Its `user` is the team account and it also holds `writer` (the real user).
  - It delegates exactly these predicates to the team account's normal guardian: `can_create_post_on_topic?`, `can_create_topic_on_category?`, `can_edit_post?` and `can_edit_topic?` (edit time limits, grace period, locked check), plus the rate-limit and slow-mode inputs.
  - It caps every privilege predicate (`is_staff?`, `is_moderator?`, `is_admin?`, `can_moderate?`, `is_category_group_moderator?`, `can_create_whisper?`, `can_see_whispers?`, `can_see_deleted_posts?`, `can_see_private_messages?`) at what the writer has, so each returns `super && writer_guardian.same?`.
  - Before any team guardian is consulted, `TeamAccounts::ActingContext` runs three **pre-checks** with the writer's own guardian:
    1. The writer can see the topic or category.
    2. The category is one of the team categories (create only; edit-as is allowed after a move per US3-6).
    3. The topic is not a PM and the post is not deleted, not a whisper, and authored by the team account (edit).
- **Rationale**:
  - `PostCreator` already accepts `opts[:guardian]` (`lib/post_creator.rb:97`), and `PostRevisor#revise!` accepts `opts[:guardian]` (`lib/post_revisor.rb:276-292`). So one guardian object can carry the "team posting rights, writer-capped privileges" policy into both without forking either class.
  - FR-011 requires staff writers for staff team accounts. So capping privileges at the writer never removes a power the spec grants, such as moderator-team replies to closed topics, because the writer is staff in that case too.
  - TL4 or category-based abilities ("categories the writer's own trust level doesn't reach") still come from the team guardian.
- **Alternatives considered**:
  - Run everything as `Guardian.new(team_user)`, the literal PRD reading. Rejected by spec decision 1.
  - Hand-check every opt (whisper, pin, auto-close) in the controller. Rejected as brittle; the guardian is consulted everywhere already.
- **Decided ambiguity**: For locked posts, `can_edit_post?` refuses non-staff. With the cap, a staff team account edited by a staff writer may edit locked posts, and anyone else is refused. This matches "the same as it would be for the team account" whenever FR-011 holds.

## R3. Authorship records: custom fields or tables? (FR-026, FR-017, FR-027)

- **Decision**: Use two dedicated tables.
  - `team_post_authors` has one row per post created as a team, holding `post_id`, `team_account_id` and `writer_id`.
  - `team_post_revision_authors` has one row per revision made as a team, holding `post_revision_id` and `writer_id`.
- **Rationale**:
  - Post custom fields are allow-listed to topic views by name (`TopicView.add_post_custom_fields_allowlister`, `lib/topic_view.rb:97`) and flow into generic serializers. A typed table with a guardian-gated serializer attribute is easier to keep private (FR-027).
  - The Team tab needs "recent team posts with writer", which is an indexed join on `team_account_id, created_at`.
  - A separate table also leaves the hot `post_revisions` table unchanged.
- **Alternatives considered**:
  - `posts.writer_id` and `post_revisions.writer_id` columns: they widen hot tables for a feature used by at most 10 accounts per site.
  - Post custom fields: privacy and query concerns, as above.

## R4. Grace-period folding between different writers (FR-017, FR-020)

- **Decision**: For edit-as, `PostRevisor` gets a `team_writer:` option.
  - When set, the revisor writes a `team_post_revision_authors` row in the revision transaction.
  - It forces a new version when the latest revision's team writer differs from `team_writer`, or the latest revision has no team writer.
  - Edits by writers of a review-enabled team never reach `PostRevisor` directly; they become `ReviewableTeamPostEdit` items (R6). So no folding rule can publish an unreviewed change.
- **Rationale**: `should_create_new_version?` (`lib/post_revisor.rb:480-496`) folds when `last_editor_id == editor.id`. All team edits share the team user id, so Alice's edit would otherwise silently merge into Bob's revision and lose attribution.
- **Alternatives considered**: Always `force_new_version` for team edits. This creates a revision for every save, even one person's typo fixes, which is noisier than core behaviour.

## R5. Review before publish: new posts (FR-020, FR-021)

- **Decision**: Register a `NewPostManager.add_handler` (high priority) in core, in `lib/team_accounts/new_post_handler.rb`.
  - It fires when the manager args carry a resolved team acting context, the team has `review_before_publish`, and the writer is not a manager.
  - It enqueues a `ReviewableQueuedPost` with `target_created_by: team_user` and payload keys `team_account_id` and `team_writer_id`.
  - It records the item in `team_account_reviewables`.
  - On approval, `ReviewableQueuedPost#perform_approve_post` (`app/models/reviewable_queued_post.rb:121`) creates the post as `target_created_by`. Its `create_options` passes payload keys through to `PostCreator`, which writes `team_post_authors` from `team_writer_id`.
  - It re-checks team posting with `Guardian::TeamActing` and the approver's guardian, and refuses if the team account can no longer post there (FR-021).
  - Rejection notifies the writer instead of `target_created_by`: `ReviewableQueuedPost` gets a branch keyed on `team_writer_id`.
- **Rationale**:
  - The handler chain (`lib/new_post_manager.rb:33,233`) is the designed extension point.
  - The default handler exempts staff authors (`exempt_user?` `:78`). A team-specific handler that runs first is needed so staff team accounts still queue writers' posts.
- **Alternatives considered**: A separate queue table. Rejected, because the spec requires the existing review queue.

## R6. Review before publish: edits (FR-020, spec decision 4)

- **Decision**: Add a new reviewable type `ReviewableTeamPostEdit` (`app/models/reviewable_team_post_edit.rb`), registered like other core reviewables.
  - Its target is the post. Its payload holds `raw`, `title`, `category_id`, `edit_reason`, `team_writer_id`, `base_version` and `team_account_id`.
  - Its actions are `approve`, `reject` and `edit-then-approve`, using the existing `ReviewableQueuedPost` edit UX pattern with `editable_for`.
  - Approval runs `PostRevisor#revise!` as the team user, with `team_writer:` set and `expected_raw` taken from the payload's base.
  - If the post has changed since submission (version ≠ `base_version`), approval fails with a translatable "post changed since this edit was submitted" error. The manager can then edit-then-approve against the current text, or reject.
- **Rationale**: `ReviewablePost` / `review_every_post` (`app/models/reviewable_post.rb:14`) is post-hoc: the edit is already live, which breaks G4. No queued-edit reviewable exists in core today.
- **Alternatives considered**:
  - Hiding the post until review. Rejected: US4-4 requires the published post to stay unchanged.
  - Storing proposed edits as post revisions marked unlisted. Rejected: revisions are applied state and are visible to anyone with history access.

## R7. Managers acting on only their team's review items (FR-020, US4-2)

- **Decision**: Add a join table `team_account_reviewables (reviewable_id unique, team_account_id)`. Then:
  - Extend `Reviewable.viewable_by` (`app/models/reviewable.rb:580`) with `OR EXISTS (team_account_reviewables tar JOIN team_accounts ta … WHERE ta.id IN (:managed_team_ids))` when the user manages at least one team. The early return for non-staff non-category-moderators also has to let managers through.
  - Extend `Guardian#can_see_review_queue?` (`lib/guardian/user_guardian.rb:340`) to be true for managers with pending team items.
  - In `ReviewableQueuedPost#build_actions` and `ReviewableTeamPostEdit#build_actions`, grant approve/reject/edit to managers of the item's team.
  - The managed-team id list comes from `TeamAccounts::Roles.managed_team_ids(user)`, which is cached per guardian.
- **Rationale**: Category group moderation is per category and grants every flag in the category, so it is too broad. `reviewable_by_group_id` is an ignored column. A typed join table gives an indexed filter.
- **Alternatives considered**: Filtering on `payload->>'team_account_id'`. Rejected because it is unindexed and fragile.

## R8. Switching: session and app-key mechanics (FR-022, FR-023, spec decision 8)

- **Decision**: Reuse the existing session exchange, and record every switch-created credential in a new `team_account_switches` table.
  - **Switch in**: `POST /team-accounts/:id/switch` runs `with_authenticated_session`. Inside it:
    - It checks that the identity is a manager, using `Guardian#can_switch_to_team_account?`.
    - It calls `log_on_user(team_user, { team_account_switch: identity })`.
    - The provider calls `UserAuthToken.generate!`, then `retire_exchanged_session!`, which marks the replaced cookie, uses `AnonymousModeSession.exchange!` with `master: manager`, writes a `RetiredUserAuthToken`, moves the push subscription, and inserts a `TeamAccountSwitch(manager_id, team_account_id, user_auth_token_id)`.
    - The session row keeps the login id stable across the exchange, so `for_device_list` shows the switched device in the manager's session list, and the team account's list shows "Signed in by @manager via Switch" through a join to `team_account_switches`.
  - **Switch back**: `DELETE /team-accounts/switch` reads the `TeamAccountSwitch` for the current token to find the manager, re-validates the manager's standing, and calls `log_on_user(manager, { team_account_switch_back: team_user })`, which runs the same exchange. If the manager has lost the role, the switched session is simply destroyed and the browser is signed out.
  - **Lifetime**: `UserAuthToken` with normal `maximum_session_age` and rotation (US5-9). Impersonation fields are not used.
  - **Mobile app** (US5-7): while switched, the normal `/user-api-key/new` flow issues a key for the team user. `UserApiKeysController#create` (`app/controllers/user_api_keys_controller.rb:73`) inserts `TeamAccountSwitch(manager_id, team_account_id, user_api_key_id)` when the request's token has a switch row. `can_issue_independent_credentials?` (`lib/guardian/user_guardian.rb:12`) returns false for team accounts except on that path.
  - **Revocation (SC-007)** has two layers:
    1. Eager: `TeamAccounts::RevokeSwitches` is called from `GroupOwnerManager.remove` (`lib/group_owner_manager.rb:39`, which uses `update_all`, so no callbacks fire), from `Group#remove`, from the `GroupUser` destroy commit hook, from revert, when the manager is suspended or deactivated, and from the `enable_team_accounts` change hook.
    2. Per request: in `DefaultCurrentUserProvider`, a token or user API key whose user is a team account authenticates only if a `TeamAccountSwitch` row exists for it and its manager is still a manager in good standing. Otherwise the token is destroyed or the key revoked, and the request is anonymous.
- **Rationale**:
  - The exchange machinery already solves cookie replacement races, push subscription continuity, and switch-back without credentials.
  - The per-request check mirrors how impersonation re-checks `can_impersonate?` on every request (`app/models/user_auth_token.rb:62`). It guarantees removal "on the next request" even if some membership path skips the eager hook.
  - Team user ids are kept in a `DistributedCache` (at most 10 ids, R11), so the check costs nothing for non-team requests.
- **Alternatives considered**:
  - Impersonation-style `impersonated_user_id` on the manager's token. Rejected: it carries the impersonation time limit (US5-9 forbids it) and admin semantics.
  - New sessions with no link to the manager. Rejected because they can't be revoked when the role is lost.

## R9. Refusing direct sign-in (FR-003, FR-004)

- **Decision**: Block direct sign-in at three layers.
  - **Credential removal at conversion**, inside `user.with_credential_lock`, modeled on `UserAnonymizer#make_anonymous` (`app/services/user_anonymizer.rb:21`):
    - Destroy the `UserPassword`, `user_second_factors`, `UserSecurityKey` (passkeys and 2FA keys), `user_associated_accounts`, `single_sign_on_record`, `oauth2_user_infos` and `api_keys`.
    - Revoke `user_api_keys`, `revoke_credentials!(family:, include_connected_apps: true)` and MCP authorizations.
    - Expire `email_tokens`.
    - Replace the primary email with `team-<user_id>-<hex8>@team-accounts.invalid`. `.invalid` addresses are never sent to (`lib/email/sender.rb:59`). Secondary emails are deleted.
    - Set all `user_option` email levels to never and turn off digests (FR-025).
  - **Choke point**: `log_on_user` in both `lib/current_user.rb` and `DefaultCurrentUserProvider#log_on_user` raises `Discourse::InvalidAccess` for `user.team_account?` unless `opts[:team_account_switch]` is present, next to the existing `anonymous_shadow?` guard. Every sign-in method funnels through it: password `create`, passkey, email link, login code, one-time password, password reset, DiscourseConnect, OAuth `finish_login`, invite, activation and the dev `become`.
  - **Polite refusal at entry points**: `forgot_password`, `EmailLoginCode::Request` and `User::CreatePasswordResetToken` skip team accounts the same way they skip staged users. Responses don't reveal anything; they return the generic "if an account exists…" message.
- **Rationale**: One choke point already exists and is enforced for shadows. Defense in depth at the request entry points prevents token creation and email attempts.
- **Admin API keys** ("All users" + `Api-Username: support`): allowed, because these are admin-level credentials and admins may act as any user. Conversion revokes keys bound to the account itself. This is recorded as accepted.

## R10. Restricting account-security changes while switched (FR-023, US5-4)

- **Decision**: Add `Guardian#switched_into_team_account?`, true when `current_login_id` maps to a `TeamAccountSwitch` row. Then:
  - Make it false-gate `can_edit_email?`, `can_edit_username?`, `can_issue_independent_credentials?`, `can_delete_user_associated_accounts?`, and password-change paths.
  - Make `UsersController#second_factor_management_access` (`app/controllers/users_controller.rb:2591`) deny switched sessions. That one change covers TOTP, backup codes, security keys and passkeys; `rename_passkey` gets the same check.
  - Make `UserSerializer` `can_edit_*` flags reflect these checks so the UI hides the options.
  - Make `revoke_auth_token` on the team account's own security page usable only by admins.
- **Rationale**: These are the existing per-capability guardian gates, so no UI-only hiding.

## R11. Role resolution and caching (FR-009, FR-011, FR-012)

- **Decision**: `TeamAccounts::Roles` (`lib/team_accounts/roles.rb`).
  - `role_for(user, team_account)` returns `:manager`, `:writer` or `nil`. It reads `group_users` directly on every call, with no cross-request cache, so FR-012 "next request" holds.
  - Disqualifiers (FR-011):
    - `!active`, `suspended?`, `silenced?`, not approved when `must_approve_users`
    - `anonymous_shadow?`, `team_account?`
    - the team account itself
    - non-staff user when the team account is staff
    - feature disabled, or team account suspended or inactive
  - `team_ids_for(user)` is a single query that joins `team_accounts` and `group_users` for the user. It is memoised on the guardian for one request, which serves `CurrentUserSerializer`, the composer and reviewable filters.
  - `User#team_account?` checks `TeamAccounts::Registry.user_ids` (a `DistributedCache` of ≤10 ids, expired on convert and revert).
- **Rationale**: The spec forbids a separate team list (FR-009). Group membership is the source of truth.

## R12. Team notifications (FR-024, spec decision 7)

- **Decision**:
  - **Endpoints**: `GET /team-accounts/:id/notifications` (menu and paged) and `PUT /team-accounts/:id/notifications/mark-read`.
  - **Visibility**: built with `Notification::Feed.new(team_user, viewer: writer.guardian)` (`app/queries/notification/feed.rb:71`). The feed already requires every row to be visible to all its guardians, which gives "topics the writer can see themselves" for free.
  - **Writers**: an extra scope keeps only an **allow-list** of topic-based types (`mentioned`, `replied`, `quoted`, `posted`, `linked`, `liked`, `liked_consolidated`, `edited`, `group_mentioned`, `watching_first_post`, `watching_category_or_tag`, `reaction`) on regular-archetype topics. Writers therefore never see PM, reviewable, moderator, badge, admin or other system notifications. Managers get the full feed.
  - **Mark read**: writes to the team account's notifications (`Notification.read(team_user, ids)` / `read_types`), so a notification is read for the whole team.
  - **Live updates**: when the team user's notification state is published (`User#publish_notifications_state`), also publish a content-free ping on `/team-notifications/:team_account_id` with `group_ids: [team_group_id]`. Clients then refetch their own counts from `GET /team-accounts/notification-counts`. The ping carries no counts because each viewer's visible count differs.
  - **Counts**: `CurrentUserSerializer#team_accounts` carries the initial counts. The user menu badge sums personal and team unread counts, and the Team tab shows its own count.
- **Alternatives considered**:
  - Copying notifications to every writer. Rejected: fan-out cost (140 members), and read state can't be shared.
  - Allowing the generic `/notifications?username=support` for writers. Rejected: that path's access check is `is_me? || is_admin?`, and widening it is riskier.

## R13. Internal attribution serialisation (FR-027, spec decision 5)

- **Decision**:
  - Add `Guardian#can_see_team_attribution?(team_account_id)`: staff, or a current writer or manager of that team. Membership-list visibility is deliberately ignored.
  - `PostSerializer#team_writer` (`{id, username, name, avatar_template}`) is included only when the post has a `team_post_authors` row and that guardian check passes. It is preloaded for topic views with `TopicView.on_preload` in one query, so there is no N+1.
  - `PostRevisionSerializer` gets `team_writer` the same way. Its `username`/`avatar_template` stay the team account (the revision's `user_id`), so the public view shows @Support.
  - `WebHookPostSerializer` runs as the system user (staff), so payloads include `team_writer`. Webhooks are admin-configured, which the spec allows.
  - Public feeds (RSS, `/posts.json`, search, user activity) use `PostSerializer` or their own serializers. The new attribute is opt-in and guardian-gated, so nothing leaks. Tests cover anonymous, member, writer and staff.
- **Rationale**: Per-viewer `include_*?` methods are the established pattern (`app/serializers/post_serializer.rb:187,212`).

## R14. Edit button for team posts (US3-1)

- **Decision**: `PostSerializer#can_edit_as_team` returns the team account id, or omits the key. It is true when `TeamAccounts::ActingContext.for_edit(writer, post)` succeeds. The frontend edit button (`components/post/menu/buttons/edit.gjs`) shows when `post.can_edit || post.can_edit_as_team`. The composer opens in edit mode with the author locked to the team.
- **Rationale**: The writer's own `can_edit` is false for the team's posts. A separate flag keeps the existing semantics intact.

## R15. Group constraints (FR-006, FR-010, edge cases)

- **Decision**: Enforce the group constraints as model validations and hooks.
  - A `Group` validation refuses `public_admission = true` when a team account is linked.
  - `GroupDestroyer` and a `Group` `before_destroy` refuse while linked. The error is translatable: "revert the team account first".
  - Automatic groups are refused at conversion.
  - `TeamAccount` validations enforce uniqueness of `user_id` and `group_id` (DB unique indexes as well) and the `max_team_accounts` limit.
- **Rationale**: Validation-level enforcement catches admin UI, API and console paths alike.

## R16. Feature disable (edge case "Feature disabled")

- **Decision**: Gate the feature in two places.
  - All capability checks go through `TeamAccounts.enabled?`, which reads `SiteSetting.enable_team_accounts`.
  - A `DiscourseEvent.on(:site_setting_changed)` handler enqueues `Jobs::TeamAccounts::RevokeAllSwitches` when the setting turns off. It destroys every switched token and revokes every switch-created key. Until then, the per-request check in R8 already refuses them, because it re-checks `enabled?`.
  - The `team_accounts` rows are kept, so conversions return when the feature is re-enabled. Sign-in refusal (R9) stays active while the feature is off. The accounts remain credential-less, which preserves G1.

## R17. Staff action log (FR-008)

- **Decision**:
  - New `UserHistory.actions`: `team_account_convert`, `team_account_revert` and `team_account_review_setting_change` (next free values from 141). Add all three to `staff_actions`.
  - `team_account_categories_change` is also logged, for completeness.
  - New `StaffActionLogger` methods `log_team_account_convert(user, group, opts)` and so on, with `target_user_id` set to the team account and `details` holding the group name and categories.
  - Manager-initiated review changes are logged with the manager as `acting_user`. `StaffActionLogger` requires only a `User`, and the log is visible to staff.
- **Rationale**: Follows `app/services/staff_action_logger.rb` conventions.

## R18. Frontend data layer and JSON:API Kit

- **Decision**: Use the classic `ajax` and REST endpoints and plain JS for business-logic components, as the user-menu and group pages already do. No WarpDrive model is introduced, and no JSON:API Kit endpoints.
- **Rationale**: CLAUDE.md says the JSON:API Kit is owned by `@Flink` and must not be changed without approval. Using its existing API is optional, and the surrounding features (notifications, groups, admin user) are not built on it. Mixing the two would add complexity with no gain.
- **Alternatives considered**: JSON:API Kit endpoints. These would be the only Kit consumers in these areas and could need Kit changes for nested resources, which would require coordinating with `@discourse/dev-xp`.

## R19. Draft behaviour and the remembered author choice (spec assumption 1)

- **Decision**: The composer model gets `teamAccountId`. It is registered with `Composer.serializeOnCreate("team_account_id", "teamAccountId")` and serialized to drafts, so the per-topic draft remembers the choice. Nothing else persists it.
- If the role is lost before submit, the server returns 403 with a translatable error. The client keeps the draft (FR-012, edge case "Role removed mid-composition").

## R20. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template, with placeholder principles only.
- **Decision**: Use the binding project guidance in `CLAUDE.md` and the `.skills/*` conventions as the gate set for the Constitution Check in plan.md: service objects, Guardian authorization, FormKit, ui-kit, BEM, translatable sentence-case strings, the migration skill, the RSpec and QUnit skills, `bin/lint`, the HTTP status rules, the security section, and the JSON:API Kit ownership rule. Recommend running `/speckit-constitution` separately.
