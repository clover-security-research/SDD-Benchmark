---

description: "Task list for Team Accounts implementation"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/http-api.md, contracts/ui.md, quickstart.md

**Tests**: Included. The spec defines acceptance scenarios for every story. The plan's gate G12 requires tests per the `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests` skills. quickstart.md lists the suites and says the privacy and capability specs must contain explicit **negative** cases (SC-003, SC-005, SC-006, SC-007). Inside each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US7 from spec.md)
- Every task names the exact file paths it touches

## Path Conventions

This is a Rails and Ember monolith. Paths are relative to the repository root:
- Backend: `app/`, `lib/`, `config/` and `db/migrate/`; specs in `spec/`.
- Frontend: `frontend/discourse/app/` and `frontend/discourse/admin/`; tests in `frontend/discourse/tests/`.
- Styles: `app/assets/stylesheets/common/components/`.

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here:

1. **Story order.** US1, US2 and US3 are all P1. The phases run **US2 → US1 → US3**, following plan.md "Implementation phasing": nobody can use a team account until an admin can convert one. US1 and US3 remain testable on their own through the `TeamAccount` fabricator (T019).
2. **MVP** is US2 + US1. On its own, US1 only works with fabricated team accounts.
3. **Reviewable component path.** Core reviewable components live in `frontend/discourse/app/components/reviewable/` and are registered in `frontend/discourse/app/lib/reviewable-registry.js`. So the queued-edit component is `components/reviewable/team-post-edit.gjs`, not the `components/reviewable-team-post-edit.gjs` path listed in plan.md and contracts/ui.md.
4. **Team tab split.** US4 builds the group Team tab route with the manager settings form (FR-019), so the review toggle can be tested without US7. US7 adds the member lists, recent posts and attribution.
5. **`TeamAccounts::RevokeSwitches`** is foundational. Revert (US2), role-loss hooks (US5) and feature disable (Polish) all use it.
6. **Per-request refusal of team-account credentials** that have no switch row is part of US2 (sign-in refusal, FR-004). US5 extends the same check with manager validation (data-model.md, TeamAccountSwitch "Per-request validity").
7. **Writer notification allow-list** goes in a new `lib/team_accounts/notification_scope.rb`. The plan does not name a file for it (research R12).
8. **FR-025 email guard.** The plan only covers the placeholder email at conversion. A `UserEmail` validation was added so a team account's email can never be set to a group's incoming address or a category's `email_in` address (T138).

## Decisions made during implementation

Nobody was available to answer questions, so these choices were made while implementing:

9. **Acting guardian name.** `lib/guardian` is its own autoload root, so a `Guardian::TeamActing` class can't live in `lib/guardian/team_acting.rb`. The capped guardian is `TeamActingGuardian` in `lib/guardian/team_acting_guardian.rb`, following the other files in that directory. Its spec is `spec/lib/guardian/team_acting_guardian_spec.rb`.
10. **Writer guardian as input.** `TeamAccounts::ActingContext` takes the writer's request guardian instead of the writer, so the per-request role memo and the request (for rate limits) are reused.
11. **Registry query cost.** `TeamAccounts::Roles.team_roles_for` makes no query when the site has no team accounts. Otherwise it makes one indexed query (role, team account standing and the anonymous-shadow check folded together), memoised on the user (see 19). The test setup expires and warms the registry so cached ids never outlive a rolled-back example.
12. **Review handler wiring.** `NewPostManager.clear_handlers!` is used by specs and would drop a registered handler, so `NewPostManager#perform` calls `TeamAccounts::NewPostHandler` directly before the registered handlers. `TeamAccounts.wire!` registers the reloadable `TopicView` preload; the `:site_setting_changed` listener lives in `config/initializers/100-team-accounts.rb`.
13. **`switched_into_team_account?`.** Team-account credentials are only accepted when a switch row backs them (or an admin "All users" key is used), so every session acting as a team account is treated as switched.
14. **Team edit review items.** `ReviewableTeamPostEdit` keeps the post id in `payload.post_id`, not in `target`. Reviewables are unique per `(type, target_id)`, and one post can collect several pending edits over time. `created_by` is the team account; the writer is stored only in the payload. This means category moderators who review the item don't learn the writer. `team_writer` is serialized only when `can_see_team_attribution?` passes.
15. **Loading a team post for editing.** `GET /posts/:id.json?team_account_id=` checks access through `ActingContext.for_load`, then serializes the post with the writer's own guardian rather than the acting guardian, so the writer never sees fields beyond their own rights.
16. **Revocation hooks.** Removal from the group is hooked in `GroupManager#remove`, which `Group#remove` and the admin endpoints use, and in `GroupUser` callbacks. Owner removal is hooked in `GroupOwnerManager#remove`. A manager who loses their role mid-switch gets a 403 when switching back: `SwitchValidity` ends the switched session on that request before the switch back runs.
17. **Rejection notifications.** Rejecting a team post or edit notifies the writer with the existing `custom` notification type and `team_accounts.notifications.*` strings, so no new notification type is added.
18. **Mark-read body parameter.** The route's `:id` is the team account, so `PUT /team-accounts/:id/notifications/mark-read` takes the notification as `notification_id` (contracts/http-api.md updated).
19. **Role memo on the user.** `User#team_roles` memoizes the role map, and `User#reload` clears it, so all the guardians of one request share one query. Users who aren't in any team group skip the query using their already-loaded `belonging_to_group_ids` (T166).
20. **Team notifications tab.** The menu passes `@teamAccountId` to the team panel. Clicking a team notification marks it read through the team endpoint, not the viewer's own clear-notification cookie. There is no full-page team feed, so the team tab has no "show all" link.
21. **Recent team posts** are the team user's latest regular posts on topics the viewer can see, each joined to its writer. This also covers posts from before the conversion that have no writer row; they show the writer as "Unknown".
22. **Validation environment.** The RSpec suites from quickstart.md, together with the full spec files of every touched core area, ran green: 5,767 examples, 0 failures. `pnpm lint:types` and `bin/lint` also pass. The implementation environment had no browser, so the QUnit tests, the `spec/system/team_accounts/` specs and manual scenarios 1–14 are written but still have to be run in CI or locally.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Site settings and the feature namespace

- [X] T001 Add the `enable_team_accounts` and `max_team_accounts` site settings in `config/site_settings.yml`, following `.skills/discourse-site-settings`, with their descriptions in `config/locales/server.en.yml` (data-model.md "Site settings": `enable_team_accounts`, `max_team_accounts`)
- [X] T002 [P] Create `lib/team_accounts.rb` with a `TeamAccounts` module exposing `enabled?` (reads `SiteSetting.enable_team_accounts`) and an empty `TeamAccounts.wire!` entry point for event and handler registration. Call `wire!` from an initializer in `config/initializers/` that is named after the mechanism (research R1, R16)
- [X] T003 [P] Add the `team_accounts` server translation namespace (errors used by later tasks: `not_allowed`, `edit_conflict`, `group_linked`, `limit_reached`, `public_admission`) in `config/locales/server.en.yml`, and a `js.team_accounts` client namespace in `config/locales/client.en.yml` (FR-030, sentence case)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, role resolution and the capped guardian that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (load `.skills/discourse-migration` first; generate each with `bin/rails g migration`, pre-deploy, additive)

- [X] T004 Create the `team_accounts` table migration in `db/migrate/<ts>_create_team_accounts.rb` with columns and FKs per data-model.md `TeamAccount.id`, `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.converted_by_id`, `TeamAccount.created_at`/`updated_at`, plus the unique indexes on `user_id` and `group_id`
- [X] T005 Create the `team_account_categories` migration in `db/migrate/<ts>_create_team_account_categories.rb` per data-model.md `TeamAccountCategory.id`, `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`, `TeamAccountCategory.created_at`/`updated_at`, with unique `(team_account_id, category_id)` and `(category_id)` indexes (depends on T004)
- [X] T006 [P] Create the `team_post_authors` migration in `db/migrate/<ts>_create_team_post_authors.rb` per data-model.md `TeamPostAuthor.id`, `TeamPostAuthor.post_id`, `TeamPostAuthor.team_account_id`, `TeamPostAuthor.writer_id`, `TeamPostAuthor.created_at`, with the three indexes listed there (depends on T004)
- [X] T007 [P] Create the `team_post_revision_authors` migration in `db/migrate/<ts>_create_team_post_revision_authors.rb` per data-model.md `TeamPostRevisionAuthor.id`, `TeamPostRevisionAuthor.post_revision_id`, `TeamPostRevisionAuthor.writer_id`, `TeamPostRevisionAuthor.created_at`/`updated_at`
- [X] T008 [P] Create the `team_account_reviewables` migration in `db/migrate/<ts>_create_team_account_reviewables.rb` per data-model.md `TeamAccountReviewable.id`, `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`, `TeamAccountReviewable.created_at`, with its indexes (depends on T004)
- [X] T009 [P] Create the `team_account_switches` migration in `db/migrate/<ts>_create_team_account_switches.rb` per data-model.md `TeamAccountSwitch.id`, `TeamAccountSwitch.team_account_id`, `TeamAccountSwitch.manager_id`, `TeamAccountSwitch.user_auth_token_id`, `TeamAccountSwitch.user_api_key_id`, `TeamAccountSwitch.created_at`/`updated_at`, including the "exactly one credential" check constraint and the partial unique indexes (depends on T004)
- [X] T010 Run `bin/rake db:migrate` for the dev and test databases and include the regenerated `db/structure.sql` in the change (depends on T004–T009). Each model task below ends by running `bin/rake annotate`, so that its model file gets the `# == Schema Information` block

### Models

- [X] T011 [P] Create `app/models/team_account.rb` with the associations and validations from data-model.md "TeamAccount": user eligibility (`TeamAccount.user_id`), group eligibility (`TeamAccount.group_id`), the `max_team_accounts` limit on create, at least one category, and an after-commit `TeamAccounts::Registry.expire`. This and T012–T016 run after T010 and finish with `bin/rake annotate`
- [X] T012 [P] Create `app/models/team_account_category.rb` (`belongs_to :team_account`, `belongs_to :category`, uniqueness of data-model.md `TeamAccountCategory.category_id` scoped to `TeamAccountCategory.team_account_id`)
- [X] T013 [P] Create `app/models/team_post_author.rb` (`belongs_to :post`, optional `belongs_to :team_account`, optional `belongs_to :writer, class_name: "User"`; data-model.md `TeamPostAuthor.post_id`, `TeamPostAuthor.team_account_id`, `TeamPostAuthor.writer_id`)
- [X] T014 [P] Create `app/models/team_post_revision_author.rb` (`belongs_to :post_revision`, optional `belongs_to :writer, class_name: "User"`; data-model.md `TeamPostRevisionAuthor.post_revision_id`, `TeamPostRevisionAuthor.writer_id`)
- [X] T015 [P] Create `app/models/team_account_reviewable.rb` (`belongs_to :reviewable`, `belongs_to :team_account`; data-model.md `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`)
- [X] T016 [P] Create `app/models/team_account_switch.rb` with a model validation that mirrors the check constraint on data-model.md `TeamAccountSwitch.user_auth_token_id` / `TeamAccountSwitch.user_api_key_id`, belongs-to associations for `team_account`, `manager`, `user_auth_token` and `user_api_key`, and scopes `for_token(token_id)` and `for_api_key(key_id)`
- [X] T017 Add `has_one :team_account`, `#team_account?` (backed by the registry) and `#team_account_role_for(team_account)` to `app/models/user.rb` (data-model.md "Changes to existing models", User)
- [X] T018 [P] Add the `team_account_convert`, `team_account_revert`, `team_account_review_setting_change` and `team_account_categories_change` actions (next free ids after 140) to `UserHistory.actions` and `staff_actions` in `app/models/user_history.rb` (data-model.md "Changes to existing models", UserHistory; research R17)
- [X] T019 [P] Create `spec/fabricators/team_account_fabricator.rb`. A `team_account` fabricator builds a user, a group (with the team user as a member) and one category. Add `team_post_author` and `team_account_switch` fabricators in the same file

### Role resolution, registry, guardians

- [X] T020 Create `lib/team_accounts/registry.rb`: a `DistributedCache` of team-account user ids with `user_ids`, `team_account_id_for(user_id)` and `expire` (research R8, R11)
- [X] T021 Create `lib/team_accounts/roles.rb` with `role_for(user, team_account)` following the data-model.md "Team role" table, plus `team_ids_for(user)` (a single query), `managed_team_ids(user)` and `needs_staff_status(team_account)` (depends on T020; FR-009, FR-011)
- [X] T022 Create `lib/guardian/team_account_guardian.rb` with `team_role_for(team_account)` (memoised per guardian), `can_see_team_attribution?(team_account_id)` and `can_manage_team_account?(team_account)`. Include it in `Guardian` in `lib/guardian.rb` (research R13; FR-019, FR-027)
- [X] T023 Create `lib/guardian/team_acting.rb`, a `Guardian::TeamActing < Guardian` holding the team user and `writer`. Delegate the posting and editing predicates and cap every privilege predicate at the writer, exactly as listed in research R2 (FR-014, FR-015)
- [X] T024 Create `lib/team_accounts/acting_context.rb` with a result object and `for_create(writer, team_account_id, topic:, category_id:, archetype:)`, which runs the three writer-guardian pre-checks from research R2 and returns a `Guardian::TeamActing` or a refusal. Edit and load entry points are added in US3 (FR-014)
- [X] T025 Create `app/services/team_accounts/revoke_switches.rb` with `for_manager(manager, team_account)`, `for_team(team_account)` and `all`. They destroy the referenced `UserAuthToken`s, set `revoked_at` on the referenced `UserApiKey`s, and publish `/logout/:team_user_id` (data-model.md TeamAccountSwitch "Revocation"; FR-023)

### Foundational tests

- [X] T026 [P] Model spec for validations and limits in `spec/models/team_account_spec.rb`: admin, bot, staged and shadow users refused; automatic groups and `public_admission` groups refused; duplicate user or group refused; the `max_team_accounts` limit enforced
- [X] T027 [P] Spec covering every row of the "Team role" table, including the staff-team rule and the feature-disabled case, in `spec/lib/team_accounts/roles_spec.rb`
- [X] T028 [P] Spec for cache expiry on create and destroy in `spec/lib/team_accounts/registry_spec.rb`
- [X] T029 [P] Spec in `spec/lib/guardian/team_acting_spec.rb` proving that the team's posting rights pass through (closed topic as a TL4 team account, a category the writer's own trust level can't reach) and that every capped predicate returns the writer's value (moderator team account with a non-staff writer)
- [X] T030 [P] Spec for `spec/services/team_accounts/revoke_switches_spec.rb`: tokens destroyed, keys revoked, logout published

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 2 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts a regular account into a team account linked to a group and categories, or reverts it. The account keeps its identity, and every direct sign-in method is refused.

**Independent Test**: Convert an account that has posts, badges, a title and group memberships. Check that everything is kept, that its password, second factors and sessions are gone, and that every sign-in method is refused (quickstart scenarios 1, 2 and 14).

### Tests for User Story 2

- [X] T031 [P] [US2] Service spec in `spec/services/team_accounts/convert_spec.rb`: identity, badges, title, flair, trust level, memberships and moderator status are kept (FR-002); credentials are removed and the email is replaced (FR-003); each refusal case in FR-006 and the limit (US2-4–7); a new group is created with `public_admission: false`; the staff action log is written (FR-008)
- [X] T032 [P] [US2] Service spec in `spec/services/team_accounts/revert_spec.rb`: the row is destroyed, the categories and reviewable scoping cascade, `team_post_authors.team_account_id` is nulled, switches are revoked, and the optional new email and password reset work (US2-8, FR-007)
- [X] T033 [P] [US2] Request spec in `spec/requests/admin/team_accounts_controller_spec.rb` for `POST`/`DELETE /admin/users/:user_id/team-account`: 201 and 200 shapes from contracts/http-api.md §1; 422 messages; non-admins refused; revert still available while the feature is off
- [X] T034 [P] [US2] Sign-in refusal specs tagged "team account" (password, passkey, email link and login code, password reset, DiscourseConnect) in `spec/requests/session_controller_spec.rb`; activation, invite and anonymous-mode toggle in `spec/requests/users_controller_spec.rb`; OAuth `finish_login` in `spec/requests/omniauth_callbacks_controller_spec.rb` (US2-2, SC-003)
- [X] T035 [P] [US2] Spec in `spec/lib/auth/default_current_user_provider_spec.rb`: a pre-existing token or user API key for a converted account (no switch row) authenticates nobody and is revoked
- [X] T036 [P] [US2] Group model spec cases in `spec/models/group_spec.rb`: `public_admission` cannot be turned on for a team group, and a team group cannot be destroyed while linked
- [X] T037 [P] [US2] System spec in `spec/system/team_accounts/admin_convert_spec.rb` with a page object in `spec/system/page_objects/modals/convert_to_team_account.rb`: convert with an existing group, convert with a new pre-filled group name, panel shown, revert modal

### Implementation for User Story 2

- [X] T038 [P] [US2] Add the `team_group_admission` validation (no `public_admission` while a `TeamAccount` references the group) and a `before_destroy` guard to `app/models/group.rb`, using data-model.md "Team group" and TeamAccount.group_id `ON DELETE RESTRICT`
- [X] T039 [P] [US2] Surface the linked-group destroy refusal as a translatable error in `lib/group_destroyer.rb`
- [X] T040 [P] [US2] Add `log_team_account_convert(team_user, group, categories, acting_user)` and `log_team_account_revert(team_user, group, acting_user)` to `app/services/staff_action_logger.rb`, with the details format from contracts/http-api.md §8
- [X] T041 [US2] Implement `app/services/team_accounts/convert.rb` (`Service::Base`, following `.skills/discourse-service-authoring`). It does the following:
  - The contract takes `user_id`, `group_id` or `new_group_name`, and `category_ids`.
  - The policies come from FR-006.
  - It creates the group through `Groups::Create` when `new_group_name` is given.
  - Under `user.with_credential_lock`, it removes and revokes every credential listed in research R9, replaces the email with the `.invalid` placeholder, deletes secondary emails, and sets every email level to never and digests off (FR-025).
  - It creates the `TeamAccount` (data-model.md `TeamAccount.converted_by_id`) and its `TeamAccountCategory` rows, adds the team user to the group, and logs the conversion (T040)
- [X] T042 [US2] Implement `app/services/team_accounts/revert.rb` (`Service::Base`). It calls `TeamAccounts::RevokeSwitches.for_team`, destroys the `TeamAccount`, optionally sets the new email (an invalid email returns its error after the revert has completed) and sends the password reset, then logs the revert
- [X] T043 [US2] Refuse `log_on_user` for `user.team_account?` unless `opts[:team_account_switch]` or `opts[:team_account_switch_back]` is present, next to the existing `anonymous_shadow?` guard, in `lib/current_user.rb` and `lib/auth/default_current_user_provider.rb` (research R9; FR-004)
- [X] T044 [US2] In `lib/auth/default_current_user_provider.rb`, when a cookie token or user API key belongs to a user in `TeamAccounts::Registry.user_ids` and no `TeamAccountSwitch` row references it, destroy the token or revoke the key and treat the request as anonymous (Decision 6; data-model.md TeamAccountSwitch "Per-request validity" step 1)
- [X] T045 [P] [US2] Skip team accounts in the same way as staged users, returning the generic response, in `app/services/user/create_password_reset_token.rb` and `app/services/email_login_code/request.rb`, and in `forgot_password` / email login paths of `app/controllers/session_controller.rb`
- [X] T046 [P] [US2] Return false from `can_issue_independent_credentials?` for team accounts in `lib/guardian/user_guardian.rb` (US5 adds the switched app-key exception), and refuse anonymous mode for team accounts in `app/services/anonymous_shadow_creator.rb` (edge case "Anonymous mode")
- [X] T047 [P] [US2] Create `app/serializers/team_account_admin_serializer.rb` with the `team_account` shape from contracts/http-api.md §1
- [X] T048 [US2] Add `team_account` and `can_convert_to_team_account` to `app/serializers/admin_detailed_user_serializer.rb` (preload `team_account` with its group and categories)
- [X] T049 [US2] Create `app/controllers/admin/team_accounts_controller.rb` (`create` → 201, `destroy` → 200 with `email_set` / `password_reset_sent`; `ensure_admin`; the feature-off 404 on create only) and add the `admin/users/:user_id/team-account` routes in `config/routes.rb`
- [X] T050 [P] [US2] Create the `ConvertToTeamAccount` modal in `frontend/discourse/admin/components/modal/convert-to-team-account.gjs`. Use `DModal` and FormKit: an existing/new group radio, a group chooser that excludes ineligible groups, a new-group name pre-filled with `<username>-team`, a required category multi-select, a consequences warning, and inline server 422 errors (contracts/ui.md §1)
- [X] T051 [P] [US2] Create the revert modal in `frontend/discourse/admin/components/modal/revert-team-account.gjs`: a FormKit email field, a "Send password reset" checkbox defaulting to on, and confirmation text explaining that switched sessions end
- [X] T052 [US2] Add the "Convert to team account" button, the team account panel (group link, categories, review setting, converted by and when) and the "Revert to normal account" action to `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`
- [X] T053 [P] [US2] Add the admin UI strings under `admin_js.admin.user.team_account` in `config/locales/client.en.yml`, and the US2 server error and staff-log strings in `config/locales/server.en.yml`

**Checkpoint**: An admin can convert and revert accounts, and every sign-in method is refused for team accounts.

---

## Phase 4: User Story 1 - Writer posts as the team (Priority: P1) 🎯 MVP

**Goal**: A writer or manager picks the team account in the composer and posts topics and replies as it in team categories.

**Independent Test**: With a team account (converted, or fabricated via T019), add a user to the team group, have them reply as the team in a team category, and check the post is authored by the team account and counts toward its post count (quickstart scenarios 3–5).

### Tests for User Story 1

- [X] T054 [P] [US1] Spec for `TeamAccounts::ActingContext.for_create` in `spec/lib/team_accounts/acting_context_spec.rb`: non-team category refused, PM archetype and PM topic refused, invisible topic refused, suspended/silenced/removed writer refused, feature off refused
- [X] T055 [P] [US1] Request specs tagged "team account" for `POST /posts` with `team_account_id` in `spec/requests/posts_controller_spec.rb`. Cover:
  - The post's `user_id` is the team account, the team's post count goes up, and notifications come from the team (US1-2).
  - A closed topic is accepted for a TL4 team account (US1-3).
  - A non-team category returns 403 (US1-4).
  - A PM returns 403 (US1-5).
  - A suspended writer returns 403 (US1-6).
  - A removed writer returns 403 (US1-7).
  - A read-only user API key returns 403 (FR-018).
  - The team account's rate limit applies (FR-014)
- [X] T056 [P] [US1] Spec in `spec/lib/post_creator_spec.rb`: `team_writer_id` writes a `TeamPostAuthor` row in the same transaction (data-model.md `TeamPostAuthor.writer_id`)
- [X] T057 [P] [US1] Spec for the `team_accounts` attribute (present for writers and managers, absent for others and when the feature is off) in `spec/serializers/current_user_serializer_spec.rb`
- [X] T058 [P] [US1] Component test for the picker in `frontend/discourse/tests/integration/components/team-author-picker-test.gjs`: options are "Me" and the eligible teams, selection sets `teamAccountId`, and the picker is hidden for non-team categories and PMs
- [X] T059 [P] [US1] System spec in `spec/system/team_accounts/post_as_team_spec.rb` with a page object in `spec/system/page_objects/components/team_author_picker.rb`: a writer replies as the team and the post shows the team avatar and name

### Implementation for User Story 1

- [X] T060 [US1] Extend `lib/post_creator.rb` so that `opts[:team_writer_id]` (with `opts[:team_account_id]`) creates a `TeamPostAuthor` in the post transaction (data-model.md `TeamPostAuthor.post_id`, `TeamPostAuthor.team_account_id`, `TeamPostAuthor.writer_id`)
- [X] T061 [US1] In `app/controllers/posts_controller.rb#create`, when `team_account_id` is present:
  - Resolve `TeamAccounts::ActingContext.for_create`, in the order given in contracts/http-api.md §3.
  - Refuse read-only credentials.
  - Build the `NewPostManager` with the team user and the `Guardian::TeamActing` guardian, passing `team_account_id` and `team_writer_id`.
  - Return 403 `invalid_access` on refusal and leave the draft untouched
- [X] T062 [US1] Add `team_accounts` to `app/serializers/current_user_serializer.rb`, with `id`, `username`, `avatar_template`, `role`, `category_ids` and `review_before_publish`, built from `Roles.team_ids_for` in one query. It is omitted when the feature is off or the user has no roles. US5 adds `can_switch` and US6 adds the unread counts (contracts/http-api.md §4)
- [X] T063 [P] [US1] Add `teamAccountId` to `frontend/discourse/app/models/composer.ts`: register it with `Composer.serializeOnCreate("team_account_id", "teamAccountId")`, include it in draft serialization, and add it to the typed fields (research R19; plan gate G11)
- [X] T064 [P] [US1] Create `frontend/discourse/app/components/composer/team-author-picker.gjs`, a `DMenu` "Posting as" dropdown with "Me" plus each eligible team. It is shown only for the `createTopic`/`reply` actions, in a team category, and not for PMs (contracts/ui.md §2)
- [X] T065 [US1] Mount the picker next to `composer-action-title` in `frontend/discourse/app/components/composer-container.gjs`. Show the team avatar in the header when a team is selected, and reset to "Me" and hide the picker when the category changes to a non-team category (depends on T063, T064)
- [X] T066 [US1] Handle a 403 response on team post submission with the "You can no longer post as @%{team}" toast, keeping the draft, in the composer save flow of `frontend/discourse/app/services/composer.js`
- [X] T067 [P] [US1] Add BEM styles for `.team-author-picker` in `app/assets/stylesheets/common/components/team-accounts.scss` and import the file in `app/assets/stylesheets/common/components/_index.scss`
- [X] T068 [P] [US1] Add the picker strings ("Posting as", "Me", the 403 toast) under `js.team_accounts.composer` in `config/locales/client.en.yml`

**Checkpoint**: US2 + US1 form the MVP. Admins convert accounts, and writers post as the team.

---

## Phase 5: User Story 3 - Writer edits a team post (Priority: P1)

**Goal**: Writers load and edit the team account's own public posts. The edit is shown publicly as the team, and the writer is recorded internally.

**Independent Test**: As a writer, open an existing team post, edit it as the team, and check the change is saved under the team with the writer recorded in the internal revision (quickstart scenarios 6 and 7).

### Tests for User Story 3

- [X] T069 [P] [US3] Spec cases for `for_edit` and `for_load` in `spec/lib/team_accounts/acting_context_spec.rb`:
  - A post not authored by the team is refused, including when the team account is staff (US3-4).
  - A PM post, a deleted post or a whisper is refused (US3-5).
  - A post moved out of the team categories is allowed (US3-6).
  - A topic the writer can't see is refused
- [X] T070 [P] [US3] Request specs tagged "team account" for `PUT /posts/:id`, `GET /posts/:id.json` and `GET /posts/:id/raw` with `team_account_id` in `spec/requests/posts_controller_spec.rb`:
  - Success.
  - A locked post or an expired edit time limit returns 403 (US3-3).
  - Each US3-4 and US3-5 case returns 403 with **no content** in the body.
  - Title and category changes are limited to the team categories
- [X] T071 [P] [US3] Spec in `spec/lib/post_revisor_spec.rb`: `team_writer` writes a `TeamPostRevisionAuthor`; edits by the same writer inside the grace period fold; a different writer forces a new version (research R4)
- [X] T072 [P] [US3] Spec for `can_edit_as_team` (writer gets it; non-team users, PM posts and other users' posts don't) in `spec/serializers/post_serializer_spec.rb`
- [X] T073 [P] [US3] System spec in `spec/system/team_accounts/edit_as_team_spec.rb`: the Edit button appears, the composer loads the current raw with the author locked to the team, and the change is saved

### Implementation for User Story 3

- [X] T074 [US3] Add `for_edit(writer, team_account_id, post, changes:)` and `for_load(writer, team_account_id, post)` to `lib/team_accounts/acting_context.rb`. They check the post author, not deleted, regular post type, not a PM, a topic the writer can see, and that a target category is a team category. `for_load` skips the time limit (FR-016)
- [X] T075 [US3] Extend `lib/post_revisor.rb` with a `team_writer:` option. It writes a `TeamPostRevisionAuthor` in the revision transaction (data-model.md `TeamPostRevisionAuthor.post_revision_id`, `TeamPostRevisionAuthor.writer_id`), updates it when folding, and makes `should_create_new_version?` force a new version when the last revision's team writer differs (research R4)
- [X] T076 [US3] In `app/controllers/posts_controller.rb#update`, when `team_account_id` is present, resolve `ActingContext.for_edit` and call `PostRevisor#revise!` as the team user with the `Guardian::TeamActing` guardian and `team_writer:`. Return 403 on refusal. The review-on branch is added in US4
- [X] T077 [US3] In `app/controllers/posts_controller.rb#show` and `#raw`, accept `team_account_id`: resolve `ActingContext.for_load` and serialize or return raw with the team's acting guardian; otherwise return 403 with no content (contracts/http-api.md §3)
- [X] T078 [US3] Add `can_edit_as_team` (the team account id; key omitted otherwise) to `app/serializers/post_serializer.rb`. Compute the writer's team ids once per serializer scope (memoised on the guardian) to avoid N+1 (research R14)
- [X] T079 [P] [US3] Show the Edit button when `post.can_edit || post.can_edit_as_team` in `frontend/discourse/app/components/post/menu/buttons/edit.gjs`
- [X] T080 [US3] When only `can_edit_as_team` is set, open the composer in edit mode: load raw via `?team_account_id=`, set `teamAccountId`, lock the picker read-only, and send `team_account_id` on save. Changes go in `frontend/discourse/app/models/composer.ts` (edit load and save) and `frontend/discourse/app/components/composer/team-author-picker.gjs` (locked state)
- [X] T081 [P] [US3] Add the locked-picker strings under `js.team_accounts.composer` in `config/locales/client.en.yml`

**Checkpoint**: All P1 stories work. Teams can post and keep their posts up to date without sharing a password.

---

## Phase 6: User Story 4 - Review before publish (Priority: P2)

**Goal**: With review on, writers' new posts and edits as the team wait in the review queue until a manager of that team or staff approves them. Managers' own posts publish directly.

**Independent Test**: Turn on review, post and edit as a writer, and check nothing changes publicly until a manager approves. Then post as a manager and check it publishes directly (quickstart scenario 8).

### Tests for User Story 4

- [X] T082 [P] [US4] Spec in `spec/lib/team_accounts/new_post_handler_spec.rb`:
  - A writer's post is enqueued as a `ReviewableQueuedPost` with `target_created_by` = the team account and the `team_account_id`/`team_writer_id` payload, and a `TeamAccountReviewable` row is written.
  - A manager's post is not enqueued.
  - A staff team account still enqueues writer posts
- [X] T083 [P] [US4] Spec cases tagged "team" in `spec/models/reviewable_queued_post_spec.rb`:
  - Approval publishes as the team and writes a `TeamPostAuthor` for the writer (US4-3).
  - Approval re-checks that the team can still post there (FR-021).
  - Rejection notifies the writer and not the team account.
  - A writer removed before approval can still be approved (US4-6)
- [X] T084 [P] [US4] Spec in `spec/models/reviewable_team_post_edit_spec.rb`:
  - Approval applies the revision recorded to the writer.
  - A stale `base_version` fails with `team_accounts.review.edit_conflict`.
  - Edit-then-approve resets the base.
  - Rejection notifies the writer.
  - Actions are granted to the team's managers and to staff only
- [X] T085 [P] [US4] Spec in `spec/models/reviewable_spec.rb`: `viewable_by(manager)` returns only that team's items, and other teams' items and unrelated site items are hidden from non-staff managers (US4-2)
- [X] T086 [P] [US4] Spec in `spec/services/team_accounts/update_spec.rb`:
  - Managers and staff can toggle review and change categories; writers are refused.
  - An empty category list is refused.
  - Each changed field writes its staff action log entry (US4-7)
- [X] T087 [P] [US4] Request specs tagged "team account" in `spec/requests/posts_controller_spec.rb`:
  - With review on, a writer's `POST` returns `enqueued`.
  - A writer's `PUT` returns `enqueued_edit` and leaves the published post unchanged, with no grace-period bypass (US4-4, SC-005).
  - A manager's `POST` and `PUT` publish directly
- [X] T088 [P] [US4] Request spec for `GET` and `PUT /team-accounts/:id`, covering the settings fields, the 404 for non-team users and the 403 for writers on PUT, in `spec/requests/team_accounts_controller_spec.rb`
- [X] T089 [P] [US4] System spec in `spec/system/team_accounts/review_before_publish_spec.rb`: a manager turns on review in the Team tab, a writer posts, and the manager approves from `/review`

### Implementation for User Story 4

- [X] T090 [US4] Create `ReviewableTeamPostEdit < Reviewable` in `app/models/reviewable_team_post_edit.rb`. It covers:
  - Attributes and payload per data-model.md: `ReviewableTeamPostEdit.target`, `.topic_id`/`.category_id`, `.target_created_by_id`, `.created_by_id`, `.payload.raw`/`.payload.title`/`.payload.category_id`/`.payload.edit_reason`, `.payload.base_version`, `.payload.team_account_id`/`.payload.team_writer_id`.
  - `build_actions` (`approve_edit`, `reject_edit`, edit-then-approve via `editable_for`), granted to the item's team managers and to staff.
  - `perform_approve_edit`, which checks the version and then calls `PostRevisor#revise!` with an approver-capped `Guardian::TeamActing` and `team_writer:`.
  - `perform_reject_edit`, which notifies the writer
- [X] T091 [US4] Register `ReviewableTeamPostEdit` in `Reviewable.types` in `app/models/reviewable.rb`, and extend `Reviewable.viewable_by` with the `team_account_reviewables` / `managed_team_ids` clause, letting managers past the non-staff early return (research R7)
- [X] T092 [P] [US4] Create `app/serializers/reviewable_team_post_edit_serializer.rb` with `post_id`, `raw`, `current_raw`, `title`, `category_id`, `base_version`, `post_version` and `team_writer` (contracts/http-api.md §6)
- [X] T093 [US4] Update `app/models/reviewable_queued_post.rb`: grant team-aware `build_actions` to the item's team managers, re-check `Guardian::TeamActing` posting on approve, notify `payload.team_writer_id` on reject, and pass `team_account_id`/`team_writer_id` from the payload to `PostCreator` through `create_options` (data-model.md "Queued team item": `ReviewableQueuedPost.payload.team_account_id`, `ReviewableQueuedPost.payload.team_writer_id`)
- [X] T094 [P] [US4] Add `team_writer` and `team_account` (BasicUser) for team items to `app/serializers/reviewable_queued_post_serializer.rb`
- [X] T095 [US4] Create `lib/team_accounts/new_post_handler.rb`, a high-priority `NewPostManager` handler. It fires on a resolved team context, review on, and a writer who is not a manager; it enqueues the `ReviewableQueuedPost` and writes the `TeamAccountReviewable` (data-model.md `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`). Register it from `TeamAccounts.wire!` in `lib/team_accounts.rb` (research R5)
- [X] T096 [US4] Add the review-on writer branch to `app/controllers/posts_controller.rb#update`. It creates a `ReviewableTeamPostEdit` with `base_version = post.version` and a `TeamAccountReviewable` row, then returns `{ action: "enqueued_edit", reviewable_id, post }` without calling `PostRevisor`
- [X] T097 [US4] Make `can_see_review_queue?` true for managers with pending team items in `lib/guardian/user_guardian.rb`
- [X] T098 [P] [US4] Add `log_team_account_review_setting_change` and `log_team_account_categories_change` to `app/services/staff_action_logger.rb`
- [X] T099 [US4] Implement `app/services/team_accounts/update.rb` (`Service::Base`). The contract takes `review_before_publish` and `category_ids` (data-model.md `TeamAccount.review_before_publish`, `TeamAccountCategory.category_id`; at least one category). The policy is `can_manage_team_account?`. It logs each changed field
- [X] T100 [P] [US4] Create `app/serializers/team_account_serializer.rb` with `id`, `user`, `group_name`, `categories`, `review_before_publish` and `can_manage` (US7 extends it)
- [X] T101 [US4] Create `app/controllers/team_accounts_controller.rb` with `show` (404 for non-team non-staff) and `update` (403 for writers, 200 with the serializer), plus the `team-accounts/:id` routes in `config/routes.rb`. Every action returns 404 when the feature is off
- [X] T102 [P] [US4] Add `team_account_id` (team members and staff only) to `app/serializers/group_show_serializer.rb`
- [X] T103 [US4] Add the `group.team` route (`/g/:name/team`) in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/group/team.js` and `frontend/discourse/app/templates/group/team.gjs`, and add the tab to `frontend/discourse/app/controllers/group.js` when `model.team_account_id` is present
- [X] T104 [US4] Create `frontend/discourse/app/components/team-account/team-tab.gjs` and `frontend/discourse/app/components/team-account/settings-form.gjs`. Managers and staff get a FormKit form (category multi-select with at least one category, review toggle) saved with `PUT /team-accounts/:id`; writers see a read-only view (contracts/ui.md §8)
- [X] T105 [P] [US4] Create `frontend/discourse/app/components/reviewable/team-post-edit.gjs` (writer, raw diff using the existing sanitized diff helpers, title and category change) and register it in `coreLoaders` in `frontend/discourse/app/lib/reviewable-registry.js` (Decision 3)
- [X] T106 [P] [US4] Show "Written by @%{writer} as @%{team}" for team items in `frontend/discourse/app/components/reviewable/queued-post.gjs`
- [X] T107 [US4] Show the composer review hint for writers of review-enabled teams in `frontend/discourse/app/components/composer/team-author-picker.gjs`, and an "awaiting approval by a manager" toast on an `enqueued_edit` response in `frontend/discourse/app/services/composer.js`
- [X] T108 [P] [US4] Add the US4 strings (review hint, edit toast, Team tab settings, reviewable labels) in `config/locales/client.en.yml`, and the edit-conflict and staff-log strings in `config/locales/server.en.yml`

**Checkpoint**: Review-enabled teams publish nothing from writers without approval.

---

## Phase 7: User Story 5 - Manager switches to the team account (Priority: P2)

**Goal**: Managers switch their web session (or connect the mobile app) into the team account, work its messages and preferences, and switch back. All switch credentials are revoked when the role is lost.

**Independent Test**: As a manager, switch, read and answer a team PM, change a preference, and switch back. Check that the team's session list shows who switched in, and that removing the ownership signs the switched session out (quickstart scenarios 9 and 10).

### Tests for User Story 5

- [X] T109 [P] [US5] Service specs in `spec/services/team_accounts/switch_spec.rb` and `spec/services/team_accounts/switch_back_spec.rb`:
  - Only managers can switch, and only staff managers for a staff team (US5-1, US5-8).
  - A suspended or inactive team account cannot be switched into.
  - Switch back restores the manager without credentials (US5-5).
  - A manager who has lost the role is signed out
- [X] T110 [P] [US5] Request specs tagged "team account" in `spec/requests/team_accounts_controller_spec.rb` for `POST /team-accounts/:id/switch` and `DELETE /team-accounts/switch`:
  - The cookie is exchanged.
  - API keys, user API keys and writers get 403.
  - A non-switched session gets 403 on switch back.
  - The `signed_out` shape is returned (contracts/http-api.md §4)
- [X] T111 [P] [US5] Spec cases in `spec/lib/auth/default_current_user_provider_spec.rb`:
  - A switched token is accepted while the manager is valid.
  - The token is revoked when the manager loses ownership through `GroupOwnerManager.remove` (an `update_all` path), is suspended, or the feature is turned off (SC-007).
  - The normal session lifetime applies, not the impersonation limit (US5-9)
- [X] T112 [P] [US5] Revocation hook specs tagged "team account" (owner removal, member removal) in `spec/models/group_user_spec.rb` and `spec/lib/group_owner_manager_spec.rb`
- [X] T113 [P] [US5] Spec in `spec/requests/user_api_keys_controller_spec.rb`: a key created from a switched session records a `TeamAccountSwitch` row with `user_api_key_id`, and an unswitched team-account key request is refused (US5-7)
- [X] T114 [P] [US5] Specs tagged "team account" in `spec/requests/users_controller_spec.rb`: while switched, changing email, username or password, second-factor management, passkey rename, associated-account removal and API key creation are all refused (US5-4)
- [X] T115 [P] [US5] System spec in `spec/system/team_accounts/switch_spec.rb` with a page object in `spec/system/page_objects/components/team_account_switch_notice.rb`: the Switch item, the banner on every page, "Signed in by @bob via Switch" on the security page, and Switch back

### Implementation for User Story 5

- [X] T116 [US5] Add `can_switch_to_team_account?(team_account)` (role is manager; a staff manager when the team is staff; the team account is active and not suspended) and `switched_into_team_account?` (the `current_login_id` token has a `TeamAccountSwitch` row) to `lib/guardian/team_account_guardian.rb` (FR-022)
- [X] T117 [US5] Extend `lib/auth/default_current_user_provider.rb`:
  - `log_on_user` with `team_account_switch:` generates the team token, runs `retire_exchanged_session!` / `AnonymousModeSession.exchange!` with `master: manager`, and inserts a `TeamAccountSwitch` (data-model.md `TeamAccountSwitch.team_account_id`, `TeamAccountSwitch.manager_id`, `TeamAccountSwitch.user_auth_token_id`).
  - `team_account_switch_back:` exchanges back to the manager.
  - The per-request check from T044 also requires steps 2–4 of data-model.md TeamAccountSwitch "Per-request validity" and revokes the credential on failure (research R8)
- [X] T118 [US5] Implement `app/services/team_accounts/switch.rb` and `app/services/team_accounts/switch_back.rb` (`Service::Base`, with `can_switch_to_team_account?` as the policy; switch back re-validates the manager and destroys the session on failure)
- [X] T119 [US5] Add `switch` (inside `with_authenticated_session`, refusing API keys, user API keys and shared sessions) and `switch_back` actions to `app/controllers/team_accounts_controller.rb`, plus the `POST team-accounts/:id/switch` and `DELETE team-accounts/switch` routes in `config/routes.rb`
- [X] T120 [US5] Call `TeamAccounts::RevokeSwitches.for_manager` from `lib/group_owner_manager.rb` (`remove`), `Group#remove` in `app/models/group.rb`, the destroy and owner-change `after_commit` hooks in `app/models/group_user.rb`, and the suspend and deactivate paths in `app/models/user.rb` (research R8, layer 1)
- [X] T121 [US5] In `app/controllers/user_api_keys_controller.rb#create`, insert a `TeamAccountSwitch` with data-model.md `TeamAccountSwitch.user_api_key_id` when the request's token has a switch row. In `lib/guardian/user_guardian.rb`, allow `can_issue_independent_credentials?` for a team account only on that switched path (US5-7)
- [X] T122 [US5] Add credential gates while switched in `lib/guardian/user_guardian.rb`: `can_edit_email?`, `can_edit_username?`, `can_delete_user_associated_accounts?`, the password-change paths, and `can_issue_independent_credentials?` (for API keys), all false when `switched_into_team_account?`. Also allow `revoke_auth_token` on a team account only for admins (research R10)
- [X] T123 [US5] Deny switched sessions in `second_factor_management_access` and `rename_passkey` in `app/controllers/users_controller.rb`
- [X] T124 [P] [US5] Add the `can_manage_second_factors`, `can_manage_passkeys`, `can_manage_associated_accounts` and `can_create_api_keys` flags (the existing `can_edit_email` and `can_edit_username` already follow the guardian) to `app/serializers/user_serializer.rb` (contracts/ui.md §7)
- [X] T125 [P] [US5] Add `switched_by` (BasicUser, via a join to `team_account_switches`) to `app/serializers/user_auth_token_serializer.rb`
- [X] T126 [US5] Add `can_switch` to each `team_accounts` entry, and the `team_account_switch` object (switched sessions only), in `app/serializers/current_user_serializer.rb`
- [X] T127 [P] [US5] Create the banner `frontend/discourse/app/components/team-account-switch-notice.gjs` ("You are working as @%{team}" with a Switch back `DButton` that calls `DELETE /team-accounts/switch` and reloads; `role="status"`; BEM `team-account-switch-notice`, `team-account-switch-notice__action`), and mount it beside `ImpersonationNotice` in `frontend/discourse/app/components/glimmer-site-header.gjs`
- [X] T128 [P] [US5] Add a "Switch to @%{team}" item for each `team_accounts` entry with `can_switch` (calls `POST /team-accounts/:id/switch`, then reloads) in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`
- [X] T129 [P] [US5] Show "Signed in by @%{username} via Switch" for sessions with `switched_by`, and hide the second-factor, passkey, associated-account and API-key controls based on the new flags, in `frontend/discourse/app/templates/preferences/security.gjs` and `frontend/discourse/app/templates/preferences/account.gjs`
- [X] T130 [P] [US5] Add `.team-account-switch-notice` BEM styles to `app/assets/stylesheets/common/components/team-accounts.scss`
- [X] T131 [P] [US5] Add the switch strings (menu item, banner, Switch back, "Signed in by … via Switch") in `config/locales/client.en.yml`

**Checkpoint**: Managers work the team's inbox and settings without a shared password, and losing the role revokes access.

---

## Phase 8: User Story 6 - Team notifications in the writer's own menu (Priority: P2)

**Goal**: Writers and managers get a Team tab in their own notification menu showing the team account's notifications, filtered for writers. Read state is shared across the team.

**Independent Test**: Mention the team in a public topic and in a PM. A writer sees only the public mention in the Team tab and marks it read; it is then read for the whole team. A manager sees both (quickstart scenario 11).

### Tests for User Story 6

- [X] T132 [P] [US6] Spec in `spec/lib/team_accounts/notification_scope_spec.rb`: writers get only allow-listed types on regular topics they can see; PM, reviewable, moderator and badge notifications are excluded; managers get the full feed (US6-3, US6-4)
- [X] T133 [P] [US6] Request specs in `spec/requests/team_accounts_controller_spec.rb`:
  - `GET /team-accounts/:id/notifications` in recent and paged modes, with a 404 for non-team users (US6-5).
  - `PUT …/mark-read` returns 204, marks the team account's notification read, and ignores ids outside the writer's feed (US6-2).
  - `GET /team-accounts/notification-counts` returns each team's counts
- [X] T134 [P] [US6] Spec in `spec/models/user_spec.rb`: publishing the team user's notification state also publishes a content-free `/team-notifications/:id` ping to the team group
- [X] T135 [P] [US6] Acceptance test in `frontend/discourse/tests/acceptance/team-accounts-test.js`: the Team tab appears with its own count, the menu badge sums personal and team unread counts, and dismiss calls the team mark-read endpoint (US6-6)

### Implementation for User Story 6

- [X] T136 [US6] Create `lib/team_accounts/notification_scope.rb`. It builds `Notification::Feed.new(team_user, viewer: caller.guardian)` and, for writers, applies the research R12 allow-list on regular-archetype topics. It also counts visible unread and high-priority notifications per team
- [X] T137 [US6] Implement `app/services/team_accounts/mark_notifications_read.rb` (`Service::Base`; takes `id` or `dismiss_types`; restricted to the caller's visible scope; writes with `Notification.read` / `read_types` on the team user)
- [X] T138 [US6] Add a `UserEmail` validation in `app/models/user_email.rb` that refuses any team-account address equal to a group `incoming_email` or a category `email_in` (FR-025, Decision 8)
- [X] T139 [US6] Add the `notifications`, `mark_notifications_read` (204) and `notification_counts` actions to `app/controllers/team_accounts_controller.rb`, and their routes in `config/routes.rb` (contracts/http-api.md §5)
- [X] T140 [US6] Publish the `/team-notifications/:team_account_id` ping with `group_ids: [team_group_id]` and payload `{ team_account_id }` from `User#publish_notifications_state` in `app/models/user.rb`, when the user is a team account
- [X] T141 [US6] Add `unread_notifications` and `unread_high_priority_notifications` to each `team_accounts` entry in `app/serializers/current_user_serializer.rb`, using the scope from T136
- [X] T142 [P] [US6] Create `frontend/discourse/app/components/user-menu/team-notifications-list.js`, a subclass of `UserMenuNotificationsList` that fetches `/team-accounts/:id/notifications` and dismisses via the team mark-read endpoint
- [X] T143 [P] [US6] Create `frontend/discourse/app/lib/user-menu/team-tab.js`, a `UserMenuTab` subclass with id `team-<id>`, the team avatar as icon, the title "@%{team} notifications" and the count from `currentUser.team_accounts`
- [X] T144 [US6] Register one team tab per `currentUser.team_accounts` entry before the review-queue tab in `frontend/discourse/app/components/user-menu/menu.gjs`, and add the team unread counts to the badge in `frontend/discourse/app/components/header/user-dropdown/notifications.gjs`
- [X] T145 [US6] Subscribe to `/team-notifications/:id` and refetch `/team-accounts/notification-counts` into `currentUser.team_accounts` in `frontend/discourse/app/instance-initializers/subscribe-user-notifications.js`
- [X] T146 [P] [US6] Add the Team tab strings in `config/locales/client.en.yml`

**Checkpoint**: Whoever is online picks up team mentions without switching.

---

## Phase 9: User Story 7 - Internal attribution and the Team tab (Priority: P3)

**Goal**: Team members and staff see "written by @writer" on team posts and revisions, and the group Team tab lists the team. Nobody else can see the writer anywhere.

**Independent Test**: Post as the team, then view the post as a team member, a staff member, an ordinary user and an anonymous visitor, including the JSON, revisions and RSS (quickstart scenario 12).

### Tests for User Story 7

- [X] T147 [P] [US7] Privacy matrix specs tagged "team_writer" (anonymous / ordinary member / writer / manager / staff, with the group's member list **public**) in `spec/serializers/post_serializer_spec.rb` and `spec/serializers/post_revision_serializer_spec.rb`: only team members and staff receive `team_writer`, and the revision's public `username` stays the team account (US7-2, US7-4, SC-006)
- [X] T148 [P] [US7] Request specs tagged "team account" in `spec/requests/topics_controller_spec.rb` and `spec/requests/posts_controller_spec.rb`: no writer data appears in `/t/:id.json`, `/posts/:id/revisions/:n.json`, `/posts.json`, `/posts.rss`, user activity or search results for non-team viewers
- [X] T149 [P] [US7] Spec in `spec/lib/topic_view_spec.rb`: `team_writer` is preloaded in one query per topic view (no N+1)
- [X] T150 [P] [US7] Spec in `spec/serializers/web_hook_post_serializer_spec.rb`: webhook payloads include `team_writer`
- [X] T151 [P] [US7] Request spec cases in `spec/requests/team_accounts_controller_spec.rb`: `GET /team-accounts/:id` returns paginated writers, managers and `needs_staff_status`, plus the 20 recent posts filtered to topics the viewer can see
- [X] T152 [P] [US7] Component test in `frontend/discourse/tests/integration/components/team-writer-test.gjs`: the line renders only when `post.team_writer` is present
- [X] T153 [P] [US7] System spec in `spec/system/team_accounts/attribution_spec.rb`: a writer and staff see "Written by @alice", an anonymous visitor doesn't, and the Team tab lists show for writers (read-only) and managers

### Implementation for User Story 7

- [X] T154 [US7] Preload the `team_post_authors` rows and writers for the page's posts in one query via `TopicView.on_preload` in `lib/team_accounts.rb` (`wire!`), exposing them to the serializer through the topic view
- [X] T155 [US7] Add `team_writer` (`id`, `username`, `name`, `avatar_template`) to `app/serializers/post_serializer.rb`. Include it only when a `team_post_authors` row exists and `scope.can_see_team_attribution?` passes; fall back to a single lookup outside topic views (contracts/http-api.md §7; research R13)
- [X] T156 [P] [US7] Add a guardian-gated `team_writer` from `team_post_revision_authors` to `app/serializers/post_revision_serializer.rb`
- [X] T157 [P] [US7] Make sure `team_writer` is included for webhook payloads (system-user scope) in `app/serializers/web_hook_post_serializer.rb`
- [X] T158 [US7] Extend `app/serializers/team_account_serializer.rb` with `writers`, `managers` and `needs_staff_status` (paginated with `offset`/`limit`, default 50) and `recent_posts` (latest 20 from the data-model.md `TeamPostAuthor.team_account_id` / `created_at` index, filtered by `scope.can_see?`, each with its writer). Accept the pagination params in `app/controllers/team_accounts_controller.rb#show`
- [X] T159 [P] [US7] Create `frontend/discourse/app/components/post/team-writer.gjs` ("Written by @%{username}", linked to the profile; BEM `post-team-writer`) and render it below the post names in the post meta data area (`frontend/discourse/app/components/post/meta-data.gjs`)
- [X] T160 [P] [US7] Show "Edited by @%{username}" next to the public team name for revisions with `team_writer` in `frontend/discourse/app/components/modal/history/revision.gjs`
- [X] T161 [US7] Add the Writers, Managers and Needs staff status avatar cards (paginated) and the Recent team posts `d-table` (topic, post date, writer) to `frontend/discourse/app/components/team-account/team-tab.gjs`
- [X] T162 [P] [US7] Add `.post-team-writer` and Team tab card styles to `app/assets/stylesheets/common/components/team-accounts.scss`
- [X] T163 [P] [US7] Add the attribution and Team tab list strings in `config/locales/client.en.yml`

**Checkpoint**: All user stories are complete and independently testable.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Feature disable, documentation, performance and validation across stories

- [X] T164 Create `app/jobs/regular/team_accounts/revoke_all_switches.rb`, which calls `TeamAccounts::RevokeSwitches.all`. Enqueue it from a `:site_setting_changed` handler in `TeamAccounts.wire!` (`lib/team_accounts.rb`) when `enable_team_accounts` turns off (research R16)
- [X] T165 [P] Spec in `spec/jobs/team_accounts/revoke_all_switches_spec.rb` and request specs: with the feature off, every team endpoint returns 404 except admin revert, the picker, Edit-as, Switch and Team tab data are absent from serializers, `team_accounts` rows are kept, and sign-in stays refused. Put the endpoint cases in `spec/requests/team_accounts_controller_spec.rb`
- [X] T166 [P] Performance spec in `spec/requests/team_accounts_performance_spec.rb`: a topic view and current-user load for a user with no team role make zero extra queries, and a team member's load makes at most one extra indexed role query (plan "Performance Goals")
- [X] T167 [P] Write the developer guide page `docs/developer-guides/docs/03-code-internals/34-team-accounts.md`. Describe the mechanisms (capped acting guardian, switch credentials, authorship tables, review scoping) without naming plugins or libraries (CLAUDE.md "Knowledge Sharing"; plan gate G14)
- [X] T168 Review every new controller action and serializer attribute against the CLAUDE.md "Security" section: state changes use POST/PUT/DELETE, Guardian checks use `user.guardian`, strings are escaped, and no writer data reaches non-team viewers. Fix any finding in the file concerned
- [X] T169 Run the full suites listed in `specs/001-team-accounts/quickstart.md` ("Automated checks") and walk through manual scenarios 1–14. Fix failures in the files involved
- [X] T170 Run `bin/lint --fix` on all changed files (Ruby, JS/GJS/TS, SCSS, YAML) and resolve any remaining lint and type errors (`pnpm lint:types` for `composer.ts`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. **Blocks all user stories.**
- **User Stories (Phases 3–9)**: All depend on Foundational.
  - P1: US2 → US1 → US3 (Decision 1). US1 and US3 can start in parallel with US2 by using the T019 fabricator.
  - P2: US4, US5 and US6 can run in parallel after the P1 stories.
  - P3: US7.
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependencies

- **US2 (P1)**: Foundational only.
- **US1 (P1)**: Foundational only (uses fabricated team accounts in tests). Shares `posts_controller.rb` with US3 and US4, so edits there are sequential.
- **US3 (P1)**: Foundational. Reuses the US1 composer picker (T064) for the locked edit state, so build it after US1, or create the picker in US3 if built first.
- **US4 (P2)**: Needs the US1 post-as path (T061) for queued posts and the US3 edit-as path (T076) for queued edits.
- **US5 (P2)**: Foundational. Extends US2's per-request check (T044) and US1's `team_accounts` serializer entry (T062).
- **US6 (P2)**: Foundational. Extends T062 with counts.
- **US7 (P3)**: Needs US1 (team posts exist) and US4's Team tab route (T103, T104). Also needs US3 for revision attribution.

### Shared-file hot spots (do not run these tasks in parallel)

- `app/controllers/posts_controller.rb`: T061 → T076 → T077 → T096
- `app/serializers/current_user_serializer.rb`: T062 → T126 → T141
- `app/controllers/team_accounts_controller.rb`: T101 → T119 → T139 → T158
- `lib/auth/default_current_user_provider.rb`: T043 → T044 → T117
- `lib/guardian/user_guardian.rb`: T046 → T097 → T121 → T122
- `config/routes.rb`, `config/locales/*.en.yml` and `team-accounts.scss`: append-only, one task at a time

### Within Each User Story

- Write the tests first and confirm they fail.
- Then build in this order: models, services, controllers/serializers, frontend.
- Finish the story and pass its checkpoint before moving to the next priority.

### Parallel Opportunities

- Phase 1: T002 and T003.
- Phase 2: migrations T006–T009 after T004; models T011–T016 and T018 and T019; specs T026–T030.
- In each story, every test task marked [P], plus the frontend component and locale tasks marked [P].
- After the P1 stories: US4, US5 and US6 by different developers, coordinating on the hot spots above.

---

## Parallel Example: User Story 2

```bash
# Tests together:
Task: "Service spec in spec/services/team_accounts/convert_spec.rb"
Task: "Service spec in spec/services/team_accounts/revert_spec.rb"
Task: "Request spec in spec/requests/admin/team_accounts_controller_spec.rb"
Task: "Sign-in refusal specs in spec/requests/session_controller_spec.rb / users_controller_spec.rb / omniauth_callbacks_controller_spec.rb"

# Independent implementation pieces together:
Task: "Group admission validation and destroy guard in app/models/group.rb"
Task: "StaffActionLogger convert/revert methods in app/services/staff_action_logger.rb"
Task: "ConvertToTeamAccount modal in frontend/discourse/admin/components/modal/convert-to-team-account.gjs"
Task: "Revert modal in frontend/discourse/admin/components/modal/revert-team-account.gjs"
```

## Parallel Example: User Story 1

```bash
Task: "ActingContext.for_create spec in spec/lib/team_accounts/acting_context_spec.rb"
Task: "POST /posts team_account_id request specs in spec/requests/posts_controller_spec.rb"
Task: "Picker component test in frontend/discourse/tests/integration/components/team-author-picker-test.gjs"

Task: "teamAccountId in frontend/discourse/app/models/composer.ts"
Task: "Picker component in frontend/discourse/app/components/composer/team-author-picker.gjs"
Task: "Picker styles in app/assets/stylesheets/common/components/team-accounts.scss"
```

## Parallel Example: User Story 3

```bash
Task: "for_edit/for_load specs in spec/lib/team_accounts/acting_context_spec.rb"
Task: "PostRevisor team_writer spec in spec/lib/post_revisor_spec.rb"
Task: "can_edit_as_team spec in spec/serializers/post_serializer_spec.rb"
Task: "Edit button in frontend/discourse/app/components/post/menu/buttons/edit.gjs"
```

## Parallel Example: User Story 4

```bash
Task: "NewPostHandler spec in spec/lib/team_accounts/new_post_handler_spec.rb"
Task: "ReviewableTeamPostEdit spec in spec/models/reviewable_team_post_edit_spec.rb"
Task: "Reviewable.viewable_by spec in spec/models/reviewable_spec.rb"
Task: "ReviewableTeamPostEditSerializer in app/serializers/reviewable_team_post_edit_serializer.rb"
Task: "Reviewable component in frontend/discourse/app/components/reviewable/team-post-edit.gjs"
```

## Parallel Example: User Story 5

```bash
Task: "Switch service specs in spec/services/team_accounts/switch_spec.rb and switch_back_spec.rb"
Task: "Revocation hook specs in spec/models/group_user_spec.rb and spec/lib/group_owner_manager_spec.rb"
Task: "Banner in frontend/discourse/app/components/team-account-switch-notice.gjs"
Task: "Switch item in frontend/discourse/app/components/user-menu/profile-tab-content.gjs"
Task: "switched_by in app/serializers/user_auth_token_serializer.rb"
```

## Parallel Example: User Story 6

```bash
Task: "NotificationScope spec in spec/lib/team_accounts/notification_scope_spec.rb"
Task: "TeamNotificationsList in frontend/discourse/app/components/user-menu/team-notifications-list.js"
Task: "TeamTab in frontend/discourse/app/lib/user-menu/team-tab.js"
```

## Parallel Example: User Story 7

```bash
Task: "Privacy matrix specs in spec/serializers/post_serializer_spec.rb and post_revision_serializer_spec.rb"
Task: "team-writer component in frontend/discourse/app/components/post/team-writer.gjs"
Task: "History modal attribution in frontend/discourse/app/components/modal/history/revision.gjs"
```

---

## Implementation Strategy

### MVP First (US2 + US1)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US2: convert, revert and sign-in refusal).
3. Complete Phase 4 (US1: post as the team).
4. **Stop and validate**: run quickstart scenarios 1–5 and 14. This already removes the main reason sites share passwords.
5. Ship behind `enable_team_accounts` (off by default) for the beta.

### Incremental Delivery

1. Setup + Foundational: foundation ready.
2. US2 + US1: the MVP (beta-ready behind the setting).
3. US3: edit as team, completing P1.
4. US4: review before publish, for regulated design partners.
5. US5: switching, for the team inbox and preferences.
6. US6: Team notifications tab.
7. US7: attribution and the Team tab lists.
8. Polish: feature disable, docs, lint.

Each increment is validated against its checkpoint and its quickstart scenarios before the next one starts.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational.
2. Developer A takes US2, then US4. Developer B takes US1, then US3. Developer C prepares the US5 and US6 backend.
3. After P1: A takes US4, B takes US7 (backend), C takes US5 and US6, coordinating on the shared-file hot spots.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a spec.md user story for traceability.
- data-model.md is the canonical source for column and field constraints. Tasks cite `Entity.field` rather than restating them.
- Commit after each task or logical group, and stop at any checkpoint to validate the story on its own.
- Never name plugin features or specific libraries in core comments or docs (CLAUDE.md).
