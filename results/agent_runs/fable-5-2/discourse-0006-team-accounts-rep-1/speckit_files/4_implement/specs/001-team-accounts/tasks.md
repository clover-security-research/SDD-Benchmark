---

description: "Task list for implementing Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/http-api.md, contracts/authorization.md, quickstart.md

**Tests**: Included. plan.md (gate G10 and the `spec/` and `frontend/discourse/tests/` structure), contracts/authorization.md ("Test obligations") and quickstart.md ("Automated checks") require specific RSpec and QUnit suites, including the eight guarantee specs under `spec/requests/team_accounts/`. Within each story, write the tests first and see them fail before implementing.

**Organization**: Tasks are grouped by user story (US1 to US10 from spec.md) so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US10)
- Exact file paths are given in each description
- `R<n>` refers to a decision in research.md; `FR-<n>` and `SC-<n>` to spec.md; "design note <n>" to plan.md

## Path Conventions

Core feature in the Rails + Ember monolith (plan.md "Project Structure"):

- Server: `app/`, `lib/`, `config/`, `db/migrate/`
- Client: `frontend/discourse/app/`, `frontend/discourse/admin/`
- Tests: `spec/`, `frontend/discourse/tests/`, `frontend/discourse/type-tests/`
- One bundled plugin: `plugins/discourse-presence/`

## Rules that apply to every task

- **Do not modify the JSON:API Kit.** No task may change a file under the **JSON:API Kit** paths in `CODEOWNERS` (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/initializers/json_api_kit.rb`, `config/api_changes/`, and the Kit's spec paths). No task below needs to (R18). If one turns out to, stop that task, tell the engineer what the Kit cannot do and how it affects the task, and ask them to contact `@discourse/dev-xp` to coordinate with the owner listed in `CODEOWNERS`. The same applies to the Ruby service framework (`lib/service.rb`, `lib/service/`), which is used here but not changed.
- **Use the repository skills** named in `CLAUDE.md` for the kind of file being written: `.skills/discourse-migration` (migrations), `.skills/discourse-service-authoring` (services), `.skills/discourse-site-settings` (settings), `.skills/discourse-writing-rspec-tests`, `.skills/discourse-writing-js-tests`, `.skills/discourse-frontend-conventions`, `.skills/discourse-writing-typescript`, `.skills/discourse-warpdrive-models` (only if a touched model is WarpDrive-backed).
- **Field constraints live in data-model.md.** Tasks cite fields as `data-model.md` `table.column`; they do not repeat the constraints.
- **Serializer changes and types go together**: a task that changes a serializer also updates the model's `Fields` interface and type test named in that task.
- Strings are translatable, in sentence case; UI is built from ui-kit primitives and FormKit; CSS uses BEM.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings and strings that every later phase reads

- [X] T001 Add the four site settings from research.md R15 (`team_accounts_enabled`, `max_team_accounts`, `team_account_writer_actions_per_minute`, `team_account_writer_actions_per_day`) with the defaults, client exposure and area given there, in `config/site_settings.yml`
- [X] T002 [P] Add the descriptions for the four settings under `site_settings` in `config/locales/server.en.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The team link, role resolution, authorization base, and the "no credentials, no direct sign-in" invariant (plan.md delivery step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T003 [P] Create the team account fabricator (user, group, converting admin, optional categories) in `spec/fabricators/team_account_fabricator.rb`
- [X] T004 [P] Model spec for the link: uniqueness, eligibility, group rules, moderator/joining rule and site limit from data-model.md `team_accounts` "Validations", in `spec/models/team_account_spec.rb`
- [X] T005 [P] Service spec for role resolution: writer, manager, none, and every standing check in data-model.md "Role", including "is a team account" and "anonymous-mode shadow", in `spec/services/team_accounts/role_spec.rb`
- [X] T006 [P] Guardian spec for the base predicates of T015 (refusal paths for moderator, manager, writer, public, feature off) in `spec/lib/guardian/team_account_guardian_spec.rb`
- [X] T007 [P] Request spec for SC-001: password, email link, password reset, passkey, social login, single sign-on, one-time password and global API key with `Api-Username` all fail for a team account with the same response as an unknown account, send no mail, and still fail when `team_accounts_enabled` is off, in `spec/requests/team_accounts/direct_sign_in_spec.rb`
- [X] T008 [P] Model-level spec that each credential model of T016 to T019 refuses a record for a team account, added to the existing specs `spec/models/user_password_spec.rb`, `spec/models/user_second_factor_spec.rb`, `spec/models/user_security_key_spec.rb`, `spec/models/user_associated_account_spec.rb`, `spec/models/email_token_spec.rb`, `spec/models/user_email_spec.rb`, `spec/models/api_key_spec.rb`, `spec/models/user_api_key_spec.rb` and `spec/models/user_auth_token_spec.rb`

### Implementation of the foundation

- [X] T009 Generate the `create_team_accounts` migration with `bin/rails g migration` in `db/migrate/`, implementing data-model.md `team_accounts.id`, `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.review_before_publish`, `team_accounts.converted_by_id`, `team_accounts.created_at` and `team_accounts.updated_at`, with the indexes and foreign keys listed for that table
- [X] T010 Generate the `create_team_account_categories` migration in `db/migrate/`, implementing data-model.md `team_account_categories.id`, `team_account_categories.team_account_id`, `team_account_categories.category_id` and `team_account_categories.created_at`, with the indexes and cascading foreign keys listed for that table (depends on T009)
- [X] T011 Create the `TeamAccount` model with its associations and the validations listed under data-model.md `team_accounts` "Validations" (eligibility of `team_accounts.user_id`, group rules for `team_accounts.group_id`, moderator/joining rule, site limit against `max_team_accounts`) in `app/models/team_account.rb` (depends on T009)
- [X] T012 [P] Create the `TeamAccountCategory` model for data-model.md `team_account_categories.team_account_id` and `team_account_categories.category_id` in `app/models/team_account_category.rb` (depends on T010)
- [X] T013 Add the `team_account` association, `team_account?` (true only when the row exists, R2) and the request-scoped `team_actor` accessor (R4 consequence) in `app/models/user.rb`
- [X] T014 [P] Create `TeamAccounts::Role` returning `:manager`, `:writer` or `nil` from `group_users` on every call with the standing checks of data-model.md "Role" and no caching (R3) in `app/services/team_accounts/role.rb`
- [X] T015 Create the Guardian mixin with the base predicates from contracts/authorization.md "Definitions" (person, in good standing, writer, manager, team usable, may convert, may revert) and include it from `lib/guardian.rb`, in `lib/guardian/team_account_guardian.rb` (depends on T014)
- [X] T016 [P] Refuse creating credentials for a team account (R5, data-model.md invariant 1) in `app/models/user_password.rb`, `app/models/user_second_factor.rb` and `app/models/user_security_key.rb`
- [X] T017 [P] Refuse creating linked logins and client authorisations for a team account (R5) in `app/models/user_associated_account.rb`, `app/models/single_sign_on_record.rb` and `app/models/mcp_oauth_authorization.rb`
- [X] T018 [P] Refuse email tokens, email change requests and any address other than the placeholder for a team account (R5, FR-008) in `app/models/email_token.rb`, `app/models/email_change_request.rb` and `app/models/user_email.rb`
- [X] T019 [P] Refuse API keys, user API keys and auth tokens owned by a team account (R5; the user API key exception for a recorded manager is added in T135) in `app/models/api_key.rb`, `app/models/user_api_key.rb` and `app/models/user_auth_token.rb`
- [X] T020 Refuse team accounts unconditionally in `log_on_user`, refuse a global API key acting as a team account in `lookup_api_user`, and refuse user API keys owned by a team account, independent of the feature setting (R4, R5, design note 7), in `lib/auth/default_current_user_provider.rb`
- [X] T021 Return the existing generic failure and send no mail for a team account on password sign-in, forgot password, email login, passkey and single sign-on (R5) in `app/controllers/session_controller.rb`
- [X] T022 [P] Do the same for email-login, password-reset and one-time-password entry points in `app/controllers/users_controller.rb` and for social login callbacks in `app/controllers/users/omniauth_callbacks_controller.rb`
- [X] T023 [P] Add the actions `convert_to_team_account`, `revert_team_account`, `change_team_account_review` and `change_team_account_categories` with the next free ids, in the action enum, the staff-action list and the listable set (R16) in `app/models/user_history.rb`
- [X] T024 Add a logging method per new action, recording the acting person (who may be a non-staff manager), in `app/services/staff_action_logger.rb`, with the action names under `admin.logs.staff_actions.actions` in `config/locales/client.en.yml` (depends on T023)

**Checkpoint**: A fabricated team account cannot be signed in to or given a credential by any path; roles resolve from the group. User stories can begin.

---

## Phase 3: User Story 1 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts an eligible account, choosing the team group and categories, after confirming a summary; every previous way into the account stops working.

**Independent Test**: Convert an account that has a password, a second factor, a linked social login, an active session and a connected app; verify its identity and history are unchanged and that every previous way of signing in or connecting no longer works (quickstart.md scenario 1).

### Tests for User Story 1 ⚠️

- [X] T025 [P] [US1] Service spec for the summary: counts, every joining path including identity-provider groups, moderator status, other groups, credentials to remove, limit, ineligible reasons and digest (FR-005, R6) in `spec/services/team_accounts/conversion_summary_spec.rb`
- [X] T026 [P] [US1] Service spec for conversion: identity preserved (FR-002), everything in R6 "Purged" removed (FR-007), placeholder address (FR-008), digest mismatch, each refusal in FR-003/FR-004/FR-006/FR-010, removal of the account's own membership of the group (FR-018), staff action log entry, in `spec/services/team_accounts/convert_spec.rb`
- [X] T027 [P] [US1] Request spec for the summary and convert endpoints of contracts/http-api.md section 1: `201`, `409 summary_changed`, `422` messages (the limit message names the limit), `403` for moderators and managers, `403` naming the setting when the feature is off, in `spec/requests/admin/team_accounts_controller_spec.rb`
- [X] T028 [P] [US1] Specs for account and group lifecycle guards: admin cannot be granted to a team account, merge refused in either direction, team group cannot be destroyed, added to `spec/lib/guardian_spec.rb`, `spec/services/user_merger_spec.rb` and `spec/models/group_spec.rb`
- [X] T029 [P] [US1] System spec with page objects for the conversion flow, including refusal of an admin account, the admin's own account and an automatic group, in `spec/system/team_accounts/convert_spec.rb` and `spec/system/page_objects/modals/team_account_convert.rb`

### Implementation for User Story 1

- [X] T030 [US1] Implement `TeamAccounts::ConversionSummary` (facts, ineligible reasons and digest per contracts/http-api.md section 1, R6) in `app/services/team_accounts/conversion_summary.rb`
- [X] T031 [US1] Implement `TeamAccounts::Convert` under the credential lock and a site-wide mutex: recompute and compare the digest, create or use the group (new groups start per spec.md "Other assumptions", with the chosen first manager), write data-model.md `team_accounts.user_id`, `team_accounts.group_id`, `team_accounts.converted_by_id` and the `team_account_categories` rows, purge everything in R6, set the placeholder address, log the action, in `app/services/team_accounts/convert.rb` (depends on T030)
- [X] T032 [P] [US1] Create `TeamAccountSerializer` with the team object of contracts/http-api.md section 3 that conversion returns (account, review setting, categories) in `app/serializers/team_account_serializer.rb`
- [X] T033 [US1] Create `Admin::TeamAccountsController` with the summary and create actions calling the services, with the status codes of contracts/http-api.md section 1, in `app/controllers/admin/team_accounts_controller.rb`, and add the two admin routes in `config/routes.rb` (depends on T031, T032)
- [X] T034 [P] [US1] Add `team_account` and `can_convert_to_team_account` (contracts/http-api.md section 8) in `app/serializers/admin_detailed_user_serializer.rb`, and update the admin user model's `Fields` interface in `frontend/discourse/admin/models/admin-user.ts` and the type test `frontend/discourse/type-tests/models/admin-users-test.ts`
- [X] T035 [P] [US1] Make `can_grant_admin?` false for a team account (data-model.md invariant 2, FR-017) in `lib/guardian.rb`
- [X] T036 [P] [US1] Refuse merging while either account is a team account (R17) in `app/services/user_merger.rb` and `can_merge_users?` in `lib/guardian/user_guardian.rb`
- [X] T037 [US1] Refuse destroying a group that backs a team account (R17) in `app/models/group.rb`, returning `422` from `app/controllers/admin/groups_controller.rb`
- [X] T038 [US1] Build the conversion modal with FormKit and ui-kit primitives: group choice (existing, or new pre-filled as "<username>-team" with first manager), categories, summary step with explicit confirmation, reload on `summary_changed`, in `frontend/discourse/admin/components/team-account-convert-modal.gjs`
- [X] T039 [US1] Add the "Convert to team account" action and the team account details panel to the admin user page in `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js` (depends on T034, T038)
- [X] T040 [P] [US1] Add the conversion strings (modal, summary, refusals, ineligible reasons) in `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: An admin can convert an account end to end; SC-001 and SC-003 hold.

---

## Phase 4: User Story 2 - Writer replies and creates topics as the team (Priority: P1)

**Goal**: A writer in a team category picks the team in the composer and the post is published as the team account, with the writer recorded privately.

**Independent Test**: With a converted account and one writer, reply and create a topic as the team in a team category; the community sees only the team account as author, and the same writer is refused outside the team categories (quickstart.md scenario 2).

### Tests for User Story 2 ⚠️

- [X] T041 [P] [US2] Create the attribution fabricator in `spec/fabricators/team_post_attribution_fabricator.rb` and the model spec (presence rule, enums, survival without the writer) in `spec/models/team_post_attribution_spec.rb`
- [X] T042 [P] [US2] Spec for the composite guardian: the allowlisted posting predicates come from the team account, every other boolean predicate needs both, non-boolean lookups come from the writer, plus a spec that enumerates `Guardian` predicates and fails if one outside the allowlist is answered from the team account alone (design note 2), in `spec/lib/team_accounts/acting_guardian_spec.rb`
- [X] T043 [P] [US2] Service specs for the preconditions of R7 (role, team usable, team category, not a personal message, visible to the writer) and for creation (author, post count, closed topic and higher trust level accepted, staff-only options not applied, per-person limit) in `spec/services/team_accounts/acting_context_spec.rb` and `spec/services/team_accounts/create_post_spec.rb`
- [X] T044 [P] [US2] Request spec for FR-024: identical status and body for unknown team, non-member, team-account caller and feature off on `POST /posts` with `as_team_account_id`, in `spec/requests/team_accounts/uniform_refusal_spec.rb`
- [X] T045 [P] [US2] Request spec for SC-008 on posting: a topic the writer cannot see gives today's unseen-topic response and reveals nothing, in `spec/requests/team_accounts/no_borrowed_reading_spec.rb`
- [X] T046 [P] [US2] Request spec for SC-006 on creation: every topic and reply made as the team has an attribution row, including content queued by the site's ordinary approval rules, in `spec/requests/team_accounts/attribution_spec.rb`
- [X] T047 [P] [US2] Cases for `as_team_account_id` on create (acceptance scenarios 2.3 to 2.8, API key acting user and `write` scope per FR-025, `429` for the safeguard) added to `spec/requests/posts_controller_spec.rb`
- [X] T048 [P] [US2] Component test for the author picker (shown only in a team category, several teams, clear selected identity, remembered choice per topic) in `frontend/discourse/tests/integration/components/team-author-picker-test.gjs`
- [X] T049 [P] [US2] Acceptance test for composing as the team, including refusal on submit keeping the draft and switching to *Me*, in `frontend/discourse/tests/acceptance/team-accounts-composer-test.js`
- [X] T050 [P] [US2] Acceptance test that no reply or edit presence is published while the team identity is selected, in `plugins/discourse-presence/test/javascripts/acceptance/team-account-presence-test.js`
- [X] T051 [P] [US2] System spec with page object for replying and creating a topic as the team in `spec/system/team_accounts/post_as_team_spec.rb` and `spec/system/page_objects/components/team_author_picker.rb`

### Implementation for User Story 2

- [X] T052 [US2] Generate the `create_team_post_attributions` migration in `db/migrate/`, implementing data-model.md `team_post_attributions.id`, `team_post_attributions.post_id`, `team_post_attributions.reviewable_id`, `team_post_attributions.team_account_user_id`, `team_post_attributions.user_id`, `team_post_attributions.action`, `team_post_attributions.via`, `team_post_attributions.post_version`, `team_post_attributions.post_revision_number` and `team_post_attributions.created_at`, with the indexes, the check constraint and no cascading foreign keys as listed for that table
- [X] T053 [US2] Create the `TeamPostAttribution` model with enums for data-model.md `team_post_attributions.action` and `team_post_attributions.via` and the presence rule for `team_post_attributions.post_id` / `team_post_attributions.reviewable_id` in `app/models/team_post_attribution.rb` (depends on T052)
- [X] T054 [P] [US2] Implement `TeamAccounts::ActingGuardian` per R7: explicit allowlist answered by the team account, conjunction for every other boolean predicate, writer's guardian for non-boolean lookups, and a clamped acting user (the lower of the two standings) in `lib/team_accounts/acting_guardian.rb`
- [X] T055 [US2] Implement `TeamAccounts::ActingContext`: resolve team and role with the same first failing step for "no such team" and "not on the team" (design note 12), check the R7 preconditions, and build the acting guardian, in `app/services/team_accounts/acting_context.rb` (depends on T054)
- [X] T056 [US2] Add the `team_writer:` option and write the attribution row inside the creator's transaction when the author is a team account (data-model.md `team_post_attributions.user_id`, `team_post_attributions.action`, `team_post_attributions.via`, `team_post_attributions.post_version`; R8), and route direct `@user.staff?` reads through the acting guardian (design note 3), in `lib/post_creator.rb` and `lib/topic_creator.rb` (depends on T053)
- [X] T057 [P] [US2] Make privilege reads for team posts use the clamped acting user (design note 3) in `lib/validators/post_validator.rb`
- [X] T058 [US2] Pass `team_writer` and the acting guardian through, and for content queued by the site's ordinary rules store the writer as an attribution keyed by data-model.md `team_post_attributions.reviewable_id` (not in the reviewable payload) and attach it to the post on approval (R8), in `lib/new_post_manager.rb` and `app/models/reviewable_queued_post.rb` (depends on T056)
- [X] T059 [US2] Implement `TeamAccounts::CreatePost`: acting context, per-person `RateLimiter` with `apply_limit_to_staff` using the two safeguard settings (R11, FR-022), then `NewPostManager` with the team account as author; `current_user` stays the writer (design note 1), in `app/services/team_accounts/create_post.rb` (depends on T055, T058)
- [X] T060 [US2] Accept `as_team_account_id` on create and call the service, with the responses of contracts/http-api.md section 2 (`POST /posts`), in `app/controllers/posts_controller.rb` (depends on T059)
- [X] T061 [P] [US2] Add `team_accounts` (contracts/http-api.md section 8; one indexed existence check when the user holds no role) in `app/serializers/current_user_serializer.rb`, and update the `Fields` interface in `frontend/discourse/app/models/user.ts` and the type test `frontend/discourse/type-tests/models/user-test.ts`
- [X] T062 [P] [US2] Create the client service holding the user's teams and the remembered author choice per topic in the key-value store (R19) in `frontend/discourse/app/services/team-accounts.js`
- [X] T063 [US2] Serialize `as_team_account_id` on create and expose the selected author, updating the `Fields` interface in `frontend/discourse/app/models/composer.ts` and the type test `frontend/discourse/type-tests/models/composer-test.ts`
- [X] T064 [US2] Build the author picker (Me or each team whose categories include the current one; team avatar shown when selected) in `frontend/discourse/app/components/composer/team-author-picker.gjs` and render it from `frontend/discourse/app/components/composer-container.gjs` (depends on T062, T063)
- [X] T065 [US2] On a team refusal at submit, keep the draft, set the picker to *Me* and show the reason (R19, edge case "writer loses access") in `frontend/discourse/app/services/composer.js`
- [X] T066 [P] [US2] Do not join the reply or edit presence channel while the team identity is selected (R9) in `plugins/discourse-presence/assets/javascripts/discourse/components/composer-presence-display.gjs`
- [X] T067 [P] [US2] Add picker labels and refusal reasons in `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: Writers post as the team in team categories; nothing else of the account is conferred.

---

## Phase 5: User Story 3 - Team membership follows the team group (Priority: P1)

**Goal**: Adding or removing people on the team group immediately grants or ends team abilities, and the ways of joining a team group cannot be widened without an admin.

**Independent Test**: Add a person to the team group and confirm they can post as the team; remove them and confirm every form of team access stops at once (quickstart.md scenario 3).

### Tests for User Story 3 ⚠️

- [X] T068 [P] [US3] Request spec for SC-004 on posting: after removal from the group, after demotion, and after suspension or silencing, the very next post as the team is refused and `team_accounts` no longer lists the team; a person joining by open joining, membership request or email domain on a non-moderator team becomes a writer, in `spec/requests/team_accounts/removal_spec.rb`
- [X] T069 [P] [US3] Specs for group guards: validation for a group backing a moderator team account, team account cannot join a team group, added to `spec/models/group_spec.rb` and `spec/models/group_user_spec.rb`
- [X] T070 [P] [US3] Request cases: a non-admin turning on open joining, email-domain or identity-provider membership for a team group gets `403`, an admin gets `422` for a moderator team account, granting moderation is refused while an automatic joining option is on, and membership changes appear in the group's history, added to `spec/requests/groups_controller_spec.rb`, `spec/requests/admin/groups_controller_spec.rb` and `spec/requests/admin/users_controller_spec.rb`

### Implementation for User Story 3

- [X] T071 [US3] Add the validation that a group backing a moderator team account has no open joining, email-domain or identity-provider membership (data-model.md invariant 4, R17) in `app/models/group.rb`
- [X] T072 [P] [US3] Refuse adding a team account to a group that backs a team account (data-model.md invariant 3, FR-018) in `app/models/group_user.rb`
- [X] T073 [US3] Require an admin to turn on an automatic joining option for a team group (contracts/http-api.md section 7) in `app/controllers/groups_controller.rb` and `app/controllers/admin/groups_controller.rb`
- [X] T074 [P] [US3] Make `can_grant_moderation?` false while the account's team group has an automatic joining option (FR-017) in `lib/guardian.rb`
- [X] T075 [P] [US3] Add the refusal messages for T071 to T074 in `config/locales/server.en.yml`

**Checkpoint**: US1 to US3 together replace the shared password: convert, post, staff the team from the group page.

---

## Phase 6: User Story 4 - Team and staff can see who wrote each team post (Priority: P2)

**Goal**: Writers, managers and staff see "Written by @alice" on team posts; nobody else can learn the writer from any surface.

**Independent Test**: Publish a team post as a writer; view it as another writer, a manager, a staff member, an ordinary member and an anonymous visitor; only the first three see the writer (quickstart.md scenario 4).

### Tests for User Story 4 ⚠️

- [X] T076 [P] [US4] Request spec for SC-007: for member and anonymous viewers no `team_writer`, `team_editor` or attribution appears in `/posts/:id.json`, `/t/:id.json`, revision history, the writer's activity, search, notifications, MessageBus messages or webhook payloads without opt-in; independent of group member visibility (FR-044), in `spec/requests/team_accounts/writer_privacy_spec.rb`
- [X] T077 [P] [US4] Guardian cases for `can_see_team_post_writer?` (staff, current writer, current manager, former member, reverted account is staff only) added to `spec/lib/guardian/team_account_guardian_spec.rb`
- [X] T078 [P] [US4] Specs that the webhook serializer never includes the writer and the delivery job adds it only for opted-in hooks, added to `spec/models/web_hook_spec.rb` and `spec/jobs/emit_web_hook_event_spec.rb`
- [X] T079 [P] [US4] Specs that destroying the writer nulls the attribution and merging re-points it (FR-046), added to `spec/services/user_destroyer_spec.rb` and `spec/services/user_merger_spec.rb`
- [X] T080 [P] [US4] Component test for the "Written by" line, including a removed user, in `frontend/discourse/tests/integration/components/team-writer-test.gjs`

### Implementation for User Story 4

- [X] T081 [US4] Add `can_see_team_post_writer?(post)` per R9 in `lib/guardian/team_account_guardian.rb`
- [X] T082 [US4] Preload attributions per page of posts so rendering adds no N+1 (plan.md "Performance Goals") in `lib/topic_view.rb`
- [X] T083 [US4] Add `team_writer` under the predicate (contracts/http-api.md section 8) in `app/serializers/post_serializer.rb`, and update the `Fields` interface in `frontend/discourse/app/models/post.ts` and the type test `frontend/discourse/type-tests/models/post-test.ts` (depends on T081, T082)
- [X] T084 [P] [US4] Create `TeamPostAttributionSerializer` with the shape of `GET /posts/:id/team-attributions` (removed users shown as removed) in `app/serializers/team_post_attribution_serializer.rb`
- [X] T085 [US4] Add the `team_attributions` action, `404` for callers who may not see the writer, in `app/controllers/posts_controller.rb` and its route in `config/routes.rb` (depends on T081, T084)
- [X] T086 [P] [US4] Add `team_editor` under the predicate in `app/serializers/post_revision_serializer.rb`
- [X] T087 [P] [US4] Generate the `add_include_team_post_writer_to_web_hooks` migration in `db/migrate/` for data-model.md `web_hooks.include_team_post_writer`, and permit the attribute in `app/models/web_hook.rb` and `app/controllers/admin/web_hooks_controller.rb`
- [X] T088 [US4] Always omit `team_writer` in `app/serializers/web_hook_post_serializer.rb` and add it per hook in the delivery job only when data-model.md `web_hooks.include_team_post_writer` is true (design note 5, FR-047) in `app/jobs/regular/emit_web_hook_event.rb` (depends on T087)
- [X] T089 [P] [US4] Expose the opt-in in `app/serializers/admin_web_hook_serializer.rb`, the form `frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs` and the `Fields` interface in `frontend/discourse/admin/models/web-hook.ts` (depends on T087)
- [X] T090 [P] [US4] Null data-model.md `team_post_attributions.user_id` when the writer is destroyed in `app/services/user_destroyer.rb` and re-point it on merge in `app/services/user_merger.rb` (FR-046)
- [X] T091 [US4] Build the "Written by @alice" line in `frontend/discourse/app/components/post/team-writer.gjs` and render it under team posts from the post component in `frontend/discourse/app/components/post/` (depends on T083)
- [X] T092 [P] [US4] Add the attribution strings and the webhook option label in `config/locales/client.en.yml`

**Checkpoint**: Attribution is visible to exactly the audience of FR-044.

---

## Phase 7: User Story 5 - Writer edits a team post (Priority: P2)

**Goal**: Writers and managers edit the content of any post authored by the team account that they can see, saved under the team account and attributed privately to the editor.

**Independent Test**: As a writer who did not write the original, edit a team post (including one from before conversion) and confirm the change is saved under the team account and attributed internally to the editor (quickstart.md scenario 5).

### Tests for User Story 5 ⚠️

- [X] T093 [P] [US5] Service spec: any team-authored visible post is editable (other writer's, pre-conversion, moved outside team categories), the team account's edit rules apply (time limit, grace period, locked), refused for other authors, personal messages and unseen posts, in `spec/services/team_accounts/edit_post_spec.rb`
- [X] T094 [P] [US5] Cases for `as_team_account_id` on update: public editor columns hold the team account (data-model.md invariant 6), title, category and tag changes only where the caller could make them, delete not conferred (FR-023), added to `spec/requests/posts_controller_spec.rb`
- [X] T095 [P] [US5] Edit cases added to the guarantee specs: an attribution row for every edit including grace-period edits in `spec/requests/team_accounts/attribution_spec.rb`; no content returned for unseen posts in `spec/requests/team_accounts/no_borrowed_reading_spec.rb`; uniform refusal on `PUT /posts/:id` in `spec/requests/team_accounts/uniform_refusal_spec.rb`; edit refused after removal in `spec/requests/team_accounts/removal_spec.rb`

### Implementation for User Story 5

- [X] T096 [US5] Add the `team_writer:` option and write an attribution row for every edit as a team account, including edits folded into the post without a revision (data-model.md `team_post_attributions.post_revision_number`, `team_post_attributions.post_version`; design note 4), in `lib/post_revisor.rb`
- [X] T097 [US5] Add the edit-eligibility predicates (time limit, grace period, locked) to the allowlist answered by the team account in `lib/team_accounts/acting_guardian.rb` and the FR-026 eligibility check (authored by the team account, not a personal message, visible to the person) in `app/services/team_accounts/acting_context.rb`
- [X] T098 [US5] Implement `TeamAccounts::EditPost`: acting context, per-person limiter, `PostRevisor` with the team account as editor and the person only as `team_writer`; content and edit reason for the team, other fields only as the caller, in `app/services/team_accounts/edit_post.rb` (depends on T096, T097)
- [X] T099 [US5] Accept `as_team_account_id` on update with the responses of contracts/http-api.md section 2 (`PUT /posts/:id`) in `app/controllers/posts_controller.rb` (depends on T098)
- [X] T100 [US5] Add `team_account_id` when the caller may edit the post as that team (contracts/http-api.md section 8) in `app/serializers/post_serializer.rb`, updating `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts`
- [X] T101 [US5] Show Edit on such posts and open the composer with the team selected, sending `as_team_account_id` on save, in `frontend/discourse/app/models/post.ts`, `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js` (depends on T100)

**Checkpoint**: Team posts are maintainable by the current team, with the editor recorded.

---

## Phase 8: User Story 6 - Review before publish (Priority: P2)

**Goal**: With review on, what writers submit as the team waits for a manager or staff member; managers publish directly.

**Independent Test**: Turn review on, submit a reply, a new topic and an edit as a writer, and confirm none is visible to the community until a manager approves it (quickstart.md scenario 6).

### Tests for User Story 6 ⚠️

- [X] T102 [P] [US6] Model spec: two actions only, approval without `skip_guardian` at approval time with attribution to the writer, failure reasons leave the item pending, rejection messages the writer, stale edit refused, in `spec/models/reviewable_team_post_spec.rb`
- [X] T103 [P] [US6] Request spec for SC-005: reply, topic and edit by a writer are invisible before approval and the old text stays for an edit; queue visibility (manager and staff yes; author sees own status only; other writers, public and category group moderators no); `409` for a second pending edit; manager posts publish; items stay queued when review is turned off, in `spec/requests/team_accounts/review_spec.rb`
- [X] T104 [P] [US6] Queue-visibility cases for managers and category group moderators added to `spec/models/reviewable_spec.rb`, and the service spec for the review setting (manager and staff allowed, writer refused, logged) in `spec/services/team_accounts/update_settings_spec.rb`
- [X] T105 [P] [US6] System spec with page object for submit, approve and reject in `spec/system/team_accounts/review_spec.rb` and `spec/system/page_objects/components/reviewable_team_post.rb`

### Implementation for User Story 6

- [X] T106 [US6] Create `ReviewableTeamPost` using the existing columns as assigned in data-model.md "`ReviewableTeamPost` uses existing columns" (`reviewables.created_by_id`, `reviewables.target_created_by_id`, `reviewables.topic_id`, `reviewables.category_id`, `reviewables.reviewable_by_moderator`, `reviewables.payload`, `reviewables.target_type`, `reviewables.target_id`, `reviewables.status`) with exactly the actions `approve_team_post` and `reject_team_post` (R10, design note 10) in `app/models/reviewable_team_post.rb`
- [X] T107 [US6] Implement approval (create through `PostCreator`, or apply through `PostRevisor` for kind `edit`, as the team account with `team_writer`, refusing with a reason when the link is gone, the account may not post there, or `payload.base_version` is stale) and rejection (system message to the writer) in `app/models/reviewable_team_post.rb`, with the messages in `config/locales/server.en.yml` (depends on T106)
- [X] T108 [US6] Admit a team's current managers to `ReviewableTeamPost` rows in `viewable_by` and keep them from category group moderators in `app/models/reviewable.rb`; extend `can_see_review_queue?` in `lib/guardian/user_guardian.rb` and add `can_review_team_post?` in `lib/guardian/team_account_guardian.rb`
- [X] T109 [US6] Hold writers' topics and replies when data-model.md `team_accounts.review_before_publish` is on and the actor is a writer, returning the enqueued shape with `pending_post.team_review` (FR-030, FR-032), in `app/services/team_accounts/create_post.rb` and `app/controllers/posts_controller.rb` (depends on T106)
- [X] T110 [US6] Hold writers' edits as kind `edit` leaving the published post untouched, at most one pending per post (`409`), returning `202` with `pending_edit` (FR-031, R10), in `app/services/team_accounts/edit_post.rb` and `app/controllers/posts_controller.rb` (depends on T106)
- [X] T111 [P] [US6] Create `ReviewableTeamPostSerializer` with `team_account`, `kind` and the diff for edits (contracts/http-api.md section 6) in `app/serializers/reviewable_team_post_serializer.rb`
- [X] T112 [US6] Implement `TeamAccounts::UpdateSettings` for data-model.md `team_accounts.review_before_publish` (managers and staff only, logged with `change_team_account_review`) in `app/services/team_accounts/update_settings.rb`, and expose it as `PUT /g/:group_name/team` in `app/controllers/groups_controller.rb` and `config/routes.rb`
- [X] T113 [US6] Build the review queue item (writer, team, kind, diff for edits) in `frontend/discourse/app/components/reviewable/team-post.gjs`, updating `frontend/discourse/app/models/reviewable.ts` if its fields change
- [X] T114 [US6] Show "awaiting approval" to the writer for held posts and held edits in `frontend/discourse/app/services/composer.js`, with the strings in `config/locales/client.en.yml`

**Checkpoint**: Nothing a writer submits on a review-on team reaches the community without a recorded approval. Until US9 adds the Team tab, the setting is changed through the endpoint.

---

## Phase 9: User Story 7 - Manager switches into the team account (Priority: P2)

**Goal**: A manager switches their own session into the team account to run its inbox and preferences, with a banner and "Switch back", and can connect the mobile app; the switch ends the moment they stop qualifying.

**Independent Test**: As a manager, switch, read and answer a team personal message, change the avatar, switch back, and confirm you are in your own account; confirm a writer cannot switch (quickstart.md scenario 7).

### Tests for User Story 7 ⚠️

- [X] T115 [P] [US7] Service specs for "may switch" in contracts/authorization.md (manager, feature on, account usable, FR-036, interactive own session only) and for starting and ending a switch, in `spec/services/team_accounts/switch_policy_spec.rb`, `spec/services/team_accounts/start_switch_spec.rb` and `spec/services/team_accounts/end_switch_spec.rb`
- [X] T116 [P] [US7] Model spec for session records (one transition to ended, end reasons) in `spec/models/team_account_session_spec.rb`
- [X] T117 [P] [US7] Token and provider cases: the token resolves to the team account only while the policy passes, falls back to the owner and closes the record otherwise, lifetime equals an ordinary session (SC-009), app key policy and revocation, at most 3 extra queries per switched request, added to `spec/models/user_auth_token_spec.rb` and `spec/lib/auth/default_current_user_provider_spec.rb`
- [X] T118 [P] [US7] Request spec for the switch and session endpoints of contracts/http-api.md section 4, including uniform `403` for every refusal, in `spec/requests/team_accounts_controller_spec.rb`
- [X] T119 [P] [US7] Request spec for FR-039: every action listed under "While switched" in contracts/authorization.md is refused on a switched session and on a team app connection, in `spec/requests/team_accounts/switched_restrictions_spec.rb`
- [X] T120 [P] [US7] Switch cases added to the guarantee specs: the next switched request and the next app-key request after loss of ownership, FR-036, suspension, sign-out everywhere and feature off act as the owner or fail, and no push is sent, in `spec/requests/team_accounts/removal_spec.rb`; posts and edits while switched, on an app connection and under admin impersonation are attributed, in `spec/requests/team_accounts/attribution_spec.rb`
- [X] T121 [P] [US7] Component test for the banner in `frontend/discourse/tests/integration/components/team-switch-notice-test.gjs` and acceptance test for the switch entry in the user menu in `frontend/discourse/tests/acceptance/team-accounts-user-menu-test.js`
- [X] T122 [P] [US7] System spec for switch, inbox reply, avatar change, refused credential actions, switch back and role removal mid-session in `spec/system/team_accounts/switch_spec.rb` and `spec/system/page_objects/components/team_switch_notice.rb`

### Implementation for User Story 7

- [X] T123 [US7] Generate the `create_team_account_sessions` migration in `db/migrate/`, implementing data-model.md `team_account_sessions.id`, `team_account_sessions.team_account_user_id`, `team_account_sessions.user_id`, `team_account_sessions.kind`, `team_account_sessions.user_auth_token_id`, `team_account_sessions.user_api_key_id`, `team_account_sessions.client_ip`, `team_account_sessions.user_agent`, `team_account_sessions.started_at`, `team_account_sessions.ended_at` and `team_account_sessions.end_reason`, with the indexes listed for that table
- [X] T124 [P] [US7] Generate the `add_team_account_to_user_auth_tokens` migration in `db/migrate/` for data-model.md `user_auth_tokens.team_account_user_id` and `user_auth_tokens.team_switched_at`
- [X] T125 [P] [US7] Generate the `add_acting_user_to_user_api_keys` migration in `db/migrate/` for data-model.md `user_api_keys.acting_user_id` and its index
- [X] T126 [US7] Create the `TeamAccountSession` model with enums for data-model.md `team_account_sessions.kind` and `team_account_sessions.end_reason` and the single `active → ended` transition in `app/models/team_account_session.rb` (depends on T123)
- [X] T127 [US7] Implement `TeamAccounts::SwitchPolicy` per contracts/authorization.md "May switch" in `app/services/team_accounts/switch_policy.rb`
- [X] T128 [US7] Add the third branch to `#user`: return the team account only while the policy passes for the token's owner, set `team_actor`, and otherwise clear data-model.md `user_auth_tokens.team_account_user_id` / `user_auth_tokens.team_switched_at` and close the session record with its reason (R4, data-model.md invariant 8, design note 7); null `team_account_sessions.user_auth_token_id` and record "signed out" when the token is destroyed, in `app/models/user_auth_token.rb` (depends on T124, T126, T127)
- [X] T129 [US7] Implement `TeamAccounts::StartSwitch` and `TeamAccounts::EndSwitch` (mark the manager's own token, write and close the session record; switching back can only return to the token's owner) in `app/services/team_accounts/start_switch.rb` and `app/services/team_accounts/end_switch.rb` (depends on T128)
- [X] T130 [P] [US7] Create `TeamAccountSessionSerializer` (contracts/http-api.md section 4) in `app/serializers/team_account_session_serializer.rb`
- [X] T131 [US7] Create `TeamAccountsController` with switch, switch back, session list and end-session actions (session list for admins and the team's managers), in `app/controllers/team_accounts_controller.rb`, with routes in `config/routes.rb` (depends on T129, T130)
- [X] T132 [US7] Create the shared guard refusing the FR-039 actions for a principal with `team_actor` in `app/controllers/concerns/team_switch_restrictions.rb`, and apply it in `app/controllers/users_controller.rb`, `app/controllers/session_controller.rb`, `app/controllers/user_api_keys_controller.rb`, `app/controllers/users/omniauth_callbacks_controller.rb`, `app/controllers/mcp_oauth_authorizations_controller.rb`, `app/controllers/export_csv_controller.rb`, `app/controllers/anonymous_actions_controller.rb`, `app/controllers/admin/impersonate_controller.rb` and `app/controllers/admin/team_accounts_controller.rb`
- [X] T133 [US7] Take the writer from `user.team_actor` when no `team_writer:` is given (data-model.md `team_post_attributions.via` values for switched session, app connection, admin impersonation and system), and apply the per-person limiter while switched (R8, R11), in `lib/post_creator.rb` and `lib/post_revisor.rb`
- [X] T134 [US7] Set `team_actor` when an admin impersonates a team account, without changing impersonation behaviour (R4 consequence), in `app/models/user_auth_token.rb` and `lib/auth/default_current_user_provider.rb`
- [X] T135 [US7] Allow a user API key owned by a team account only with data-model.md `user_api_keys.acting_user_id` set and only the scopes allowed in R14, in `app/models/user_api_key.rb`; record the switched manager and open a session record of kind app connection on authorisation in `app/controllers/user_api_keys_controller.rb` (depends on T125, T126)
- [X] T136 [US7] Run the switch policy for the recorded manager on every app-key request, setting `team_actor` and revoking the key on failure (R14), in `lib/auth/default_current_user_provider.rb` (depends on T135)
- [X] T137 [P] [US7] Run the switch policy before every push to a team app connection (design note 8) in `app/services/push_notification_pusher.rb` and `app/services/hub_push_notification_pusher.rb`
- [X] T138 [US7] Add `acting_user` to the connected-apps listing (the `user_api_keys` attribute) in `app/serializers/user_serializer.rb`, updating `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T139 [US7] Add `team_switch` and each team's `can_switch` (contracts/http-api.md section 8) in `app/serializers/current_user_serializer.rb`, updating `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T140 [US7] Build the banner "You are working as @Support — Switch back" beside `impersonation-notice.gjs` in `frontend/discourse/app/components/team-switch-notice.gjs` and render it on every page from `frontend/discourse/app/components/glimmer-site-header.gjs` (depends on T139)
- [X] T141 [US7] Add "Switch to @team" entries for teams with `can_switch` in `frontend/discourse/app/components/user-menu/profile-tab-content.gjs`, calling the switch endpoint and reloading
- [X] T142 [P] [US7] Build the team session list with "end session" in `frontend/discourse/app/components/user-preferences/team-sessions.gjs`
- [X] T143 [P] [US7] Add the switch, banner, session and refusal strings in `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: Managers run the team's inbox from their own sign-in; no credential for the team account is ever issued.

---

## Phase 10: User Story 8 - Team notifications in each member's own menu (Priority: P3)

**Goal**: Writers and managers see the team account's notifications in a Team tab of their own menu, limited to what each of them may see; the shared mailbox receives safe notification emails.

**Independent Test**: Mention the team account in a team-category topic and send it a personal message; a writer sees the mention but not the message, and marking it read clears it for the whole team (quickstart.md scenario 8).

### Tests for User Story 8 ⚠️

- [X] T144 [P] [US8] Service specs: limited and full viewers per R12, list and count use the same condition, mark read only for visible notifications and for the team, in `spec/services/team_accounts/list_notifications_spec.rb` and `spec/services/team_accounts/mark_notifications_read_spec.rb`
- [X] T145 [P] [US8] Request cases for the three endpoints of contracts/http-api.md section 5 added to `spec/requests/team_accounts_controller_spec.rb`, with notification cases added to `spec/requests/team_accounts/no_borrowed_reading_spec.rb` (personal messages, restricted categories, whispers never listed or counted), `spec/requests/team_accounts/uniform_refusal_spec.rb` and `spec/requests/team_accounts/removal_spec.rb`
- [X] T146 [P] [US8] Mailer and receiver specs: delivered only when a shared mailbox exists, no reply key, unsubscribe, preference or email-login link, the headers of R13, and incoming mail carrying the header is discarded, in `spec/mailers/team_account_notification_mailer_spec.rb` and `spec/lib/email/receiver_spec.rb`
- [X] T147 [P] [US8] Acceptance cases for the Team tab and the combined badge added to `frontend/discourse/tests/acceptance/team-accounts-user-menu-test.js`

### Implementation for User Story 8

- [X] T148 [US8] Implement `TeamAccounts::ListNotifications` with one shared visibility scope for list and totals (R12, FR-048) in `app/services/team_accounts/list_notifications.rb`
- [X] T149 [P] [US8] Implement `TeamAccounts::MarkNotificationsRead` limited to what the caller can see (FR-049) in `app/services/team_accounts/mark_notifications_read.rb`
- [X] T150 [US8] Add the notifications, totals and mark-read actions in `app/controllers/team_accounts_controller.rb` and their routes in `config/routes.rb` (depends on T148, T149)
- [X] T151 [US8] Publish a contentless ping to a channel restricted to the team group when a team account's notification state changes; never publish counts (design note 9), in `app/models/user.rb`
- [X] T152 [P] [US8] Add `team_unread_notifications` for the viewer (contracts/http-api.md section 8) in `app/serializers/current_user_serializer.rb`, updating `frontend/discourse/app/models/user.ts` and `frontend/discourse/type-tests/models/user-test.ts`
- [X] T153 [US8] Subscribe to the ping and fetch the caller's own totals in `frontend/discourse/app/services/team-accounts.js`
- [X] T154 [US8] Build the Team tab list in `frontend/discourse/app/components/user-menu/team-notifications-list.js`, register the tab and combine the badge count in `frontend/discourse/app/components/user-menu/menu.gjs` (depends on T153)
- [X] T155 [P] [US8] Create the mailer per R13 in `app/mailers/team_account_notification_mailer.rb` with templates `app/views/team_account_notification_mailer/notification.text.erb` and `app/views/team_account_notification_mailer/notification.html.erb`
- [X] T156 [US8] Route notification email for a team account to that mailer when the team group has a shared mailbox (data-model.md "Team group"), otherwise send none, in `app/jobs/regular/user_email.rb` (depends on T155)
- [X] T157 [P] [US8] Discard incoming mail carrying the team notification header or message id, regardless of `block_auto_generated_emails`, in `lib/email/receiver.rb`
- [X] T158 [P] [US8] Add the tab, empty-state and email strings in `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: Whoever is online picks up team mentions without seeing anything they could not see as themselves.

---

## Phase 11: User Story 9 - Team page (Priority: P3)

**Goal**: The team group's page has a Team tab listing writers, managers, team categories, the review setting and recent team posts, where managers and staff change categories and the review setting.

**Independent Test**: Open the Team tab as a manager, a writer and an ordinary member; settings can only be changed by managers and staff and the writers of recent posts are only shown to the team and staff (quickstart.md scenario 9).

### Tests for User Story 9 ⚠️

- [X] T159 [P] [US9] Request cases for `GET` and `PUT /g/:group_name/team` (contracts/http-api.md section 3): `404` for non-team non-staff, categories and recent posts limited to what the caller sees, `422` for a category the caller cannot see (staff included), `403` for writers, added to `spec/requests/groups_controller_spec.rb`; category cases added to `spec/services/team_accounts/update_settings_spec.rb`
- [X] T160 [P] [US9] System spec with page object for the Team tab as manager, writer and ordinary member in `spec/system/team_accounts/team_tab_spec.rb` and `spec/system/page_objects/pages/group_team.rb`

### Implementation for User Story 9

- [X] T161 [US9] Extend the team object with `managers`, `writers`, `recent_posts` (writer only under `can_see_team_post_writer?`), `my_pending`, `can_manage` and `can_switch`, without N+1, in `app/serializers/team_account_serializer.rb`
- [X] T162 [US9] Add the `team` read action (`404` unless on the team or staff) in `app/controllers/groups_controller.rb` and its route in `config/routes.rb`, with `can_see_team?` in `lib/guardian/team_account_guardian.rb` (depends on T161)
- [X] T163 [US9] Accept `category_ids` in `TeamAccounts::UpdateSettings`: each added data-model.md `team_account_categories.category_id` must be visible to the person making the change (FR-052), logged with `change_team_account_categories` (FR-012), in `app/services/team_accounts/update_settings.rb`
- [X] T164 [P] [US9] Add `is_team_group` and `can_see_team` in `app/serializers/group_show_serializer.rb`, updating the `Fields` interface in `frontend/discourse/app/models/group.ts` and the type test `frontend/discourse/type-tests/models/group-test.ts`
- [X] T165 [US9] Add the `group.team` route in `frontend/discourse/app/routes/app-route-map.js` and `frontend/discourse/app/routes/group/team.js`, and the Team tab link (shown when `can_see_team`) in `frontend/discourse/app/templates/group.gjs` (depends on T164)
- [X] T166 [P] [US9] Build the members lists in `frontend/discourse/app/components/group-team-members.gjs` and the recent posts list in `frontend/discourse/app/components/group-team-recent-posts.gjs`
- [X] T167 [P] [US9] Build the settings form (review setting, team categories; read-only for writers) with FormKit in `frontend/discourse/app/components/group-team-settings-form.gjs`
- [X] T168 [US9] Compose the page in `frontend/discourse/app/templates/group/team.gjs` with its strings in `config/locales/client.en.yml` (depends on T165, T166, T167)

**Checkpoint**: Managers run the team from the group page without an admin.

---

## Phase 12: User Story 10 - Admin reverts a team account (Priority: P3)

**Goal**: An admin turns a team account back into a normal account that can be recovered only through an admin-supplied email address; all team access ends.

**Independent Test**: Revert a team account with an active switched session, a connected app and a pending queued post; all team access ends and the account can be recovered only through the admin-supplied address (quickstart.md scenario 10).

### Tests for User Story 10 ⚠️

- [X] T169 [P] [US10] Service spec: link removed, session records closed with reason "reverted", app connections revoked, pending team reviewables rejected with a message to each writer, account left without password and inactive, reset sent only to a valid unused address, sign-in impossible until that address is confirmed, attributions kept and staff-only, logged, in `spec/services/team_accounts/revert_spec.rb`
- [X] T170 [P] [US10] Request cases for `DELETE /admin/users/:user_id/team-account` (`204`, `422`, `404`, works with the feature off) added to `spec/requests/admin/team_accounts_controller_spec.rb`, and cases that deleting or anonymising a team account removes the link first, added to `spec/services/user_destroyer_spec.rb` and `spec/services/user_anonymizer_spec.rb`
- [X] T171 [P] [US10] System case for reverting from the admin user page added to `spec/system/team_accounts/convert_spec.rb` with `spec/system/page_objects/modals/team_account_revert.rb`

### Implementation for User Story 10

- [X] T172 [US10] Implement `TeamAccounts::Revert` per R6 "Revert" (FR-011), with the link-removal cleanup callable on its own, in `app/services/team_accounts/revert.rb`; first confirm that a password-reset confirmation activates an inactive account and, if it does not, keep the supplied address unconfirmed by another existing mechanism (plan.md "Open points")
- [X] T173 [US10] Add the destroy action (available with the feature off) in `app/controllers/admin/team_accounts_controller.rb` and its route in `config/routes.rb` (depends on T172)
- [X] T174 [P] [US10] Remove the team link with the same cleanup before an admin deletes or anonymises a team account (R17) in `app/services/user_destroyer.rb` and `app/services/user_anonymizer.rb` (depends on T172)
- [X] T175 [US10] Build the revert modal with the optional recovery address in `frontend/discourse/admin/components/team-account-revert-modal.gjs` and add the "Revert team account" action in `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`, with strings in `config/locales/client.en.yml` and `config/locales/server.en.yml`

**Checkpoint**: All ten stories work; a mistaken conversion can be undone safely.

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Guarantees that span stories, documentation and the final run

- [X] T176 [P] Add feature-off cases (quickstart.md scenario 11): every capability except revert is refused, a switched session falls back to its owner, direct sign-in still fails, and turning the setting on restores abilities, in `spec/requests/team_accounts/removal_spec.rb` and `spec/requests/team_accounts/direct_sign_in_spec.rb`
- [X] T177 [P] Add edge-case specs from spec.md "Edge Cases" not yet covered (team account suspended or silenced, person on several teams, team category deleted or restricted, switched manager's own account deleted, admin impersonation unchanged) in `spec/requests/team_accounts/removal_spec.rb` and `spec/services/team_accounts/acting_context_spec.rb`
- [X] T178 [P] Add query-count assertions for plan.md "Performance Goals" (no extra query when the feature is off or the user has no role beyond the bootstrap check; at most 4 extra queries for a post as the team; no N+1 on a topic page) in `spec/requests/team_accounts/attribution_spec.rb` and `spec/requests/posts_controller_spec.rb`
- [X] T179 [P] Write the developer guide (roles, switching, acting guardian, attribution, how to add a guardian predicate safely) in `docs/developer-guides/docs/03-code-internals/34-team-accounts.md`
- [X] T180 Audit every remaining direct privilege read on the author in the post-creation path (`staff?`, trust level) for team posts and route it through the clamped acting user (design note 3) in `lib/post_creator.rb`, `lib/topic_creator.rb`, `lib/new_post_manager.rb` and `lib/validators/post_validator.rb`
- [X] T181 Run the "Automated checks" of `specs/001-team-accounts/quickstart.md` (new suites, the listed existing suites, `bin/qunit --filter "team account"`, `pnpm lint:types`, the presence plugin suites) and fix failures
- [X] T182 Walk through scenarios 1 to 11 of `specs/001-team-accounts/quickstart.md` in a running development site
- [X] T183 Confirm with `git diff --name-only main` that no path in the **JSON:API Kit** or Ruby service framework sections of `CODEOWNERS` was modified
- [X] T184 Run `bin/lint --fix` once on the changed files

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 12)**: All depend on Foundational
- **Polish (Phase 13)**: Depends on the stories being delivered

### User Story Dependencies

Stories are tested against a fabricated team account (T003), so no story needs the conversion UI of US1 for its specs. The dependencies below are on code.

| Story | Depends on | Why |
|---|---|---|
| US1 (P1) | Foundational | |
| US2 (P1) | Foundational | |
| US3 (P1) | US2 | Its guarantee is tested through posting as the team |
| US4 (P2) | US2 | Reads the attribution rows US2 writes |
| US5 (P2) | US2; US4 for `team_editor` display | Reuses the acting context and guardian |
| US6 (P2) | US2, US5 | Holds what US2 and US5 would publish |
| US7 (P2) | US2; US5 for attribution of edits | Attribution table and creators |
| US8 (P3) | US7 | Full view depends on the switch policy; shares `TeamAccountsController` |
| US9 (P3) | US1 (`TeamAccountSerializer`), US4, US6 (`UpdateSettings`, pending items) | |
| US10 (P3) | US1; cleans up US6 and US7 records when present | |

```text
Foundational ─┬─▶ US1 ─┬─▶ US10
              │        └─▶ US9 (also needs US4 and US6)
              │
              └─▶ US2 ─┬─▶ US3
                       ├─▶ US4
                       ├─▶ US5 ─▶ US6
                       └─▶ US7 ─▶ US8
```

### Files changed by more than one story (do these in story order, never in parallel)

`config/routes.rb`, `config/locales/client.en.yml`, `config/locales/server.en.yml`, `app/controllers/posts_controller.rb`, `app/controllers/groups_controller.rb`, `app/controllers/team_accounts_controller.rb`, `app/controllers/admin/team_accounts_controller.rb`, `app/serializers/current_user_serializer.rb`, `app/serializers/post_serializer.rb`, `app/serializers/team_account_serializer.rb`, `lib/guardian/team_account_guardian.rb`, `lib/guardian.rb`, `lib/post_creator.rb`, `lib/post_revisor.rb`, `lib/auth/default_current_user_provider.rb`, `app/models/user_auth_token.rb`, `app/models/user_api_key.rb`, `app/models/group.rb`, `app/services/user_merger.rb`, `app/services/user_destroyer.rb`, `app/services/team_accounts/acting_context.rb`, `create_post.rb`, `edit_post.rb`, `update_settings.rb`, `frontend/discourse/app/models/user.ts`, `post.ts`, `composer.ts`, `frontend/discourse/app/services/composer.js`, `team-accounts.js`, and the guarantee specs under `spec/requests/team_accounts/`.

A `[P]` mark means parallel **within its own phase**. When two stories are worked on at the same time, tasks touching the files above must be serialized.

### Within Each User Story

- Tests first; they must fail before implementation
- Migrations, then models, then services, then controllers and serializers, then client
- A serializer change and its `Fields` interface and type test land together

### Parallel Opportunities

- Phase 2: T003 to T008 together; then T012, T014, T016 to T019, T022 and T023 together once T009 to T011 and T013 are in
- After Phase 2: US1 and US2 can proceed side by side (they share only `config/routes.rb` and the locale files)
- After US2: US3, US4, US5 and US7 can be staffed in parallel, subject to the shared-file list
- In every story, all tasks under "Tests" are `[P]`

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Service spec for the summary in spec/services/team_accounts/conversion_summary_spec.rb"
Task: "Service spec for conversion in spec/services/team_accounts/convert_spec.rb"
Task: "Request spec in spec/requests/admin/team_accounts_controller_spec.rb"
Task: "Lifecycle guard specs in spec/lib/guardian_spec.rb, spec/services/user_merger_spec.rb, spec/models/group_spec.rb"
Task: "System spec in spec/system/team_accounts/convert_spec.rb"

# Independent implementation tasks together:
Task: "TeamAccountSerializer in app/serializers/team_account_serializer.rb"
Task: "AdminDetailedUserSerializer additions and admin user type test"
Task: "can_grant_admin? in lib/guardian.rb"
Task: "Merge refusal in app/services/user_merger.rb and lib/guardian/user_guardian.rb"
Task: "Conversion strings in config/locales/"
```

## Parallel Example: User Story 2

```bash
# Tests together: T041 to T051

# Independent implementation tasks together:
Task: "ActingGuardian in lib/team_accounts/acting_guardian.rb"
Task: "Clamped acting user in lib/validators/post_validator.rb"
Task: "team_accounts in CurrentUserSerializer, user.ts and its type test"
Task: "Client service in frontend/discourse/app/services/team-accounts.js"
Task: "Presence suppression in plugins/discourse-presence/.../composer-presence-display.gjs"
```

## Parallel Example: User Story 7

```bash
# Migrations together: T124, T125 (T123 alongside)

# After the token branch (T128) is in:
Task: "TeamAccountSessionSerializer in app/serializers/team_account_session_serializer.rb"
Task: "Push policy checks in app/services/push_notification_pusher.rb and hub_push_notification_pusher.rb"
Task: "Session list in frontend/discourse/app/components/user-preferences/team-sessions.gjs"
```

Other stories follow the same pattern: all test tasks first in parallel, then the `[P]` implementation tasks of the phase.

---

## Implementation Strategy

### MVP First

1. Phase 1: Setup
2. Phase 2: Foundational (the sign-in lockout and credential invariants land before any capability)
3. Phase 3: US1. **Stop and validate**: quickstart.md scenario 1. On its own this ends shared-password sign-in for a converted account, but the account cannot yet be used.
4. Phases 4 and 5: US2 and US3. **Stop and validate**: scenarios 2 and 3. US1 + US2 + US3 are all P1 and together form the smallest release a beta site can use in place of a shared password.

### Incremental Delivery

1. Setup + Foundational
2. US1, US2, US3 → usable replacement for the shared password
3. US4 → accountability; US5 → maintenance of older posts
4. US6 → regulated teams; US7 → inbox and preferences
5. US8, US9 → convenience; US10 → undo
6. Polish

US10 is P3 in the spec, but plan.md groups revert with conversion in its delivery order. If a beta site converts accounts before US10 ships, a mistaken conversion cannot be undone from the UI; consider pulling Phase 12 forward to follow Phase 3 (its cleanup of review items and sessions is a no-op until US6 and US7 exist).

### Parallel Team Strategy

1. Everyone: Setup + Foundational
2. Developer A: US1 then US10. Developer B: US2 then US3
3. After US2: Developer B: US5 then US6. Developer C: US4 then US9. Developer D: US7 then US8
4. Serialize changes to the shared files listed above

---

## Notes

- `[P]` tasks touch different files and have no dependency on an unfinished task in the same phase
- Every refusal path in contracts/authorization.md needs a spec, not only the allowed path
- Commit after each task or logical group; stop at any checkpoint to validate the story

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided from the design documents and the code.

- **Tests are included**, written first within each story, because plan.md, contracts/authorization.md and quickstart.md name the suites the feature must ship with.
- **Tables are created where first needed**, not all in Phase 2: `team_accounts` and `team_account_categories` are foundational; `team_post_attributions` comes with US2; `web_hooks.include_team_post_writer` with US4; `team_account_sessions`, the `user_auth_tokens` columns and `user_api_keys.acting_user_id` with US7. Until US7, a user API key owned by a team account is refused outright (T019, T020).
- **The review setting endpoint ships with US6** (`PUT /g/:group_name/team`, review flag only) so US6 can be exercised on its own; US9 adds categories and the Team tab around it.
- **`PostRevisionSerializer.team_editor` ships with US4** although it only has content once US5 lands, so the privacy spec of US4 covers both surfaces.
- **Group Team route file**: `frontend/discourse/app/routes/group/team.js` rather than plan.md's `routes/group-team.js`, matching the existing files in `frontend/discourse/app/routes/group/`.
- **Paths the plan left open** were resolved from the code: the connected-apps listing is the `user_api_keys` attribute of `app/serializers/user_serializer.rb`; the webhook form is `frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs`; the admin user page actions are in `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js`.
- **Feature-off and remaining edge cases** are collected in Phase 13 because they cut across stories.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided from the design documents and the code.

- **Admin routes sit in the `/admin` namespace**, so a non-staff caller gets `404` and a moderator `403`, as for the other admin user actions.
- **The conversion summary accepts an optional `first_manager_username`**, so the dialog can show what conversion does to that person's membership before it is confirmed.
- **The confirmation digest covers** the account, the group, the member ids and the category ids. A change to any of them between summary and confirmation is refused with `409`.
- **Conversion deletes the account's user API keys and revokes its API keys.** Revert destroys the team app connections, leaves the account inactive and issues a password-reset token for the email address the admin chooses.
- **Migrations are hand-timestamped** (`20261223…`) in dependency order.
- **Attribution costs one indexed lookup per post creation** while the feature is on (`TeamPostAttribution.applies_to?`). A post as the team measured 4 extra queries for acting and 3 for serializing the result to a team member; plan.md said "at most 4" in total. The specs assert the measured ceilings.
- **Ordinary approval rules apply to the team account as author**, with the staff exemption clamped to the lower standing of person and account. First-post checks are skipped and privileged options (`skip_validations`, `import_mode`, `created_at` and the like) are stripped for posts as the team. Team review takes precedence over the ordinary queue.
- **The admin-only guard on ways of joining a team group automatically** is in `lib/group_updater.rb`, which both group controllers go through.
- **Push**: web push subscriptions are never used for a team account. Push through an app connection is checked against the switch policy every time and the connection is revoked when the check fails.
- **No independent credentials for any team principal**: `can_issue_independent_credentials?` is false on a switched session, on an app connection and under admin impersonation of a team account.
- **Reply-loop protection** for the shared-mailbox email uses a header plus a lookup of the outgoing message id, because the sender overwrites `Message-ID`.
- **The live notification ping costs one indexed query** per `publish_notifications_state` while the feature is on. Review counts are 0 without a lookup for users who cannot see the review queue.
- **Team notifications in the user menu** load up to 30 per team and merge them newest first. There is no full-page view, so the tab has no "show all" link.
- **The sessions list is shown on the security preferences page of a switched session.** The current session is labelled instead of having an End button; the banner ends it.
- **T182 was done by browser automation, not by a person.** Scenarios 1 to 11 of quickstart.md are each driven through a real browser against a running site by the system specs in `spec/system/team_accounts` (`membership_and_notifications_spec.rb` was added for scenarios 3, 8 and 11, which had no browser coverage). A human pass in a development site is still worth doing before release.
- **A refused team edit carries `error_type: "edit_awaiting_approval"`** on its `409`, so the composer can tell it from an edit conflict. contracts/http-api.md was updated to say so.
- **`system_messages.team_post_rejected` is listed in the admin email templates**, as the other system messages are.
- **T181 results**: the new suites, the listed existing suites, the QUnit runs, `pnpm lint:types` and `bin/lint` pass. `bin/rspec plugins/discourse-presence/spec` could not be loaded in the test container (a site setting of another bundled plugin fails validation before any example runs); the presence change is JavaScript only and its QUnit suite passes. In the wider run of `spec/models`, `spec/services`, `spec/jobs`, `spec/serializers` and others (18,175 examples), 42 examples failed in image processing, request statistics and video conversion specs, none of which touch this feature; they were not compared against an unmodified checkout.

### Carried forward from plan.md, still unconfirmed

These do not block the tasks but should be confirmed with the product manager and engineering lead: the spec's "Decisions that differ from the PRD"; identity-provider group membership treated as an automatic way of joining; a global API key acting as a team account being refused; one pending edit per post on review-on teams; any change needed in the DiscourseHub app (Mobile team); the constitution is not ratified, so gates come from `CLAUDE.md`.
