---

description: "Task list for Team Accounts implementation"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but plan.md (gates G13/G14, research R22) and quickstart.md plan explicit RSpec and QUnit coverage, and SC-005, SC-007 and SC-008 can only be shown by negative tests. Each story lists its test tasks first. Write them per `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`, and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1…US8)
- Every task names its exact file path(s)

## Path Conventions

Discourse monolith (plan.md › Project Structure): server in `app/`, `lib/`, `config/`, `db/migrate/`; client in `frontend/discourse/app/` and `frontend/discourse/admin/`; specs in `spec/` and `frontend/discourse/tests/`; TS type tests in `frontend/discourse/type-tests/`. Load the skills named in `CLAUDE.md` for each kind of change: `discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these were decided here. Revisit them in `/speckit-analyze` or review.

1. **Story order**: Phases follow spec.md order (US1, US2, US3 are all P1). US1 can be built and tested first by creating team accounts with the fabricator (T019). The shippable MVP still needs all three P1 stories, because conversion and the sign-in block (US2) and revocation (US3) are security requirements.
2. **Attribution display belongs to US8**: plan.md's phasing puts the "written by" line and the `PostSerializer#team_writer` leak tests in US1. Spec.md assigns attribution to US8 (P3), and US1 only needs the writer *recorded* (`team_account_posts`). The serializer field, the topic-view preload, the leak sweep and the UI line are therefore in US8. Until US8 ships, `team_writer` is never serialized, so nothing can leak.
3. **Queued-post visibility (deviation from data-model.md §7 and research R9)**: `Reviewable` declares `self.ignored_columns = [:reviewable_by_group_id]`, and `Reviewable.viewable_by` returns `none` for non-staff users who are not category group moderators. So `reviewable_by_group_id` cannot hold the team group. Instead, US5 extends `Reviewable.viewable_by` and `UserGuardian#can_see_review_queue?` with a team-manager branch that matches `reviewables.type = 'ReviewableQueuedPost'` and `(payload->>'team_account_id')::int` against the team accounts whose group the user owns. The payload fields stay as data-model.md defines them. No schema change is needed.
4. **Revision attribution**: data-model.md §9 lists `PostRevisionSerializer` as "not carrying attribution", and contracts/posts-api.md adds `team_editor` for staff and team members. Both hold: `team_editor` is added behind an `include_team_editor?` check that allows only staff and the team's writers and managers, and the key is left out for everyone else (US4).
5. **Shared pieces moved to Foundational**: `TeamAccounts::RevokeAccess`, `TeamAccountSerializer`, a skeleton `TeamAccountsController` and the base `CurrentUserSerializer#team_accounts` are used by several stories (US2, US3, US5–US8), so they live in Phase 2.
6. **Settings endpoint in US5, settings UI in US8**: `TeamAccounts::UpdateSettings` and `PUT /team-accounts/:id` are built in US5, because US5 needs a way to turn review on. The group Team tab form that calls the endpoint is built in US8.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag and shared strings

- [X] T001 Add `enable_team_accounts` (bool, default false, `client: true`, area `users`) and `max_team_accounts` (integer, default 10, min 1, max 100) to `config/site_settings.yml`, with descriptions in `config/locales/server.en.yml` under `site_settings.*` (research R19, FR-041; follow `.skills/discourse-site-settings`)
- [X] T002 [P] Add the shared server strings to `config/locales/server.en.yml`: `team_accounts.errors.not_allowed`, `team_accounts.errors.edit_requires_manager`, `team_accounts.errors.switch_requires_staff`, `team_accounts.errors.switch_requires_2fa`, `groups.errors.backs_team_account`, `login.team_account` and `reviewables.team_account.cannot_approve_own` (sentence case, placeholders instead of concatenation)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, role resolution, Guardian entry points and shared serializers that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational

- [X] T003 [P] Write model specs in `spec/models/team_account_spec.rb`: associations, the at-least-one-category and `max_team_accounts` validations, `#team_category?`, `#role_for`, uniqueness of `user_id`/`group_id`, `User#team_account?` and `User#team_memberships`
- [X] T004 [P] Write `TeamAccounts::Role` specs in `spec/lib/team_accounts/role_spec.rb`: owner → `:manager`, member → `:writer`, non-member → `nil`, plus `nil` for the team user itself, another team account, an anonymous shadow, staged, inactive, suspended and silenced users (R3, FR-009, FR-013, FR-017), and one query per lookup, memoized per Guardian
- [X] T005 [P] Write `TeamAccounts::RevokeAccess` specs in `spec/services/team_accounts/revoke_access_spec.rb`: destroys switched `user_auth_tokens`, sets `revoked_at` on switched `user_api_keys`, removes their push subscriptions, publishes `/logout/<team_user_id>`, and leaves the team account's other tokens and other managers' tokens alone, for both `scope: :manager_only` and `scope: :all` (R12)

### Implementation for Foundational

- [X] T006 Generate and write the migration `db/migrate/*_create_team_accounts.rb` with `bin/rails g migration CreateTeamAccounts`. It creates `team_accounts` with columns, foreign keys, nullability, defaults and unique indexes per data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.converted_by_id` and `TeamAccount.created_at`/`updated_at`. It also creates `team_account_categories` per data-model.md `TeamAccountCategory.team_account_id` and `TeamAccountCategory.category_id`, with the unique `(team_account_id, category_id)` index and the `(category_id)` index (`.skills/discourse-migration`)
- [X] T007 Generate and write the migration `db/migrate/*_create_team_account_posts.rb` (timestamped after T006). It creates `team_account_posts` per data-model.md `TeamAccountPost.post_id`, `TeamAccountPost.team_account_id`, `TeamAccountPost.team_user_id`, `TeamAccountPost.writer_id`, `TeamAccountPost.approved_by_id` and `TeamAccountPost.created_at`, with the indexes listed there. It also creates `team_account_post_revisions` per data-model.md `TeamAccountPostRevision.post_id`, `TeamAccountPostRevision.revision_number`, `TeamAccountPostRevision.editor_id` and `TeamAccountPostRevision.created_at`, with the unique `(post_id, revision_number)` index
- [X] T008 [P] Generate and write the migration `db/migrate/*_add_switched_by_user_id_to_sessions.rb`. It adds data-model.md `UserAuthToken.switched_by_user_id` and `UserApiKey.switched_by_user_id`, each with its FK and partial index as specified there
- [ ] T009 Run `bin/rails db:migrate` and `RAILS_ENV=test bin/rails db:migrate`, and refresh the schema annotation comments of the touched models (depends on T006–T008)
- [X] T010 [P] Create `app/models/team_account.rb` per data-model.md §1: associations, `scope :for_category`, `#team_category?` on preloaded ids, `#role_for(user)` delegating to `TeamAccounts::Role`, and validations for at least one category and the `max_team_accounts` limit on create. Map the column rules from data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish` and `TeamAccount.converted_by_id` (model-level uniqueness and presence)
- [X] T011 [P] Create `app/models/team_account_category.rb` (`belongs_to :team_account`, `belongs_to :category`; uniqueness per data-model.md `TeamAccountCategory.team_account_id` and `TeamAccountCategory.category_id`)
- [X] T012 [P] Create `app/models/team_account_post.rb` (`belongs_to :post`, `:team_account` optional, `:writer` optional, `:approved_by` optional; presence and uniqueness per data-model.md `TeamAccountPost.post_id` and `TeamAccountPost.team_user_id`; optionality per `TeamAccountPost.team_account_id`, `TeamAccountPost.writer_id` and `TeamAccountPost.approved_by_id`)
- [X] T013 [P] Create `app/models/team_account_post_revision.rb` (`belongs_to :post`, `:editor` optional; uniqueness per data-model.md `TeamAccountPostRevision.post_id` + `TeamAccountPostRevision.revision_number`; optionality per `TeamAccountPostRevision.editor_id`) with a class method `real_editor_id_for(post)` that implements the "real editor of a post's current version" rule in data-model.md §4
- [X] T014 Add `has_one :team_account, dependent: :destroy`, a memoized `#team_account?` and `#team_memberships` to `app/models/user.rb` (data-model.md "User additions")
- [X] T015 [P] Add `has_one :team_account` to `app/models/group.rb`. The destroy guard and admission validation come in US3
- [X] T016 [P] Add `belongs_to :switched_by, class_name: "User", optional: true` to `app/models/user_auth_token.rb` and `app/models/user_api_key.rb` (data-model.md `UserAuthToken.switched_by_user_id`, `UserApiKey.switched_by_user_id`)
- [X] T017 [P] Append `team_account_convert`, `team_account_revert`, `team_account_review_changed` and `team_account_categories_changed` at the next free integers of `UserHistory.actions`, and add them to `UserHistory.staff_actions`, in `app/models/user_history.rb` (data-model.md §8 `UserHistory.action`)
- [X] T018 [P] Add `log_team_account_convert`, `log_team_account_revert`, `log_team_account_review_changed` and `log_team_account_categories_changed` to `app/services/staff_action_logger.rb`, recording the fields described in data-model.md §8 (R17)
- [X] T019 [P] Create `spec/fabricators/team_account_fabricator.rb`: a `:team_account` with a user, a group and one category, plus helpers or transients to add a writer (member) and a manager (owner)
- [X] T020 Create `lib/team_accounts/role.rb` (`TeamAccounts::Role.for(actor, team_account)`): one `group_users` lookup on `(group_id, user_id)`, with the exclusions from R3. Make T004 pass
- [X] T021 Create `lib/guardian/team_account_guardian.rb` with a per-Guardian memoized role cache and these predicates: `team_role(team_account)`, `can_see_team?(team_account)` (writer, manager or staff), `can_manage_team?(team_account)` (manager or staff), `can_act_as_team?` (stub returning false until US1), `can_switch_to_team?` (stub returning false until US6) and `can_see_team_writer?(team_account)` (staff or writer/manager; independent of group member visibility, FR-038). Include it in `lib/guardian.rb`
- [X] T022 Create `app/services/team_accounts/revoke_access.rb` (`Service::Base`, params `team_account`, `user_ids`, `scope: :manager_only | :all`) per R12. Make T005 pass
- [X] T023 [P] Create `app/serializers/team_account_serializer.rb` with the `TeamAccount` shape in contracts/team-accounts-api.md (`id`, `user`, `group`, `category_ids`, `review_before_publish`, `role`, `can_manage`, `can_switch` via the scope's Guardian)
- [X] T024 Add `team_accounts` (id, user_id, username, avatar_template, role, category_ids, review_before_publish) to `app/serializers/current_user_serializer.rb`, preloaded in one query from `User#team_memberships` and omitted when `enable_team_accounts` is off (data-model.md §9). Add the context to `spec/serializers/current_user_serializer_spec.rb`
- [X] T025 [P] Add the `team_accounts` and `switched_from` fields to the current-user field interface in `frontend/discourse/app/models/user.ts`, and update `frontend/discourse/type-tests/models/user-test.ts` ("Model types follow the server" in `.skills/discourse-writing-typescript`)
- [X] T026 Create the `app/controllers/team_accounts_controller.rb` skeleton: `requires_login`, a `before_action` that raises `Discourse::NotFound` when `enable_team_accounts` is off (except `switch_back`), and a `find_team_account` that raises `NotFound` unless `guardian.can_see_team?`. Add an empty `resources`-style route block for `/team-accounts` in `config/routes.rb`

**Checkpoint**: Foundation ready. User story implementation can now begin.

---

## Phase 3: User Story 1 - Writer replies and creates topics as the team (Priority: P1) 🎯 MVP

**Goal**: A writer or manager can choose the team in the composer author picker in team categories, and the post is created as the team account with the writer recorded.

**Independent Test**: Fabricate a team account (T019), add a user to its group, have that user reply as the team in a team category, and check that the post's `user_id` is the team user and that a `team_account_posts` row records the writer. The refusal cases in US1-3…6 return 403 and create nothing.

### Tests for User Story 1

- [X] T027 [P] [US1] Write `TeamAccounts::ActAs#can_post?` specs in `spec/lib/team_accounts/act_as_spec.rb` covering this matrix: writer, manager, non-member, silenced, suspended or inactive writer, suspended or silenced team account, moderator team account, the team user itself, an anonymous shadow, feature off, a non-team category, a PM / `target_recipients`, a closed topic in a team category that the team can post in (US1-4), and subcategories not counted automatically (data-model.md §2)
- [X] T028 [P] [US1] Add a "team account" context for `POST /posts` to `spec/requests/posts_controller_spec.rb`: published as the team (post count and notifications come from the team), 403 `team_account_not_allowed` with nothing created for every refusal, including through a non-member's API key (US1-6), 429 when the writer's own limiter is exhausted (and rolled back on validation failure), and staff-gated params (`is_warning`, `whisper`, `skip_validations`, `created_at`, `import_mode`, `embed_url`, `external_id`, `auto_track`, `target_*`) decided by the writer's Guardian (R4, R5)
- [X] T029 [P] [US1] Add a context to `spec/lib/post_creator_spec.rb`: with `team_writer:`/`team_account:` opts, a `team_account_posts` row is written in the same transaction, and no row is left when creation fails
- [X] T030 [P] [US1] Write the QUnit component test `frontend/discourse/tests/integration/components/team-author-picker-test.gjs`: hidden outside team categories and for PMs, defaults to "Me" on every open, resets when the category changes to a non-team category, and sets `asTeamAccountId` when the team is chosen

### Implementation for User Story 1

- [X] T031 [US1] Create `lib/team_accounts/act_as.rb` (`TeamAccounts::ActAs.new(actor:, team_account:)`) with `#can_post?(category_id:, topic:, archetype:, target_recipients:)` implementing checks 1–6 of contracts/posts-api.md `POST /posts`, a `#failure_reason`, and `#perform_writer_rate_limit!(kind)` / `#rollback_writer_rate_limit!` using the writer's own `create_post`/`create_topic` `RateLimiter` keys (R4, R5). Make T027 pass
- [X] T032 [US1] Implement `can_act_as_team?(team_account, topic:/category_id:)` in `lib/guardian/team_account_guardian.rb` by delegating to `TeamAccounts::ActAs`
- [X] T033 [US1] Pass `team_writer` and `team_account` through `lib/new_post_manager.rb` into the `PostCreator` opts. They must never reach the reviewable payload unless the US5 handler adds them, and must not appear in the serialized `NewPostManager` args
- [X] T034 [US1] In `lib/post_creator.rb`, insert a `TeamAccountPost` inside the creation transaction when `opts[:team_writer]` is present, setting data-model.md `TeamAccountPost.post_id`, `TeamAccountPost.team_account_id`, `TeamAccountPost.team_user_id` (team user at publish time) and `TeamAccountPost.writer_id` (FR-019). Make T029 pass
- [X] T035 [US1] Handle `as_team_account_id` in `PostsController#create` in `app/controllers/posts_controller.rb`: load the team account (404 if missing), build `create_params` with the caller's Guardian, call `TeamAccounts::ActAs`, return 403 `team_account_not_allowed` (`team_accounts.errors.not_allowed`) on refusal, apply the writer rate limiter, then run `NewPostManager.new(team_user, params.merge(team_writer: current_user, team_account:))`. Make T028 pass
- [X] T036 [P] [US1] Add a tracked `asTeamAccountId`, register it with `Composer.serializeOnCreate("as_team_account_id", "asTeamAccountId")`, and reset it to `null` on every open and whenever the category becomes a non-team category or the action becomes a PM, in `frontend/discourse/app/models/composer.ts`. Update its types
- [X] T037 [US1] Create `frontend/discourse/app/components/composer/team-author-picker.gjs` (contracts/ui.md U1): a `DMenu` + `DButton` with "Me" and "@{team}" options, shown only when `currentUser.team_accounts` has an entry whose `category_ids` include the composer category (or the reply topic's category) and the action is not a PM. Choosing the team swaps the composer avatar. Use BEM class `team-author-picker`. Make T030 pass
- [X] T038 [US1] Mount `<TeamAuthorPicker>` in the `.reply-to` area of `frontend/discourse/app/components/composer-container.gjs`
- [X] T039 [P] [US1] Add the picker strings (`js.composer.team_author_picker.me`, `.as_team`, `.label`) to `config/locales/client.en.yml`, and styles in `app/assets/stylesheets/common/components/team-accounts.scss`, imported from `app/assets/stylesheets/common/components/_index.scss` (BEM, colour custom properties; `.skills/discourse-writing-html-css`)
- [X] T040 [US1] Add the page object `spec/system/page_objects/components/team_author_picker.rb` and a US1 context in `spec/system/team_accounts_spec.rb`: a writer replies as the team in a team category, the picker is absent in a non-team category, and the picker defaults to "Me" when the composer reopens

**Checkpoint**: Writers can post as a (fabricated) team account in team categories; every refusal path is covered.

---

## Phase 4: User Story 2 - Admin converts an existing account into a team account (Priority: P1)

**Goal**: Admins convert and revert accounts from the admin user page, and team accounts cannot sign in directly by any route.

**Independent Test**: Convert a regular account that has posts, badges and a password. Its id, username, post count, badges, trust level and memberships stay unchanged, and password, email-login, reset, OAuth, DiscourseConnect and admin-API-key routes are all refused. Revert it, and the convert and revert both appear in the staff action log.

### Tests for User Story 2

- [X] T041 [P] [US2] Write service specs in `spec/services/team_accounts/convert_spec.rb`: success with an existing group and with `new_group_name`; identity kept (FR-002); password, second factors, passkeys and email tokens removed; tokens, user API keys, admin API keys and MCP authorizations revoked; email set to the group's incoming email or `team+<id>@<host>.invalid`; staff log written; and one failure per policy (admin, system, bot, anonymous shadow, already a team, member of the group, group already backing a team, `max_team_accounts`, `public_admission`, automatic group, email domains on a moderator account, no categories, feature off, non-admin actor)
- [X] T042 [P] [US2] Write service specs in `spec/services/team_accounts/revert_spec.rb`: the row is deleted while `team_account_posts`/`team_account_post_revisions` are kept with `team_account_id` nulled, switched access is revoked through `RevokeAccess`, the email becomes a placeholder or the new email, the password reset is optional, and the staff log is written
- [X] T043 [P] [US2] Write request specs in `spec/requests/admin/team_accounts_controller_spec.rb` (201/403/422 for convert, 200/403/422 for revert, per contracts/team-accounts-api.md) and add team context to `spec/requests/admin/users_controller_spec.rb` for the `AdminDetailedUserSerializer` fields
- [X] T044 [P] [US2] Add "team account" contexts for the sign-in refusals in contracts/team-accounts-api.md › Sign-in surfaces to `spec/requests/session_controller_spec.rb` (password, email-login request and redemption, forgot password with no enumeration and no email), `spec/requests/omniauth_callbacks_controller_spec.rb` (quickstart.md names `spec/requests/users/…`, which does not exist; use this path), `spec/models/discourse_connect_spec.rb`, `spec/services/user/create_password_reset_token_spec.rb`, `spec/requests/admin/api_controller_spec.rb` (422) and `spec/requests/user_api_keys_controller_spec.rb` (403 without a switched session)
- [X] T045 [P] [US2] Add a context to `spec/lib/auth/default_current_user_provider_spec.rb`: `log_on_user(team_user)` without `team_switch` raises `Discourse::InvalidAccess`, and so does the `lib/current_user.rb` helper

### Implementation for User Story 2

- [X] T046 [US2] Add `TeamAccount.conversion_blockers(user, group: nil)` to `app/models/team_account.rb`. It returns translated reasons for the user-level and group-level rules in data-model.md §1 "Validation rules" and is shared by the Convert policies and the admin serializer. Add the reason strings to `config/locales/server.en.yml` under `team_accounts.convert.errors.*`
- [X] T047 [US2] Create `app/services/team_accounts/convert.rb` (`Service::Base`) per R14: contract (`user_id`, `group_id` xor `new_group_name`, `category_ids` ≥ 1), policies built on `conversion_blockers`, and a transaction that creates the group via `Groups::Create` if asked, creates the `team_accounts` row (data-model.md `TeamAccount.converted_by_id` = acting admin) and the categories, strips credentials, revokes all sessions and keys (`revoke_credentials!`, `UserApiKey`, `ApiKey`, MCP authorizations), replaces the primary email, and calls `StaffActionLogger#log_team_account_convert`. Make T041 pass
- [X] T048 [US2] Create `app/services/team_accounts/revert.rb` (`Service::Base`) per R14: params `team_account_id`, optional `new_email`, `send_password_reset`; calls `TeamAccounts::RevokeAccess` with `scope: :all`, destroys the row, sets the email, optionally sends the reset, and logs `log_team_account_revert`. Make T042 pass
- [X] T049 [US2] Create `app/controllers/admin/team_accounts_controller.rb` (`create` → Convert returning 201 `{ team_account }`; `destroy` → Revert returning 200 `{ user: AdminDetailedUserSerializer }`) and add `post "/admin/team-accounts"` / `delete "/admin/team-accounts/:id"` in the admin scope of `config/routes.rb`. Make T043 pass
- [X] T050 [P] [US2] Add `team_account`, `can_convert_to_team_account` and `convert_to_team_account_blockers` to `app/serializers/admin_detailed_user_serializer.rb`
- [X] T051 [US2] Add the central sign-in gate (R13 layer 1) to `log_on_user` in `lib/auth/default_current_user_provider.rb` and `lib/current_user.rb`: raise `Discourse::InvalidAccess` for `user.team_account?` unless `opts[:team_switch]` is present. US6 adds the `SwitchPolicy` check. Make T045 pass
- [X] T052 [US2] Add friendly early refusals to `app/controllers/session_controller.rb`: `login_error_check` returns `{ error: I18n.t("login.team_account"), reason: "team_account" }`; `email_login` redemption returns `{ error }`; the email-login request and `forgot_password` give the unknown-user response
- [X] T053 [P] [US2] Make `app/services/user/create_password_reset_token.rb` refuse team accounts silently, with the same result as an unknown user
- [X] T054 [P] [US2] Add a `team_account` failure to `lib/auth/result.rb` (`to_client_hash`) and return it from `app/controllers/users/omniauth_callbacks_controller.rb` when the matched user is a team account
- [X] T055 [P] [US2] Make `lookup_or_create_user` in `app/models/discourse_connect.rb` never match a team account by `external_id` or email, raising the `login.team_account` refusal
- [X] T056 [P] [US2] Make `can_issue_independent_credentials?` return false for team accounts in `lib/guardian/user_guardian.rb` (the switched-session exception comes in US6). Refuse single-user admin API keys for team accounts with 422 in `app/controllers/admin/api_controller.rb`
- [X] T057 [P] [US2] Refuse key authorization with 403 for team-account sessions in `app/controllers/user_api_keys_controller.rb`. US6 relaxes this for switched sessions
- [X] T058 [P] [US2] Add `team_account`, `can_convert_to_team_account` and `convert_to_team_account_blockers` to `AdminUserFields`, and add `convertToTeamAccount({ groupId, newGroupName, categoryIds })` and `revertTeamAccount({ newEmail, sendPasswordReset })`, in `frontend/discourse/admin/models/admin-user.ts`. Update `frontend/discourse/type-tests/models/admin-users-test.ts`
- [X] T059 [P] [US2] Create the FormKit `DModal` `frontend/discourse/admin/components/modal/convert-to-team-account.gjs` (U10): choose an existing group (`GroupChooser`) or a new group name prefilled with `<username>-team`, required `CategorySelector`, and server errors shown inline
- [X] T060 [P] [US2] Create the FormKit `DModal` `frontend/discourse/admin/components/modal/revert-team-account.gjs` (U10): optional new email and a "Send password reset" checkbox
- [X] T061 [US2] Add to `frontend/discourse/admin/templates/admin-user/index.gjs` a "Convert to team account" button (disabled, with blocker reasons) and, for team accounts, a "Team account" section with a "Revert to normal account" button, both opening the modals from T059/T060
- [X] T062 [P] [US2] Add the admin strings to `config/locales/client.en.yml`: `admin.user.team_account.*` (buttons, modal labels, help text) and `admin.logs.staff_actions.actions.team_account_convert|team_account_revert|team_account_review_changed|team_account_categories_changed`
- [X] T063 [US2] Add the page object `spec/system/page_objects/modals/convert_to_team_account.rb` and a US2 context in `spec/system/team_accounts_spec.rb`: an admin converts a user from the admin user page and then reverts it

**Checkpoint**: Real team accounts can be created and reverted, and direct sign-in is blocked everywhere.

---

## Phase 5: User Story 3 - Team membership is managed through the team group (Priority: P1)

**Goal**: Group membership decides who is on the team. Losing a role revokes switched access immediately, and the group's settings cannot open self-service access.

**Independent Test**: Add a member and an owner and check `can_act_as_team?` / the CurrentUser `team_accounts` role. Remove ownership and membership and check that switched tokens and keys (fabricated with `switched_by_user_id`) are revoked at once, that the next act-as request is refused, that `public_admission` cannot be turned on and that the group cannot be deleted.

### Tests for User Story 3

- [X] T064 [P] [US3] Add a "team group" context to `spec/models/group_spec.rb`: `destroy` is aborted with `groups.errors.backs_team_account`; `public_admission = true` is invalid; `automatic_membership_email_domains` is invalid only for a moderator team account; the team user cannot be added as a member (FR-013)
- [X] T065 [P] [US3] Add contexts to `spec/lib/group_manager_spec.rb` and `spec/lib/group_owner_manager_spec.rb`: removing a member calls `RevokeAccess` with `scope: :all`, and removing ownership calls it with `scope: :manager_only`. Add a request-level check in `spec/requests/groups_controller_spec.rb` for `remove_member` / `remove_owner` and for `DELETE /groups/:id` on a team group
- [X] T066 [P] [US3] Add a context to `spec/models/user_spec.rb`: suspending a manager revokes their switched access for every team they own

### Implementation for User Story 3

- [X] T067 [US3] In `app/models/group.rb`, add a `before_destroy` guard that throws `:abort` with `groups.errors.backs_team_account`, and `validate :team_account_membership_rules` (FR-010)
- [X] T068 [P] [US3] Make `can_delete_group?` return false for groups that back a team account in `lib/guardian/group_guardian.rb`
- [X] T069 [P] [US3] Refuse adding a team account to its own team group (and as a member of any team group, FR-013) with a validation in `app/models/group_user.rb`
- [X] T070 [US3] Call `TeamAccounts::RevokeAccess` (`scope: :all`) for removed users of a team group in `lib/group_manager.rb` (`sync_removal_side_effects` or the equivalent removal path)
- [X] T071 [US3] Call `TeamAccounts::RevokeAccess` (`scope: :manager_only`) after the `update_all(owner: false)` in `GroupOwnerManager#remove` in `lib/group_owner_manager.rb`
- [X] T072 [US3] Revoke switched access for all teams the user owns from the existing suspension commit hook in `app/models/user.rb` (R12). Make T064–T066 pass
- [X] T073 [P] [US3] Expose `backs_team_account` and `team_account_moderator` (only to users who can manage the group) in `app/serializers/group_show_serializer.rb`. Update `frontend/discourse/app/models/group.ts` and `frontend/discourse/type-tests/models/group-test.ts`
- [X] T074 [US3] For team groups, disable "Anyone can join" and (for moderator teams) email-domain membership, each with a help line, in `frontend/discourse/app/components/groups-form-membership-fields.gjs` (U9). Add the strings to `config/locales/client.en.yml` under `groups.team_account.*`

**Checkpoint**: All P1 stories are done. This is the shippable MVP (behind `enable_team_accounts`).

---

## Phase 6: User Story 4 - Writers keep the team's posts up to date (Priority: P2)

**Goal**: Writers and managers edit team-authored, non-PM posts as the team, under the team account's normal edit rules, with each real editor recorded.

**Independent Test**: Writer A posts as the team, writer B edits it as the team within the grace period, and a new revision attributed to B is created. Editing another user's post, a team PM, a locked post or (with review on) a writer's edit is refused with 403.

### Tests for User Story 4

- [X] T075 [P] [US4] Write `TeamAccounts::RestrictedGuardian` specs in `spec/lib/team_accounts/restricted_guardian_spec.rb`: a moderator team user loses staff edit powers (others' posts, edit time limit, locked posts, archived topics, `edit_post_allowed_groups`, category group moderation)
- [X] T076 [P] [US4] Add `#can_edit?` contexts to `spec/lib/team_accounts/act_as_spec.rb`: a team-authored post in a team category; outside team categories but visible to the actor; not visible; another user's post; a PM; a deleted post; and review on with a writer (refused) or a manager (allowed)
- [X] T077 [P] [US4] Add a "team editor" context to `spec/lib/post_revisor_spec.rb`: `last_editor_id` and `PostRevision.user_id` are the team user; a `team_account_post_revisions` row is written per new version; two editors inside the grace period produce two revisions while the same editor folds; collapsing an empty revision deletes its row (data-model.md §4)
- [X] T078 [P] [US4] Add "team account" contexts to `spec/requests/posts_controller_spec.rb` for `PUT /posts/:id`, `GET /posts/:id.json` and `GET /posts/:id/raw` with `as_team_account_id`: success, 403 `team_account_not_allowed`, 403 `team_account_edit_requires_manager`, first-post title or category change limited to team categories, and no raw for others' posts or PMs. Add `GET /posts/:id/revisions/:n.json` with `team_editor` present for staff and the team and absent for others (Decision 4)
- [X] T079 [P] [US4] Add a `can_edit_as_team` context to `spec/serializers/post_serializer_spec.rb`

### Implementation for User Story 4

- [X] T080 [US4] Create `lib/team_accounts/restricted_guardian.rb` (`TeamAccounts::RestrictedGuardian < Guardian`, overriding `is_staff?`, `is_moderator?`, `is_admin?`, `is_category_group_moderator?` and `is_in_edit_post_groups?` to return false) per R6. Make T075 pass
- [X] T081 [US4] Add `#can_edit?(post)` and `#can_load_raw?(post)` to `lib/team_accounts/act_as.rb` per contracts/posts-api.md `PUT /posts/:id` (including the RestrictedGuardian check and the manager-only rule when review is on), with failure reasons `:not_allowed` and `:edit_requires_manager`. Add `can_edit_as_team?(post)` to `lib/guardian/team_account_guardian.rb`. Make T076 pass
- [X] T082 [US4] In `lib/post_revisor.rb`, add a `team_editor:` option. Extend `edited_by_another_user?` (or `should_create_new_version?`) to compare `TeamAccountPostRevision.real_editor_id_for(post)` with `team_editor`. In `create_revision`, write a row with data-model.md `TeamAccountPostRevision.post_id`, `TeamAccountPostRevision.revision_number` (= `post_revisions.number`) and `TeamAccountPostRevision.editor_id`, and delete the row when an emptied revision is destroyed. Make T077 pass
- [X] T083 [US4] Handle `as_team_account_id` in `update`, `show` (raw only when `can_load_raw?`) and `markdown_id` in `app/controllers/posts_controller.rb`. Edits call `PostRevisor#revise!(team_user, changes, team_editor: current_user)`. Return 403 with `team_accounts.errors.edit_requires_manager` when review is on and the caller is a writer. Restrict first-post category changes to team categories. Make T078 pass
- [X] T084 [US4] Add `can_edit_as_team` (team account id) to `app/serializers/post_serializer.rb`, evaluated with the viewer's memoized team roles, and preload the viewer's team accounts once per topic view in `lib/topic_view.rb` so there is no N+1. Make T079 pass
- [X] T085 [P] [US4] Add `team_editor: {id, username}` behind `include_team_editor?` (staff, or writer/manager of the post's team) to `app/serializers/post_revision_serializer.rb`, reading `team_account_post_revisions` for the revision number (Decision 4)
- [X] T086 [P] [US4] Add a tracked `can_edit_as_team` to `PostFields` in `frontend/discourse/app/models/post.ts`, and update `frontend/discourse/type-tests/models/post-test.ts`
- [X] T087 [US4] Show the Edit button when `post.can_edit_as_team` is set in `frontend/discourse/app/components/post/menu/buttons/edit.gjs`. When editing through it, set `composer.asTeamAccountId`, load the post with `as_team_account_id`, and send it on save via `_update_serializer` in `frontend/discourse/app/models/composer.ts` (U3)
- [X] T088 [P] [US4] Show "Edited by @{username} for the team" in the revision history modal when `team_editor` is present, in `frontend/discourse/app/components/modal/history.gjs`, with the string in `config/locales/client.en.yml`
- [X] T089 [US4] Add a US4 context to `spec/system/team_accounts_spec.rb`: a second writer opens a team post with Edit, saves, and the post shows the team as the last editor

**Checkpoint**: Team posts can be maintained by any writer, within the team account's own edit rules.

---

## Phase 7: User Story 5 - Review before publish for regulated teams (Priority: P2)

**Goal**: With review on, writers' team posts go to a queue that only the team's managers and staff see and decide on. Managers publish directly.

**Independent Test**: Turn review on via `PUT /team-accounts/:id`, have a writer post as the team, and check that the post is queued, not visible and listed in the writer's pending posts. Another writer cannot see it in `/review`. A manager sees it with the writer, can approve it (published as the team with `approved_by_id`) or reject it (writer notified), and the writer cannot approve it.

### Tests for User Story 5

- [X] T090 [P] [US5] Write `TeamAccounts::UpdateSettings` service specs in `spec/services/team_accounts/update_settings_spec.rb`: managers and staff can change settings, writers cannot; `category_ids` must not be empty; each changed field writes its `UserHistory` row
- [X] T091 [P] [US5] Write `TeamAccounts::ReviewHandler` specs in `spec/lib/team_accounts/review_handler_spec.rb`, and add a "team review" context to `spec/lib/new_post_manager_spec.rb`: a writer's post is enqueued with reason `team_review` and payload `team_account_id`/`team_writer_id`; a manager's post publishes; with review off nothing is enqueued
- [X] T092 [P] [US5] Add a team context to `spec/models/reviewable_queued_post_spec.rb` and `spec/models/reviewable_spec.rb`: `viewable_by` includes the item for the team's owners and staff and excludes writers and other users; approval by the writer raises `InvalidAccess`; approval writes `team_account_posts` with `approved_by_id` even if the writer has left; rejection notifies the writer
- [X] T093 [P] [US5] Add contexts to `spec/requests/team_accounts_controller_spec.rb` for `PUT /team-accounts/:id` (200/403/404/422), to `spec/requests/posts_controller_spec.rb` for the enqueued response shape (contracts/posts-api.md) and for `GET /posts/:username/pending` including the writer's queued team posts read-only, and to `spec/serializers/reviewable_queued_post_serializer_spec.rb` for `team_writer`

### Implementation for User Story 5

- [X] T094 [US5] Create `app/services/team_accounts/update_settings.rb` (`Service::Base`; params `team_account_id`, optional `review_before_publish`, optional `category_ids`; policy `can_manage_team?`) that updates data-model.md `TeamAccount.review_before_publish` and the `team_account_categories` rows and calls `log_team_account_review_changed` / `log_team_account_categories_changed` per changed field. Make T090 pass
- [X] T095 [US5] Add the `update` action (returns 200 `{ team_account }`) to `app/controllers/team_accounts_controller.rb` and `put "/team-accounts/:id"` to `config/routes.rb`
- [X] T096 [US5] Create `lib/team_accounts/review_handler.rb` and register it with high priority via `NewPostManager.add_handler` in `lib/new_post_manager.rb`. It enqueues with reason `team_review` when `args[:team_account].review_before_publish` is on and `args[:team_writer]` is not a manager. `enqueue` writes the payload fields data-model.md `ReviewableQueuedPost.payload.team_account_id` and `ReviewableQueuedPost.payload.team_writer_id` (integers) through a core-registered payload attribute. Make T091 pass
- [X] T097 [US5] In `app/models/reviewable.rb`, extend `Reviewable.viewable_by` so non-staff users who own a team group are not cut off by the early `return none`, and add an OR branch for `reviewables.type = 'ReviewableQueuedPost' AND (reviewables.payload->>'team_account_id')::int IN (:owned_team_account_ids)` (Decision 3). Extend `can_see_review_queue?` in `lib/guardian/user_guardian.rb` to allow team managers when the feature is on
- [X] T098 [US5] In `app/models/reviewable_queued_post.rb`, `perform_approve_post` raises `Discourse::InvalidAccess` (`reviewables.team_account.cannot_approve_own`) when the performer is the payload writer. Hide the approve actions for that writer in `build_actions`. After approval, insert a `TeamAccountPost` with data-model.md `TeamAccountPost.writer_id` from the payload and `TeamAccountPost.approved_by_id` = performer, whether or not the writer is still on the team. Rejection notifies the payload writer instead of `target_created_by`. Make T092 pass
- [X] T099 [P] [US5] Add `team_writer: {id, username, avatar_template}` and `team_account: {id, username}` to `app/serializers/reviewable_queued_post_serializer.rb`, preloading the writers for the page
- [X] T100 [US5] Extend `PostsController#pending` in `app/controllers/posts_controller.rb` (and `User#pending_posts` in `app/models/user.rb` if that is where the query lives) to also return queued posts whose `payload->>'team_writer_id'` is the user, read-only, and add `team_account` to `app/serializers/pending_post_serializer.rb`. Make T093 pass
- [X] T101 [P] [US5] Update `frontend/discourse/app/models/pending-post.ts` and `frontend/discourse/type-tests/models/pending-post-test.ts` for the `team_account` field
- [X] T102 [P] [US5] Show "Your post as @{team} is awaiting approval by a team manager." when the enqueued reason is `team_review`, in `frontend/discourse/app/components/modal/post-enqueued.gjs` (U2)
- [X] T103 [P] [US5] Show "Written by @{writer} for @{team}" in `frontend/discourse/app/components/reviewable/queued-post.gjs` (U11)
- [X] T104 [P] [US5] Label queued team posts "As @{team} — awaiting approval" (read-only) in `frontend/discourse/app/templates/user-activity/pending.gjs` (U12)
- [X] T105 [US5] Add the US5 strings to `config/locales/client.en.yml` (`js.review.team_account.*`, `js.composer.team_review_enqueued`, `js.user.pending_posts.as_team`) and `config/locales/server.en.yml` (the `team_review` reviewable reason and the rejection notification text)

**Checkpoint**: Regulated teams can require approval; SC-006 holds.

---

## Phase 8: User Story 6 - Manager switches into the team account (Priority: P2)

**Goal**: Managers switch their browser or mobile app into the team account and back without credentials. Switched sessions are normal sessions that record the manager and are revoked when the role is lost.

**Independent Test**: As a manager, `POST /team-accounts/:id/switch`. `current_user` becomes the team, the banner shows and the session list shows "Signed in by @manager via Switch". `POST /team-accounts/switch-back` returns you to yourself. Writers, non-staff managers of moderator teams and managers without a required second factor get 403. Removing ownership makes the next request with the switched token anonymous.

### Tests for User Story 6

- [X] T106 [P] [US6] Write `TeamAccounts::SwitchPolicy` specs in `spec/lib/team_accounts/switch_policy_spec.rb`: manager allowed; writer refused; feature off; team suspended; moderator team with a non-staff manager → `:requires_staff`; staff team with `enforce_second_factor` and no 2FA → `:requires_2fa` (FR-031, FR-033)
- [X] T107 [P] [US6] Write `TeamAccounts::Switch` service specs in `spec/services/team_accounts/switch_spec.rb` for switch and switch-back orchestration
- [X] T108 [P] [US6] Add "team switch" contexts to `spec/lib/auth/default_current_user_provider_spec.rb`: `log_on_user(team_user, team_switch: manager)` sets `switched_by_user_id`, keeps the login id via the anonymous-mode exchange, and has no `impersonation_expires_at`; normal rotation and lifetime apply (US6-7); the per-request backstop destroys the token or revokes the user API key and returns nil when the manager is no longer an owner, is suspended or fails the staff/2FA rule (data-model.md §5–6 per-request invariant)
- [X] T109 [P] [US6] Add switch / switch-back contexts to `spec/requests/team_accounts_controller_spec.rb` (status codes and `error_type`s per contracts/team-accounts-api.md; API keys refused; switch-back works with the feature off), a switched-session key issuance context to `spec/requests/user_api_keys_controller_spec.rb`, and a `switched_by` context to `spec/serializers/user_auth_token_serializer_spec.rb`
- [X] T110 [P] [US6] Write the QUnit component test `frontend/discourse/tests/integration/components/team-account-switch-notice-test.gjs`: rendered only when `currentUser.switched_from` is set, with the team name and a working "Switch back" button

### Implementation for User Story 6

- [X] T111 [US6] Create `lib/team_accounts/switch_policy.rb` per R10 and FR-031, returning an allowed flag plus a reason. Implement `can_switch_to_team?` with it in `lib/guardian/team_account_guardian.rb`. Make T106 pass
- [X] T112 [US6] Generalize the session exchange in `app/models/anonymous_mode_session.rb` so `master_user` can be the switching manager (told apart by `switched_by_user_id`), keeping retired-token handling unchanged for anonymous mode
- [X] T113 [US6] In `lib/auth/default_current_user_provider.rb`: allow `log_on_user` for team accounts only when `opts[:team_switch]` passes `SwitchPolicy`; set data-model.md `UserAuthToken.switched_by_user_id` on the new token and use the generalized exchange; add the per-request backstop for tokens and for user API keys (`UserApiKey.switched_by_user_id`), one indexed lookup each. Pass `team_switch` through `lib/current_user.rb`. Make T108 pass
- [X] T114 [US6] Create `app/services/team_accounts/switch.rb` (`Service::Base`; `switch` and `switch_back` steps) that orchestrates the exchange as `toggle_anon` does in `app/controllers/users_controller.rb`. Make T107 pass
- [X] T115 [US6] Add `switch` (`POST /team-accounts/:id/switch`, browser sessions only) and `switch_back` (`POST /team-accounts/switch-back`, not feature-gated) to `app/controllers/team_accounts_controller.rb`, returning `success_json` or 403 with `team_account_switch_requires_staff` / `team_account_switch_requires_2fa`. Add the routes to `config/routes.rb`. Make T109 controller cases pass
- [X] T116 [P] [US6] Add `switched_from: {id, username, avatar_template}` (only when the current token has `switched_by_user_id`) to `app/serializers/current_user_serializer.rb`
- [X] T117 [P] [US6] Add `switched_by: {id, username}` to `app/serializers/user_auth_token_serializer.rb` (US6-6)
- [X] T118 [US6] In `app/controllers/user_api_keys_controller.rb`, issue the key to the team user with data-model.md `UserApiKey.switched_by_user_id` copied from the switched session token, and keep refusing unswitched team sessions. Allow this one exception in `can_issue_independent_credentials?` in `lib/guardian/user_guardian.rb` (R11, FR-032)
- [X] T119 [P] [US6] Create `frontend/discourse/app/components/team-account-switch-notice.gjs` (U7): "You are working as @{team} — Switch back" with a `DButton` that POSTs `/team-accounts/switch-back` and reloads. Mount it beside `impersonation-notice` in `frontend/discourse/app/components/glimmer-site-header.gjs`. Make T110 pass
- [X] T120 [P] [US6] Add a "Switch to @{team}" item for each team with `can_switch` to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` (U6). It POSTs `/team-accounts/:id/switch` and reloads. On `team_account_switch_requires_2fa` it routes to `/my/preferences/second-factor`. Add `can_switch` to `CurrentUserSerializer#team_accounts` if it is not already there
- [X] T121 [P] [US6] Show "Signed in by @{manager} via Switch" for tokens with `switched_by` in `frontend/discourse/app/templates/preferences/security.gjs` and `frontend/discourse/app/components/modal/auth-token.gjs` (U13)
- [X] T122 [US6] Add the US6 strings to `config/locales/client.en.yml` (`js.team_accounts.switch.*`, `js.user.auth_tokens.switched_by`)
- [X] T123 [US6] Add the page object `spec/system/page_objects/components/team_account_switch_notice.rb` and a US6 context in `spec/system/team_accounts_spec.rb`: a manager switches, sees the banner, opens the team's messages, and switches back

**Checkpoint**: The team's inbox and settings are reachable without a shared password; SC-005 holds for switched access.

---

## Phase 9: User Story 7 - Team notifications in each member's own menu (Priority: P3)

**Goal**: Writers and managers see a Team tab with the team account's notifications (filtered for writers), with shared read state, live unread counts and safe email routing.

**Independent Test**: Mention the team. A writer's Team tab lists it and the badge counts it. Marking it read clears it for a manager. A PM notification is visible to the manager only. A notification email goes to the group's incoming address and is not turned back into a post when fed to `Email::Receiver`.

### Tests for User Story 7

- [X] T124 [P] [US7] Write `TeamAccounts::NotificationScope` specs in `spec/lib/team_accounts/notification_scope_spec.rb`: writers never get PM notifications or notifications for topics they cannot see; managers get everything; no N+1 for a page of 60
- [X] T125 [P] [US7] Add `GET /team-accounts/:id/notifications` and `PUT /team-accounts/:id/notifications/mark-read` contexts to `spec/requests/team_accounts_controller_spec.rb` (paging, filter, 404 for non-members, 204 on mark-read, writers cannot mark hidden notifications)
- [X] T126 [P] [US7] Add team contexts to `spec/jobs/user_email_spec.rb` (skipped with `team_account_no_incoming_email` when there is no incoming email; sent to the group address otherwise), `spec/lib/email/message_builder_spec.rb` (`X-Discourse-Team-Account` header) and `spec/lib/email/receiver_spec.rb` (`TeamAccountLoopError` dropped silently)
- [X] T127 [P] [US7] Add a context to `spec/models/notification_spec.rb`: creating a notification for a team account publishes per-role unread counts on `/team-account-notifications/:id`, limited to current group members

### Implementation for User Story 7

- [X] T128 [US7] Create `lib/team_accounts/notification_scope.rb` (`for(team_account, actor)` returning a `Notification` relation filtered for writers per R15, plus `unread_count`). Make T124 pass
- [X] T129 [US7] Add `notifications` and `mark_read` actions to `app/controllers/team_accounts_controller.rb` (response shape as `/notifications` via `NotificationSerializer`; mark-read returns 204) and the routes to `config/routes.rb`. Make T125 pass
- [X] T130 [US7] Publish per-role unread counts to `/team-account-notifications/<team_account_id>` (with `user_ids:` for writers and managers separately) from an `after_commit` in `app/models/notification.rb` when the recipient is a team account. Make T127 pass
- [X] T131 [P] [US7] Add `unread_notifications` to each `team_accounts` entry in `app/serializers/current_user_serializer.rb` using `NotificationScope#unread_count`, batched per team. Update the types in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T132 [P] [US7] Skip sending with `skip_reason_type: :team_account_no_incoming_email` in `app/jobs/regular/user_email.rb` when the recipient is a team account whose group has no `incoming_email`, and add the skip reason to `EmailLog`/`SkippedEmailLog` reason types in `app/models/skipped_email_log.rb`
- [X] T133 [P] [US7] Add the `X-Discourse-Team-Account` header in `lib/email/message_builder.rb` for emails sent to team accounts
- [X] T134 [P] [US7] Add `TeamAccountLoopError` to `lib/email/receiver.rb` (raised when the destination is a team group's incoming address and the sender is `SiteSetting.notification_email` or the header is present), and treat it like `FromReplyByAddressError` in `lib/email/processor.rb` (drop silently). Make T126 pass
- [X] T135 [US7] Create `app/services/team_accounts/sync_email.rb` and call it from an `after_commit` in `app/models/group.rb` when a team group's `incoming_email` changes, so the team user's primary email follows the group's first incoming address (R16)
- [X] T136 [P] [US7] Create `frontend/discourse/app/components/user-menu/team-notifications-list.gjs`, based on `notifications-list.js`, loading `/team-accounts/:id/notifications` and marking read through the team endpoint
- [X] T137 [US7] Register one "Team" tab per entry in `currentUser.team_accounts` in `frontend/discourse/app/components/user-menu/menu.gjs`. Add the badge count from `unread_notifications`, kept current by subscribing to `/team-account-notifications/:id` (U5)
- [X] T138 [US7] Add the US7 strings to `config/locales/client.en.yml` (`js.user_menu.tabs.team`, empty state) and `config/locales/server.en.yml` (skip reason)
- [X] T139 [US7] Add a US7 context to `spec/system/team_accounts_spec.rb`: a mention of the team appears in a writer's Team tab, and marking it read clears it for the manager

**Checkpoint**: Team mentions reach whoever is online; SC-009 holds.

---

## Phase 10: User Story 8 - Internal attribution and the Team tab (Priority: P3)

**Goal**: The team and staff see "written by @x" on team posts; nobody else can see it on any surface. The group page has a Team tab, and webhooks carry the writer.

**Independent Test**: View one team post as a writer, as staff and as an ordinary member / anonymous visitor. Only the first two get `team_writer` in topic JSON and see the line. Search, RSS, revisions, user actions and the user export never contain it. Managers can edit categories and review in the Team tab; writers see it read-only. Post webhooks include `team_writer`.

### Tests for User Story 8

- [X] T140 [P] [US8] Add a `team_writer` context to `spec/serializers/post_serializer_spec.rb`: present for staff and the team's writers and managers; the key is absent for others, including when the group's members are public (FR-038)
- [X] T141 [P] [US8] Write the attribution leak sweep (SC-008) for an ordinary user and an anonymous visitor: `/t/:id.json` in `spec/requests/topics_controller_spec.rb`, search in `spec/requests/search_controller_spec.rb`, `/posts.rss` and `/latest.rss` in `spec/requests/list_controller_spec.rb` and `spec/requests/posts_controller_spec.rb`, revisions, user actions in `spec/requests/user_actions_controller_spec.rb`, and the export in `spec/jobs/export_user_archive_spec.rb`. The writer's username/id must not appear in any of them
- [X] T142 [P] [US8] Add a team context to `spec/serializers/web_hook_post_serializer_spec.rb` (`team_writer: {id, username}`)
- [X] T143 [P] [US8] Add `GET /team-accounts/:id` contexts to `spec/requests/team_accounts_controller_spec.rb`: writers, managers and staff get 200 with the contract shape; others get 404; `recent_posts` holds at most 30 entries, only ones the caller can see; there is no N+1

### Implementation for User Story 8

- [X] T144 [US8] Add `team_writer: {id, username, avatar_template}` behind `include_team_writer?` (via `can_see_team_writer?`) to `app/serializers/post_serializer.rb`. Batch-preload the page's `team_account_posts` and the viewer's roles per distinct team in `lib/topic_view.rb` (at most 2 extra queries; plan.md › Performance Goals). Make T140 and T141 pass
- [X] T145 [P] [US8] Add `team_writer: {id, username}` to `app/serializers/web_hook_post_serializer.rb` when a `team_account_posts` row exists, with no viewer check (R18). Make T142 pass
- [X] T146 [US8] Add a `show` action to `app/controllers/team_accounts_controller.rb` (`team_account`, `writers`, `managers`, `recent_posts` from `team_account_posts` ordered by `created_at DESC`, filtered by the caller's Guardian and limited to 30) and the route `get "/team-accounts/:id"` to `config/routes.rb`. Make T143 pass
- [X] T147 [P] [US8] Add a tracked `team_writer` to `PostFields` in `frontend/discourse/app/models/post.ts`, and update `frontend/discourse/type-tests/models/post-test.ts`
- [X] T148 [P] [US8] Create `frontend/discourse/app/components/post/team-writer.gjs` (U4: "Written by @{username}", muted, BEM `post__team-writer`, styled like `.post__group-request`) and mount it after the cooked content in `frontend/discourse/app/components/post.gjs`
- [X] T149 [P] [US8] Create the group Team tab: route `frontend/discourse/app/routes/group/team.js` (loads `/team-accounts/:id`), template `frontend/discourse/app/templates/group/team.gjs`, the route entry in `frontend/discourse/app/routes/app-route-map.js`, and the tab in `frontend/discourse/app/controllers/group.js`, shown when the group backs a team account and the user can see it (U8). Expose `team_account_id` to team members in `app/serializers/group_show_serializer.rb` if T073 did not already
- [X] T150 [US8] Create `frontend/discourse/app/components/group/team-settings-form.gjs` (FormKit, `CategorySelector` + review toggle; saves through `PUT /team-accounts/:id`). Render it for managers and staff, and a read-only view for writers, in `templates/group/team.gjs`
- [X] T151 [US8] Add the US8 strings to `config/locales/client.en.yml` (`js.post.team_writer`, `js.groups.team.*`) and styles to `app/assets/stylesheets/common/components/team-accounts.scss`
- [X] T152 [US8] Add the page object `spec/system/page_objects/pages/group_team.rb` and a US8 context in `spec/system/team_accounts_spec.rb`: the attribution line is visible to a writer and hidden from an anonymous visitor; a manager turns review on in the Team tab

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story guarantees and hand-off

- [X] T153 [P] Add a "feature off" spec (quickstart S8) to `spec/requests/team_accounts_controller_spec.rb` and `spec/requests/posts_controller_spec.rb`: act-as and switch return 404 / 403; switch-back and admin revert still work; team accounts still cannot sign in
- [X] T154 [P] Add an SC-007 security matrix spec in `spec/requests/team_accounts_security_spec.rb`: a writer on a moderator team account cannot edit or delete others' posts, see deleted or hidden content, use the review queue, read staff-only categories outside team categories, read the team's PMs or flag as the team
- [X] T155 [P] Add query-count assertions for topic view with team posts, the Team tab notifications list and the review queue in `spec/requests/topics_controller_spec.rb` and `spec/requests/team_accounts_controller_spec.rb` (plan.md › Performance Goals, 140+ member group)
- [X] T156 Check that new core comments describe mechanisms without naming plugins or libraries (G11), and that new client strings are sentence case, across the files changed in T001–T152
- [ ] T157 Run `bin/lint --fix` on every file changed by this feature, plus `pnpm lint:types` for the changed `.ts` files and type tests
- [ ] T158 Run every automated command in `specs/001-team-accounts/quickstart.md` › Automated validation and the manual scenarios S1–S8, and fix any failures

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. T006 → T007 (migration timestamp order) → T009; models T010–T016 need T009; T020 → T021; T022 needs T016
- **US1–US8 (Phases 3–10)**: Each depends only on Foundational, except for the shared-file notes below
- **Polish (Phase 11)**: After the stories that are being shipped

### User Story Dependencies

- **US1 (P1)**: Foundational only. Tested with fabricated team accounts
- **US2 (P1)**: Foundational only. T051 (sign-in gate) is extended by US6 T113
- **US3 (P1)**: Foundational only (uses `RevokeAccess` from T022). Its revocation is fully exercised once US6 creates real switched tokens; until then specs fabricate tokens with `switched_by_user_id`
- **US4 (P2)**: Foundational, plus US1's `lib/team_accounts/act_as.rb` (T031), which T081 extends. Its specs can fabricate team posts directly, so US1's UI is not required
- **US5 (P2)**: Foundational, plus US1's create path (T033–T035), because queued posts come from `POST /posts` with `as_team_account_id`
- **US6 (P2)**: Foundational, plus US2's sign-in gate (T051) and credential refusals (T056, T057), which it relaxes for switched sessions
- **US7 (P3)**: Foundational only
- **US8 (P3)**: Foundational only. `team_writer` data exists once US1 (or US5 approvals) writes `team_account_posts`; specs can fabricate rows

### Shared files (serialize edits)

These files are touched by several stories. Work on them in task order, or coordinate if stories run in parallel:
- `app/controllers/posts_controller.rb`: T035, T083, T100
- `app/controllers/team_accounts_controller.rb` and `config/routes.rb`: T026, T049, T095, T115, T129, T146
- `app/serializers/current_user_serializer.rb`: T024, T116, T120, T131
- `app/serializers/post_serializer.rb` and `lib/topic_view.rb`: T084, T144
- `lib/team_accounts/act_as.rb`: T031, T081
- `lib/guardian/team_account_guardian.rb`: T021, T032, T081, T111
- `lib/guardian/user_guardian.rb`: T056, T097, T118
- `lib/auth/default_current_user_provider.rb`, `lib/current_user.rb`: T051, T113
- `frontend/discourse/app/models/composer.ts`: T036, T087
- `frontend/discourse/app/models/post.ts` + type test: T086, T147
- `frontend/discourse/app/models/user.ts` + type test: T025, T131
- `config/locales/client.en.yml` / `server.en.yml`: per-story string tasks
- `spec/system/team_accounts_spec.rb`: one context per story (T040, T063, T089, T123, T139, T152)

### Within Each User Story

- Tests first (they must fail), then models and policies, then services, then controllers and serializers, then frontend, then the system spec
- Translation strings land in the same story as the UI that uses them

### Parallel Opportunities

- Phase 1: T002 alongside T001
- Phase 2: T003–T005 (specs), T008, T010–T013, T015–T019 and T023, T025 can run in parallel once their inputs exist
- Within each story, all test tasks marked [P] run together; frontend [P] tasks run alongside backend work
- After Foundational: US1, US2, US3 and US7 have no cross-story code dependencies and can be staffed in parallel; US8 can also run in parallel if `posts_controller.rb` edits are coordinated

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "ActAs#can_post? matrix in spec/lib/team_accounts/act_as_spec.rb"
Task: "POST /posts team account context in spec/requests/posts_controller_spec.rb"
Task: "PostCreator team_writer context in spec/lib/post_creator_spec.rb"
Task: "QUnit test in frontend/discourse/tests/integration/components/team-author-picker-test.gjs"

# Frontend and backend in parallel once tests exist:
Task: "ActAs policy in lib/team_accounts/act_as.rb"
Task: "asTeamAccountId serialization in frontend/discourse/app/models/composer.ts"
Task: "Picker strings and styles in config/locales/client.en.yml and team-accounts.scss"
```

## Parallel Example: User Story 2

```bash
Task: "Convert service spec in spec/services/team_accounts/convert_spec.rb"
Task: "Revert service spec in spec/services/team_accounts/revert_spec.rb"
Task: "Sign-in refusal contexts in spec/requests/session_controller_spec.rb et al."
Task: "Convert modal in frontend/discourse/admin/components/modal/convert-to-team-account.gjs"
Task: "Revert modal in frontend/discourse/admin/components/modal/revert-team-account.gjs"
Task: "DiscourseConnect refusal in app/models/discourse_connect.rb"
```

## Parallel Example: User Story 6

```bash
Task: "SwitchPolicy spec in spec/lib/team_accounts/switch_policy_spec.rb"
Task: "Provider switched/backstop contexts in spec/lib/auth/default_current_user_provider_spec.rb"
Task: "Switch notice in frontend/discourse/app/components/team-account-switch-notice.gjs"
Task: "Switch item in frontend/discourse/app/components/user-menu/profile-tab-content.gjs"
Task: "Session list label in frontend/discourse/app/templates/preferences/security.gjs"
```

---

## Implementation Strategy

### MVP First (P1 stories)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational)
2. Complete Phase 3 (US1) and **validate** with fabricated team accounts (quickstart S2)
3. Complete Phase 4 (US2) and **validate** conversion and sign-in refusal (quickstart S1, S7)
4. Complete Phase 5 (US3) and **validate** membership and revocation
5. **STOP**: the P1 set is the shippable MVP behind `enable_team_accounts` (beta)

US1 alone is a demoable increment, but it should not be enabled on a real site without US2 (no supported conversion, no sign-in block) and US3 (no revocation).

### Incremental Delivery

1. MVP (US1 + US2 + US3) → beta sites
2. Add US4 (edit) → validate S3
3. Add US5 (review) → validate S4. Regulated design partners can onboard
4. Add US6 (switching) → validate S5. Shared passwords can be retired (SC-001)
5. Add US7 (notifications) → validate S6
6. Add US8 (attribution, Team tab, webhooks) → validate the SC-008 sweep
7. Polish → lint and the full quickstart run

### Parallel Team Strategy

After Foundational:
- Developer A: US1, then US4, then US5 (they share `act_as.rb` and `posts_controller.rb`)
- Developer B: US2, then US6 (they share the sign-in gate and credential refusals)
- Developer C: US3, then US7, then US8

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- The [Story] label maps each task to its user story for traceability
- Every constrained column is cited from `data-model.md` by `Entity.field` in the implementing task; do not restate those constraints elsewhere
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Avoid cross-story coupling beyond the dependencies listed above

## Implementation Notes

- T009, T157 and T158 are still open. The environment used for implementation had no Ruby, PostgreSQL, Redis or `node_modules`, so migrations, `bin/rspec`, `bin/qunit`, `bin/lint` and `pnpm lint:types` could not be run. Migrations were written by hand with timestamps `20261212130000`–`20261212130200`, and `db/structure.sql` and the model schema annotations were updated to match. Run these three tasks first in a working environment.
- T096: `TeamAccounts::ReviewHandler` is called directly at the start of `NewPostManager#perform` instead of being registered with `add_handler`, because the specs clear registered handlers.
- T112: `AnonymousModeSession.exchange!` already accepts any `master:` user, so switching reuses it unchanged; switched sessions are recognized by `switched_by_user_id` on the token.
- T129: `PUT /team-accounts/:id/notifications/mark-read` takes `notification_id` rather than `id`, because `:id` in the path is the team account (contracts/team-accounts-api.md was updated).
- `NewPostResultSerializer` returns the `team_review` reason to the writer as well as to staff, so the composer can show the team review message (T102).
- Contract differences kept on purpose: the admin routes return 404 to non-admins because of the admin route constraint, an unknown `as_team_account_id` returns 404, and switching while the feature is off returns 404.
