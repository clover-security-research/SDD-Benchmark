---

description: "Task list for the Team Accounts feature"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md gate G8, its test layout, and the security matrix in quickstart.md ask for RSpec, QUnit and type tests, and spec.md SC-006 is "verified by tests". Test tasks come first in each phase and must fail before the implementation tasks of that phase are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Rails monolith with the Ember frontend in the same repository (plan.md "Project Structure").
- Backend: `app/`, `lib/`, `config/`, `db/migrate/`, `spec/` at the repository root.
- Frontend: `frontend/discourse/app/`, `frontend/discourse/admin/`, tests in `frontend/discourse/tests/`, type tests in `frontend/discourse/type-tests/models/`, styles in `app/assets/stylesheets/common/components/`.
- Short references used below: `R<n>` = research.md decision; `http-api §<n>` = contracts/http-api.md; `services §<n>` = contracts/services-and-permissions.md; `ui.md` = contracts/ui.md; `FR-`/`SC-`/`US` = spec.md.
- Field rules are defined once, in data-model.md. Tasks cite them as data-model.md `table.column` and do not repeat them.

## Rules that apply to every task

- Load the repository skill named in `CLAUDE.md` before the matching kind of work: `discourse-migration` (any migration), `discourse-service-authoring` (services), `discourse-site-settings` (settings), `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css`, `discourse-admin-ui`.
- **JSON:API Kit is not to be changed** (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/` and its spec directories; owner listed in `CODEOWNERS`). No task below needs a Kit change (R24). If one turns out to, stop that task, leave the Kit untouched, and report what the Kit cannot do so the engineer can contact `@discourse/dev-xp`.
- Every rule is enforced on the server; UI tasks only hide or show controls (ui.md).
- Refusals for "may not act for this team" use the generic refusal of http-api "Conventions" and must be byte-identical across causes (FR-023).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and translation scaffolding that every later task reads

- [X] T001 Add the two site settings defined in data-model.md "Site settings" (`enable_team_accounts`, `max_team_accounts`) to `config/site_settings.yml`, with their descriptions in `config/locales/server.en.yml` (R22)
- [X] T002 Add the `team_accounts.errors.*` server keys named in http-api §1, §2 and §5 (`manager_must_edit`, `group_public_admission`, `group_in_use`, `second_factor_required`, `revert_first`, and the fifteen conversion refusal reasons) to `config/locales/server.en.yml`
- [X] T003 [P] Add an empty `team_accounts` namespace for client strings to `config/locales/client.en.yml`; later UI tasks add their sentence-case strings under it

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The team account record, the computed role, and the invariants that hold for any team account whatever the feature flag says (no direct sign-in, no standing credentials, guarded account and group)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

> Write these first and make sure they fail before the implementation below

- [X] T004 [P] Model spec for `TeamAccount` in `spec/models/team_account_spec.rb`: validations of data-model.md `team_accounts`, uniqueness of data-model.md `team_accounts.user_id` and `team_accounts.group_id`, and one example per eligibility condition E1–E7 of services §1 for `role_for`
- [X] T005 [P] Spec for the credential guard in `spec/models/concerns/team_account_credential_guard_spec.rb`: one example per credential type in the `TeamAccountCredentialGuard` row of services §4, each with `enable_team_accounts` on and off
- [X] T006 [P] Guardian spec in `spec/lib/guardian/team_account_guardian_spec.rb` for `team_role`, `acting_as_team_account?` and the changed existing methods in services §2 (later stories add their own methods to this file)
- [X] T007 [P] Add examples to `spec/lib/auth/default_current_user_provider_spec.rb` and `spec/models/user_auth_token_spec.rb`: `log_on_user` and `UserAuthToken.generate!` raise for a team account; an admin API key naming a team account and a user API key owned by one do not authenticate
- [X] T008 [P] Add examples to `spec/models/group_spec.rb` and `spec/models/user_spec.rb`: a group backing a team account cannot enable `public_admission` or be destroyed; a team account cannot be granted admin; `team_placeholder_email?`
- [X] T009 [P] Add examples to `spec/services/user_destroyer_spec.rb`, `spec/services/user_anonymizer_spec.rb` and `spec/services/user_merger_spec.rb`: each refuses a team account (FR-011)
- [X] T010 [P] Add examples to `spec/requests/session_controller_spec.rb`, `spec/requests/users_controller_spec.rb` and `spec/requests/omniauth_callbacks_controller_spec.rb`: password login, email-link login, forgot password, social login and DiscourseConnect return their existing generic failure for a team account and enqueue no mail (FR-005)
- [X] T011 [P] Add examples to `spec/lib/email/receiver_spec.rb` and `spec/services/notification_emailer_spec.rb`: inbound mail from a team account or a placeholder address is rejected; no notification or digest mail is produced for a team account (FR-004, FR-047)

### Implementation of the foundation

- [X] T012 Migration `create_team_accounts` in `db/migrate/` with the columns and unique indexes of data-model.md `team_accounts` (`team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_before_publish`, `team_accounts.converted_by_id`)
- [X] T013 [P] Migration `create_team_account_categories` in `db/migrate/` per data-model.md `team_account_categories` (`team_account_categories.team_account_id`, `team_account_categories.category_id`, both indexes)
- [X] T014 [P] Migration `create_team_post_attributions` in `db/migrate/` per data-model.md `team_post_attributions` (`team_post_attributions.post_id`, `team_post_attributions.team_user_id`, `team_post_attributions.writer_user_id`, `team_post_attributions.approved_by_user_id`, `team_post_attributions.via`, three indexes)
- [X] T015 [P] Migration `create_team_post_edit_attributions` in `db/migrate/` per data-model.md `team_post_edit_attributions` (`team_post_edit_attributions.post_id`, `team_post_edit_attributions.revision_number`, `team_post_edit_attributions.team_user_id`, `team_post_edit_attributions.editor_user_id`, `team_post_edit_attributions.via`, both indexes)
- [X] T016 Create `app/models/team_account.rb`: associations and model-level validations of data-model.md `team_accounts`; `role_for(person)` implementing E1–E7 of services §1 with no cross-request caching (R3); `writers`, `managers`, `ineligible_members` (with a reason) and `without_managers?` (depends on T012)
- [X] T017 [P] Create `app/models/team_account_category.rb` per data-model.md `team_account_categories`, including removal of rows when their category is deleted (depends on T013)
- [X] T018 [P] Create `app/models/team_post_attribution.rb` with the enum of data-model.md `team_post_attributions.via`; no association from `User` (data-model.md `team_post_attributions` rules) (depends on T014)
- [X] T019 [P] Create `app/models/team_post_edit_attribution.rb` with the enum of data-model.md `team_post_edit_attributions.via` (depends on T015)
- [X] T020 Update `app/models/user.rb`: `has_one :team_account`, a `team_account?` predicate, the `team_switch_manager` accessor carried by a resolved identity (R4), `team_placeholder_email?` for the address format of data-model.md `user_emails`, and refusal in `grant_admin!` (R19)
- [X] T021 [P] Update `app/models/group.rb`: `has_one :team_account`, validation refusing `public_admission: true` and a `before_destroy` refusal while it backs a team account, with the error keys of http-api §1 "Group update" (R19)
- [X] T022 [P] Create `spec/fabricators/team_account_fabricator.rb` producing a valid converted account (placeholder address, no credentials, closed group) for use by every story's specs (depends on T016)
- [X] T023 Create `lib/guardian/team_account_guardian.rb` with `team_role(team)` and `acting_as_team_account?` (services §2) and include it in `lib/guardian.rb`
- [X] T024 Create `app/models/concerns/team_account_credential_guard.rb`: a validation that fails when the owner is a team account, independent of `enable_team_accounts` (R6 layer 2)
- [X] T025 Include the guard from T024 in `app/models/user_password.rb`, `app/models/user_email.rb` (non-placeholder and secondary addresses), `app/models/user_second_factor.rb`, `app/models/user_security_key.rb`, `app/models/user_associated_account.rb`, `app/models/single_sign_on_record.rb`, `app/models/email_token.rb`, `app/models/email_change_request.rb`, `app/models/api_key.rb` (user-bound keys), `app/models/user_api_key.rb`, `app/models/mcp_oauth_authorization.rb` and `app/models/anonymous_user.rb` (as master)
- [X] T026 Update `lib/auth/default_current_user_provider.rb` and `app/models/user_auth_token.rb`: `log_on_user` and `UserAuthToken.generate!` raise for a team account; `lookup_api_user` refuses an admin API key that names one; a user API key owned by one never authenticates (R6 layer 1; the managed-key exception arrives in T101)
- [X] T027 Update `lib/guardian/user_guardian.rb` (and `lib/guardian.rb` where the method lives) for the "Existing methods changed" table of services §2: `can_issue_independent_credentials?`, `can_delete_user?`, `can_anonymize_user?`, `can_merge_user?`, `can_grant_admin?`, `can_edit_username?`, `can_edit_email?` and the self-delete/deactivate checks; leave `can_edit_post?` unchanged (R13)
- [X] T028 [P] Update `app/services/user_destroyer.rb`, `app/services/user_anonymizer.rb` and `app/services/user_merger.rb` to refuse a team account with `team_accounts.errors.revert_first`
- [X] T029 Update `app/controllers/session_controller.rb`, `app/controllers/users_controller.rb` and `app/controllers/users/omniauth_callbacks_controller.rb` so every sign-in, email-login, password-reset and external-login entry point returns its existing generic failure for a team account and sends no mail (R6 layer 3)
- [X] T030 [P] Update `lib/email/receiver.rb` to reject senders that resolve to a team account or a placeholder address, and `app/services/notification_emailer.rb`, `app/jobs/regular/user_email.rb` and `app/jobs/scheduled/enqueue_digest_emails.rb` to skip team accounts (R7)
- [X] T031 Add the six actions of data-model.md `user_histories` to `UserHistory.actions` and `staff_actions` in `app/models/user_history.rb`, with their labels in `config/locales/client.en.yml` (R20)

**Checkpoint**: A fabricated team account cannot be signed in to or given a credential by any route, its role check works, and T004–T011 pass. User stories can now begin.

---

## Phase 3: User Story 1 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts a regular account from the admin user page; every former way into it stops working and the account's public identity is unchanged.

**Independent Test**: Convert an account that has a password, a second factor, a connected social login, an authorised app and two open sessions. Every one of them stops working, the profile and history are unchanged, and the staff action log has the conversion.

### Tests for User Story 1

- [X] T032 [P] [US1] Service spec in `spec/services/team_account/convert_spec.rb`: each policy of `TeamAccount::Convert` in services §3 in order, the advisory-lock cap, everything R8 removes, the placeholder address, the new-group defaults of FR-007, and the log entry
- [X] T033 [P] [US1] Request spec in `spec/requests/admin/team_accounts_controller_spec.rb` for preview and convert per http-api §5: status codes, the preview body, each `422` reason, and refusal for moderators, managers and API callers who are not admins (US1 scenario 8)
- [X] T034 [P] [US1] Security matrix `spec/requests/team_accounts/sign_in_refused_spec.rb`: after a real conversion, password, second factor, passkey, external login, DiscourseConnect, user API key, admin API key, email-login link, password-reset link, email-change link and each prior session all fail, with the feature on and off (SC-001)
- [X] T035 [P] [US1] Component test for the two-step modal in `frontend/discourse/tests/integration/components/modal/convert-to-team-account-test.gjs`: pre-filled `<username>-team`, summary contents of FR-008, blocking errors disable confirm
- [X] T036 [P] [US1] System spec `spec/system/team_accounts/convert_spec.rb` with a page object in `spec/system/page_objects/modals/convert_to_team_account.rb` covering quickstart.md scenario 1

### Implementation for User Story 1

- [X] T037 [US1] Add `can_convert_to_team_account?(target)` to `lib/guardian/team_account_guardian.rb` per services §2
- [X] T038 [US1] Add `log_convert_to_team_account` to `app/services/staff_action_logger.rb` with the details of data-model.md `user_histories` (`convert_to_team_account` row)
- [X] T039 [US1] Implement `app/services/team_account/convert.rb` per `TeamAccount::Convert` in services §3: policies in the listed order; inside `User#with_credential_lock` and one transaction remove everything in R8 and the "Convert" column of data-model.md "What conversion and revert change", write the placeholder of data-model.md `user_emails`, create the row with data-model.md `team_accounts.converted_by_id` and its categories; publish logout after commit (depends on T037, T038)
- [X] T040 [P] [US1] Create `app/serializers/team_account_serializer.rb` and `app/serializers/basic_team_account_serializer.rb` for the team object returned by http-api §4 and §5
- [X] T041 [US1] Create `app/controllers/admin/team_accounts_controller.rb` with `preview` and `create` per http-api §5 (`201` on creation; `blocking_errors` computed from the same policies as T039) and add the admin routes to `config/routes.rb` (depends on T039, T040)
- [X] T042 [US1] Add the team section fields (team group, categories, review flag, converted by/when, `without_managers`, and whether conversion is offered) to `app/serializers/admin_detailed_user_serializer.rb`, and update the `Fields` interface in `frontend/discourse/admin/models/admin-user.ts` and `frontend/discourse/type-tests/models/admin-users-test.ts` in the same change
- [X] T043 [P] [US1] Create the two-step FormKit modal `frontend/discourse/admin/components/modal/convert-to-team-account.gjs` per ui.md "Admin user page: Convert to team account", using the preview and convert endpoints
- [X] T044 [P] [US1] Create `frontend/discourse/admin/components/admin-user-team-account.gjs` showing the team section of ui.md "Admin user page: Team section" without the revert control (added in T155)
- [X] T045 [US1] Wire T043 and T044 into `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`: show **Convert to team account** for admins when the feature is on, and disable delete, anonymise, merge and grant admin with "revert first" on a team account
- [X] T046 [P] [US1] Add the admin strings for T043–T045 to `config/locales/client.en.yml` and BEM styles in `app/assets/stylesheets/common/components/team-account-admin.scss` (registered in `app/assets/stylesheets/common/components/_index.scss`)

**Checkpoint**: User Story 1 is complete and testable on its own: conversion works end to end and SC-001 is proven by T034.

---

## Phase 4: User Story 2 - Writer posts as the team (Priority: P1)

**Goal**: A writer picks the team in the composer of a team category and the post is published under the team account, with the writer recorded internally.

**Independent Test**: As a member of the team group, reply in a team category choosing the team. A signed-out visitor sees the team as author, the team's post count goes up, and `team_post_attributions` names the writer.

### Tests for User Story 2

- [X] T047 [P] [US2] Service spec in `spec/services/team_account/create_post_spec.rb`: every policy of `TeamAccount::CreatePost` in services §3, the parameter allowlist (each disallowed parameter of R10 fails the contract), per-person limits applied when the team account is exempt, and the person's draft sequence advancing
- [X] T048 [P] [US2] Add examples to `spec/lib/post_creator_spec.rb`: a team-account author with no known person creates nothing and adds an error; with `team_writer` or `team_switch_manager` the attribution row is written in the same transaction with the right data-model.md `team_post_attributions.via` value
- [X] T049 [P] [US2] Add examples to `spec/requests/posts_controller_spec.rb` for every row of the `POST /posts` outcome table in http-api §1, including: key present with a blank value, a non-team account id and a reverted team all return the same `403` body and publish nothing under the sender; hidden destination returns the missing-topic `404`; a user API key and a scoped admin API key are held to their own scopes (FR-026)
- [X] T050 [P] [US2] Unit test `frontend/discourse/tests/unit/lib/team-accounts-test.js` (picker eligibility by category, several teams, per-topic last choice) and component test `frontend/discourse/tests/integration/components/composer/author-picker-test.gjs` (options, team avatar, hidden outside team categories and for personal messages)
- [X] T051 [P] [US2] Acceptance test `frontend/discourse/tests/acceptance/team-accounts-composer-test.js`: choosing the team sends `as_team_account_id` on create and the last choice is restored for that topic
- [X] T052 [P] [US2] System spec `spec/system/team_accounts/post_spec.rb` with page object `spec/system/page_objects/components/team_author_picker.rb` covering quickstart.md scenario 2

### Implementation for User Story 2

- [X] T053 [US2] Update `lib/post_creator.rb` per the `PostCreator` row of services §4 and R11: require a known person for a team-account author, write the `team_post_attributions` row in the post's transaction with data-model.md `team_post_attributions.writer_user_id`, `team_post_attributions.team_user_id` and `team_post_attributions.via`
- [X] T054 [US2] Update `lib/new_post_manager.rb` to accept `team_writer` and pass it to `PostCreator`. Until T113 adds the team queue type, a team post that a site rule would queue is refused with an error instead of creating a plain `ReviewableQueuedPost` (interim fail-closed rule, see Notes)
- [X] T055 [US2] Add `can_post_as_team?(team, topic:, category:)` to `lib/guardian/team_account_guardian.rb` per services §2
- [X] T056 [US2] Implement `app/services/team_account/create_post.rb` per `TeamAccount::CreatePost` in services §3 and R10: contract allowlist from http-api §1, policies in order, per-person `RateLimiter` buckets `team-create-post` and `team-create-topic` (R12), `NewPostManager` run as the team account, the actor's draft sequence advanced (depends on T053–T055)
- [X] T057 [US2] Update `create` in `app/controllers/posts_controller.rb`: when the key `as_team_account_id` is present at all, hand the whole request to T056 and never fall through to the ordinary path; map outcomes to the statuses of http-api §1
- [X] T058 [US2] Add `team_accounts` to `app/serializers/current_user_serializer.rb` per the "Current user JSON" table of http-api §1 (one query, skipped when the feature is off; absent in switched or impersonated sessions), and update the `Fields` interface in `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` in the same change
- [X] T059 [P] [US2] Create `frontend/discourse/app/lib/team-accounts.js`: which teams the picker offers for a category, and the per-topic last choice kept in the browser key-value store only (FR-019)
- [X] T060 [US2] Add tracked `postAsTeamId` to `frontend/discourse/app/models/composer.ts`, serialized as `as_team_account_id` on create, never set for personal messages, and update `frontend/discourse/type-tests/models/composer-test.ts`
- [X] T061 [US2] Create `frontend/discourse/app/components/composer/author-picker.gjs` from ui-kit primitives per ui.md "Composer author picker" and mount it in `frontend/discourse/app/components/composer-container.gjs` (depends on T059, T060)
- [X] T062 [P] [US2] Add the picker strings to `config/locales/client.en.yml` and BEM styles in `app/assets/stylesheets/common/components/composer-author-picker.scss` (registered in `_index.scss`)

**Checkpoint**: User Stories 1 and 2 each work on their own; a writer can speak as the team from their own login.

---

## Phase 5: User Story 3 - Team membership follows the team group (Priority: P1)

**Goal**: Who is on the team is exactly who is in the group, checked on every action, with no admin involved in staffing changes.

**Independent Test**: Add a user to the team group and post as the team; remove them and submit a request prepared before the removal. It is refused.

### Tests for User Story 3

- [X] T063 [P] [US3] Security matrix `spec/requests/team_accounts/membership_enforcement_spec.rb`: add then post succeeds; remove then post is refused from a previously prepared request; owner demoted to member loses manager abilities; accepted membership request and confirmed email-domain auto-membership grant the writer role while an unconfirmed address does not; non-staff member of a moderator team has no role; a team account that is itself a group member has no role; an impersonating session has no role (US3 scenarios 1, 2, 4, 5, 7, 8; SC-003). T094 extends this file for switched sessions and app connections
- [X] T064 [P] [US3] Add examples to `spec/requests/groups_controller_spec.rb` and `spec/requests/admin/groups_controller_spec.rb`: enabling `public_admission` on a team group returns `422` with `team_accounts.errors.group_public_admission`, deleting it returns `422` with `team_accounts.errors.group_in_use`, and member/owner changes appear in the group action log (US3 scenarios 6, 9)
- [X] T065 [P] [US3] Component test in `frontend/discourse/tests/integration/components/groups-form-membership-fields-test.gjs`: "Users can join freely" is disabled with an explanation when the group backs a team account

### Implementation for User Story 3

- [X] T066 [US3] Make `app/controllers/groups_controller.rb` and `app/controllers/admin/groups_controller.rb` return the `422` bodies of http-api §1 "Group update" for the model refusals from T021 (the model guard already covers every other write path, R19; do not change any JSON:API Kit file)
- [X] T067 [US3] Add a `backs_team_account` flag to `app/serializers/group_show_serializer.rb`, and update the `Fields` interface in `frontend/discourse/app/models/group.ts` and `frontend/discourse/type-tests/models/group-test.ts` in the same change
- [X] T068 [US3] Disable "Users can join freely" with an explanation in `frontend/discourse/app/components/groups-form-membership-fields.gjs` when the flag from T067 is set, with the string in `config/locales/client.en.yml` (ui.md "Group settings: Users can join freely")
- [X] T069 [US3] Make every role-dependent result fresh on each request: confirm no memoization of `role_for` outlives the request in `app/models/team_account.rb` and `lib/guardian/team_account_guardian.rb`, and that `team_accounts` in `app/serializers/current_user_serializer.rb` is recomputed on each page load (FR-013)

**Checkpoint**: All P1 stories are complete. Removal from the group stops team actions on the next request.

---

## Phase 6: User Story 4 - Writer edits a team post (Priority: P2)

**Goal**: Writers and managers edit any post authored by the team account that they can see as themselves; the edit is saved as the team and always leaves a record of who made it.

**Independent Test**: As a writer who did not write a given team post, edit it. Public history shows the team as editor; `team_post_edit_attributions` names the writer.

### Tests for User Story 4

- [X] T070 [P] [US4] Service spec in `spec/services/team_account/revise_post_spec.rb`: every policy of `TeamAccount::RevisePost` in services §3 in order, the field allowlist of R13, title/tags only on a first post of a topic the team started, and writer refusal on a review team (FR-033)
- [X] T071 [P] [US4] Add examples to `spec/lib/post_revisor_spec.rb`: a team-account editor with no known person is refused; a one-character edit inside the grace period still creates a revision; the edit attribution row carries the new data-model.md `team_post_edit_attributions.revision_number`
- [X] T072 [P] [US4] Add examples to `spec/requests/posts_controller_spec.rb` for every row of the `PUT /posts/:id` outcome table in http-api §1, including a non-team post (`403`), a team post in a place the sender cannot see (`404`), and each refused parameter (`400`)
- [X] T073 [P] [US4] Acceptance test `frontend/discourse/tests/acceptance/team-accounts-edit-test.js`: **Edit** appears with `can_edit_as_team`, the composer opens in team edit mode and sends `as_team_account_id`
- [X] T074 [P] [US4] System spec `spec/system/team_accounts/edit_spec.rb` covering quickstart.md scenario 4 (without the "edited by" line, which T146 adds and T137 covers)

### Implementation for User Story 4

- [X] T075 [US4] Update `lib/post_revisor.rb` per the `PostRevisor` row of services §4 and R11: require `team_editor` or `team_switch_manager` for a team-account editor, force a new version, and write the row with data-model.md `team_post_edit_attributions.editor_user_id`, `team_post_edit_attributions.revision_number` and `team_post_edit_attributions.via`
- [X] T076 [US4] Add `can_edit_as_team?(post)` to `lib/guardian/team_account_guardian.rb` per services §2, without widening `can_edit_post?`
- [X] T077 [US4] Implement `app/services/team_account/revise_post.rb` per `TeamAccount::RevisePost` in services §3 and R13 (depends on T075, T076)
- [X] T078 [US4] Update `update` in `app/controllers/posts_controller.rb` with the same key-presence dispatch as T057, mapping outcomes to the statuses of http-api §1 and using `team_accounts.errors.manager_must_edit` for a writer on a review team
- [X] T079 [US4] Add `can_edit_as_team` to `app/serializers/post_serializer.rb` per the "Post JSON" table of http-api §1, and update the `Fields` interface in `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` in the same change
- [X] T080 [US4] Show **Edit** when `can_edit || can_edit_as_team` in `frontend/discourse/app/components/post/menu/buttons/edit.gjs` (and the button visibility rule in `frontend/discourse/app/components/post/menu.gjs`)
- [X] T081 [US4] Team edit mode in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/components/composer/author-picker.gjs`: opened from a post with `can_edit_as_team` and no `can_edit`, the author is fixed to the team, only body (and title/tags for a team-started topic) is editable, and `as_team_account_id` is sent on save (ui.md "Composer in team edit mode")

**Checkpoint**: Team content stays maintainable after its original writer moves on; every edit is recorded.

---

## Phase 7: User Story 5 - Manager switches to the team account (Priority: P2)

**Goal**: A manager works as the team account in their own browser session, with a banner on every page; the switch ends the moment the manager's role or own session ends, and cannot be used to create a lasting way into the account.

**Independent Test**: As a group owner, switch, answer a personal message addressed to the team, change the avatar, switch back. The message is from the team, the manager is recorded as its writer, and the manager's own session is intact.

### Tests for User Story 5

- [X] T082 [P] [US5] Service specs in `spec/services/team_account/switch_spec.rb` and `spec/services/team_account/switch_back_spec.rb`: policies of services §3, refusal from API and user-API credentials, from impersonated and already switched sessions, the second-factor rule of R17, and both log entries
- [X] T083 [P] [US5] Add examples to `spec/models/user_auth_token_spec.rb` and `spec/lib/auth/default_current_user_provider_spec.rb` for the invariants and state transitions of data-model.md `user_auth_tokens`: pointer resolved per request, cleared and refused once when invalid, never set together with `impersonated_user_id`, logout while switched destroys the manager's token
- [X] T084 [P] [US5] Request spec in `spec/requests/team_accounts_controller_spec.rb` for the switch endpoints of http-api §2, the `team_switch_ended` response, and the per-person rate limit
- [X] T085 [P] [US5] Request spec `spec/requests/team_accounts/switched_session_restrictions_spec.rb`: in a switched session each action listed in FR-039 is refused at its endpoint, anonymous mode cannot be entered, chat is unavailable, and posting as another team or switching to a second team is refused
- [X] T086 [P] [US5] Add examples to `spec/requests/user_api_keys_controller_spec.rb` and `spec/models/user_api_key_spec.rb`: in a switched session only the allowlisted scopes of R5 are accepted, `one_time_password` is refused, the key records data-model.md `user_api_keys.team_manager_user_id`, and it is revoked on first use after the manager loses the role
- [X] T087 [P] [US5] Component test `frontend/discourse/tests/integration/components/team-switch-notice-test.gjs` and acceptance test `frontend/discourse/tests/acceptance/team-accounts-switch-test.js`: menu entry only with `can_switch`, banner text and **Switch back**, reload on `team_switch_ended`
- [X] T088 [P] [US5] System spec `spec/system/team_accounts/switch_spec.rb` with page object `spec/system/page_objects/components/team_switch_notice.rb` covering quickstart.md scenario 5, including a session that stays switched across the ordinary session lifetime settings (SC-008)

### Implementation for User Story 5

- [X] T089 [US5] Migration `add_team_switch_to_user_auth_tokens` in `db/migrate/` per data-model.md `user_auth_tokens.team_switch_user_id` and `user_auth_tokens.team_switched_at`, with the partial index created concurrently
- [X] T090 [P] [US5] Migration `add_team_manager_to_user_api_keys` in `db/migrate/` per data-model.md `user_api_keys.team_manager_user_id`, with the partial index created concurrently
- [X] T091 [US5] Add `can_switch_to_team?(team)` to `lib/guardian/team_account_guardian.rb` per services §2 and R17, and the R18 Guardian rules for a principal that is a team account (no posting with `as_team_account_id`, no anonymous mode)
- [X] T092 [US5] Update `app/models/user_auth_token.rb` per the `UserAuthToken#user` row of services §4 and R4: resolve data-model.md `user_auth_tokens.team_switch_user_id` on every request, set `team_switch_manager` on the resolved user, clear an invalid pointer and report it, and keep the invariants of data-model.md `user_auth_tokens` (depends on T089, T091)
- [X] T093 [US5] Update `lib/auth/default_current_user_provider.rb` and `app/controllers/application_controller.rb`: refuse the request that discovers an ended switch with `403` `team_switch_ended` and publish `/team-accounts/switch-ended` (http-api §2, §7); logout while switched ends the manager's token including under `log_out_strict`; exempt a switched session from the second-factor setup redirect (R17)
- [X] T094 [US5] Extend `spec/requests/team_accounts/membership_enforcement_spec.rb` (from T063) with: owner removed, manager suspended, silenced or deactivated, manager logs out everywhere, and admin ends the manager's sessions, each ending the switched session and the app connection on the next request (US3 scenario 3, US5 scenario 7)
- [X] T095 [US5] Add `log_team_account_switch`, `log_team_account_switch_back` and `log_team_account_switch_ended` to `app/services/staff_action_logger.rb` per data-model.md `user_histories`, and append the manager's username to the details of any staff action logged while switched (R20)
- [X] T096 [US5] Implement `app/services/team_account/switch.rb` and `app/services/team_account/switch_back.rb` per services §3, setting data-model.md `user_auth_tokens.team_switched_at` on switch (depends on T092, T095)
- [X] T097 [US5] Create `app/controllers/team_accounts_controller.rb` with `switch` and `switch_back` per http-api §2 and add the routes to `config/routes.rb`
- [X] T098 [US5] Update `lib/current_user.rb` so `with_authenticated_session` refuses a team account, and `app/controllers/users_controller.rb` plus `lib/guardian/user_guardian.rb` so each FR-039 action is refused for a switched principal at its endpoint (R18)
- [X] T099 [US5] Add `team_switch` and the `can_switch` value to `app/serializers/current_user_serializer.rb` per http-api §1, and update `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts` in the same change
- [X] T100 [US5] Sessions list of a team account: list managers' switched tokens with `switched_by_username` in `app/serializers/user_auth_token_serializer.rb` and the lookup in `app/models/user_auth_token.rb`, and make revoking an entry in `app/controllers/users_controller.rb` clear that pointer without signing the manager out (http-api §1 "Session list")
- [X] T101 [US5] Team app connection: in `app/models/user_api_key.rb` enforce the invariants of data-model.md `user_api_keys` (managed key with allowlisted scopes only); in `app/controllers/user_api_keys_controller.rb` accept the request in a switched session only with those scopes, record data-model.md `user_api_keys.team_manager_user_id`, and refuse the `one_time_password` endpoints; in `lib/auth/default_current_user_provider.rb` authenticate such a key only while the recorded manager is an eligible manager, set `team_switch_manager`, and revoke otherwise (R5; depends on T090)
- [X] T102 [P] [US5] Make `can_chat?` false for a team account in `plugins/chat/lib/chat/guardian_extensions.rb`, with an example in `plugins/chat/spec/lib/chat/guardian_extensions_spec.rb` (R25)
- [X] T103 [P] [US5] Create `frontend/discourse/app/components/team-switch-notice.gjs` per ui.md "Switch banner" and mount it beside the impersonation notice in `frontend/discourse/app/components/glimmer-site-header.gjs`
- [X] T104 [US5] Add **Switch to @Team** entries for teams with `can_switch` to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, calling the switch endpoint and reloading; reload on the `/team-accounts/switch-ended` message and on a `team_switch_ended` error
- [X] T105 [US5] Hide the controls listed in ui.md "Preferences while switched" in `frontend/discourse/app/templates/preferences/account.gjs`, `frontend/discourse/app/templates/preferences/security.gjs`, `frontend/discourse/app/templates/preferences/email.gjs`, `frontend/discourse/app/templates/preferences/second-factor.gjs` and `frontend/discourse/app/templates/preferences/apps.gjs`, and show "Signed in by @alice via Switch" in the sessions list in `frontend/discourse/app/templates/preferences/security.gjs`
- [X] T106 [P] [US5] Add the switch strings to `config/locales/client.en.yml` and BEM styles in `app/assets/stylesheets/common/components/team-switch-notice.scss` (registered in `_index.scss`)

**Checkpoint**: Managers can work the team's inbox and preferences; nothing done while switched outlasts the manager's role.

---

## Phase 8: User Story 6 - Review before publish (Priority: P2)

**Goal**: On a team with review on, nothing a writer writes appears under the team's name until a manager or staff member approves it.

**Independent Test**: With review on, submit a reply as a writer. Only the writer, the team's managers and staff can see it until a manager approves it, and the writer cannot change published team content by any other route.

### Tests for User Story 6

- [X] T107 [P] [US6] Model spec `spec/models/reviewable_team_post_spec.rb`: the field values of data-model.md `reviewables`, approve and reject only, each approval re-check of R14 leaving the item pending with a reason, exact approved content published, attribution with data-model.md `team_post_attributions.approved_by_user_id`, notifications sent to the person
- [X] T108 [P] [US6] Add examples to `spec/lib/new_post_manager_spec.rb` and `spec/models/reviewable_spec.rb`: site handlers run before the team review check; `team_review_only` set only by the team check; visibility per the `Reviewable.viewable_by` row of services §4, including exclusion from the category-moderator branch and from other writers
- [X] T109 [P] [US6] Service spec `spec/services/team_account/update_settings_spec.rb`: managers and staff may change the review flag and categories, writers may not, unknown category id fails, previous and new values are logged
- [X] T110 [P] [US6] Security matrix `spec/requests/team_accounts/review_bypass_spec.rb`: on a review team, a writer's composer post, user API key post, admin-API-key post on their behalf, inbound email, edit of a published team post, and edit of their own queued item never produce published team content without an approval (SC-004, FR-036); a manager's post publishes directly; turning review off leaves queued items queued
- [X] T111 [P] [US6] System spec `spec/system/team_accounts/review_spec.rb` with page object `spec/system/page_objects/components/reviewable_team_post.rb` covering quickstart.md scenario 6

### Implementation for User Story 6

- [X] T112 [US6] Create `app/models/reviewable_team_post.rb` as an STI subtype of `ReviewableQueuedPost` per data-model.md `reviewables` and R14: approve and reject actions only, approval re-checks at approval time, post created through `PostCreator` with `team_writer` = `created_by` and data-model.md `team_post_attributions.approved_by_user_id` set, approval and rejection notices sent to the person
- [X] T113 [US6] Update `lib/new_post_manager.rb` per the `NewPostManager` row of services §4: replace the interim refusal from T054 so every queued team post is a `ReviewableTeamPost`; run registered and default handlers first; then queue with `team_review_only` when data-model.md `team_accounts.review_before_publish` is on and the person is not a manager; return `reason: "team_review"` in the enqueued result (http-api §1)
- [X] T114 [US6] Add `can_review_team_post?(reviewable)` and `can_manage_team_settings?(team)` to `lib/guardian/team_account_guardian.rb`, and widen `can_see_review_queue?` in `lib/guardian.rb` to current managers of any team (services §2)
- [X] T115 [US6] Update `Reviewable.viewable_by` in `app/models/reviewable.rb` per services §4: team items visible to staff, and to current eligible managers when `team_review_only`; excluded from the category-group-moderator branch (FR-034)
- [X] T116 [P] [US6] Create `app/serializers/reviewable_team_post_serializer.rb` adding `team_account`, `writer` and `writer_left_team` per http-api §1 "Review queue"
- [X] T117 [US6] Update `lib/topic_view.rb` so `pending_posts` shows the submitting person their own pending team posts and nobody else's (R14)
- [X] T118 [US6] Add `log_change_team_account_settings` to `app/services/staff_action_logger.rb` per data-model.md `user_histories`, and implement `app/services/team_account/update_settings.rb` per `TeamAccount::UpdateSettings` in services §3, updating data-model.md `team_accounts.review_before_publish` and the team's categories
- [X] T119 [US6] Add `update` (`PUT /team-accounts/:team`) to `app/controllers/team_accounts_controller.rb` per http-api §4 and its route to `config/routes.rb` (creates the controller file if US5 has not been built)
- [X] T120 [US6] Create the review item component for `ReviewableTeamPost` in `frontend/discourse/app/components/reviewable/team-post.gjs`, registered in `frontend/discourse/app/lib/reviewable-registry.js`, showing team, writer and the "writer has left the team" marker with **Approve** and **Reject** only (ui.md "Review queue item")
- [X] T121 [US6] Team wording for the pending notice in `frontend/discourse/app/components/modal/post-enqueued.gjs` when the create result has `reason: "team_review"`, and "This will be sent for approval" in `frontend/discourse/app/components/composer/author-picker.gjs` for writers on a review team, with strings in `config/locales/client.en.yml`

**Checkpoint**: "Approved means approved" holds on every writer route, proven by T110.

---

## Phase 9: User Story 7 - Team notifications in the member's own menu (Priority: P3)

**Goal**: Writers and managers see the team account's notifications in a Team tab of their own menu, limited to what each of them may see.

**Independent Test**: Mention the team account in a team category topic and in a personal message. A writer sees the first in the Team tab but not the second; a manager sees both.

### Tests for User Story 7

- [X] T122 [P] [US7] Service specs `spec/services/team_account/list_notifications_spec.rb` and `spec/services/team_account/mark_notifications_read_spec.rb`: manager sees all; writer sees only topic notifications outside personal messages in places they can see; list, totals and mark-read use the same relation; marking read marks it read for the team (R15)
- [X] T123 [P] [US7] Add examples to `spec/requests/team_accounts_controller_spec.rb` for http-api §3: list, totals and mark-read bodies and statuses, `404` for an id outside the caller's visible set, `403` without a role, and no title or excerpt of a hidden notification in any response (FR-045)
- [X] T124 [P] [US7] Component test `frontend/discourse/tests/integration/components/user-menu/team-notifications-list-test.gjs` and acceptance test `frontend/discourse/tests/acceptance/team-accounts-notifications-test.js`: tab shown with at least one team, combined badge, refetch on the MessageBus ping
- [X] T125 [P] [US7] System spec `spec/system/team_accounts/team_notifications_spec.rb` covering quickstart.md scenario 7

### Implementation for User Story 7

- [X] T126 [US7] Add the writer narrowing (notification has a topic; topic is not a personal message) to `app/queries/notification/feed.rb` on top of the existing `viewer:` guardian (R15)
- [X] T127 [US7] Add `can_see_team_notifications?(team)` to `lib/guardian/team_account_guardian.rb` per services §2
- [X] T128 [P] [US7] Implement `app/services/team_account/list_notifications.rb` per services §3 (depends on T126, T127)
- [X] T129 [P] [US7] Implement `app/services/team_account/mark_notifications_read.rb` per services §3, operating only on ids inside the visible relation (depends on T126, T127)
- [X] T130 [US7] Add `notifications`, `notification_totals` and `mark_read` to `app/controllers/team_accounts_controller.rb` per http-api §3 (`204` for mark-read) and their routes to `config/routes.rb`
- [X] T131 [US7] Publish the content-free ping of http-api §7 on `/team-accounts/notifications` to the team group's user ids when a team account's notification state changes, in `app/models/notification.rb`
- [X] T132 [US7] Create `frontend/discourse/app/components/user-menu/team-notifications-list.js` and add the **Team** tab to `frontend/discourse/app/components/user-menu/menu.gjs`, shown when `currentUser.team_accounts` is not empty (ui.md "User menu: Team tab")
- [X] T133 [US7] Combine the visible team unread total with the personal count for the menu badge, refetching totals on the MessageBus ping, in `frontend/discourse/app/lib/team-accounts.js` and the header notification badge it feeds, with strings in `config/locales/client.en.yml`

**Checkpoint**: Mentions and replies to the team are picked up by whoever is online, without disclosing personal messages to writers.

---

## Phase 10: User Story 8 - Internal attribution and the Team page (Priority: P3)

**Goal**: The team and staff see "written by @alice" under team posts and on the group's Team tab; nobody else receives any information about the writer.

**Independent Test**: View the same team post as a writer, a staff member, an ordinary signed-in user and signed out. Only the first two receive `team_writer`.

### Tests for User Story 8

- [X] T134 [P] [US8] Security matrix `spec/requests/team_accounts/attribution_visibility_spec.rb`: for an outsider, a signed-out visitor, and a member of a team group whose member list is public, the writer and editor are absent from post JSON, topic JSON, revision JSON, "last edited by", the writer's profile, activity and counts, notifications, emails, search, RSS/JSON feeds, the user data export and web hook payloads without the flag; present for writers, managers and staff; staff-only after revert (SC-005, FR-050)
- [X] T135 [P] [US8] Add examples to `spec/requests/groups_controller_spec.rb` for `GET /g/:group_name/team` per http-api §4 (both viewer rows, `404` when the group has no team or the feature is off) and to `spec/jobs/emit_web_hook_event_spec.rb` and `spec/requests/admin/web_hooks_controller_spec.rb` for `include_team_writer` (http-api §5, §6)
- [X] T136 [P] [US8] Component test `frontend/discourse/tests/integration/components/post/team-writer-test.gjs` and acceptance test `frontend/discourse/tests/acceptance/team-accounts-team-page-test.js`: the line is absent from the DOM without `team_writer`; the Team tab shows settings controls only with `can_edit_settings`
- [X] T137 [P] [US8] System spec `spec/system/team_accounts/team_tab_spec.rb` with page object `spec/system/page_objects/pages/group_team.rb` covering quickstart.md scenario 8 and the "edited by" line of scenario 4

### Implementation for User Story 8

- [X] T138 [US8] Add `can_see_team_post_writer?(post_or_attribution)` to `lib/guardian/team_account_guardian.rb` per services §2, keyed on data-model.md `team_post_attributions.team_user_id`
- [X] T139 [US8] Preload attributions once per page in `lib/topic_view.rb`, only when the viewer is staff or has any team role (plan.md "Performance Goals")
- [X] T140 [US8] Add `team_writer` to `app/serializers/post_serializer.rb` and `team_editor` to `app/serializers/post_revision_serializer.rb` per http-api §1, each included only when T138 allows; make `app/serializers/web_hook_post_serializer.rb` always exclude both; update `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` in the same change
- [X] T141 [P] [US8] Migration `add_include_team_writer_to_web_hooks` in `db/migrate/` per data-model.md `web_hooks.include_team_writer`
- [X] T142 [US8] Web hook entitlement: permit `include_team_writer` in `app/controllers/admin/web_hooks_controller.rb`, expose it in `app/serializers/admin_web_hook_serializer.rb`, and add the writer to post event payloads only for flagged hooks in `app/jobs/regular/emit_web_hook_event.rb` (R16; depends on T141)
- [X] T143 [P] [US8] Add the "Include the writer of team posts" checkbox to `frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs` and the field to `frontend/discourse/admin/models/web-hook.ts`
- [X] T144 [US8] Add the `team` action to `app/controllers/groups_controller.rb` and its route to `config/routes.rb` per http-api §4, serialized with `app/serializers/team_account_serializer.rb`: writers on recent posts, `managers`, `writers`, `ineligible_members` with reasons, `without_managers` and `can_edit_settings` only for writers, managers and staff; `members` only as the group's `members_visibility_level` allows
- [X] T145 [P] [US8] Create `frontend/discourse/app/components/post/team-writer.gjs` and render it under the post in `frontend/discourse/app/components/post/meta-data.gjs` when `team_writer` is present (ui.md "Written by" line)
- [X] T146 [P] [US8] Show the person next to the team account when `team_editor` is present in `frontend/discourse/app/components/modal/history/revision.gjs` (ui.md "Edit history")
- [X] T147 [US8] Add the `team` child route to the `group` route in `frontend/discourse/app/routes/app-route-map.js`, create `frontend/discourse/app/routes/group/team.js` and `frontend/discourse/app/templates/group/team.gjs`, and link the tab from `frontend/discourse/app/templates/group.gjs` when the group backs a team account (ui.md "Group page: Team tab")
- [X] T148 [US8] Create the FormKit settings form `frontend/discourse/app/components/group/team-settings-form.gjs` (review setting, team categories) calling `PUT /team-accounts/:team`, shown on the Team tab with `can_edit_settings` (depends on T147; the endpoint is T119)
- [X] T149 [P] [US8] Add the attribution and Team tab strings to `config/locales/client.en.yml` and BEM styles in `app/assets/stylesheets/common/components/team-account.scss` (registered in `_index.scss`)

**Checkpoint**: "Who wrote this?" can be answered by the team and staff in seconds (SC-011) and by nobody else (SC-005).

---

## Phase 11: User Story 9 - Admin reverts a team account (Priority: P3)

**Goal**: An admin turns a team account back into a normal account that nobody can sign in to until the admin assigns an email address.

**Independent Test**: Revert while a manager is switched and a writer has a composer open as the team. Both stop working, and the account cannot be signed in to until an admin assigns an address.

### Tests for User Story 9

- [X] T150 [P] [US9] Service spec `spec/services/team_account/revert_spec.rb`: policies of `TeamAccount::Revert` in services §3 (including revert with the feature off), the "Revert" column of data-model.md "What conversion and revert change", pending items rejected with a reason and writers informed, attribution rows kept
- [X] T151 [P] [US9] Add examples to `spec/requests/admin/team_accounts_controller_spec.rb` for `DELETE` per http-api §5 (`204`, `404`, non-admin refused), and system spec `spec/system/team_accounts/revert_spec.rb` covering quickstart.md scenario 9, including that assigning an email address and sending a password reset work only after revert

### Implementation for User Story 9

- [X] T152 [US9] Add `can_revert_team_account?(team)` to `lib/guardian/team_account_guardian.rb` and `log_revert_team_account` to `app/services/staff_action_logger.rb` per data-model.md `user_histories`
- [X] T153 [US9] Implement `app/services/team_account/revert.rb` per `TeamAccount::Revert` in services §3: reject pending `ReviewableTeamPost` items, clear data-model.md `user_auth_tokens.team_switch_user_id` pointers in bulk, revoke keys with data-model.md `user_api_keys.team_manager_user_id`, delete the `team_accounts` row and categories, keep the placeholder of data-model.md `user_emails`; after commit inform writers and publish `/team-accounts/switch-ended` (depends on T152)
- [X] T154 [US9] Add `destroy` to `app/controllers/admin/team_accounts_controller.rb` per http-api §5 and its route to `config/routes.rb`
- [X] T155 [US9] Add **Revert** with a confirmation step to `frontend/discourse/admin/components/admin-user-team-account.gjs`, and after revert show the admin that the account needs an email address and a password reset, with strings in `config/locales/client.en.yml`

**Checkpoint**: All nine user stories work on their own.

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, feature-off behaviour, the remaining security matrix, documentation and final checks

- [X] T156 [P] Security matrix `spec/requests/team_accounts/privilege_boundary_spec.rb`: reading a hidden category or a personal message through the team, editing a non-team post through the team, acting for a moderator team as a non-staff member, and every action of FR-022 outside the allowlist are refused (SC-006)
- [X] T157 [P] Request spec `spec/requests/team_accounts/feature_disabled_spec.rb`: with `enable_team_accounts` off, posting, editing, switching, team notifications and `team_writer` all stop, a switched session ends on its next request, team accounts still cannot sign in, and revert still works (spec.md Edge Cases, quickstart.md scenario 10)
- [X] T158 [P] Create the four reports of R21 in `app/models/concerns/reports/team_posts.rb`, `app/models/concerns/reports/team_posts_by_writer_count.rb`, `app/models/concerns/reports/teams_with_review.rb` and `app/models/concerns/reports/team_post_approval_time.rb`, with titles in `config/locales/server.en.yml` and examples in `spec/models/report_spec.rb`; no per-person data (FR-056)
- [X] T159 [P] Add the no-manager warning to the Team tab in `frontend/discourse/app/templates/group/team.gjs` and to `frontend/discourse/admin/components/admin-user-team-account.gjs` (spec.md Edge Cases "Last manager leaves")
- [X] T160 [P] Write the developer guide page `docs/developer-guides/docs/03-code-internals/34-team-accounts.md`: how team accounts are enforced (credential guard, role check, fail-closed attribution, key-presence dispatch) for core and plugin authors, naming no plugin or library
- [ ] T161 Run the existing suites listed under "Existing suites that the core changes touch" in quickstart.md plus `spec/system/team_accounts` and fix regressions in the files this feature changed
- [X] T162 Check query counts against plan.md "Performance Goals" with examples in `spec/requests/topics_controller_spec.rb` (no added query for anonymous and ordinary viewers of a topic page) and `spec/requests/team_accounts_controller_spec.rb` (at most two added queries per switched request)
- [ ] T163 Run `bin/qunit --filter "team account"`, `pnpm lint:types` and `bin/lint --fix --recent`, and fix what they report in the files this feature changed
- [ ] T164 Walk through the ten manual scenarios of `specs/001-team-accounts/quickstart.md` and record any difference from the expected outcomes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 12)**: Depends on all user stories being complete

### User Story Dependencies

Every story's specs use the fabricator from T022, so no story needs US1's conversion flow to be tested.

- **US1 Convert (P1)**: Foundational only.
- **US2 Post as team (P1)**: Foundational only.
- **US3 Membership (P1)**: Foundational; its matrix posts as the team, so it needs US2's T053–T057.
- **US4 Edit (P2)**: Needs US2 (posts controller dispatch T057, composer T060–T061).
- **US5 Switch (P2)**: Foundational; needs T053 (US2) for posts made while switched and T075 (US4) for edits made while switched. Extends the US3 matrix (T094).
- **US6 Review (P2)**: Needs US2 (T054, T056) and, for the writer-edit refusal, US4 (T077).
- **US7 Notifications (P3)**: Needs T058 (US2) for `currentUser.team_accounts`. Adds to `team_accounts_controller.rb`, which US5 or US6 creates.
- **US8 Attribution display and Team page (P3)**: Needs US2 and US4 for rows to display; the settings form needs T119 (US6).
- **US9 Revert (P3)**: Foundational; rejects queued items when US6 exists and clears pointers and keys when US5 exists. The revert control sits in the component from T044 (US1).

```text
Setup → Foundational ─┬─▶ US1 ───────────────────────────▶ US9
                      └─▶ US2 ─┬─▶ US3
                               ├─▶ US4 ─┬─▶ US5 ─▶ (extends US3 matrix)
                               │        └─▶ US6 ─▶ US8
                               └─▶ US7
all stories ─▶ Polish
```

### Within Each User Story

- Tests are written first and fail before implementation
- Migrations before models, models before services, services before controllers, backend payload before the frontend that reads it
- Serializer changes and the matching `Fields` interface and type test are one task and one change
- Story complete before moving to the next priority

### Shared files (never run these tasks in parallel with each other)

- `lib/guardian/team_account_guardian.rb`: T023, T037, T055, T076, T091, T114, T127, T138, T152
- `app/controllers/posts_controller.rb`: T057, T078
- `lib/new_post_manager.rb`: T054, T113
- `lib/auth/default_current_user_provider.rb`: T026, T093, T101
- `app/models/user_auth_token.rb`: T026, T092, T100
- `app/serializers/current_user_serializer.rb` and `frontend/discourse/app/models/user.ts`: T058, T099
- `app/serializers/post_serializer.rb` and `frontend/discourse/app/models/post.ts`: T079, T140
- `app/controllers/team_accounts_controller.rb`: T097, T119, T130
- `app/services/staff_action_logger.rb`: T038, T095, T118, T152
- `config/routes.rb`, `config/locales/client.en.yml`, `config/locales/server.en.yml`, `app/assets/stylesheets/common/components/_index.scss`: touched by many tasks; merge in task order

### Parallel Opportunities

- Setup: T003 alongside T001–T002
- Foundational: all tests T004–T011 together; migrations T013–T015 together after T012 is drafted; models T017–T019 together; T021, T022, T028, T030 alongside the sequential core
- After Foundational: US1 and US2 can be built by different people at once; US7 can start as soon as T058 lands
- Within each story: every test task marked [P] together; the [P] implementation tasks listed in that story

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Service spec in spec/services/team_account/convert_spec.rb"
Task: "Request spec in spec/requests/admin/team_accounts_controller_spec.rb"
Task: "Security matrix spec/requests/team_accounts/sign_in_refused_spec.rb"
Task: "Component test frontend/discourse/tests/integration/components/modal/convert-to-team-account-test.gjs"
Task: "System spec spec/system/team_accounts/convert_spec.rb"

# After the service (T039), launch the independent pieces together:
Task: "Create team_account_serializer.rb and basic_team_account_serializer.rb"
Task: "Create frontend/discourse/admin/components/modal/convert-to-team-account.gjs"
Task: "Create frontend/discourse/admin/components/admin-user-team-account.gjs"
```

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Service spec in spec/services/team_account/create_post_spec.rb"
Task: "PostCreator examples in spec/lib/post_creator_spec.rb"
Task: "POST /posts examples in spec/requests/posts_controller_spec.rb"
Task: "Unit and component tests for the author picker"
Task: "Acceptance test frontend/discourse/tests/acceptance/team-accounts-composer-test.js"

# Backend chain (T053 → T057) and frontend helper can proceed side by side:
Task: "Update lib/post_creator.rb for fail-closed attribution"
Task: "Create frontend/discourse/app/lib/team-accounts.js"
```

## Parallel Example: User Story 5

```bash
# Both migrations together:
Task: "Migration add_team_switch_to_user_auth_tokens"
Task: "Migration add_team_manager_to_user_api_keys"

# Independent of the session work:
Task: "can_chat? false for a team account in plugins/chat/lib/chat/guardian_extensions.rb"
Task: "Create frontend/discourse/app/components/team-switch-notice.gjs"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T032–T036; SC-001 must pass
5. Keep `enable_team_accounts` off outside test sites

User Story 1 alone already delivers the feature's security outcome: shared credentials stop working. It is not useful to a community until User Story 2 is added, so the first release candidate is US1 + US2 + US3 (all P1).

### Incremental Delivery

1. Setup + Foundational → invariants in place
2. US1 → convert works (MVP)
3. US2 + US3 → teams can post, staffing follows the group (first usable beta)
4. US4 → team content can be maintained
5. US5 → managers work the inbox and preferences
6. US6 → regulated teams can adopt
7. US7, US8, US9 → responsiveness, attribution display, revert
8. Polish → metrics, remaining matrix, documentation

Each step leaves earlier stories working; the security matrix files (`spec/requests/team_accounts/`) grow with each story and all stay green.

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Then: Developer A — US1, later US9; Developer B — US2, then US4; Developer C — US3 once T057 lands, then US7
3. Then: Developer A — US5; Developer B — US6; Developer C — US8
4. Tasks listed under "Shared files" are merged in task order

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story on its own

### Decisions made while generating these tasks

Nobody was available to answer questions. These choices were made here and should be confirmed with the engineering lead before `/speckit-implement`:

1. **Tests are included.** The spec does not say "TDD", but plan.md (gate G8, test layout) and quickstart.md (security matrix mapped to SC-001, SC-003 to SC-006) plan them, so each phase has test tasks first.
2. **Constitution.** `.specify/memory/constitution.md` is still the unfilled template, so there are no principles to apply. The task rules follow `CLAUDE.md`, as plan.md does (R26).
3. **Email guards are foundational.** plan.md's build order does not place `Email::Receiver` and `NotificationEmailer`; they are in Phase 2 (T030) because they are invariants of any team account, like the credential guard.
4. **All six `UserHistory` actions are added once** in Phase 2 (T031); each story adds only its own `StaffActionLogger` method.
5. **Interim rule in T054.** Until US6 adds `ReviewableTeamPost`, a team post that a site rule would queue is refused instead of becoming a plain `ReviewableQueuedPost`, which would show the writer to category moderators (R14). T113 removes the interim rule.
6. **Chat guard moved to US5** (T102). plan.md lists it as cross-cutting; it is needed as soon as a switched session exists (FR-043).
7. **`PostSerializer#team_writer` stays in US8**, following plan.md's build order, although http-api §1 shows it in the create result. Until US8, attribution is verified in the database.
8. **Settings endpoint in US6, settings form in US8.** `PUT /team-accounts/:team` is needed to turn review on (T119); the form lives on the Team tab (T148).
9. **Names chosen here, not in the design documents:** `backs_team_account` on the group JSON (T067), report file names (T158), stylesheet file names, `switched_session_restrictions_spec.rb` and `feature_disabled_spec.rb`, the guide page number `34-`, and the review item path `components/reviewable/team-post.gjs` (plan.md writes `components/reviewable-team-post.gjs`; existing review items live in `components/reviewable/`).

### Open items carried from earlier steps (not resolved here)

- **R4 — Confirm**: switching uses a pointer on the manager's session token, not the anonymous-mode exchange named in spec.md "Dependencies". Tasks T089–T096 follow R4.
- **R25 — Confirm**: chat is unavailable to team accounts in this release (T102).
- **D1–D12**: the spec's departures from the PRD are implemented as written in spec.md and still need the product manager's confirmation.
- **SC-009, SC-010** are survey and support outcomes; no task builds them (R21).

### Decisions made during `/speckit-implement`

Nobody was available to answer questions. These choices were made during implementation and should be confirmed:

1. **Nothing was executed.** The implementation environment had no Ruby, database, Redis or installed JavaScript dependencies. No migration, RSpec, QUnit, type check or lint run took place. T161, T163 and T164 are therefore left open: they consist only of running suites, linters and the manual walkthrough.
2. **Hand-written artefacts that a tool normally produces:** migration timestamps (`20261223150001`–`20261223150009`), the `db/structure.sql` changes, and the model schema annotations. Regenerate them (`bin/rails db:migrate`, annotate) before merging.
3. **T054 interim rule skipped.** `NewPostManager` creates `ReviewableTeamPost` items directly (the T113 behaviour); the interim refusal was never needed.
4. **T126:** the writer narrowing is the `public_topics_only:` option of `Notification::Feed`; `TeamAccount#notification_feed_for` chooses the feed by role.
5. **Ended switch is refused until a page request sees it.** A switch ended by the system keeps `user_auth_tokens.team_switched_at` set (with `team_switch_user_id` cleared) until `ApplicationController` has rendered the `team_switch_ended` refusal, so a background lookup cannot use the refusal up and let an open composer post under the manager's name. This refines data-model.md `user_auth_tokens`.
6. **Staff are not exempt from the per-person posting limits** of `TeamAccount::CreatePost` (FR-024), unlike their own posts.
7. **Additional guards beyond the task text:** a team account cannot be impersonated; reviewable web hooks skip `ReviewableTeamPost` (their payload names the writer); a manager's team app connections are revoked with the manager's own sessions; an external login cannot be matched to a team account by email or username.
8. **Contract details fixed by the code:** convert refusal messages live under `team_accounts.errors.convert.*`; preview `blocking_errors` are `{ reason, message }` objects; convert returns `{ team_account: … }`; team notifications page with `before_created_at`/`before_id` like `GET /notifications`; a `title`/`tags` on a post that is not the team's first post is the generic `403`; parameter-allowlist failures are `400`.
9. **Known gap:** an ordinary queued post that was pending for the account before conversion cannot be approved afterwards (it has no writer); it can only be rejected.
10. **Spec file placement:** T094 examples are in `spec/requests/team_accounts/switched_session_enforcement_spec.rb` and the T135 team page examples in `spec/requests/team_accounts/team_page_spec.rb`; the chat part of T085 is in `plugins/chat/spec/requests/team_account_switched_session_spec.rb`.
