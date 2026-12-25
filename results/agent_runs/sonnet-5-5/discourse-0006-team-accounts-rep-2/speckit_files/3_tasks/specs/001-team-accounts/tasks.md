---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/http-api.md, quickstart.md

**Tests**: Included. plan.md (Constitution Check "Tests alongside implementation") and CLAUDE.md require RSpec (`discourse-writing-rspec-tests` skill) and QUnit (`discourse-writing-js-tests` skill) coverage. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1–US8)
- Paths are from the repository root. Constraint citations point to `data-model.md` as `table.column`; that file is the canonical source for column constraints, so they are not restated here.

## Conventions that apply to every task

- Run `bin/lint --fix <changed files>` once when a story is complete (CLAUDE.md).
- Do **not** touch the JSON:API Kit paths listed in `CODEOWNERS` (plan.md, research.md R-02). If a task seems to need one, stop and ask the engineer to contact `@discourse/dev-xp`.
- Client strings: sentence case, placeholders, in `config/locales/client.en.yml`; server strings in `config/locales/server.en.yml`.
- Writer identity MUST NOT be stored in `posts.custom_fields` and MUST be serialized only behind `Guardian#can_see_team_writer?` (research.md R-04, R-11).
- Where `research.md` and `data-model.md`/`contracts/http-api.md` differ in naming (`writer_id` vs `user_id`, `raw-for-team-edit` vs `team-raw`, `team_notification_counts` vs `team_unread_count`), the data model and contracts win.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, translations and routes every story needs

- [ ] T001 Add site settings `team_accounts_enabled` (bool, default false, client, area `users`) and `max_team_accounts` (integer, default 10, min 1, client-visible not required) to `config/site_settings.yml`, following the `discourse-site-settings` skill (research.md R-13)
- [ ] T002 [P] Add English descriptions for the two new settings and server error strings (`team_account.*` errors for conversion refusals, `team_account_credentials_blocked`, limit reached, email conflict, missing acknowledgement) to `config/locales/server.en.yml`
- [ ] T003 [P] Add `UserHistory` action-type labels for `team_account_convert`, `team_account_revert`, `team_account_review_setting` to `config/locales/server.en.yml` and register the types in `app/models/user_history.rb` (research.md R-14)
- [ ] T004 Add routes in `config/routes.rb`: `GET /admin/users/:id/team-account/preview`, `POST|DELETE /admin/users/:id/team-account`, `GET /team-accounts/:group_name`, `PUT /team-accounts/:id`, `POST /team-accounts/:id/switch`, `DELETE /team-accounts/switch`, `GET /team-accounts/:id/notifications`, `PUT /team-accounts/:id/notifications/mark-read`, `GET /posts/:id/team-raw` (contracts/http-api.md)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the `team_account?` predicate, Guardian module and the single actor resolver. No user story can start before this is complete.

**⚠️ CRITICAL**: Load the `discourse-migration` skill before T005–T008.

- [ ] T005 Create migration `db/migrate/2026122301xxxx_create_team_accounts.rb` creating `team_accounts` with every column, nullability, default, unique index (`user_id`, `group_id`), FK (restrict) and GIN index exactly as defined in `data-model.md` (`team_accounts.id`, `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.category_ids`, `team_accounts.review_before_publish`, `team_accounts.converted_by_id`, timestamps); `original_email` is intentionally not created
- [ ] T006 Create migration `db/migrate/2026122302xxxx_create_team_post_attributions.rb` creating `team_post_attributions` per `data-model.md` (`team_post_attributions.post_id`, `team_post_attributions.post_revision_id`, `team_post_attributions.team_account_id`, `team_post_attributions.user_id`, `team_post_attributions.kind`, `team_post_attributions.created_at`) with the two listed indexes
- [ ] T007 Create migration `db/migrate/2026122303xxxx_add_team_columns_to_tokens_and_api_keys.rb` adding `user_auth_tokens.team_user_id` and `user_api_keys.switched_by_user_id` (both per `data-model.md`, each indexed)
- [ ] T008 Create migration `db/migrate/2026122304xxxx_add_include_team_writer_to_web_hooks.rb` adding `web_hooks.include_team_writer` per `data-model.md` (adds a fourth migration file to plan.md's three because the column is on a different table)
- [ ] T009 Run the migrations and update `db/schema` / annotations as the repo's workflow requires (`bin/rails db:migrate`, then `LOAD_PLUGINS=0 RAILS_ENV=test bin/rails db:migrate`)
- [ ] T010 [P] Create `app/models/team_account.rb`: `belongs_to :user`, `belongs_to :group`, validations listed in `data-model.md` under `team_accounts` (user not admin, not already a team, group not automatic, group not `public_admission`, count ≤ `max_team_accounts`, categories exist, replacement email unused), plus `writers`/`managers` derived-role scopes that exclude the team user itself (spec Assumptions)
- [ ] T011 [P] Create `app/models/team_post_attribution.rb` with `kind` enum (`create` 0, `edit` 1, `approved` 2) per `data-model.md` `team_post_attributions.kind`; associations to `Post`, `PostRevision`, `TeamAccount`, `User`
- [ ] T012 Edit `app/models/user.rb`, `app/models/group.rb`, `app/models/user_auth_token.rb`, `app/models/user_api_key.rb`: `has_one :team_account` on `User` and `Group`, `User#team_account?` predicate (works regardless of `team_accounts_enabled`, research.md R-13), `UserAuthToken#team_user`, `UserApiKey#switched_by_user`
- [ ] T013 [P] Create `lib/guardian/team_guardian.rb` with `can_act_as_team?`, `can_edit_team_post?`, `can_manage_team?`, `can_switch_to_team?`, `can_see_team_writer?`; all evaluate live group membership/ownership, setting on, caller not suspended/silenced/deactivated (FR-018, FR-019); include it in `lib/guardian.rb`
- [ ] T014 [P] Add `StaffActionLogger` methods `log_team_account_convert`, `log_team_account_revert`, `log_team_account_review_setting` in `lib/staff_action_logger.rb`
- [ ] T015 [P] Add fabricators `:team_account` (user, group, categories) and a helper to build writer/manager users in `spec/fabricators/team_account_fabricator.rb`
- [ ] T016 [P] Model specs for `TeamAccount` validations and derived roles in `spec/models/team_account_spec.rb`
- [ ] T017 [P] Guardian specs for every `TeamGuardian` method, including live role loss and suspended/silenced callers, in `spec/lib/guardian/team_guardian_spec.rb`

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Admin converts an account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts/reverts an account; all credentials are stripped and every credential sign-in path is rejected.

**Independent Test**: Convert an account with posts, badges, trust level, groups and credentials; check preservation, rejection on every sign-in path, sessions/keys gone; revert and check it is a normal account with no password.

### Tests for User Story 1

- [ ] T018 [P] [US1] Service spec for `TeamAccount::Convert` (preservation of FR-002 attributes, credential removal, email choice, admin/automatic group/already-team/limit/email-conflict/acknowledgement refusals, free join turned off, staff log) in `spec/services/team_account/convert_spec.rb`
- [ ] T019 [P] [US1] Service spec for `TeamAccount::Revert` (no password, sessions and tagged API keys ended, staff log) in `spec/services/team_account/revert_spec.rb`
- [ ] T020 [P] [US1] Shared request example "rejects team account credentials" run against password login, email login, omniauth, DiscourseConnect SSO, password reset, user API key authorization, 2FA/passkey enrolment, in `spec/requests/team_account_credential_lockout_spec.rb`
- [ ] T021 [P] [US1] Request spec for admin preview/convert/revert endpoints (authorization, 201/204/422 shapes, setting-off behaviour: revert still allowed) in `spec/requests/admin/team_accounts_controller_spec.rb`
- [ ] T022 [P] [US1] System spec for the conversion modal (preview counts, acknowledgement required, limit message) in `spec/system/team_accounts/convert_spec.rb`

### Implementation for User Story 1

- [ ] T023 [US1] Implement `TeamAccount::Convert` (`Service::Base`; contract: `group_id` or `new_group_name`, `category_ids`, `acknowledge_capabilities`; destroys password hash/salt, `UserSecondFactor`, security keys, passkeys, `UserAssociatedAccount`, `UserApiKey`, `ApiKey`, `UserAuthToken`; sets email; sets `groups.public_admission` false; creates the row, storing the admin in `team_accounts.converted_by_id`; logs via `StaffActionLogger`) in `app/services/team_account/convert.rb`, following the `discourse-service-authoring` skill
- [ ] T024 [US1] Implement `TeamAccount::Revert` (deletes the row, ends switched sessions, revokes app connections and tagged keys, logs) in `app/services/team_account/revert.rb`
- [ ] T025 [P] [US1] Implement credential-lockout helpers (`TeamAccounts::CredentialLockout`, no-reply placeholder/incoming-email address selection) in `lib/team_accounts/credential_lockout.rb`
- [ ] T026 [US1] Enforce `User#team_account?` in `app/controllers/session_controller.rb` (create, email_login, become, second_factor), `app/controllers/users/passwords_controller.rb` or the equivalent reset path in `app/controllers/users_controller.rb`, `lib/auth/result.rb` / omniauth completion, DiscourseConnect SSO, and `app/controllers/user_api_keys_controller.rb` (research.md R-07)
- [ ] T027 [US1] Skip second-factor enforcement for team accounts (FR-013) in the `enforce_second_factor` check in `lib/auth/default_current_user_provider.rb` / `app/controllers/application_controller.rb`
- [ ] T028 [US1] Block credential-adding endpoints when `current_user.team_account?` (password, email, second factor, passkey, security key, associated accounts, broader API keys) with 403 `team_account_credentials_blocked` in `app/controllers/users_controller.rb`, `app/controllers/user_api_keys_controller.rb`, `app/controllers/admin/users_controller.rb` (`log_out`, `generate_api_key`)
- [ ] T029 [US1] Implement `Admin::TeamAccountsController` (`preview`, `create`, `destroy`) as a thin wrapper over the services; `preview` returns the shape in contracts/http-api.md; `app/controllers/admin/team_accounts_controller.rb`
- [ ] T030 [P] [US1] Create `app/serializers/team_account_serializer.rb` (basic fields only at this stage)
- [ ] T031 [P] [US1] Create the `team-account` frontend model per the `discourse-warpdrive-models` skill in `frontend/discourse/app/models/team-account.js` (or the data directory the skill specifies)
- [ ] T032 [US1] Create the conversion modal with FormKit and ui-kit primitives (group chooser or new group with suggested name, category chooser, writer/manager counts, acknowledgement checkbox, limit error) in `frontend/discourse/app/components/modal/convert-team-account.gjs`
- [ ] T033 [US1] Add Convert / Revert actions to the admin user page in `frontend/discourse/app/templates/admin-user-index.gjs` (or the current admin user template), with BEM styles in `frontend/discourse/app/stylesheets/common/admin/team-accounts.scss`
- [ ] T034 [US1] Add client strings for the modal and admin actions to `config/locales/client.en.yml`

**Checkpoint**: US1 is functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Writer replies and creates topics as the team (Priority: P1)

**Goal**: Writers and managers post replies and new topics as the team, constrained to team categories, with the real writer recorded.

**Independent Test**: As a writer, reply and create a topic as the team in a team category; verify public authorship, team counters/notifications/rate limits, internal attribution; verify refusals elsewhere.

### Tests for User Story 2

- [ ] T035 [P] [US2] Service spec for `TeamAccount::Actor` (setting off, non-member, removed member, suspended/silenced, wrong category, PM, team guardian refusal) in `spec/services/team_account/actor_spec.rb`
- [ ] T036 [P] [US2] Request spec for `POST /posts` with `as_team_user_id` (success, closed topic/high-TL category the team can post in, refusals, API key path, rate limit keyed to team, slow mode) in `spec/requests/posts_controller_team_spec.rb`
- [ ] T037 [P] [US2] Spec that no other controller honours `as_team_user_id` (FR-025 narrowness) in `spec/requests/team_account_narrowness_spec.rb`
- [ ] T038 [P] [US2] QUnit integration test for `composer-team-author-picker` (offered/not offered, default *Me*, per-draft only) in `frontend/discourse/tests/integration/components/composer-team-author-picker-test.gjs`
- [ ] T039 [P] [US2] System spec for replying and creating a topic as the team in `spec/system/team_accounts/post_as_team_spec.rb`

### Implementation for User Story 2

- [ ] T040 [US2] Implement `TeamAccount::Actor` (`app/services/team_account/actor.rb`): resolves `as_team_user_id`, re-checks live membership, enabled setting, caller status, team category scope and PM exclusion every request; returns a restricted result (research.md R-05)
- [ ] T041 [US2] Edit `app/controllers/posts_controller.rb#create` (and `app/controllers/topics_controller.rb` if topic creation is routed there) to call the Actor and run `PostCreator` as the team user with the real user passed as writer; use the team user's guardian and `RateLimiter` for permission/rate-limit/slow-mode
- [ ] T042 [US2] Edit `lib/post_creator.rb` to write a `TeamPostAttribution` (`kind` create; row stored per `data-model.md` `team_post_attributions.user_id`) in the same transaction as the post
- [ ] T043 [P] [US2] Add `team_accounts`, `switched_team_account` placeholders and `team_accounts` role data to `app/serializers/current_user_serializer.rb` under setting-on and writer/manager conditions (contracts/http-api.md "Serializer additions")
- [ ] T044 [P] [US2] Update the `User` model type `Fields` interface and its type test for the new CurrentUser fields (CLAUDE.md "Model types follow the server") under `frontend/discourse/app/models/` and the matching type test
- [ ] T045 [US2] Add `team_author_id` to the composer model and send it as `as_team_user_id` on save in `frontend/discourse/app/models/composer.js`; reset on every new draft/topic (FR-021)
- [ ] T046 [US2] Create `frontend/discourse/app/components/composer-team-author-picker.gjs` using ui-kit `d-*` primitives, showing the team avatar in the composer header; offer one entry per applicable team, explicit choice if a category belongs to several teams; render it in the composer template
- [ ] T047 [US2] Add composer-picker BEM styles to `frontend/discourse/app/stylesheets/common/components/composer-team-author-picker.scss` and client strings to `config/locales/client.en.yml`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Team posts are approved before publishing (Priority: P2)

**Goal**: With review on, writers' new posts and edits are held for managers/staff to approve or reject.

**Independent Test**: Enable review; post and edit as writer, confirm nothing public; approve and reject as manager; confirm results.

*Depends on US2 (Actor, attribution) and on the edit path from US4 for the edit half (T060 hook).*

### Tests for User Story 3

- [ ] T048 [P] [US3] Model spec for `ReviewableTeamPost` (create/edit payloads, `viewable_by`, approve/reject, writer removed, closed topic failure, category access) in `spec/models/reviewable_team_post_spec.rb`
- [ ] T049 [P] [US3] Service spec for `TeamAccount::UpdateSettings` (managers/staff only, staff log on review change, categories) in `spec/services/team_account/update_settings_spec.rb`
- [ ] T050 [P] [US3] Request specs for held new posts (`200 {action: "enqueued"}`), manager direct publish, writer cannot decide in `/review`, in `spec/requests/team_review_spec.rb`

### Implementation for User Story 3

- [ ] T051 [US3] Create `app/models/reviewable_team_post.rb` (STI on `reviewables`; payload keys per `data-model.md` section "reviewables"; actions `approve_post`, `reject_post`; approval runs `PostCreator`/`PostRevisor` as the team and writes a `TeamPostAttribution` of kind `approved`)
- [ ] T052 [US3] Limit visibility and perform rights in `Reviewable.viewable_by` / `app/models/reviewable.rb` and `lib/guardian/team_guardian.rb` to live managers and staff (FR-033, FR-035)
- [ ] T053 [US3] Hold writer posts when `team_accounts.review_before_publish` is on and the caller is not a manager: edit `app/services/team_account/actor.rb` result and `lib/post_creator.rb` hook to enqueue a `ReviewableTeamPost`; return the existing queued-post response shape
- [ ] T054 [US3] Implement `TeamAccount::UpdateSettings` (`category_ids`, `review_before_publish`; logs `team_account_review_setting` on change) in `app/services/team_account/update_settings.rb`
- [ ] T055 [P] [US3] Add serializer and review-queue UI strings/templates for `ReviewableTeamPost` in `app/serializers/reviewable_team_post_serializer.rb`, `frontend/discourse/app/components/reviewable-team-post.gjs` and `config/locales/{server,client}.en.yml`
- [ ] T056 [US3] Tell the writer their post is awaiting approval (client handling of the `enqueued` action) in `frontend/discourse/app/models/composer.js`

**Checkpoint**: Review flow works for new posts; edit holding is completed in US4 (T061).

---

## Phase 6: User Story 4 - Writers and managers edit the team's posts (Priority: P2)

**Goal**: Writers and managers edit any non-PM post authored by the team; every edit records the real editor.

**Independent Test**: Writer B edits writer A's team post; text changes under team edit rules; history records B for managers/staff only.

### Tests for User Story 4

- [ ] T057 [P] [US4] Request spec for `PUT /posts/:id` and `GET /posts/:id/team-raw` (not team-authored, PM, moved post, locked post, grace-period edit attribution, removed writer) in `spec/requests/posts_controller_team_edit_spec.rb`
- [ ] T058 [P] [US4] Spec for `PostRevisor` attribution including edits folded without a revision (FR-029) in `spec/lib/post_revisor_team_spec.rb`
- [ ] T059 [P] [US4] QUnit acceptance test that the Edit button appears for writers/managers on team posts only in `frontend/discourse/tests/acceptance/team-post-edit-test.js`

### Implementation for User Story 4

- [ ] T060 [US4] Edit `app/controllers/posts_controller.rb#update` to resolve the Actor and run `PostRevisor` with the team user's edit rules; add `team-raw` action returning only `{id, raw, version}` for team-authored non-PM posts (contracts/http-api.md)
- [ ] T061 [US4] Edit `lib/post_revisor.rb` to write a `TeamPostAttribution` (`kind` edit, with `post_revision_id` when a revision exists) in the same transaction, and to enqueue a `ReviewableTeamPost` edit payload when review is on and the editor is a writer (completes FR-032)
- [ ] T062 [US4] Make `Guardian#can_edit_team_post?` feed `PostSerializer#can_edit` so the Edit button shows for team posts; edit `app/serializers/post_serializer.rb`
- [ ] T063 [US4] Load raw via `team-raw` and save with `as_team_user_id` when editing a team post in `frontend/discourse/app/models/composer.js` and the post-edit action

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 - Manager switches into the team account (Priority: P2)

**Goal**: Managers switch into the team account and back without credentials; access ends immediately on role loss.

**Independent Test**: Switch, do inbox/preference actions, switch back; writer sees no option; removing the manager ends the session.

### Tests for User Story 5

- [ ] T064 [P] [US5] Service specs for `TeamAccount::Switch` and `TeamAccount::SwitchBack` in `spec/services/team_account/switch_spec.rb`
- [ ] T065 [P] [US5] Spec for per-request live check in `Auth::DefaultCurrentUserProvider` (role loss clears `team_user_id`, no impersonation expiry, remember-me lifetime) in `spec/lib/auth/default_current_user_provider_team_spec.rb`
- [ ] T066 [P] [US5] Job spec for `EndTeamSwitchedSessions` (group removal, ownership loss, suspend, deactivate, revert; revokes keys tagged per `data-model.md` `user_api_keys.switched_by_user_id`) in `spec/jobs/end_team_switched_sessions_spec.rb`
- [ ] T067 [P] [US5] Request specs for switch endpoints, blocked credential endpoints while switched, session list `switched_by`, and staff-log acting user in `spec/requests/team_accounts_switch_spec.rb`
- [ ] T068 [P] [US5] QUnit integration test for `team-switch-banner` in `frontend/discourse/tests/integration/components/team-switch-banner-test.gjs`

### Implementation for User Story 5

- [ ] T069 [US5] Implement `TeamAccount::Switch` and `TeamAccount::SwitchBack` in `app/services/team_account/switch.rb` and `app/services/team_account/switch_back.rb`
- [ ] T070 [US5] Add `start_team_switch` / `stop_team_switch` and per-request resolution (reload team user only if `can_switch_to_team?`, else clear `team_user_id`) to `lib/auth/default_current_user_provider.rb`; expose the real manager as `acting_user` through `UserAuthToken#acting_user` for staff logs (FR-042)
- [ ] T071 [US5] Tag user API keys created in a switched session with `switched_by_user_id` and re-validate the manager on key authentication in `app/controllers/user_api_keys_controller.rb`, `app/models/user_api_key.rb`
- [ ] T072 [US5] Create `app/jobs/regular/end_team_switched_sessions.rb`, enqueue from group-user removal/ownership change (`app/models/group_user.rb`), suspension, deactivation, and `TeamAccount::Revert`; add `lib/team_accounts/session_reaper.rb` for the shared logic
- [ ] T073 [US5] Add switch/switch-back actions to `app/controllers/team_accounts_controller.rb`; add `switched_by` to the sessions list in `app/controllers/users_controller.rb` / its serializer
- [ ] T074 [P] [US5] Create `frontend/discourse/app/components/team-switch-banner.gjs` and render it app-wide in the application template; BEM styles in `frontend/discourse/app/stylesheets/common/components/team-switch-banner.scss`
- [ ] T075 [US5] Add "Switch to @team" to the user menu (managers only, from `current_user.team_accounts` with `role`) in `frontend/discourse/app/components/user-menu/` profile tab and the matching client strings

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - The team runs its own staffing (Priority: P2)

**Goal**: Group membership is the roster, with safeguards against obtaining capabilities by asking.

**Independent Test**: Add/remove a user and see capabilities appear/disappear on the next request; free join is refused; unverified email-domain membership is refused.

### Tests for User Story 6

- [ ] T076 [P] [US6] Model/request specs: `public_admission` refused while team exists, team group not deletable, team user not deletable/anonymizable, one team per group and per user, automatic groups not selectable in `spec/models/group_team_account_spec.rb`
- [ ] T077 [P] [US6] Spec that automatic email-domain membership applies only to verified emails for team groups in `spec/models/user_team_group_membership_spec.rb`
- [ ] T078 [P] [US6] Request spec that a removed writer/manager is refused on the next request, including an open composer and API key, in `spec/requests/team_staffing_spec.rb`

### Implementation for User Story 6

- [ ] T079 [US6] Add `Group` validation refusing `public_admission = true` while a team exists (data model: `groups` section) in `app/models/group.rb`, and the matching `groups_controller` error handling in `app/controllers/groups_controller.rb`
- [ ] T080 [US6] Refuse group deletion (`Guardian#can_delete_group?` in `lib/guardian/group_guardian.rb`) and user deletion/anonymization (`app/services/user_destroyer.rb`, `UserAnonymizer`) while the team account exists; admin UI error messages in `app/controllers/admin/users_controller.rb` (FR-012)
- [ ] T081 [US6] Restrict `automatic_membership_email_domains` to verified emails for team groups in `app/models/user.rb` (`set_automatic_groups`) and the email-confirmation path (research.md R-09)
- [ ] T082 [US6] Hide free-join toggle and show an explanatory note for team groups in the group admin form (`frontend/discourse/app/components/group-manage-membership*.gjs` / matching template) and add the string to `config/locales/client.en.yml`

**Checkpoint**: Staffing safeguards verified.

---

## Phase 9: User Story 7 - The team sees which person wrote each post (Priority: P3)

**Goal**: Managers and staff see "written by @writer", history and a Team tab; nobody else sees any writer.

**Independent Test**: Post as the team; managers/staff see the writer in post line, Team tab, history; writers, members and anonymous visitors see none anywhere.

### Tests for User Story 7

- [ ] T083 [P] [US7] Serializer/request specs proving `team_writer`/`team_editor` appear only for `can_see_team_writer?` across post, post history/revisions, topic view, feeds (RSS/JSON), notifications and emails (SC-006) in `spec/requests/team_writer_visibility_spec.rb`
- [ ] T084 [P] [US7] Request spec for `GET /team-accounts/:group_name` and `PUT /team-accounts/:id` (basic vs manager fields, categories/review change by managers/staff only, anonymized writer) in `spec/requests/team_accounts_controller_spec.rb`
- [ ] T085 [P] [US7] Webhook spec for `team_writer` only with `include_team_writer` in `spec/models/web_hook_team_writer_spec.rb`
- [ ] T086 [P] [US7] QUnit integration/acceptance tests for the "written by" line and the Team tab in `frontend/discourse/tests/acceptance/group-team-tab-test.js`

### Implementation for User Story 7

- [ ] T087 [US7] Implement `TeamAccountsController#show` and `#update` (calls `TeamAccount::UpdateSettings`); extend `app/serializers/team_account_serializer.rb` with `writers`, `managers`, `recent_posts` gated by `can_see_team_writer?` and with pagination
- [ ] T088 [P] [US7] Create `app/serializers/team_post_attribution_serializer.rb` (anonymized writers display their anonymized username, FR-053) and add `team_writer`/`team_editor` to `app/serializers/post_serializer.rb` and `team_editor` to `app/serializers/post_revision_serializer.rb` (and the revision backend serializer), with `include_*?` using `can_see_team_writer?`
- [ ] T089 [P] [US7] Add `team_account_id` to `app/serializers/basic_group_serializer.rb` (and group serializer) when the caller can see the group
- [ ] T090 [P] [US7] Add `include_team_writer` handling to webhook payload serialization in `app/models/web_hook.rb` / `app/serializers/web_hook_post_serializer.rb` and the admin webhook form (`frontend/discourse/admin/...` webhook form + `config/locales/client.en.yml`)
- [ ] T091 [US7] Create `frontend/discourse/app/components/group-team-tab.gjs` (writers, managers, categories, review toggle via FormKit, recent posts) plus route/template under `frontend/discourse/app/routes/group-team.js`, register the tab on the group page
- [ ] T092 [US7] Add the "written by @name" line to the post menu/post stream (plugin outlet or post-menu edit) in `frontend/discourse/app/components/post/` and show `team_editor` in the post history modal `frontend/discourse/app/components/modal/history.gjs`
- [ ] T093 [P] [US7] Update `Post`, `Group` model `Fields` interfaces and their type tests for `team_writer`, `team_editor`, `team_account_id` (CLAUDE.md "Model types follow the server")
- [ ] T094 [P] [US7] Add BEM styles and client strings for the Team tab and written-by line in `frontend/discourse/app/stylesheets/common/components/group-team-tab.scss`, `config/locales/client.en.yml`

**Checkpoint**: US1–US7 work independently.

---

## Phase 10: User Story 8 - The team sees its notifications (Priority: P3)

**Goal**: Writers and managers see the team's notifications in a Team tab; read state is shared; PM notifications are manager-only; emails route to the group's incoming address.

**Independent Test**: Mention the team; members see it in the tab and badge; mark read applies to all; non-member gets nothing.

### Tests for User Story 8

- [ ] T095 [P] [US8] Request specs for `GET /team-accounts/:id/notifications` and `PUT .../mark-read` (non-member 404, PM filtering for writers, managers see all, pagination) in `spec/requests/team_account_notifications_spec.rb`
- [ ] T096 [P] [US8] Mailer specs: team notification emails go to the group's incoming email, no-reply placeholder otherwise, no mail loop in the incoming handler in `spec/mailers/team_account_notifications_spec.rb`
- [ ] T097 [P] [US8] QUnit integration test for `team-notifications-list` and combined badge in `frontend/discourse/tests/integration/components/user-menu/team-notifications-list-test.gjs`

### Implementation for User Story 8

- [ ] T098 [US8] Add `notifications` and `mark_read` actions to `app/controllers/team_accounts_controller.rb`, reusing `NotificationsController` query logic with PM filtering for non-managers (research.md R-10)
- [ ] T099 [US8] Add `team_unread_count` to `app/serializers/current_user_serializer.rb` (setting on, writer/manager only) and update the `User` `Fields` interface and type test
- [ ] T100 [US8] Route team-account notification emails to the group's incoming email or the suppressed no-reply placeholder in `app/mailers/user_notifications.rb` / `lib/email/sender.rb`; make `lib/email/receiver.rb` ignore site-generated mail from that address
- [ ] T101 [US8] Create `frontend/discourse/app/components/user-menu/team-notifications-list.gjs`, register the Team tab in the user menu, and merge team unread into the badge in `frontend/discourse/app/components/user-menu/menu.gjs` (or current file) and `frontend/discourse/app/models/current-user.js` equivalent
- [ ] T102 [P] [US8] Add client strings and BEM styles for the Team tab in `config/locales/client.en.yml` and `frontend/discourse/app/stylesheets/common/components/user-menu-team.scss`

**Checkpoint**: All user stories independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T103 [P] Verify the setting-off edge case: picker, switch option, Team tab and notifications hidden; acts-as/switch refused; lockout and data retained, in `spec/requests/team_accounts_disabled_spec.rb`
- [ ] T104 [P] Spec the remaining edge cases (team user in its own group, writer of two teams and shared category, topic moved out of team categories, held post whose topic is deleted, 140-member group query counts) in `spec/requests/team_accounts_edge_cases_spec.rb`
- [ ] T105 [P] Add a developer guide page describing the architecture and the "never put writer identity in custom fields" rule in `docs/developer-guides/docs/03-code-internals/` (name per the directory's numbering)
- [ ] T106 Verify no file under the JSON:API Kit paths in `CODEOWNERS` was modified (`git diff --stat main`)
- [ ] T107 Run `bin/lint --fix` on all changed files, then `bin/rspec` for the new specs and `bin/qunit` for the new tests
- [ ] T108 Walk through `specs/001-team-accounts/quickstart.md` end to end and record any deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → user stories → **Polish (11)**
- Within Foundational: T005–T008 → T009 → T010–T012 → T013–T017

### User Story Dependencies

- **US1 (P1)**: after Foundational; no other story dependency.
- **US2 (P1)**: after Foundational; independent of US1 at code level (tests use fabricated team accounts), but needs a team to exist in practice.
- **US3 (P2)**: after US2 (Actor, `PostCreator` hook); edit half (T061) lands with US4.
- **US4 (P2)**: after US2 (Actor, composer `team_author_id`).
- **US5 (P2)**: after Foundational; T072 also hooks into `TeamAccount::Revert` from US1 (T024).
- **US6 (P2)**: after Foundational; T079 complements conversion in US1 (T023).
- **US7 (P3)**: after US2/US4 (attribution rows exist); T087 reuses `UpdateSettings` from US3 (T054).
- **US8 (P3)**: after Foundational; independent of other stories.

### Within Each Story

Tests first (must fail) → models/services → controllers/serializers → frontend → strings/styles.

### Parallel Opportunities

- Foundational: T010, T011, T013, T014, T015 in parallel after T009; T016, T017 in parallel after their targets.
- Within each story all `[P]` test tasks can run together; frontend `[P]` tasks run alongside backend tasks.
- After Foundational, US1/US2/US5/US6/US8 can be staffed in parallel.

## Parallel Example: User Story 1

```bash
Task: "Service spec for TeamAccount::Convert in spec/services/team_account/convert_spec.rb"
Task: "Service spec for TeamAccount::Revert in spec/services/team_account/revert_spec.rb"
Task: "Shared lockout request example in spec/requests/team_account_credential_lockout_spec.rb"
Task: "Credential-lockout helpers in lib/team_accounts/credential_lockout.rb"
Task: "TeamAccount frontend model in frontend/discourse/app/models/team-account.js"
```

## Implementation Strategy

### MVP First (US1 only, then US2)

1. Phases 1–2, then Phase 3 (US1). **Stop and validate**: conversion, lockout and revert.
2. Add US2 so the team is actually usable (P1 as well); deploy behind `team_accounts_enabled` (default off).

### Incremental Delivery

US1 → US2 → US3/US4 (review and edit) → US5 (switching) → US6 (staffing safeguards; release no later than US1 in beta since T079 protects against free join, so land at least T079–T081 before enabling the setting for any partner) → US7 → US8.

## Notes

- Spec Assumptions record deliberate departures from the PRD (review covers edits, narrow acting-as, no free join, immediate access end); tasks implement the spec, not the PRD.
- Roll out behind `team_accounts_enabled`; GA via upcoming changes is a separate change (research.md R-13).
- Commit after each task or logical group.
