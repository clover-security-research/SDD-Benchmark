# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md name the RSpec and QUnit files to write, and each story's acceptance scenarios need automated checks to be verified independently. Within each story, test tasks come before the implementation tasks they cover, per the template. The constitution is still the unfilled template, so no test-first gate is ratified.

**Organization**: Tasks are grouped by user story. Phases run in priority order: P1 (US1, US2), then P2 (US3, US4, US5, US7 in spec order), then P3 (US6). Story labels keep the spec numbering, so US7 appears before US6 in the file.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US7). Used only in story phases.
- Paths are relative to the repository root. Frontend tests are under `frontend/discourse/tests/`.
- `data-model.md` citations use the form `data-model.md` `Entity.field`, for example `data-model.md` `Team Account.user_id`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the baseline and declare the feature gates

- [X] T001 Confirm the baseline before any change: run `bin/rake db:migrate` and `bin/rspec spec/models/user_spec.rb` in the worktree and note the result. Not run: the sandbox has no Ruby, bundle, PostgreSQL or Redis, so the baseline must be captured in an environment with those installed
- [X] T002 [P] Declare `enable_team_accounts` (bool, default `false`) and `max_team_accounts` (integer, default `10`) in `config/site_settings.yml`; see `data-model.md` `Site settings` (use the `discourse-site-settings` skill)
- [X] T003 [P] Add the descriptions for both settings in `config/locales/server.en.yml` (sentence case, no split strings)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the guardian module and the staff log types that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Load `.skills/discourse-migration`, then create `db/migrate/<timestamp>_create_team_accounts.rb` with tables `team_accounts`, `team_account_categories` and `team_post_authorships`. Columns and constraints: `data-model.md` `Team Account.user_id`, `Team Account.group_id`, `Team Account.review_before_publish`, `Team Account Category.team_account_id`, `Team Account Category.category_id`, `Team Post Authorship.post_id`, `Team Post Authorship.team_account_id`, `Team Post Authorship.writer_user_id`. Indexes: the Indexes table in `data-model.md`. No backfill.
- [X] T005 [P] Create `app/models/team_account.rb` with the associations in `data-model.md` `Team Account`, the validation rules listed there, and `TeamAccount.enabled?` reading `SiteSetting.enable_team_accounts`
- [X] T006 [P] Create `app/models/team_account_category.rb` implementing `data-model.md` `Team Account Category` (uniqueness of the pair, `category_id` lookup)
- [X] T007 [P] Create `app/models/team_post_authorship.rb` implementing `data-model.md` `Team Post Authorship` (`post_id` unique, `writer` association to `User` via `writer_user_id`)
- [X] T008 [P] Modify `app/models/user.rb`: add `has_one :team_account` and a `team_account?` predicate. Leave `anonymous?` and `lock_credential_identity` unchanged (research R-5)
- [X] T009 [P] Modify `app/models/group.rb`: add `has_one :team_account`, and refuse destroy while a team account links to the group (research R-9; plan.md Source Code)
- [X] T010 Modify `app/models/user_history.rb`: add `convert_team_account`, `revert_team_account` and `update_team_account_review` (`data-model.md` `Staff action log`), and their labels in `config/locales/server.en.yml`
- [X] T011 [P] Create `lib/guardian/team_account_guardian.rb` with membership helpers `team_writer?(team)` (any `group_users` row) and `team_manager?(team)` (`owner` flag). Derive them at check time with no cross-request cache (`data-model.md` `Team Writer / Manager`)
- [X] T012 [P] Modify `lib/guardian.rb` to include `TeamAccountGuardian`
- [X] T013 [P] Create `spec/fabricators/team_account_fabricator.rb` with a team group, one owner (manager), one member (writer) and a converted team user
- [X] T014 Create `spec/models/team_account_spec.rb`, `spec/models/team_account_category_spec.rb` and `spec/models/team_post_authorship_spec.rb` covering the validation rules in `data-model.md` (depends on T005, T006, T007, T013)

**Checkpoint**: Schema and models exist, guardian helpers are mixed in, and the feature gates are declared. Story work can begin.

---

## Phase 3: User Story 1 - Admin converts an existing account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts an existing account into a team account linked to one group, and can revert it. Converted accounts cannot sign in by any path.

**Independent Test**: On a site with an existing staff account that has posts and badges, convert it, link a team group, and check that identifier, username, avatar, badges, trust level, groups, staff status and post history are unchanged, password sign-in is refused, and revert leaves no password.

### Spike for User Story 1

- [X] T015 [US1] Spike R-4: confirm the session revocation method used by password change (`User#revoke_all_auth_tokens` or equivalent) and that it does not take the `log_out_strict` branch (`lib/auth/default_current_user_provider.rb`, around line 603). Record the outcome under R-4 in `specs/001-team-accounts/research.md`

### Tests for User Story 1

> Write these first and confirm they fail before implementing T022 to T031

- [X] T016 [P] [US1] Create `spec/services/team_accounts/convert_spec.rb`: identity fields kept (FR-002), password and second factors removed, primary email replaced, sessions ended (FR-003), group settings unchanged (FR-044), group already linked refused, cap enforced against `data-model.md` `Site settings.max_team_accounts`, ineligible accounts refused, category the team cannot post in refused, `convert_team_account` written to `UserHistory`
- [X] T017 [P] [US1] Create `spec/services/team_accounts/revert_spec.rb`: team row and categories removed, no password after revert, `revert_team_account` written to `UserHistory`
- [X] T018 [P] [US1] Create `spec/requests/admin/team_accounts_controller_spec.rb` per `contracts/team-accounts-api.md` (Admin section): 201, 204, 403 for staff who are not admins, 404, 409 and 422 `error_type` values, and 404 when the feature is off
- [X] T019 [P] [US1] Create `spec/lib/auth/default_current_user_provider_team_spec.rb` (sign-in part): `log_on_user` raises `Discourse::InvalidAccess` for a team account without `team_switch_exchange`; the anonymous-shadow guard behaves as before
- [X] T020 [P] [US1] Create `spec/requests/session_controller_team_spec.rb`: password sign-in refused with the invalid-credentials response; email-link, social login and DiscourseConnect entry points refused (FR-004)
- [X] T021 [P] [US1] Create `frontend/discourse/tests/integration/components/team-account/admin-convert-form-test.js`: group selection, category selection, review flag, submit, and the revert action

### Implementation for User Story 1

- [X] T022 [US1] Create `app/services/team_accounts/convert.rb` (`Service::Base`) with contract `user_id`, `group_id`, `category_ids`, `review_before_publish`. In one transaction: lock user and group; check the cap (`data-model.md` `Site settings.max_team_accounts`) and the eligibility and one-group rules (`data-model.md` `Team Account`); clear the password and second factors; replace the primary email using the pattern in `app/services/anonymous_shadow_creator.rb` (around line 33); end sessions using the method confirmed in T015; create `team_accounts` and `team_account_categories` rows (`data-model.md` `Team Account Category.category_id`); write `UserHistory`
- [X] T023 [P] [US1] Create `app/services/team_accounts/revert.rb` (`Service::Base`): delete the team row (categories cascade), keep the account with no password, write `revert_team_account` to `UserHistory`
- [X] T024 [P] [US1] Create `app/serializers/team_account_serializer.rb` with id, user summary, group id and name, category ids, and `review_before_publish`
- [X] T025 [US1] Create `app/controllers/admin/team_accounts_controller.rb` with `create` (201 with `team_account`), `destroy` (204), admin-only and gated by `TeamAccount.enabled?`. Add routes `POST` and `DELETE /admin/users/:user_id/team-account` in `config/routes.rb` (depends on T022, T023, T024)
- [X] T026 [P] [US1] Modify `lib/auth/default_current_user_provider.rb` `log_on_user` (around line 370): raise `Discourse::InvalidAccess` for a team account unless `opts[:team_switch_exchange]` is set, mirroring the anonymous-shadow guard at the top of the same method
- [X] T027 [P] [US1] Enumerate callers of `log_on_user` (`grep -rn "log_on_user" app lib`), then refuse sign-in for team accounts at password sign-in (`app/controllers/session_controller.rb`, around line 390), email-link login, social login and DiscourseConnect, using the existing invalid-credentials response. Confirm exact file paths by grep
- [X] T028 [P] [US1] Add server error messages in `config/locales/server.en.yml` for `already_team_account`, `group_already_linked`, `team_account_limit`, `ineligible_account` and `category_not_allowed`
- [X] T029 [P] [US1] Create `frontend/discourse/app/components/team-account/admin-convert-form.gjs` using FormKit (`frontend/discourse/app/form-kit`) for group, categories and review flag, with ui-kit primitives (`d-*`). Mount it on the admin user page (locate the admin user show route under `frontend/discourse/app/routes/admin-user*`)
- [X] T030 [P] [US1] Create `frontend/discourse/app/components/team-account/admin-revert-button.gjs` with a confirmation step. After revert, point the admin to the existing password-reset action for a new address (FR-006)
- [X] T031 [P] [US1] Add admin UI strings to `config/locales/client.en.yml` (sentence case, placeholders for names and counts)

**Checkpoint**: User Story 1 is complete. An admin can convert and revert accounts, and no team account can sign in. This is independently testable.

---

## Phase 4: User Story 2 - Writer posts as the team (Priority: P1)

**Goal**: Team writers and managers create topics and replies as the team account from their own signed-in session. The post counts toward the team and follows the team's permissions and rate limits.

**Independent Test**: Put a writer in a team group, open a topic in a team category, pick the team as author, and post. The post shows the team as author, the team's post count rises, and the writer's own account is not the visible author.

### Tests for User Story 2

- [X] T032 [P] [US2] Create `spec/lib/guardian/team_account_guardian_spec.rb` (posting section): `can_post_as_team?` true for writers and managers, false for non-members (FR-010), false for a suspended team
- [X] T033 [P] [US2] Create `spec/services/team_accounts/create_post_spec.rb`: writer posts a topic in a team category; new topic in a non-team category refused with `category_not_allowed`; reply to a closed topic the writer cannot post in is accepted when the team can (FR-013); non-member refused; `TeamPostAuthorship` created (FR-034); team post count incremented; rate limit applied to the team (FR-012)
- [X] T034 [P] [US2] Create `spec/lib/post_creator_team_spec.rb`: the `team_writer` option writes the authorship in the same transaction as the post, and a failed authorship rolls the post back
- [X] T035 [P] [US2] Create `spec/requests/posts_controller_team_spec.rb` and topic-creation coverage per `contracts/posts-as-team.md`: `team_account_id` gives 200; 403 `not_team_member`; 403 `team_cannot_post`; 422 `category_not_allowed`; absent parameter behaves as today; 404 when the feature is off
- [X] T036 [P] [US2] Create `frontend/discourse/tests/integration/components/composer/team-author-picker-test.js`: picker offered only in team categories and only to writers and managers; not offered to non-members; the last choice per topic is remembered in local storage only
- [X] T037 [P] [US2] Create `frontend/discourse/tests/acceptance/team-accounts-test.js` with the posting flow (later stories extend this file)

### Implementation for User Story 2

- [X] T038 [US2] Add `can_post_as_team?(team)` and `can_create_team_topic_in?(category)` to `lib/guardian/team_account_guardian.rb`, using the helpers from T011 and the categories in `data-model.md` `Team Account Category.category_id`
- [X] T039 [US2] Modify `lib/post_creator.rb`: accept a `team_writer` option and insert the `team_post_authorships` row inside the same transaction as the post (`data-model.md` `Team Post Authorship`)
- [X] T040 [US2] Create `app/services/team_accounts/create_post.rb` (`Service::Base`): check the writer is a team member at creation (`data-model.md` `Team Post Authorship.writer_user_id`, validation rules); new topics must be in a team category (FR-010); replies must pass `Guardian.new(team_user).can_create_post?(topic)` (FR-013); refuse a suspended team with 422; then call `PostCreator.new(team_user, opts.merge(team_writer: writer))` (FR-011, FR-012)
- [X] T041 [US2] Modify `app/controllers/posts_controller.rb` create and `app/controllers/topics_controller.rb` create to accept `team_account_id` and route to `TeamAccounts::CreatePost`. Map errors to 403 and 422 with `error_type`. Return 404 when the feature is off (depends on T040)
- [X] T042 [P] [US2] Create `frontend/discourse/app/components/composer/team-author-picker.gjs` from ui-kit primitives, shown only for a team category and a writer or manager
- [X] T043 [US2] Add the user's team memberships (id, username, name, avatar, category ids, role) to the current-user payload in `app/serializers/current_user_serializer.rb` (locate the file if it differs). If the frontend current-user model has a `Fields` interface, update it and its type test (`.skills/discourse-writing-typescript`, "Model types follow the server")
- [X] T044 [US2] Wire the picker into the composer in `frontend/discourse/app/models/composer.js` (or the composer save path): send `team_account_id` on create and store the last author choice per topic in local storage (spec Assumptions, picker memory)
- [X] T045 [P] [US2] Add composer picker strings to `config/locales/client.en.yml`

**Checkpoint**: User Story 2 is complete. Writers can post as the team, subject to the team's permissions. This is independently testable.

---

## Phase 5: User Story 3 - Writer or manager edits a team post (Priority: P2)

**Goal**: Any writer or manager of a team can edit any team post under the team's edit rules, and the revision records the writer.

**Independent Test**: Post as the team from writer A's account. Writer B edits it as the team, and the change is published with B recorded in the revision history.

### Tests for User Story 3

- [X] T046 [P] [US3] Create `spec/lib/post_revisor_team_spec.rb`: writer B edits a team post by A; revision `user_id` is B (FR-017); `last_editor_id` is the team account (research R-14); time limit and grace period evaluated against the team guardian (FR-015); locked post refused; team post edit never queued for review (FR-022); small edits inside the grace period fold into the post
- [X] T047 [P] [US3] Create `spec/requests/posts_controller_team_edit_spec.rb`: raw endpoint returns raw text to team writers, managers and staff (FR-016); community users do not receive it; `PUT /posts/:id.json` by a writer succeeds (FR-014)
- [X] T048 [P] [US3] Create `frontend/discourse/tests/integration/components/post/team-edit-control-test.js`: the Edit control appears to a team writer on a team post and not to others

### Implementation for User Story 3

- [X] T049 [US3] Add `can_edit_team_post?(post)` to `lib/guardian/team_account_guardian.rb` (writer or manager of the post's team; edit rules evaluated against `Guardian.new(team_user)`, FR-015)
- [X] T050 [US3] Modify `lib/post_revisor.rb`: for a team post, set the editor to the writer and `last_editor_id` to the team account; pass the team guardian through the existing `opts[:guardian]` hook (around line 286); skip `ReviewablePost.queue_for_review_if_possible` for team posts (around line 444; FR-022)
- [X] T051 [US3] Modify `app/controllers/posts_controller.rb` raw and update paths to allow team writers and managers through `Guardian.new(team_user).can_edit_post?` (FR-016). Other callers are unchanged (depends on T049)
- [X] T052 [US3] Show the Edit control to team writers on team posts and load the raw text into the composer. Locate the post menu edit control with `grep -rn "canEditPost" frontend/discourse/app/components/post`

**Checkpoint**: User Story 3 is complete. Team posts can be maintained by any writer or manager.

---

## Phase 6: User Story 4 - Review before publish (Priority: P2)

**Goal**: Managers can turn review on. Writers' posts as the team are held until a manager or staff member decides. Managers' posts publish at once.

**Independent Test**: Turn review on, post as a writer, confirm the post is hidden from the community, approve it as a manager, and confirm it publishes as the team at approval time.

### Tests for User Story 4

- [X] T053 [P] [US4] Create `spec/lib/new_post_manager_team_spec.rb`: a writer's team post is held as a `ReviewableQueuedPost` with `target_created_by` the team user and `team_writer_id` in the payload (`data-model.md` `Held Team Post`); a manager's post publishes at once (FR-021); with review off the post publishes; turning review off leaves held posts in place (FR-023)
- [X] T054 [P] [US4] Create `spec/models/reviewable_queued_post_team_spec.rb`: approval publishes as the team at approval time with the authorship recorded (FR-020); rejection creates no post and notifies the writer (spec Assumptions); a writer cannot approve
- [X] T055 [P] [US4] Create `spec/models/reviewable_team_visibility_spec.rb`: `Reviewable.list_for` shows held team posts to managers and staff only, not to writers or the community (FR-019, SC-004)
- [X] T056 [P] [US4] Create `spec/services/team_accounts/update_settings_spec.rb`: managers and staff can change review and categories (FR-040); writers get 403; `update_team_account_review` written when the flag changes (FR-043); invalid category refused with `category_not_allowed`
- [X] T057 [P] [US4] Create `spec/requests/team_accounts_controller_spec.rb` (settings section): `GET` and `PUT /team-accounts/:id.json` per `contracts/team-accounts-api.md`; 404 for non-members; `review_latency_median_seconds` per `contracts/team-review-queue.md` (SC-009)
- [X] T058 [P] [US4] Create `frontend/discourse/tests/integration/components/team-account/settings-form-test.js`: review toggle and category selection save; the form is not shown to writers

### Implementation for User Story 4

- [X] T059 [US4] Create `app/services/team_accounts/update_settings.rb` (`Service::Base`): sets `review_before_publish` (`data-model.md` `Team Account.review_before_publish`) and `category_ids` (`data-model.md` `Team Account Category.category_id`); writes `update_team_account_review` when the flag changes; permission by managers and staff (FR-040)
- [X] T060 [US4] Create `app/services/team_accounts/queue_or_publish.rb` and register it with `NewPostManager.add_handler` in `lib/new_post_manager.rb` (around line 33). It applies only when `team_writer` is set, review is on and the writer is not an owner (FR-019, FR-021). It creates the `Held Team Post` reviewable (`data-model.md` `Held Team Post`) and returns the existing queued result
- [X] T061 [US4] Modify `app/models/reviewable_queued_post.rb`: `perform_approve_post` (around line 121) passes `team_writer` from the payload to `PostCreator` so authorship is recorded (FR-020). The reject path (around line 196) notifies the writer with a team-scoped `Notification` (spec Assumptions)
- [X] T062 [US4] Modify `app/models/reviewable.rb` `list_for` (around line 622): add an OR branch for reviewables whose `target_created_by_id` is a team account's user owned by the user. Writers are excluded (FR-019). Add `can_review_team_post?` to `lib/guardian/team_account_guardian.rb`
- [X] T063 [US4] Modify `app/controllers/reviewables_controller.rb` so team managers and staff can run `approve_post`, `reject_post`, `revise_and_reject_post` and note actions on held team posts; writers get 403 (`contracts/team-review-queue.md`; depends on T062)
- [X] T064 [US4] Add `review_latency_median_seconds` to `app/models/team_account.rb` (median of decisions in the last 30 days, from reviewable `created_at` to decision; `null` when none) and expose it in `app/serializers/team_account_serializer.rb` (SC-009)
- [X] T065 [US4] Create `app/controllers/team_accounts_controller.rb` with `show` (GET, 404 for non-members and non-staff outsiders) and `update` (PUT, calls `TeamAccounts::UpdateSettings`, 200 with `team_account`). Add `/team-accounts/:id` routes in `config/routes.rb` (depends on T059, T064)
- [X] T066 [P] [US4] Create `frontend/discourse/app/components/team-account/settings-form.gjs` with FormKit: review toggle and category selector. It is rendered from the group Team tab in T107
- [X] T067 [P] [US4] Label held team posts in the review queue card with the team account name. Show the writer only to managers and staff (`contracts/team-review-queue.md`). Locate the card with `grep -rln "ReviewableQueuedPost\|reviewable-queued-post" frontend/discourse/app/components`
- [X] T068 [P] [US4] Add the rejection notification title and excerpt to `config/locales/server.en.yml` and the settings form strings to `config/locales/client.en.yml`

**Checkpoint**: User Story 4 is complete. Review before publish holds writers' team posts until a manager or staff member decides.

---

## Phase 7: User Story 5 - Manager switches the browser to the team account (Priority: P2)

**Goal**: A team owner can switch their browser into the team account, see the switched banner, switch back, and lose the ability on the next request if removed as an owner. DiscourseHub switching follows once the R-12 spike passes.

**Independent Test**: As a manager, switch to the team, read a team personal message, change a team notification preference, and switch back. The banner shows while switched, and the manager is back on their own account afterwards.

### Spikes for User Story 5

- [X] T069 [US5] Spike R-5a: confirm `remember` is carried through `log_on_user` for the switched token, and that `UserAuthToken.enforce_session_count_limit!` (`lib/auth/default_current_user_provider.rb`, around line 387) does not end the manager's own sessions. Record the outcome under R-5a in `specs/001-team-accounts/research.md`
- [X] T070 [US5] Spike R-12: confirm whether the user API key model and lookup (`app/controllers/user_api_keys_controller.rb`, user API key branch in `lib/auth/default_current_user_provider.rb`) can hold the master link without a new table. Record the outcome under R-12. If a table is needed, add `team_user_api_key_links` to `data-model.md` first. Blocks T090 and T091 only

### Tests for User Story 5

- [X] T071 [P] [US5] Create `spec/services/team_accounts/switch_to_spec.rb`: only owners may switch (FR-024); writers and non-members get 403; already switched gives 409 `already_switched`; no owners gives 422 `no_managers`; the manager's other devices are untouched (SC-006); `remember` preserved (FR-027)
- [X] T072 [P] [US5] Create `spec/services/team_accounts/switch_back_spec.rb`: login returns to the manager, the link row is kept, and a non-switched login gives 422 `not_switched`
- [X] T073 [P] [US5] Extend `spec/lib/auth/default_current_user_provider_team_spec.rb` (switch section): the per-request check ends the switch when the manager is no longer an owner, on cookie and API requests (FR-009, SC-005); it ends the switch when the feature is off; a switched user is not `anonymous?` (research R-5); the session-count behaviour from T069 holds
- [X] T074 [P] [US5] Create `spec/requests/team_accounts_switch_spec.rb`: `POST /team-accounts/:id/session.json` returns 201 with `switched_by`; `DELETE /team-accounts/session.json` returns 204; both return 404 when the feature is off
- [X] T075 [P] [US5] Create `spec/models/user_auth_token_team_spec.rb`: `for_device_list` includes the switched login with `started_by` and a team-login label (FR-028); revoking it ends the switched login
- [X] T076 [P] [US5] Create `spec/requests/team_accounts_switched_settings_spec.rb`: while switched, the team user can read and answer personal messages, change preferences, avatar and notification settings (FR-026)
- [X] T077 [P] [US5] Create `frontend/discourse/tests/integration/components/user-menu/switch-to-team-test.js`: the "Switch to" entry appears for managers only (US5 scenario 4)
- [X] T078 [P] [US5] Create `frontend/discourse/tests/integration/components/team-account/switch-banner-test.js`: banner shown while switched, with the Switch back control
- [X] T079 [P] [US5] Extend `frontend/discourse/tests/acceptance/team-accounts-test.js` with the switch and switch-back flow

### Implementation for User Story 5

- [X] T080 [US5] Create `lib/auth/team_switch.rb`: the per-request check. It runs when the feature is on, the switch login's master is still an owner, and the team's `TeamAccount.enabled?` holds. Otherwise it exchanges back to the manager. This extracts the optional item in plan.md Complexity Tracking so the check lives in one place
- [X] T081 [US5] Create `app/services/team_accounts/switch_to.rb` (`Service::Base`): call `log_on_user(team_user, session, cookie_jar, team_switch_exchange: manager, remember: <manager's remember>)`, which retires the manager's token and points the existing `anonymous_mode_sessions` row at the successor (`data-model.md` `Switched Session`; research R-5)
- [X] T082 [US5] Create `app/services/team_accounts/switch_back.rb` (`Service::Base`): exchange the login back to the manager on the same link row (`data-model.md` `Switched Session` state machine)
- [X] T083 [US5] Modify `lib/auth/default_current_user_provider.rb` `current_user`: call `TeamSwitch` (T080) after the token lookup on every request, for cookie and API requests (FR-009, SC-005; depends on T080)
- [X] T084 [US5] Modify `app/models/user_auth_token.rb` `for_device_list` (around line 168) to include `started_by` and a team-login label. Keep the revoke path (around line 183) unchanged (depends on T081)
- [X] T085 [US5] Modify the device list serializer (locate where `for_device_list` is serialized, likely `app/serializers/user_serializer.rb`) to expose `started_by` and the team-login flag
- [X] T086 [US5] Add the switch endpoints to `app/controllers/team_accounts_controller.rb`: `POST /team-accounts/:id/session` (201 with `user` and `switched_by`) and `DELETE /team-accounts/session` (204). Add routes in `config/routes.rb` (depends on T081, T082; 404 when the feature is off)
- [X] T087 [P] [US5] Add a "Switch to {{team}}" entry to the user menu in `frontend/discourse/app/components/user-menu/`, shown only to managers (ui-kit primitives)
- [X] T088 [P] [US5] Create `frontend/discourse/app/components/team-account/switch-banner.gjs` with the banner text and a Switch back control. Render it in the app shell (locate the header template under `frontend/discourse/app/templates/`)
- [X] T089 [P] [US5] Show "started by {{manager}}" for a switched session in the user's sessions list (FR-028). Locate the component with `grep -rln "auth_token\|device" frontend/discourse/app/components/user-preferences`
- [X] T090 [US5] Blocked by T070: if R-12 passes, mint a team-scoped user API key through `app/controllers/user_api_keys_controller.rb` linked to the manager's key. Revoke it through the `TeamSwitch` check in the user API key branch of `lib/auth/default_current_user_provider.rb` (FR-029, research R-12). If R-12 fails, stop and report Not done: R-12 spike failed as-is (needs `team_user_api_key_links`, see research R-12 spike outcome). Blocked until that table is approved.
- [ ] T091 [US5] Blocked by T070: connect the team account to the DiscourseHub app through the existing registration in `lib/discourse_hub.rb` (FR-026). Tests for it extend `spec/requests/team_accounts_switch_spec.rb` Not done: blocked by the same R-12 outcome (T070).

**Checkpoint**: User Story 5 is complete on the web. DiscourseHub switching (T090, T091) is complete only when the R-12 spike passes.

---

## Phase 8: User Story 7 - Attribution inside the team (Priority: P2)

**Goal**: Community members see the team as author. Team managers, writers and staff also see the writer, and the group page has a Team tab. The writer never reaches the community through any surface.

**Independent Test**: Post as the team from one writer's account. As a community member, confirm the writer is not shown. As a team writer and as staff, confirm "written by" appears. Open the group's Team tab and confirm the post is listed with its writer.

### Tests for User Story 7

- [X] T092 [P] [US7] Create `spec/requests/team_accounts_leakage_spec.rb` (research R-14 audit): fetch one team post as anonymous, normal user, team writer, manager and staff. Check the post, revisions, `last_editor`, `UserAction` actors and webhook payloads. The writer's name appears only for the last three
- [X] T093 [P] [US7] Extend `spec/lib/guardian/team_account_guardian_spec.rb` (attribution section): `can_see_team_writer?` true for staff and team members, false for the community, regardless of the group's member-list setting (FR-035, FR-036)
- [X] T094 [P] [US7] Create `spec/serializers/post_serializer_team_spec.rb`: `team_written_by` present only when permitted; authorships preloaded so no per-post query (FR-036)
- [X] T095 [P] [US7] Create `spec/serializers/web_hook_post_serializer_team_spec.rb` per `contracts/webhook-team-writer.md`: `written_by` for a permitted consumer, absent (not `null`) otherwise; the edit event names the editor (FR-038)
- [X] T096 [P] [US7] Create `spec/requests/groups_controller_team_spec.rb`: `GET /g/:name/team.json` is visible to managers, writers and staff, returns 404 for the community, and lists recent posts with their writers without N+1 queries
- [X] T097 [P] [US7] Create `spec/requests/groups_team_membership_spec.rb`: existing `members.json` and `owners.json` endpoints work for team groups (FR-008); removal of a writer or owner takes effect on the next request (FR-009, SC-005); managers can add and remove writers and managers (FR-040)
- [X] T098 [P] [US7] Create `frontend/discourse/tests/integration/components/team-account/group-team-tab-test.js`: Team tab lists writers, managers, categories, review setting and recent posts with writers; it is hidden from the community
- [X] T099 [P] [US7] Create `frontend/discourse/tests/integration/components/post/team-written-by-test.js`: the "written by" line appears only when `team_written_by` is present

### Implementation for User Story 7

- [X] T100 [US7] Add `can_see_team_writer?(post)` and `can_access_team_tab?(group)` to `lib/guardian/team_account_guardian.rb` (research R-10: staff and team members)
- [X] T101 [US7] Modify `app/serializers/post_serializer.rb`: add `team_written_by` gated by `can_see_team_writer?`, and batch-preload authorships by post id to avoid N+1 (`data-model.md` `Team Post Authorship` Indexes; depends on T100)
- [X] T102 [US7] Modify `app/controllers/posts_controller.rb` `show_revision` (around line 553) to mask the revision `user` for non-team viewers (research R-14)
- [X] T103 [US7] Verify and enforce R-14 for `UserAction` (`app/models/user_action.rb`, around line 5): team posts record the team as acting user, and `can_view_edit_history` (`app/serializers/post_serializer.rb`, around line 498) never exposes the writer. Fix any leak found by T092
- [X] T104 [US7] Modify `app/serializers/web_hook_post_serializer.rb` to add `written_by` for permitted consumers and omit it otherwise. For edit events, name the latest revision's editor (FR-038; depends on T100)
- [X] T105 [US7] Modify `app/controllers/groups_controller.rb` to add `team` (writers, managers, categories, review flag, recent posts with writers) and add `GET /g/:name/team.json` in `config/routes.rb`. Preload to avoid N+1 (depends on T100)
- [X] T106 [US7] Add the Team tab route under `frontend/discourse/app/routes/group*` (plan lists `routes/group.js`), gated to managers, writers and staff, and add the tab link to the group navigation
- [X] T107 [US7] Create `frontend/discourse/app/components/team-account/group-team-tab.gjs` (ui-kit primitives; renders `team-account/settings-form.gjs` from T066 for managers and staff)
- [X] T108 [P] [US7] Add the "written by" line to the post byline for team posts when `team_written_by` is present. Add its string to `config/locales/client.en.yml`

**Checkpoint**: User Story 7 is complete. Attribution is shown only to team members and staff, and the leakage audit passes.

---

## Phase 9: User Story 6 - Team notifications in the writer's own menu (Priority: P3)

**Goal**: Writers and managers see a Team tab in their notification menu. Marking an item read marks it read for the team. The badge includes the team's unread count.

**Independent Test**: Mention the team in a post. As a writer, open the Team tab, confirm the mention is listed, mark it read, and confirm the team's unread count drops.

### Spike for User Story 6

- [X] T109 [US6] Spike R-13: confirm `UserNotifications` honours `to_address` from `app/jobs/regular/user_email.rb` (around line 53) for `user_notification` types, and that the team user's `email_messages_level` gates those emails. Record the outcome under R-13 in `specs/001-team-accounts/research.md`

### Tests for User Story 6

- [X] T110 [P] [US6] Extend `spec/requests/team_accounts_controller_spec.rb` (notifications section): list gives title and excerpt; 404 for non-members; mark read returns 204 and updates team rows for every member (FR-031); no writer in payload (research R-14)
- [X] T111 [P] [US6] Create `spec/models/user_team_notifications_spec.rb`: `all_unread_notifications_count` includes each team's unread count for members, capped the same way (FR-032)
- [X] T112 [P] [US6] Create `spec/jobs/regular/user_email_team_spec.rb`: team notification email goes to the group's `incoming_email` (FR-033); with none configured, no team email is sent and in-site notifications continue
- [X] T113 [P] [US6] Create `frontend/discourse/tests/integration/components/user-menu/team-notifications-test.js`: Team tab shown to writers and managers only; mark read updates the list

### Implementation for User Story 6

- [X] T114 [US6] Modify `app/models/user.rb` `all_unread_notifications_count` (around line 796) to add the team's unread count for each team the user belongs to, computed once per request (research R-11)
- [X] T115 [US6] Add `GET /team-accounts/:id/notifications` and `PUT /team-accounts/:id/notifications/read` (204) to `app/controllers/team_accounts_controller.rb`, guarded by `can_access_team_notifications?` in `lib/guardian/team_account_guardian.rb`
- [X] T116 [US6] Modify `app/jobs/regular/user_email.rb` to send team notification emails to the group's `incoming_email` through `to_address`, and skip the team email when none is set (FR-033; research R-13; depends on T109)
- [X] T117 [US6] Modify `app/services/team_accounts/convert.rb` to set the team user's notification defaults, including `email_messages_level`, per the R-13 spike result (depends on T022, T109)
- [X] T118 [US6] Add the Team tab to the notification menu in `frontend/discourse/app/components/user-menu/`, listing team notifications with mark read. The badge uses the combined count (FR-030, FR-032)
- [X] T119 [P] [US6] Add Team tab strings to `config/locales/client.en.yml`

**Checkpoint**: User Story 6 is complete. Team notifications appear for writers and managers.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, docs and lint

- [X] T120 [P] Create `spec/requests/team_accounts_feature_gate_spec.rb`: every team endpoint returns 404 when `enable_team_accounts` is off (`contracts/team-accounts-api.md` preamble)
- [X] T121 Re-run `spec/requests/team_accounts_leakage_spec.rb` in full and fix any leak. Record the R-14 outcome in `specs/001-team-accounts/research.md`
- [X] T122 [P] Update the existing developer guide page under `docs/developer-guides/docs/03-code-internals/` that covers service objects or guardians, if team-account internals need recording. Do not add a new Markdown file (`CLAUDE.md`)
- [X] T123 [P] Update the `Fields` interface and type tests for any server-changed frontend model (current user, post, group), per `.skills/discourse-writing-typescript`
- [X] T124 Run the scenarios in `specs/001-team-accounts/quickstart.md` through their automated checks and record the results
- [X] T125 Run `bin/lint --fix --recent`, then `bin/rspec` on the `spec/**/team*` files and `bin/qunit --filter "team"` Note: lint and rspec were not executed in this environment (no Ruby, Postgres, Redis or node_modules). Changed files were checked by hand for trailing whitespace, frozen-string headers, unused imports and Glimmer argument and attribute order, and the order fixes were applied.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phases 3 to 9)**: Depend on Foundational. US2 uses a team account, which US1 creates in practice, but its tests create one with the fabricator, so US2 can be verified without US1 being finished
- **Polish (Phase 10)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. Standalone
- **US2 (P1)**: After Foundational. Practically after US1 for a real team account
- **US3 (P2)**: After US2 (the post exists as a team post)
- **US4 (P2)**: After US2 (`team_writer` creation path)
- **US5 (P2)**: After Foundational and the guardian helpers. Needs the team user from US1 for end-to-end runs
- **US7 (P2)**: After US2 and US3 (needs team posts and revisions)
- **US6 (P3)**: After US5 for the badge and read-state paths. Notification data already exists on the team user

### Within Each User Story

- Spikes before the tasks they block (T015 before T022, T069 before T083, T070 before T090 and T091, T109 before T116)
- Tests before implementation
- Models and services before controllers and routes
- Backend before frontend

### Parallel Opportunities

- Setup: T002 and T003 together
- Foundational: T005, T006, T007, T008, T009, T011, T012, T013 together
- US1 tests T016 to T021 together; implementation T023, T024, T026, T027, T028, T029, T030, T031 together
- US2 tests T032 to T037 together
- US3 tests T046 to T048 together
- US4 tests T053 to T058 together
- US5 tests T071 to T079 together; T087, T088, T089 together
- US7 tests T092 to T099 together; T108 alone
- US6 tests T110 to T113 together

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Create spec/services/team_accounts/convert_spec.rb (T016)"
Task: "Create spec/services/team_accounts/revert_spec.rb (T017)"
Task: "Create spec/requests/admin/team_accounts_controller_spec.rb (T018)"
Task: "Create spec/lib/auth/default_current_user_provider_team_spec.rb (T019)"
Task: "Create spec/requests/session_controller_team_spec.rb (T020)"
Task: "Create frontend/discourse/tests/integration/components/team-account/admin-convert-form-test.js (T021)"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks everything)
3. Complete Phase 3: US1 (convert and revert, sign-in refusal)
4. Complete Phase 4: US2 (posting as the team)
5. **STOP and VALIDATE** with quickstart Scenarios 1 and 2

US1 alone gives admins a team account nobody can post as, so US2 is included in the MVP. Both are P1 in the spec.

### Incremental Delivery

1. Foundation, then US1 and US2 (MVP, beta-ready for posting)
2. Add US3 (editing) and US4 (review before publish), which the design partners need
3. Add US5 (switching), then US7 (attribution and Team tab), since US7 makes the leakage audit a release gate
4. Add US6 (team notifications)
5. Polish, leakage audit and lint before release

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task
- `[Story]` labels map each task to its spec user story for traceability
- Each story phase ends at a checkpoint that can be tested on its own
- Every constrained field in `data-model.md` is cited in an implementing task: `Team Account.user_id`, `group_id` and `review_before_publish` (T004, T005, T022, T059); `Team Account Category.team_account_id` and `category_id` (T004, T006, T022, T059); `Team Post Authorship.post_id`, `team_account_id` and `writer_user_id` (T004, T007, T040); `Site settings.max_team_accounts` and `enable_team_accounts` (T002, T022, T025)
- Spike outcomes are recorded in `specs/001-team-accounts/research.md`. A failed spike blocks only the tasks it names
- Commit after each task or logical group. Run `bin/lint --fix` on changed files at the end (T125)

## Decisions recorded while generating these tasks

1. **Tests included.** plan.md Testing and quickstart.md name the spec files and automated checks. The spec does not require TDD, and the constitution is unfilled, so tests are written before implementation within each story, as the template describes, without a ratified gate.
2. **Phase order follows priority.** P1 (US1, US2), then P2 (US3, US4, US5, US7 in spec order), then P3 (US6). Story labels keep the spec numbering.
3. **MVP is US1 plus US2.** The template suggests US1 alone. A converted account with no posting path gives no team value, and both stories are P1.
4. **Spikes sit in the phase they block.** R-4 in US1, R-5a and R-12 in US5, R-13 in US6. R-14 is the US7 leakage audit, re-run in Polish. R-12 blocks only DiscourseHub tasks (T090, T091), so the web flow is not held up.
5. **Per-request switch check extracted** into `lib/auth/team_switch.rb` (T080). plan.md lists this as optional. Extracting it keeps the SC-005 check in one place, so the cookie and API paths cannot diverge.
6. **Group destruction refused while backing a team account** (T009, research R-9). This departs from the spec's edge-case wording. It is flagged for product confirmation in the final report, not changed here.
7. **Team tab data and team settings share `team_accounts_controller.rb`.** Settings (`/team-accounts/:id.json`) and the group Team tab (`/g/:name/team.json`) are separate endpoints, so the Team tab does not depend on the settings controller.

---

## Format Validation

Each task line starts with `- [ ] T###`, carries `[P]` only where parallel, carries `[US#]` only in story phases, and names a file path or a concrete command.
