# Tasks: Team Accounts

**Input**: Design documents from `/specs/001-team-accounts/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1 to R24), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan names the spec files and three security sweeps, SC-005 to SC-009 are only provable by tests, and the repository expects specs with every change.

**Organization**: Grouped by user story. Phases follow the plan's delivery order, which keeps all P1 stories ahead of P2 and P3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other [P] tasks next to it (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task serves
- `R9`, `FR-023` and similar point to research.md and spec.md. Read the cited section before starting a task; it holds the detail not repeated here
- A `data-model.md` citation such as `TeamAccount.user_id` means that document defines the column's type and constraints

## Conventions for every task

- Load the matching skill first: `.skills/discourse-migration`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css`, `discourse-admin-ui` or `discourse-site-settings`
- When a serializer changes, update the model's `Fields` interface and its type test in the same change
- Every role check goes through `TeamAccount::Policy`. Never query `group_users` for a role elsewhere
- Within a phase, write the test tasks first and see them fail

## Decisions made while generating tasks

| # | Decision | Reason |
|---|---|---|
| 1 | Order of P1 stories is 1, 3, 2, 4, 5 | Matches the plan's delivery order; membership rules must hold before anyone can post |
| 2 | The edit service and endpoint are built in User Story 5, the editing UI in User Story 6 | Review must cover edits from the first release that allows them |
| 3 | A minimal Team tab with only the review setting ships in User Story 5; User Story 9 completes it | Otherwise managers could not turn review on in a P1-only release |
| 4 | From User Story 1, all email to a team account is skipped, until User Story 8 adds the safe path | Conversion points the account at the group inbox, so ordinary emails would send private message content and reply keys there (FR-049) |
| 5 | Exclusions also apply to associated (identity provider) groups | FR-017 covers all automatic membership; R14 names only the two email domain paths |
| 6 | While the feature is off, only staff can reject held submissions | The policy gives nobody a manager role while the feature is off |
| 7 | Mobile is a separate, late phase of User Story 7 | It depends on a DiscourseHub release, and web must not wait for it |

---

## Phase 1: Setup

**Purpose**: Settings and approvals that later work relies on

- [X] T001 Add `enable_team_accounts` (default `false`, client) and `max_team_accounts` (default 10, minimum 1) to `config/site_settings.yml`, with descriptions in `config/locales/server.en.yml` (FR-057)
- [X] T002 [P] Record in the "For Confirmation" section of `specs/001-team-accounts/plan.md` the state of the reviews to request: ★ decisions R2 (engineering lead), core authentication changes (area maintainer), and the `AccessControlList.matching_user` change (@martin-brennan, per `CODEOWNERS`). T142 must not merge without the last one

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the single policy, and contribution recording

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema

- [X] T003 Generate the migration for `team_accounts`, `team_account_categories` and `team_account_exclusions` in `db/migrate/`, with the columns and indexes of data-model.md sections TeamAccount, TeamAccountCategory and TeamAccountExclusion
- [X] T004 Generate the migration for `team_account_contributions`, `team_account_submissions` and `team_account_sessions` in `db/migrate/`, with the columns and indexes of data-model.md sections TeamAccountContribution, TeamAccountSubmission and TeamAccountSession
- [X] T005 Generate migrations in `db/migrate/` for the columns in data-model.md "Changes to existing tables": `UserAuthToken.team_account_session_id`, `UserApiKey.team_account_session_id`, `UserHistory.team_account_session_id`, `GroupHistory.team_account_session_id` and `WebHook.include_team_attribution`. Build the partial indexes concurrently in separate migrations

### Tests

- [X] T006 [P] Write model specs for validations, states and indexes in `spec/models/team_account_spec.rb`, `spec/models/team_account_contribution_spec.rb`, `spec/models/team_account_submission_spec.rb` and `spec/models/team_account_session_spec.rb`
- [X] T007 [P] Write the policy spec in `spec/models/team_account/policy_spec.rb`: one example per eligibility condition in R10, including impersonated, anonymous, second-factor and "team account in a team group" cases, and the feature being off
- [X] T008 [P] Write recording specs in `spec/integration/team_account_contributions_spec.rb`: post, edit within the grace period, title-only edit, small action, automated post without an actor, moderation-queued post completed on approval, and rollback when the row cannot be saved

### Models and policy

- [X] T009 Create `app/models/team_account.rb` with associations, active scope, per-process cache of active team user ids, and the conversion validations of data-model.md "Validation (on conversion)". Fields per data-model.md: `TeamAccount.user_id`, `TeamAccount.group_id`, `TeamAccount.review_before_publish`, `TeamAccount.converted_by_id`, `TeamAccount.reverted_at`, `TeamAccount.reverted_by_id` (depends on T003)
- [X] T010 [P] Create `app/models/team_account_category.rb` (data-model.md `TeamAccountCategory.team_account_id`, `TeamAccountCategory.category_id`) and `app/models/team_account_exclusion.rb` (data-model.md `TeamAccountExclusion.team_account_id`, `TeamAccountExclusion.user_id`, `TeamAccountExclusion.removed_by_id`), and remove category rows from `app/models/category.rb` when a category is deleted (depends on T003)
- [X] T011 [P] Create `app/models/team_account_contribution.rb`, append-only as data-model.md requires. Fields per data-model.md: `TeamAccountContribution.team_account_id`, `TeamAccountContribution.user_id`, `TeamAccountContribution.post_id`, `TeamAccountContribution.post_revision_id`, `TeamAccountContribution.kind`, `TeamAccountContribution.source`, `TeamAccountContribution.approved_by_id`, `TeamAccountContribution.team_account_submission_id`, `TeamAccountContribution.team_account_session_id`, `TeamAccountContribution.reviewable_id` (depends on T004)
- [X] T012 [P] Create `app/models/team_account_submission.rb` with immutable content and upload references. Fields per data-model.md: `TeamAccountSubmission.team_account_id`, `TeamAccountSubmission.writer_id`, `TeamAccountSubmission.action`, `TeamAccountSubmission.topic_id`, `TeamAccountSubmission.post_id`, `TeamAccountSubmission.category_id`, `TeamAccountSubmission.reply_to_post_number`, `TeamAccountSubmission.raw`, `TeamAccountSubmission.title`, `TeamAccountSubmission.tag_names`, `TeamAccountSubmission.options`, `TeamAccountSubmission.base`, `TeamAccountSubmission.published_post_id`, `TeamAccountSubmission.decided_by_id`, `TeamAccountSubmission.decided_at` (depends on T004)
- [X] T013 [P] Create `app/models/team_account_session.rb`, where ending is one-way. Fields per data-model.md: `TeamAccountSession.team_account_id`, `TeamAccountSession.manager_id`, `TeamAccountSession.kind`, `TeamAccountSession.client_ip`, `TeamAccountSession.user_agent`, `TeamAccountSession.ended_at`, `TeamAccountSession.end_reason` (depends on T004)
- [X] T014 Create fabricators for all six models in `spec/fabricators/team_account_fabricator.rb`. The team account fabricator must produce a valid active team with a group owner and one team category (depends on T009, T010, T011, T012, T013)
- [X] T015 Implement `writer?`, `manager?` and `switchable_by?` in `app/models/team_account/policy.rb` per R10. Always query; never use the id cache for authorization (depends on T009)
- [X] T016 Create `lib/guardian/team_account_guardian.rb`, include it in `lib/guardian.rb`, and add `can_see_team_account?`, `can_manage_team_account?` and `can_see_team_attribution?` with the visibility rules of R12, excluding the system user (depends on T015)

### Contribution recording

- [X] T017 Create `app/models/team_account/current.rb` (`ActiveSupport::CurrentAttributes`) holding the real actor, source, team session, submission and approver (R12)
- [X] T018 Record a contribution inside the transaction of `lib/post_creator.rb` when the author is an active team account; use source `automated` when there is no actor (depends on T011, T017)
- [X] T019 Record a contribution inside the transaction of `lib/post_revisor.rb` when the editor is an active team account, including edits that create no revision (depends on T011, T017)
- [X] T020 Store a contribution with `reviewable_id` when `lib/new_post_manager.rb` queues a team post, and complete its `post_id` in `app/models/reviewable_queued_post.rb` on approval. Never put the writer in the reviewable payload (R12) (depends on T018)

**Checkpoint**: Schema and policy exist, and any post made by a team account records a contribution

---

## Phase 3: User Story 1 - Convert a shared account into a team account (Priority: P1) 🎯 MVP

**Goal**: An admin converts and reverts an account, and nobody can sign in to it directly

**Independent Test**: Convert an account that has a password, second factor, sessions, a linked login and an API key. Its public profile is unchanged and every old way in is refused

### Tests for User Story 1

- [X] T021 [P] [US1] Write service specs in `spec/services/team_accounts/convert_spec.rb` and `spec/services/team_accounts/revert_spec.rb`: preserved attributes (FR-002), each blocker (FR-003, FR-007, FR-015), the cap, stale digest, email replacement and conflict, atomic rollback, revert, and converting again
- [X] T022 [P] [US1] Write request specs in `spec/requests/admin/team_accounts_controller_spec.rb` for the Administration section of `contracts/http-api.md`, including non-admin access, moderators, and the feature being off (only revert works)
- [X] T023 [P] [US1] Write the credential sweep in `spec/integration/team_account_credentials_spec.rb`: attempt every sign-in path and credential creation in R5, before and after conversion. Fail if a table that has a `user_id` and looks like a credential store is not on the reviewed list
- [X] T024 [P] [US1] Add examples to `spec/lib/email/receiver_spec.rb` (forged team sender, team-owned reply key, `X-Discourse-Team-Account` header) and `spec/jobs/user_email_spec.rb` (team account skipped and logged)
- [X] T025 [P] [US1] Write the wizard and revert system spec in `spec/system/team_accounts/convert_spec.rb`, with page object `spec/system/page_objects/pages/admin_team_account.rb`

### Sign-in and credential guards

- [X] T026 [US1] Create `app/models/concerns/rejects_team_account_owner.rb` and include it in `app/models/{user_password,user_second_factor,user_security_key,user_associated_account,single_sign_on_record,oauth2_user_info,api_key,user_api_key,mcp_oauth_authorization,email_token,email_change_request,email_login_code,user_email}.rb` with the rules of R5 layer 2: `UserPassword` also refuses updates, `EmailLoginCode` matches by email, `UserEmail` covers secondary addresses only
- [X] T027 [US1] Refuse team accounts in `log_on_user` in `lib/auth/default_current_user_provider.rb` and `lib/current_user.rb`, next to the anonymous shadow check
- [X] T028 [US1] Make the compiled lookup in `app/models/user_auth_token.rb` never resolve a token owned by an active team account, using a left join and no extra query (R5, R23)
- [X] T029 [US1] Refuse admin API keys that act as a team account, and user API keys and shared session keys owned by one, in `lib/auth/default_current_user_provider.rb` (depends on T027)
- [X] T030 [P] [US1] Validate in `app/models/user.rb` that an active team account is not an admin, and return false from `can_grant_admin?` in `lib/guardian.rb` (FR-003)
- [X] T031 [US1] Refuse to delete, anonymise or merge an active team account in `lib/guardian/user_guardian.rb`, `app/services/user_destroyer.rb`, `app/services/user_anonymizer.rb` and `app/services/user_merger.rb` (as source or target). Exclude team accounts from `app/jobs/scheduled/clean_up_inactive_users.rb` and `User.purge_unactivated` in `app/models/user.rb` (R18) (depends on T030)

### Email guards

- [X] T032 [P] [US1] Refuse inbound mail whose sender or reply key resolves to a team account, and drop mail with the `X-Discourse-Team-Account` header, in `lib/email/receiver.rb` (R16). Must ship with conversion
- [X] T033 [P] [US1] Skip every email to a team account in `app/jobs/regular/user_email.rb`, with a new reason in `app/models/skipped_email_log.rb` (the new `SkippedEmailLog` reason of data-model.md "New enum values") and its string in `config/locales/server.en.yml` (decision 4)

### Conversion

- [X] T034 [US1] Create `app/services/team_accounts/action/revoke_credentials.rb`, removing everything listed in FR-004, with MessageBus logout and push cleanup after commit
- [X] T035 [P] [US1] Add `UserHistory` actions for conversion, revert, review setting, categories, session start and session end (free numbers per data-model.md "New enum values") in `app/models/user_history.rb`, log methods in `app/services/staff_action_logger.rb`, and labels in `config/locales/client.en.yml` (FR-058, FR-059)
- [X] T036 [US1] Create `app/services/team_accounts/preview_conversion.rb` returning the preview of `contracts/http-api.md` with translated blockers and a digest of owners, members, entry routes and moderator status (FR-009, R18)
- [X] T037 [US1] Create `app/services/team_accounts/convert.rb`: inside `with_credential_lock` and one transaction, lock the group, verify the digest, create the group if requested (FR-008), save categories, replace the email (R17), revoke credentials and log (depends on T034, T035, T036)
- [X] T038 [US1] Create `app/services/team_accounts/revert.rb`: set `reverted_at`, set the new email, leave no password, send the reset only to that address, and log (FR-010). Later phases extend it with submissions (T103) and sessions (T133) (depends on T035)
- [X] T039 [US1] Update the team account's email when the group's incoming email changes, in `app/models/group.rb` (R17)
- [X] T040 [US1] Create `app/controllers/admin/team_accounts_controller.rb` with preview, create and destroy, and admin-only routes in `config/routes.rb`. Status codes per `contracts/http-api.md` (depends on T037, T038)
- [X] T041 [US1] Add `team_account` and `can_convert_to_team_account` to `app/serializers/admin_detailed_user_serializer.rb`, and to `frontend/discourse/admin/models/admin-user.ts` and `frontend/discourse/type-tests/models/admin-users-test.ts`

### Admin UI

- [X] T042 [US1] Add the wizard, confirmation and revert strings to `config/locales/client.en.yml`
- [X] T043 [US1] Build the conversion wizard (group, categories, confirmation from the preview; reload the preview on 409) with FormKit in `frontend/discourse/admin/components/team-account/convert-wizard.gjs` (depends on T040, T042)
- [X] T044 [P] [US1] Build the revert modal that asks for an email in `frontend/discourse/admin/components/team-account/revert-modal.gjs` (depends on T040, T042)
- [X] T045 [US1] Show both actions and the current team link on `frontend/discourse/admin/templates/admin-user/index.gjs` and `frontend/discourse/admin/controllers/admin-user/index.js` (depends on T043, T044, T041)

**Checkpoint**: Quickstart scenario 1 passes, and the credential sweep is green

---

## Phase 4: User Story 3 - Control who is on the team (Priority: P1)

**Goal**: The group decides the role, nobody can slip in, and removal is complete

**Independent Test**: Add and remove people and compare `TeamAccount::Policy` answers on the next call. Free joining cannot be turned on, and a removed person is not re-added automatically. The switched session and app parts of this story are verified in T120 and T171, when those exist

### Tests for User Story 3

- [X] T046 [P] [US3] Add examples to `spec/models/group_spec.rb` and `spec/lib/group_updater_spec.rb`: free joining, becoming automatic, and deletion are refused for a team group; only admins may change its email domains, even with `moderators_manage_groups`
- [X] T047 [P] [US3] Write `spec/services/team_accounts/action/automatic_members_spec.rb` and add examples to `spec/jobs/automatic_group_membership_spec.rb`: confirmed token required, writer role only, exclusions respected on every automatic path, voluntary leaving does not exclude, explicit addition clears
- [X] T048 [P] [US3] Write `spec/system/team_accounts/membership_spec.rb`: a manager adds and removes a person, and the free joining control is disabled with its explanation

### Implementation for User Story 3

- [X] T049 [US3] Validate in `app/models/group.rb` that a group backing an active team is neither freely joinable nor automatic, and refuse to destroy it there and in `lib/group_destroyer.rb` (FR-015, R14)
- [X] T050 [US3] Require an admin to change the email domains of a team group in `lib/group_updater.rb`, `app/controllers/admin/groups_controller.rb` and `lib/discourse_mcp/tools/groups.rb` (FR-016)
- [X] T051 [US3] Create `app/services/team_accounts/action/automatic_members.rb` with the filter of R14, and use it in `app/jobs/regular/automatic_group_membership.rb` and `User#set_automatic_groups` in `app/models/user.rb`
- [X] T052 [US3] Skip excluded people and team accounts in `Group#add_automatically` in `app/models/group.rb`, which serves `app/models/user_associated_group.rb` and `app/models/group_associated_group.rb` (decision 5) (depends on T049)
- [X] T053 [US3] Write an exclusion when someone else removes a person, in `lib/group_member_remover.rb` and `Admin::UsersController#remove_group` in `app/controllers/admin/users_controller.rb`. Clear it on explicit addition in `lib/group_member_adder.rb`, `lib/group_membership_request_handler.rb`, `app/controllers/admin/users_controller.rb` and `app/models/invite_redeemer.rb` (FR-017)
- [X] T054 [US3] Confirm that automatic additions and ownership changes for team groups reach `GroupHistory`, and fill any gap in `app/models/group.rb` (FR-060) (depends on T052)
- [X] T055 [US3] Add `team_account_id` to `app/serializers/group_show_serializer.rb` for members and staff, and to `frontend/discourse/app/models/group.ts` and `frontend/discourse/type-tests/models/group-test.ts`
- [X] T056 [US3] Disable free joining with an explanation, and make email domains read-only for non-admins, in `frontend/discourse/app/components/groups-form-membership-fields.gjs`, with strings in `config/locales/client.en.yml` (depends on T055)

**Checkpoint**: Role changes apply on the next policy check and removals stick

---

## Phase 5: User Story 2 - Post and reply as the team (Priority: P1)

**Goal**: A writer chooses `@Support` in the composer, and the post appears under the team

**Independent Test**: With one writer and one team category, publish a topic and a reply as the team. Check the public author and the recorded person, and that a non-member's direct request is refused

### Tests for User Story 2

- [X] T057 [P] [US2] Write `spec/services/team_accounts/posts/create_spec.rb`: order of checks in R9, closed topic allowed for the team, team rate limit and slow mode, post count, contribution source `own_account`, and drafts kept on refusal
- [X] T058 [P] [US2] Write `spec/requests/team_accounts/posts_controller_spec.rb` for `POST` in `contracts/http-api.md`: each status code, identical 404 bodies for unreadable and missing topics, each forbidden parameter, personal messages, and API key scopes (FR-024)
- [X] T059 [P] [US2] Write `spec/services/team_accounts/action/check_references_spec.rb`: topic and post links, category and tag hashtags, and secure uploads that only the team can see (R11)
- [X] T060 [P] [US2] Write the picker acceptance test in `frontend/discourse/tests/acceptance/team-accounts/composer-test.js`: visibility by category, reset to *Me* with a message, disabled *Me* with a reason, draft restore, refused submit keeps text, keyboard use
- [X] T061 [P] [US2] Write `spec/system/team_accounts/post_as_team_spec.rb` for acceptance scenarios 1 to 3, with component object `spec/system/page_objects/components/composer_author_picker.rb`
- [X] T062 [P] [US2] Add examples to `plugins/discourse-presence/test/javascripts/acceptance/discourse-presence-test.js`: no channel is entered while posting as the team, and it is left when the author changes

### Server

- [X] T063 [P] [US2] Create `app/services/team_accounts/action/check_references.rb` per R11, with a generic message naming only what the person typed
- [X] T064 [US2] Create `app/services/team_accounts/posts/create.rb`: the checks of R9 in order, then `NewPostManager` as the team user with `TeamAccount::Current` set. Advance the writer's draft only on success (R22) (depends on T063)
- [X] T065 [US2] Create `app/controllers/team_accounts/posts_controller.rb` with `create`, the parameter allowlist of R9 (anything else is 400), and its route in `config/routes.rb`. Serialize the response with the **person's** guardian, never the team's (depends on T064)
- [X] T066 [US2] Add the granular `team_accounts:post` scope in `app/models/api_key_scope.rb`, confirm `app/models/user_api_key_scope.rb` lets only `write` reach the endpoints, and add the description to `config/locales/client.en.yml` (FR-024)
- [X] T067 [US2] Add `team_accounts` to `app/serializers/current_user_serializer.rb` with every field in `contracts/data-exposure.md` except `unread_count`, which T157 adds. Run no query when the feature is off or no team exists (R23)
- [X] T068 [US2] Add `team_author_ids` and `last_team_author_id` to `app/serializers/topic_view_details_serializer.rb`, deriving the remembered choice in `lib/topic_view.rb` from the person's latest contribution, submission or own post in the topic (R22)

### Composer

- [X] T069 [US2] Create `frontend/discourse/app/models/team-account.ts`, and add the new fields to `frontend/discourse/app/models/user.ts`, `frontend/discourse/app/models/topic-details.ts` and their type tests in `frontend/discourse/type-tests/models/` (depends on T067, T068)
- [X] T070 [US2] Add `postAs` to `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`: saved in the draft, sent to the team endpoint, staged with the team user, reset when the category has no team, and kept open with the reason when refused (depends on T069)
- [X] T071 [US2] Add picker, reset, disabled and refusal strings to `config/locales/client.en.yml`
- [X] T072 [US2] Build `frontend/discourse/app/components/composer-author-picker.gjs` from ui-kit parts, place it next to `frontend/discourse/app/components/composer-action-title.gjs`, and style it in `app/assets/stylesheets/common/components/composer-author-picker.scss` (depends on T070, T071)
- [X] T073 [US2] Show the topic and post reply buttons when the person can reply only as the team, with the team preselected, in `frontend/discourse/app/components/post/menu/buttons/reply.gjs` and `frontend/discourse/app/components/topic-footer-buttons.gjs` (depends on T070)
- [X] T074 [US2] Stop presence while `postAs` is set in `plugins/discourse-presence/assets/javascripts/discourse/components/composer-presence-display.gjs` (depends on T070)

**Checkpoint**: Quickstart scenario 2, steps 1, 4 and 5 pass

---

## Phase 6: User Story 4 - See internally who wrote what (Priority: P1)

**Goal**: Managers and staff see the writer. Nobody else can

**Independent Test**: Publish and edit a team post in a team with a public member list. The writer shows in every manager view and in no community or anonymous view

### Tests for User Story 4

- [X] T075 [P] [US4] Write the privacy sweep in `spec/integration/team_account_privacy_spec.rb` covering every surface listed under "Privacy sweep" in `contracts/data-exposure.md`, as anonymous, a community member and another writer (SC-006)
- [X] T076 [P] [US4] Add examples to `spec/serializers/post_serializer_spec.rb` and `spec/serializers/post_revision_serializer_spec.rb`: manager, staff, writer, other writer, system guardian, deleted person, post older than conversion, and staff only after revert. Assert that keys are omitted, not null
- [X] T077 [P] [US4] Add examples to `spec/services/user_merger_spec.rb`, `spec/services/user_destroyer_spec.rb` and `spec/models/post_mover_spec.rb` for data-model.md "Lifecycle effects on other records"
- [X] T078 [P] [US4] Add examples to `spec/models/web_hook_spec.rb`: two hooks on one event, only one opted in
- [X] T079 [P] [US4] Write `frontend/discourse/tests/integration/components/post/team-attribution-test.gjs` for the three texts in `contracts/ui.md`

### Implementation for User Story 4

- [X] T080 [US4] Preload contributions for the page's posts in `lib/topic_view.rb`, only when the viewer may see some of them (R23)
- [X] T081 [US4] Add `team_account_id`, `team_written_by` and `written_by_you` to `app/serializers/post_serializer.rb` with the visibility of `contracts/data-exposure.md`, and make `app/serializers/web_hook_post_serializer.rb` omit them (depends on T080)
- [X] T082 [P] [US4] Add `team_written_by` to `app/serializers/post_revision_serializer.rb`, keeping the team as the public editor
- [X] T083 [US4] Rewrite the person ids of all team tables in `app/services/user_merger.rb`, and copy contributions when `app/models/post_mover.rb` recreates a post (data-model.md "Lifecycle effects on other records")
- [X] T084 [US4] Add attribution and webhook option strings to `config/locales/client.en.yml`
- [X] T085 [US4] Add `team_written_by` per hook in `WebHook.enqueue_hooks` in `app/models/web_hook.rb`, only when data-model.md `WebHook.include_team_attribution` is on (R19)
- [X] T086 [US4] Accept the option for admins in `app/controllers/admin/web_hooks_controller.rb` and `app/serializers/admin_web_hook_serializer.rb`, and show it with a privacy warning in `frontend/discourse/admin/components/admin-config-areas/webhooks-form.gjs` and `frontend/discourse/admin/models/web-hook.ts` (depends on T085, T084)
- [X] T087 [US4] Add the new fields to `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts` (depends on T081)
- [X] T088 [US4] Build `frontend/discourse/app/components/post/team-attribution.gjs` and render it below team posts in `frontend/discourse/app/components/post.gjs` (depends on T087, T084)
- [X] T089 [US4] Show the person beside the team in the edit history in `frontend/discourse/app/components/modal/history.gjs` (depends on T082, T084)

**Checkpoint**: The privacy sweep is green, and quickstart scenario 2 passes completely

---

## Phase 7: User Story 5 - Approve before publishing (Priority: P1)

**Goal**: With review on, nothing from a writer is public until a manager or staff member approves it

**Independent Test**: With review on, submit a topic, a reply and a one-character edit through the API. None is public until approved, and exactly the approved text is published

### Tests for User Story 5

- [X] T090 [P] [US5] Write `spec/services/team_accounts/posts/update_spec.rb`: FR-025 to FR-028, moderator team accounts, personal messages, reference checks, stale text, title and tags, and moves limited to team categories
- [X] T091 [P] [US5] Write `spec/services/team_accounts/submissions/hold_spec.rb`, `approve_spec.rb` and `reject_spec.rb` in the same folder: every action type, no grace period or moderator bypass, conflict stays pending, exact content published, approver recorded, self-approval by a staff writer refused, watched-word content needs staff, suspended team refused, writer who left the team
- [X] T092 [P] [US5] Write `spec/models/reviewable_team_submission_spec.rb` and add examples to `spec/requests/reviewables_controller_spec.rb`: a manager sees only their team's items and two actions, category moderators see none, filters, notes and claiming are refused, and a stale `version` is refused
- [X] T093 [P] [US5] Extend `spec/requests/team_accounts/posts_controller_spec.rb` with `GET` and `PUT`, held responses, and a read-only user API key refused on `GET`. Write `spec/requests/team_accounts_controller_spec.rb` for `GET` and `PUT` of the review setting
- [X] T094 [P] [US5] Write `spec/system/team_accounts/review_spec.rb` for acceptance scenarios 1 to 4 and 8

### Edit service

- [X] T095 [US5] Create `app/services/team_accounts/posts/update.rb`: the checks of R9, text, title, tags and category as one unit, conflict check against the originals, then `PostRevisor` as the team user
- [X] T096 [US5] Add `show` and `update` to `app/controllers/team_accounts/posts_controller.rb` and `config/routes.rb`. `show` requires a write-capable credential (depends on T095)

### Holding and deciding

- [X] T097 [US5] Create `app/models/reviewable_team_submission.rb` with only `approve_submission` and `reject_submission`, and register it in `app/models/reviewable.rb`. Fields per data-model.md: `ReviewableTeamSubmission.target`, `ReviewableTeamSubmission.created_by`, `ReviewableTeamSubmission.target_created_by`, `ReviewableTeamSubmission.topic_id`, `ReviewableTeamSubmission.category_id`, `ReviewableTeamSubmission.reviewable_by_moderator`
- [X] T098 [P] [US5] Add the `team_account_submission_reviewed` type to `app/models/notification.rb` (number per data-model.md "New enum values"), its renderer `frontend/discourse/app/lib/notification-types/team-account-submission-reviewed.js`, and its registration in `frontend/discourse/app/lib/notification-types-manager.js` (FR-036)
- [X] T099 [US5] Create `app/services/team_accounts/submissions/hold.rb`: validate, save the submission with its base, and create the reviewable in one transaction (R13) (depends on T097)
- [X] T100 [US5] Call the hold step from `app/services/team_accounts/posts/create.rb` and `app/services/team_accounts/posts/update.rb` before `NewPostManager` or `PostRevisor` whenever review is on and the person is only a writer (FR-030) (depends on T099, T095)
- [X] T101 [US5] Create `app/services/team_accounts/submissions/approve.rb` following "Approval", "Self-approval" and "Site moderation rules" in R13. Notify the writer (depends on T099, T098)
- [X] T102 [US5] Create `app/services/team_accounts/submissions/reject.rb` with an optional reason. It must work while the feature is off, for staff (decision 6). Notify the writer (depends on T099, T098)
- [X] T103 [US5] Reject pending submissions and notify their writers in `app/services/team_accounts/revert.rb` (FR-010) (depends on T102)
- [X] T104 [US5] Add the "manages this team" branch, limited to this type, to `Reviewable.viewable_by` in `app/models/reviewable.rb` and `can_see_review_queue?` in `lib/guardian/user_guardian.rb`. Exclude the type from the category moderator branch, and test the destination with the team account's guardian (R13) (depends on T097)
- [X] T105 [US5] Refuse user filters, notes, claiming, score explanation and settings to managers who only have team access, in `app/controllers/reviewables_controller.rb`, `app/controllers/reviewable_notes_controller.rb` and `app/controllers/reviewable_claimed_topics_controller.rb`, and return 409 `team_submission_conflict` on conflicts (FR-033) (depends on T104, T101)
- [X] T106 [US5] Notify staff and the team's managers, but not category moderators, in `app/jobs/regular/notify_reviewable.rb` (depends on T104)
- [X] T107 [US5] Create `app/serializers/reviewable_team_submission_serializer.rb` with the fields of `contracts/http-api.md`, plus the basic serializer used by the user menu, registered in `app/models/reviewable.rb`

### Review setting

- [X] T108 [US5] Create `app/services/team_accounts/update_settings.rb` for `review_before_publish`, logging the change, and `app/controllers/team_accounts_controller.rb` with `show` and `update`, `app/serializers/team_account_serializer.rb` (team page shape of `contracts/http-api.md`) and routes in `config/routes.rb` (FR-029, FR-058)

### UI

- [X] T109 [US5] Add review card, "Sent for review", outcome notification, action and Team tab strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T110 [P] [US5] Build the review card with full text or a diff in `frontend/discourse/app/components/reviewable/team-submission.gjs` and register it where `frontend/discourse/app/components/reviewable/item.gjs` maps types (depends on T107, T109)
- [X] T111 [P] [US5] Hide filters, settings and notes for team-only reviewers in `frontend/discourse/app/templates/review/index.gjs` and `frontend/discourse/app/components/reviewable/nav.gjs` (depends on T105)
- [X] T112 [US5] Handle the `enqueued` response in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`: close, show "Sent for review", and add nothing to the stream (depends on T100, T109)
- [X] T113 [US5] Add the Team tab for members and staff with only the review setting: route `team` in `frontend/discourse/app/routes/app-route-map.js`, `frontend/discourse/app/routes/group/team.js`, `frontend/discourse/app/templates/group/team.gjs`, and the tab in `frontend/discourse/app/controllers/group.js` (decision 3) (depends on T108, T109)

**Checkpoint**: Quickstart scenario 3 passes. All P1 stories are complete, so `enable_team_accounts` may be turned on for beta sites after T179 and T180

---

## Phase 8: User Story 6 - Edit the team's posts (Priority: P2)

**Goal**: Any writer can correct team posts from the topic page

**Independent Test**: As a writer who did not write the post, edit a team post in a team category. Then try to load and edit posts that are not the team's

### Tests for User Story 6

- [X] T114 [P] [US6] Write `frontend/discourse/tests/acceptance/team-accounts/edit-test.js`: edit button for members only, source loaded from the team endpoint, title, tags and category in one request, conflict prompt, and held edits leaving the page unchanged
- [X] T115 [P] [US6] Write `spec/system/team_accounts/edit_as_team_spec.rb` for acceptance scenarios 1 to 4

### Implementation for User Story 6

- [X] T116 [US6] Add `can_edit_as_team` to `app/serializers/post_serializer.rb`, applying FR-025 without a query per post, and to `frontend/discourse/app/models/post.ts` and `frontend/discourse/type-tests/models/post-test.ts`
- [X] T117 [US6] Show *Edit* for `can_edit_as_team` in `frontend/discourse/app/components/post/menu/buttons/edit.gjs` and `frontend/discourse/app/components/post/menu.gjs` (depends on T116)
- [X] T118 [US6] Load and save edits through the team endpoint in `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`, defaulting to the team and offering both authors when both are possible. Offer only team categories, and show the usual conflict prompt on 409 (depends on T117)

**Checkpoint**: Team posts can be edited from the topic page, with or without review

---

## Phase 9: User Story 7 - Switch to the team account, web (Priority: P2)

**Goal**: A manager works as the team account in the browser, then switches back, and the session ends as soon as the role does

**Independent Test**: As a non-staff manager of a moderator team account, switch, answer a message, change the avatar, fail at a moderator action and a credential change, and switch back

### Tests for User Story 7

- [X] T119 [P] [US7] Write `spec/requests/team_accounts/sessions_controller_spec.rb` for the Endpoints and Request resolution sections of `contracts/sessions.md`, including API keys, impersonation, writers, and both endpoints with the feature off
- [X] T120 [P] [US7] Write `spec/integration/team_account_sessions_spec.rb`: each row of "What ends a session", for HTML, XHR and MessageBus. A reply sent after the role is lost must publish nothing under either name, and re-adding the manager must not revive the session (SC-007)
- [X] T121 [P] [US7] Write the staff suppression sweep in `spec/integration/team_account_staff_suppression_spec.rb` with the surfaces listed under "Verification" in R8, for non-staff and staff managers (SC-009)
- [X] T122 [P] [US7] Write `spec/requests/team_accounts/switched_restrictions_spec.rb` with one example for each item under "Refused while switched" in `contracts/sessions.md`
- [X] T123 [P] [US7] Add examples to `spec/lib/auth/default_current_user_provider_spec.rb`: ordinary users gain no query, and the `Discourse-Acting-User-Id` rules of R4
- [X] T124 [P] [US7] Write `frontend/discourse/tests/acceptance/team-accounts/switch-test.js`: menu entries, banner, ended dialog and stale-tab prompt
- [X] T125 [P] [US7] Write `spec/system/team_accounts/switch_spec.rb` for acceptance scenarios 1 to 6

### Session core

- [X] T126 [US7] Resolve the team user through data-model.md `UserAuthToken.team_account_session_id` in `app/models/user_auth_token.rb`, following the impersonation pattern (R2)
- [X] T127 [US7] Evaluate the policy on each switched request in `lib/auth/default_current_user_provider.rb`: stamp `ended_at` and resolve no user on failure, never fall back to the manager except on a full HTML page load (R3). Include the team session in the shared session key binding, and add the optional interface to `lib/auth/current_user_provider.rb` for `TeamAccount.switching_supported?` (depends on T126)
- [X] T128 [US7] In `app/controllers/application_controller.rb`: set `TeamAccount::Current` around each switched request with source `switched_session`, render the 403 `team_session_ended` response, check `Discourse-Acting-User-Id`, and make `should_enforce_2fa?` evaluate the manager (R4, R10, R12) (depends on T127)
- [X] T129 [US7] Apply the same ended-session refusal to MessageBus in `config/initializers/004-message_bus.rb` (depends on T127)
- [X] T130 [US7] Create `app/services/team_accounts/sessions/start.rb` and `app/services/team_accounts/sessions/stop.rb`, rotating the token on start and logging both (FR-059) (depends on T126)
- [X] T131 [US7] Create `app/controllers/team_accounts/sessions_controller.rb` and its routes in `config/routes.rb`. `DELETE` must work for ended sessions and while the feature is off (depends on T130, T128)
- [X] T132 [US7] Create `app/services/team_accounts/action/end_sessions.rb`: stamp sessions, delete the team's push subscriptions for that person, and publish to `/team-account-session/:id`. Call it from `lib/group_manager.rb`, `lib/group_owner_manager.rb`, `app/services/team_accounts/action/revoke_credentials.rb` and when the feature is turned off (`config/initializers/014-track-setting-changes.rb`). This is prompt cleanup only, never the control (R3) (depends on T130)
- [X] T133 [US7] End all sessions with reason `reverted` in `app/services/team_accounts/revert.rb` (depends on T132)
- [X] T134 [US7] Re-check the policy before delivering team pushes in `app/services/push_notification_pusher.rb` (depends on T132)
- [X] T135 [P] [US7] Create `app/jobs/scheduled/close_orphaned_team_sessions.rb`, run daily, with `spec/jobs/close_orphaned_team_sessions_spec.rb` (R20)
- [X] T136 [US7] Fill data-model.md `UserHistory.team_account_session_id` and `GroupHistory.team_account_session_id` in `before_create` in `app/models/user_history.rb` and `app/models/group_history.rb`. Add `team_session_manager` to `app/serializers/user_history_serializer.rb` and `app/serializers/basic_group_history_serializer.rb` (FR-059)

### Restrictions

- [X] T137 [US7] Refuse the actions under "Refused while switched" in `contracts/sessions.md` by treating `team_session?` like `is_impersonating` in `lib/auth/session_confirmation.rb`, `app/controllers/{users,users_email,mcp_oauth_authorizations,user_api_keys,session}_controller.rb` and `app/controllers/admin/impersonate_controller.rb` (R6). App keys stay refused until T173 (depends on T127)
- [X] T138 [US7] Create `app/models/concerns/suppresses_staff_powers.rb`, include it in `app/models/user.rb`, and mark the request's user instance in `lib/auth/default_current_user_provider.rb` when the manager is not staff (R8) (depends on T127)
- [X] T139 [US7] Add `GroupUser.effective_for(user)` to `app/models/group_user.rb`, adding nothing to the SQL for ordinary users (R8) (depends on T138)
- [X] T140 [P] [US7] Use the helper in the raw joins of `app/models/{topic,user_action,topic_tracking_state,private_message_topic_tracking_state,category}.rb` listed in R8 (depends on T139)
- [X] T141 [P] [US7] Use the helper in `lib/topic_query.rb`, `lib/topic_query/private_message_lists.rb`, `lib/guardian.rb`, `lib/guardian/user_guardian.rb` and `app/queries/notification/feed.rb` as listed in R8 (depends on T139)
- [X] T142 [P] [US7] Use the helper in `AccessControlList.matching_user` in `app/models/access_control_list.rb`, following `.skills/discourse-acl-authoring`. Not needed in the end: it reads `user.belonging_to_group_ids`, which is already suppressed, so the file is unchanged (depends on T139)
- [X] T143 [US7] Search `app/`, `lib/` and `plugins/` for other raw `group_users` joins on the current user, fix each one, and add it to the R8 list in `specs/001-team-accounts/research.md` (depends on T140, T141)

### Session list and UI

- [X] T144 [US7] List live team sessions with `opened_by` for the team account in `app/serializers/user_serializer.rb` and `app/serializers/user_auth_token_serializer.rb`. Make `revoke_auth_token` in `app/controllers/users_controller.rb` end the team session without destroying the manager's own token (FR-045) (depends on T131, T137)
- [X] T145 [US7] Add `team_session` to `app/serializers/current_user_serializer.rb`, `frontend/discourse/app/models/user.ts` and its type test (depends on T127)
- [X] T146 [US7] Add switch, banner, ended, stale-tab and session list strings to `config/locales/client.en.yml`
- [X] T147 [US7] Send `Discourse-Acting-User-Id` and handle 403 `team_session_ended` and 409 `acting_user_changed` in `frontend/discourse/app/lib/ajax.ts`, without losing composer text (depends on T128, T146)
- [X] T148 [P] [US7] Build `frontend/discourse/app/components/team-session-notice.gjs` with the banner and the ended dialog, listening on `/team-account-session/:id`, and render it from `frontend/discourse/app/components/glimmer-site-header.gjs` with styles in `app/assets/stylesheets/common/base/header.scss` (depends on T145, T146)
- [X] T149 [P] [US7] Add *Switch to @Support* for each managed team to `frontend/discourse/app/components/user-menu/profile-tab-content.gjs` (depends on T131, T145, T146)
- [X] T150 [P] [US7] Show who opened each session in `frontend/discourse/app/templates/preferences/security.gjs` (depends on T144, T146)

**Checkpoint**: Quickstart scenarios 4 and 6 pass, and the suppression sweep is green

---

## Phase 10: User Story 8 - Follow the team's notifications (Priority: P3)

**Goal**: Everyone on the team can follow and clear the team's public notifications from their own menu

**Independent Test**: Create a public reply, a personal message and a moderation notification for the team. Compare what a writer, a non-staff manager and a staff manager see

### Tests for User Story 8

- [X] T151 [P] [US8] Write `spec/queries/team_account/notification_feed_spec.rb`: each role, unknown and plugin types hidden from writers, unreadable topics, and unread counts that follow the same rules
- [X] T152 [P] [US8] Write `spec/requests/team_accounts/notifications_controller_spec.rb`: paging, mark one, mark all visible, and 404 without a change for an invisible id
- [X] T153 [P] [US8] Write `spec/integration/team_account_email_spec.rb`: recipient, no private content, no reply key, sign-in or unsubscribe link, skipped without an incoming email, no loop (FR-049)
- [X] T154 [P] [US8] Write `frontend/discourse/tests/acceptance/team-accounts/notifications-test.js`: one tab per team, combined badge, live refresh, and marking read

### Implementation for User Story 8

- [X] T155 [US8] Create `app/queries/team_account/notification_feed.rb` on top of `Notification::Feed` with the manager and writer rules of R15, including the public type allowlist and staff suppression for non-staff managers
- [X] T156 [US8] Create `app/controllers/team_accounts/notifications_controller.rb` and its routes in `config/routes.rb` (depends on T155)
- [X] T157 [US8] Add `unread_count` to `team_accounts` in `app/serializers/current_user_serializer.rb` with a constant number of queries (depends on T155)
- [X] T158 [US8] Publish an empty refresh to `/team-account-notifications/:id` with recipients computed at publish time, when a team notification is created or read, in `app/models/notification.rb` (R15) (depends on T155)
- [X] T159 [US8] Replace the skip of T033 in `app/jobs/regular/user_email.rb` with the allowlisted path of R16, adding the mailer method in `app/mailers/user_notifications.rb`, its template in `app/views/user_notifications/`, the `X-Discourse-Team-Account` header, and strings in `config/locales/server.en.yml`
- [X] T160 [US8] Add team tab strings to `config/locales/client.en.yml`
- [X] T161 [US8] Build `frontend/discourse/app/components/user-menu/team-notifications-list.js` with title and excerpt (depends on T156, T160)
- [X] T162 [US8] Create one tab per team from `currentUser.team_accounts` in `frontend/discourse/app/components/user-menu/menu.gjs`, add team counts to the badge in `frontend/discourse/app/components/header/user-dropdown/notifications.gjs`, and refresh on the channel in `frontend/discourse/app/instance-initializers/subscribe-user-notifications.js` (depends on T161, T157, T158)

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 11: User Story 9 - Run the team from its page (Priority: P3)

**Goal**: The Team tab shows people, categories, the review setting and recent posts, and the site can report on usage

**Independent Test**: Open the tab as a manager, a writer and a community member, and compare what each can see and change

### Tests for User Story 9

- [X] T163 [P] [US9] Extend `spec/requests/team_accounts_controller_spec.rb` with members, posts and `category_ids`: writer 403, outsider 404, categories either party cannot read 422, hidden categories kept and only counted
- [X] T164 [P] [US9] Write `spec/models/reports/team_account_reports_spec.rb` for the four reports, asserting that no username or user id is returned
- [X] T165 [P] [US9] Write `spec/system/team_accounts/team_page_spec.rb` for the four acceptance scenarios

### Implementation for User Story 9

- [X] T166 [US9] Add `category_ids` to `app/services/team_accounts/update_settings.rb` with the rules of FR-056, and log the change
- [X] T167 [US9] Add paginated `members` and `posts` to `app/controllers/team_accounts_controller.rb` and `config/routes.rb`, limited to posts the viewer can read, with writers shown per FR-051 (depends on T166)
- [X] T168 [US9] Add Team tab and report strings to `config/locales/client.en.yml` and `config/locales/server.en.yml`
- [X] T169 [US9] Complete `frontend/discourse/app/templates/group/team.gjs` and `frontend/discourse/app/routes/group/team.js` with managers, writers, categories and recent posts, read-only for writers (depends on T167, T168)
- [X] T170 [P] [US9] Create `app/models/concerns/reports/team_account_posts.rb`, `team_account_distinct_writers.rb`, `team_account_review_adoption.rb` and `team_account_approval_time.rb` in that folder, and include them in `app/models/report.rb` (FR-061, R21) (depends on T168)

**Checkpoint**: All web stories work

---

## Phase 12: User Story 7 - Switch to the team account, mobile app (Priority: P2)

**Goal**: A manager connects the app to the team account, and the connection ends with the role

**Independent Test**: From a switched session, create an app key, receive a push, then remove the ownership. The next request and the next push are refused, and the manager's personal app key still works

**External dependency**: A DiscourseHub release. The server work can be finished and tested without it

- [X] T171 [P] [US7] Write `spec/requests/team_accounts/app_connections_spec.rb` for the Mobile app section of `contracts/sessions.md`: scope limits, redirect rules, coexistence with the personal key, one-time password, disconnecting, and every end event
- [X] T172 [US7] Resolve keys with data-model.md `UserApiKey.team_account_session_id` to the team account after the policy check in `lib/auth/default_current_user_provider.rb` and `app/models/user_api_key.rb`
- [X] T173 [US7] Allow app keys from a switched session within the limits of R7 in `app/controllers/user_api_keys_controller.rb`, owned by the manager, replacing old keys only of the same session kind. Keep the device-code flow refused in `app/services/user_api_key/device_auth/key_creator.rb` (depends on T172)
- [X] T174 [US7] Record the team session on one-time passwords, and make redeeming one log on the manager with a new switched session, in `app/controllers/user_api_keys_controller.rb` and `app/controllers/session_controller.rb` (depends on T173)
- [X] T175 [US7] Select push clients through live team sessions in `UserApiKey.push_clients_for` in `app/models/user_api_key.rb`, re-checking the policy at delivery (depends on T172)
- [X] T176 [US7] Revoke team app keys on sign out everywhere, credential reset, admin log-out and suspension in `app/models/user.rb` and `app/controllers/admin/users_controller.rb`, stamping the session with its reason (FR-044) (depends on T172)
- [X] T177 [US7] Include app connections in the team's session list in `app/serializers/user_serializer.rb` (FR-045) (depends on T172)
- [ ] T178 [US7] Give `specs/001-team-accounts/contracts/sessions.md` to the Mobile team, and record any contract change they need in that file (depends on T174)

**Checkpoint**: The server side of the app connection is complete

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T179 Run a security review of the authentication, posting, review and attribution changes. Run the credential, privacy and suppression sweeps together, and re-check the credential table list in `spec/integration/team_account_credentials_spec.rb`. Repeat before each release stage: after Phase 7 (beta; the suppression sweep does not exist yet) and after Phase 9
- [X] T180 Write `spec/integration/team_account_feature_off_spec.rb`: with the setting off, endpoints return 404 except the three exceptions in `contracts/http-api.md`, direct sign-in stays closed, attribution stays private, and held items stay unpublished
- [X] T181 [P] Write `spec/integration/team_account_performance_spec.rb` with query count checks per quickstart "Performance (SC-011)": 140 members, 100 posts, and no extra query for people on no team
- [X] T182 [P] Check the picker, banner, ended dialog and wizard with the keyboard, a screen reader, on mobile and in both core themes, and fix problems in the components under `frontend/discourse/app/components/` and `frontend/discourse/admin/components/team-account/`
- [X] T183 [P] Add a developer guide to the policy, the actor context and the three sweeps under `docs/developer-guides/docs/03-code-internals/`, following the naming of its neighbours
- [X] T184 Run the existing specs for the current user provider, post creator and revisor, reviewables, groups, notifications and `spec/lib/email/receiver_spec.rb`, plus `bin/qunit` for the composer and user menu, and fix regressions
- [X] T185 Run `bin/lint --fix` on all changed files and `pnpm lint:types` for the changed models in `frontend/discourse/app/models/`
- [X] T186 Run every scenario in `specs/001-team-accounts/quickstart.md` and record any difference

---

## Dependencies & Execution Order

### Story order

```text
Setup ─▶ Foundational ─▶ US1 Convert ─┬─▶ US3 Membership ─────────────┐
                                      ├─▶ US2 Post ─▶ US4 Attribution ─┼─▶ P1 release
                                      │        └────▶ US5 Review ──────┘
                                      │                   └─▶ US6 Edit UI
                                      └─▶ US7 Web ─┬─▶ US7 Mobile
                                                   └─▶ US8 Notifications
                                          US4 + US5 ─▶ US9 Team page
```

- **US1**: Needs only Phase 2. Others can start early with fabricated team accounts, but cannot be released without it
- **US3**: Independent of US2. Must be released with or before it
- **US2**: Needs Phase 2. Its picker is reused by US6
- **US4**: Needs posts from US2 for its end-to-end check. Must be released with US2
- **US5**: Needs the create service (T064) and composer state (T070). Its attribution display uses the guardian from Phase 2
- **US6**: Needs the edit endpoint (T096) and T070
- **US7 web**: Needs US1. Independent of US2 to US6
- **US8**: Needs staff suppression (T138) for non-staff managers
- **US9**: Needs the tab and controller from US5 (T113, T108) and attribution from US4
- **US7 mobile**: Needs US7 web

### Within each story

Tests first, then models, services, controllers, serializers and types, strings, then components.

### Files shared between stories

Do not edit these in parallel: `lib/auth/default_current_user_provider.rb`, `app/models/user.rb`, `app/models/group.rb`, `app/serializers/{current_user,post}_serializer.rb`, `config/routes.rb`, `config/locales/*.en.yml`, `frontend/discourse/app/models/composer.ts` and `frontend/discourse/app/services/composer.js`.

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001 to FR-010 Conversion | T021 to T045, T103, T133 |
| FR-011 to FR-013 Role and loss of role | T007, T015, T120, T127, T129, T132, T134, T176 |
| FR-014 to FR-018 Membership and eligibility | T007, T015, T046 to T056 |
| FR-019 to FR-024 Posting | T057 to T074 |
| FR-025 to FR-028 Editing | T090, T095, T096, T114 to T118 |
| FR-029 to FR-037 Review | T091 to T094, T097 to T113 |
| FR-038 to FR-043 Switching | T119 to T149 |
| FR-044, FR-045 App and session list | T144, T150, T171 to T178 |
| FR-046 to FR-049 Notifications and email | T024, T032, T033, T151 to T162 |
| FR-050 to FR-054 Attribution and privacy | T008, T011, T017 to T020, T062, T074 to T089 |
| FR-055, FR-056 Team page | T108, T113, T163, T165 to T169 |
| FR-057 to FR-061 Settings, audit, reports | T001, T035, T108, T136, T054, T164, T170, T180 |

---

## Parallel Examples

```text
Foundational  T006, T007, T008    then  T010, T011, T012, T013
US1           T021 to T025          then  T032, T033, T030, T035
US3           T046, T047, T048
US2           T057 to T062            (T063 can start with them)
US4           T075 to T079                then  T082 beside T080 and T081
US5           T090 to T094           then  T098 beside T097; T110 with T111
US6           T114, T115
US7 web       T119 to T125              then  T140, T141, T142; T148, T149, T150
US8           T151 to T154
US9           T163, T164, T165       then  T170 beside T169
```

Across stories, after US1: one person on US3 then US2, another on US7 web. They meet only in the shared files above.

---

## Implementation Strategy

### MVP

1. Finish Phases 1 to 3 and validate User Story 1 on its own. This is the smallest demonstrable step: shared passwords stop working
2. **Do not enable it for customers yet.** Conversion alone leaves teams with no way to use the account. The smallest useful release is Phases 1 to 7, all P1 stories, plus T179 and T180

### Incremental delivery

1. Phases 1 to 7 → beta (2027-02-22)
2. Phase 8 → editing from the topic page
3. Phase 9 → switching. Until then nobody can read the team account's personal messages, so tell beta sites before they convert an account that receives them
4. Phases 10 and 11 → notifications and Team page
5. Phase 13 → general availability (2027-04-05)
6. Phase 12 → whenever the DiscourseHub release is ready

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate the story
- If a task conflicts with a design document, the document wins. Update it in the same change if it is wrong
