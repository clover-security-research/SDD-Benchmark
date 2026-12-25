---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/team-accounts-api.md, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md commit to RSpec and QUnit coverage, and the repo requires it (see `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`). Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (US1–US7 from spec.md) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- `data-model.md` citations (`Entity.field`) point at the canonical field definition. Constraints are not restated here.

## Path Conventions

Core Discourse monolith (plan.md "Project Structure"): Rails under `app/`, `lib/`, `db/migrate/`, `config/`; Ember under `frontend/discourse/app/`; specs under `spec/`; QUnit under `frontend/discourse/tests/`.

**Repo rules to honour in every task**: do not touch JSON:API Kit paths (`lib/json_api_kit/` etc., owner `@Flink`; none needed). Services use `Service::Base` (`.skills/discourse-service-authoring`). Migrations follow `.skills/discourse-migration`. Settings follow `.skills/discourse-site-settings`. Frontend follows `.skills/discourse-frontend-conventions` and uses ui-kit `d-*`, FormKit and BEM; strings are translatable sentence case. When serializer output changes, update the frontend model `Fields` interface and type test (`.skills/discourse-writing-typescript`). Run `bin/lint --fix <changed files>` once at the end.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, locales and routing scaffolding

- [X] T001 Add `team_accounts_enabled` (bool, default false) and `max_team_accounts` (integer, default 10, min 1) in `config/site_settings.yml` (admin area "users"), per research R12 and the site-settings skill
- [X] T002 [P] Add server i18n scaffolding in `config/locales/server.en.yml`: refusal reasons (already a team, group already backs a team, admin account, max reached, D1 safeguard), review rejection/approval errors, `UserHistory` action labels for research R10, site setting descriptions
- [X] T003 [P] Add client i18n scaffolding in `config/locales/client.en.yml`: author picker, switch banner, Team tab (notifications and group page), admin convert/revert form, team settings form (sentence case, placeholders instead of split strings)
- [X] T004 Add routes in `config/routes.rb` per contracts/team-accounts-api.md: `admin/team_accounts` (create, destroy), `team_accounts/:id` (show, update), `switch`, `switch_back`, `team_accounts/:id/notifications` and `mark_read`; all return 404 when `team_accounts_enabled` is off

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, role derivation, Guardian base and session-ending, needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 [P] Migration creating `team_accounts` in `db/migrate/` (fields, uniqueness and NOT NULL as defined in data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.converted_by_id`, `TeamAccount.converted_at`); load `.skills/discourse-migration` first
- [X] T006 [P] Migration creating `team_account_categories` in `db/migrate/` (data-model.md `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`, including the unique pair)
- [X] T007 [P] Migration creating `team_post_authors` in `db/migrate/` (data-model.md `TeamPostAuthor.post_id`, `TeamPostAuthor.team_account_id`, `TeamPostAuthor.writer_id`, `TeamPostAuthor.post_revision_id`, and the `(post_id, post_revision_id)` index)
- [X] T008 [P] Migration creating `team_account_sessions` in `db/migrate/` (data-model.md `TeamAccountSession.user_auth_token_id`, `TeamAccountSession.team_account_id`, `TeamAccountSession.manager_id`, `TeamAccountSession.user_api_key_id`)
- [X] T009 Run the migrations and update `db/schema` / annotations as the repo does (depends on T005–T008)
- [X] T010 [P] Create `TeamAccount` model in `app/models/team_account.rb`: associations and the validations and destroy guards of data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`; spec in `spec/models/team_account_spec.rb` and fabricator `spec/fabricators/team_account_fabricator.rb`
- [X] T011 [P] Create `TeamAccountCategory` in `app/models/team_account_category.rb` (data-model.md `TeamAccountCategory.category_id`; categories apply to themselves only, no subcategory inheritance)
- [X] T012 [P] Create `TeamPostAuthor` in `app/models/team_post_author.rb` (data-model.md `TeamPostAuthor.writer_id`, `TeamPostAuthor.post_revision_id`)
- [X] T013 [P] Create `TeamAccountSession` in `app/models/team_account_session.rb` (data-model.md `TeamAccountSession.user_auth_token_id`)
- [X] T014 Add `app/models/concerns/team_account_roleable.rb` (`User#team_account?`, `#team_writer_of?`, `#team_manager_of?`, manager wins over writer, one memoized lookup per request) and include it in `app/models/user.rb`; add `Group has_one :team_account` in `app/models/group.rb` (depends on T010)
- [X] T015 Create `lib/guardian/team_account_guardian.rb` and include it in `lib/guardian.rb`: feature-on check, current-role derivation, suspended/silenced actor refusal (D4), and the `can_manage_team?` / `can_see_team_post_author?` predicates (FR-033); spec in `spec/lib/guardian/team_account_guardian_spec.rb` (depends on T014)
- [X] T016 Create `app/services/team_account/end_sessions.rb` (`Service::Base`): destroys `TeamAccountSession` rows with their tokens and switch-created user API keys for a team and optional manager (research R2, FR-029); spec in `spec/services/team_account/end_sessions_spec.rb` (depends on T013)
- [X] T017 [P] Add `StaffActionLogger` methods and `UserHistory` action ids for the six actions in research R10 in `lib/staff_action_logger.rb` and `app/models/user_history.rb` (FR-008, SC-009)

**Checkpoint**: Foundation ready; user story work can begin

---

## Phase 3: User Story 1 - Admin converts an account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts a non-admin account into a team account (identity kept, all credentials removed and refused) and can revert it.

**Independent Test**: Convert an account with posts, badges, trust level and memberships; verify it is preserved, nobody can sign in to it, old sessions are gone; revert and verify (spec US1; quickstart scenario 1).

### Tests for User Story 1

- [X] T018 [P] [US1] Service specs in `spec/services/team_account/convert_spec.rb` and `revert_spec.rb`: preservation (FR-002), credential removal and email choice (FR-003), refusals (already team, group already backs a team, admin, max count, D1 safeguards), group settings untouched (FR-009), revert ends sessions (FR-007)
- [X] T019 [P] [US1] Request spec in `spec/requests/admin/team_accounts_controller_spec.rb`: admin-only, 404 when disabled, 201/422 shapes, staff action log entries
- [X] T020 [P] [US1] Sign-in refusal specs in `spec/requests/team_account_sign_in_spec.rb` covering password, emailed link, social login and SSO (FR-004)

### Implementation for User Story 1

- [X] T021 [US1] Implement `app/services/team_account/convert.rb`: contract for `user_id`, `group_id` or `new_group` (default name `support-team`), `category_ids`; clear password, second factors, security keys, tokens and API keys; set email per research R3; create `TeamAccount` and categories; log via `StaffActionLogger`
- [X] T022 [US1] Implement `app/services/team_account/revert.rb`: end sessions via `TeamAccount::EndSessions`, remove the `TeamAccount` row, leave a passwordless normal account, log (depends on T016, T021)
- [X] T023 [US1] Add group safeguards from research R9 in `app/models/group.rb` and `lib/guardian/group_guardian.rb` (staff-status team group cannot allow free join, auto-approve requests or email-domain membership; destroy blocked while a `TeamAccount` exists, with reason) plus `User` destroy/anonymize guard in `app/models/user.rb`
- [X] T024 [US1] Deny sign-in for team accounts at `lib/auth/default_current_user_provider.rb`, `lib/auth/authenticator.rb`/`UserAuthenticator`, `app/controllers/session_controller.rb` and `DiscourseConnect` paths (research R3); `TeamAccount::Switch` remains the only token creator
- [X] T025 [US1] Create `app/controllers/admin/team_accounts_controller.rb` (create, destroy) rendering via `app/serializers/team_account_serializer.rb`; Guardian admin check; 422 with reason on refusal (contract "Admin")
- [X] T026 [P] [US1] Admin UI: convert and revert actions with a FormKit form on the admin user page, in `frontend/discourse/admin/` (new `components/admin-convert-team-account.gjs` plus the user page template/route hook), including a post-revert "send password reset to new email" step; QUnit in `frontend/discourse/tests/integration/components/admin-convert-team-account-test.gjs`
- [X] T027 [US1] System spec `spec/system/team_accounts/convert_spec.rb` with a page object in `spec/system/page_objects/pages/`

**Checkpoint**: US1 works alone (MVP). Roles are not yet used for posting.

---

## Phase 4: User Story 2 - Writer replies and creates topics as the team (Priority: P1)

**Goal**: Writers and managers post as the team in team-category topics, under the team's limits, with the real writer recorded.

**Independent Test**: As a writer, reply in a team category as the team; verify author, post count, notifications and `team_post_authors` row; non-members and suspended writers get 403 (quickstart scenario 2).

### Tests for User Story 2

- [X] T028 [P] [US2] Guardian specs for `can_post_as_team?` (role, suspended/silenced, team category, topic visibility, not PM, closed topic still allowed per FR-014) in `spec/lib/guardian/team_account_guardian_spec.rb`
- [X] T029 [P] [US2] Request specs for `POST /posts` with `team_account_id` in `spec/requests/posts_controller_team_spec.rb`: success, 403 cases, API key entry point (FR-016), team rate limits/slow mode (FR-015), moved-out-of-category refusal
- [X] T030 [P] [US2] QUnit for the author picker in `frontend/discourse/tests/integration/components/composer-author-picker-test.gjs` (shown only in team-category topics; one entry per team)
- [X] T031 [P] [US2] System spec `spec/system/team_accounts/post_as_team_spec.rb`

### Implementation for User Story 2

- [X] T032 [US2] Add `Guardian#can_post_as_team?(team, topic)` in `lib/guardian/team_account_guardian.rb`, evaluating only the team user's `can_create_post_in_topic?` (D2/FR-017, research R4)
- [X] T033 [US2] Accept and validate `team_account_id` in `app/controllers/posts_controller.rb`; run `lib/new_post_manager.rb` / `lib/post_creator.rb` with the team user as author and create the `TeamPostAuthor` row (data-model.md `TeamPostAuthor.writer_id`, `TeamPostAuthor.team_account_id`) in the same transaction
- [X] T034 [US2] Add `team_accounts` (`id`, `username`, `avatar_template`, `is_manager`, `category_ids`) to `app/serializers/current_user_serializer.rb` for members only; update the `CurrentUser` model `Fields` interface and type test under `frontend/discourse/app/` and `frontend/discourse/tests/` per the typescript skill
- [X] T035 [US2] Create `frontend/discourse/app/services/team-accounts.js` (membership and team-category lookups from `currentUser.team_accounts`)
- [X] T036 [US2] Create `frontend/discourse/app/components/composer-author-picker.gjs` (ui-kit select with "Me" and each team; hidden outside team categories) and mount it in the composer; send `team_account_id` on create and show the team avatar in the composer
- [X] T037 [US2] Handle the `enqueued` response shape from team posts in the composer save path in `frontend/discourse/app/models/composer.js` (reused by US5)

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Writers edit team posts (Priority: P2)

**Goal**: Writers and managers edit any visible, non-PM team-authored post under the team's edit rules, with the real editor recorded.

**Independent Test**: A writer who did not author a team post edits it; revision shows the real editor to managers/staff only; non-team posts are refused (quickstart scenario 3).

### Tests for User Story 3

- [X] T038 [P] [US3] Request specs for `PUT /posts/:id` with `as_team`, `GET /posts/:id/raw`, and revision payload `editor` visibility in `spec/requests/posts_controller_team_edit_spec.rb` (edit rules from the team user, locked posts, non-team post refused per D2)
- [X] T039 [P] [US3] QUnit/acceptance for the Edit button via `can_edit_as_team` in `frontend/discourse/tests/acceptance/team-post-edit-test.js`

### Implementation for User Story 3

- [X] T040 [US3] Add `Guardian#can_edit_as_team?(post)` in `lib/guardian/team_account_guardian.rb` (post user is the team, writer or manager, visible, not PM; no wider power per D2)
- [X] T041 [US3] Accept `as_team` in `PostsController#update` and run `lib/post_revisor.rb` with the team user as editor; create the revision-linked `TeamPostAuthor` row (data-model.md `TeamPostAuthor.post_revision_id`); allow raw text for writers/managers in `PostsController#show`/raw
- [X] T042 [US3] Serialize `can_edit_as_team` and `team_writer` (managers/staff only, omitted otherwise per research R8) in `app/serializers/post_serializer.rb`; add `editor` to revision payloads only under `can_see_team_post_author?`; update the `Post` model `Fields` interface and type test
- [X] T043 [US3] Offer the Edit control and `as_team: true` save in `frontend/discourse/app/` post menu and composer (edit action in `frontend/discourse/app/models/composer.js`)

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Manager switches into the team account (Priority: P2)

**Goal**: Managers switch into the team via a token exchange, work as the team, and switch back; removal ends switched sessions promptly.

**Independent Test**: Switch, read a team PM, change avatar, switch back; the Sessions list shows the Switch; removing the manager ends the session within a minute (quickstart scenario 4).

### Tests for User Story 4

- [X] T044 [P] [US4] Service specs `spec/services/team_account/switch_spec.rb` and `switch_back_spec.rb` (managers only, writers refused, session row, audit log, normal lifetime per FR-028)
- [X] T045 [P] [US4] Request spec `spec/requests/team_accounts_controller_switch_spec.rb` (204 responses, 403 for writers, `switched_from` payload) and a spec that removal from group/ownership ends sessions and app connections (FR-029)
- [X] T046 [P] [US4] QUnit for the banner and user menu entry in `frontend/discourse/tests/integration/components/team-switch-banner-test.gjs`

### Implementation for User Story 4

- [X] T047 [US4] Implement `app/services/team_account/switch.rb` mirroring `AnonymousModeSession.exchange!` (research R2): exchange the manager's `UserAuthToken`, create `TeamAccountSession`, log `team_account_switch`
- [X] T048 [US4] Implement `app/services/team_account/switch_back.rb` (exchange back, log `team_account_switch_back`) (depends on T047)
- [X] T049 [US4] Handle switched sessions in `lib/auth/default_current_user_provider.rb`; allow app connections created while switched to be recorded in `TeamAccountSession` (data-model.md `TeamAccountSession.user_api_key_id`) in `app/models/user_api_key.rb` flow
- [X] T050 [US4] Add `switch` and `switch_back` actions to `app/controllers/team_accounts_controller.rb` (204; manager-only Guardian check)
- [X] T051 [US4] Add `GroupUser` destroy and owner-change hooks calling `TeamAccount::EndSessions` in `app/models/group_user.rb`; create `app/jobs/regular/team_account_sweep_sessions.rb` plus a scheduled backstop `app/jobs/scheduled/team_account_sweep_sessions.rb` for the 1-minute bound (SC-005) (depends on T016)
- [X] T052 [US4] Expose `switched_from` in `app/serializers/current_user_serializer.rb` and show "Signed in by X via Switch" in the team's Sessions list (`app/serializers/user_auth_token_serializer.rb` and the preferences security template); update `CurrentUser` `Fields` and type test
- [X] T053 [P] [US4] Create `frontend/discourse/app/components/team-switch-banner.gjs` and mount it in the application layout; add the "Switch to @Team" and "Switch back" items to the user menu (managers only)
- [X] T054 [US4] System spec `spec/system/team_accounts/switch_spec.rb`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Review before publish (Priority: P2)

**Goal**: With review on, writer posts and edits are held in a manager-only reviewable and publish as the team only after approval.

**Independent Test**: Turn review on; a writer's reply and edit are held and invisible; approval publishes as the team at approval time; rejection never publishes; manager posts publish directly; API-key path behaves the same (quickstart scenario 5).

**Depends on**: US2 (post path) and US3 (edit path)

### Tests for User Story 5

- [X] T055 [P] [US5] Model spec `spec/models/reviewable_team_post_spec.rb` (visibility to managers/staff only, payload kinds, state transitions)
- [X] T056 [P] [US5] Service specs `spec/services/team_account/approve_post_spec.rb` and `reject_post_spec.rb` (publish as team at approval time, writer kept after removal, closed/deleted topic stays pending with a reason, reject notifies writer)
- [X] T057 [P] [US5] Request specs `spec/requests/team_review_spec.rb` for hold behavior on `POST /posts` (`enqueued` shape) and `PUT /posts/:id` (`pending: true`), manager bypass, review off, API key entry point (SC-004)

### Implementation for User Story 5

- [X] T058 [US5] Create `app/models/reviewable_team_post.rb` (STI; `payload` kinds `post`/`edit`, `target_created_by_id`, `reviewable_by_group_id` per data-model.md `ReviewableTeamPost`, manager/staff-only visibility hook; approve/reject actions)
- [X] T059 [US5] Implement `app/services/team_account/approve_post.rb` and `reject_post.rb` (PostCreator/PostRevisor as team user, record `TeamPostAuthor`, error without state change when topic closed/deleted)
- [X] T060 [US5] Hold writer posts in `lib/new_post_manager.rb` and writer edits in `PostsController#update` when `TeamAccount.review_before_publish` is on (data-model.md `TeamAccount.review_before_publish`); the published text stays untouched (D3)
- [X] T061 [US5] Add the `ReviewableTeamPost` serializer (`app/serializers/reviewable_team_post_serializer.rb`), client review component for the new type under `frontend/discourse/app/components/reviewable-team-post.gjs` and registration, and i18n strings in `config/locales/`
- [X] T062 [US5] Surface the held state in the composer (reuse T037) and a "held for approval" message for edits in `frontend/discourse/app/`
- [X] T063 [US5] System spec `spec/system/team_accounts/review_spec.rb`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Team notifications (Priority: P3)

**Goal**: Writers and managers see the team's notifications in a Team tab with shared read state and a combined badge; emails go to the team's incoming email.

**Independent Test**: Mention the team; members see it, writers do not see PM notifications, mark-read is shared, non-members get 403 (quickstart scenario 6).

### Tests for User Story 6

- [X] T064 [P] [US6] Request spec `spec/requests/team_notifications_controller_spec.rb` (list, PM exclusion for writers, mark_read, 403 for non-members)
- [X] T065 [P] [US6] QUnit for the Team tab and combined badge in `frontend/discourse/tests/integration/components/user-menu/team-notifications-list-test.gjs`
- [X] T066 [P] [US6] Spec for email destination and update on `incoming_email` change in `spec/models/team_account_email_spec.rb`

### Implementation for User Story 6

- [X] T067 [US6] Create `app/controllers/team_notifications_controller.rb` (index, mark_read, scoped to team notifications; writers exclude PM types per D6)
- [X] T068 [US6] Add `team_unread_notifications` to `app/serializers/current_user_serializer.rb` using an indexed `notifications.user_id` query; update `CurrentUser` `Fields` and type test
- [X] T069 [US6] Keep the team's primary email in sync with the group's `incoming_email` via a hook in `app/models/group.rb` (FR-031, research R7)
- [X] T070 [P] [US6] Create `frontend/discourse/app/components/user-menu/team-notifications-list.gjs`, register the Team tab in the user menu, and combine the badge count

**Checkpoint**: US1–US6 independently functional

---

## Phase 9: User Story 7 - Team page, staffing, attribution (Priority: P3)

**Goal**: A Team tab on the group page lists the team and lets managers/staff change categories and review; "written by" shows only to managers and staff; membership tools drive roles.

**Independent Test**: Add and remove a member and observe capabilities change on the next request; verify "written by" visibility; edit settings and see the staff action log (quickstart scenario 7).

### Tests for User Story 7

- [X] T071 [P] [US7] Request specs in `spec/requests/team_accounts_controller_spec.rb` for `GET`/`PUT /team_accounts/:id` (writers 403 on update, `writer` omitted for non-managers, `email_warning`, staff action log entries) and role-change-on-next-request (FR-010/FR-012)
- [X] T072 [P] [US7] Service spec `spec/services/team_account/update_settings_spec.rb`
- [X] T073 [P] [US7] QUnit for the group Team tab in `frontend/discourse/tests/integration/components/group-team-tab-test.gjs`

### Implementation for User Story 7

- [X] T074 [US7] Implement `app/services/team_account/update_settings.rb` (categories and review flag; logs `team_account_categories_update` and `team_account_review_toggle`; D1 safeguards still enforced)
- [X] T075 [US7] Add `show` and `update` to `app/controllers/team_accounts_controller.rb` and complete `app/serializers/team_account_serializer.rb` (writers, managers, `category_ids`, `recent_posts`, `email_warning`; writer fields only under `can_see_team_post_author?`)
- [X] T076 [US7] Expose team info for the group page in `app/serializers/group_show_serializer.rb`; update the `Group` model `Fields` interface and type test
- [X] T077 [US7] Redact the writer in webhook and API payloads for non-entitled consumers (`app/serializers/web_hook_post_serializer.rb` and related), per D7 and FR-033
- [X] T078 [US7] Create `frontend/discourse/app/components/group-team-tab.gjs` with routes/templates under `frontend/discourse/app/routes/group/` and `frontend/discourse/app/templates/group/`; FormKit settings form, hidden controls for writers, "written by @writer" display for managers/staff only
- [X] T079 [US7] System spec `spec/system/team_accounts/team_page_spec.rb`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T080 [P] Add a short developer guide for team accounts under `docs/developer-guides/docs/` and note the contract in `specs/001-team-accounts/contracts/team-accounts-api.md` if behavior drifted
- [X] T081 Query-count review: confirm no extra queries on non-team pages beyond one memoized `TeamAccount` lookup per Guardian (plan Performance Goals); add a spec if feasible
- [X] T082 Security review pass: every entry point (web, mobile, API key, webhooks) honours `can_post_as_team?`, `can_see_team_post_author?` and feature gating; no borrowed staff power (D2)
- [X] T083 Run the quickstart.md automated and manual scenarios end to end and fix gaps
- [X] T084 Run `bin/lint --fix` on all changed files (once, at the end)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)**: after Foundational; no story dependencies (MVP)
- **US2 (P1)**: after Foundational; uses a converted team in tests (fabricator, not US1 code)
- **US3 (P2)**: after Foundational; shares `PostsController` and the composer with US2, so sequence after US2 when one developer works on it
- **US4 (P2)**: after Foundational; independent of US2/US3
- **US5 (P2)**: after US2 and US3 (it holds their post and edit paths)
- **US6 (P3)** and **US7 (P3)**: after Foundational; independent of each other. T075 creates `team_accounts_controller.rb` if US4 has not (T050): whichever runs first creates it
- **Polish**: after the desired stories

### Within Each Story

Tests first and failing, then services/models, then controllers and serializers, then frontend, then the system spec.

### Parallel Opportunities

- T002/T003 in Setup; T005–T008 migrations; T010–T013 models and T017 in Foundational
- Each story's test tasks are [P]
- After Foundational: US1, US4, US6 and US7 can proceed in parallel (US2→US3→US5 is a chain)

---

## Parallel Example: User Story 2

```bash
Task: "Guardian specs for can_post_as_team? in spec/lib/guardian/team_account_guardian_spec.rb"
Task: "Request specs for POST /posts with team_account_id in spec/requests/posts_controller_team_spec.rb"
Task: "QUnit for the author picker in frontend/discourse/tests/integration/components/composer-author-picker-test.gjs"
```

---

## Implementation Strategy

### MVP First (US1, then US2)

1. Phases 1 and 2
2. US1, then validate: convert/revert and sign-in refusal. US1 alone yields only the shared-password removal; US2 delivers the core posting value, so treat US1+US2 as the usable MVP
3. Demo

### Incremental Delivery

Foundation → US1 → US2 → US3 → US4 → US5 → US6 → US7. Each increment is testable alone and the feature stays behind `team_accounts_enabled` until complete.

### Parallel Team Strategy

After Foundational: Dev A US1→US2→US3→US5; Dev B US4; Dev C US6 and US7.

---

## Notes

- Decisions D1–D7 are unconfirmed assumptions (see spec.md); tasks implement them as written.
- The constitution is an unfilled template, so CLAUDE.md and the skills it names govern.
- Commit after each task or logical group.
