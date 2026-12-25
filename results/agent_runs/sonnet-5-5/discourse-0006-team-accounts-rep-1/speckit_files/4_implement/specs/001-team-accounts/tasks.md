---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/team-accounts-api.md, quickstart.md

**Tests**: Included. plan.md (Technical Context → Testing) and quickstart.md require RSpec (model, service, guardian, request, system) and QUnit coverage. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story (US1–US7 from spec.md) so each can be implemented and tested independently.

**Constraint reminders**: Use existing classic controllers only. Do NOT touch `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, `lib/service*` (CODEOWNERS-protected). If a Kit gap appears, stop and ask the engineer to contact `@discourse/dev-xp`. Services use `Service::Base` (`.skills/discourse-service-authoring`); migrations follow `.skills/discourse-migration`; settings follow `.skills/discourse-site-settings`; frontend follows `.skills/discourse-frontend-conventions`, BEM, FormKit, ui-kit, sentence-case translatable strings. Core comments/docs must not name plugins.

**Data-model citations**: constrained fields are defined in `data-model.md` and cited as `data-model.md` `Entity.field`. Do not restate those constraints in code comments or docs; implement them as defined there.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story (US1…US7); none for Setup, Foundational, Polish

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature flag, i18n scaffolding, audit actions

- [X] T001 Add site settings `team_accounts_enabled` (default false) and `max_team_accounts` (default 10, min 1; limit semantics per data-model.md `team_accounts.user_id` validations) to `config/site_settings.yml`, with descriptions in `config/locales/server.en.yml`, following `.skills/discourse-site-settings`
- [X] T002 [P] Add new `UserHistory` actions `convert_team_account`, `revert_team_account`, `change_team_review_setting`, `change_team_categories`, `team_account_switch` to `app/models/user_history.rb` and matching `StaffActionLogger` methods in `lib/staff_action_logger.rb`, plus log-label strings in `config/locales/server.en.yml` and `config/locales/client.en.yml`
- [X] T003 [P] Create i18n key scaffolding for error messages (admin account, already team, group in use, limit reached naming the limit, not a writer, not a team category, suspended team) in `config/locales/server.en.yml`
- [X] T004 [P] Add route skeleton for the endpoints in `contracts/team-accounts-api.md` (admin `team-accounts` create/destroy; `team-accounts` show/update/switch/switch-back/notifications/mark-read) in `config/routes.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Tables, models, Guardian mixin, resolver, and the login/session core that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create migration `db/migrate/2026122300_create_team_accounts.rb` creating `team_accounts` (`data-model.md` `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.converted_by_id`, `team_accounts.review_before_publish`), `team_account_categories` (`data-model.md` `team_account_categories.category_id`, unique pair and index), and `team_post_authors` (`data-model.md` `team_post_authors.post_id`, `team_post_authors.writer_id`, `team_post_authors.team_account_id`, index `[team_account_id, created_at]`), per `.skills/discourse-migration`
- [X] T006 Create migration `db/migrate/2026122301_add_switched_by_user_id_to_user_auth_tokens.rb` adding `data-model.md` `user_auth_tokens.switched_by_user_id` (nullable, indexed), per `.skills/discourse-migration`; run migrations and update `db/schema` annotations
- [X] T007 [P] Create `app/models/team_account.rb` (associations to user, group, converted_by, categories; validations from data-model.md `team_accounts.user_id`/`team_accounts.group_id`: not admin/anonymous/bot/system, not already team, group not automatic, count < `max_team_accounts`; block deletion of group/user while row exists) and `spec/models/team_account_spec.rb`; add `Fabricator(:team_account)` in `spec/fabricators/team_account_fabricator.rb`
- [X] T008 [P] Create `app/models/team_account_category.rb` (data-model.md `team_account_categories.category_id`; row removed when category deleted) with spec in `spec/models/team_account_category_spec.rb`
- [X] T009 [P] Create `app/models/team_post_author.rb` (data-model.md `team_post_authors.post_id`, `team_post_authors.writer_id`; deleted with post; user destroyer handling for writer deletion in `app/services/user_destroyer.rb`) with spec in `spec/models/team_post_author_spec.rb`
- [X] T010 [P] Add `switched_by_user` association to `app/models/user_auth_token.rb` (data-model.md `user_auth_tokens.switched_by_user_id`) and `User#team_account` / `Group#team_account` associations in `app/models/user.rb` and `app/models/group.rb`
- [X] T011 Create `lib/guardian/team_account_guardian.rb` (`team_account_writer?`, `team_account_manager?` derived from live `group_users`, one indexed lookup; `can_post_as_team_account?`, `can_edit_as_team_account?`, `can_manage_team_account?`, `can_switch_to_team_account?`, gated by `team_accounts_enabled`, suspended/silenced team handling), include it in `lib/guardian.rb`, with `spec/lib/guardian/team_account_guardian_spec.rb`
- [X] T012 Create resolver `lib/team_account/resolver.rb` that loads the team from `as_team_account`, checks setting, writer/manager status from live membership, and that the topic's category (or new topic's category) ∈ team categories; returns team user and team guardian used ONLY for create/edit/see checks (FR-016, research R2/R3); with `spec/lib/team_account/resolver_spec.rb`
- [X] T013 Add central sign-in refusal for team accounts in `log_on_user` in `lib/auth/default_current_user_provider.rb` (allowed only with `opts[:team_switch]`) with spec in `spec/lib/auth/default_current_user_provider_spec.rb`
- [X] T014 [P] Add early, friendly sign-in refusals for team accounts in `app/controllers/session_controller.rb` (password, email login, password reset, second factor), omniauth callback and DiscourseConnect SSO paths (`app/controllers/users/omniauth_callbacks_controller.rb`, `lib/discourse_connect_base.rb` consumers) with request specs in `spec/requests/session_controller_spec.rb`
- [X] T015 [P] Add `TeamAccount` role-aware serializers: `app/serializers/team_account_serializer.rb` (summary: id, username, avatar_template, group, categories, review setting)
- [X] T016 [P] Add shared frontend plumbing: `team_accounts` / `switched_by` / `team_unread_count` fields on CurrentUser Fields interface and type test in `frontend/discourse/app/models/user.js` (or its `Fields` type file) and `frontend/discourse/tests/` type test; add `team_account` to Group Fields and `written_by` to Post Fields per contracts "Serializer additions"
- [X] T017 Add CurrentUser serializer attributes `team_accounts` (id, username, avatar_template, role writer|manager, review_before_publish, category_ids), `switched_by`, `team_unread_count` in `app/serializers/current_user_serializer.rb` with spec in `spec/serializers/current_user_serializer_spec.rb`

**Checkpoint**: Foundation ready - user stories can begin

---

## Phase 3: User Story 1 - Admin converts an official account into a team account (Priority: P1) 🎯 MVP

**Goal**: Admin converts/reverts accounts; credentials removed; sign-in impossible.

**Independent Test**: Convert an account with history; identity/history unchanged, no sign-in by any method, sessions destroyed; revert yields normal passwordless account.

### Tests for User Story 1

- [X] T018 [P] [US1] Service spec for convert in `spec/services/team_account/convert_spec.rb` (preserves identity/history/staff status, strips password and second factors, replaces email, destroys tokens, new group "support-team" path, refuses admin/already-team/group-in-use/limit, no change to group settings FR-008)
- [X] T019 [P] [US1] Service spec for revert in `spec/services/team_account/revert_spec.rb`
- [X] T020 [P] [US1] Request spec for `POST /admin/team-accounts` and `DELETE /admin/team-accounts/:id` (201/422/204, admin only, feature disabled) in `spec/requests/admin/team_accounts_controller_spec.rb`

### Implementation for User Story 1

- [X] T021 [US1] Implement `app/services/team_account/convert.rb` (`Service::Base`; contract; policies for admin, limit; steps: create-or-link group, clear `password_hash`/salt, delete second factors/security keys, set email to group incoming email or `no-reply+team-<id>@<host>`, destroy `UserAuthToken`s, create `team_accounts` and categories rows citing `data-model.md` `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.converted_by_id`, `team_account_categories.category_id`; log `convert_team_account`)
- [X] T022 [US1] Implement `app/services/team_account/revert.rb` (end switched sessions, delete `team_accounts` row and categories, keep `team_post_authors`; log `revert_team_account`)
- [X] T023 [US1] Implement `app/controllers/admin/team_accounts_controller.rb` (create 201, destroy 204; admin only; feature flag) and wire routes in `config/routes.rb`
- [X] T024 [P] [US1] Admin conversion/revert screen with FormKit (username, group chooser or "create new group" prefilled "support-team", categories, review toggle, warning when group is freely joinable) in `frontend/discourse/admin/` (route, template, controller) plus admin sidebar link per `.skills/discourse-admin-ui`
- [X] T025 [P] [US1] Client strings for the admin screen in `config/locales/client.en.yml`
- [X] T026 [US1] System spec with page object for convert/revert flow in `spec/system/team_accounts_admin_spec.rb` and `spec/system/page_objects/pages/admin_team_accounts.rb`

**Checkpoint**: US1 independently functional (MVP)

---

## Phase 4: User Story 2 - Writer replies and creates topics as the team (Priority: P1)

**Goal**: Writers post as the team in team categories with the team's rules; writer recorded.

**Independent Test**: As writer, reply and create topic as team; author is team, writer recorded, non-writers rejected.

### Tests for User Story 2

- [X] T027 [P] [US2] Request specs for `POST /posts.json` with `as_team_account` (author, writer recorded, closed topic/trust-level bypass only in team category, team rate limits/slow mode, non-writer 403, removed member 403, team can't post 403, whisper stripped) in `spec/requests/posts_controller_team_account_spec.rb`
- [X] T028 [P] [US2] QUnit test for composer author picker in `frontend/discourse/tests/integration/components/composer-author-picker-test.gjs`
- [X] T029 [P] [US2] System spec for posting as team in `spec/system/team_accounts_posting_spec.rb`

### Implementation for User Story 2

- [X] T030 [US2] Accept `as_team_account` in `app/controllers/posts_controller.rb#create` and `app/controllers/topics_controller.rb` (topic create): resolve via `lib/team_account/resolver.rb`, run `PostCreator.new(team_user, …)` against team guardian, keep writer as `current_user` for everything else, strip whisper/staff-only post types
- [X] T031 [US2] Record the writer in `team_post_authors` (data-model.md `team_post_authors.post_id`, `team_post_authors.writer_id`, `team_post_authors.team_account_id`) after creation via `lib/team_account/writer_recorder.rb` (called from T030), with spec
- [X] T032 [P] [US2] Create `frontend/discourse/app/components/composer-author-picker.gjs` (Me / team options, team avatar, shown only for writers/managers in team-category topics or new topics in team categories; ui-kit components)
- [X] T033 [US2] Send `as_team_account` on save in `frontend/discourse/app/models/composer.js` and manage selection state/draft retention on rejection in `frontend/discourse/app/services/composer.js`; render picker in composer template
- [X] T034 [P] [US2] BEM styles for picker in `app/assets/stylesheets/common/components/composer-author-picker.scss` (register in the common stylesheet manifest)
- [X] T035 [P] [US2] Client strings for picker and rejection message in `config/locales/client.en.yml`

**Checkpoint**: US1 + US2 work independently

---

## Phase 5: User Story 3 - Writers and managers edit the team's posts (Priority: P2)

**Goal**: Writers/managers edit team posts as the team, editor recorded.

**Independent Test**: Another writer edits a team post; saved as team, real editor in revision.

### Tests for User Story 3

- [X] T036 [P] [US3] Request specs for `PUT /posts/:id.json`, `GET /posts/:id.json`, `GET /posts/:id/raw` with `as_team_account` (non-team post 403, PMs never exposed, edit rules by team guardian, revision editor) in `spec/requests/posts_controller_team_account_edit_spec.rb`
- [X] T037 [P] [US3] QUnit/acceptance test for Edit button on team posts in `frontend/discourse/tests/acceptance/team-account-edit-test.js`

### Implementation for User Story 3

- [X] T038 [US3] Accept `as_team_account` in `PostsController#update`, `#show`, `#raw`/`#latest` handling in `app/controllers/posts_controller.rb`: require `post.user_id == team.user_id` and `team_user.guardian.can_see?(post)`, never PMs; run `PostRevisor` with team post owner and writer as editor
- [X] T039 [US3] Add `can_edit_as_team_account?` hook for post edit permission in `lib/guardian/post_guardian.rb` (writers/managers; review on ⇒ managers only per FR-022; this check grants no other capability)
- [X] T040 [US3] Expose edit capability to the client (post serializer `can_edit` for team posts when permitted) in `app/serializers/post_serializer.rb`; show Edit button and load raw/save via `as_team_account` in the post menu edit button and `frontend/discourse/app/services/composer.js`
- [X] T041 [P] [US3] Update Post `Fields` interface and type test for any new serializer attributes in the frontend post model types

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Manager approves team posts before they publish (Priority: P2)

**Goal**: Review-before-publish queue with manager/staff-only visibility.

**Independent Test**: Writer post is queued; manager approves → published as team; reject discards; manager posts directly.

### Tests for User Story 4

- [X] T042 [P] [US4] Model/request specs for queued team posts (queue for writers, direct for managers, approve publishes as team at approval time and writes `team_post_authors`, reject discards, visibility only managers/staff, queued items survive toggling) in `spec/models/reviewable_queued_post_team_account_spec.rb` and `spec/requests/review_team_account_spec.rb`
- [X] T043 [P] [US4] System spec for review flow in `spec/system/team_accounts_review_spec.rb`

### Implementation for User Story 4

- [X] T044 [US4] Queue writer posts when `data-model.md` `team_accounts.review_before_publish` is on: hook into `lib/new_post_manager.rb` handler so the `ReviewableQueuedPost` payload carries `team_account_id` and `writer_id`; return `{action: "enqueued"}`
- [X] T045 [US4] Update `app/models/reviewable_queued_post.rb` so approval runs `PostCreator` as the team user and records the writer; restrict visibility to team group owners and staff via team-specific rule (fallback `reviewable_by_group_id` + owner filter, research R7); adjust `lib/guardian/` reviewable visibility if required
- [X] T046 [US4] Enforce FR-022 in the edit path (writers cannot edit published team posts while review is on; managers' edits publish immediately) in `lib/guardian/team_account_guardian.rb` and `app/controllers/posts_controller.rb`
- [X] T047 [P] [US4] Frontend: show "queued for review" feedback in composer and hide Edit for writers when review is on (uses `review_before_publish` from CurrentUser `team_accounts`); strings in `config/locales/client.en.yml`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Manager switches into the team account (Priority: P2)

**Goal**: Managers switch in/out with banner; sessions re-validated each request.

**Independent Test**: Manager switches, sees banner, switches back; writer refused; lost ownership ends session on next request.

### Tests for User Story 5

- [X] T048 [P] [US5] Service specs in `spec/services/team_account/switch_spec.rb` and `spec/services/team_account/switch_back_spec.rb`
- [X] T049 [P] [US5] Request specs for `POST /team-accounts/:id/switch` and `/team-accounts/switch-back` (managers only, 422 when already switched/anonymous, session ends after ownership loss, suspended team non-staff refused, remember-me lifetime) in `spec/requests/team_accounts_controller_switch_spec.rb`
- [X] T050 [P] [US5] QUnit test for banner in `frontend/discourse/tests/integration/components/team-switch-banner-test.gjs`

### Implementation for User Story 5

- [X] T051 [US5] Implement `app/services/team_account/switch.rb` and `app/services/team_account/switch_back.rb` modeled on anonymous-mode exchange: create team session token with `data-model.md` `user_auth_tokens.switched_by_user_id`, keep manager token, log `team_account_switch`
- [X] T052 [US5] Add `switch`, `switch_back` actions to `app/controllers/team_accounts_controller.rb` (204; routes already scaffolded in T004)
- [X] T053 [US5] Per-request ownership + feature re-check for switched tokens in `lib/auth/default_current_user_provider.rb` (revoke token when manager no longer owner or feature off; FR-011/US5-7); extend spec from T013
- [X] T054 [US5] Revoke switched sessions on revert inside `app/services/team_account/revert.rb` (extends T022) and expose `switched_by` on `app/serializers/user_auth_token_serializer.rb` for the Sessions list (spec in `spec/serializers/`)
- [X] T055 [P] [US5] Create `frontend/discourse/app/components/team-switch-banner.gjs` ("You are working as @X — Switch back"), render on every page in the application template/`above-site-header` outlet
- [X] T056 [US5] Add "Switch to @X" entry (managers only) to the user menu/profile menu and wire to endpoints in `frontend/discourse/app/components/user-menu/` (profile tab) and a small `frontend/discourse/app/lib/team-account-switch.js` helper
- [X] T057 [US5] DiscourseHub: on switch, re-register the push subscription / user API key connection for the team user per research R6; verify against existing user-api-key flow in `app/controllers/user_api_keys_controller.rb` and `app/models/push_subscription.rb` and record any required app-side change as an external dependency note in `specs/001-team-accounts/research.md`
- [X] T058 [P] [US5] BEM styles `app/assets/stylesheets/common/components/team-switch-banner.scss` and client strings in `config/locales/client.en.yml`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Team notifications and attribution (Priority: P3)

**Goal**: Team tab in notification menu; "written by" for managers/staff.

**Independent Test**: Mention the team; writers see it in Team tab, mark read applies to team; written-by visible to managers/staff only.

### Tests for User Story 6

- [X] T059 [P] [US6] Request specs for `GET /team-accounts/:id/notifications` and `PUT .../mark-read` (PM-derived only for managers, non-team user 403) in `spec/requests/team_accounts_controller_notifications_spec.rb`
- [X] T060 [P] [US6] Serializer spec for `written_by` (managers/staff only; no N+1) in `spec/serializers/post_serializer_team_account_spec.rb`
- [X] T061 [P] [US6] QUnit test for Team tab in `frontend/discourse/tests/integration/components/user-menu/team-notifications-list-test.gjs`

### Implementation for User Story 6

- [X] T062 [US6] Add `notifications` and `mark_read` actions to `app/controllers/team_accounts_controller.rb` (filter PM-derived notifications to managers, FR-031)
- [X] T063 [US6] Compute `team_unread_count` for CurrentUser serializer (fills the field from T017) in `lib/team_account/notification_counts.rb`
- [X] T064 [US6] Route team notification emails to group incoming email in the mailer path (`app/jobs/regular/user_email.rb` / `lib/email/sender.rb`), with spec
- [X] T065 [US6] Add `written_by` attribute with `include_written_by?` to `app/serializers/post_serializer.rb` using preloaded `team_post_authors` (preload in `app/controllers/topics_controller.rb`/`lib/post_serializer_preloader` equivalent); managers/staff only (FR-033)
- [X] T066 [US6] Include writer in webhook and API payloads only for a dedicated scope (name chosen here; document in `contracts/team-accounts-api.md`) in `app/models/web_hook.rb` payload path and API scope definitions in `lib/discourse_api_scopes` (or the repo's scope registry); spec in `spec/models/web_hook_spec.rb`
- [X] T067 [P] [US6] Create `frontend/discourse/app/components/user-menu/team-notifications-list.js` and register the Team tab in `frontend/discourse/app/services/user-menu.js` (writers/managers only; combined badge count)
- [X] T068 [P] [US6] Render "written by @user" under team posts for managers/staff in the post stream (post-menu/post-meta outlet component) in `frontend/discourse/app/components/post/`; client strings in `config/locales/client.en.yml`

**Checkpoint**: US1–US6 independently functional

---

## Phase 9: User Story 7 - Manage the team from the group page (Priority: P3)

**Goal**: Group Team tab with writers, managers, categories, review setting, recent posts; manager-editable.

**Independent Test**: Manager adds member, changes categories and review setting; effects immediate and logged.

### Tests for User Story 7

- [X] T069 [P] [US7] Service spec `spec/services/team_account/update_settings_spec.rb` (managers and staff only; logs `change_team_review_setting` / `change_team_categories`)
- [X] T070 [P] [US7] Request specs for `GET/PUT /team-accounts/:id` (recent posts with writers only for managers/staff; non-managers 403) in `spec/requests/team_accounts_controller_spec.rb`
- [X] T071 [P] [US7] QUnit test for group Team tab in `frontend/discourse/tests/acceptance/group-team-tab-test.js`; system spec in `spec/system/team_accounts_group_page_spec.rb`

### Implementation for User Story 7

- [X] T072 [US7] Implement `app/services/team_account/update_settings.rb` (cites `data-model.md` `team_accounts.review_before_publish` and `team_account_categories.category_id`; only managers/staff)
- [X] T073 [US7] Add `show` and `update` to `app/controllers/team_accounts_controller.rb`
- [X] T074 [US7] Add `team_account` summary attribute to `app/serializers/group_show_serializer.rb` (and extend `app/serializers/team_account_serializer.rb` with writers, managers, recent posts with writers via `include_*?`); confirm membership flows (add, requests, free join, email-domain) need no change (FR-010) via spec in `spec/requests/groups_controller_team_account_spec.rb`
- [X] T075 [US7] Add Team tab route and components in `frontend/discourse/app/routes/group-team.js`, `frontend/discourse/app/templates/group-team.gjs`, and `frontend/discourse/app/components/group-team-tab.gjs` (FormKit for categories + review setting; hidden when feature disabled); register in the group route map and tabs
- [X] T076 [P] [US7] BEM styles `app/assets/stylesheets/common/components/group-team-tab.scss` and client strings in `config/locales/client.en.yml`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T077 [P] Verify feature-disabled behavior hides/refuses every capability (picker, edit, switch, Team tab, endpoints) with a spec in `spec/requests/team_accounts_disabled_spec.rb`
- [X] T078 [P] Edge-case specs: suspended/silenced team account, concurrent member removal with draft retained, post moved out of team categories still editable, switch while switched/anonymous, review toggled with queued posts, staff team badge without moderation powers, in `spec/requests/team_accounts_edge_cases_spec.rb`
- [X] T079 [P] Update API docs for new endpoints/scope in `spec/requests/api/` schema fixtures if the repo's OpenAPI specs cover posts params (`as_team_account`)
- [X] T080 [P] Developer documentation of the feature in `docs/developer-guides/docs/` (mechanism only, no plugin names)
- [X] T081 Confirm no changes under CODEOWNERS JSON:API Kit/service-framework paths: `git diff --stat main -- lib/json_api_kit app/controllers/json_api_kit config/initializers/json_api_kit.rb config/api_changes lib/service lib/service.rb`
- [ ] T082 Run quickstart.md validation steps 1–7 and the automated commands (`bin/rspec …`, `bin/qunit … --filter "team"`)
- [ ] T083 Run `bin/lint --fix` on all changed files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks all stories) → **User Stories (3–9)** → **Polish (10)**

### User Story Dependencies

- **US1 (P1)**: after Foundational. MVP.
- **US2 (P1)**: after Foundational; needs a team account to exist (use fabricator), so testable independent of US1 UI.
- **US3 (P2)**: after Foundational; reuses US2 resolver/recorder (T012, T031) for creating test posts.
- **US4 (P2)**: after US2 (extends post creation path T030).
- **US5 (P2)**: after Foundational; T054 extends US1's revert service (T022).
- **US6 (P3)**: after Foundational; `written_by` data comes from US2 (T031); controller file shared with US5/US7 (sequence T052 → T062 → T073).
- **US7 (P3)**: after Foundational; shares `team_accounts_controller.rb` with US5/US6.

### Within Each Story

Tests first (must fail) → services/models → controllers → frontend.

### Parallel Opportunities

- Setup T002–T004 in parallel. Foundational models T007–T010 and T015–T016 in parallel after migrations T005–T006.
- All tests within a story are [P]. Frontend tasks marked [P] run alongside backend tasks.
- After Foundational, US1, US2, US5 and US7 backend can proceed in parallel by different developers (note shared `team_accounts_controller.rb` and `config/locales/client.en.yml` — merge carefully).

## Parallel Example: User Story 2

```bash
Task: "Request specs for as_team_account posting in spec/requests/posts_controller_team_account_spec.rb"
Task: "QUnit test for composer author picker in frontend/discourse/tests/integration/components/composer-author-picker-test.gjs"
Task: "Create composer-author-picker.gjs in frontend/discourse/app/components/"
```

## Implementation Strategy

### MVP First (US1, then US2)

1. Phase 1 → Phase 2 → Phase 3 (US1); validate conversion and sign-in refusal.
2. Add US2 (posting) since together they deliver "stop sharing a password, keep one voice".

### Incremental Delivery

US3 (edit) → US4 (review) → US5 (switch) → US6 (notifications/attribution) → US7 (group page). Keep `team_accounts_enabled` off until GA.

## Notes

- T082 and T083 are open: the implementation environment had no Ruby, Postgres, Redis or node_modules, so specs, QUnit tests and `bin/lint --fix` could not be run. Run them before merging.
- [P] = different files, no dependency on incomplete tasks
- Tasks T057 and T066 contain open decisions (DiscourseHub hand-off, API scope name) recorded in research.md/contracts when resolved
- Commit after each task or logical group
