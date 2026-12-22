# Phase 0 Research: Team Accounts

**Feature**: `001-team-accounts` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each item lists the decision, the rationale and the alternatives considered. All "NEEDS CLARIFICATION" items from the Technical Context are resolved here. Nobody was available to answer questions, so the decisions below were made from the spec, its Assumptions section and the existing code. They can be revisited in `/speckit-clarify` or review.

---

## R1. Core feature vs. bundled plugin

- **Decision**: Build Team Accounts in **core**. All code lives under `app/`, `lib/`, `config/`, `db/` and `frontend/discourse/`, and the feature is gated by a site setting (`enable_team_accounts`, off by default).
- **Rationale**: The feature changes behaviour that has no plugin extension point, or only partial ones. It needs the central sign-in gate (`log_on_user` in `lib/current_user.rb` and `Auth::DefaultCurrentUserProvider#log_on_user`), session token columns (`user_auth_tokens`, `user_api_keys`), `PostRevisor#should_create_new_version?`, `GroupManager`/`GroupOwnerManager` side effects, `NewPostManager` queueing and `Email::Receiver` loop guards. Anonymous mode, which also has a shadow account that cannot sign in directly, is a core feature with the same shape (`AnonymousUser`, `AnonymousModeSession`, `UserGuardian#can_issue_independent_credentials?`).
- **Alternatives considered**:
  - *Bundled plugin under `plugins/`*: rejected. A plugin would need `prepend`/`modifyClass` patches on the sign-in provider, the revisor and the token models. Those patches are fragile and hard to review for security.
  - *Plugin plus new core extension points*: rejected for v1. It doubles the work, and the new extension points would exist only for this feature.

## R2. Representing a team account

- **Decision**: Add a `team_accounts` table with a one-to-one link to a user (`user_id` unique) and to a group (`group_id` unique), plus a `review_before_publish` boolean and `converted_by_id`. Team categories go in a `team_account_categories` join table. Add a `User#team_account?` predicate backed by `has_one :team_account`.
- **Rationale**: The spec requires "one user ↔ one group" (FR-005) and unique indexes enforce it in the database. A join table for categories follows existing practice (`category_groups`, `category_tags`) and supports foreign keys with `ON DELETE CASCADE` when a category is deleted.
- **Alternatives considered**:
  - *A column on `groups` (`team_user_id`)*: rejected. It adds team-only data to every group row and leaves nowhere natural for the review flag and categories.
  - *`category_ids int[]` column*: rejected. There is no foreign key integrity and it is harder to join for "is this topic in a team category" checks.
  - *Custom fields*: rejected. They are untyped, unindexed and unsuitable for security decisions.

## R3. Resolving writer and manager roles on every request

- **Decision**: Add a `TeamAccounts::Role` resolver. Given `(actor, team_account)`, it returns `:manager`, `:writer` or `nil` from a single `group_users` lookup on `(group_id, user_id)` (`owner` → manager). It is memoized per request on the Guardian instance and never cached across requests. Writers who are suspended, silenced, inactive, staged, anonymous shadows or team accounts themselves resolve to `nil` for acting purposes (FR-013, FR-017).
- **Rationale**: FR-009 requires changes to take effect on the next request. `group_users` already has a unique `(group_id, user_id)` index, so the check is O(1) and stays fast for large teams (140+ members). Memoizing on the Guardian follows the `@can_create_post` pattern in `lib/guardian/post_guardian.rb`.
- **Alternatives considered**:
  - *Redis/`DistributedCache` of team membership*: rejected. Invalidation races would break FR-012 and SC-005.
  - *Loading the full member list*: rejected. It does not scale.

## R4. How "post as the team" is executed (scope and staff powers)

- **Decision**: Clients send `as_team_account_id` with `POST /posts`. `PostsController#create` passes the request to a `TeamAccounts::ActAs` policy object, which checks:
  1. The feature is enabled and the team account is not suspended or silenced.
  2. `current_user` resolves to writer or manager (R3) and passes the writer restriction checks (FR-017).
  3. The destination is a new topic in a team category, or a reply in a non-PM topic in a team category (FR-015).
  4. The team account itself `can_create_post?`/`can_create_topic_on_category?` there.

  When the checks pass, `create_params` are first computed **with the writer's Guardian**, so `is_warning`, whisper, `skip_validations`, `created_at`, `import_mode`, `embed_url` and `target_*` are only allowed if the *writer* may use them. The post is then created with `NewPostManager.new(team_user, params.merge(team_writer: current_user, team_account: …))`. Any `as_team_account_id` that is present but rejected returns 403 and creates nothing (US1-6).
- **Rationale**: This satisfies FR-016 (authorship, post count, notifications, the team account's permission to post and its rate limits) while keeping FR-018 (no staff powers for writers): every staff-gated option is decided by the writer's Guardian, and the destination is limited to the team categories that admins chose. `PostCreator`'s own `@user.staff?` branches (for example PM recipient checks) are unreachable because PMs are refused up front.
- **Alternatives considered**:
  - *Reusing the `posts_controller_create_user` modifier*: rejected. It is a plugin hook and swaps the user before parameter vetting, so staff-gated parameters would be decided against the team account.
  - *A "team-scoped Guardian" subclass that masks staff for the team user*: rejected for creation. It would change how `PostCreator` sees the author, and the post really is the team account's (moderator styling must be kept). It is used only for edits; see R6.

## R5. Rate limits

- **Decision**: Team posts use the team account's normal `Post`/`Topic` `rate_limit` (via `PostCreator` with `@user = team_user`) and slow mode. In addition, `TeamAccounts::ActAs` calls `RateLimiter.new(writer, "create_post"| "create_topic", …).performed!` with the same keys and limits the writer has for their own posts. The limiter is rolled back if creation fails.
- **Rationale**: This meets the "Rate limits" edge case and FR-017. `RateLimiter` skips staff, so a moderator team account has no limit of its own. The writer's limiter is the one that bounds abuse.
- **Alternatives considered**: A separate `team_post` key with its own settings. Rejected because it adds settings and would let a writer double their allowance (own posts plus team posts).

## R6. Editing as the team

- **Decision**: `PUT /posts/:id` and the raw-loading endpoints (`GET /posts/:id.json` with raw, `/posts/:id/raw`, `/raw/:topic_id/:post_number`) accept `as_team_account_id`. `TeamAccounts::ActAs#can_edit?` allows the edit only when:
  - the post's `user_id` equals the team account's user;
  - the topic is not a PM;
  - the post is in a team category, **or** the actor `can_see_post?` as themselves (FR-020);
  - the post is not deleted;
  - with review before publish on, the actor is a manager (FR-024).

  The team account's edit rules are then checked with a **restricted Guardian for the team user** (`TeamAccounts::RestrictedGuardian`). It overrides `is_staff?`, `is_moderator?`, `is_admin?`, `is_category_group_moderator?` and `is_in_edit_post_groups?` to return `false`, so `can_edit_post?` applies `edit_time_limit_expired?`, locked and archived rules as for a normal author (FR-021). `PostRevisor#revise!(team_user, changes, team_editor: current_user)` performs the edit.
- **Rationale**: Edits must look like the team account's edits, so `last_editor_id` and `PostRevision.user_id` are the team account and revision history shows @Support to the public (FR-038). The restricted Guardian prevents a moderator team account from bypassing edit limits or editing others' posts (FR-018, SC-007). Raw loading is limited by the same predicate (FR-022).
- **Alternatives considered**:
  - *Editing as the writer with the post owned by the team*: rejected. It would require granting writers `can_edit_post?` on others' posts in core Guardian, a much larger blast radius.
  - *Letting a moderator team account keep staff edit powers inside team categories*: rejected by the spec's Assumptions.

## R7. Revision attribution and grace-period folding

- **Decision**: Add a `team_account_post_revisions` table `(post_id, revision_number, editor_id)`, with a row for each version produced by a team edit. `PostRevisor` gains a `team_editor:` option. `edited_by_another_user?` also returns true when the "real editor" of the post's current version differs from `team_editor`. The real editor of version 1 comes from `team_account_posts.writer_id`, and later versions come from `team_account_post_revisions`. With no team row, the real editor is the `last_editor_id` itself. The row for a version is written in `create_revision` and left unchanged in `update_revision`, because folding only happens for the same real editor (FR-023).
- **Rationale**: This keeps the existing folding logic (`grace_period_edit?`, redis original-raw cache) and adds only one extra predicate. Attribution is never lost.
- **Alternatives considered**: Storing the real editor in `post_revisions.modifications`. Rejected because modifications are serialized to everyone who can see revisions, which would leak attribution (FR-038).

## R8. Writer attribution storage and disclosure

- **Decision**: Add `team_account_posts (post_id PK/unique, team_account_id, writer_id, created_at)`. `PostSerializer` gets a `team_writer` attribute with `include_team_writer?`, which is true only when the scope user is staff or resolves to writer/manager for that post's team (R3). Topic-view preloading batches the lookup: one query for all `team_account_posts` of the page's posts, plus one role lookup per distinct team. The attribute is never added to search, RSS, `PostRevisionSerializer`, user export or the public `/posts.json` latest feed (those use `PostSerializer` subclasses or other serializers, so each path is checked by a spec). `WebHookPostSerializer` includes it unconditionally (FR-040).
- **Rationale**: FR-038 requires the check to be independent of group member visibility, and SC-008 requires zero leaks. Serializer-level `include_*?` is the existing Discourse pattern for per-viewer fields.
- **Alternatives considered**: Tying visibility to `Guardian#can_see_group_members?`. Rejected by the spec (public member lists would leak).

## R9. Review before publish

- **Decision**: Register a core `NewPostManager.add_handler` with high priority (`TeamAccounts::ReviewHandler`). When `args[:team_account]` has `review_before_publish` and `args[:team_writer]` is not a manager, it calls `manager.enqueue("team_review")`. `enqueue` is extended to put `team_writer_id` and `team_account_id` into the reviewable payload, using the existing `plugin_payload_attributes` mechanism through a core-registered attribute, and to set `reviewable_by_group_id = team.group_id`. `ReviewableQueuedPost`:
  - `target_created_by` is the team account (it is created by `NewPostManager` with `@user = team_user`);
  - visibility for non-staff is extended so group *owners* of the team group can see and act on it, while members who are only writers cannot;
  - `perform_approve_post` refuses when the performer is the writer recorded in the payload (FR-027);
  - after approval, a `team_account_posts` row is written with the writer from the payload, and the post is created at approval time (existing behaviour);
  - on rejection, the writer is notified with the existing `reviewable_rejected` style notification, sent to the writer instead of `target_created_by`.

  The writer's own "pending posts" list (`/users/:username/pending`) is extended with a query on `payload->>'team_writer_id'` so writers see their queued team posts read-only (US5-6).
- **Rationale**: This reuses the review queue, its UI and the existing reviewable permissions model (`reviewable_by_group_id`). Owner-only visibility needs a small, explicit addition: today `reviewable_by_group` grants all members.
- **Alternatives considered**: A separate team-review table and UI. Rejected; it duplicates the queue. Also considered: setting `reviewable_by_group_id` and keeping member visibility. Rejected because writers must not see each other's queued posts (US5-2).

## R10. Switching into the team account (browser)

- **Decision**: Add `POST /team-accounts/:id/switch` and `POST /team-accounts/switch-back`. Switching uses the same session-exchange machinery as anonymous mode (`with_authenticated_session` → `log_on_user(team_user, team_switch: manager)`). The provider records `user_auth_tokens.switched_by_user_id = manager.id` and retires the manager's token through the existing `AnonymousModeSession.exchange!` path. That path keeps the browser login id stable, so switching back works like `toggle_anon` (`identity` is the master/manager), without re-entering credentials (FR-028). The switched token is a normal token: normal lifetime, rotation and remember-me (FR-030), and no `impersonation_expires_at`.

  `log_on_user` refuses `user.team_account?` unless `opts[:team_switch]` is present and `TeamAccounts::SwitchPolicy` passes. The policy requires a current manager, the feature enabled, the team account not suspended, and a staff manager when the team account is a moderator. When `enforce_second_factor` covers staff and the team account is staff, the manager must have a second factor (FR-031).

  On every authenticated request with a token where `switched_by_user_id` is set, `DefaultCurrentUserProvider#current_user` re-checks that the manager is still an owner and not suspended. This is a single indexed lookup, and the token is revoked if the check fails. This is a backstop to the event-driven revocation (R12) and covers bulk `update_all`/`delete_all` membership paths.
- **Rationale**: This reuses the existing hardened exchange code, including retired-token handling and the login-id continuity that `RetiredUserAuthToken` already provides. It also meets "Signed in by @frank via Switch" (US6-6) through the new column.
- **Alternatives considered**:
  - *Impersonation (`impersonated_user_id`)*: rejected. It is admin-only, has a short time limit (US6-7 forbids that) and its semantics differ.
  - *A new parallel session table*: rejected. It duplicates `user_auth_tokens` behaviour.

## R11. Switching on the mobile app (user API keys)

- **Decision**: Add `user_api_keys.switched_by_user_id`. When the User API key authorization flow (`UserApiKeysController#create`) runs in a browser session switched into a team account, the key is issued to the team user with `switched_by_user_id` copied from the session token. A team account cannot get a user API key without a switched session. `UserGuardian#can_issue_independent_credentials?` returns false for team accounts, with the user-API-key flow as the one exception when the session is switched. Calendar subscriptions, associated accounts and DiscourseConnect provider stay refused. The same per-request backstop as R10 applies to user API keys.
- **Rationale**: This matches how the mobile app connects today (the user API key flow in the browser) and FR-032.
- **Alternatives considered**: A dedicated "switch" scope inside the mobile app. Rejected; it needs app changes outside this repository.

## R12. Revocation when roles change

- **Decision**: Add `TeamAccounts::RevokeAccess.call(team_account, user_ids:, scope: :manager_only | :all)`. It destroys `user_auth_tokens` where `user_id = team_user AND switched_by_user_id IN user_ids`, and revokes matching `user_api_keys` (`revoked_at = now`) and their push subscriptions. Then it publishes `/logout/<team_user_id>` filtered to those client sessions. It is called from:
  - `GroupManager#sync_removal_side_effects` (removal from the team group);
  - `GroupOwnerManager#remove`, which uses `update_all(owner: false)` and so skips model callbacks;
  - the group owner removal path in `GroupsController#remove_owner`/`#remove_member`, through the managers above;
  - `TeamAccounts::Revert`;
  - user suspension of the manager (`User#newly_suspended?` commit hook already exists for shadows).

  The per-request backstop in R10/R11 catches anything missed, and that meets SC-005's "within 1 minute".
- **Rationale**: Explicit revocation meets the spec's "Revocation" assumption. The backstop means there is no window even if a new code path changes membership without calling the hook.
- **Alternatives considered**: Backstop only. Rejected; sessions would stay alive until the next request, and the session list would show stale entries.

## R13. Blocking direct sign-in (FR-006)

- **Decision**: Block in layers:
  1. The central gate: `log_on_user` (both `lib/current_user.rb` and the provider) raises `Discourse::InvalidAccess` for team accounts without `team_switch`.
  2. Friendly early refusal: `SessionController#login_error_check` and `Auth::Result#to_client_hash`/`OmniauthCallbacksController` return a `team_account_login` error. `email_login`, `forgot_password` and `User::CreatePasswordResetToken` refuse team accounts silently, giving the same response as an unknown user so this does not become an enumeration channel.
  3. Credentials removed at conversion (password, second factors, passkeys, email tokens).
  4. DiscourseConnect `lookup_or_create_user` refuses to match a team account (by `external_id` or email).
  5. `UserApiKey`, admin `ApiKey` scoped to the team user: existing ones are revoked at conversion. Creating a single-user admin API key for a team account is refused in `Admin::ApiController` (Assumption: integrations use a writer's key and `as_team_account_id`).
- **Rationale**: Defence in depth. The anonymous-shadow gate in `log_on_user` already proves the central check works.
- **Alternatives considered**: Deactivating the account (`active = false`). Rejected because `current_user` refuses inactive users, which would break switching and posting.

## R14. Conversion and revert

- **Decision**: Implement `TeamAccounts::Convert` and `TeamAccounts::Revert` as `Service::Base` services (see `.skills/discourse-service-authoring`), called from `Admin::TeamAccountsController`.
  - **Convert** contract: `user_id`, `group_id` *or* `new_group_name`, `category_ids` (≥1). Policies: feature enabled, admin actor, convertible user (not admin, not system, not bot, not already a team, not an anonymous shadow), group not already backing a team, under `max_team_accounts`, group not `public_admission`, not automatic, no `automatic_membership_email_domains` if the user is a moderator, and the user not a member of the group (FR-004/005/010). The transaction creates the group if requested (`Groups::Create`), creates `team_accounts` and the categories, removes the password, second factors and passkeys, expires email tokens, calls `revoke_credentials!(family:)` plus all `UserApiKey`, admin `ApiKey` and MCP authorizations, and replaces the primary email with the group's `incoming_email` (first address) or `team+<user_id>@<hostname>.invalid` (`.invalid` TLD, RFC 2606). It then logs `UserHistory.actions[:team_account_convert]`.
  - **Revert**: revokes all switched tokens and keys, deletes `team_accounts` (cascades categories; `team_account_posts` and `team_account_post_revisions` are **kept** for history and keyed by `team_account_id` with `ON DELETE SET NULL`), sets the email to a placeholder, optionally sets a new email and sends a reset, and logs `team_account_revert`.
  - The group cannot be deleted while it backs a team: a `Group` `before_destroy` guard plus a `GroupGuardian#can_delete_group?` check. Later `public_admission`/`automatic_membership_email_domains` changes are refused by a `Group` validation (FR-010).
- **Rationale**: The service-object guidance in `CLAUDE.md`. Contracts and policies map directly onto the refusal scenarios in US2.
- **Alternatives considered**: Controller-level logic. Rejected per `CLAUDE.md`.

## R15. Team notifications tab

- **Decision**: Add `GET /team-accounts/:id/notifications` (paged like `/notifications`) and `PUT /team-accounts/:id/notifications/mark-read`. Writers get a filtered list: exclude `notifications.topic_id` in PM topics and any notification whose topic the writer cannot see as themselves. The filter is a SQL join over `topics`/`categories` through `Guardian#can_see_topic_ids` for the page, with no N+1. Managers get the full list. Unread counts for the badge are added to `CurrentUserSerializer` as `team_accounts: [{ id, username, avatar_template, role, unread_count }]`, using the same writer filter. They are refreshed through a MessageBus channel `/team-account-notifications/<team_account_id>`, published from `Notification` `after_commit` when `user_id` is a team account, and limited to the team group's member ids. Marking read updates the team account's `notifications.read` (FR-036).
- **Rationale**: Reuses the `Notification` storage. Writers only ever get filtered rows (FR-035).
- **Alternatives considered**: Copying notifications to each member. Rejected because of write amplification and inconsistent read state.

## R16. Notification emails (FR-037) and loops

- **Decision**: A team account's `user_option.email_level`/`email_messages_level` stay as configured. `Jobs::UserEmail` skips sending (`skip_reason_type: :team_account_no_incoming_email`) when the recipient is a team account and its group has no `incoming_email`. The address used is the group's first `incoming_email`, which conversion copies to the primary email and `TeamAccounts::SyncEmail` keeps in sync when the group's incoming email changes. Loop guard: `Email::Receiver` raises a new `TeamAccountLoopError` (handled like `FromReplyByAddressError`, silently dropped) when the destination is a team group's incoming address and either `@from_email == SiteSetting.notification_email` or the mail carries the `X-Discourse-Team-Account` header that `Email::MessageBuilder` adds to team notification emails.
- **Rationale**: The `.invalid` placeholder never delivers. The explicit header makes the loop guard deterministic and independent of `block_auto_generated_emails`.
- **Alternatives considered**: Relying on `Auto-Submitted` detection. Rejected because it can be turned off by a setting.

## R17. Staff action log and group action log

- **Decision**: New `UserHistory.actions`: `team_account_convert`, `team_account_revert`, `team_account_review_changed`, `team_account_categories_changed`, with matching `StaffActionLogger#log_team_account_*` methods and admin log filters. Team staffing history reuses `GroupHistory` (`add_user_to_group`, `make_user_group_owner`, etc.) without changes (US3-6).
- **Rationale**: Existing audit surfaces.

## R18. Webhooks (FR-040)

- **Decision**: `WebHookPostSerializer` adds `team_writer: { id, username }`. It is included when the post has a `team_account_posts` row and evaluated without the viewer check, because webhooks are configured by admins.
- **Rationale**: The spec asks for this explicitly. The payload is admin-only.

## R19. Site settings

- **Decision**: In `config/site_settings.yml` (area `users`, see `.skills/discourse-site-settings`):
  - `enable_team_accounts` (bool, default `false`, `client: true`)
  - `max_team_accounts` (integer, default `10`, min `1`, max `100`)
- **Rationale**: FR-041.

## R20. HTTP API surface and JSON:API Kit

- **Decision**: New endpoints are conventional Rails controllers (`TeamAccountsController`, `Admin::TeamAccountsController`) returning Discourse-style JSON with serializers, following the response-code rules in `CLAUDE.md`. Posting and editing reuse `/posts` with the new `as_team_account_id` parameter. The JSON:API Kit (`lib/json_api_kit`, owned per `CODEOWNERS`) is **not** used and **not** changed.
- **Rationale**: The Kit is only used for an admin-only `Api::GroupsController` today. The existing composer, review queue and user-menu clients use classic endpoints. No Kit change is needed, so no owner approval is required.
- **Alternatives considered**: Exposing team accounts as a JSON:API Kit resource. Deferred; it is unnecessary for v1 and would require coordination with `@discourse/dev-xp`.

## R21. Frontend approach

- **Decision**:
  - The composer **author picker** is a small Glimmer component built from ui-kit `DMenu`/`DButton` and rendered in the composer's reply-to/action area. It shows only when `currentUser.team_accounts` has an entry whose `category_ids` contains the composer's category, and the action is not a PM. It defaults to "Me" every time the composer opens (Edge case). The selection is sent as `as_team_account_id`, and the composer avatar switches to the team's.
  - Edit button on team posts: `PostSerializer#can_edit_as_team` (per viewer) drives the post menu Edit button. Editing passes `as_team_account_id`.
  - The **"written by @x"** line is a post-content-adjacent component, rendered when `post.team_writer` is present.
  - **User menu**: a "Team" notifications tab per team (registered in the core tab list), plus a "Switch to @team" item in the profile tab for managers.
  - **Switch banner**: a global notice component shown when `currentUser.switched_from` is present, with a "Switch back" `DButton`.
  - **Group page** "Team" tab (writers/managers/staff), using FormKit for managers' category and review edits.
  - **Admin user page**: "Convert to team account" and "Revert" actions that open a FormKit modal with a group chooser (or a new group name) and a category selector.
  - Strings are in `config/locales/client.en.yml` in sentence case. CSS uses BEM.
- **Rationale**: `CLAUDE.md` UI rules: ui-kit primitives, FormKit, BEM, translatable sentence-case strings, and the frontend conventions skill.

## R22. Testing strategy

- **Decision**:
  - RSpec model specs (`TeamAccount`, `User#team_account?`)
  - Service specs (`Convert`, `Revert`, `UpdateSettings`, `RevokeAccess`)
  - Guardian/policy specs (`ActAs`, `SwitchPolicy`, `RestrictedGuardian`), with a matrix for writer, manager, staff manager, non-member, silenced writer, suspended team and moderator team
  - Request specs for `/posts` (create and edit as team), `/team-accounts/*`, `/admin/team-accounts/*`, the sign-in routes (password, email login, reset, OAuth, DiscourseConnect) and user API keys
  - `PostRevisor` specs for per-editor folding
  - `NewPostManager`/`ReviewableQueuedPost` specs
  - Serializer leak specs that walk every surface named in SC-008
  - `Email::Receiver` loop spec
  - System specs (page objects) for the author picker, switch and back, the Team tab and the admin convert modal
  - QUnit component tests for the picker and banner

  This follows `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.
- **Rationale**: Security-heavy behaviour (SC-005, SC-007, SC-008) needs explicit negative tests.
