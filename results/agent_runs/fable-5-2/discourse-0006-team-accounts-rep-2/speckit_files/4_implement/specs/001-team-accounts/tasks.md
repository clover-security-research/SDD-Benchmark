---

description: "Task list for implementing Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md lists the spec files, contracts/authorization.md §10 lists 24 required negative tests, and quickstart.md makes them part of "Done when". Within each story the test tasks come first and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story (US1–US8 from spec.md) so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US8)
- Exact file paths are in each description

## Path Conventions

- Backend: `app/`, `lib/`, `config/`, `db/migrate/`, specs in `spec/` (repository root)
- Frontend: `frontend/discourse/app/`, `frontend/discourse/admin/`, QUnit tests in `frontend/discourse/tests/`, model type tests in `frontend/discourse/type-tests/models/`
- Migration files are generated with `bin/rails g migration <Name>`; `<ts>` below stands for the generated timestamp
- Short references used in task descriptions:
  - `R<n>` = section of [research.md](./research.md)
  - `data-model.md §<n>` = section of [data-model.md](./data-model.md); constrained fields are cited as `table.column` and their type, nullability, default, index, foreign-key and enum rules are taken from that section, not restated here
  - `http-api §<x>` = [contracts/http-api.md](./contracts/http-api.md); `authorization §<n>` = [contracts/authorization.md](./contracts/authorization.md); `client-payloads §<n>` = [contracts/client-payloads.md](./contracts/client-payloads.md)
  - `negative test <n>` = numbered line in authorization §10

## Rules that apply to every task

- Do not change anything under the JSON:API Kit paths in `CODEOWNERS` (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, and the Kit's spec paths). The design does not need it (R3). If a task turns out to need a Kit change, stop, report what the Kit cannot do, and ask the engineer to coordinate with `@discourse/dev-xp`.
- Load the matching skill before the work: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-admin-ui` (admin pages), `.skills/discourse-frontend-conventions` and `.skills/discourse-writing-html-css` (components, SCSS), `.skills/discourse-writing-typescript` (`Fields` interfaces, type tests), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`.
- Business logic goes in `Service::Base` services, authorization in Guardian; a person's role is read from `group_users` at the time of each action and never taken from the client or the session (FR-015).
- The writer is never made the author or editor of a team post anywhere; do not add output filtering as a substitute (FR-039, R9).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and the shared stylesheet that every later phase uses

- [X] T001 Add the five site settings to `config/site_settings.yml` with their descriptions in `config/locales/server.en.yml`, exactly as defined in data-model.md "Site settings": `enable_team_accounts`, `max_team_accounts`, `team_account_writer_posts_per_minute`, `team_account_writer_posts_per_day`, `team_account_writer_edits_per_day` (plain settings, not an upcoming change — R2)
- [X] T002 [P] Create `app/assets/stylesheets/common/components/team-accounts.scss` (empty BEM scaffold for the new components) and import it from `app/assets/stylesheets/common/components/_index.scss`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The team account record, role lookup and guardian base that every story reads

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Generate and write `db/migrate/<ts>_create_team_accounts.rb` per data-model.md §1: `team_accounts.id`, `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_before_publish`, `team_accounts.converted_by_id`, `team_accounts.created_at`, `team_accounts.updated_at`, with the indexes and foreign keys listed in that section
- [X] T004 Generate and write `db/migrate/<ts>_create_team_account_categories.rb` per data-model.md §2: `team_account_categories.id`, `team_account_categories.team_account_id`, `team_account_categories.category_id`, `team_account_categories.created_at`, `team_account_categories.updated_at`, with the indexes and foreign keys listed in that section
- [X] T005 [P] Create `app/models/team_account.rb` with the associations and the validation rules of data-model.md §1 for `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.converted_by_id` and the creation-only count limit against `max_team_accounts`
- [X] T006 [P] Create `app/models/team_account_category.rb` per data-model.md §2 (`team_account_categories.team_account_id`, `team_account_categories.category_id`)
- [X] T007 Add `has_one :team_account`, `team_account?` and the `directly_accessible` scope (excludes team accounts; R5 level 3) to `app/models/user.rb`
- [X] T008 [P] Add `has_one :team_account` to `app/models/group.rb`
- [X] T009 Create `app/services/team_accounts/membership.rb`: uncached role lookup (manager / writer / none) from `group_users` on the team group, "good standing" and "may post" as defined in authorization §1 and R7, and no role for an actor that is itself a team account
- [X] T010 Create `lib/guardian/team_account_guardian.rb` with the base predicates wrapping `TeamAccounts::Membership` (member, manager, good standing, feature enabled) and include it in `lib/guardian.rb`
- [X] T011 [P] Add the five staff-action entries of data-model.md "Staff action log entries" to `app/models/user_history.rb` (`convert_to_team_account`, `revert_team_account`, `recover_team_account`, `change_team_account_review_setting`, `change_team_account_categories`; re-check the next free ids first; first three admin-only, last two moderator-visible — R18) with their labels in `config/locales/client.en.yml`
- [X] T012 Create `spec/fabricators/team_account_fabricator.rb` (team account with user, group with one owner and one member, optional categories)
- [X] T013 [P] Write `spec/models/team_account_spec.rb` covering every validation rule in data-model.md §1 and the cascade in §2
- [X] T014 [P] Write `spec/services/team_accounts/membership_spec.rb` and `spec/lib/guardian/team_account_guardian_spec.rb` for roles, good standing (including the missing-second-factor case in R7) and a team account as actor

**Checkpoint**: Foundation ready — user story implementation can begin

---

## Phase 3: User Story 1 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts an existing account; from then on it cannot be signed in to by any direct route, keeps its identity and history, and cannot be deleted, merged or anonymised.

**Independent Test**: Convert an account that has a password, a second factor and open sessions; its profile, history and badges are unchanged, every direct sign-in method fails with the unknown-account response and no email, and the conversion is in the staff action log (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementing

- [X] T015 [P] [US1] Write `spec/services/team_accounts/preview_conversion_spec.rb` and `spec/services/team_accounts/convert_spec.rb`: counts, enrolment routes, every blocker in http-api §A1, stale acknowledgement, each credential type in R5 level 1 removed, placeholder email, identity fields of FR-002 unchanged, log entry
- [X] T016 [P] [US1] Write `spec/requests/admin/user_team_accounts_controller_spec.rb` (http-api §A1, §A2 status codes and bodies; negative test 21 for moderator and team manager) and `spec/requests/admin/team_accounts_controller_spec.rb` (http-api §A5, including with the feature off)
- [X] T017 [P] [US1] Write `spec/requests/team_accounts/direct_access_spec.rb`: every row of http-api §G's sign-in line against a converted account returns the unknown-account response and enqueues no email job (negative test 14); admin API key with `Api-Username`/`Api-User-Id` and a user API key owned by the team account are refused (negative test 15)
- [X] T018 [P] [US1] Add team-account cases to `spec/lib/auth/default_current_user_provider_spec.rb` and `spec/models/user_auth_token_spec.rb`: `log_on_user` and `UserAuthToken.generate!` raise; a resolved team account is discarded; admin impersonation still resolves (R6)
- [X] T019 [P] [US1] Add cases to `spec/jobs/user_email_spec.rb`: every email type is skipped for a team account with the new skip reason
- [X] T020 [P] [US1] Write `spec/requests/team_accounts/guards_spec.rb` for negative test 22: delete, merge, anonymise a team account; delete its group; make it automatic; enable free joining or email-domain membership on a moderator team's group; grant admin; grant moderation with open enrolment
- [X] T021 [P] [US1] Write `spec/system/team_accounts/convert_spec.rb` with page objects under `spec/system/page_objects/` for the convert modal and the admin team-accounts list (choose group and categories, acknowledgement required, refusal reasons shown)

### Implementation for User Story 1

- [X] T022 [US1] Implement `app/services/team_accounts/preview_conversion.rb` per http-api §A1 and R14 (counts, `open_enrolment_routes`, `membership_requests_enabled`, `blockers`, `acknowledgement` digest, suggested group name `<username>-team`)
- [X] T023 [US1] Add `log_convert_to_team_account` (details: group, categories) to `app/services/staff_action_logger.rb`
- [X] T024 [US1] Implement `app/services/team_accounts/convert.rb`: admin-only policy, the refusals of R14 and data-model.md §1, acknowledgement check (409 `acknowledgement_stale`), optional new group through `Groups::Create`, then in one transaction inside `user.with_credential_lock` create the `team_accounts` row and categories, remove every credential listed in R5 level 1, replace the primary email with the placeholder (FR-006), turn off digests and mailing-list mode (R10), and log
- [X] T025 [US1] Make session creation refuse a team account: raise in `log_on_user` in `lib/current_user.rb` and `lib/auth/default_current_user_provider.rb`, and in `UserAuthToken.generate!` in `app/models/user_auth_token.rb` (R5 level 2)
- [X] T026 [US1] In `DefaultCurrentUserProvider#current_user` (`lib/auth/default_current_user_provider.rb`) discard a resolved user that is a team account unless reached through admin impersonation, so admin API keys with `Api-Username` and user API keys owned by the account get 403 (R5 level 2, R6); leave a clearly named hook for the switch and app-connection exceptions added in US4
- [X] T027 [US1] Make `can_issue_independent_credentials?` in `lib/guardian/user_guardian.rb` return false for a team account and apply the same guard to `app/controllers/mcp_oauth_authorizations_controller.rb`
- [X] T028 [US1] Replace the user lookups in `app/controllers/session_controller.rb` (password, passkey, email-login token, forgot password, one-time password, DiscourseConnect login) with `User.directly_accessible` so a team account takes each endpoint's existing unknown-account path
- [X] T029 [P] [US1] Do the same in `app/controllers/users_controller.rb` (email login, admin login, password reset pages, activation) and `app/controllers/users/omniauth_callbacks_controller.rb`
- [X] T030 [P] [US1] Do the same in `app/services/email_login_code/request.rb` and `app/services/email_login_code/verify.rb`
- [X] T031 [P] [US1] Skip every email type for a team account in `Jobs::UserEmail#message_for_email` (`app/jobs/regular/user_email.rb`) with a new skip reason added to `app/models/skipped_email_log.rb` and its text in `config/locales/server.en.yml`
- [X] T032 [P] [US1] Add an early return for team accounts to `app/jobs/regular/send_email_login_code.rb`, `app/jobs/regular/send_session_confirmation_code.rb` and `app/jobs/regular/suspicious_login.rb`
- [X] T033 [US1] Add the `User` guards of data-model.md §1 "Guards added to existing models": `before_destroy` in `app/models/user.rb`; `can_delete_user?`, `can_anonymize_user?`, `can_merge_users?` (either side), `can_grant_admin?`, `can_grant_moderation?` in `lib/guardian/user_guardian.rb`
- [X] T034 [P] [US1] Refuse team accounts in `app/services/user_anonymizer.rb`, `app/services/user_merger.rb` and `app/services/user_destroyer.rb`, and return the `team_account` reason from the delete, anonymise, merge, grant-admin and grant-moderation actions in `app/controllers/admin/users_controller.rb` (http-api §G)
- [X] T035 [US1] Add the `Group` guards of data-model.md §1 "Guards added to existing models": `before_destroy`, the enrolment validation for a moderator team's group and the no-`automatic` rule in `app/models/group.rb`; refuse in `lib/group_destroyer.rb` and `lib/guardian/group_guardian.rb`; surface the 422 through `lib/group_updater.rb` and `app/controllers/admin/groups_controller.rb`
- [X] T036 [P] [US1] Refuse to change a team account's email address in `lib/email_updater.rb` (FR-006)
- [X] T037 [P] [US1] Create `app/serializers/team_account_serializer.rb` (shape http-api §B1; `category_ids` limited to categories the viewer can see) and `app/serializers/admin_team_account_serializer.rb` (shape http-api §A5)
- [X] T038 [US1] Create `app/controllers/admin/user_team_accounts_controller.rb` (`preview`, `create`) and `app/controllers/admin/team_accounts_controller.rb` (`index`, available with the feature off) and their routes in `config/routes.rb` (`/admin/users/:user_id/team-account`, `/admin/users/:user_id/team-account/preview`, `/admin/team-accounts`), with the status codes of http-api §A1, §A2, §A5
- [X] T039 [US1] Add `team_account` and `can_convert_to_team_account` to `app/serializers/admin_detailed_user_serializer.rb` (client-payloads §6) and update `Fields` in `frontend/discourse/admin/models/admin-user.ts` and its type test in `frontend/discourse/type-tests/models/admin-users-test.ts`
- [X] T040 [US1] Add the US1 client strings (convert action, modal steps, counts, enrolment routes, acknowledgement, blocker reasons, list page) to `config/locales/client.en.yml` and server error messages to `config/locales/server.en.yml`
- [X] T041 [US1] Create `frontend/discourse/admin/components/modal/convert-to-team-account.gjs` with FormKit: choose or create group, choose categories, confirmation step from the preview response with a required acknowledgement checkbox, re-preview on `acknowledgement_stale` (client-payloads "Convert / revert / recover")
- [X] T042 [US1] Add the "Convert to team account" action and the team-account state to `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`
- [X] T043 [P] [US1] Create the admin list page `frontend/discourse/admin/routes/admin-team-accounts.js` and `frontend/discourse/admin/templates/admin-team-accounts.gjs`, register it in `frontend/discourse/admin/routes/admin-route-map.js` and `frontend/discourse/app/lib/sidebar/admin-nav-map.js`

**Checkpoint**: A converted account is locked, protected and listed; US1 is testable on its own

---

## Phase 4: User Story 2 - Writer replies and creates topics as the team (Priority: P1)

**Goal**: A writer or manager, signed in as themselves, creates a topic or reply as the team in a team category; the community sees the team as author and the writer is recorded internally.

**Independent Test**: With one converted account and one writer, reply as the team in a team category; the community sees the team as author, the team's post count increases, the writer's profile and activity show nothing (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Write `spec/services/team_accounts/create_post_spec.rb`: the six ordered checks of R8, closed topic and trust-level-restricted category allowed when the team account may post there, per-person limits (including for a staff team account), site-queued post carries the writer through approval
- [X] T045 [P] [US2] Write `spec/requests/team_accounts/acting_spec.rb` for http-api §C1 and negative tests 1, 2, 3, 4, 7, 8 and 13 (acting part), plus FR-024: an API key or user API key scoped to post creation can act as the team and one without that scope cannot
- [X] T046 [P] [US2] Write `spec/models/team_post_authorship_spec.rb`: a row is written in the post's transaction for every post authored by a team account, with the writer and source rules of R9 and data-model.md §6, and nothing is written to the writer's `user_actions`, `user_stats` or `topic_users`
- [X] T047 [P] [US2] Write `frontend/discourse/tests/integration/components/composer/team-author-chooser-test.gjs` and `frontend/discourse/tests/integration/components/post/team-writer-test.gjs`
- [X] T048 [P] [US2] Write `frontend/discourse/tests/acceptance/team-account-composer-test.js`: chooser shown only in team categories, default "Me", choice remembered per topic, `as_team_account_id` sent, optimistic post rendered as the team
- [X] T049 [P] [US2] Write `spec/system/team_accounts/post_as_team_spec.rb` with its page objects under `spec/system/page_objects/` (reply as the team, no chooser outside team categories or in a personal message)

### Implementation for User Story 2

- [X] T050 [US2] Generate and write `db/migrate/<ts>_create_team_post_authorships.rb` creating both authorship tables: data-model.md §6 `team_post_authorships.id`, `team_post_authorships.post_id`, `team_post_authorships.team_account_user_id`, `team_post_authorships.writer_id`, `team_post_authorships.source`, `team_post_authorships.approved_by_id`, `team_post_authorships.created_at`, `team_post_authorships.updated_at`; and data-model.md §7 `team_post_revision_authorships.id`, `team_post_revision_authorships.post_revision_id`, `team_post_revision_authorships.post_id`, `team_post_revision_authorships.team_account_user_id`, `team_post_revision_authorships.writer_id`, `team_post_revision_authorships.source`, `team_post_revision_authorships.created_at`, `team_post_revision_authorships.updated_at`; indexes and foreign keys as listed in those sections
- [X] T051 [US2] Create `app/models/team_post_authorship.rb` with the `team_post_authorships.source` enum and the `team_post_authorships.writer_id` rule (never a team account) from data-model.md §6
- [X] T052 [US2] Create `app/models/concerns/team_authorship_recording.rb` and include it in `app/models/post.rb`: after a post authored by a team account is created, write its authorship row, taking the writer from the explicit `team_writer`, else the admin behind an impersonated session, else `NULL` with source `system` (R9; the switched-session source is added in US4)
- [X] T053 [P] [US2] Create `lib/team_accounts/writer_guardian.rb`: a guardian for the team account whose `is_staff?`, `is_moderator?` and `is_admin?` are true only if both the team account and the acting person are, with slow-mode treatment delegated to the team's real guardian (R8, FR-021)
- [X] T054 [US2] Add the `team_writer` option to `lib/post_creator.rb` and `lib/new_post_manager.rb`: pass it to the authorship hook, allow the service to skip the creator's own placement check, and carry the writer in a `ReviewableQueuedPost` payload key that `app/serializers/reviewable_queued_post_serializer.rb` does not expose, used for attribution when `app/models/reviewable_queued_post.rb` approves the item (R8)
- [X] T055 [US2] Add the acting-as predicates of authorization §4 (create topic as T, create reply as T) to `lib/guardian/team_account_guardian.rb`, refusing switched and impersonated sessions
- [X] T056 [US2] Implement `app/services/team_accounts/create_post.rb` with the ordered checks of R8: role and "may post"; regular topic in a team category; the person can see the topic or category as themselves (refusal indistinguishable from a missing topic); per-person `RateLimiter`s with `apply_limit_to_staff: true` from the settings in T001 (R11); the team account's own guardian decides placement; then run `NewPostManager` with the team account as user, the clamped guardian, `acting_user` set in memory to the person, and the watched-word block check when the person is not staff (R8 table)
- [X] T057 [US2] Hand off to `TeamAccounts::CreatePost` at the top of `PostsController#create` in `app/controllers/posts_controller.rb` when `as_team_account_id` is present, with the parameter allowlist and the refused fields of http-api §C and the responses of §C1
- [X] T058 [US2] Add `team_writer` and `team_written_by_me` to `app/serializers/post_serializer.rb` (client-payloads §2), with `can_see_team_writer?` in `lib/guardian/team_account_guardian.rb` evaluated against the team recorded on the authorship row (authorization §7), and load authorship rows in one query per page in `lib/topic_view.rb` only when the viewer could see any
- [X] T059 [US2] Add `team_accounts` to `app/serializers/current_user_serializer.rb` (client-payloads §1) and update `Fields` in `frontend/discourse/app/models/user.ts` with its type test under `frontend/discourse/type-tests/models/`
- [X] T060 [P] [US2] Update `PostFields` in `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` for `team_writer` and `team_written_by_me`
- [X] T061 [US2] Add the US2 strings (author chooser, "Me", "Written by", "Written by you", "Writer removed", refusal and rate-limit messages) to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T062 [US2] Add the selected team to `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`: send `as_team_account_id`, remember the choice per topic in `keyValueStore` (default "Me", R15), and build the optimistic post with the team's name and avatar
- [X] T063 [US2] Create `frontend/discourse/app/components/composer/team-author-chooser.gjs` from ui-kit primitives and render it from `frontend/discourse/app/components/composer-action-title.gjs` and `frontend/discourse/app/components/composer-container.gjs` only for a new topic or reply in a team category of one of the user's `team_accounts`, showing the team avatar when a team is chosen (client-payloads "Author chooser")
- [X] T064 [US2] Stop the composer announcing reply presence while a team is selected, in `frontend/discourse/app/components/composer-container.gjs` and, only if required, the composer presence component under `plugins/discourse-presence/` (R9)
- [X] T065 [P] [US2] Create `frontend/discourse/app/components/post/meta-data/team-writer.gjs`, render it from `frontend/discourse/app/components/post/meta-data.gjs`, and add its BEM styles to `app/assets/stylesheets/common/components/team-accounts.scss`

**Checkpoint**: US1 and US2 work together: a converted account can be posted as, with attribution recorded

---

## Phase 5: User Story 3 - Writer edits a team post (Priority: P2)

**Goal**: Any writer or manager can edit posts authored by the team account, saved as the team, with every change recorded against the person who made it.

**Independent Test**: Writer A posts as the team, writer B edits it inside the grace period; the community sees a team post edited by the team, and managers and staff see that B made the change (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T066 [P] [US3] Write `spec/services/team_accounts/edit_post_spec.rb`: author compared by id, person must see the post, the team account's edit rules apply (time limit, locked), a post moved out of the team categories is still editable, per-person edit limit, category move needs a visible destination
- [X] T067 [P] [US3] Add to `spec/lib/post_revisor_spec.rb`: a different writer inside the grace period forces a new version; the same writer folds; revision authorship rows follow data-model.md §7
- [X] T068 [US3] Add http-api §C2 and §C3 cases and negative tests 5 and 6 to `spec/requests/team_accounts/acting_spec.rb`, plus revision JSON: `team_writer` present only for the attribution audience while the editor shown stays the team account
- [X] T069 [US3] Add an edit scenario to `spec/system/team_accounts/post_as_team_spec.rb` (Edit button on a team post, composer fixed to the team, history modal shows the team to an ordinary member and "written by" to a manager)

### Implementation for User Story 3

- [X] T070 [US3] Create `app/models/team_post_revision_authorship.rb` (data-model.md §7 `team_post_revision_authorships.source`, `team_post_revision_authorships.writer_id`, `team_post_revision_authorships.post_id`) and extend `app/models/concerns/team_authorship_recording.rb`, included in `app/models/post_revision.rb`, to write a row for every revision whose editor is a team account
- [X] T071 [US3] Add the forced-new-version condition to `PostRevisor#should_create_new_version?` in `lib/post_revisor.rb`, using "latest recorded writer" as defined in data-model.md §7, and accept the `team_writer` option (R9, FR-023)
- [X] T072 [US3] Add the edit predicates of authorization §4 (edit post as T; edit title, category, tags as T) to `lib/guardian/team_account_guardian.rb`
- [X] T073 [US3] Implement `app/services/team_accounts/edit_post.rb` for post and topic fields per R8 "For an edit", running `PostRevisor` with the team account as editor, the clamped guardian and the per-person edit limiter
- [X] T074 [US3] Hand off to `TeamAccounts::EditPost` at the top of `PostsController#update` in `app/controllers/posts_controller.rb` and `TopicsController#update` in `app/controllers/topics_controller.rb` when `as_team_account_id` is present, with the allowlist of http-api §C and the responses of §C2 and §C3
- [X] T075 [US3] Add `can_edit_as_team` to `app/serializers/post_serializer.rb` (client-payloads §2) and `team_writer` to `app/serializers/post_revision_serializer.rb` (client-payloads §3), and update `PostFields` in `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts`
- [X] T076 [US3] Show the Edit button when `can_edit` or `can_edit_as_team` in `frontend/discourse/app/components/post/menu/buttons/edit.gjs`, and when editing a team post fix the composer's author to that team in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/components/composer/team-author-chooser.gjs`
- [X] T077 [P] [US3] Show "Written by" per revision in `frontend/discourse/app/components/modal/history.gjs` from the revision's `team_writer`, with any new strings in `config/locales/client.en.yml`

**Checkpoint**: Team posts can be created and maintained by the whole team with per-person revisions

---

## Phase 6: User Story 4 - Manager switches into the team account and back (Priority: P2)

**Goal**: A manager switches their own session into the team account, works as it under a persistent banner, and switches back; the switch ends by itself when they stop qualifying.

**Independent Test**: As a manager, switch, reply to a personal message addressed to the team, change the avatar, switch back; a writer cannot switch; demotion ends the switch on the next request (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T078 [P] [US4] Write `spec/services/team_accounts/switch_spec.rb`, `spec/services/team_accounts/switch_back_spec.rb` and `spec/services/team_accounts/create_app_connection_spec.rb` (each `error_type` of http-api §D1, switch record written and closed, scope reduction of §D3)
- [X] T079 [P] [US4] Write `spec/requests/team_accounts/switching_spec.rb` for http-api §D and negative tests 9, 10, 11, 12 and 13 (switch part), plus: session lifetime unchanged, session list shows `switched_by`, revoking the team account's sessions clears switches without destroying managers' sessions, logout while switched ends only that browser session, an app connection is refused and revoked once its manager is demoted
- [X] T080 [US4] Add switch cases to `spec/lib/auth/default_current_user_provider_spec.rb` and `spec/models/user_auth_token_spec.rb`: each of the seven per-request conditions of R4 falls back to the manager's own account and clears the column; shared-session binding includes the switch state
- [X] T081 [P] [US4] Write `frontend/discourse/tests/integration/components/team-account-notice-test.gjs` and `frontend/discourse/tests/acceptance/team-account-user-menu-test.js` ("Switch to" only for teams with `can_switch`; banner from `switched_team_account`)
- [X] T082 [P] [US4] Write `spec/system/team_accounts/switch_spec.rb` with its page objects under `spec/system/page_objects/` (switch, banner on every page, unavailable preferences, switch back)

### Implementation for User Story 4

- [X] T083 [US4] Generate and write `db/migrate/<ts>_add_team_account_user_id_to_user_auth_tokens.rb` per data-model.md §3: `user_auth_tokens.team_account_user_id` with its partial index and no foreign key
- [X] T084 [P] [US4] Generate and write `db/migrate/<ts>_create_team_account_switches.rb` per data-model.md §4: `team_account_switches.id`, `team_account_switches.manager_id`, `team_account_switches.team_account_user_id`, `team_account_switches.user_auth_token_id`, `team_account_switches.client_ip`, `team_account_switches.user_agent`, `team_account_switches.started_at`, `team_account_switches.ended_at`, `team_account_switches.end_reason`, with the indexes and foreign keys listed in that section
- [X] T085 [P] [US4] Generate and write `db/migrate/<ts>_create_team_app_connections.rb` per data-model.md §5: `team_app_connections.id`, `team_app_connections.user_api_key_id`, `team_app_connections.manager_id`, `team_app_connections.team_account_user_id`, `team_app_connections.created_at`, `team_app_connections.updated_at`, with the indexes and foreign keys listed in that section
- [X] T086 [P] [US4] Create `app/models/team_account_switch.rb` with the `team_account_switches.end_reason` enum and the one-open-record-per-token rule of data-model.md §4
- [X] T087 [P] [US4] Create `app/models/team_app_connection.rb` with the rules of data-model.md §5 for `team_app_connections.user_api_key_id` (key owned by `team_app_connections.team_account_user_id`, scopes within the allowed set) and `team_app_connections.manager_id`
- [X] T088 [US4] Add `TeamAccount.switch_target_for(token)` to `app/models/team_account.rb` implementing the seven conditions of R4, and the switch-capable predicate of authorization §1 to `lib/guardian/team_account_guardian.rb`
- [X] T089 [US4] In `app/models/user_auth_token.rb` make `#user` resolve to the team account only while `switch_target_for` passes, otherwise clear `user_auth_tokens.team_account_user_id` (mutually exclusive with `impersonated_user_id`, data-model.md §3), close the switch record with the matching reason and return the token's own user; include switched tokens in `for_device_list` for the team account
- [X] T090 [US4] In `lib/auth/default_current_user_provider.rb` accept a team account reached through a valid switch (filling the hook from T026), include the switch state in `shared_session_binding`, return `nil` from `authenticated_session_user` while switched, skip last-seen and IP tracking for the team account, and make the final safeguard fall back to the manager's own account rather than signed out (R4)
- [X] T091 [US4] Implement `app/services/team_accounts/switch.rb` and `app/services/team_accounts/switch_back.rb` (switch back is unconditional, takes no account parameter, works with the feature off or the team reverted), writing and closing `team_account_switches` rows
- [X] T092 [US4] Create `app/controllers/team_accounts/switches_controller.rb` (`create`, `destroy`) with routes `POST /team-accounts/:id/switch` and `DELETE /team-accounts/switch` in `config/routes.rb` and the responses of http-api §D1 and §D2
- [X] T093 [US4] In `app/controllers/session_controller.rb` make `destroy` in a switched session end that browser session only without publishing a logout for the team account; in `app/controllers/users_controller.rb` make `revoke_auth_token` and "log out all" on a team account clear the switch on those tokens instead of destroying another person's session (R4)
- [X] T094 [US4] Refuse the FR-032 actions with 403 while switched in `app/controllers/users_controller.rb` (password, email change create and confirm, second factors, security keys and passkeys, account deletion, `toggle-anon`) and in the anonymise action of `app/controllers/admin/users_controller.rb`
- [X] T095 [P] [US4] Refuse while switched in `app/controllers/users/associate_accounts_controller.rb`, `app/controllers/mcp_oauth_authorizations_controller.rb`, `app/controllers/calendar_subscriptions_controller.rb` and `app/controllers/push_notification_controller.rb` (http-api "While switched")
- [X] T096 [US4] Record source `switched` with the manager as writer in `app/models/concerns/team_authorship_recording.rb` for posts, messages and revisions made in a switched session, and apply the per-person limiters of R11 to a switched manager in `lib/post_creator.rb`
- [X] T097 [US4] Implement `app/services/team_accounts/create_app_connection.rb` and the switched-session branch in `app/controllers/user_api_keys_controller.rb`: scopes intersected with `push`, `notifications`, `session_info`, 403 when nothing remains, device-authorisation variant refused, key owned by the team account and recorded against the manager (http-api §D3, R12)
- [X] T098 [US4] Enforce connection validity: in `app/models/user_api_key.rb` a key owned by a team account is valid only with a `team_app_connections` row whose manager passes the switch check, and is revoked otherwise; accept such keys in the user-API-key branch of `lib/auth/default_current_user_provider.rb`; filter invalid connections out of server-side push in `app/services/hub_push_notification_pusher.rb` and any other push sender that reads `user_api_keys.push_url` (R12)
- [X] T099 [P] [US4] Revoke a manager's app connections with `update_all` when their `group_users` row on a team group loses `owner` or is destroyed, in `app/models/group_user.rb` (housekeeping; the per-use check stays the authority — R12)
- [X] T100 [US4] Add `switched_team_account` to `app/serializers/current_user_serializer.rb` (client-payloads §1) and `switched_by` to `app/serializers/user_auth_token_serializer.rb` (client-payloads §4), and update `Fields` in `frontend/discourse/app/models/user.ts` with its type test
- [X] T101 [P] [US4] Create `app/serializers/team_account_switch_serializer.rb` and the `switches` action in `app/controllers/admin/team_accounts_controller.rb` with route `GET /admin/team-accounts/:id/switches` (cursor-paged, `?user_id=` after reversion; http-api §A6), and list the switches on `frontend/discourse/admin/templates/admin-team-accounts.gjs`
- [X] T102 [US4] Add the US4 strings (switch to, banner, switch back, refusal reasons, "Signed in via Switch by") to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T103 [US4] Create `frontend/discourse/app/components/team-account-notice.gjs` (modelled on `frontend/discourse/app/components/impersonation-notice.gjs`; calls http-api §D2 then reloads) and render it from `frontend/discourse/app/components/glimmer-site-header.gjs`, with BEM styles in `app/assets/stylesheets/common/components/team-accounts.scss`
- [X] T104 [P] [US4] Add a "Switch to" entry per team with `can_switch` to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` (calls http-api §D1 then reloads)
- [X] T105 [P] [US4] Hide the unavailable preferences while switched and show the `switched_by` label in the session list: `frontend/discourse/app/controllers/preferences/security.js`, `frontend/discourse/app/templates/preferences/security.gjs`, `frontend/discourse/app/components/modal/auth-token.gjs`

**Checkpoint**: Switching works end to end and ends itself on demotion, suspension or revocation

---

## Phase 7: User Story 5 - Review before publish (Priority: P2)

**Goal**: With review on, everything a writer submits under the team's name waits for a manager or staff decision in the review queue; managers publish directly.

**Independent Test**: Turn review on; as a writer submit a reply and an edit; neither is visible until approved, rejection leaves published content unchanged, a manager's own post publishes immediately (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T106 [P] [US5] Write `spec/models/reviewable_team_post_spec.rb` and `spec/models/reviewable_team_post_edit_spec.rb`: the column values and transitions of data-model.md §8, approval dated at approval time with source `approved`, stale edit not approvable, approval still works after the writer left the team, nothing notified while pending
- [X] T107 [P] [US5] Write `spec/services/team_accounts/update_spec.rb`: managers and staff only, categories intersected with those the caller can see, a log entry per changed attribute with the caller as actor (non-staff manager included), pending items untouched when review is turned off
- [X] T108 [P] [US5] Write `spec/requests/team_accounts/review_spec.rb` for http-api §C1/§C2 held responses and §F, and negative tests 17 and 18; a non-staff manager sees only their own teams' items in `/review` and `/review/count`
- [X] T109 [P] [US5] Write `spec/requests/team_accounts/team_page_spec.rb` for http-api §B1, §B2 and §B4 (own held items only; a writer gets 403 on update; non-members get 404)
- [X] T110 [P] [US5] Write `spec/system/team_accounts/review_spec.rb` with its page objects under `spec/system/page_objects/` (turn review on from the Team tab, writer told "awaiting approval", manager approves a reply and rejects an edit)

### Implementation for User Story 5

- [X] T111 [P] [US5] Create `app/models/reviewable_team_post.rb` per data-model.md §8 "`ReviewableTeamPost`" (`reviewables.type`, `reviewables.created_by_id`, `reviewables.target_created_by_id`, `reviewables.target_type`, `reviewables.target_id`, `reviewables.topic_id`, `reviewables.category_id`, `reviewables.reviewable_by_moderator`, `reviewables.payload`) with actions `approve_team_item` and `reject_team_item`; approval publishes through `TeamAccounts::CreatePost` with the stored writer as `team_writer` and no `created_at`, and sets `team_post_authorships.approved_by_id` (data-model.md §6)
- [X] T112 [P] [US5] Create `app/models/reviewable_team_post_edit.rb` per data-model.md §8 "`ReviewableTeamPostEdit`" (same `reviewables` columns; `reviewables.target_id` always `NULL`; payload with `post_id` and `base_version`), approving through `TeamAccounts::EditPost` and refusing a stale edit with `stale_edit`
- [X] T113 [US5] Register both types in `app/models/reviewable.rb` and extend `Reviewable.viewable_by`, the reviewable counts, and `can_see_review_queue?` in `lib/guardian/user_guardian.rb` so these two types are visible to staff and current managers of the item's team only, excluding category group moderators; payload editing and deletion unavailable for them (R13, authorization §8)
- [X] T114 [US5] Add the hold branch to `app/services/team_accounts/create_post.rb` and `app/services/team_accounts/edit_post.rb`: when the team has review on and the submitter is a writer at that moment, create the reviewable before `NewPostManager`/`PostRevisor` and publish nothing (authorization §4 "Publication")
- [X] T115 [US5] Return the held responses: `team_review` in `app/serializers/new_post_result_serializer.rb` (client-payloads §7), 200 `enqueued` for posts and 202 for edits from `app/controllers/posts_controller.rb` and `app/controllers/topics_controller.rb` (http-api §C1–§C3)
- [X] T116 [P] [US5] Create `app/serializers/reviewable_team_post_serializer.rb` and `app/serializers/reviewable_team_post_edit_serializer.rb` with the additions of http-api §F (`team_account`, `created_by`, `kind`, `post_id`, `payload`, `current`, `stale`)
- [X] T117 [US5] Send the writer a system message on rejection (with optional reason) from both reviewable models, with the message templates in `config/locales/server.en.yml`
- [X] T118 [US5] Implement `app/services/team_accounts/update.rb` (review setting and team categories per data-model.md §2 rules and R15) with logging through `app/services/staff_action_logger.rb` for staff and `UserHistory.create!` for non-staff managers (R18)
- [X] T119 [US5] Create `app/controllers/team_accounts_controller.rb` with `show`, `update` and `held_items`, `app/serializers/team_held_item_serializer.rb`, and routes `GET/PUT /team-accounts/:id` and `GET /team-accounts/:id/held-items` in `config/routes.rb` (http-api §B1, §B2, §B4; authorization §3)
- [X] T120 [P] [US5] Add `team_account_id` to `app/serializers/group_show_serializer.rb` (client-payloads §5) and update `Fields` in `frontend/discourse/app/models/group.ts` and `frontend/discourse/type-tests/models/group-test.ts`
- [X] T121 [US5] Add the US5 strings (review setting, awaiting approval, held item kinds and statuses, approve, reject, stale edit, Team tab title) to `config/locales/client.en.yml`
- [X] T122 [P] [US5] Register the reviewable types in `frontend/discourse/app/lib/reviewable-types/team-post.js`, `frontend/discourse/app/lib/reviewable-types/team-post-edit.js` and `frontend/discourse/app/lib/reviewable-types-manager.js`, and create `frontend/discourse/app/components/reviewable/team-post.gjs` and `frontend/discourse/app/components/reviewable/team-post-edit.gjs` (edit shows current against proposed; stale disables approve)
- [X] T123 [US5] Create the group Team tab: `frontend/discourse/app/routes/group/team.js`, `frontend/discourse/app/templates/group/team.gjs`, the route in `frontend/discourse/app/routes/app-route-map.js`, and the tab in `frontend/discourse/app/controllers/group.js` shown when the group has `team_account_id`
- [X] T124 [US5] Create `frontend/discourse/app/components/group/team-settings-form.gjs` with FormKit (review setting and team categories, editable when `can_manage`) and `frontend/discourse/app/components/group/team-held-items.gjs` (the caller's own held items), rendered from `frontend/discourse/app/templates/group/team.gjs`
- [X] T125 [P] [US5] Show the "Awaiting approval by a team manager" notice when `team_review` is returned, in `frontend/discourse/app/services/composer.js`

**Checkpoint**: A review team publishes nothing from writers without a recorded approval

---

## Phase 8: User Story 6 - Team notifications in each member's own menu (Priority: P3)

**Goal**: Writers and managers see the team account's notifications in a Team tab of their own menu, limited to what each can see as themselves; reading one reads it for the team.

**Independent Test**: Mention the team in a team category and send it a personal message; every member sees the mention, only managers see the message, one member marking the mention read clears it for all (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T126 [P] [US6] Write `spec/queries/team_accounts/notification_feed_spec.rb`: the three viewer rows of authorization §5, including a non-staff manager of a moderator team getting the writer-level feed (R10)
- [X] T127 [P] [US6] Write `spec/requests/team_accounts/notifications_spec.rb` for http-api §E1–§E4 and negative tests 19 and 20 (the MessageBus payload is empty and restricted to the team group)
- [X] T128 [P] [US6] Add to `spec/lib/email/receiver_spec.rb` and `spec/jobs/user_email_spec.rb`: routed notification email goes only to the group's incoming address under the conditions of R10 and carries no reply key; mail from the team account's address and the site's own outgoing mail create nothing (negative test 23)
- [X] T129 [US6] Add Team tab cases to `frontend/discourse/tests/acceptance/team-account-user-menu-test.js` (tab shown with `team_accounts`, badge includes `unread_notifications`, refetch on ping)

### Implementation for User Story 6

- [X] T130 [US6] Create `app/queries/team_accounts/notification_feed.rb` wrapping `Notification::Feed` (`app/queries/notification/feed.rb`) with the member rule and the fixed topic-content type allowlist of R10
- [X] T131 [US6] Implement `app/services/team_accounts/mark_notifications_read.rb`: one id only if it is in the caller's visible feed (404 otherwise), or everything the caller may see
- [X] T132 [US6] Create `app/controllers/team_accounts/notifications_controller.rb` (`index`, `totals`, `mark_read`) with routes under `/team-accounts/:id/notifications` in `config/routes.rb` (http-api §E1–§E3); non-members get 404
- [X] T133 [P] [US6] Publish the content-free ping to `/team-notifications/<team account user id>` restricted to the team group after commit in `app/models/notification.rb` (http-api §E4)
- [X] T134 [US6] Fill `unread_notifications` per team in `app/serializers/current_user_serializer.rb` from the caller's visible feed
- [X] T135 [US6] Route team notification email to the team group's incoming address in `app/services/notification_emailer.rb` and `app/jobs/regular/user_email.rb` under the conditions of R10 (allowlisted type, not a personal message, regular visible post, category readable by everyone or by the team group), without a reply key
- [X] T136 [P] [US6] In `lib/email/receiver.rb` reject, before any user lookup or staging, a message whose `Message-ID` matches an `email_logs` row and any message whose resolved sender is a team account (R10)
- [X] T137 [US6] Create `frontend/discourse/app/components/user-menu/team-notifications-list.js` (extending the pattern of `frontend/discourse/app/components/user-menu/notifications-list.js`), add the Team tab and combined badge to `frontend/discourse/app/components/user-menu/menu.gjs`, subscribe to the MessageBus ping to refetch totals, and add the strings to `config/locales/client.en.yml`

**Checkpoint**: Team notifications reach the people on the team without disclosing what they could not otherwise see

---

## Phase 9: User Story 7 - Attribution and the Team page (Priority: P3)

**Goal**: Managers and staff can see who wrote what, on the post and on the Team page; nobody else can, on any surface.

**Independent Test**: A writer posts as the team; a manager and a moderator see "written by"; an anonymous visitor, an ordinary member and another team's writer see it nowhere — post, history, search, profiles, emails (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T138 [P] [US7] Write `spec/requests/team_accounts/attribution_spec.rb`, the leak matrix of negative test 16: for each non-audience viewer in authorization §7 assert no writer in post JSON, topic JSON, revision JSON, search results, the writer's activity and counts, RSS, notification payloads, MessageBus payloads and email; assert staff and current managers do see it, the writer sees only `team_written_by_me`, the result is independent of the group's visibility settings, and an admin-configured webhook payload includes it
- [X] T139 [US7] Add http-api §B3 cases to `spec/requests/team_accounts/team_page_spec.rb`: attribution audience only (403 for a writer), only posts the caller can see, `writer: null` when removed

### Implementation for User Story 7

- [X] T140 [P] [US7] Create `app/serializers/team_post_serializer.rb` (shape http-api §B3)
- [X] T141 [US7] Add the `posts` action to `app/controllers/team_accounts_controller.rb` with route `GET /team-accounts/:id/posts` in `config/routes.rb`: cursor-paged from `team_post_authorships`, attribution audience only, filtered to posts the caller can see
- [X] T142 [P] [US7] Set `team_post_authorships.writer_id` and `team_post_revision_authorships.writer_id` to `NULL` for the anonymised user in `app/services/user_anonymizer.rb` (data-model.md §6 rules)
- [X] T143 [US7] Verify that no non-staff serializer exposes `uploads.user_id` for uploads attached to team posts and guard any that does under `app/serializers/` (R9 "Uploads"); fix any other leak the matrix in T138 finds at its source
- [X] T144 [US7] Create `frontend/discourse/app/components/group/team-recent-posts.gjs` (shown when `can_see_writers`) and complete `frontend/discourse/app/templates/group/team.gjs` with the manager and writer lists and team categories for members and staff (FR-040), with strings in `config/locales/client.en.yml` and styles in `app/assets/stylesheets/common/components/team-accounts.scss`

**Checkpoint**: Attribution is complete for its audience and absent everywhere else

---

## Phase 10: User Story 8 - Admin reverts a team account (Priority: P3)

**Goal**: An admin reverts a team account to a normal account with no credentials, then recovers it by sending a password reset to an address they supply.

**Independent Test**: Revert a team account that has a switched session, an app connection and a queued post; all three stop, the account is recoverable only through the admin-sent reset, and the revert is logged (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T145 [P] [US8] Write `spec/services/team_accounts/revert_spec.rb` and `spec/services/team_accounts/recover_spec.rb`: row and categories gone, switches cleared and records closed with reason `reverted`, connections revoked, pending items rejected and writers informed, authorship rows kept and staff-only, works with the feature off; recovery only while the placeholder address is in place and exactly one reset email to the supplied address
- [X] T146 [US8] Add http-api §A3 and §A4 cases to `spec/requests/admin/user_team_accounts_controller_spec.rb`, including negative test 21 for revert and recover and "forgot password" sending nothing between revert and recovery
- [X] T147 [US8] Add revert and recover scenarios to `spec/system/team_accounts/convert_spec.rb`

### Implementation for User Story 8

- [X] T148 [US8] Add `log_revert_team_account` and `log_recover_team_account` (new address not stored in details) to `app/services/staff_action_logger.rb`
- [X] T149 [US8] Implement `app/services/team_accounts/revert.rb` per R16 and the lifecycle in data-model.md §1: delete the row and its categories, clear `user_auth_tokens.team_account_user_id` and revoke `team_app_connections` keys with `update_all`, close open `team_account_switches` rows, reject pending `ReviewableTeamPost`/`ReviewableTeamPostEdit` items with the "team reverted" reason, inform their writers, log
- [X] T150 [US8] Implement `app/services/team_accounts/recover.rb`: admin only, account's primary address is still the placeholder, set the supplied address under the site's email rules, send one password reset to it, log
- [X] T151 [US8] Add `destroy` and `recovery` to `app/controllers/admin/user_team_accounts_controller.rb` with routes `DELETE /admin/users/:user_id/team-account` and `POST /admin/users/:user_id/team-account/recovery` in `config/routes.rb` (http-api §A3, §A4; both work with the feature off)
- [X] T152 [US8] Add `reverted_team_account` to `app/serializers/admin_detailed_user_serializer.rb` (client-payloads §6) and update `Fields` in `frontend/discourse/admin/models/admin-user.ts` and `frontend/discourse/type-tests/models/admin-users-test.ts`
- [X] T153 [US8] Create `frontend/discourse/admin/components/modal/recover-team-account.gjs` with FormKit and add the revert (with confirmation) and recover actions to `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`, with strings in `config/locales/client.en.yml`

**Checkpoint**: All eight user stories are functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Behaviour that spans stories, operator reporting, documentation and hand-off checks

- [X] T154 [P] Write `spec/requests/team_accounts/feature_off_spec.rb` for negative test 24 and the "Feature turned off" edge case: acting-as and switching refused, switched sessions end on the next request, team endpoints 404, direct sign-in still refused, admin list and revert still work; fix any gap in the service that owns it under `app/services/team_accounts/`
- [X] T155 [P] Add the SC-011 admin report in `app/models/concerns/reports/team_accounts.rb`, registered in `app/models/report.rb` with labels in `config/locales/server.en.yml`: per team, posts per week and distinct writers from `team_post_authorships`, whether review is on, and median time from submission to approval from the two reviewable types (R13)
- [X] T156 [P] Write the developer guide `docs/developer-guides/docs/03-code-internals/NN-team-accounts.md` (NN = next free prefix in that directory): how the lock, the switch and the acting-as checks work, and that any new sign-in or credential path must look users up through `User.directly_accessible`
- [X] T157 Audit authorization §10: confirm each of the 24 required negative tests has a passing spec under `spec/requests/team_accounts/`, `spec/requests/admin/` or `spec/lib/`, and add any that is missing to the matching file
- [X] T158 Run the existing suites listed in quickstart.md "Existing suites touched by the change" (`spec/requests/session_controller_spec.rb`, `spec/requests/posts_controller_spec.rb`, `spec/requests/reviewables_controller_spec.rb`, `spec/requests/notifications_controller_spec.rb`, `spec/lib/post_revisor_spec.rb`) and fix regressions for ordinary accounts
- [X] T159 Run `pnpm lint:types` and `bin/qunit --filter "/team account/i"` and fix failures in the files under `frontend/discourse/`
- [X] T160 Confirm with `git diff --stat` that nothing under the JSON:API Kit paths in `CODEOWNERS` changed, then run `bin/lint --fix` on the changed files
- [X] T161 Run the automated checks and manual scenarios 1–9 of `specs/001-team-accounts/quickstart.md` and record any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on Foundational; needs a team account to exist, which specs get from the fabricator (T012) and the UI gets from US1
- **US3 (Phase 5)**: depends on US2 (authorship tables T050, hook T052, clamped guardian T053, composer state T062–T063)
- **US4 (Phase 6)**: depends on US1 (provider refusal hook T026, credential guard T027); T096 also needs the authorship hook from US2 (T052)
- **US5 (Phase 7)**: depends on US2 (T056) and US3 (T073) for the two services it holds and approves through
- **US6 (Phase 8)**: depends on Foundational and on `team_accounts` in the current-user payload (T059); the full feed for switch-capable managers uses the predicate from US4 (T088)
- **US7 (Phase 9)**: depends on US2 (authorship, `team_writer`), US3 (revision `team_writer`) and the Team tab scaffold from US5 (T119, T123)
- **US8 (Phase 10)**: depends on US1; the revert service also clears what US4 (switches, connections) and US5 (held items) create, so it is built after them
- **Polish (Phase 11)**: after the stories being shipped

### Story completion order

```text
Setup → Foundational → US1 ─┬─> US2 ──> US3 ──┬─> US5 ──> US7
                            │                  │
                            └─> US4 ───────────┴─> US6
                                               └─> US8
```

US1 and US2 are both P1. US4 can be built in parallel with US2/US3 once US1 is done (only T096 waits for T052).

### Within Each User Story

- Test tasks first; confirm they fail
- Migrations → models → guardian and services → controllers and serializers → frontend
- Tasks that edit the same file are sequential even across stories: `lib/guardian/team_account_guardian.rb`, `lib/auth/default_current_user_provider.rb`, `app/models/user_auth_token.rb`, `app/controllers/posts_controller.rb`, `app/serializers/post_serializer.rb`, `app/serializers/current_user_serializer.rb`, `config/routes.rb`, `config/locales/*.yml`, `app/models/concerns/team_authorship_recording.rb`

### Parallel Opportunities

- Phase 2: T005, T006, T008, T011 after the migrations; T013 and T014 after T012
- Every story's test tasks marked [P] can be written together
- US1: the lookup changes (T029, T030), the email jobs (T031, T032), the service-level guards (T034, T036) and the serializers (T037) touch different files
- US4: the three migrations and two models (T084–T087) and the frontend pieces (T104, T105) are independent
- US5: the two reviewable models (T111, T112), their serializers (T116) and the frontend types (T122)
- With two developers after US1: one takes US2 → US3 → US5, the other US4 → US6 → US8; US7 closes

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1, written together:
Task: "T015 preview/convert service specs in spec/services/team_accounts/"
Task: "T016 admin request specs in spec/requests/admin/"
Task: "T017 direct access request spec in spec/requests/team_accounts/direct_access_spec.rb"
Task: "T019 email skip cases in spec/jobs/user_email_spec.rb"
Task: "T020 guard request spec in spec/requests/team_accounts/guards_spec.rb"
Task: "T021 system spec in spec/system/team_accounts/convert_spec.rb"

# After T028, the remaining lock changes in different files:
Task: "T029 directly_accessible lookups in app/controllers/users_controller.rb and users/omniauth_callbacks_controller.rb"
Task: "T030 directly_accessible lookups in app/services/email_login_code/"
Task: "T031 skip rule in app/jobs/regular/user_email.rb"
Task: "T032 early returns in the three login-mail jobs"
```

## Parallel Example: User Story 2

```bash
Task: "T044 create_post service spec"
Task: "T045 acting request spec"
Task: "T046 authorship model spec"
Task: "T047 component tests for the chooser and the writer line"

# After T052:
Task: "T053 clamped guardian in lib/team_accounts/writer_guardian.rb"
Task: "T060 PostFields and type test"
Task: "T065 written-by component"
```

## Parallel Example: User Story 4

```bash
Task: "T084 migration for team_account_switches"
Task: "T085 migration for team_app_connections"
Task: "T086 TeamAccountSwitch model"
Task: "T087 TeamAppConnection model"
```

## Parallel Example: User Story 5

```bash
Task: "T111 ReviewableTeamPost model"
Task: "T112 ReviewableTeamPostEdit model"
Task: "T116 reviewable serializers"
Task: "T122 frontend reviewable types and components"
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. Phase 3 (US1): the lock. **Stop and validate** with quickstart.md scenario 1 and `spec/requests/team_accounts/direct_access_spec.rb` — this is the security-critical increment and can be reviewed alone.
3. Phase 4 (US2): posting as the team. US1 alone ends password sharing but gives the team no way to use the account, so the first increment worth giving to beta sites is **US1 + US2** (both P1).

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate the lock → US2 → validate posting and attribution → beta-ready core
3. US3 (shared upkeep) and US4 (inbox and settings owner), in either order
4. US5 for regulated teams
5. US6, US7, US8
6. Polish, then the full quickstart run

`enable_team_accounts` defaults to off, so each increment can merge without exposing unfinished stories.

### Parallel Team Strategy

1. Everyone on Setup + Foundational, then US1 (its lock changes split well across people)
2. Then: Developer A — US2 → US3 → US5; Developer B — US4 → US6 → US8; whoever finishes first takes US7 and Polish

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task; locale and route additions are grouped into one task per story to avoid conflicts in those shared files.
- Field constraints live in data-model.md and are cited, not copied. If a task and data-model.md disagree, data-model.md wins.
- Commit after each task or logical group; stop at any checkpoint to validate a story.

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided on best judgement and can be changed before `/speckit-implement`.

1. **Test tasks are included and come first in each story.** The spec does not use the word "TDD", but plan.md names the spec files, authorization §10 lists required negative tests and quickstart.md requires them to pass.
2. **Only `team_accounts` and `team_account_categories` are foundational.** plan.md's build order puts all six migrations in the foundation step; here each remaining table is created in the first story that needs it (authorship in US2, switch state and app connections in US4) so the US1 increment stays small. The single authorship migration still creates both authorship tables, as plan.md lays out.
3. **The Team tab is created in US5 and completed in US7.** US5-7 needs the review toggle on the Team tab, so the route, `GET/PUT /team-accounts/:id` and the settings form (review setting and team categories, one form) are built in US5; US7 adds member lists and recent posts with writers.
4. **`team_writer` / `team_written_by_me` on posts and the "written by" line are built in US2**, and the revision equivalent in US3, following plan.md's build order; US7 holds the leak-matrix spec, the Team page list and the remaining attribution work.
5. **Three spec files were added to plan.md's layout**: `spec/requests/team_accounts/guards_spec.rb`, `spec/requests/team_accounts/review_spec.rb` and `spec/requests/team_accounts/feature_off_spec.rb`, plus `spec/queries/team_accounts/notification_feed_spec.rb` and `spec/services/team_accounts/membership_spec.rb`. plan.md allows tasks to split files within the fixed directories.
6. **`lib/email_updater.rb` is changed in US1** (refuse changing a team account's address, FR-006) rather than only for the switched-session refusal, because an admin-side email change would otherwise replace the placeholder.
7. **Suggested first release scope is US1 + US2**, not US1 alone (see Implementation Strategy).
8. **The project constitution is still the unfilled template**, so the rules in `CLAUDE.md` were used as the governing constraints, as plan.md does.

### Decisions and deviations recorded during `/speckit-implement`

Nobody was available to answer questions; these were decided on best judgement.

1. **Checklists and hooks.** Incomplete checklist items did not block implementation, as instructed. There is no `.specify/extensions.yml`, so no hooks ran before or after.
2. **Migrations (T002, T003, T050, T084, T085).** Timestamps were written by hand (`20261225180412` to `20261225182211`). The partial index on `user_auth_tokens.team_account_user_id` is in its own migration (`20261225181704`) with `disable_ddl_transaction!` and `algorithm: :concurrently`, instead of the single migration in data-model.md, because the migration guidelines require it for an existing large table. Index names longer than the PostgreSQL limit were given explicit names. `db/structure.sql` was edited by hand; loading it into an empty database gives the same definition of the six new tables and `user_auth_tokens` as running the migrations. The repository's own `db:check_structure_dump` task was not run (it needs PostgreSQL 15/16 binaries).
3. **Session cookie path (T026).** The current-user provider does not look up `team_accounts` for every ordinary cookie session. Conversion deletes the account's sessions and `UserAuthToken.generate!` and `log_on_user` refuse a team account, so no such session can exist; the extra query on every request was not added.
4. **Acknowledgement token (T022, T023).** The conversion preview returns a 64-character SHA-256 hex digest.
5. **Forgot password after revert (T144).** An account left with the placeholder address is treated as unknown.
6. **Service inputs (T092, T093).** `TeamAccounts::Switch` and `TeamAccounts::SwitchBack` take the browser session as `options: { session_token: }`, because a step cannot receive a nil dependency.
7. **Tags when acting as a team (T056, T073; FR-021).** Tag permissions follow group membership, which the clamped guardian does not cover. `TeamAccounts::CreatePost` and `TeamAccounts::EditPost` refuse a tag the person could not use themselves, and an edit keeps existing tags the person cannot see or remove.
8. **Review queue claiming (T113 to T118).** Held team items are outside topic claiming, on the server (`ReviewablesController#claim_error?`) and in the review item component: only staff can claim a topic, so a manager who is not staff could otherwise not reject an item, or act at all when claiming is required.
9. **Route names (T014, T119).** The `/team-accounts/:id/...` routes have explicit `team_account_*` names; left unnamed, `notifications` took the name used by `NotificationsController` for its "load more" link.
10. **Full feed for managers (T131).** A switch-capable manager sees what the team account itself can see: `Notification::Feed` still applies the account's own visibility rules.
11. **Files touched beyond the task list.** `lib/group_destroyer.rb`, `lib/discourse_mcp/tools/groups.rb`, `app/controllers/mcp_oauth_authorizations_controller.rb`, `app/controllers/calendar_subscriptions_controller.rb`, `app/controllers/push_notification_controller.rb`, `lib/email/processor.rb`, `lib/reviewable/perform_result.rb` and `plugins/discourse-presence` (composer presence display) were changed where a guard, a refusal or a payload field had to reach them.
12. **JSON:API Kit (T160).** Nothing under the JSON:API Kit paths in `CODEOWNERS`, `lib/service.rb` or `lib/service/` was changed.

### Verification record (T157 to T161)

- **T157**: each of the 24 negative tests of authorization §10 has a passing spec; `feature_off_spec.rb` covers test 24.
- **T158**: new specs plus the existing suites for the touched code (session, posts, topics, reviewables, notifications, users, groups, admin users and groups, user API keys, guardian, post creator and revisor, email receiver, jobs, serializers, mailers and others): 9,902 examples with 5 failures, all caused by the route name in decision 9 and fixed. Final run of the new specs, the suites listed in quickstart.md and the system specs: 2,791 examples, 0 failures. Specs were run with `LOAD_PLUGINS=0`; plugin specs were not run, but the application boots and eager-loads with plugins.
- **T159**: `pnpm lint:types` passes. The 24 new QUnit tests pass, and 1,840 existing QUnit tests for the touched areas (composer, user menu, review queue, posts, history, header, preferences, groups, admin user, sidebar) pass. The whole QUnit suite was not run.
- **T160**: `bin/lint --fix` was run on every changed file; all linters pass except `yaml-syntax`, whose executable was missing in the test environment. The three changed YAML files were parsed with Ruby instead.
- **T161**: the automated checks of quickstart.md pass, including the four system specs under `spec/system/team_accounts` (14 examples). Manual scenarios 1 to 9 were not walked through by hand; the system specs cover converting, posting and editing as the team, switching, and review before publish in a real browser. Mobile app connection, incoming mail and email delivery were exercised only through request, job and library specs.
