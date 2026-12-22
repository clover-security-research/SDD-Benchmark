# Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning, so every open point below was settled by the planner, following the spec's safety deviations and existing Discourse patterns. Each entry gives the decision, the rationale and the alternatives considered. Product and security owners should review R-01, R-05, R-08, R-10 and R-12 first.

---

## R-01 Core or plugin

- **Decision**: Build in **core** (`app/`, `lib/`, `frontend/discourse/`), behind a new site setting `enable_team_accounts` (default `false`, hidden from the general settings list until GA, `area: "users"`) and a numeric setting `max_team_accounts` (default `10`).
- **Rationale**: The feature has to change security-critical chokepoints that plugins can't reach cleanly or safely: `Auth::DefaultCurrentUserProvider#log_on_user` (blocks every sign-in method), session exchange, `PostCreator` transaction contents, `PostRevisor` revision forcing, `Reviewable.viewable_by`, `UserApiKeysController`, `Group` validations and `UserAnonymizer`/`UserDestroyer` guards. The anonymous-mode feature it is modelled on is also in core.
- **Alternatives considered**: A bundled plugin under `plugins/`. Rejected because about ten new plugin modifiers would be needed in auth and session code, and a security boundary spread across modifiers is harder to audit (SC-008).

## R-02 Upcoming-change flag or plain site setting

- **Decision**: Use a plain boolean site setting (`enable_team_accounts`), not the upcoming-changes framework.
- **Rationale**: FR-001 asks for an admin-controlled on/off switch that stays meaningful after GA (sites can choose not to use team accounts). Upcoming changes are for behaviour that eventually becomes the default for everyone.
- **Alternatives considered**: An upcoming change with `beta` status. Rejected for the reason above.

## R-03 Representing the team account

- **Decision**: Add a new table `team_accounts` (one row per converted user, `user_id` unique, `group_id` unique), plus `team_account_categories` (join table). `User has_one :team_account`, `Group has_one :team_account`. The `users` table is unchanged.
- **Rationale**: FR-008 requires one-to-one uniqueness in both directions, which unique indexes give for free. A separate table keeps hot `users` rows unchanged and makes revert a row delete (FR-009) while attribution rows survive via `team_account_id` (see R-07).
- **Alternatives considered**: (a) A `users.team_group_id` column. Rejected: it widens a hot table, and there is no place to keep the review flag or categories. (b) User custom fields. Rejected: no uniqueness constraint and no FK.

## R-04 Blocking sign-in for team accounts (FR-007)

- **Decision**: Enforce at three layers:
  1. `Auth::DefaultCurrentUserProvider#log_on_user` raises `Discourse::InvalidAccess` for a team account unless `opts[:team_switch]` is supplied. This mirrors the existing `anonymous_shadow?` guard. Every browser sign-in path (password, email link/code, password reset, OAuth/social, DiscourseConnect, invites, activation) goes through this method.
  2. `SessionController#login_error_check` and the email-login and password-reset token endpoints return the generic `invalid credentials` error for team accounts, so no token is ever issued (no account enumeration beyond what exists today).
  3. Credential issuance: `UserApiKeysController#create` and the device-auth flow refuse team accounts except for a switched session's mobile-app connection (R-11). `McpOauthAuthorization` creation refuses team accounts. An admin `ApiKey` with `api_username` resolving to a team account is refused in `find_api_key_user` (callers use post-as instead, see contracts).
- **Rationale**: The `log_on_user` chokepoint is already used to stop shadow accounts signing in. Doing the check there plus at token issuance gives defence in depth.
- **Alternatives considered**: Setting `active = false` on the account. Rejected: inactive users are hidden in many places and fail `PostCreator` checks, which would break posting as the team.

## R-05 Switching implementation (FR-029 – FR-034)

- **Decision**: Reuse the **anonymous-mode session exchange** design: `with_authenticated_session` → `log_on_user(team_user, team_switch: manager)` → `retire_exchanged_session!`. Generalise `AnonymousModeSession` so the "master" can be a switching manager:
  - Add `user_auth_tokens.switched_by_user_id` (nullable FK → users). It is set on the token generated for a switched session and serialised in the team account's session list as "Signed in by @manager via Switch" (FR-030).
  - Add a nullable `team_account_id` to `anonymous_mode_sessions` so one exchange pointer records whether it is an anonymous or a team exchange. Switch-back loads the pointer, verifies that `master_user` is still a manager, and exchanges back with no password prompt (Story 5 AS-3).
  - `User#lock_credential_identity` resolves a switched team session to the manager, so concurrent exchanges and logouts serialise on the manager's row, as they already do for anonymous shadows.
  - Session lifetime, rotation and `maximum_session_age` come for free because the switched session is an ordinary `UserAuthToken` (FR-032).
  - For moderator team accounts, `TeamAccount::Switch` requires `manager.staff?` and runs `SecondFactor::AuthManager` with a new `SecondFactor::Actions::SwitchToTeamAccount` action when the manager has 2FA or `enforce_second_factor` covers staff (FR-031).
- **Rationale**: The exchange code already handles retired cookies, push-subscription moves, cookie races and cascade deletes, and it has been hardened. A second mechanism would duplicate that hard-won correctness. Admin impersonation (`impersonated_user_id`) is not reused: it is admin-only, time-limited and keeps the admin's own token, which conflicts with "behaves like an ordinary session" (FR-032).
- **Alternatives considered**: (a) Impersonation tokens. Rejected for the reasons above. (b) A separate cookie for the team session. Rejected: two simultaneous identities in one browser would confuse MessageBus, the CSRF token and the service worker.

## R-06 Revoking switched sessions and app keys when the manager role ends (FR-013, FR-032, FR-034, SC-007)

- **Decision**: Add a `TeamAccount::RevokeManagerCredentials` service. It deletes `UserAuthToken`s where `user_id = team.user_id AND switched_by_user_id = manager.id`, revokes `UserApiKey`s where `user_id = team.user_id AND created_by_user_id = manager.id`, and publishes `/logout/<team_user_id>` to the affected client. It runs synchronously from:
  - `GroupUser` `after_destroy` and `after_update` (owner → member) on a team group, via a `DiscourseEvent` already raised by `Group#remove`/`GroupsController` (`:user_removed_from_group`), plus an explicit hook in `GroupUser` callbacks for owner demotion;
  - `TeamAccount::Revert` (all managers);
  - a `SiteSetting` change listener for `enable_team_accounts → false` (all team accounts).
  As a backstop, `Auth::DefaultCurrentUserProvider#current_user` checks a switched token each request: if `switched_by_user_id` is no longer a manager of an enabled team account, the token is destroyed and the request is anonymous. This is one indexed `exists?` query and runs only for switched tokens. A daily `Jobs::CleanUpTeamAccountCredentials` sweep catches anything the callbacks missed.
- **Rationale**: Callbacks give immediate revocation, the per-request check guarantees "0 subsequent requests succeed" even if a callback is skipped (e.g. a bulk SQL membership change), and the sweep tidies up.
- **Alternatives considered**: Only a periodic job. Rejected: it can't meet the "very next request" wording of FR-013.

## R-07 Durable actor attribution (FR-020, FR-023, FR-039)

- **Decision**: Add two tables:
  - `team_post_attributions` (`post_id` PK/unique, `team_account_id`, `team_user_id`, `actor_id`, `approved_by_id`, `created_at`).
  - `team_revision_attributions` (`post_revision_id` PK/unique, `post_id`, `team_account_id`, `actor_id`, `approved_by_id`, `created_at`).
  `team_account_id` uses `ON DELETE SET NULL`, and `team_user_id` is copied so revert keeps history (FR-009). Public `posts.user_id`, `posts.last_editor_id` and `post_revisions.user_id` are always the **team account**. The actor lives only in these tables.
- **Rationale**: Revision history (`/posts/:id/revisions`) and `last_editor` are public. Recording the actor as `post_revisions.user_id` would leak writers to the community, which violates FR-039. Separate tables also keep the guard surface small: one serializer method decides visibility.
- **Alternatives considered**: (a) `post_custom_fields`. Rejected: no FK, no index on actor, and it gets serialised accidentally by plugins that whitelist custom fields. (b) Putting the actor in `post_revisions.user_id`. Rejected because it leaks.

## R-08 Posting as the team (FR-017 – FR-021)

- **Decision**: `POST /posts` accepts an optional `as_team_account_id`. When it is present, `PostsController#create` hands off to `TeamAccount::CreatePost` (Service::Base):
  - **params**: whitelist only `raw`, `title`, `topic_id`, `category`, `tags`, `reply_to_post_number`, `image_sizes`, `typing_duration_msecs`, `composer_open_duration_msecs`, `composer_version`, `draft_key`, `locale`. Any other create param (`archetype`, `target_recipients`, `whisper`/`post_type`, `is_warning`, `shared_draft`, `no_bump`, `created_at`, `skip_validations`, `embed_url`, `external_id`, `auto_track`, `visible`, `pinned_*`) is dropped (FR-021).
  - **policies**: feature enabled; team account exists and is not suspended or silenced; actor is a current member or owner (live query, FR-011); actor is not the team account itself and not a team account (FR-016); actor is not suspended or silenced and passes `actor_guardian.can_create_post?`-style "not blocked" checks; topic is a regular topic (not a PM); topic or new-topic category is a team category, for managers too (FR-017/FR-018; the manager exception in FR-024 covers edits only); `actor_guardian.can_see?(topic)` or `can_see_category?(category)`; tags must be usable by **both** guardians.
  - **step**: call `NewPostManager.new(team_user, filtered_args.merge(team_actor: actor, team_account: team))`. Creation, rate limits, slow mode, closed-topic and trust-level checks then run for the team account (FR-019). The draft is advanced on the **actor's** draft (`DraftSequence` for the actor), never the team's.
  - **review**: a new `NewPostManager` handler (priority above the default) enqueues a `ReviewableTeamPost` when `team.review_before_publish && !manager?(actor)` (FR-027).
  - **attribution**: `PostCreator` accepts `team_account:` and `team_actor:` options and inserts `TeamPostAttribution` inside its transaction, before `post_created` events and webhooks fire (FR-041).
- **Rationale**: Keeping the existing endpoint means the composer, drafts, uploads and API clients all work. The service gives one auditable place for every check in FR-018. Running `NewPostManager` as the team account gives "team account in every public respect".
- **Alternatives considered**: (a) The `posts_controller_create_user` modifier alone. Rejected: it swaps the user without any actor checks, and the actor would be lost. (b) A separate `/team-accounts/:id/posts` endpoint. Rejected: it duplicates create-param handling and breaks composer integrations.

## R-09 Editing as the team (FR-022 – FR-026)

- **Decision**:
  - `PUT /posts/:id` accepts `as_team_account_id` and delegates to `TeamAccount::EditPost`. Policies: feature on; actor is a member; `post.user_id == team.user_id` (FR-025); `actor_guardian.can_see?(post)`; post's topic is in a team category **or** the actor is a manager (FR-024); not a PM. Then `team_guardian.ensure_can_edit!(post)` applies the team account's edit rules (FR-023). Title and category changes are allowed only on the first post. A category change needs the destination to be a team category the actor can see, and goes through `team_guardian.can_move_topic_to_category?`. No `bypass_bump`, wiki toggling, `locked` or owner changes are allowed.
  - Revision: `PostRevisor#revise!(team_user, changes, force_new_version: true, skip_staff_log: true, team_actor: actor)`. `PostRevisor` writes a `TeamRevisionAttribution` for the created `PostRevision` in its transaction. `force_new_version` already exists and covers the grace-period case (FR-023).
  - Review: when `review_before_publish && !manager?(actor)`, create a `ReviewableTeamEdit` with the proposed `raw`, `title`, `category_id`, `tags` and the post's `version` at submission. The published post is unchanged (Story 4 AS-5). Approval re-runs `EditPost` with `approved_by` and detects conflicts by comparing `version`.
  - Source loading: `GET /team-accounts/:id/posts/:post_id/source` returns only `{ post_id, raw, version, topic_id, title? (first post), category_id?, tags? }` after the same policies (FR-026). The composer uses this instead of `/posts/:id.json` when editing as the team.
- **Rationale**: Revising as the team keeps public last-editor and revision authorship on the team (no leak, see R-07) and makes edit-time limits and locks those of the team account. Forcing a new version guarantees an attributable revision.
- **Alternatives considered**: Revising with `editor = actor` and `guardian: team_guardian`. Rejected: it exposes the actor publicly as `last_editor` and in revisions.

## R-10 Review queue visibility for managers (FR-028)

- **Decision**: Add two `Reviewable` subclasses, `ReviewableTeamPost` (new topic or reply, reusing `ReviewableQueuedPost` payload conventions) and `ReviewableTeamEdit`. Add a side table `team_account_reviewables` (`reviewable_id` PK, `team_account_id`, `actor_id`) for indexed scoping. Change `Reviewable.viewable_by`: today it returns `none` for anyone who is not staff or a category group moderator. Non-staff users who own at least one team group get an extra `OR reviewables.id IN (SELECT reviewable_id FROM team_account_reviewables WHERE team_account_id IN (:managed_ids))` clause, and the same users see **only** team reviewables (no other types). The Guardian gains `can_see_review_queue?` for team managers, and `can_perform_action?` checks for those two types require manager-of-that-team or staff. `target_created_by` is the team account, and the actor is shown in the reviewable serializer only to that team's managers and staff.
  - Approve: publishes through `PostCreator`/`TopicCreator` (or `PostRevisor`) as the team account, with `team_actor = actor` and `approved_by = performer`. If the actor is no longer a member it still publishes (spec edge case). If the team was reverted it fails with an error.
  - Reject: the writer gets a notification in their own account (`Notification.types[:team_post_rejected]`, new type).
- **Rationale**: Staff get the normal review queue for free, and managers use the same UI, scoped tightly. `reviewable_by_group_id` was dropped from core (it is in `ignored_columns`), so a dedicated scoping table is needed.
- **Alternatives considered**: (a) Making team managers category group moderators. Rejected: it grants moderation powers in the category (SC-008). (b) A separate "pending" list only on the Team tab. Rejected: it duplicates review UI, history, claiming and actions. The Team tab links to `/review?type=ReviewableTeamPost&team=<id>` instead.

## R-11 Mobile app connection while switched (FR-033, FR-034)

- **Decision**: Add `user_api_keys.created_by_user_id` (nullable). `UserApiKeysController#create` allows a team account **only** when `current_user_provider` reports a switched session (`switched_by_user_id` present), scopes are within `{notifications, session_info, push, one_time_password, message_bus, read}`, and the client is the hub/mobile app client. Any other key creation for a team account is refused. `created_by_user_id` is set to the switching manager and revoked by R-06. A user API key belonging to a **normal** user that acts as a team (post-as or edit-as through the API) needs a new scope `team_accounts` (matching `posts#create`, `posts#update` and `team_accounts#*` routes); without it, `as_team_account_id` is refused.
- **Rationale**: Notifications on the phone are the point of FR-033, and wider scopes would turn the switched session into a persistent credential.
- **Alternatives considered**: Not allowing app keys at all. Rejected: it contradicts FR-033.

## R-12 Team notification tab (FR-035 – FR-037)

- **Decision**: `GET /team-accounts/:id/notifications` (paginated, user-menu shape) and `PUT /team-accounts/:id/notifications/mark-read`. The query loads the team account's notifications (newest first, batch of 60) and filters per viewer:
  - **writers**: allow-listed notification types (`mentioned`, `replied`, `quoted`, `posted`, `linked`, `liked`, `group_mentioned`, `watching_first_post`, `edited`). The topic must be a regular topic that `actor_guardian.can_see?` returns true for. Never PMs, `reviewable` types, admin problems, moderator messages or `membership_request_*`.
  - **managers**: the same, plus PM types when the manager `can_see` the PM topic (managers are not participants, so PM-topic visibility is computed with the **team** guardian, which the manager could see by switching anyway), plus review notifications for their team's reviewables.
  - Mark read updates the team account's notification rows. Because every member views the same rows, it is read for everyone (FR-036). The server publishes the new team unread count to all members on `/team-notifications/<team_account_id>` (MessageBus, `user_ids:` = current members).
  - Badge: `GET /team-accounts/:id/notifications/totals` returns a per-viewer filtered unread count, capped at 99, computed on the newest 200 unread rows.
  - Team notification emails: `TeamAccount::Convert` sets `user_option.email_level = never`, `email_messages_level = never`, `email_digests = false`. `UserNotifications`/`NotificationEmailer` also skip any team account (FR-038).
- **Rationale**: FR-035 visibility needs per-viewer filtering, and Guardian checks on at most 200 rows (with preloaded topics) are bounded and cheap. Sharing rows makes FR-036 trivial and consistent.
- **Alternatives considered**: Fanning out a copy of each notification to every member. Rejected: about 140× write amplification for large teams, and read state would diverge.

## R-13 Group constraints (FR-004, FR-014, FR-015, FR-016)

- **Decision**: Add `Group` validations when `team_account` is present: `public_admission` must be false; when the team user is a moderator, `allow_membership_requests` must be false and `automatic_membership_email_domains` must be blank. `GroupUser` validation: the team user of any team account can't be a member or owner of any team group. Automatic memberships (`Group#add_automatically`, membership request acceptance) always add with `owner: false`. `Group#destroy` and `UserDestroyer`/`UserAnonymizer`/`UserMerger` raise when a team account link exists. Automatic groups (`Group::AUTO_GROUPS`) are refused at conversion.
- **Rationale**: Validating at the model level covers admin UI, group settings UI, the API and bulk changes.
- **Alternatives considered**: Checking only in the conversion service. Rejected: settings can be changed later from the group page.

## R-14 Attribution visibility (FR-039, SC-005)

- **Decision**: Add `PostSerializer#team_actor` (`{ id, username, avatar_template }`) with `include_team_actor?` returning true only when `scope.user` is staff or a current member of that post's team account. It is preloaded per topic view in `TopicView` as one query (`TeamPostAttribution.where(post_id: ids)`), and only when the viewer is a member of some team or is staff. Nothing is added to search, RSS, `PostRevisionSerializer`, user activity or public API serializers. `WebHookPostSerializer` adds `team_actor_username` and `team_actor_id` unconditionally (FR-041, admin-configured). The post menu "Edit" affordance uses a new `can_edit_as_team` boolean, computed the same way.
- **Rationale**: A single gated serializer path is auditable. Preloading avoids N+1. Leaving every other serializer untouched gives "0 actor records" leakage by default.
- **Alternatives considered**: Gating on group member visibility. Rejected by spec deviation 6.

## R-15 Audit logging (FR-010, FR-012)

- **Decision**: Add `UserHistory.actions`: `convert_to_team_account`, `revert_team_account`, `change_team_review_setting`, `change_team_categories`, `switch_to_team_account` (the last is for staff auditing of moderator-team switches; non-moderator switches also log, which is cheap and helps disputes). Use `StaffActionLogger` methods for each. Group membership changes already go through `GroupActionLogger`.
- **Rationale**: Uses the existing staff action log UI, filters and retention.

## R-16 Frontend structure

- **Decision**:
  - Composer: a `ComposerAuthorPicker` component (ui-kit `DSelect`/`DMenu` primitives) shown when `currentUser.team_accounts` contains a team where the topic or category is eligible. The selection is stored on the composer model as `asTeamAccountId`, defaults to "Me" every time, and the composer header shows the team avatar when selected.
  - Current user: `CurrentUserSerializer#team_accounts` lists `{ id, user: {id, username, avatar_template, moderator}, group_name, role, category_ids, review_before_publish }` for teams the user belongs to (included only when the feature is enabled). When switched, `switched_from: { username, avatar_template }` is included.
  - User menu: a "Team" tab (`user-menu/team-notifications-list.js`) per team account, and a "Switch to @team" item for managers in the profile tab.
  - Banner: `components/team-account-switch-banner.gjs`, rendered from the application template when `currentUser.switched_from` is present.
  - Group page: a new `group.team` route/tab (`routes/group-team.js`, `templates/group/team.gjs`) using FormKit for categories and the review toggle.
  - Admin: a "Convert to team account" / "Revert" action on `admin/user` (DPageHeader action plus a FormKit modal).
  - Post: a "written by @actor" line via a post-stream component under the post body when `post.team_actor` is present.
  - Types: update `PostFields` (`team_actor?`, `can_edit_as_team?`), `Group` fields (`team_account?`) and current-user types, with type tests in `frontend/discourse/type-tests/models/`.
- **Rationale**: Follows CLAUDE.md (ui-kit, FormKit, BEM, Sentence case, translatable strings) and existing group and user-menu extension points.

## R-17 JSON:API Kit

- **Decision**: Don't use or modify the JSON:API Kit (`lib/json_api_kit/`). The new endpoints are conventional Rails controllers returning existing serializer formats.
- **Rationale**: Nothing else in the app uses the Kit yet (`config/api_changes/` is empty), and changing it needs the code owner's approval (CLAUDE.md / CODEOWNERS). The feature doesn't need anything from it.

## R-18 Feature disable (edge case)

- **Decision**: When `enable_team_accounts` changes to false, `DiscourseEvent :site_setting_changed` enqueues `Jobs::RevokeAllTeamSwitchedSessions` and also runs the per-request backstop from R-06, so sessions end on their next request even before the job runs. Every post-as, edit-as, source and notification endpoint checks the setting first. `log_on_user` still refuses team accounts when the feature is off (FR-007 holds regardless of the setting).

## R-19 Performance

- **Decision**: Membership checks are one indexed `GroupUser.where(group_id:, user_id:)` query per team request, with no caching (FR-011). `CurrentUserSerializer#team_accounts` is one query joining `group_users` → `team_accounts` for the current user, included only when the feature is on. Topic-view attribution adds at most one query, only for team members and staff. The per-request switched-token check (R-06) applies only to switched tokens.
- **Targets**: no measurable p95 change on `/t/:id.json` for non-team users (0 extra queries). Post-as adds ≤ 5 queries over a normal create. The Team notifications endpoint is p95 < 300 ms with 200 candidate rows.
