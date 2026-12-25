# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. `quickstart.md` ("Automated checks") states that the specs are created in tasks, and `plan.md` lists the spec files to add. Test tasks are written before the implementation they cover in each phase.

**Organization**: Tasks are grouped by user story (priority order from spec.md) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US8)
- Paths are relative to the repository root. Citations of the form `data-model.md` `table.field` name the canonical field definition.

## Path Conventions

Discourse core, per `plan.md` "Source Code": Rails under `app/`, `lib/`, `db/`, `config/`, `spec/`; Ember under `frontend/discourse/app/` and `frontend/discourse/tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Close the open items the plan hands to tasks, and load the repository skills before writing code.

- [X] T001 Enumerate every authentication entry point with `rg` (password login in `app/controllers/session_controller.rb`; email login link; OmniAuth and social callbacks under `lib/auth/` and `app/controllers/`; DiscourseConnect in `lib/discourse_connect_base.rb` and its controller). Append the list to `specs/001-team-accounts/research.md` §6 so that no entry point is missed (FR-004, research §6 open item)
- [X] T002 Read `.skills/discourse-migration/`, `.skills/discourse-upcoming-changes/`, `.skills/discourse-site-settings/`, `.skills/discourse-service-authoring/` and `.skills/discourse-writing-rspec-tests/` before writing the files they cover (plan Constitution Check)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data layer, settings, the shared guardian and the conversion service. Every user story reads these. Conversion is placed here because `spec.md` (User Story 2) names it the prerequisite for every other story. The admin HTTP surface and the sign-in refusal stay in User Story 2.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Create migration `db/migrate/<timestamp>_create_team_accounts.rb` with the four new tables, their foreign keys and indexes, following `.skills/discourse-migration/`. Fields and constraints per `data-model.md` `team_accounts.user_id` (not null, unique, FK users), `team_accounts.group_id` (nullable, unique, FK groups, on delete nullify), `team_accounts.review_before_publish` (not null, default false), `team_accounts.converted_by_user_id` (not null, FK users); `team_account_categories.team_account_id` (not null, FK, cascade) and `team_account_categories.category_id` (not null, FK, cascade); `team_post_attributions.post_id` (not null, unique, FK, cascade), `team_post_attributions.team_account_id` (not null, FK, cascade), `team_post_attributions.writer_user_id` (nullable, FK users, nullify); `team_account_switches.user_auth_token_id` (not null, unique, FK, cascade), `team_account_switches.master_user_id` (not null, FK users), `team_account_switches.team_account_id` (not null, FK, cascade). Indexes as listed under each table in `data-model.md`. `team_account_switches` takes its primary key from `user_auth_tokens.id` as `data-model.md` `team_account_switches.id` requires, matching `db/migrate/` for `anonymous_mode_sessions`
- [X] T004 [P] Create `TeamAccount` in `app/models/team_account.rb`: `belongs_to :user`, optional `belongs_to :group`, `belongs_to :converted_by` (User), `has_many :categories` through `team_account_categories`. Validate group uniqueness with a readable error (message key added in T008). Add derived readers `active?` (group present), `writer?(user)` and `manager?(user)` that read `group_users` for the team group, with `owner` for managers (research §4). Constraints per `data-model.md` `team_accounts.user_id`, `team_accounts.group_id` and `team_accounts.converted_by_user_id`. The cap is not a model validation; it is enforced in T012 (`data-model.md` Validations)
- [X] T005 [P] Create `TeamAccountCategory` in `app/models/team_account_category.rb`: `belongs_to :team_account`, `belongs_to :category`. Constraints per `data-model.md` `team_account_categories.team_account_id` and `team_account_categories.category_id`; a category may back several teams (`data-model.md` notes)
- [X] T006 [P] Create `TeamPostAttribution` in `app/models/team_post_attribution.rb`: `belongs_to :post`, `belongs_to :team_account`, optional `belongs_to :writer` (User). Constraints per `data-model.md` `team_post_attributions.post_id`, `team_post_attributions.team_account_id` and `team_post_attributions.writer_user_id`
- [X] T007 [P] Create `TeamAccountSwitch` in `app/models/team_account_switch.rb`: `belongs_to :user_auth_token`, `belongs_to :master` (User), `belongs_to :team_account`. Model the session-exchange shape on `app/models/anonymous_mode_session.rb`. Constraints per `data-model.md` `team_account_switches.user_auth_token_id`, `team_account_switches.master_user_id` and `team_account_switches.team_account_id`
- [X] T008 [P] Add `team_accounts_enabled` as an upcoming change in `config/site_settings.yml` (default off; promoted to on at 2027.4, FR-008, research §2) and `team_accounts_max_count` as an integer setting with default 10 (FR-007). Add their descriptions, the readable group-uniqueness message and the other `team_accounts.*` keys to `config/locales/server.en.yml`. Follow `.skills/discourse-upcoming-changes/` and `.skills/discourse-site-settings/`
- [X] T009 Add `User` associations in `app/models/user.rb`: `has_one :team_account` (keyed on `user_id`) and `team_account?`. Depends on T004
- [X] T010 [P] Add `has_one :team_account` to `app/models/group.rb` without a `dependent:` option. The database nullifies `team_accounts.group_id` on group delete (research §16; `data-model.md` `team_accounts.group_id`)
- [X] T011 Create `lib/guardian/team_account_guardian.rb` and include it in `lib/guardian.rb`. Expose `can_act_for_team_account?(team_account)` (writer or manager, team active), `can_manage_team_account?` (owner or staff), `can_see_team_post_writer?` (manager or staff), `can_switch_to_team_account?` (manager, team active), and `can_edit_team_post?(post)`. Every check reads the current `group_users` rows; do not cache (spec Assumptions "next page load"). Depends on T004 and T009
- [X] T012 Create `TeamAccounts::Convert` in `app/services/team_accounts/convert.rb` as a `Service::Base` (per `.skills/discourse-service-authoring/`). Validate: the user is not a staff-only system user and not already a team account; the group does not already back a team; the count is below `team_accounts_max_count`, checked under a row lock inside the transaction (`data-model.md` Validations, FR-005, FR-007). Effects: remove password and second factors, replace the email with the team group's incoming address or the existing no-reply placeholder, end all sessions, create the `team_accounts` row and its `team_account_categories` rows, write a `StaffActionLogger` entry (FR-001 to FR-003, SC-008). Keep id, username, badges, trust level, group memberships and posts unchanged (FR-002). Depends on T004 to T008
- [X] T013 [P] Add fabricators in `spec/fabricators/` for a team account (with its group, one writer and one manager), team account categories, post attributions and team account switches, following `.skills/discourse-writing-rspec-tests/`

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Writer replies and starts topics as the team (Priority: P1) 🎯 MVP

**Goal**: A team writer or manager chooses the team as author in the composer; the post is created as the team account, with the writer recorded.

**Independent Test**: With a converted team account (created by the Phase 2 service in test setup) and one writer in its group, the writer opens a topic in a team category, selects the team in the author picker and posts. The post is authored by the team, the team's post count rises, and the writer is not shown as author.

### Tests for User Story 1

- [X] T014 [P] [US1] Write `spec/lib/guardian/team_account_guardian_spec.rb` covering writer, manager, non-member and a team with no group, for `can_act_for_team_account?` and `can_manage_team_account?` (FR-043, FR-009)
- [X] T015 [P] [US1] Write `spec/lib/post_creator_team_account_spec.rb`: the team user is the post author, the writer is `acting_user`, the team's post count rises, the writer is not the author, a `team_post_attributions` row is written in the same transaction, and the notification is sent from the team account (FR-016, FR-018)
- [X] T016 [P] [US1] Write `spec/requests/posts_controller_team_account_spec.rb`: 201 for writer and manager; 403 for a non-member; 403 with no post created when the writer is removed mid-compose; 403 when the team has no group; a team post outside team categories is accepted (FR-015); a team that has hit its own rate limit gets the team's message, not the writer's (FR-017, edge cases)
- [X] T017 [P] [US1] Write `frontend/discourse/tests/integration/components/team-accounts/composer-author-picker-test.gjs`: picker offers "Me" and the team in team categories only; no team option for non-members; the team's avatar and name show in the composer header when selected; the last author chosen in a topic is the default on the next reply there (FR-014, FR-019)

### Implementation for User Story 1

- [X] T018 [US1] Accept an optional `team_account_id` on post create in `app/controllers/posts_controller.rb`. Resolve it through `TeamAccount`, require `user.guardian.can_act_for_team_account?`, and answer 403 otherwise (contract "Posting as the team"). Depends on T011
- [X] T019 [US1] In `lib/post_creator.rb`, when a team author is requested: create the post with the team user as author and the writer as `acting_user`, use the team user's guardian, and write the `team_post_attributions` row (`team_post_attributions.post_id`, `team_post_attributions.team_account_id`, `team_post_attributions.writer_user_id`) in the same transaction. Re-check writer membership inside the transaction so a removal mid-compose leaves no partial post (FR-016, FR-018, FR-043). Depends on T006 and T018
- [X] T020 [US1] Verify that the team user's post rate limits and slow mode apply through `PostCreator` (FR-017), and add the team-scoped refusal messages under `team_accounts.*` in `config/locales/server.en.yml`. Depends on T019
- [X] T021 [US1] Build the author picker in `frontend/discourse/app/components/composer/` from ui-kit primitives (`d-*`), offering "Me" and the team only when the topic's category is a team category for the current user. Show the team avatar and name in the composer header. Send `team_account_id` with the create-post request. Remember the last author per user and topic in the draft state, client-side (research §17, FR-019)
- [X] T022 [US1] Extend `app/serializers/current_user_serializer.rb` with the caller's teams as writer or manager, with each team's `category_ids`, so the composer can decide when to offer the picker. Update the current user model's `Fields` interface and its type test in the same change (CLAUDE.md "Model types follow the server")

**Checkpoint**: User Story 1 works alone: a writer posts as the team and the team's counters move.

---

## Phase 4: User Story 2 - Admin converts an existing account into a team account (Priority: P1)

**Goal**: An admin converts an account to a team account, reverts it, and the converted account cannot sign in by any method.

**Independent Test**: An admin converts an account with posts, a staff badge and group memberships. The identity and history are unchanged, the password and second factors are gone, and every sign-in route refuses the account.

### Tests for User Story 2

- [X] T023 [P] [US2] Write `spec/services/team_accounts/convert_spec.rb`: identity unchanged (FR-002); password and second factors removed; sessions ended; email replaced by incoming address or placeholder (FR-003); a second conversion to the same group refused (FR-005); refused at the cap, including two concurrent conversions (FR-007); staff-only system user refused; `StaffActionLogger` entry written (SC-008)
- [X] T024 [P] [US2] Write `spec/services/team_accounts/revert_spec.rb`: the `team_accounts` row is deleted; categories are removed; switch rows are removed; the account has no password; the response flags `password_reset_required` (FR-006); `StaffActionLogger` entry written. Attribution rows are removed by the cascade in `team_post_attributions.team_account_id` (see Notes)
- [X] T025 [P] [US2] Write `spec/requests/admin/team_accounts_controller_spec.rb`: POST returns 201 with the contract body; 422 for already a team account, group already in use, and at the cap; DELETE returns 200 with `password_reset_required`; 403 for non-admins; 404 when `team_accounts_enabled` is off (contract "Admin")
- [X] T026 [P] [US2] Write `spec/requests/session_controller_team_account_spec.rb` (plus the OmniAuth and DiscourseConnect specs listed in T001): password login, email login link, social login and SSO each refuse a team account with the same response a suspended account gets (FR-004)
- [X] T027 [P] [US2] Write `spec/models/team_account_spec.rb`: a duplicate group is rejected with the readable message; deleting the group leaves the row with `group_id` null and the team inactive (research §16, spec edge case)
- [X] T028 [P] [US2] Write `frontend/discourse/tests/acceptance/team-accounts/admin-convert-test.js`: the convert action is absent when `team_accounts_enabled` is off (scenario 7) and present when on

### Implementation for User Story 2

- [X] T029 [US2] Create `app/controllers/admin/team_accounts_controller.rb` with `create` (POST) and `destroy` (DELETE) and add the routes in `config/routes.rb`, per `contracts/team-accounts-http.md`. Respond 404 when the feature is off. Depends on T012
- [X] T030 [US2] Create `TeamAccounts::Revert` in `app/services/team_accounts/revert.rb` as a `Service::Base`: delete the `team_accounts` row, let the cascades remove its categories and switch rows, turn the user into a normal account with no password, write a `StaffActionLogger` entry, and return `password_reset_required`. Also update `specs/001-team-accounts/contracts/team-accounts-http.md`, whose line "attributions are kept" is superseded by the cascade (see Notes). Depends on T012
- [X] T031 [US2] Refuse team accounts at every authentication entry point listed in T001 (FR-004), using a single `User` predicate, and return the same response used for suspended accounts. Depends on T001 and T009
- [X] T032 [US2] Build the admin "Convert to team account" modal (group select, categories, FormKit) and the revert flow, which prompts for a new email and sends a password reset (FR-006), in `frontend/discourse/app/components/team-accounts/`. Gate both on `siteSettings.team_accounts_enabled`. Follow `.skills/discourse-admin-ui/` and `docs/developer-guides/docs/03-code-internals/22-form-kit.md`. Depends on T029

**Checkpoint**: User Stories 1 and 2 work together. Conversion and posting are testable end to end.

---

## Phase 5: User Story 3 - Staffing the team through the group (Priority: P1)

**Goal**: Team writers and managers are the team group's members and owners. Membership changes apply on the next page load and are logged.

**Independent Test**: A manager adds a member, who gains writer access on next load. The manager promotes that member, who gains manager access. The manager removes them, and all team access is gone.

### Tests for User Story 3

- [X] T033 [P] [US3] Write `spec/requests/team_accounts/membership_access_spec.rb`: adding a member gives writer access on next request; making them an owner gives manager access; removal drops the author option, the Edit option and the switch (FR-011, SC-005); demotion keeps writer access and drops manager access (scenario 4)
- [X] T034 [P] [US3] Write `spec/requests/groups_controller_team_group_spec.rb`: membership requests, "allow users to join and leave freely" and automatic membership by email domain behave as for any group, and new members become writers (FR-010)
- [X] T035 [P] [US3] Write `spec/lib/team_group_history_spec.rb`: each addition, removal, promotion and demotion in the team group is recorded in group history with its actor (FR-013, SC-008)

### Implementation for User Story 3

- [X] T036 [US3] Confirm in `lib/guardian/group_guardian.rb` that team managers (group owners) can add and remove members and promote or demote them through the existing group pages (FR-012). Change the guardian only if that check fails. Do not add a team membership list (FR-009). Depends on T011

**Checkpoint**: Staffing works through the group alone. No new membership store exists.

---

## Phase 6: User Story 4 - Writers edit the team's posts (Priority: P2)

**Goal**: Writers and managers edit any team post through the team account's edit rules. The revision records the writer.

**Independent Test**: A writer who did not write a team post edits it, sees the change, and the revision history names the writer as editor.

### Tests for User Story 4

- [X] T037 [P] [US4] Write `spec/lib/guardian/post_guardian_team_spec.rb`: writers and managers can edit any team post; non-members cannot; a locked or out-of-window post is refused with the team account's rule; a post in a non-team category is still editable (FR-020, FR-021, scenarios 3 to 5)
- [X] T038 [P] [US4] Write `spec/lib/post_revisor_team_spec.rb`: the revision's `user_id` is the writer (FR-022); a small edit inside the grace period by a second writer folds in without a new revision (research §10 open item; spec US5 scenario 6)
- [X] T039 [P] [US4] Write `spec/requests/posts_controller_team_edit_spec.rb`: a writer's edit publishes at once and is not queued (FR-029); raw text returned only to team writers and managers (FR-023); a concurrent edit gets the existing 409 (edge case)
- [X] T040 [P] [US4] Write `frontend/discourse/tests/integration/components/team-accounts/team-post-edit-test.gjs`: Edit appears only for writers and managers; the composer loads raw text for them (scenarios 1 and 5)

### Implementation for User Story 4

- [X] T041 [US4] Extend `can_edit_post?` in `lib/guardian/post_guardian.rb` so that team writers and managers pass, evaluated with the team account's edit rules (FR-020, FR-021). Depends on T011 and T037
- [X] T042 [US4] Adjust `lib/post_revisor.rb` only if the grace-period and last-editor checks in `should_create_new_version?` and `grace_period_edit?` fail T038 (research §10). Record in the commit whether a change was needed. Depends on T038
- [X] T043 [US4] In `app/controllers/posts_controller.rb`, route team post edits through `PostRevisor#revise!` with the writer as editor, so `PostRevision.user_id` is the writer (FR-022). Depends on T041
- [X] T044 [US4] Return the `raw` field of a team post only to team writers and managers in `app/serializers/post_serializer.rb` (FR-023). T082 edits the same file; run them in sequence. Depends on T043
- [X] T045 [US4] Show the Edit option on team posts for team writers and managers and load raw text in the composer, in `frontend/discourse/app/components/post/` and the composer edit path (FR-020, FR-023)

**Checkpoint**: Team posts can be maintained by any writer or manager.

---

## Phase 7: User Story 5 - Review before publish (Priority: P2)

**Goal**: With review on, writers' team posts wait in the review queue. Managers and staff approve or reject them. Approval publishes under the team account.

**Independent Test**: With review on, a writer posts as the team. The reply is hidden and queued under the writer's name. A manager approves it and it then appears under the team name with the approval time.

### Tests for User Story 5

- [X] T046 [P] [US5] Write `spec/lib/post_creator_review_spec.rb`: a writer's team post with review on becomes a `ReviewableQueuedPost` with `created_by` the writer and `target_created_by` the team; a manager's post publishes at once (FR-025, FR-026); turning review off leaves the queue unchanged (FR-030)
- [X] T047 [P] [US5] Write `spec/models/reviewable_queued_post_team_spec.rb`: approval publishes as the team at approval time with the writer kept (FR-028); approval refused with a message and the post still queued when the topic is closed or the team lacks permission (scenario 8); rejection notifies the writer (scenario 4); writers cannot approve or reject (FR-027, scenario 5)
- [X] T048 [P] [US5] Write `spec/services/team_accounts/update_settings_spec.rb`: managers and staff can change categories and the review setting; writers and non-members are refused (FR-012, FR-024); a review-setting change writes a `StaffActionLogger` entry (SC-008)
- [X] T049 [P] [US5] Write `frontend/discourse/tests/integration/components/team-accounts/team-settings-test.gjs`: the review toggle and category field show on the Team tab for managers and staff and save through the form

### Implementation for User Story 5

- [X] T050 [US5] Create `TeamAccounts::UpdateSettings` in `app/services/team_accounts/update_settings.rb` as a `Service::Base`: replace the team's category rows (`team_account_categories.category_id`) and set `team_accounts.review_before_publish` (FR-012, FR-024). Authorise with `can_manage_team_account?`. Write the `StaffActionLogger` entry for the review setting. Depends on T012
- [X] T051 [US5] Add `update` (PUT) to `app/controllers/team_accounts_controller.rb` and its route in `config/routes.rb` (contract "Update the team's settings"). Depends on T050
- [X] T052 [US5] In `lib/post_creator.rb`, route a writer's team post to `ReviewableQueuedPost` when review is on, via the path `ReviewablePost.queue_for_review_if_possible` uses, with `created_by` the writer and `target_created_by` the team (research §9, FR-025, FR-026). Managers bypass the queue. Depends on T019
- [X] T053 [US5] Update `app/models/reviewable_queued_post.rb` so approval calls `PostCreator` with the team account's guardian, keeps the writer on the reviewable, and writes attribution at approval (FR-028). Refuse approval for writers and for anyone not a manager or staff (FR-027) through the reviewable guardian. Depends on T052
- [X] T054 [US5] Show the submitting writer on each queued team post and hide approve and reject from writers in the review queue UI (FR-027). Locate the queued-post component with `rg` under `frontend/discourse/app/components/`
- [X] T055 [US5] Create the Team tab shell on the group page in `frontend/discourse/app/components/team-accounts/team-tab.gjs`, visible to managers and staff, with the review toggle and category form (FR-024). Use ui-kit `d-*` and FormKit. Depends on T051

**Checkpoint**: Review before publish works for regulated sites. Team posts stay hidden until approved.

---

## Phase 8: User Story 6 - Manager switches the browser into the team account (Priority: P2)

**Goal**: A manager's browser can act as the team account, with a banner and a switch back. The switched session ends if the manager leaves the team.

**Independent Test**: A manager switches, replies to a team personal message, changes the team avatar, and switches back. The banner shows throughout and disappears on switch back.

### Tests for User Story 6

- [X] T056 [P] [US6] Write `spec/models/team_account_switch_spec.rb`: the exchange keeps the login row and its device identity; `user_auth_token_id` is unique; the switch row cascades away when the login ends (FR-034)
- [X] T057 [P] [US6] Write `spec/services/team_accounts/switch_spec.rb` and `spec/services/team_accounts/switch_back_spec.rb`: only managers may switch (FR-031); writers and no-group teams are refused; switching back restores the manager's own account and removes the row (FR-033)
- [X] T058 [P] [US6] Write `spec/lib/auth/default_current_user_provider_team_switch_spec.rb`: a switched session resolves to the team account; it ends on the next request after the manager is removed from the group (FR-011, scenario 7); its lifetime is the login's, not impersonation expiry (FR-034)
- [X] T059 [P] [US6] Write `spec/requests/team_account_switches_controller_spec.rb` per the contract's "Switching" section, including the `team_account_switch` payload on the current user
- [X] T060 [P] [US6] Extend the existing sessions-list request spec so the team account's list shows "signed in by [manager] via switching" for a switched session (FR-035)
- [X] T061 [P] [US6] Write `spec/requests/team_account_switched_actions_spec.rb`: while switched, the manager reads and replies to team personal messages, changes team preferences and avatar, and creates a user API key owned by the team account (FR-032)
- [X] T062 [P] [US6] Write `frontend/discourse/tests/acceptance/team-accounts/switching-test.js`: "Switch to" appears in the user menu for managers only (FR-031); the banner shows on every page while switched (FR-033); switching back clears it

### Implementation for User Story 6

- [X] T063 [US6] Create `TeamAccounts::Switch` in `app/services/team_accounts/switch.rb`: exchange the current login token into a successor and create the `team_account_switches` row (`team_account_switches.user_auth_token_id`, `team_account_switches.master_user_id`, `team_account_switches.team_account_id`), modelled on `AnonymousModeSession.exchange!` (research §5). Authorise with `can_switch_to_team_account?`. Depends on T007 and T011
- [X] T064 [US6] Create `TeamAccounts::SwitchBack` in `app/services/team_accounts/switch_back.rb`: remove the switch row and return the session to `master_user_id`. Depends on T063
- [X] T065 [US6] Create `app/controllers/team_account_switches_controller.rb` with switch and switch-back actions and their routes in `config/routes.rb` (contract "Switching"). Depends on T063 and T064
- [X] T066 [US6] In `app/models/user_auth_token.rb`, resolve `user` to the team account when a switch row exists, the same way it resolves `impersonated_user`. Keep admin impersonation unchanged (spec Assumptions). Depends on T007
- [X] T067 [US6] In `lib/auth/default_current_user_provider.rb`, when the master user no longer passes `can_switch_to_team_account?` on the team, delete the switch row and serve the master's own account (FR-011, scenario 7). Depends on T066
- [X] T068 [US6] Add `team_account_switch` to `app/serializers/current_user_serializer.rb` while a session is switched (contract "Switched-session banner data"). Update the current user model's `Fields` and its type test in the same change. Depends on T066
- [X] T069 [US6] Add the managers-only "Switch to" item to `frontend/discourse/app/components/user-menu/` and the switched banner "You are working as [team] — Switch back" in `frontend/discourse/app/components/team-accounts/switch-banner.gjs`, modelled on `frontend/discourse/app/components/impersonation-notice.gjs`. Use translated strings with placeholders. Depends on T065 and T068

**Checkpoint**: Managers can run the team's inbox and settings from the switched session.

---

## Phase 9: User Story 7 - Team notifications in the writer's own menu (Priority: P2)

**Goal**: Writers and managers see a Team tab in the notification menu. Reading a team notification reads it for the team. The badge sums personal and team unread counts.

**Independent Test**: A community member mentions the team. A writer sees it in the Team tab, marks it read, and it is read for the team account.

### Tests for User Story 7

- [X] T070 [P] [US7] Write `spec/requests/notifications_controller_team_spec.rb`: `team_account_id` returns the team's notifications for writers and managers and an empty list for non-members (scenario 3); mark-read with `team_account_id` reads them for the team (FR-037); the unread count sums personal and team unread (FR-038)
- [X] T071 [P] [US7] Write `spec/jobs/team_notification_email_spec.rb`: a team notification email goes to `groups.incoming_email` when set, otherwise to the team account's email (FR-039). Locate the existing notification-email spec and add to it if one exists
- [X] T072 [P] [US7] Write `frontend/discourse/tests/integration/components/team-accounts/notification-team-tab-test.gjs`: the Team tab lists team notifications with title and excerpt; the badge shows the combined count (scenarios 1 and 4)

### Implementation for User Story 7

- [X] T073 [US7] In `app/controllers/notifications_controller.rb`, accept `team_account_id` on index and mark-read, guarded by `can_act_for_team_account?`. Return an empty list to non-members (contract "Notifications"). Depends on T011
- [X] T074 [US7] Add team unread counts for the teams a user belongs to to the personal unread count (FR-038). Locate the count with `rg unread_notifications app lib`. Depends on T073
- [X] T075 [US7] Route team notification emails to the team group's incoming address, falling back to the team account's email (FR-039). Locate the send path with `rg incoming_email app/jobs lib`. Depends on T012
- [X] T076 [US7] Add the Team tab to the notification menu component under `frontend/discourse/app/components/`, with the combined badge. Use ui-kit primitives. Depends on T073

**Checkpoint**: Team mentions reach whichever writer is online.

---

## Phase 10: User Story 8 - Who wrote this? Attribution for the team (Priority: P3)

**Goal**: Managers and staff see "written by" under team posts and the writers on the team's Team tab. Community members and writers who are not managers do not.

**Independent Test**: A writer posts as the team. A manager sees "written by" and the writer in recent posts on the Team tab. A community member sees no writer name.

### Tests for User Story 8

- [X] T077 [P] [US8] Write `spec/serializers/post_serializer_team_spec.rb`: `team_written_by` appears for managers and staff only (FR-040, scenarios 1 and 2)
- [X] T078 [P] [US8] Write `spec/requests/team_accounts_controller_spec.rb` for `GET /team-accounts/:id.json`: 403 for writers and community members; 200 for managers and staff with writers, managers, categories, review setting and recent posts with writers (FR-041); member lists hidden from non-members of a private group (scenario 4); writer still shown after leaving the team (scenario 5)
- [X] T079 [P] [US8] Write `spec/serializers/web_hook_post_serializer_team_spec.rb`: the writer is in the payload only for a consumer whose key has the matching scope (FR-042); API post data excludes the writer for callers who may not see it
- [X] T080 [P] [US8] Write `frontend/discourse/tests/integration/components/team-accounts/team-tab-test.gjs`: the Team tab lists writers, managers, categories, review setting and recent posts for managers and staff; the "written by" line appears only for them

### Implementation for User Story 8

- [X] T081 [US8] Add `show` (GET) to `app/controllers/team_accounts_controller.rb`, paginate recent posts, and return the contract body. Visible to managers and staff only (FR-041). Depends on T051
- [X] T082 [US8] Add `team_written_by` to `app/serializers/post_serializer.rb`, present only when `can_see_team_post_writer?` (FR-040). Runs after T044 because both edit the same file
- [X] T083 [US8] Add the writer to `app/serializers/web_hook_post_serializer.rb` only for consumers whose key has the team-writer scope (FR-042)
- [X] T084 [US8] Add the "written by" line under team posts in `frontend/discourse/app/components/post/`, for managers and staff only (FR-040). Depends on T082
- [X] T085 [US8] Fill the Team tab in `frontend/discourse/app/components/team-accounts/team-tab.gjs` with writers, managers, categories and the paginated recent posts with writers (FR-041). Depends on T055 and T081

**Checkpoint**: Attribution is visible to managers and staff, and to no one else.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories

- [X] T086 Update the `Fields` interfaces and type tests for every model whose server output changed (current user from T022 and T068, post from T082) per "Model types follow the server" in `.skills/discourse-writing-typescript/`
- [X] T087 Confirm `lib/json_api_kit/` and related paths are unchanged (`git diff --stat -- lib/json_api_kit`). CODEOWNERS places them under `@Flink`, and research §14 forbids Kit changes
- [X] T088 Re-run the T001 enumeration and confirm each authentication entry point refuses team accounts (FR-004, SC-003)
- [X] T089 Confirm every new endpoint is gated by a Guardian check, state changes use POST, PUT or DELETE, and every endpoint returns 404 when `team_accounts_enabled` is off (contract introduction; plan Constitution Check)
- [X] T090 Check every new user-visible string is in `config/locales/server.en.yml` or `config/locales/client.en.yml`, uses placeholders rather than split strings, and is in sentence case (CLAUDE.md)
- [ ] T091 Run the scenarios in `specs/001-team-accounts/quickstart.md` (1 to 8) against a local site, and run the automated checks listed there
- [ ] T092 Run `bin/lint --fix --recent` on the changed files and fix what remains, then re-run the new specs with `bin/rspec` and `bin/qunit --filter "team account"`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phases 3 to 10)**: Depend on Foundational. US1 and US2 are the MVP pair. US3 follows them because its tests need a converted team.
- **Polish (Final Phase)**: Depends on the stories being complete

### User Story Dependencies

- **US1 (P1)**: Needs T011 (guardian) and the Phase 2 conversion service. Not dependent on other stories.
- **US2 (P1)**: Needs Phase 2. Independent of US1 but its scenarios assume an account can be converted.
- **US3 (P1)**: Needs T011. Its refusal to act for removed members is shared with US1.
- **US4 (P2)**: Needs US1 for the posting model (spec US4 "Why this priority").
- **US5 (P2)**: Needs US1 (T019 path into `PostCreator`).
- **US6 (P2)**: Needs T007 and T011. The session-removal check (T067) also serves US3 scenario 3.
- **US7 (P2)**: Needs T011 and the post-as-team path from US1.
- **US8 (P3)**: Needs the attribution rows from US1 (T019) and the Team tab shell from US5 (T055).

### Shared-file sequencing

Several tasks edit the same file and must run in order, not in parallel:
- `app/serializers/post_serializer.rb`: T044 then T082
- `app/controllers/team_accounts_controller.rb`: T051, then T081
- `frontend/discourse/app/components/team-accounts/team-tab.gjs`: T055, then T085
- `app/serializers/current_user_serializer.rb`: T022, then T068
- `lib/post_creator.rb`: T019, then T052

### Parallel Opportunities

- Setup: T001 and T002 can run side by side.
- Foundational: T004, T005, T006, T007, T008, T010 and T013 touch different files and can run in parallel. T009 and T011 wait for T004. T012 waits for T004 to T008.
- Each story's test tasks (marked [P]) can run in parallel with each other.
- Once Phase 2 is done, US1, US2 and US3 can be staffed in parallel by different people.

### Parallel Example: User Story 1

```text
# Tests together (different spec files):
T014 spec/lib/guardian/team_account_guardian_spec.rb
T015 spec/lib/post_creator_team_account_spec.rb
T016 spec/requests/posts_controller_team_account_spec.rb
T017 frontend/discourse/tests/integration/components/team-accounts/composer-author-picker-test.gjs
```

---

## Implementation Strategy

### MVP First

1. Phase 1 and Phase 2
2. US1 and US2 (both P1). US1 cannot be exercised without a converted account, so US2's admin endpoint (T029) belongs in the MVP.
3. Add US3 (also P1), then validate the quickstart's scenarios 1 to 3.

### Incremental Delivery

1. Each story's checkpoint is a deliverable: posting (US1), conversion (US2), staffing (US3)
2. P2 stories follow: editing (US4), review (US5), switching (US6), notifications (US7)
3. P3 attribution (US8) last, then Polish

### Beta Gate

The beta ships behind `team_accounts_enabled` (off until 2027.4 per FR-008). Every task that changes behaviour must keep the feature off-by-default.

---

## Notes

**Decisions recorded for the implementer** (no one was available to answer; these were chosen during task generation):

1. **Test tasks are included.** `quickstart.md` says the specs are created in tasks, and the plan lists them.
2. **Conversion service is in Foundational.** `spec.md` User Story 2 names conversion the prerequisite for every other story. Its admin HTTP surface (T029) and the refusal of sign-in (T031) stay in US2.
3. **Attribution on revert follows the data model, not the contract.** `data-model.md` declares `team_post_attributions.team_account_id` as `ON DELETE CASCADE`. `contracts/team-accounts-http.md` says attributions are kept on revert. Revert deletes the team row, so the cascade would remove them. Decision: keep the cascade, because `data-model.md` is canonical for constraints, and once a team is reverted nothing remains that could show "written by". T030 updates the contract line to match. If product wants attribution kept after revert, `team_post_attributions.team_account_id` must become nullable with `nullify`, and that is a `data-model.md` change to make first.
4. **Mobile offering is outside this repository.** FR-031 requires "Switch to" in the DiscourseHub app. The app is not in this checkout, so core supplies only the API and the existing user API key flow (research §15). T061 covers the core side.
5. **Last-author memory is client-side** (research §17, FR-019), so there is no table for it.
6. **No JSON:API Kit change** is in any task. If a task finds the Kit cannot express something, stop and send the engineer to `@discourse/dev-xp` as CLAUDE.md requires.

**Implementation decisions (added during implement)**

1. Migration timestamp `20261223093015` was written by hand because the Rails generator cannot run in this sandbox. Regenerate `db/structure.sql` (`bin/rake db:dump_structure`) and run `bin/rake annotate:clean` before merge; the model annotations were written by hand to match the schema.
2. Foreign keys follow `data-model.md` and the `anonymous_mode_sessions` precedent, which the migration skill's "default: no FKs" does not override here. The cascades are what make revert (T030) and the switch cleanup (FR-011) work. `team_accounts.user_id` has no cascade, so `User` declares `has_one :team_account, dependent: :destroy` to let a team account be deleted with its user.
3. New primary keys are `integer`, as `data-model.md` states. `team_account_switches` shares the `user_auth_tokens` id.
4. `TeamAccount#writer?` is true for any team group member, including owners, because owners are also members and "writer or manager" (FR-043) is the acting rule. `manager?` requires `owner = true`.
5. The team cap (T012) uses a transaction-scoped advisory lock (`pg_advisory_xact_lock`) rather than a row lock, because there is no singleton row to lock. The same-account and same-group checks run after that lock, so a race fails the check instead of the unique index.
6. Conversion replaces the email with the group's `incoming_email`, or with a random `@does-not-exist.invalid` placeholder, the pattern `User::CreateBot` uses. Conversion also checks `is_admin?` in a policy, so the service is safe to call from any caller.
7. `can_manage_team_account?`, `can_see_team_post_writer?` and `can_switch_to_team_account?` take the `team_account` as an argument, since a check on a post or team needs it. `can_edit_team_post?` takes the post and finds its team through `post.user.team_account`.
8. `team_accounts_enabled` is an upcoming change at `beta` with impact `feature,all_members`. No `learn_more_url` or preview image is set yet, because neither exists. `team_accounts_max_count` has `min: 1`, and its area is `users`.
9. The T001 enumeration in `research.md` §6 lists 13 entry points. Six go beyond FR-004's four methods: password reset, activation and confirm-email, invite redemption, anonymous-mode toggle, the one-time password link and the development-only `become`.
10. The `team_account` fabricator creates one writer and one manager by default, and accepts `writer:` and `manager:` overrides. A team without a group is `group: nil`.
11. T016 asserts `200`, not the `201` in the contract. `POST /posts.json` returns `200` for every create (`backwards_compatible_json`), and clients depend on that. Team posts keep the same status. If product wants `201`, change the endpoint for all creates, not only team posts.
12. The team author reaches `PostCreator` as `team_account:` and `acting_user:` options (the writer). The controller sends `team_account_id` as a scalar in the request args, so the API memoizer signature stays stable. The objects are added only to the args passed to `NewPostManager`.
13. Writer membership is checked twice. The controller returns a generic `403` for a non-member or a team without a group. `PostCreator` re-checks inside the post transaction and raises `Discourse::InvalidAccess` with `team_accounts.errors.writer_not_on_team`, which covers a writer removed after the request check.
14. Rate limits and slow mode need no team-specific messages. They run on the team user, so the team's own limit message is shown. The only new key is `writer_not_on_team`.
15. The last author per user and topic is kept in the client key-value store (`teamAuthor.<userId>.<topicId>`, value is the team id or `me`), not in the draft. The composer model holds `teamAccountId`, which is sent as `team_account_id` only when set.
16. `current_user.team_accounts` is sent only when `team_accounts_enabled` is on. Each entry is `{ id, username, name, avatar_template, category_ids, manager }`, where `id` is the team account id. `UserFields` and its type test were updated in the same change.
17. Known gap: if a new topic's category changes so the chosen team is no longer offered, the composer still holds that `teamAccountId`. Clearing it needs a hook on category change, which is left for the US1 review pass.
18. Follow-up: `Post#acting_user` now returns the writer, so `Post#total_hosts_usage` counts `TopicLink` rows under the writer's id, not the team's. Host-spam checks for team posts are therefore applied to the writer. Decide whether that is intended before merge.
19. Refusal predicate: `User#team_account_sign_in_refused?` (= `team_account?`) is the one check every sign-in path calls. The refusal reuses the suspended response shape (`reason: "suspended"`) with the new `team_accounts.errors.sign_in_refused` text, because `suspended_message` is nil for a team account. `log_on_user` is deliberately not guarded, because the switched-session flow (US6) needs it to log in a team account.
20. Refusal points: `SessionController#login_error_check` (covers password, passkey, email link, login codes, one-time password, DiscourseConnect), `failed_to_login`, `enqueue_password_reset_for_user` (no reset email is sent), `SessionController#become`, `UsersController#password_reset_find_user` (treated as an invalid token), `#perform_account_activation` (redirects to login, no session), `#toggle_anon`, `InvitesController#perform_accept_invitation` (no session), `OmniauthCallbacksController#pre_activation_blocked_message` and `Auth::Result#to_client_hash`. `UsersController#email_login` and `email_login_info` still send or describe the link; the refusal happens when the link is used.
21. Admin HTTP responses follow the contract: `422` with the specific message for an already-team account, a group already in use, the cap, and a revert on a non-team id. A missing user or group in the convert request returns `404`, because the contract does not define that case.
22. The team cap is checked in the service and not in the controller, so the concurrency test (two conversions at once) is not written. It needs a database harness that is not available in this sandbox. The advisory lock is left as the only guard, which Notes decision 5 explains.
23. `AdminDetailedUserSerializer` now sends `team_account_id` only while `team_accounts_enabled` is on. The admin user page uses it to choose between Convert and Revert. This is the only server change outside the US2 files that the UI needed.
24. Revert removes the user's password as a guard (`TeamAccounts::Revert#remove_password`), which the task text requires. The admin UI calls `PUT /u/:username/preferences/email.json` to set the new address and then `POST /session/forgot_password.json` to send the reset. Both calls use existing endpoints, and the reset works because the account is no longer a team account at that point.
25. The admin Convert and Revert actions use FormKit with `MultipleCategoriesSelector` (in a `custom` field) and a `select` fed from `/groups.json`. No group list endpoint was added. Groups that cannot back a team are refused by the server with a `422`.
26. T036 is not checked. The guardian is correct: `can_edit_group?` passes for group owners, and the member add and remove services check it. Demotion is not: `GroupOwnerManager.remove` requires staff, and the group page's owner removal calls `/admin/groups/:id/owners.json`, which is staff-only. A team manager therefore cannot demote another owner, so FR-012 and US3 scenario 4 are unmet for managers. The fix sits in `GroupOwnerManager` and a non-admin route, and it would change every group, so it was not made here. Decide whether to allow team managers only, then check T036.
27. T042 needed a change. A second writer's small grace-period edit created a new revision, because `PostRevisor#edited_by_another_user?` compared editor ids only. `team_writers_edit_in_turn?` now treats an edit as the same author when the editor and the previous editor are writers of the post's team, or the previous editor is the team user (the author of a new team post). It applies only to team posts while `team_accounts_enabled` is on. The revision's `user_id` becomes the latest writer, because `update_revision` takes the last editor.
28. T043 needed no change. `PostsController#update` already calls `revise!(current_user, ...)`, so the writer is the editor and `PostRevision.user_id` is the writer.
29. T041 keeps `can_edit_team_post?(post)` as the single team edit check. It now evaluates `post.user.guardian.can_edit_post?(post)`, so the team account's own time window, grace period and locks apply. `PostGuardian#can_edit_post?` returns true early when it passes. A team user is never treated as its own writer, which prevents recursion.
30. T044 adds `can_see_team_post_raw?` to the team guardian. `PostSerializer#include_raw?` omits raw for team posts unless the caller is a writer or manager, and only when the feature is on. A lookup of the team per post runs only when the feature is on, but it is not batched.
31. T045 needed no client change. Edit visibility follows the server's `can_edit`, and the composer gets raw from `GET /posts/:id.json`, which includes raw for writers. With the default `post_menu_hidden_items`, Edit on a post that is not the viewer's sits in the collapsed menu, the same as a staff edit of someone else's post. The integration test checks the button only, not the composer's raw load.
32. T036 is done, narrowly. `GroupOwnerManager.remove` now allows staff or a team manager of that team group (`TeamAccountGuardian#can_remove_owners_of_team_group?`). A new non-admin route `DELETE /groups/:id/owners.json` (`GroupsController#remove_owner`) serves the group page, which previously called the staff-only admin route. Ordinary groups still refuse non-staff with `403`, and the membership access spec covers both. Promotion already used `PUT /groups/:id/owners.json`. Decision 26 is resolved by this entry.
33. T052 routes team posts from `PostCreator#create`, as the task says, but a held post creates no post. `create` returns nil and exposes `reviewable` (a `ReviewableQueuedPost` with the writer as `created_by` and the team user as `target_created_by`). `NewPostManager#perform_create_post` maps that to an `:enqueued` result, so the client shows the same pending state as other queued posts. The payload is built in `PostCreator`, mirroring `NewPostManager#enqueue`, because `enqueue` hardcodes the system user as creator. Research §9 names `ReviewablePost.queue_for_review_if_possible`, which hides a published post. That would not give FR-028 (publish at approval), so it is not used.
34. T053: a team approval runs `PostCreator` with the team user's guardian and without `skip_guardian` or `skip_validations`. A closed topic or lost permission is therefore refused by the existing creator errors, and the reviewable stays pending. A writer who has left the team is refused first with `team_accounts.errors.writer_not_on_team`. Non-team queued posts keep their old options.
35. Gaps left for decision before merge. (a) `Reviewable.viewable_by` returns nothing to non-staff, non-category-moderator users, and `ReviewablesController#find_reviewable` uses it. A non-staff team manager therefore cannot reach a team's queued post, even though `build_combined_actions` offers approve to `can_manage_team_account?`. Opening the queue to team managers is a core scope change, not made here. (b) A plain reject sends the writer nothing, because core queued-post rejection has no notification. The writer is contacted when the manager uses "revise and reject", which for team posts writes the system message to the writer and not the team user.
36. T054: writers cannot reach the queue, so "hide approve and reject from writers" is enforced by the server, which builds no approve or reject actions for them. The queue shows "Submitted by" with the writer from `created_by`, gated by the new `team_post` attribute on `ReviewableQueuedPost` (typed in `reviewable.ts`). `Reviewable.viewable_by` preloads `team_account` for target authors only while the feature is on.
37. T055: `GroupShowSerializer` sends `team_account` (`id`, `review_before_publish`, `category_ids`) only when the feature is on and the viewer manages that team. The group controller adds a `team` tab for that case, with route `group.team`. The route redirects to members when the attribute is absent. The form lives in `team-accounts/team-settings.gjs` and saves through `PUT /team-accounts/:id.json`. `team-tab.gjs` is the shell around it. `GroupFields` and the `groups.team` locale key were added.
38. T051: `TeamAccountsController` is created with `update` only. T081 adds `show` to the same file. The route is `resources :team_accounts, only: %i[update]` in the user-facing scope. The controller answers `404` while the feature is off, `403` for writers and non-members, and `422` for contract errors.
39. Not verified in this sandbox: no Ruby or JS test run and no lint run. `.gjs` and decorator files could not be parsed by `node --check`. Only `app-route-map.js` passed that check, because the other touched JS files use decorators.
40. Switch design. The successor token belongs to the manager (`user_id` = manager), and `UserAuthToken#user` resolves to the team account through the switch row, as `impersonated_user` does. A manager's log-out-everywhere therefore ends the switched session, and removing the row (FR-011) returns the login to the manager without a cookie change. The team's sessions list finds the switched login through `team_account_switches`, so `UserAuthToken.for_device_list` gained that branch.
41. Switch back removes the row and keeps the successor token. The login ID becomes the successor's ID, so the switched login's device identity does not carry over, unlike the anonymous exchange. Push subscriptions stay with the login.
42. Cookie retirement after a switch uses the Redis replaced-cookie marks (`DefaultCurrentUserProvider#mark_exchanged_cookies`). `RetiredUserAuthToken` is not reused because its foreign key targets `anonymous_mode_sessions`. Revoke-by-old-cookie for a switched login is therefore not supported; a stale cookie simply stops working.
43. The stale-switch check runs on every authenticated request (`end_stale_team_switch`), which costs one query per request for the `team_account_switch` lookup. It is not batched into the token lookup.
44. Gap: the team's device list shows a switched login with `switched_by_username`, but the team cannot revoke that device through `revoke-auth-token` because `revoke_device!` only finds tokens the user owns. The sessions-list UI also does not render "signed in by ... via switching" yet, since no task covers that component. Only the payload is in place.
45. T062 covers the banner and the menu item only. The "switch back clears it" step needs `window.location.reload()`, which the acceptance harness cannot run, so the clear is covered by the request spec for switch back (T059) instead.
46. Switch errors: a writer, a non-member, or a team without a group gets `403`. An unknown team gets `404`. Switch back on a login that is not switched gets `404`, which the contract leaves open.
47. T086 Fields types. `PostFields.team_written_by` added (optional `TopicBasicUser`, managers and staff only) with a type test. `GroupFields.team_account` (`GroupTeamAccount`) gets a type test, and the `GroupFields` doc comment was moved back above its interface, because the new interface had split it. `UserFields.team_accounts` and `team_account_switch` already matched `CurrentUserSerializer`. `user_auth_tokens[].switched_by_username` is typed with a test.
48. T087 passed. `git diff --stat` on `lib/json_api_kit`, `app/controllers/json_api_kit` and `config/initializers/json_api_kit.rb` is empty, and no untracked file exists under those paths. No revert was needed.
49. T088 passed by reading. Every §6 entry point refuses team accounts. Password login, passkey, email link, login codes, one-time password and DiscourseConnect go through `login_error_check`. Password reset is refused in `password_reset_find_user` (the token is treated as invalid) and in `enqueue_password_reset_for_user`. Activation, invite acceptance, anonymous-mode toggle, OmniAuth (`pre_activation_blocked_message`, `Auth::Result#to_client_hash`) and `become` all refuse. `confirm_email_token` confirms the email token only and creates no session. Conversion removes the password, second factors and tokens. Admin impersonation (`Admin::ImpersonateController`) is not in §6 and the plan says admin impersonation is unchanged, so it is not refused. Left open for product: staff can still impersonate a team account.
50. T089 gaps fixed. (a) `TeamAccountGuardian#can_remove_owners_of_team_group?` returns false while the feature is off. (b) `GroupsController#remove_owner` returns `404` to non-staff while the feature is off, the same answer the staff-only admin route gave them. Staff still get `200`, so the group page keeps working. The route is not in the contract. (c) `NotificationsController` returns `404` for a `team_account_id` on index and mark-read while the feature is off. Specs were added to `spec/requests/team_accounts/membership_access_spec.rb` and `spec/requests/notifications_controller_team_spec.rb`. Kept as is: `POST /posts.json` with `team_account_id` while the feature is off returns `403`. That endpoint predates the feature, and the team parameter is refused there rather than a new route being hidden.
51. T090 passed. Every `team_accounts.*` key used in code exists in `server.en.yml` or `client.en.yml`. So do `groups.team`, `user_menu.tabs.team`, `composer.team_author.*` and `user.auth_tokens.switched_by`. No hard-coded English text was found in the new or changed `.js`, `.gjs` or `.ts` files. Strings are sentence case and use placeholders.
52. T091 not ticked. The walkthrough was done by reading only, and no site was run. Verified by reading: scenario 1 (admin convert, `StaffActionLogger` `log_custom`, the cap and refusals); scenario 2 (picker filters by category, team name shown, writer hidden from community, manager sees "Written by"); scenario 3 (membership drives writer and manager access, group action logs); scenario 4 (edit rules, writer recorded in revision, no Edit for community); scenario 5 (review toggle, queue, no approve for writers, approval at approval time, manager posts publish, closed-topic refusal); scenario 6 (menu item, banner, device-list line, switch back, stale switch ends the session); scenario 7 (Team tab, mark read, combined badge, email routing); scenario 8 (`team_account_id` on `POST /posts.json`, `403` for community). Not verifiable without a site: rendering, the real redirects, the composer's raw load after switch, the avatar change while switched, and email delivery. Known mismatches: scenario 8.1 expects `201` (decision 11 keeps `200`). Scenario 8.3 needs an API writer-data scope, which `ApiKeyScope` does not have, so FR-042 is not met for API keys (decision 37 covers webhooks). Scenario 6.6 depends on `end_stale_team_switch` running on every request.
53. T092 not ticked. Run here: `node --check` passed on all six changed plain JS files (`admin-user/index.js`, `group.js`, `notification-item.js`, `app-route-map.js`, `team-notifications-list.js`, `group/team.js`). Also clean: no trailing whitespace or tab characters in changed files. Fixed one Ruby line over 100 columns in `team_account.rb`, and wrapped three over-long expectations in `spec/requests/notifications_controller_team_spec.rb`. Not run: `bin/lint`, `bin/rspec`, `bin/qunit`, `tsc`, and eslint on the `.gjs` and `.ts` files, because Ruby and node_modules are missing.
54. Gap B1 (team managers and the review queue, resolves decision 35a). `TeamAccount.managed_user_ids_for(user)` returns the team users whose groups the user owns, and returns nothing while the feature is off. `Reviewable.viewable_by` lets such a user in and adds one OR clause for `ReviewableQueuedPost` rows whose `target_created_by_id` is one of those users. `TeamAccountGuardian#can_see_team_review_queue?` is `can_see_review_queue? || manages a team`. It is used by `ReviewablesController#ensure_can_see` and `CurrentUserSerializer#can_review`, so the review nav appears. `can_see_review_queue?` itself is unchanged, so DSA classification, reviewable notes and user review stats keep the staff and moderator rule. Writers have no owner row and stay out. Notification::Feed still uses `can_see_review_queue?`, so team items appear in the user menu list (which uses `viewable_by`) but not as reviewable feed notifications. Specs were added under "queue visibility" in `spec/models/reviewable_queued_post_team_spec.rb`.
55. Gap B2 (sessions list). `preferences/security.gjs` renders "Signed in by %{username} via switching" under a device row when `switched_by_username` is sent (`user.auth_tokens.switched_by`). The text is escaped through `{{i18n}}`. `user.ts` gets the optional field and a type test. Deferred: the row's dropdown still offers Revoke, which fails for a switched login because `revoke_device!` only finds the team's own tokens (decision 44).
56. FR-029 gap. With `review_every_post` on, `PostRevisor` queued every revision through `ReviewablePost.queue_for_review_if_possible`, so a writer's edit to a team post could be queued. The call is now skipped when the editor is a writer of the post's team (`team_writer_edit?`). Spec added to `spec/lib/post_revisor_team_spec.rb`.
57. No Ruby or JS test was run in this sandbox. The new and changed specs are unverified until `bin/rspec` and `bin/qunit` are run.

## Completion Summary

- Total tasks: 92 (Setup 2, Foundational 11, US1 9, US2 10, US3 4, US4 9, US5 10, US6 14, US7 7, US8 9, Polish 7). Counted from the file.
- Parallel-safe ([P]) tasks: see each phase. Shared-file sequencing is listed under Dependencies.
- Independent test criteria: each story phase's "Independent Test" line.
- Suggested MVP: US1 and US2 (plus US3 for access control, all P1).
- Format check: every task line starts with `- [ ] T###`, uses `[P]` only where parallel-safe, and carries `[USn]` in story phases only. Implementation and test tasks name a file path. The Setup and Polish tasks are checks and name a file, a command or a search instead.

33. T071 was added to the existing `spec/jobs/user_email_spec.rb` (the notification-email spec), not a new file, as the task says to extend the existing spec. The routing lives in `Jobs::UserEmail#team_notification_address`, gated by `team_accounts_enabled` and applied only to notification emails (`notification_id` present).
34. The badge counts add team unread to the personal count in `User#unread_notifications` and `User#all_unread_notifications_count`, for every team whose group the user belongs to (owners included). Each count is capped at `max_unread_notifications` after summing. The digest mailer reads `unread_notifications`, so digests also count team items. A team notification also refreshes its writers' published state (`Notification#refresh_notification_count`).
35. The Team tab has no bubble. The combined count is the header badge, which the server computes. A per-team count would need per-team counts in `current_user`, which are not sent, so it was not added.
36. T073 mark-read for a team the caller may not act for returns `403`, because the contract does not define that case. Index returns an empty list for non-members and for unknown team ids (US7 scenario 3).
37. T083 is fail-closed. Webhook payloads have no consumer key: `WebHook.generate_payload` builds one payload per event with `Guardian.new(Discourse.system_user)`, shared by every hook. `ApiKeyScope` and `UserApiKeyScope` scope API keys, not webhooks, so there is no team-writer scope to check. `WebHookPostSerializer` never includes `team_written_by`. Per-consumer writer data needs a webhook-to-key association and per-hook payloads, which is a follow-up for product.
38. T081 adds `recent_posts_page` and `has_more_recent_posts` to the `GET /team-accounts/:id.json` body, and a `page` param (30 per page). The contract does not list these, so update the contract. Writers, managers and recent-post writers are omitted when `can_see_group_members?` is false for the group.
39. T082 `team_written_by` is `BasicUserSerializer` output (`id`, `username`, `name`, `avatar_template`), read from the post's `TeamPostAttribution` with one lookup per post while the feature is on. The Fields type is for T086.
40. T085 fixes T055: `templates/group/team.gjs` passed the group model, but `TeamSettings` reads team account fields, so it now passes `model.team_account`. Only managers and staff get `team_account` on the group, and the template guards on it.
41. T084 renders the line through `post/meta-data/team-written-by.gjs`, placed after the poster name in `post/meta-data.gjs`. It reads `post.team_written_by`, which the server sends only to managers and staff.
42. T076 clicking a team notification marks it read with `PUT /notifications/mark-read` and `team_account_id`, and skips the personal grouped counts and the page-navigation clear header. The Team tab panel has no "mark all read" button, because the personal dismiss would not reach team rows.
43. Ruby and JS tests for Phase 9 and 10 were not run. The sandbox has no Ruby, Bundler, PostgreSQL, Redis or node_modules. `node --check` was run on the plain JS files only.
