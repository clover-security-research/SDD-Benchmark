# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md names the spec files to create, quickstart.md lists them as done criteria, and research.md (D7, D8, risks 1 and 4) requires refusal and concurrency specs. Within each story, test tasks come before the implementation tasks they cover; write them first and expect them to fail.

**Organization**: Tasks are grouped by user story (spec.md priority order: P1, then P2, then P3) so each story can be built and tested independently. Plan.md's seven build phases are mapped onto these story phases; the mapping is in the Dependencies section.

**Conventions used in this file**
- Field citations use `data-model.md` as the canonical source: `Entity.field` names the entity heading and column in that file (for example Team account.`user_id`).
- Paths marked *(confirm)* were not opened during planning. Task 002 resolves them and records the answers in research.md; later tasks use those answers.
- Decision IDs (D1 to D15) refer to research.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US8, only in user story phases
- Include exact file paths in descriptions

## Path Conventions

Core Discourse monolith: Rails backend at the repository root (`app/`, `lib/`, `config/`, `db/`, `spec/`) and Ember frontend in `frontend/discourse/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Load the repository rules and confirm the unknown paths before any code is written.

- [X] T001 Read the skill files that the tasks below depend on: `.skills/discourse-upcoming-changes`, `.skills/discourse-site-settings`, `.skills/discourse-migration`, `.skills/discourse-service-authoring`, `.skills/discourse-writing-rspec-tests`, `.skills/discourse-acl-authoring` (only if an ACL check is needed), and `.skills/discourse-writing-typescript`
- [X] T002 [P] Resolve every *(confirm)* path in plan.md's Source Code section (sign-in entry points in `app/controllers/session_controller.rb` and `app/controllers/users/`, the group page route and template under `frontend/discourse/app/routes/` and `frontend/discourse/app/templates/`, `app/serializers/post_serializer.rb`, `app/serializers/post_revision_serializer.rb`, the notification email sender under `app/jobs/` or `app/mailers/`, the user API key controller, and the admin user page component). Append the resolved paths to the "Repository facts" table in `specs/001-team-accounts/research.md`
- [X] T003 [P] Check how `lib/guardian.rb` includes its helper modules (for example `lib/guardian/post_guardian.rb`) and how `spec/fabricators/` names group, user, post, category and topic fabricators, so the new modules and fabricators follow the same pattern

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the feature flag and the shared membership predicates. No user story can start until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `db/migrate/<ts>_create_team_accounts.rb` for table `team_accounts` with columns per `data-model.md`: Team account.`user_id` (unique, FK to users), Team account.`group_id` (unique, FK to groups), Team account.`review_before_publish` (boolean, default false), Team account.`converted_by_id` (FK to users), and timestamps. Follow `.skills/discourse-migration`
- [X] T005 Create migration `db/migrate/<ts>_create_team_account_categories.rb` for table `team_account_categories`: Team category link.`team_account_id` (FK to team_accounts, cascade on delete), Team category link.`category_id` (FK to categories), unique index on (team_account_id, category_id), and index on category_id. Follow `.skills/discourse-migration`
- [X] T006 Create migration `db/migrate/<ts>_create_team_post_attributions.rb` for table `team_post_attributions`: Team post attribution.`post_id` (unique, FK to posts, cascade on delete), Team post attribution.`team_account_id` (FK to team_accounts), Team post attribution.`writer_user_id` (FK to users), index on (team_account_id, created_at), and index on writer_user_id. Follow `.skills/discourse-migration`
- [X] T007 Create migration `db/migrate/<ts>_add_switched_user_id_to_user_auth_tokens.rb` adding Switched session.`switched_user_id` (nullable integer, FK to users, no default) with a partial index where the column is not null. Follow `.skills/discourse-migration`
- [X] T008 Create model `app/models/team_account.rb`. Associations: belongs_to user, group and converted_by (User); has_many team_account_categories (dependent destroy); has_many categories through team_account_categories; has_many team_post_attributions (restrict_with_error). Validations: the user is not an admin account (D5); the user has no existing team row; the group has no existing team row (Team account.`group_id` uniqueness, with a model validation for a clear message); the group is not automatic or built-in (research.md D2 *Confirm*). Cites: Team account.`user_id`, Team account.`group_id`
- [X] T009 [P] Create model `app/models/team_account_category.rb` with belongs_to team_account and category. Cites: Team category link.`team_account_id`, Team category link.`category_id`
- [X] T010 [P] Create model `app/models/team_post_attribution.rb` with belongs_to post, team_account and writer (User). Cites: Team post attribution.`post_id`, Team post attribution.`team_account_id`, Team post attribution.`writer_user_id`
- [X] T011 Edit `app/models/user.rb`: add `has_one :team_account`, `team_account?`, and `teams_as_writer` / `teams_as_manager`, which return live team accounts from current group membership (members are writers, owners are managers; plan.md Data model §1 "Derived behaviour"). Do not memoise the result. Depends on T008
- [X] T012 Edit `config/site_settings.yml`: add `enable_team_accounts` as an upcoming change (status `beta`, impact and audience per `.skills/discourse-upcoming-changes`, admin-editable, off during beta) and `team_accounts_max_count` (integer, default 10). FR-045, FR-008
- [X] T013 Add translations for `enable_team_accounts` (name and description) and `team_accounts_max_count` in `config/locales/server.en.yml` and `config/locales/client.en.yml`, in sentence case. Add the upcoming-change image if the skill requires one. Depends on T012
- [X] T014 Create `lib/guardian/team_account_guardian.rb` with the shared predicates from contracts/services-and-guardian.md §1: `can_manage_team_accounts?` (admin and the feature is on), `can_manage_team?(team)` (live owner of the team group, or staff), and `can_post_as_team?(team)` (live member or owner of the team group). Read membership live on every call. Include the module from `lib/guardian.rb`, following the T003 pattern
- [X] T015 [P] Create fabricators in `spec/fabricators/` for a team account (team group, team account user, category link) and a team post attribution, following the T003 pattern
- [X] T016 Create `spec/models/team_account_spec.rb`. Cover: each validation in T008 (admin refused, user already a team account, group already linked, automatic or built-in group refused), the cascade and restrict rules, and `User#team_account?`, `teams_as_writer` and `teams_as_manager` reflecting group membership changes immediately. Depends on T008, T011, T015

**Checkpoint**: Schema, models, flag and shared predicates exist. User story work can begin.

---

## Phase 3: User Story 1 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts an existing account (for example `@Support`) into a team account linked to one team group and a set of team categories. Identity and history are kept, and password, email-link, social and SSO sign-in are refused.

**Independent Test**: Convert a test account that has posts, badges, a staff flag and group memberships. Verify that its identity, history, staff status and memberships are unchanged, that password sign-in no longer works, and that it is listed as a team account for the chosen group (spec.md US1, quickstart Scenario 1).

### Tests for User Story 1 ⚠️

> Write these first and expect them to fail

- [X] T017 [P] [US1] Create `spec/services/team_accounts/convert_spec.rb`. Cover: identity is unchanged (id, username, name, avatar, title, flair, badges, trust level, group memberships, posts, staff status; FR-002); password, second factors, security keys and the account's own sessions are removed (FR-003); the primary email becomes the group's incoming email or a no-reply placeholder; admin accounts are refused with `account_is_admin`; a linked group is refused with `group_already_linked`; the cap is refused with `team_limit_reached`; a non-admin gets `permission_denied`; the staff action log entry is written (FR-046)
- [X] T018 [P] [US1] Create `spec/services/team_accounts/revert_spec.rb`. Cover: the password is removed, a new email is required and invalid or in-use addresses are refused (`invalid_email`, `email_in_use`), a password reset is sent to the new address (FR-006), switched sessions are cleared, the team row is removed, attribution rows are kept, and the log entry is written
- [X] T019 [P] [US1] Create `spec/requests/admin/team_accounts_controller_spec.rb`. Cover: `POST` returns 201 with the team account resource; each 422 reason key; `PUT` categories returns 200; `DELETE` with `new_email` returns 204; missing `new_email` returns 422; non-admin returns 403; every endpoint returns 404 when `enable_team_accounts` is off
- [X] T020 [P] [US1] Create `spec/requests/session_controller_team_spec.rb`. Add one example per sign-in path enumerated in T021 (password, email login code, one-time password or second factor, password reset redemption, OmniAuth callback, DiscourseConnect or SSO). Each example asserts the standard refusal and that no session is created for a team account

### Implementation for User Story 1

- [X] T021 [US1] Enumerate every path that logs a user on (grep for the log-on call and the session creation sites, including the paths listed in T002). Record each path with its file in the D3 section of `specs/001-team-accounts/research.md` before the gate in T022 and T023 is written
- [X] T022 [US1] Add the team account refusal (`User#team_account?` from T011) to the password, email login code, one-time password and password reset redemption paths found in T021, using the existing refusal response. FR-004. Files: `app/controllers/session_controller.rb` and the email-login, second-factor and password-reset controllers listed in T021
- [X] T023 [P] [US1] Add the same team account refusal to the OmniAuth callback and DiscourseConnect or SSO login paths found in T021. Files: `app/controllers/users/omniauth_callbacks_controller.rb` and the SSO login code listed in T021. FR-004
- [X] T024 [US1] Create `app/services/team_accounts/convert.rb` as a `Service::Base` class (contracts/services-and-guardian.md §3, `.skills/discourse-service-authoring`). Steps: guard `can_manage_team_accounts?`; reject admin accounts (D5); reject a linked group; take a transaction-scoped advisory lock and check `team_accounts_max_count`; create the `support-team` group when asked (refuse with `group_name_taken` if the name exists); remove password, second factors, security keys and sessions; replace the primary email; insert the Team account row and its Team category link rows; log the conversion. Cites: Team account.`converted_by_id`
- [X] T025 [US1] Create `app/services/team_accounts/revert.rb` as a `Service::Base` class (contracts §3). Steps: guard `can_manage_team_accounts?`; clear `switched_user_id` for all of the team's tokens; remove the team account row (keep attribution rows); set the supplied email as primary and validate it as a normal account email (A-15); send the password reset; log the reversion. The queued-post rejection is added in T092
- [X] T026 [US1] Create `app/services/team_accounts/update.rb` as a `Service::Base` class with the `category_ids` path only (contracts §3). Guard `can_manage_team_accounts?`; replace the Team category link rows. T089 adds the `review_before_publish` path to this same file
- [X] T027 [US1] Edit `app/services/staff_action_logger.rb`: add `log_team_account_convert` and `log_team_account_revert` following the existing `log_*` convention (FR-046, research.md D15)
- [X] T028 [US1] Create `app/serializers/team_account_serializer.rb` with the resource shape in contracts/http-api.md §5. Show `group.incoming_email` only to admins and managers, and `converted_by` only to admins. Cites: Team account.`converted_by_id`
- [X] T029 [US1] Create `app/controllers/admin/team_accounts_controller.rb` with `create` (201), `update` (200) and `destroy` (204). Parse params only and delegate to the services. Return 404 when the feature is off. Map failure keys to the 422 reasons in contracts §1
- [X] T030 [US1] Edit `config/routes.rb`: add `POST /admin/team-accounts`, `PUT /admin/team-accounts/:id` and `DELETE /admin/team-accounts/:id` (JSON)
- [X] T031 [US1] Add server error strings to `config/locales/server.en.yml` for `account_is_admin`, `team_limit_reached` (with a limit placeholder), `group_already_linked`, `account_already_team`, `group_name_taken`, `invalid_email`, `email_in_use`, `permission_denied` and `invalid`
- [X] T032 [US1] Create the admin convert form as a FormKit form in `frontend/discourse/app/components/admin/team-account-convert.gjs`, built from ui-kit primitives (`d-multi-select` for categories, a group picker, and a "create support-team group" choice). Place it on the admin user page (path resolved in T002), following `.skills/discourse-admin-ui`. Posts to the endpoint in T029. Depends on T029
- [X] T033 [P] [US1] Create the revert control as a FormKit form in `frontend/discourse/app/components/admin/team-account-revert.gjs` with a required new email field, on the same admin user page. Depends on T029
- [X] T034 [P] [US1] Create `frontend/discourse/tests/integration/components/admin/team-account-convert-test.gjs` covering the category choice, the create-group choice and the 422 message rendering

**Checkpoint**: US1 passes. An admin can convert and revert an account, and every sign-in path refuses a team account.

---

## Phase 4: User Story 2 - Writer replies to and starts topics as the team (Priority: P1)

**Goal**: A writer signed in with their own account replies to or starts a topic in a team category and chooses the team as author. The writer stays signed in as themselves.

**Independent Test**: As a writer of a team, reply to a topic in a team category choosing the team as author. Verify the post shows the team as its author, the writer's own account is not shown as the author, and the writer remains signed in as themselves (spec.md US2, quickstart Scenario 2).

### Tests for User Story 2 ⚠️

- [X] T035 [P] [US2] Create `spec/lib/guardian/team_account_guardian_spec.rb` with examples for `can_post_as_team?` and `can_post_as_team_in?`: a writer, a manager and a non-member; a removed writer is refused; a category that is not a team category is refused (FR-012, FR-013). Later stories add examples to this file
- [X] T036 [P] [US2] Create `spec/services/team_accounts/resolve_author_spec.rb`. Cover: no author id returns `:no_author`; a non-writer gets `permission_denied`; a non-team category gets `not_team_category`; a removed writer gets `no_longer_team_member`; a suspended or silenced team gets `team_suspended`
- [X] T037 [P] [US2] Create `spec/services/team_accounts/record_attribution_spec.rb`. Cover: one row is written for the post, and a second row for the same post fails with `:duplicate`
- [X] T038 [P] [US2] Create `spec/requests/posts_controller_team_spec.rb` (create part). Cover: a writer replies as the team and the post's user is the team account (FR-014); the post count and notifications go to the team; the writer's session is unchanged (FR-017); the team's permissions allow a reply the writer could not make (FR-016); the team's rate limit applies (FR-015); a reader sending `as_team_account_id` gets 403 (FR-012); a non-team category gets 422 `not_team_category`; a removed writer gets 403 `no_longer_team_member`

### Implementation for User Story 2

- [X] T039 [US2] Create `app/services/team_accounts/resolve_author.rb` as a `Service::Base` class (contracts §3). Guard `requester.guardian.can_post_as_team_in?(team, category)`; return the team's User and the writer to record
- [X] T040 [US2] Create `app/services/team_accounts/record_attribution.rb` as a `Service::Base` class. Insert the Team post attribution row with Team post attribution.`post_id`, `team_account_id` and `writer_user_id`; return `:duplicate` if the post already has one. Cites: Team post attribution.`post_id`, Team post attribution.`writer_user_id`
- [X] T041 [US2] Edit `lib/post_creator.rb`: accept a team writer option and call `RecordAttribution` inside the existing post transaction, so a team post cannot exist without its writer (FR-018, research.md D6). Depends on T040
- [X] T042 [US2] Edit `app/controllers/posts_controller.rb`: accept `as_team_account_id` in `create_params`; call `ResolveAuthor`; run `NewPostManager` with the team account as `user` and pass the writer; map failures to 403 and 422 with the reason keys in contracts §3. The same path serves new topics. Depends on T039, T041
- [X] T043 [US2] Edit `app/serializers/current_user_serializer.rb`: add a `team_accounts` list (id, username, is_manager, review_before_publish, category_ids) for teams the viewer writes or manages. The category ids are an addition to the contract's example so the composer can tell team categories apart. Depends on T011
- [X] T044 [US2] Update the current-user model's `Fields` interface and its type test for the `team_accounts` payload in the same change (CLAUDE.md, `.skills/discourse-writing-typescript`). Path resolved in T002
- [X] T045 [US2] Create `frontend/discourse/app/components/team-author-picker.gjs`: a "Me" and team choice, shown only in team categories, with the team's avatar when the team is chosen. Remember the last choice per topic in browser storage (A-03), with no server record. Use ui-kit primitives (`d-native-select`, `d-user-avatar`) and sentence-case translatable strings
- [ ] T046 [US2] Integrate the picker: `frontend/discourse/app/components/composer-actions.gjs` places the picker, and `frontend/discourse/app/components/composer-body.js` sends `as_team_account_id` on submit. On a 403 `no_longer_team_member` response, keep the typed text and show the message (US2 scenario 8). Depends on T045
- [X] T047 [US2] Add client strings for the author label, "Me", the team option and the removed-writer message to `config/locales/client.en.yml`, with placeholders and sentence case
- [X] T048 [P] [US2] Create `frontend/discourse/tests/integration/components/team-author-picker-test.gjs`: shows "Me" and the team in a team category, hides the choice in a non-team category, and shows the team avatar when the team is chosen

**Checkpoint**: US1 and US2 both pass. Writers can post as the team from their own session.

---

## Phase 5: User Story 3 - Team members edit team posts (Priority: P2)

**Goal**: Any writer or manager of a team can edit any post published under the team account. Edits follow the team's edit rules, and the post history records the writer who made each change.

**Independent Test**: Publish a team post as writer A. Sign in as writer B of the same team, edit the post and save. Verify the edit is saved as the team account and that the post history records writer B as the editor (spec.md US3, quickstart Scenario 3).

### Tests for User Story 3 ⚠️

- [X] T049 [US3] Add examples to `spec/lib/guardian/team_account_guardian_spec.rb` for `can_edit_team_post?` and `can_see_team_writers?`: a writer or manager of the team can edit; a non-member cannot; a locked post cannot; a closed edit window cannot; a post no longer in a team category can still be edited (FR-023). Depends on T035
- [X] T050 [US3] Add the edit examples to `spec/requests/posts_controller_team_spec.rb`: another writer's edit is saved as the team; the editor is the writer; the revision records the writer; the raw text loaded is the stored text (FR-021); a locked post or closed window returns 403; the edit is saved without review (FR-030). Same file as T038, so add after it
- [X] T051 [P] [US3] Create `spec/serializers/post_serializer_team_spec.rb` covering the "written by" field: shown to managers and staff, hidden from ordinary community members (FR-042), and the revision writer shown only to managers and staff (FR-043)

### Implementation for User Story 3

- [X] T052 [US3] Edit `lib/guardian/team_account_guardian.rb`: add `can_edit_team_post?(post)` (attribution row exists, `can_post_as_team?` for its team, and `Guardian.new` is not used; call `team_account.guardian.can_edit_post?(post)`) and `can_see_team_writers?(team)` (live owner or staff). Contracts §1; research.md D8 and D12
- [X] T053 [US3] Edit `app/controllers/posts_controller.rb` update path: for team posts, authorise with `can_edit_team_post?` and call `PostRevisor#revise!(writer, fields, guardian: team_account.guardian)` (research.md D8). Do not route the edit to review (FR-030). Depends on T052
- [X] T054 [US3] Verify the revision editor (research.md risk 2) by reading `lib/post_revisor.rb` and `app/models/post_revision.rb`. If the post history shows only the post's author, record the writer per revision (for example through the attribution row or a revision-level field) so T050 passes. Record the result in research.md risk 2
- [X] T055 [US3] Edit `app/serializers/post_serializer.rb` to add the written-by field, shown only when `can_see_team_writers?` is true. Edit `app/serializers/post_revision_serializer.rb` to add the revision writer on the same rule (FR-042, FR-043). Path resolved in T002
- [X] T056 [US3] Preload team post attributions in the topic post stream so loading a topic adds one query, not one per post (plan.md Performance Goals). Path resolved in T002 (topic view or post stream code)
- [X] T057 [US3] Create `frontend/discourse/app/components/post/team-written-by.gjs` as a template-only component, rendered only when the post payload includes the writer. No backing class (CLAUDE.md)
- [X] T058 [US3] Show the Edit control on team posts for writers and managers of that team, through the existing post menu (path resolved in T002). The editor loads the stored raw text through the existing post raw endpoint (FR-021). Do not use `innerHTML` (CLAUDE.md)
- [X] T059 [P] [US3] Show the writer for each revision to managers and staff in the post history view (path resolved in T002)

**Checkpoint**: US3 passes. Team posts can be edited by any writer or manager, and attribution is visible only to managers and staff.

---

## Phase 6: User Story 4 - Manager switches the browser into the team account (Priority: P2)

**Goal**: A team manager switches their browser to the team account to work its inbox and settings, then switches back. The switched session follows the normal session rules and ends when the manager is removed as an owner.

**Independent Test**: As a manager, switch to the team account, verify the banner and the team's identity, read a team personal message and reply to it, then switch back and verify the browser is signed in as the manager again (spec.md US4, quickstart Scenario 4).

### Tests for User Story 4 ⚠️

- [X] T060 [P] [US4] Create `spec/models/user_auth_token_team_switch_spec.rb`. Cover: `UserAuthToken#user` returns the team when switched and the manager is a live owner; it returns the manager once ownership is removed, on the next request (FR-037); a token with no switch makes no extra query; `impersonated_user_id`, `impersonation_expires_at` and `is_impersonating` are unaffected; the switched session expires under the normal lifetime and remember-me rules (FR-035)
- [X] T061 [P] [US4] Create `spec/services/team_accounts/switch_spec.rb` and `spec/services/team_accounts/switch_back_spec.rb`. Cover: a writer gets `permission_denied`; a suspended or silenced team gets `team_suspended`; switching to another team clears the first switch (edge case); switch-back with no switch gets `not_switched`; UserHistory entries are written
- [X] T062 [P] [US4] Create `spec/requests/team_accounts_controller_spec.rb` (switch part). Cover: switch returns 200 with the team body; a writer gets 403; a suspended team gets 422; switch-back returns 204; switch-back with no switch returns 404; both return 404 when the feature is off
- [X] T063 [US4] Add examples to `spec/lib/guardian/team_account_guardian_spec.rb` for `can_switch_to_team?`: an owner can, and a writer cannot (FR-032). Same file as T049, so add after it
- [X] T064 [P] [US4] Create `spec/requests/team_switch_actions_spec.rb`. While switched, a personal message reply, a preference change and an avatar change are recorded against the team account (FR-033)

### Implementation for User Story 4

- [X] T065 [US4] Edit `app/models/user_auth_token.rb`: `#user` honours `switched_user_id` with the per-request owner check. Return the team account with `switched_by` set to the manager. Skip the check entirely when `switched_user_id` is null (plan.md Performance Goals). Cites: Switched session.`switched_user_id`. Depends on T007, T011
- [X] T066 [US4] Verify `lib/auth/default_current_user_provider.rb` reaches `UserAuthToken#user` on every request, and change it only if it does not (plan.md Source Code note)
- [X] T067 [US4] Edit `lib/guardian/team_account_guardian.rb`: add `can_switch_to_team?(team)` (live owner of the team group, not only a writer; FR-032)
- [X] T068 [US4] Edit `app/models/user_history.rb`: add the switch and switch-back action keys to the existing enum (research.md Repository facts, contracts §4)
- [X] T069 [US4] Create `app/services/team_accounts/switch.rb` as a `Service::Base` class (contracts §3). Guard `can_switch_to_team?`; refuse suspended or silenced teams with `team_suspended`; clear any existing switch on the token; set `switched_user_id` on the manager's own token (`user_id` stays the manager, FR-036); log the switch in UserHistory. Cites: Switched session.`switched_user_id`
- [X] T070 [US4] Create `app/services/team_accounts/switch_back.rb` as a `Service::Base` class. Clear `switched_user_id` on the token; return `:not_switched` if none is set; log the switch-back
- [X] T071 [US4] Create `app/controllers/team_accounts_controller.rb` with `switch` (200 with body) and `switch_back` (204, 404 when not switched). Return 404 when the feature is off
- [X] T072 [US4] Edit `config/routes.rb`: add `POST /team-accounts/:id/switch` and `DELETE /team-accounts/switch`
- [X] T073 [US4] Add the "started by [manager] through switching" label to the team's session list: server field in the session serialiser and the matching label in the session list UI (FR-036). Paths resolved in T002
- [X] T074 [US4] Edit `frontend/discourse/app/components/user-menu/menu.gjs`: add a "Switch to [team]" item for managers of each team only (FR-032). Switching calls the endpoint and reloads the current user
- [X] T075 [US4] Create `frontend/discourse/app/components/team-switch-banner.gjs` showing the team name and a switch-back control. Render it on every page through the application template (path resolved in T002), so it stays visible while switched (FR-034)
- [X] T076 [P] [US4] Create `frontend/discourse/tests/integration/components/team-switch-banner-test.gjs` covering the team name, the switch-back action and the banner being absent when not switched
- [ ] T077 [US4] Mobile switching (last phase; research.md risk 5): let the mobile app switch a manager into the team and connect the team's app through the existing user API key path, recording the connection against the team account (FR-032, FR-033). Files resolved in T002 (user API key model and controller). Depends on T069 and T070
- [ ] T078 [P] [US4] Create `spec/requests/user_api_keys_team_spec.rb` covering mobile switching: a manager can switch, a writer cannot, and a connected team app's actions are recorded against the team account. Depends on T077

**Checkpoint**: US4 passes on web. Mobile (T077, T078) is the least certain part and can ship later without blocking the web feature.

---

## Phase 7: User Story 5 - Team posts wait for manager approval when review is on (Priority: P2)

**Goal**: Managers can turn on "Review before publish". While it is on, new topics and replies that writers post as the team wait in the review queue. Managers and staff approve or reject them. Edits to published posts are not queued.

**Independent Test**: Turn on review for a team. As a writer, post a reply as the team. Verify it does not appear publicly, appears in the managers' review queue, and publishes under the team account only after a manager approves it (spec.md US5, quickstart Scenario 5).

### Tests for User Story 5 ⚠️

- [X] T079 [P] [US5] Create `spec/lib/new_post_manager_team_spec.rb`. Cover: a writer's post as the team with review on is queued with reason `:team_review`; a manager's post publishes immediately (FR-026); review off publishes; `:team_review` is checked before `:skip`; an edit to a published post is not queued (FR-030)
- [X] T080 [P] [US5] Create `spec/models/reviewable_queued_post_team_spec.rb`. Cover: approval publishes as the team at approval time (FR-027) and records the writer as attribution; rejection never publishes and notifies the writer, not the team (FR-028); silence and suspend are absent from the actions of a team-targeted item (D7); two approvals on the same item let only the first take effect and the second is refused (FR-029, research.md risk 4)
- [X] T081 [P] [US5] Create `spec/services/team_accounts/update_spec.rb`. Cover: a manager can change `review_before_publish`; a writer gets `permission_denied`; the change is logged (FR-046); turning review off leaves queued items in place (FR-031)
- [X] T082 [US5] Add examples to `spec/services/team_accounts/revert_spec.rb` (from T018): pending queued posts are rejected and their writers notified. Same file as T018, so add after it

### Implementation for User Story 5

- [X] T083 [US5] Edit `lib/new_post_manager.rb`: add the `:team_review` reason to `post_needs_approval?`, checked before `:skip`. It applies when the author is a team account, review is on, and the writer is not a manager of the team. The queued item uses the team as target and the writer as creator (research.md D7; Queued team post.`created_by_id`, `target_created_by_id`)
- [X] T084 [US5] Edit `app/models/reviewable_queued_post.rb`: on approval, record the team post attribution for the writer (`created_by`) when publishing as the team, so FR-018 holds for approved posts. Cites: Queued team post.`created_by_id`, Queued team post.`target_created_by_id`
- [X] T085 [US5] Edit `app/models/reviewable_queued_post.rb`: on rejection of a team-targeted item, notify `created_by` (the writer) instead of the team account (FR-028, A-09)
- [X] T086 [US5] Hide silence and suspend actions for items whose target is a team account in the reviewable actions builder (`app/models/reviewable.rb` or `app/models/reviewable_queued_post.rb`; confirm in T002) (research.md D7)
- [X] T087 [US5] Edit `app/services/staff_action_logger.rb`: add `log_team_account_review_change` (FR-046)
- [X] T088 [US5] Add the `review_before_publish` path to `app/services/team_accounts/update.rb` (from T026). Guard `can_manage_team?`; log with `log_team_account_review_change`. Depends on T087
- [X] T089 [US5] Extend `app/services/team_accounts/revert.rb` (from T025): reject the team's pending queued posts and notify their writers (edge case, research.md D14)
- [X] T090 [US5] Edit `app/serializers/team_account_serializer.rb`: add `has_no_managers` for admins, so admins can see teams where staff approve (A-08)
- [X] T091 [US5] Create `app/controllers/team_accounts_controller.rb` `update` action (`PUT /team-accounts/:id`, 200 with body; 403 for non-managers). Depends on T088
- [X] T092 [US5] Edit `config/routes.rb`: add `PUT /team-accounts/:id`
- [X] T093 [US5] Create `frontend/discourse/app/components/team-account/review-setting.gjs`: a FormKit toggle for "Review before publish", used on the group Team tab (T108). Strings in sentence case

**Checkpoint**: US5 passes. Queued posts are held until a manager or staff member decides, and the first decision wins.

---

## Phase 8: User Story 8 - Joining and leaving the team through group membership (Priority: P2)

**Goal**: Adding someone to the team group, or making them an owner, is how they join the team. Removing them removes them from it. Every membership feature the group already has keeps working for the team group.

**Independent Test**: Add a new person to the team group. Verify they are a writer after the next page load and can post as the team. Remove them and verify the team options disappear on their next page load (spec.md US8).

*Note*: US8 is placed here, ahead of US6 and US7, because it is P2 in spec.md. Its checks depend on live membership, which is built in T011 and T014. Most of its work is verification, not new code.

### Tests for User Story 8 ⚠️

- [X] T094 [P] [US8] Create `spec/lib/team_membership_spec.rb`. Cover: adding a member makes a writer; promoting to owner makes a manager (FR-009); approving a membership request, joining freely, and auto-joining by email domain each make a writer (FR-010); removing a member removes writer rights on the next request (FR-011, SC-006); removing an owner keeps writer rights while removing manager rights (US8 scenario 7); group history records owner promotion and demotion (FR-047)

### Implementation for User Story 8

- [X] T095 [US8] Verify, through `app/models/group_user.rb` and `app/services/group_action_logger.rb`, that owner promotion and demotion are recorded in the group's history (research.md D13 *Confirm*). If they are not, add the logging. Record the result in research.md D13
- [X] T096 [US8] Verify that no team permission check memoises membership: grep `lib/guardian/team_account_guardian.rb`, `app/models/user.rb` and `app/models/user_auth_token.rb` for memoisation of group lookups, and remove any found (FR-011, SC-006)

**Checkpoint**: US8 passes. Membership changes take effect on the next request, with no admin action.

---

## Phase 9: User Story 6 - Writers and managers see team notifications in their own menu (Priority: P3)

**Goal**: Writers and managers see a "Team" tab in their notification menu, listing the team account's notifications. Marking one read marks it read for the team, and team emails go only to the team's incoming address.

**Independent Test**: As a writer, have a reader reply to a team post. Verify the reply appears in the writer's Team tab with its title and excerpt, the unread count changes, and marking it read clears it for other members (spec.md US6, quickstart Scenario 6).

### Tests for User Story 6 ⚠️

- [X] T097 [P] [US6] Create `spec/requests/notifications_controller_team_spec.rb`. Cover: `GET /notifications.json?team_account_id=` returns the team's notifications for writers and managers (FR-038); others get 403 (US6 scenario 5); `PUT /notifications/mark-read.json` with `team_account_id` marks them read for everyone on the team and returns 204 (FR-039)
- [X] T098 [P] [US6] Create `spec/serializers/current_user_serializer_team_badge_spec.rb`. Cover: `unread_notifications` per team, and the badge total combining the viewer's own count with the team counts, computed in one query (FR-040)
- [X] T099 [P] [US6] Create `spec/models/notification_team_email_spec.rb`. Cover: a team notification email goes to the group's incoming email when one is set, is not sent when none is set, and is never sent to an individual writer (FR-041, research.md D11 *Confirm*)

### Implementation for User Story 6

- [X] T100 [US6] Edit `app/controllers/notifications_controller.rb`: accept `team_account_id` on the list and mark-read actions, and check `can_see_team_notifications?` (add it to `lib/guardian/team_account_guardian.rb` first, following T052's file) (FR-038, FR-039)
- [X] T101 [US6] Edit `app/serializers/current_user_serializer.rb`: add `unread_notifications` to each entry in `team_accounts` and add the team counts to the badge total, computed in one query over the viewer's teams (FR-040). Depends on T043
- [X] T102 [US6] Edit the notification email sender (path resolved in T002): route team notification emails to the group's `incoming_email` or send none; never send to individual writers (FR-041)
- [X] T103 [US6] Create `frontend/discourse/app/components/user-menu/team-notifications-list.js` listing the team's notifications with title and excerpt (escaped output, no `innerHTML`). Sibling of the existing notifications list
- [X] T104 [US6] Edit `frontend/discourse/app/components/user-menu/menu.gjs`: add the Team tab and the badge total including team unread counts. Mark-read sends `team_account_id`. Depends on T074 (same file)
- [X] T105 [P] [US6] Create `frontend/discourse/tests/integration/components/user-menu/team-notifications-list-test.gjs` covering the list, the badge count and mark-read

**Checkpoint**: US6 passes. Team notifications are visible to writers and managers only.

---

## Phase 10: User Story 7 - Team roster and attribution (Priority: P3)

**Goal**: The team group's page has a Team tab listing writers, managers, team categories, the review setting and recent team posts. Writer names appear only to managers and staff.

**Independent Test**: Publish team posts as two different writers. Verify that a manager sees "written by" against each, that an ordinary community member does not, and that the team's page lists both posts with their writers (spec.md US7, quickstart Scenario 7).

### Tests for User Story 7 ⚠️

- [X] T106 [P] [US7] Create `spec/requests/groups_controller_team_spec.rb` covering `GET /g/:group_name/team.json`. Cover: the body shape in contracts §4; writer names and the writers list omitted for ordinary viewers who can see the member list; full names for managers and staff; 404 when the group has no team account

### Implementation for User Story 7

- [X] T107 [US7] Edit `app/controllers/groups_controller.rb`: add the `team` action (`GET /g/:group_name/team.json`), visible to anyone who can see the member list, with writer data gated by `can_see_team_writers?` (FR-044). Path resolved in T002
- [X] T108 [US7] Edit `config/routes.rb`: add `GET /g/:group_name/team.json`
- [X] T109 [US7] Create `app/serializers/team_account_group_serializer.rb` for the response in contracts §4: writers, managers, categories, the review setting and recent team posts, with `writer` on posts gated by `can_see_team_writers?`
- [X] T110 [US7] Create the group Team tab: a route and template change (path resolved in T002) and `frontend/discourse/app/components/group/team-tab.gjs`. It lists writers, managers, team categories, the review setting (T093's component) and recent posts. Writer names are shown only to managers and staff (FR-044). Depends on T093
- [X] T111 [P] [US7] Create `frontend/discourse/tests/integration/components/group/team-tab-test.gjs` covering the list contents and that writer names are hidden from ordinary viewers

**Checkpoint**: US7 passes. The roster and attribution views match FR-042 to FR-044.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories, and the quickstart run.

- [X] T112 [P] Create `spec/requests/team_accounts_feature_flag_spec.rb`: every new endpoint returns 404 when `enable_team_accounts` is off (quickstart "Done when")
- [X] T113 Search the changed files for `Guardian.new` (use `user.guardian` instead, CLAUDE.md), for product names in core comments and docs (describe by mechanism instead, CLAUDE.md), and for `innerHTML` or triple-stash `{{{ }}}` in new templates
- [X] T114 [P] Check that every new client and server string is in the locale files, uses placeholders rather than split strings, and is in sentence case (CLAUDE.md, JavaScript and UI)
- [ ] T115 Run `pnpm lint:types` (confirm the script name in `frontend/discourse/package.json`) and fix type errors in the new `.ts` and `.gts` files and the current-user `Fields` change from T044
- [X] T116 Check for N+1 queries: the topic post stream attribution preload (T056) and the badge query (T101), using a query-count spec or `explain` (CLAUDE.md, Database)
- [ ] T117 Run the automated checks in quickstart.md (the `bin/rspec` and `bin/qunit` commands listed under "Automated checks") and record the results
- [ ] T118 Walk through quickstart.md Scenarios 1 to 8 and the edge cases on a local site, and record the outcome of each step in the quickstart file or in a note under `specs/001-team-accounts/`
- [ ] T119 Run `bin/lint --fix --recent` once all changes are in, and confirm the second run reports no changes (CLAUDE.md, Commands)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Start immediately
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. Priority order is US1 and US2 (P1), then US3, US4, US5 and US8 (P2), then US6 and US7 (P3)
- **Polish (Final Phase)**: Depends on the user stories it checks

### Mapping to plan.md's build phases

| plan.md build phase | Tasks in this file | Gate (plan.md) |
|---|---|---|
| 1. Data and rules | T004 to T016, T017 to T034 | US1 passes; refusal specs for every sign-in path |
| 2. Posting as the team | T035 to T048, T079 to T082 | US2 and US5 (review) pass |
| 3. Editing and attribution visibility | T049 to T059 | US3 and US7 (attribution) pass |
| 4. Switching (web) | T060 to T076 | US4 scenarios 1 to 8, except mobile |
| 5. Notifications and email | T097 to T105 | US6 passes |
| 6. Group Team tab and membership | T094 to T096, T106 to T111 | US7 and US8 pass |
| 7. Mobile switching | T077, T078 | US4 scenario 4 on the mobile app |

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. Nothing else depends on it except US5's revert extension (T089)
- **US2 (P1)**: Starts after Foundational. Uses the conversion from US1 in its end-to-end check, but its code does not depend on US1 services
- **US3 (P2)**: Depends on US2 (attribution rows and the posting path)
- **US4 (P2)**: Depends on Foundational only (the switch column and `User#team_account?`). Mobile (T077, T078) comes last
- **US5 (P2)**: Depends on US2 (posting path) and US1 (update service, team account serializer)
- **US8 (P2)**: Depends on Foundational only (live membership)
- **US6 (P3)**: Depends on US2 (posting path, current-user payload)
- **US7 (P3)**: Depends on US3 (attribution visibility) and US5 (review setting component, T093)

### Within Each User Story

- Tests (if included) come first and should fail before the implementation
- Models before services; services before controllers; controllers before routes
- Backend before the frontend that calls it
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup: T002 and T003 can run together
- Foundational: T009, T010 and T015 can run together with T008 and T011
- US1: T017 to T020 (tests) can run together; T023, T033 and T034 can run alongside their neighbours
- US2 to US8 can run in parallel by different developers after Foundational. US3 and US5 both wait on US2

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Create spec/services/team_accounts/convert_spec.rb"               (T017)
Task: "Create spec/services/team_accounts/revert_spec.rb"                (T018)
Task: "Create spec/requests/admin/team_accounts_controller_spec.rb"      (T019)
Task: "Create spec/requests/session_controller_team_spec.rb"             (T020)

# Launch the sign-in gate and admin frontend in parallel once the services exist:
Task: "Add the team account refusal to OmniAuth and SSO paths"           (T023)
Task: "Create the revert control component"                              (T033)
Task: "Create team-account-convert-test.gjs"                             (T034)
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1 (convert and sign-in refusal)
4. Complete Phase 4: User Story 2 (post as the team)
5. **STOP and VALIDATE**: Quickstart Scenarios 1 and 2. Both are P1 in spec.md, and US1 alone delivers no posting value, so the MVP is US1 plus US2 rather than US1 alone

### Incremental Delivery

1. Setup and Foundational: foundation ready
2. US1 and US2: conversion and posting (MVP, behind the beta flag)
3. US3 and US5: editing and review (review is the regulated-brand requirement, G4)
4. US4 on web, then US8: switching and membership
5. US6 and US7: notifications and roster
6. US4 mobile (T077, T078): last, and can be dropped without blocking the rest
7. Polish

### Parallel Team Strategy

After Foundational is complete:
- Developer A: US1, then US4
- Developer B: US2, then US3 and US5
- Developer C: US8, then US6 and US7

---

## Notes

- [P] tasks are different files with no dependency on an incomplete task
- [Story] labels map each task to a user story for traceability
- Tests come before implementation within each story. Confirm they fail first
- Path markers *(confirm)* are resolved by T002. Update the affected tasks if the resolved path differs
- Commit after each task or logical group, following the repository's commit rules
- Stop at any checkpoint to validate that story on its own
- Avoid: edits to the same file in parallel (for example `lib/guardian/team_account_guardian.rb`, `app/controllers/posts_controller.rb`, `frontend/discourse/app/components/user-menu/menu.gjs`, `config/routes.rb`, `app/services/staff_action_logger.rb`); those tasks are sequenced in the order listed
