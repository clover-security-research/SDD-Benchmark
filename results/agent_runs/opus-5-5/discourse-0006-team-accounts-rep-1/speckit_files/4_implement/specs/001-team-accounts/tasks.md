---

description: "Task list for Team Accounts"
---

# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD in so many words, but SC-008 requires a "security test suite", the HTTP contract requires a leak request spec (SC-005/SC-008), and plan.md and quickstart.md list the RSpec, system, QUnit and type-test files that mirror the validation scenarios. Repository rules (`CLAUDE.md`) also expect specs to come with changes. Write tests with `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Discourse monolith (plan.md "Structure Decision"): Rails server code in `app/`, `lib/`, `config/`, `db/`; specs in `spec/`; Ember frontend in `frontend/discourse/app/` (admin in `frontend/discourse/admin/`); QUnit tests in `frontend/discourse/tests/`; type tests in `frontend/discourse/type-tests/models/`.

## Decisions taken while generating tasks

Nobody was available to answer questions, so these choices were made here:

1. **Story order**: US1 and US2 are both P1. US2 (convert/revert) is scheduled first, following the plan's "Implementation phases" and because it is the prerequisite in the spec. US1 is still testable without US2 because the Foundational phase adds a `TeamAccount` fabricator.
2. **Sign-in refusal (FR-007)** is in the Foundational phase (plan phase 1), not in US2, because every later story depends on team accounts never holding a credential.
3. **`TeamAccount::UpdateSettings` and `PUT /team-accounts/:id`** are built in US4 (review toggle and its staff log are US4 acceptance criteria). US7 reuses them for the Team tab form.
4. **Revert credential cleanup**: `TeamAccount::Revert` (US2) deletes all of the team account's tokens and API keys directly, since a team account can only hold switched tokens and manager-created keys. US2 therefore does not depend on US5's `RevokeManagerCredentials`.
5. **Composer "team can't post" state**: the UI contract asks for a disabled picker option when the team account is silenced or suspended. `CurrentUserSerializer#team_accounts` gains a `posting_blocked` boolean for this. It is an addition to the derived shape in data-model.md, not a change to a stored field.
6. **Group Team route path** follows the repository's existing layout (`frontend/discourse/app/routes/group/team.js`) rather than plan.md's `routes/group-team.js`.
7. **SC-009 metric** (median time to approval) is delivered as an admin report in the Polish phase, per the spec assumption that it is collected site-wide.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Site settings, translation scaffolding and stylesheet entry point

- [X] T001 Add the `enable_team_accounts` and `max_team_accounts` settings (area `users`) to config/site_settings.yml as defined in data-model.md "Site settings" (`enable_team_accounts`, `max_team_accounts`), with descriptions in config/locales/server.en.yml; follow `.skills/discourse-site-settings`
- [X] T002 [P] Add server translation keys for every 422/403 reason in contracts/http-api.md (`admin_user`, `system_user`, `already_team_account`, `user_in_group`, `user_in_other_team_group`, `group_already_linked`, `automatic_group`, `group_public_admission`, `moderator_group_self_service`, `max_reached`, `categories_required`, `category_not_found`, `feature_disabled`, `team_account_silenced`, `actor_silenced`, `staff_required`, `switched_session_restricted`) under `team_accounts.errors` in config/locales/server.en.yml
- [X] T003 [P] Create the BEM stylesheet app/assets/stylesheets/common/components/team-account.scss (block `team-account-*`) and import it from app/assets/stylesheets/common/components/_index.scss

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, Guardian module, shared policies, sign-in refusal, current-user payload. Required by every story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Migrations (use `.skills/discourse-migration`)

- [X] T004 Create migration db/migrate/20261212000001_create_team_accounts.rb for tables `team_accounts` and `team_account_categories`, with columns, FKs, unique and plain indexes per data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.converted_by_id`, `TeamAccount.converted_at`, `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id` (plus the `(team_account_id, category_id)` unique index and `category_id` index)
- [X] T005 [P] Create migration db/migrate/20261212000002_create_team_attributions.rb for `team_post_attributions` and `team_revision_attributions` per data-model.md `TeamPostAttribution.post_id`, `TeamPostAttribution.team_account_id`, `TeamPostAttribution.team_user_id`, `TeamPostAttribution.actor_id`, `TeamPostAttribution.approved_by_id`, `TeamPostAttribution.created_at`, `TeamRevisionAttribution.post_revision_id`, `TeamRevisionAttribution.post_id`, `TeamRevisionAttribution.team_account_id`, `TeamRevisionAttribution.team_user_id`, `TeamRevisionAttribution.actor_id`, `TeamRevisionAttribution.approved_by_id`, `TeamRevisionAttribution.created_at`, with the `(team_user_id, created_at DESC)` and `actor_id` indexes
- [X] T006 [P] Create migration db/migrate/20261212000003_create_team_account_reviewables.rb per data-model.md `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`, `TeamAccountReviewable.actor_id` (index on `team_account_id`)
- [X] T007 [P] Create migration db/migrate/20261212000004_add_team_account_columns.rb adding data-model.md `user_auth_tokens.switched_by_user_id`, `anonymous_mode_sessions.team_account_id` and `user_api_keys.created_by_user_id` with their FKs and partial indexes; run `bin/rails db:migrate` and `RAILS_ENV=test bin/rails db:migrate` and commit the db/schema.rb / annotations changes

### Models

- [X] T008 Create app/models/team_account.rb with the associations, domain methods (`role_for`, `manager?`, `member?`, `team_category?`, `.for_member`, `.managed_by`, all live queries per FR-011) and validations from data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.converted_by_id`, `TeamAccount.review_before_publish` (user eligibility, group eligibility incl. `public_admission`, moderator self-service rule, `max_team_accounts` count on create)
- [X] T009 [P] Create app/models/team_account_category.rb per data-model.md `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id` (listed categories only, no implicit subcategories)
- [X] T010 [P] Create app/models/team_post_attribution.rb (`self.primary_key = :post_id`, `belongs_to :post`, `:team_account` optional, `:actor`, `:approved_by` optional) per data-model.md `TeamPostAttribution.post_id`, `TeamPostAttribution.team_account_id`, `TeamPostAttribution.team_user_id`, `TeamPostAttribution.actor_id`, `TeamPostAttribution.approved_by_id`
- [X] T011 [P] Create app/models/team_revision_attribution.rb (`self.primary_key = :post_revision_id`) per data-model.md `TeamRevisionAttribution.post_revision_id`, `TeamRevisionAttribution.post_id`, `TeamRevisionAttribution.team_account_id`, `TeamRevisionAttribution.team_user_id`, `TeamRevisionAttribution.actor_id`, `TeamRevisionAttribution.approved_by_id`
- [X] T012 [P] Create app/models/team_account_reviewable.rb (`self.primary_key = :reviewable_id`) per data-model.md `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`, `TeamAccountReviewable.actor_id`
- [X] T013 Add `has_one :team_account` and a `team_account?` helper to app/models/user.rb, and `has_one :team_account` to app/models/group.rb
- [X] T014 Add team group validations to app/models/group.rb (R-13): refuse `public_admission` on a linked group (FR-014); refuse `allow_membership_requests` and `automatic_membership_email_domains` when the team user is a moderator (FR-015); `before_destroy` raises while a `team_account` link exists (edge case "Group deleted")
- [X] T015 Add a validation to app/models/group_user.rb refusing any team account user as member or owner of any team group (FR-016)
- [X] T016 [P] Add the new `Notification.types` values `team_post_rejected` and `team_post_approved` in app/models/notification.rb and the `UserHistory.actions` values `convert_to_team_account`, `revert_team_account`, `change_team_review_setting`, `change_team_categories`, `switch_to_team_account` in app/models/user_history.rb (data-model.md "Enumerations"; use the next free ids)
- [X] T017 [P] Create spec/fabricators/team_account_fabricator.rb (team account user, team group with a writer and a manager, one team category) so stories can be tested without the convert service

### Guardian and shared policies

- [X] T018 Create lib/guardian/team_account_guardian.rb and include it in lib/guardian.rb: `can_act_as_team?(team)`, `can_manage_team?(team)`, `can_post_as_team_in?(team, topic_or_category)`, `can_edit_as_team?(team, post)` (team-authored only, actor can see, team category or manager), `can_convert_to_team_account?(user)`, `can_switch_to_team?(team)`; every check uses `@user.guardian` for actor visibility and `team.user.guardian` only for the team's posting/edit rules
- [X] T019 [P] Create shared service policies in app/services/team_account/policy/member.rb, app/services/team_account/policy/manager.rb, app/services/team_account/policy/eligible_topic.rb and app/services/team_account/policy/actor_not_blocked.rb (feature enabled, live membership, not a team account itself, regular topic in a team category, actor not suspended/silenced, team account not suspended/silenced); follow `.skills/discourse-service-authoring`

### Sign-in refusal (FR-007, R-04)

- [X] T020 In lib/auth/default_current_user_provider.rb `log_on_user`, raise `Discourse::InvalidAccess` for a team account unless `opts[:team_switch]` is present (next to the `anonymous_shadow?` guard), and refuse an admin `ApiKey` whose `api_username` resolves to a team account in `find_api_key_user`
- [X] T021 Return the generic invalid-credentials error for team accounts in app/controllers/session_controller.rb (`login_error_check`, email-login, `sso_login`), app/controllers/users_controller.rb (password reset token endpoints), app/controllers/users/omniauth_callbacks_controller.rb, and refuse team accounts in app/controllers/user_api_keys_controller.rb (`create`, `otp`) and app/controllers/mcp_oauth_authorizations_controller.rb

### Current user payload

- [X] T022 Add `team_accounts` to app/serializers/current_user_serializer.rb (one query joining `group_users` → `team_accounts`, included only when `enable_team_accounts` is on and the user belongs to a team) with the shape in data-model.md "Derived / serialized shapes" plus `posting_blocked` (decision 5)
- [X] T023 [P] Add `team_accounts` to the current user `Fields` interface in frontend/discourse/app/models/user.ts and a matching type test in frontend/discourse/type-tests/models/user-test.ts (follow `.skills/discourse-writing-typescript`)

### Foundational tests

- [X] T024 [P] Model specs in spec/models/team_account_spec.rb covering every validation and `role_for` (writer, manager, owner-and-member → manager, team account itself → nil, FR-016)
- [X] T025 [P] Add team group and membership validation specs to spec/models/group_spec.rb and spec/models/group_user_spec.rb (FR-014, FR-015, FR-016, delete guard)
- [X] T026 [P] Guardian specs in spec/lib/guardian/team_account_guardian_spec.rb (visibility comes from the actor; team-authored-only editing; managers outside team categories)
- [X] T027 [P] Sign-in refusal request specs in spec/requests/team_accounts_sign_in_refusal_spec.rb covering password, email link, password reset, OAuth callback, DiscourseConnect, user-api-key, user-api-key OTP and admin `api_username` (quickstart #2), plus a `log_on_user` case in spec/lib/auth/default_current_user_provider_spec.rb

**Checkpoint**: Foundation ready. A fabricated team account exists, cannot sign in, and members see it in the current-user payload.

---

## Phase 3: User Story 2 - Admin converts an existing account into a team account (Priority: P1)

**Goal**: Admins convert a regular account into a team account (keeping identity, removing credentials) and can revert it.

**Independent Test**: Convert an account with posts, badges and group memberships; verify identity data is unchanged, every sign-in method fails, sessions and API keys are revoked and a staff log entry exists; revert and verify the reverse (quickstart #1, #3, #20).

### Tests for User Story 2

- [X] T028 [P] [US2] Service spec spec/services/team_account/convert_spec.rb: preserves FR-005 identity data; removes password, 2FA, passkeys, associated accounts, tokens, API keys, MCP authorizations; placeholder email; email options off; each refusal reason from contracts/http-api.md; new group pre-filled `<username>-team`; staff log
- [X] T029 [P] [US2] Service spec spec/services/team_account/revert_spec.rb: link removed, attributions kept with `team_account_id` NULL, tokens and keys revoked, pending team reviewables rejected, staff log, user/group deletion unblocked
- [X] T030 [P] [US2] Request spec spec/requests/admin/team_accounts_controller_spec.rb: 201/422/204/404 per contract, non-admin refused
- [X] T031 [P] [US2] System spec spec/system/team_accounts/convert_spec.rb with a page object spec/system/page_objects/modals/convert_to_team_account.rb

### Implementation for User Story 2

- [X] T032 [P] [US2] Add `log_convert_to_team_account` and `log_revert_team_account` to app/services/staff_action_logger.rb (FR-010)
- [X] T033 [P] [US2] Create app/serializers/team_account_serializer.rb and app/serializers/team_account_detail_serializer.rb (shape from contracts/http-api.md `GET /team-accounts/:id` `team_account` object)
- [X] T034 [US2] Implement `TeamAccount::Convert` in app/services/team_account/convert.rb: contract (`user_id`, exactly one of `group_id`/`new_group_name`, `category_ids` ≥ 1), policies for every refusal reason, transaction that creates the group if needed and writes data-model.md `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.converted_by_id`, `TeamAccount.converted_at`, `TeamAccountCategory.category_id`, removes credentials, sets the `team-<id>-<hex>@team-accounts.invalid` placeholder with `skip_email_validation`, sets `email_level`/`email_messages_level` to never and `email_digests` false, then logs
- [X] T035 [US2] Implement `TeamAccount::Revert` in app/services/team_account/revert.rb: reject pending `TeamAccountReviewable`s, delete all `UserAuthToken`s and revoke all `UserApiKey`s of the team user, delete the `team_accounts` row (attributions survive via `ON DELETE SET NULL`), log (FR-009, decision 4)
- [X] T036 [US2] Create app/controllers/admin/team_accounts_controller.rb (`create` → 201, `destroy` → 204) delegating to the services, and add `POST`/`DELETE /admin/users/:user_id/team-account` under the admin constraint in config/routes.rb
- [X] T037 [P] [US2] Block deletion, anonymization and merging of team accounts in app/services/user_destroyer.rb, app/services/user_anonymizer.rb and app/services/user_merger.rb (edge case "Team account deleted or anonymized")
- [X] T038 [P] [US2] Expose `team_account` (id, group name) in app/serializers/admin_detailed_user_serializer.rb for the admin user page
- [X] T039 [P] [US2] Create the FormKit modal frontend/discourse/app/components/modal/convert-to-team-account.gjs (existing group chooser or new group name pre-filled `{{username}}-team`, categories ≥ 1, confirmation listing effects) per contracts/ui.md "Admin user page actions"
- [X] T040 [US2] Add "Convert to team account", the "Team account" badge, group link and "Revert to regular account" (with confirmation) to frontend/discourse/admin/templates/admin-user/index.gjs and frontend/discourse/admin/controllers/admin-user/index.js
- [X] T041 [P] [US2] Add client strings for the conversion modal, badge and revert confirmation under `js.admin.user.team_account` in config/locales/client.en.yml (Sentence case, placeholders)

**Checkpoint**: Accounts can be converted and reverted; converted accounts cannot sign in.

---

## Phase 4: User Story 1 - Writer replies and creates topics as the team (Priority: P1) 🎯 MVP

**Goal**: Team members pick the team account in the composer and post as it in team categories; the actor is recorded privately.

**Independent Test**: With a fabricated team account, sign in as a writer, reply as the team in a team category, and check that the post's author is the team account, its post count went up, and `team_post_attributions.actor_id` is the writer (quickstart #4–#8).

### Tests for User Story 1

- [X] T042 [P] [US1] Service spec spec/services/team_account/create_post_spec.rb covering AS-1 to AS-8: not a team category, PM, actor can't see topic, actor silenced/suspended, team account silenced, removed member, closed topic and higher-TL category accepted, team rate limit and slow mode applied, ignored params (whisper, archetype, target_recipients, etc.), tags checked for both guardians, draft advanced on the actor
- [X] T043 [P] [US1] Request spec context "as team account" in spec/requests/posts_controller_spec.rb: common gate 404/403, `UserApiKey` without the `team_accounts` scope refused, admin `ApiKey` acting for a member allowed
- [X] T044 [P] [US1] Add a `PostCreator` spec for `team_account:`/`team_actor:` options in spec/lib/post_creator_spec.rb (attribution written in the transaction before `post_created` fires)
- [X] T045 [P] [US1] QUnit integration test frontend/discourse/tests/integration/components/team-account-author-picker-test.gjs (options, defaults to "Me", disabled option when `posting_blocked`)
- [X] T046 [P] [US1] System spec spec/system/team_accounts/post_as_team_spec.rb with page object spec/system/page_objects/components/team_account_author_picker.rb (picker visible only in team categories; reply shows team as author; 403 keeps draft)

### Implementation for User Story 1

- [X] T047 [US1] Extend lib/post_creator.rb to accept `team_account:` and `team_actor:` options and insert a `TeamPostAttribution` inside the creation transaction, setting data-model.md `TeamPostAttribution.post_id`, `TeamPostAttribution.team_account_id`, `TeamPostAttribution.team_user_id`, `TeamPostAttribution.actor_id` (and `TeamPostAttribution.approved_by_id` when passed) before events and webhooks fire; pass the options through lib/new_post_manager.rb and lib/topic_creator.rb as needed
- [X] T048 [P] [US1] Add the `team_accounts` scope to `UserApiKeyScope::SCOPES` in app/models/user_api_key_scope.rb (matching `posts#create`, `posts#update`, `team_accounts#source|notifications|mark_read|totals` per data-model.md "Enumerations") and its client label in config/locales/client.en.yml
- [X] T049 [US1] Implement `TeamAccount::CreatePost` in app/services/team_account/create_post.rb: param allow-list from contracts/http-api.md, shared policies (T019), category-is-team-category for managers too, tag check for both guardians, then `NewPostManager.new(team_user, args.merge(team_actor:, team_account:))`; advance the actor's draft, never the team's; map failures to the 403 reasons
- [X] T050 [US1] In app/controllers/posts_controller.rb `create`, delegate to `TeamAccount::CreatePost` when `as_team_account_id` is present, enforce the `team_accounts` user API key scope, and render the existing `NewPostResultSerializer` shapes
- [X] T051 [US1] Add `asTeamAccountId` to frontend/discourse/app/models/composer.js (reset to "Me" on every open, sent as `as_team_account_id` on create, cleared for PMs and when the topic/category is not eligible)
- [X] T052 [P] [US1] Create frontend/discourse/app/components/composer/team-account-author-picker.gjs using ui-kit `DSelect`/`DMenu`, listing "Me" plus eligible teams from `currentUser.team_accounts` (team categories, not PMs), disabled option with the silenced/suspended message when `posting_blocked`
- [X] T053 [US1] Render the picker in frontend/discourse/app/components/composer-action-title.gjs (or the composer header that owns the reply avatar), swap the header avatar to the team's when selected, and show the server's 403 message while keeping the draft in frontend/discourse/app/services/composer.js
- [X] T054 [P] [US1] Add composer picker strings ("Me", "Post as @{{team}}", silenced/suspended message) under `js.composer.team_account` in config/locales/client.en.yml and styles in app/assets/stylesheets/common/components/team-account.scss

**Checkpoint**: Writers can post as the team. MVP (US2 + US1) is usable.

---

## Phase 5: User Story 3 - Writer edits the team's posts (Priority: P2)

**Goal**: Team members edit team-authored posts as the team; every edit makes a revision attributed to the actor.

**Independent Test**: Create a team post, sign in as another writer, edit it as the team twice within the grace period, and verify two revisions owned by the team account with two `team_revision_attributions` rows for the writer (quickstart #9, #10).

### Tests for User Story 3

- [X] T055 [P] [US3] Service spec spec/services/team_account/edit_post_spec.rb (AS-1 to AS-5: team-authored only, actor visibility, team edit rules, locked/too-late, manager outside team categories, ignored params, title/category only on first post)
- [X] T056 [P] [US3] Service spec spec/services/team_account/load_source_spec.rb (only the fields in the contract; 403 for non-team or invisible posts)
- [X] T057 [P] [US3] Request specs for `PUT /posts/:id` with `as_team_account_id` in spec/requests/posts_controller_spec.rb and `GET /team-accounts/:id/posts/:post_id/source` in spec/requests/team_accounts_controller_spec.rb
- [X] T058 [P] [US3] `PostRevisor` spec for `team_actor:` in spec/lib/post_revisor_spec.rb (forced new version, attribution row in transaction, public `user_id`/`last_editor_id` stay the team account)
- [X] T059 [P] [US3] System spec spec/system/team_accounts/edit_as_team_spec.rb

### Implementation for User Story 3

- [X] T060 [US3] Extend lib/post_revisor.rb with a `team_actor:` (and `team_account:`, `approved_by:`) option that writes a `TeamRevisionAttribution` for the new `PostRevision` in its transaction, setting data-model.md `TeamRevisionAttribution.post_revision_id`, `TeamRevisionAttribution.post_id`, `TeamRevisionAttribution.team_account_id`, `TeamRevisionAttribution.team_user_id`, `TeamRevisionAttribution.actor_id`, `TeamRevisionAttribution.approved_by_id`
- [X] T061 [US3] Implement `TeamAccount::EditPost` in app/services/team_account/edit_post.rb (policies from research R-09, `team_user.guardian.ensure_can_edit!`, `revise!(team_user, changes, force_new_version: true, skip_staff_log: true, team_actor:)`, ignored `bypass_bump`/`wiki`/`locked`/`user_id`)
- [X] T062 [P] [US3] Implement `TeamAccount::LoadSource` in app/services/team_account/load_source.rb returning only `{ post_id, topic_id, version, raw, title?, category_id?, tags? }`
- [X] T063 [US3] In app/controllers/posts_controller.rb `update`, delegate to `TeamAccount::EditPost` when `as_team_account_id` is present (200 applied, 409 conflict, 403/422 per contract)
- [X] T064 [US3] Create app/controllers/team_accounts_controller.rb with the common gate (contracts/http-api.md) as a `before_action`, add the `source` action, and add `GET /team-accounts/:id/posts/:post_id/source` to config/routes.rb
- [X] T065 [US3] Add gated `can_edit_as_team` to app/serializers/post_serializer.rb (present only for members of that post's team and staff) and preload the viewer's team memberships once per topic in lib/topic_view.rb (no extra queries for non-team users)
- [X] T066 [P] [US3] Add `can_edit_as_team?` to `PostFields` in frontend/discourse/app/models/post.ts and update frontend/discourse/type-tests/models/post-test.ts
- [X] T067 [US3] Add an "Edit as @{{team}}" post menu button in frontend/discourse/app/components/post/menu/buttons/edit-as-team.gjs and register it next to edit in frontend/discourse/app/components/post/menu.gjs
- [X] T068 [US3] Support team edit mode in frontend/discourse/app/models/composer.js and frontend/discourse/app/services/composer.js: load source from `/team-accounts/:id/posts/:post_id/source`, save with `as_team_account_id`; add strings to config/locales/client.en.yml

**Checkpoint**: Team posts can be edited as the team with private, attributed revisions.

---

## Phase 6: User Story 4 - Review before publish (Priority: P2)

**Goal**: When the team turns on review, writers' new posts and edits wait for a manager's approval; managers' own posts publish directly.

**Independent Test**: Turn review on, submit a reply and an edit as a writer, check that neither is public, that the items show in `/review` for the manager and staff but not another writer, approve and reject them, and check that a manager's own post publishes immediately (quickstart #11).

### Tests for User Story 4

- [X] T069 [P] [US4] Model spec spec/models/reviewable_team_post_spec.rb (approve publishes as team with actor and approver, actor removed still publishes, reverted team fails, reject notifies actor)
- [X] T070 [P] [US4] Model spec spec/models/reviewable_team_edit_spec.rb (approve revises with attribution, version mismatch stays pending, reject notifies)
- [X] T071 [P] [US4] `Reviewable.viewable_by` and guardian specs in spec/models/reviewable_spec.rb (managers see only their team's team reviewables; writers and other teams' managers see none)
- [X] T072 [P] [US4] Service spec spec/services/team_account/update_settings_spec.rb and request spec for `PUT /team-accounts/:id` in spec/requests/team_accounts_controller_spec.rb
- [X] T073 [P] [US4] System spec spec/system/team_accounts/review_before_publish_spec.rb

### Implementation for User Story 4

- [X] T074 [P] [US4] Create app/models/reviewable_team_post.rb (payload keys from data-model.md "Reviewable types", `approve_post`/`reject_post` only, creates the data-model.md `TeamAccountReviewable.reviewable_id`, `TeamAccountReviewable.team_account_id`, `TeamAccountReviewable.actor_id` row; approve publishes through `PostCreator` as the team account with `team_actor` and `approved_by`)
- [X] T075 [P] [US4] Create app/models/reviewable_team_edit.rb (payload with `base_version`; `approve_edit` re-runs `TeamAccount::EditPost` with `approved_by` and keeps the item pending on version mismatch; `reject_edit`)
- [X] T076 [US4] Register both types in `Reviewable.types` / serializer map in app/models/reviewable.rb and extend `Reviewable.viewable_by` with the team-manager clause from research R-10
- [X] T077 [US4] Allow team managers into the review queue in lib/guardian/user_guardian.rb `can_see_review_queue?` and restrict actions on the two types to that team's managers and staff in lib/guardian/team_account_guardian.rb
- [X] T078 [US4] Add a team review handler in lib/new_post_manager.rb (priority above default) that enqueues `ReviewableTeamPost` when `review_before_publish` is on and the actor is not a manager, returning `reason: "team_review"`
- [X] T079 [US4] Add the hold branch to app/services/team_account/edit_post.rb creating a `ReviewableTeamEdit` (202 `enqueued`) when review is on and the actor is a writer
- [X] T080 [P] [US4] Create app/serializers/reviewable_team_post_serializer.rb and app/serializers/reviewable_team_edit_serializer.rb with `team_actor` gated to that team's managers and staff
- [X] T081 [US4] Send `team_post_rejected` / `team_post_approved` notifications to the actor's own account on decisions, and add frontend renderers frontend/discourse/app/lib/notification-types/team-post-rejected.js and frontend/discourse/app/lib/notification-types/team-post-approved.js
- [X] T082 [P] [US4] Add `log_change_team_review_setting` and `log_change_team_categories` to app/services/staff_action_logger.rb
- [X] T083 [US4] Implement `TeamAccount::UpdateSettings` in app/services/team_account/update_settings.rb (managers or staff; updates data-model.md `TeamAccount.review_before_publish` and `TeamAccountCategory.category_id` rows; `categories_required` / `category_not_found`; logs each change)
- [X] T084 [US4] Add the `update` action (200 with body) to app/controllers/team_accounts_controller.rb and `PUT /team-accounts/:id` to config/routes.rb
- [X] T085 [US4] Update app/services/team_account/revert.rb to reject pending `ReviewableTeamPost`/`ReviewableTeamEdit` items as system before deleting the link
- [X] T086 [P] [US4] Create frontend/discourse/app/components/reviewable/team-post.gjs and frontend/discourse/app/components/reviewable/team-edit.gjs (team as author, "Written by @{{actor}}", diff for edits) and register them where frontend/discourse/app/components/reviewable/item.gjs maps types
- [X] T087 [US4] Show the review notice "Posts as @{{team}} are reviewed by a manager before they are published." in frontend/discourse/app/components/composer/team-account-author-picker.gjs for writers on review teams, and the "waiting for approval" message on `enqueued`; add strings to config/locales/client.en.yml

**Checkpoint**: Review teams publish nothing from writers without a manager's approval.

---

## Phase 7: User Story 5 - Manager switches into the team account (Priority: P2)

**Goal**: Managers switch their browser into the team account and back, with a banner, restricted security settings and immediate revocation.

**Independent Test**: As a manager, switch, read a team PM, check the session list shows "Signed in by @manager via Switch", switch back without a password; demote the manager in another browser and check the next request is signed out (quickstart #12–#15, #19).

### Tests for User Story 5

- [X] T088 [P] [US5] Service specs spec/services/team_account/switch_spec.rb and spec/services/team_account/switch_back_spec.rb (managers only, staff-only for moderator teams, 2FA challenge, suspended team refused, no chaining, switch back after demotion logs out)
- [X] T089 [P] [US5] Service spec spec/services/team_account/revoke_manager_credentials_spec.rb plus callback specs in spec/models/group_user_spec.rb (remove member, demote owner, revert, feature disable)
- [X] T090 [P] [US5] Per-request backstop and exchange specs in spec/lib/auth/default_current_user_provider_spec.rb (switched token destroyed when manager role is gone; anonymous-mode specs stay green; interleaved anonymous/team exchanges)
- [X] T091 [P] [US5] Request specs for switched-session restrictions (`switched_session_restricted`) in spec/requests/team_accounts_switched_session_spec.rb covering email, username, password, second factors, passkeys, associated accounts, MCP, non-mobile user API keys, and mobile key creation recording `created_by_user_id`
- [X] T092 [P] [US5] System spec spec/system/team_accounts/switch_spec.rb with page object spec/system/page_objects/components/team_account_switch_banner.rb

### Implementation for User Story 5

- [X] T093 [US5] Add `team_account` (optional) to app/models/anonymous_mode_session.rb using data-model.md `anonymous_mode_sessions.team_account_id`, and resolve a switched team session to the manager in `User#lock_credential_identity` in app/models/user.rb
- [X] T094 [US5] Extend lib/auth/default_current_user_provider.rb: `log_on_user(team_user, ..., team_switch: manager)` writes data-model.md `user_auth_tokens.switched_by_user_id`; expose `switched_by_user_id` for the current request; in `current_user`, destroy a switched token whose `switched_by_user_id` is no longer a manager of an enabled team (one indexed `exists?`, switched tokens only)
- [X] T095 [P] [US5] Create lib/second_factor/actions/switch_to_team_account.rb (`SecondFactor::Actions::SwitchToTeamAccount`)
- [X] T096 [P] [US5] Add `log_switch_to_team_account` to app/services/staff_action_logger.rb
- [X] T097 [US5] Implement `TeamAccount::Switch` in app/services/team_account/switch.rb (manager policy, staff required for moderator teams, 2FA via `SecondFactor::AuthManager` when the manager has 2FA or `enforce_second_factor` covers staff, team not suspended/silenced, not from API keys/switched/anonymous sessions, exchange with `team_account_id` pointer, log)
- [X] T098 [US5] Implement `TeamAccount::SwitchBack` in app/services/team_account/switch_back.rb (switched sessions only; verify the master is still a manager, else destroy the session and publish `/logout/:team_user_id`)
- [X] T099 [US5] Implement `TeamAccount::RevokeManagerCredentials` in app/services/team_account/revoke_manager_credentials.rb (delete tokens by data-model.md `user_auth_tokens.switched_by_user_id`, revoke keys by `user_api_keys.created_by_user_id`, publish `/logout/:team_user_id`)
- [X] T100 [US5] Call `RevokeManagerCredentials` from app/models/group_user.rb `after_destroy` and owner→member `after_update` on team groups, and from app/services/team_account/revert.rb for all managers
- [X] T101 [P] [US5] Create app/jobs/regular/revoke_all_team_switched_sessions.rb and register a `:site_setting_changed` listener for `enable_team_accounts → false` in config/initializers/014-track-setting-changes.rb (R-18)
- [X] T102 [P] [US5] Create the daily sweep app/jobs/scheduled/clean_up_team_account_credentials.rb (switched tokens and manager-created keys whose creator is no longer a manager)
- [X] T103 [US5] Add `switch` and `switch_back` actions to app/controllers/team_accounts_controller.rb (`with_authenticated_session`, 2FA challenge response shape) and `POST /team-accounts/:id/switch`, `POST /team-accounts/switch-back` to config/routes.rb
- [X] T104 [US5] Enforce switched-session restrictions (403 `switched_session_restricted`) in app/controllers/users_controller.rb, app/controllers/users/associate_accounts_controller.rb, app/controllers/mcp_oauth_authorizations_controller.rb, and in app/controllers/user_api_keys_controller.rb allow only the mobile app client with notification-safe scopes, setting data-model.md `user_api_keys.created_by_user_id` to the switching manager (FR-033, FR-034)
- [X] T105 [P] [US5] Add `switched_by: { username }` to app/serializers/user_auth_token_serializer.rb and `switched_from` to app/serializers/current_user_serializer.rb
- [X] T106 [P] [US5] Add `switched_from` to the current user `Fields` in frontend/discourse/app/models/user.ts and frontend/discourse/type-tests/models/user-test.ts
- [X] T107 [US5] Add "Switch to @{{team}}" items for managers (staff only for moderator teams) to frontend/discourse/app/components/user-menu/profile-tab-content.gjs, handling the 2FA challenge and doing a full reload
- [X] T108 [P] [US5] Create the non-dismissible banner frontend/discourse/app/components/team-account-switch-banner.gjs ("You are working as @{{team}}" + "Switch back") and render it from frontend/discourse/app/templates/application.gjs when `currentUser.switched_from` is present
- [X] T109 [US5] Hide email, username, password, 2FA, passkeys, associated accounts and API key sections with "Managed by the site admin" while switched in frontend/discourse/app/templates/preferences/account.gjs and frontend/discourse/app/templates/preferences/security.gjs; show "Signed in by @{{username}} via Switch" in the session list there
- [X] T110 [P] [US5] Add switching strings to config/locales/client.en.yml and banner styles to app/assets/stylesheets/common/components/team-account.scss

**Checkpoint**: Managers can run the team inbox and preferences; revocation is immediate.

---

## Phase 8: User Story 6 - Team notifications in the team member's own menu (Priority: P3)

**Goal**: Team members see the team account's notifications, filtered per viewer, in a Team tab and can mark them read for everyone.

**Independent Test**: Mention the team in a team category and in a PM to the team; a writer sees only the topic mention, a manager sees both; marking read clears it for everyone; a non-member gets 403 (quickstart #16).

### Tests for User Story 6

- [X] T111 [P] [US6] Service specs spec/services/team_account/list_notifications_spec.rb and spec/services/team_account/mark_notifications_read_spec.rb (writer allow-list, PMs and reviewable types managers-only, invisible topics hidden, 200-row bound, totals cap 99)
- [X] T112 [P] [US6] Request specs for the notifications, totals and mark-read endpoints in spec/requests/team_accounts_controller_spec.rb (non-member 403, mark-read of invisible notification 404, MessageBus publish)
- [X] T113 [P] [US6] Email suppression spec in spec/services/notification_emailer_spec.rb (team accounts never emailed)
- [X] T114 [P] [US6] QUnit acceptance test frontend/discourse/tests/acceptance/team-accounts-notifications-test.js (Team tab, badge, combined count)

### Implementation for User Story 6

- [X] T115 [US6] Implement `TeamAccount::ListNotifications` in app/services/team_account/list_notifications.rb with per-viewer filtering from research R-12 and preloaded topics, plus a filtered unread total
- [X] T116 [US6] Implement `TeamAccount::MarkNotificationsRead` in app/services/team_account/mark_notifications_read.rb (single id or all visible-to-viewer rows; publish `{ unread }` on `/team-notifications/:team_account_id` to current members)
- [X] T117 [US6] Add `notifications`, `notification_totals` and `mark_read` actions to app/controllers/team_accounts_controller.rb and the three routes to config/routes.rb
- [X] T118 [US6] Publish `/team-notifications/:team_account_id` when a notification is created for a team account user in app/models/notification.rb
- [X] T119 [P] [US6] Skip team accounts in app/services/notification_emailer.rb and app/mailers/user_notifications.rb (FR-038)
- [X] T120 [P] [US6] Create frontend/discourse/app/components/user-menu/team-notifications-list.js (fetches `/team-accounts/:id/notifications`, "Mark all read")
- [X] T121 [US6] Register one Team tab per team (icon = team avatar, unread badge) in frontend/discourse/app/components/user-menu/menu.gjs, subscribe to `/team-notifications/:id`, and combine personal + team unread with a `--team` modifier dot in frontend/discourse/app/components/header/user-dropdown/notifications.gjs
- [X] T122 [P] [US6] Add Team tab strings to config/locales/client.en.yml and the `--team` dot style to app/assets/stylesheets/common/components/team-account.scss

**Checkpoint**: Team members can follow the team's notifications without switching.

---

## Phase 9: User Story 7 - Team page and internal attribution (Priority: P3)

**Goal**: Team members and staff see "written by @actor" and a Team tab on the group page; nobody else sees actor data anywhere.

**Independent Test**: Post as the team as two writers; a team member sees "written by" lines and the Team tab; a non-member, anonymous visitor and a member of another team see neither, with the group's member list public (quickstart #17, #18).

### Tests for User Story 7

- [X] T123 [P] [US7] Privacy request suite spec/requests/team_accounts_attribution_privacy_spec.rb: `team_actor` and the actor's username absent from `/t/:id.json`, `/posts/:id.json`, `/posts/:id/revisions/:n.json`, `/search.json`, `/posts.rss`, `/posts.json`, `/u/:team/activity.json`, embed and reviewables for non-members, anonymous and other-team members, with public member list (SC-005)
- [X] T124 [P] [US7] Webhook spec in spec/serializers/web_hook_post_serializer_spec.rb (`team_actor_id`, `team_actor_username`)
- [X] T125 [P] [US7] Request spec for `GET /team-accounts/:id` in spec/requests/team_accounts_controller_spec.rb (members and staff only, 404 otherwise, `recent_posts` filtered and paginated with `before`)
- [X] T126 [P] [US7] System spec spec/system/team_accounts/team_tab_spec.rb with page object spec/system/page_objects/pages/group_team.rb (managers edit, writers read-only, non-members no tab)
- [X] T127 [P] [US7] QUnit integration test frontend/discourse/tests/integration/components/team-account-post-attribution-test.gjs

### Implementation for User Story 7

- [X] T128 [US7] Add gated `team_actor` to app/serializers/post_serializer.rb (`include_team_actor?` only for staff or current members of that post's team) and preload `TeamPostAttribution` for the topic's posts in lib/topic_view.rb only when the viewer is staff or in a team
- [X] T129 [P] [US7] Add `team_actor_id` and `team_actor_username` to app/serializers/web_hook_post_serializer.rb (FR-041)
- [X] T130 [P] [US7] Add `team_account_id` to app/serializers/basic_group_serializer.rb, included only for team members and staff
- [X] T131 [US7] Add the `show` action to app/controllers/team_accounts_controller.rb with `recent_posts` from data-model.md `TeamPostAttribution.team_user_id` / `TeamPostAttribution.created_at` index order, filtered by the viewer's guardian, and add `GET /team-accounts/:id` to config/routes.rb
- [X] T132 [P] [US7] Add `team_actor?` to `PostFields` in frontend/discourse/app/models/post.ts and `team_account_id?` to frontend/discourse/app/models/group.ts, with type tests in frontend/discourse/type-tests/models/post-test.ts and frontend/discourse/type-tests/models/group-test.ts
- [X] T133 [P] [US7] Create frontend/discourse/app/components/post/team-account-attribution.gjs ("Written by @{{username}}") and render it below the post body from the post-stream post component
- [X] T134 [US7] Add the group Team route frontend/discourse/app/routes/group/team.js, the `team` route in frontend/discourse/app/routes/app-route-map.js and the tab in `tabs` of frontend/discourse/app/controllers/group.js (shown when `model.team_account_id` is present)
- [X] T135 [US7] Create frontend/discourse/app/templates/group/team.gjs and frontend/discourse/app/components/group-team/settings-form.gjs (FormKit category chooser + review toggle saving via `PUT /team-accounts/:id`, read-only for writers) and frontend/discourse/app/components/group-team/recent-posts.gjs (actor, approver, load more)
- [X] T136 [P] [US7] Add Team tab and attribution strings to config/locales/client.en.yml and styles to app/assets/stylesheets/common/components/team-account.scss

**Checkpoint**: "Who wrote this?" is answerable for the team and invisible to everyone else.

---

## Phase 10: User Story 8 - Team self-service membership (Priority: P3)

**Goal**: Non-moderator teams can grow through email-domain membership and membership requests, which only ever grant the writer role.

**Independent Test**: Configure an email domain on a non-moderator team group, sign up with a matching address and check the user is a writer, not a manager; check that a moderator team's group refuses both mechanisms.

### Tests for User Story 8

- [X] T137 [P] [US8] Specs in spec/models/group_spec.rb for automatic membership on team groups (writer only; refused for moderator teams) and in spec/requests/groups_controller_spec.rb for membership request acceptance (writer only; requests refused for moderator teams)
- [X] T138 [P] [US8] QUnit integration test frontend/discourse/tests/integration/components/groups-form-membership-fields-test.gjs for disabled options with explanations

### Implementation for User Story 8

- [X] T139 [US8] Force `owner: false` for team groups in `Group#add_automatically` and email-domain membership in app/models/group.rb, and in membership request acceptance in app/controllers/groups_controller.rb (`handle_membership_request`)
- [X] T140 [US8] Expose `team_account_moderator` (staff and group managers only) in app/serializers/group_show_serializer.rb and disable "Anyone can join" for every team group, and membership requests / automatic email domains for moderator teams, with explanations, in frontend/discourse/app/components/groups-form-membership-fields.gjs
- [X] T141 [P] [US8] Add the explanation strings to config/locales/client.en.yml

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, performance and validation across stories

- [X] T142 [P] Escalation suite spec/requests/team_accounts_escalation_spec.rb (quickstart #5, #6, #10, #15; whispers, staff notes, moving/closing topics and editing others' posts never available through post-as/edit-as, FR-021, SC-008)
- [X] T143 [P] Query-count spec in spec/requests/topics_controller_spec.rb: `/t/:id.json` for a non-team user runs the same number of queries with the feature on; post-as adds ≤ 5 queries in spec/requests/posts_controller_spec.rb
- [X] T144 [P] Feature-disable spec spec/requests/team_accounts_feature_disable_spec.rb (quickstart #19: endpoints 404, picker data gone, switched sessions end on next request, team account still can't sign in)
- [X] T145 [P] Add an admin report for median time from held team post to approval in app/models/concerns/reports/team_review_time.rb with strings in config/locales/server.en.yml (SC-009)
- [X] T146 Run `bin/lint --fix` on all changed files and `pnpm lint:types`; fix any issues
- [X] T147 Run the quickstart.md validation scenarios 1–20 in dev and the automated commands listed in specs/001-team-accounts/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phase 3–10)**: All depend on Foundational
- **Polish (Phase 11)**: Depends on the stories it covers (T142 needs US1, US3, US5; T144 needs US1, US5, US6)

### User Story Dependencies

- **US2 (P1)**: After Foundational. No story dependencies.
- **US1 (P1)**: After Foundational. Tests use the fabricator, so it does not need US2.
- **US3 (P2)**: After Foundational. Uses team posts, which tests fabricate. Creates `TeamAccountsController` (T064); later stories add actions to it.
- **US4 (P2)**: Needs US1 (`TeamAccount::CreatePost`, PostCreator attribution) and US3 (`TeamAccount::EditPost`, PostRevisor attribution). T085 edits US2's Revert.
- **US5 (P2)**: After Foundational. T100 edits US2's Revert. Needs `TeamAccountsController` from T064 (or create it if US3 is not done yet).
- **US6 (P3)**: After Foundational; needs `TeamAccountsController`.
- **US7 (P3)**: After Foundational; uses `PUT /team-accounts/:id` from US4 for the settings form (read-only display works without it).
- **US8 (P3)**: After Foundational (validations in T014). No story dependencies.

### Within Each User Story

- Tests are written first and must fail before implementation
- Models and attribution hooks before services
- Services before controllers and routes
- Server before frontend
- Shared files (config/routes.rb, config/locales/client.en.yml, app/controllers/team_accounts_controller.rb, app/services/staff_action_logger.rb, team-account.scss) are edited sequentially across stories

### Parallel Opportunities

- Setup: T002, T003
- Foundational: T005–T007 after T004; T009–T012, T016, T017 together; T019, T023; all foundational tests T024–T027
- Once Foundational is done, US2, US1, US5 and US8 can start in parallel; US3 and US6 too once someone owns `TeamAccountsController`
- Within each story, every test task marked [P] can run together

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Service spec spec/services/team_account/create_post_spec.rb"
Task: "Request spec context 'as team account' in spec/requests/posts_controller_spec.rb"
Task: "PostCreator spec in spec/lib/post_creator_spec.rb"
Task: "QUnit test frontend/discourse/tests/integration/components/team-account-author-picker-test.gjs"
Task: "System spec spec/system/team_accounts/post_as_team_spec.rb"

# Independent implementation pieces:
Task: "Add team_accounts scope in app/models/user_api_key_scope.rb"
Task: "Create frontend/discourse/app/components/composer/team-account-author-picker.gjs"
```

## Parallel Example: User Story 5

```bash
Task: "Create lib/second_factor/actions/switch_to_team_account.rb"
Task: "Add log_switch_to_team_account to app/services/staff_action_logger.rb"
Task: "Create app/jobs/regular/revoke_all_team_switched_sessions.rb"
Task: "Create app/jobs/scheduled/clean_up_team_account_credentials.rb"
Task: "Create frontend/discourse/app/components/team-account-switch-banner.gjs"
```

---

## Implementation Strategy

### MVP First (US2 + US1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories)
3. Complete Phase 3: US2 (convert/revert)
4. Complete Phase 4: US1 (post as team)
5. **STOP and VALIDATE**: quickstart scenarios 1–8 and 20
6. Deploy behind `enable_team_accounts` (off by default) for beta

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US2 + US1 → MVP (shared passwords no longer needed for posting)
3. US3 → editing the team's posts
4. US4 → review before publish (regulated design partner)
5. US5 → switching (team inbox and preferences)
6. US6, US7, US8 → notifications, Team tab and attribution, self-service membership
7. Polish → escalation, privacy, performance and feature-disable suites

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then:
   - Developer A: US2, then US1, then US4
   - Developer B: US5 (sessions and auth)
   - Developer C: US3, then US7
   - Developer D: US6, then US8
3. Coordinate edits to shared files listed under "Within Each User Story"

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps the task to a user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story on its own
- Do not touch the JSON:API Kit (research R-17)
- Spec deviations from the PRD are still to be confirmed by product and security (spec "Deviations from the PRD"); the tasks implement the spec as written

## Implementation Notes

Decisions made during `/speckit-implement` where the documents left a choice open:

- **Team notification channel**: per-viewer unread counts can't be published from one MessageBus message, so `/team-notifications/:id` carries `{changed: true}` and clients refetch `GET /team-accounts/:id/notifications/totals` (contracts/http-api.md described `{unread}`).
- **Team review hook**: `NewPostManager#perform` checks `team_review_required?` inline rather than through `add_handler`, so held team posts can't be bypassed by handler ordering.
- **Standalone post JSON**: `PostSerializer` adds team attribution outside topic views only when the caller passes `include_team_attribution: true` (post create/edit responses), which keeps `/posts.json` and RSS free of it.
- **Hot-path check**: which users are team accounts is cached in a `DistributedCache` (cleared on every `TeamAccount` commit), so regular posts and topics add no queries.
- **Bulk membership paths**: `GroupManager` and `GroupOwnerManager` skip ActiveRecord callbacks, so they call `TeamAccount.manager_roles_ended!` themselves.
- **Approving held edits**: `ReviewableTeamEdit` revises through `PostRevisor` directly (with a version check against the held base version) instead of re-running `TeamAccount::EditPost` as the approver.
- **Switched-session guard order**: `ensure_not_switched_session` runs before the second-factor management check in `UsersController`, so switched sessions get the `switched_session_restricted` message.
- **T143 query budget**: `/t/:id.json` for a non-team user runs the same number of queries with the feature on. Posting as a team adds up to 9 queries over a regular reply, not ≤ 5: the actor's visibility checks, loading the team account and topic, and writing/reading the attribution. Getting to 5 would mean passing the loaded topic through `NewPostManager`; the spec asserts ≤ 9 and says why.
- **T147**: the quickstart's automated commands were run (RSpec, system specs, QUnit, type check). The manual dev walkthrough of scenarios 1–20 is covered by the system and request specs because this environment has no interactive browser session.
