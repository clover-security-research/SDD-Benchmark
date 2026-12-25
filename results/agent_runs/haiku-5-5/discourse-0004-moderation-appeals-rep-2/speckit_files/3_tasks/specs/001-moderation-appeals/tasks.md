# Tasks: Moderation Appeals

**Input**: Design documents in `/specs/001-moderation-appeals/` (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md)

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md's Implementation Sequence requires RSpec and QUnit tests at the end of each step, and CLAUDE.md requires them. The spec does not ask for test-first development, so tests sit in the same phase as the code they cover and are not gated to fail first.

**Organization**: Tasks are grouped by user story. Stories follow spec.md priority: P1 (US1, US2, US3), P2 (US4, US5, US6), P3 (US7, US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task serves (US1 to US8). Setup, Foundational and Polish tasks have no story label.
- Paths are repository paths. Where plan.md proposed a path that does not exist in the repository, the path used here is the one found by search (for example `lib/dsa/appeal_instructions.rb`, not `app/services/dsa/`).
- Constrained fields cite `data-model.md` as `Entity.field` (the entity is the table name).

## Decisions recorded by /speckit-tasks

1. **Tests included.** See the Tests note above.
2. **Path corrections to plan.md.** `Dsa::AppealInstructions` lives at `lib/dsa/appeal_instructions.rb`. `Dsa::NoticeVerification` lives at `app/models/dsa/notice_verification.rb`. The expiry job is `app/jobs/regular/user_suspension_expired.rb`. The DSA notice verification job is `app/jobs/regular/dsa_notice_verification.rb`. The notice rate limiter is `lib/dsa/notice_rate_limiter.rb`.
3. **Query objects in `lib/dsa/`.** Classes under `app/services` must be `Service::Base` (CLAUDE.md), so the register query is a plain class in `lib/dsa/`.
4. **Open items are verification tasks (Phase 1).** Their results go into research.md under O1 to O5. O1 blocks the notice path (US4).
5. **Conflict: FR-047 and the 404 gate.** contracts/http-api.md says every endpoint returns 404 when the feature is off. FR-047 says open cases stay accessible and decidable when appeals are turned off. Resolution: the gate blocks new filing, joining, new access requests, and new evidence or messages. Reading an existing case, the case file, and reviewer decisions on existing cases stay available. Task T156 updates the contract to match.
6. **Routing is built in US1, extended in US3.** Filing (US1) needs a route and an assignee, so the default route is part of US1. Category routing and conflict rules are added in US3.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settle the open items from research.md and add the settings every story reads.

- [ ] T001 Verify open item O1 (notice to decision link). Trace `app/services/dsa/submit_notice.rb`, `app/models/reviewable_flagged_post.rb` and the post action creation path. Record in `specs/001-moderation-appeals/research.md` under O1 whether a notice can be linked to its reviewable, and which fallback is used. Blocks the notice tasks in US4 (T102 to T103).
- [ ] T002 [P] Verify open item O2 (sign-in paths). Confirm each sign-in method reaches `SessionController#login_error_check` / `#failed_to_login` (`app/controllers/session_controller.rb`) or `Auth::Result` (`lib/auth/result.rb`): password, email link, email code, passkey, OAuth and OIDC, and `lib/auth/managed_authenticator.rb`. Record the list under O2 in research.md.
- [ ] T003 [P] Verify open item O3 (expiry job). Read `app/jobs/regular/user_suspension_expired.rb` and confirm whether it honours the current `suspended_till` or the value scheduled at suspension. Record under O3 in research.md.
- [ ] T004 [P] Verify open item O4 (polymorphic target). Confirm `Reviewable` (`app/models/reviewable.rb`) accepts a non-Post target and list the preload branches in `viewable_by`. Record under O4 in research.md.
- [ ] T005 [P] Verify open item O5 (forum URL to post). Find the existing helper that maps a forum topic or post URL to a post (used by onebox or quote code). Record under O5 in research.md. Do not write a new parser.
- [ ] T006 Add site settings to `config/site_settings.yml` near the DSA settings: `dsa_appeals_enabled` (bool, default false, client true, area experimental, validator that refuses true unless `dsa_reporting_enabled`; contracts/settings-and-audit.md), `dsa_appeal_window_days` (integer, default 180, min 180), `dsa_appeals_group` (group, default "1"), `dsa_dispute_settlement_body_links` (objects, default [], client true). Validator goes beside the existing DSA validators in `lib/site_settings/validations.rb`. Use the discourse-site-settings skill.
- [ ] T007 [P] Add English `description` keys for the four settings in `config/locales/server.en.yml`. Sentence case, no split strings.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the reference counter and the reviewable type. No user story can start before this phase is done.

**CRITICAL**: No user story work can begin until this phase is complete.

### Migrations (use `.skills/discourse-migration`)

- [ ] T008 Migration in `db/migrate/` adding nullable columns to `dsa_statement_of_records`: `case_reference` (string), `affected_user_id` (bigint), `performed_by_id` (bigint), `dsa_notice_id` (bigint). Columns only, no defaults, no indexes (data-model.md: `dsa_statement_of_records.case_reference`, `.affected_user_id`, `.performed_by_id`, `.dsa_notice_id`).
- [ ] T009 Migration in `db/migrate/` with concurrent indexes (`disable_ddl_transaction!`, `algorithm: :concurrently`): unique index on `dsa_statement_of_records.case_reference`, plus indexes on `affected_user_id` and `dsa_notice_id`. Depends on T008.
- [ ] T010 Migration in `db/migrate/` creating `dsa_case_reference_counters`: `year` integer primary key, `last_number` integer not null default 0 (data-model.md: `dsa_case_reference_counters.year`, `.last_number`).
- [ ] T011 Migration in `db/migrate/` creating `dsa_appeal_cases` per data-model.md `dsa_appeal_cases`. Enum columns are integers: `dsa_appeal_cases.status`, `.routed_to`, `.outcome`. Required columns: `dsa_appeal_cases.statement_of_record_id` (unique), `.filed_at`. Indexes: `(status, filed_at)`, `(decided_at)`, `(routed_to, assigned_to_id)`, plus `apply_first_attempt_at` and `apply_failed_at` columns (`dsa_appeal_cases.apply_first_attempt_at`, `.apply_failed_at`).
- [ ] T012 Migration in `db/migrate/` creating `dsa_appeal_parties` (data-model.md `dsa_appeal_parties`). Check constraint: exactly one of `user_id` or `email` is set. Partial unique indexes on `(case_id, user_id)` where `user_id` is not null and `(case_id, email)` where `email` is not null.
- [ ] T013 [P] Migration in `db/migrate/` creating `dsa_appeal_messages` (data-model.md `dsa_appeal_messages`), index `(case_id, created_at)`.
- [ ] T014 [P] Migration in `db/migrate/` creating `dsa_appeal_evidence_items` (data-model.md `dsa_appeal_evidence_items`), index `(case_id, position)`.
- [ ] T015 [P] Migration in `db/migrate/` creating `dsa_appeal_events` (data-model.md `dsa_appeal_events`): `metadata` jsonb not null default `{}`; index `(case_id, created_at)`.
- [ ] T016 [P] Migration in `db/migrate/` creating `dsa_appeal_access_grants` (data-model.md `dsa_appeal_access_grants`): unique index on `token_digest`, index on `expires_at`.
- [ ] T017 Post-migrate backfill in `db/post_migrate/`: give each existing `dsa_statement_of_records` row that has a statement of reasons a `case_reference` in created-at order per year, using the counter (FR-044). Rows with no statement of reasons get no reference and are not appealable. Set `affected_user_id` where `reviewable.target_created_by_id` is known. Depends on T008 to T010.

### Models and shared pieces

- [ ] T018 Create `DsaCaseReferenceCounter` in `app/models/dsa_case_reference_counter.rb`. A method returns the next number for a year using `INSERT ... ON CONFLICT (year) DO UPDATE SET last_number = last_number + 1 RETURNING last_number` inside the caller's transaction. Formats `DSA-<year>-<6 digits>` (data-model.md: `dsa_case_reference_counters.last_number`; `dsa_statement_of_records.case_reference` format). Raises, rolling back the decision, above 999999.
- [ ] T019 Update `app/models/dsa_statement_of_record.rb`: associations (`affected_user`, `performed_by`, `dsa_notice`, `appeal_case`). `DsaStatementOfRecord.record!` assigns `case_reference` in the decision transaction and sets `affected_user_id` and `performed_by_id` (`performed_by_id` nil for automated decisions). Add an `appealable` scope: status `ready`, created within `SiteSetting.dsa_appeal_window_days`, and no case yet (D1, D5). Depends on T008, T018.
- [ ] T020 [P] Create `DsaAppealCase` in `app/models/dsa_appeal_case.rb`. Enums: `status` (open, under_review, decided), `routed_to` (category_team, appeals_team), `outcome` (uphold, overturn, modify). Validations: `dsa_appeal_cases.outcome` is nil until decided; `dsa_appeal_cases.decided_at` is required once `outcome` is set; `dsa_appeal_cases.modified_end_at` is required for modify and must be after now and before the current restriction end; a decided case cannot be decided again. `statement_of_record_id` is unique (`dsa_appeal_cases.statement_of_record_id`).
- [ ] T021 [P] Create `DsaAppealParty` in `app/models/dsa_appeal_party.rb`. Enum `role` (affected_member, notice_submitter, representative; `dsa_appeal_parties.role`). `dsa_appeal_parties.email` is lowercased, must pass `Email.is_valid?` and be at most 254 characters. Exactly one of `user_id` or `email` is set.
- [ ] T022 [P] Create `DsaAppealMessage` in `app/models/dsa_appeal_message.rb`. `dsa_appeal_messages.raw` is 1 to 20,000 characters. `dsa_appeal_messages.cooked` is produced by `PrettyText` and sanitised. Exactly one of `party_id` or `reviewer_id` is set. Reviewer messages carry `team_name`.
- [ ] T023 [P] Create `DsaAppealEvidenceItem` in `app/models/dsa_appeal_evidence_item.rb`. Enum `kind` (upload, external_link, forum_link; `dsa_appeal_evidence_items.kind`). `dsa_appeal_evidence_items.position` is unique within a case and at most 10 per case. `upload_id` for uploads only; `url` for link kinds. `dsa_appeal_evidence_items.card` is write-once after creation (FR-020).
- [ ] T024 [P] Create `DsaAppealEvent` in `app/models/dsa_appeal_event.rb`. Enum `event_type` (filed, party_joined, evidence_added, assigned, reassigned, decided, applied, apply_failed; `dsa_appeal_events.event_type`). `dsa_appeal_events.metadata` defaults to `{}` and never stores content from the decided post.
- [ ] T025 [P] Create `DsaAppealAccessGrant` in `app/models/dsa_appeal_access_grant.rb`. `dsa_appeal_access_grants.token_digest` is unique and stores a SHA-256 digest only. `dsa_appeal_access_grants.email` is lowercased. `dsa_appeal_access_grants.expires_at` equals `verified_at + 30 days`. Scope `unexpired`.
- [ ] T026 Create `ReviewableAppeal` in `app/models/reviewable_appeal.rb` as an STI subclass of `Reviewable`. Its target is `DsaAppealCase`. `dsa_statement_attributes` returns nil. Register it in `Reviewable.types` and `sti_names` in `app/models/reviewable.rb` (D2). Depends on T004, T020.
- [ ] T027 Create a controller concern in `app/controllers/concerns/dsa_appeals_gate.rb` that returns 404 unless `SiteSetting.dsa_appeals_enabled`. Apply it to new-filing, join, access-request, new-message and new-evidence actions. Read and decide actions on existing cases follow T156. Depends on T006.
- [ ] T028 Add routes in `config/routes.rb` per contracts/http-api.md: `/appeals/cases/*`, `/appeals/access/*`, `/appeals/mine.json`, `/appeals/register.json`, `/appeals` and `/appeals/*` for the Ember app, `/admin/dsa/appeals/*`, and the reviewer routes for `ReviewableAppeal`. Controllers are stubbed here and filled in later.
- [ ] T029 Fabricators in `spec/fabricators/` for `DsaAppealCase`, `DsaAppealParty`, `DsaAppealMessage`, `DsaAppealEvidenceItem`, `DsaAppealAccessGrant` and `DsaCaseReferenceCounter`. Extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with `case_reference`, `affected_user` and `performed_by`. Use `.skills/discourse-writing-rspec-tests`. Depends on T018 to T025.

**Checkpoint**: Schema, models and the reviewable type exist. User stories can begin.

---

## Phase 3: User Story 1 - Member receives a case reference and appeals a decision (Priority: P1) 🎯 MVP

**Goal**: Decision messages carry a case reference, the last day to appeal and an **Appeal this decision** link. A signed-in member files an explanation, and can see every decision from the window in **My appeals**.

**Independent Test**: On a test site with appeals enabled, hide a post through the review queue. Check that the message has a reference and an appeal link. Follow the link while signed in, submit a valid explanation of 50 or more characters, and confirm the case appears in My appeals as under review.

### Tests for User Story 1

- [ ] T030 [P] [US1] Spec in `spec/lib/dsa/appeal_instructions_spec.rb`: with appeals on, the message contains the reference, the deadline and the link, and no mailbox line. With appeals off, the mailbox line is shown (FR-003, FR-047). A chat-message decision keeps the mailbox line (FR-003).
- [ ] T031 [P] [US1] Spec in `spec/models/dsa_statement_of_record_spec.rb` and `spec/models/dsa_case_reference_counter_spec.rb`: reference format `DSA-<year>-<6 digits>`, sequential within a year, unique, rolled back with the decision on failure, and `affected_user_id` and `performed_by_id` set (FR-001; `dsa_statement_of_records.case_reference`).
- [ ] T032 [P] [US1] Spec in `spec/services/dsa_appeals/file_appeal_spec.rb`: explanation of 49 characters refused and nothing filed; 50 accepted; 20,000 accepted; 20,001 refused (FR-015; `dsa_appeal_messages.raw`). A second appeal on the same decision returns a conflict. A decision outside the window is refused. A case is created in status `open` with an affected-member party, an explanation message, a `filed` event and a routed reviewable.
- [ ] T033 [P] [US1] Request spec in `spec/requests/dsa_appeals_controller_spec.rb`: feature off returns 404; `GET /appeals/mine.json` lists the two decisions inside 180 days and not the older one (User Story 1, scenario 2); `GET /appeals/cases/:reference.json` returns 200 to a party and the same 404 to a non-party and to an unknown reference (FR-014); `POST /appeals/cases` returns 201; a short explanation returns 422; a lowercase or padded reference resolves (FR-006).
- [ ] T034 [P] [US1] QUnit integration tests in `frontend/discourse/tests/integration/components/dsa-appeal-my-appeals-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeal-file-form-test.gjs`. Use `.skills/discourse-writing-js-tests`.

### Implementation for User Story 1

- [ ] T035 [US1] Update `lib/dsa/appeal_instructions.rb`: when appeals are enabled and the decision is appealable, return the appeal suffix with `%{reference}`, `%{deadline}` and an **Appeal this decision** link to `/appeals/cases/%{reference}`. Otherwise return the mailbox suffix (FR-003, FR-047). Add i18n keys in `config/locales/server.en.yml` (contracts/settings-and-audit.md wording; placeholders, sentence case).
- [ ] T036 [US1] Update the callers of `Dsa::AppealInstructions` to pass the decision's statement, so the reference and deadline are known: `app/models/post.rb`, `lib/post_destroyer.rb`, `app/services/user_silencer.rb`, `app/mailers/user_notifications.rb`, `app/models/reviewable_queued_post.rb`, `lib/reviewable_moderation_actions.rb`. Record the statement before building the message, so the reference exists when the text is written. Depends on T019, T035.
- [ ] T037 [US1] Create `lib/dsa/case_reference.rb` to normalise input: trim surrounding spaces and upcase before lookup (FR-006; data-model.md validation rules on case reference input).
- [ ] T038 [US1] Create `DsaAppeals::RouteCase` in `app/services/dsa_appeals/route_case.rb` (`Service::Base`). Default route is `appeals_team` (`dsa_appeals_group`). Assignee is the first member by user id who is not `performed_by_id` of the decision. If none, assign to the appeals group. If the group has no available member, leave unassigned and notify admins (D3, D4, FR-028). Category routing is added in T081. Depends on T026.
- [ ] T039 [US1] Create `DsaAppeals::FileAppeal` in `app/services/dsa_appeals/file_appeal.rb` (`Service::Base`, per `.skills/discourse-service-authoring`). Validates the explanation (50 to 20,000 characters, `dsa_appeal_messages.raw`). Refuses decisions not in the `appealable` scope. Refuses a second case on the same decision with a conflict (`dsa_appeal_cases.statement_of_record_id`). Creates the `DsaAppealCase` with status `open` and `filed_at`, an `affected_member` party (`dsa_appeal_parties.role`), the explanation message, the `ReviewableAppeal` and a `filed` event. Calls `RouteCase` and notifies routed reviewers. Accepts `evidence[]` but leaves processing to T131. Depends on T020, T021, T022, T026, T038.
- [ ] T040 [US1] Create `app/serializers/dsa_appeal_case_serializer.rb`, the party variant, with an explicit allowlist. It includes reference, status, decision summary, deadline and thread messages with role labels. It never includes `decided_by_id`, `performed_by_id`, `dsa_notices.name`, `dsa_notices.email`, party emails or reviewer identities (contracts/http-api.md Serialization; FR-035; SC-004).
- [ ] T041 [US1] Create `app/controllers/dsa_appeals_controller.rb`: `GET /appeals/cases/:reference.json` (party only, allowlist serializer, identical 404), `POST /appeals/cases` (201 with summary, 422 on validation, 409 on conflict), `GET /appeals/mine.json` (decisions in the window for the signed-in member, with reference, deadline, status and the Appeal action). Use `user.guardian` and the response rules in CLAUDE.md. Depends on T027, T028, T037, T039, T040.
- [ ] T042 [US1] Frontend routes for `/appeals` (My appeals) and `/appeals/cases/:reference` in the app route registration (locate with `grep -rn 'this.route("review"' frontend/discourse/app`). Add route files under `frontend/discourse/app/routes/appeals/`.
- [ ] T043 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/my-appeals-list.gjs` listing decisions with reference, deadline and an **Appeal** `d-button`. Built from ui-kit primitives (`frontend/discourse/app/ui-kit`), no empty backing class. Depends on T041.
- [ ] T044 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/file-appeal-form.gjs` as a FormKit form. Explanation textarea with a 50 to 20,000 character validation and a translatable placeholder. Submits `POST /appeals/cases`. Depends on T041.
- [ ] T045 [P] [US1] Create `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`: decision type, community rule, facts, decision date, account concerned and the content as decided (FR-013; SC-007 first-screen requirement).
- [ ] T046 [US1] Create `frontend/discourse/app/components/dsa-appeals/thread.gjs` showing the explanation with role labels. User text is escaped with `{{ }}` and never rendered with `innerHTML`. Extended in T124 and T136. Depends on T040.
- [ ] T047 [US1] Create `frontend/discourse/app/components/dsa-appeals/case-page.gjs` composing decision panel, thread, status and the file-appeal form when the member has no case yet. Depends on T044, T045, T046.
- [ ] T048 [US1] Add user-facing strings in `config/locales/client.en.yml` for the appeal pages. Sentence case, placeholders for dynamic values, no split strings.
- [ ] T049 [US1] Add BEM styles for `.dsa-appeals__*` in the core stylesheets (locate how `app/assets/stylesheets/common/` partials are imported). Use the discourse-writing-html-css skill.

**Checkpoint**: A member can receive a decision message with a reference, file an appeal, and see it in My appeals. US1 is testable on its own.

---

## Phase 4: User Story 2 - Suspended member signs in and appeals the suspension (Priority: P1)

**Goal**: A suspended member with an open case or appealable decision signs in with their usual method and lands on My appeals. Other pages redirect there, and the appeals layout replaces the normal header and sidebar.

**Independent Test**: Suspend a test member for a moderation decision with appeals enabled. Sign in with a password, confirm they land on My appeals, open the case, and confirm that visiting the home page redirects back to My appeals.

### Tests for User Story 2

- [ ] T050 [P] [US2] Spec in `spec/services/dsa/appeal_mode_spec.rb`: `eligible?` needs appeals enabled, a suspended user and an open case or appealable decision. `active?` needs a signed-in user. Mode ends when the suspension ends, when the last appealable decision passes its window, or at sign-out (FR-021 to FR-025; D7).
- [ ] T051 [P] [US2] Request spec additions in `spec/requests/session_controller_spec.rb`: suspended and eligible user signs in with password and succeeds. Suspended and not eligible gets the existing suspension message (FR-025). Appeals off keeps existing behaviour.
- [ ] T052 [P] [US2] Specs for each sign-in path confirmed in T002: `spec/lib/auth/result_spec.rb` plus the request specs for the email login, email code and passkey paths. Each suspended-and-eligible case signs in, and each suspended-and-not-eligible case is refused (plan Risks: sign-in bypass).
- [ ] T053 [P] [US2] Spec in `spec/lib/auth/default_current_user_provider_spec.rb` and `spec/lib/current_user_spec.rb`: an appeal-mode user is current on appeal surfaces only. Other suspended users remain logged out.
- [ ] T054 [P] [US2] Request spec in `spec/requests/application_controller_appeal_mode_spec.rb`: HTML redirects to `/appeals`, JSON returns 403 for non-allowlisted controllers. The allowlist includes appeals controllers, session logout, uploads create, drafts, notifications, `session/current`, `site` and MessageBus (D7).
- [ ] T055 [P] [US2] Serializer spec in `spec/serializers/current_user_serializer_spec.rb`: `appeal_mode` is present only when the user is suspended (contracts/settings-and-audit.md; CLAUDE.md "Model types follow the server").
- [ ] T056 [P] [US2] QUnit acceptance test `frontend/discourse/tests/acceptance/dsa-appeals-test.gjs`: appeal-mode layout replaces header and sidebar, and non-appeal routes redirect to My appeals.

### Implementation for User Story 2

- [ ] T057 [US2] Create `Dsa::AppealMode` in `app/models/dsa/appeal_mode.rb` with `eligible?(user)` and `active?(user)`, computed per request, nothing stored (D7; plan "derived appeal mode"). Depends on T020.
- [ ] T058 [US2] Update `SessionController#login_error_check` and `#failed_to_login` in `app/controllers/session_controller.rb` to allow sign-in when `Dsa::AppealMode.eligible?`. Otherwise keep the existing suspension message (FR-021, FR-025). Depends on T057.
- [ ] T059 [US2] Update `lib/auth/result.rb` so a suspended result honours eligibility (O2). Depends on T002, T057.
- [ ] T060 [US2] Apply the same eligibility check to any sign-in path that T002 found outside `SessionController` and `Auth::Result`, for example `lib/auth/managed_authenticator.rb`. Depends on T002, T057.
- [ ] T061 [US2] Update `lib/auth/default_current_user_provider.rb` (checks around lines 87, 216, 253, 262, 363) and `lib/current_user.rb` (around line 88) to treat an appeal-mode user as current on appeal surfaces only (D7). Depends on T057.
- [ ] T062 [US2] Add the appeal-mode `before_action` in `app/controllers/application_controller.rb`: HTML redirects to `/appeals`, JSON returns 403, allowlist per T054 (D7; FR-023). Depends on T057, T061.
- [ ] T063 [US2] Update `app/serializers/current_user_serializer.rb` with `appeal_mode` (boolean), included only when the user is suspended (`include_appeal_mode?`). Depends on T057.
- [ ] T064 [US2] Update the CurrentUser `Fields` interface and its type test in the same change as T063. Locate the model with `grep -rn "CurrentUser" frontend/discourse/app/models`. Follow the "Model types follow the server" section of `.skills/discourse-writing-typescript`.
- [ ] T065 [US2] Create `frontend/discourse/app/services/dsa-appeal-mode.js` and swap the header, sidebar and navigation for the appeals layout in the application template when `currentUser.appeal_mode` is true (FR-023; D15). Depends on T063, T064.

**Checkpoint**: A suspended member with an appealable decision can sign in and is held to the appeal surfaces. US2 is testable on its own.

---

## Phase 5: User Story 3 - Reviewer decides a case and the outcome applies itself (Priority: P1)

**Goal**: A reviewer on the routed team opens the case from **Review → Appeals**, chooses **Uphold**, **Overturn** or **Modify**, gives a reason, and the outcome is applied and reported to every party.

**Independent Test**: Hide a post, file an appeal against it, and have a reviewer on the routed team overturn it. Confirm the post is visible, the member has a notification, and the case shows "Outcome applied".

### Tests for User Story 3

- [ ] T066 [P] [US3] Spec in `spec/models/reviewable_appeal_spec.rb`: `actions_for` offers uphold, overturn and modify to routed reviewers and admins. The decision-maker is offered no decision actions (FR-028). `dsa_statement_attributes` returns nil.
- [ ] T067 [P] [US3] Spec additions in `spec/models/reviewable_spec.rb` for the `viewable_by` appeals clause: appeals-team members see `appeals_team` cases, category team members see `category_team` cases (FR-026, FR-027).
- [ ] T068 [P] [US3] Spec in `spec/services/dsa_appeals/route_case_spec.rb`: category routing when `enable_category_group_moderation` is on and the category has moderation groups (`routed_category_id` set). Otherwise the appeals group. The conflicted moderator is excluded. With no available member, the case is unassigned and admins are notified (FR-027, FR-028; edge case).
- [ ] T069 [P] [US3] Spec in `spec/services/dsa_appeals/decide_appeal_spec.rb`: uphold, overturn and modify. Reason is required and sent (FR-029). Decision-maker refused server-side with 403 (FR-028). Decided case cannot be decided again (FR-005, FR-038). Modify requires `modified_end_at` after now and before the current restriction end (FR-030; `dsa_appeal_cases.modified_end_at`). Staff log entry `appeal_decided` records reason length only.
- [ ] T070 [P] [US3] Spec in `spec/services/dsa_appeals/apply_outcome_spec.rb` covering the FR-030 table: hidden overturn; removed recover; removed modify (recover then hide again); silenced unsilence and modify; suspended unsuspend and modify; account deleted records only; no action returns the content to the queue. Idempotent on repeat. Restriction already ended records only. Regression: a modified suspension is not lifted early by the expiry job (O3).
- [ ] T071 [P] [US3] Spec in `spec/jobs/regular/dsa_appeal_outcome_apply_spec.rb`: retries every 5 minutes until `apply_first_attempt_at + 24h`. Then sets `apply_failed_at`, notifies admins and records `apply_failed` (FR-032, SC-008; `dsa_appeal_cases.apply_first_attempt_at`, `.apply_failed_at`).
- [ ] T072 [P] [US3] Spec in `spec/services/dsa_appeals/reassign_case_spec.rb`: reviewers on the routed team, admins and appeals-group members can reassign. Writes `appeal_reassigned` to the staff log and a `reassigned` event (FR-037, FR-046).
- [ ] T073 [P] [US3] Request spec additions in `spec/requests/reviewables_controller_spec.rb`: `type=ReviewableAppeal` filters by status, decision type and age (FR-026).
- [ ] T074 [P] [US3] Spec in `spec/services/dsa_appeals/party_notification_spec.rb` (or within `spec/mailers/dsa_appeal_mailer_spec.rb`): account parties get a notification, non-account parties get an email, and team signatures are used for category teams (FR-033).
- [ ] T075 [P] [US3] QUnit tests `frontend/discourse/tests/integration/components/reviewable-appeal-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeal-timeline-test.gjs`. The decision-maker view shows no decision buttons.

### Implementation for User Story 3

- [ ] T076 [US3] Implement `ReviewableAppeal#actions_for` in `app/models/reviewable_appeal.rb`: uphold, overturn and modify, hidden from the decision-maker, with the server-side check in the service (D4; FR-028). Depends on T026.
- [ ] T077 [US3] Add the `ReviewableAppeal` clause to `Reviewable.viewable_by` in `app/models/reviewable.rb`: appeals-team members for `appeals_team` cases, category moderation group members for `category_team` cases. Existing clauses untouched (D3). Depends on T004, T026.
- [ ] T078 [US3] Update `app/controllers/reviewables_controller.rb` to filter `ReviewableAppeal` by status, decision type and age (FR-026).
- [ ] T079 [US3] Create `DsaAppeals::DecideAppeal` in `app/services/dsa_appeals/decide_appeal.rb` (`Service::Base`). Checks: not the decision-maker (`performed_by_id`), not already decided (`dsa_appeal_cases.outcome`). In one transaction sets `outcome`, `outcome_reason`, `modified_end_at` (modify only), `decided_by_id`, `decided_at`. Writes a `decided` event and the `appeal_decided` staff log entry (`StaffActionLogger`, reason length only). Enqueues apply. Notifies parties (FR-029, FR-033). Depends on T020, T076.
- [ ] T080 [US3] Create `DsaAppeals::ApplyOutcome` in `app/services/dsa_appeals/apply_outcome.rb`, one step per decision type from the FR-030 table. Uses `UserSuspender.unsuspend` (`app/services/user_suspender.rb`), `UserSilencer.unsilence` (`app/services/user_silencer.rb`), an end-date update for Modify, `PostDestroyer` recover (`lib/post_destroyer.rb`) and post hide and unhide. Each step checks the current state first (idempotent). Restriction ended or account deleted records the outcome only. Sets `outcome_applied_at` and writes `appeal_outcome_applied`. Depends on T079.
- [ ] T081 [US3] Add category routing to `DsaAppeals::RouteCase` (T038): when `SiteSetting.enable_category_group_moderation` is on and the decision's category has moderation groups, route to `category_team` and set `routed_category_id`. Otherwise `appeals_team` (FR-027). Depends on T038.
- [ ] T082 [US3] Create `Jobs::DsaAppealOutcomeApply` in `app/jobs/regular/dsa_appeal_outcome_apply.rb`. Calls `ApplyOutcome`. On failure, `Jobs.enqueue_in` every 5 minutes until `apply_first_attempt_at + 24h`. Then sets `apply_failed_at`, notifies admins and records `apply_failed`. On success records `applied` (FR-032, SC-008). Depends on T080.
- [ ] T083 [US3] Update `app/jobs/regular/user_suspension_expired.rb` so it does not lift a suspension changed by a Modify. It checks the current `suspended_till` before acting (or the modify cancels the scheduled job). Depends on T003, T080.
- [ ] T084 [US3] Create `DsaAppeals::ReassignCase` in `app/services/dsa_appeals/reassign_case.rb` with the permission rules from FR-037. Updates `assigned_to_id`, writes a `reassigned` event and the `appeal_reassigned` staff log entry (previous and new assignee ids). Depends on T020.
- [ ] T085 [US3] Create `app/mailers/dsa_appeal_mailer.rb` and its views under `app/views/dsa_appeal_mailer/`. Party emails for non-account parties, signed "The <site> moderation team" or "<Category> moderation team" for category teams (FR-033; contracts/settings-and-audit.md). Account parties get a notification of type `custom`. Depends on T079.
- [ ] T086 [US3] Serializer variant for reviewers in `app/serializers/dsa_appeal_case_serializer.rb` and new `app/serializers/reviewable_appeal_serializer.rb`: adds the timeline (`dsa_appeal_events`), decision-maker, decided-by and reviewer identities (FR-036; contracts/http-api.md). Depends on T040.
- [ ] T087 [US3] Add decide and reassign endpoints: decisions use the existing `PUT /review/:reviewable_id/perform/:action_id`; reassignment is `POST /review/:reviewable_id/appeal-assignment` (204) (contracts/http-api.md). Depends on T079, T084.
- [ ] T088 [US3] Frontend: `frontend/discourse/app/components/reviewable/appeal.gjs` as the queue item, registered in the reviewable component mapping. Add the **Appeals** tab with the status, decision type and age filters in `frontend/discourse/app/components/reviewable/nav.gjs`. Depends on T078.
- [ ] T089 [US3] Frontend: `frontend/discourse/app/components/reviewable/appeal-timeline.gjs` showing the timeline with identities (FR-036). Depends on T086.
- [ ] T090 [US3] Frontend: decision actions on the reviewer case page (Uphold, Overturn, Modify), a reason FormKit form, and an end-date field for Modify. Hidden from the decision-maker. Built from `d-button` and FormKit. Depends on T079, T088.

**Checkpoint**: A reviewer can decide a case, the outcome is applied with retries, and parties are told. US3 is testable on its own.

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: A person who reported content through the notice form, with or without an account, gets a "no action" outcome email with an **Open your case** link. They verify their email with a 6-digit code, file an appeal, and their browser keeps access for 30 days.

**Independent Test**: Submit a notice without signing in, close it with **No action**, follow the link in the outcome email, verify the email with the code, and file an appeal.

**Depends on**: T001 (O1). Do not start T102 or T103 until O1 is recorded.

### Tests for User Story 4

- [ ] T091 [P] [US4] Spec additions in `spec/models/reviewable_flagged_post_spec.rb`: closing a notice with **No action** records a decision of type "no action" that links the reported post and `dsa_notice_id` (FR-002).
- [ ] T092 [P] [US4] Spec additions in `spec/models/dsa/notice_verification_spec.rb`: `purpose` and `case_reference` are stored with the code, and `consume` returns them. Notice flows pass neither and behave as before (D6).
- [ ] T093 [P] [US4] Spec in `spec/services/dsa_appeals/request_access_code_spec.rb`: a code is sent only for an email that is a party (open). The response is identical either way (202, same body). Rate limits reuse `lib/dsa/notice_rate_limiter.rb` (FR-009, FR-014).
- [ ] T094 [P] [US4] Spec in `spec/services/dsa_appeals/verify_access_code_spec.rb`: correct code creates a grant with `expires_at` 30 days out. Only the token digest is stored (`dsa_appeal_access_grants.token_digest`). Wrong code refused (FR-010).
- [ ] T095 [P] [US4] Spec in `spec/jobs/scheduled/dsa_appeal_access_grant_cleanup_spec.rb`: expired grants are deleted (FR-010; `dsa_appeal_access_grants.expires_at`).
- [ ] T096 [P] [US4] Request spec in `spec/requests/dsa_appeals/access_controller_spec.rb`: `request-code` returns 202 with the same body for party and non-party. `verify-code` returns 200 and sets the cookie `HttpOnly`, `Secure`, `SameSite=Lax`, scoped to the appeal path. After 30 days the visitor must verify again.
- [ ] T097 [P] [US4] Spec in `spec/mailers/dsa_appeal_mailer_spec.rb`: the no-action outcome email contains the reference and an **Open your case** link (FR-002).
- [ ] T098 [P] [US4] QUnit test `frontend/discourse/tests/integration/components/dsa-appeal-access-code-test.gjs`.

### Implementation for User Story 4

- [ ] T099 [US4] Update `lib/dsa/appeal_instructions.rb` and the "no action" path in `app/models/reviewable_flagged_post.rb` (`dsa_statement_attributes` for notice closure) so a "no action" decision is recorded with the reported post and `dsa_notice_id` per O1 (FR-002; D1). Depends on T001.
- [ ] T100 [US4] Create the no-action outcome email in `app/mailers/dsa_appeal_mailer.rb` and its template, with the reference and **Open your case** link. Depends on T085, T099.
- [ ] T101 [US4] Extend `app/models/dsa/notice_verification.rb` with optional `purpose` and `case_reference` keys in `create` and `consume`. Notice flows pass neither key (D6). Depends on none.
- [ ] T102 [US4] Update `app/jobs/regular/dsa_notice_verification.rb` only if needed so the code email for appeals uses `DsaNoticeMailer.verification` unchanged (D6). Depends on T101.
- [ ] T103 [US4] Create `DsaAppeals::RequestAccessCode` in `app/services/dsa_appeals/request_access_code.rb` (`Service::Base`). Sends the 6-digit code only to a party's email (open) or to any email (join). Always returns the same 202 body (FR-009, FR-014). Uses `lib/dsa/notice_rate_limiter.rb`. Depends on T101, T102.
- [ ] T104 [US4] Create `DsaAppeals::VerifyAccessCode` in `app/services/dsa_appeals/verify_access_code.rb`. Consumes the code, creates a `DsaAppealAccessGrant` with a random token, stores only the SHA-256 digest, sets `expires_at = verified_at + 30 days` (FR-010; `dsa_appeal_access_grants.expires_at`), and sets the cookie per T096. Depends on T025, T101.
- [ ] T105 [US4] Create `app/controllers/dsa_appeals/access_controller.rb`: `POST /appeals/access/request-code` (202) and `POST /appeals/access/verify-code` (200). Depends on T027, T103, T104.
- [ ] T106 [US4] Accept the grant cookie as a party identity in `DsaAppealsController` and the case lookup. Only unexpired grants count (FR-010, FR-014). Depends on T041, T104.
- [ ] T107 [US4] Create `app/jobs/scheduled/dsa_appeal_access_grant_cleanup.rb`, a daily job that deletes expired grants (D6; `dsa_appeal_access_grants.expires_at`). Depends on T025.
- [ ] T108 [US4] Frontend: `frontend/discourse/app/components/dsa-appeals/access-code-form.gjs` as FormKit (reference, email, code). Shown on `/appeals/cases/:reference` when there is no grant. Depends on T105.
- [ ] T109 [US4] Overturn of a "no action" case returns the reported content to the review queue with the appeal attached (FR-030 table). Added to `DsaAppeals::ApplyOutcome` (T080). Depends on T080, T099.

**Checkpoint**: Notice submitters can open a case, verify, appeal, and return within 30 days.

---

## Phase 7: User Story 5 - Representative joins a case for a party (Priority: P2)

**Goal**: A representative given a case reference verifies their own email, joins the case, and posts in the same thread as the party.

**Independent Test**: Create a case for a suspended member. From a second account with no link to the member, enter the reference on **Appeals**, verify the email, join, and post. Confirm the member sees the post in the same thread.

### Tests for User Story 5

- [ ] T110 [P] [US5] Spec in `spec/services/dsa_appeals/join_case_spec.rb`: an unverified email is refused (422). A verified email matching no notice joins as `representative`. A verified email matching a notice joins as `notice_submitter`. Several submitters each become a party (FR-007, FR-011; `dsa_appeal_parties.role`).
- [ ] T111 [P] [US5] Spec in `spec/services/dsa_appeals/post_message_spec.rb`: party messages are sanitised. Reviewer messages show the team name, not the reviewer's name (FR-034). Posting after a decision is refused (FR-038). `dsa_appeal_messages.raw` is 1 to 20,000 characters.
- [ ] T112 [P] [US5] Spec in `spec/jobs/regular/dsa_appeal_member_email_spec.rb`: email to non-account parties about new replies is sent at most once per hour per case (FR-050).
- [ ] T113 [P] [US5] Request spec additions in `spec/requests/dsa_appeals_controller_spec.rb`: join returns 201, an invalid join returns 422, and the response for a missing reference matches the 404 for an unknown one. Messages return 201. The member sees the representative's post in the thread (User Story 5, scenario 4).
- [ ] T114 [P] [US5] QUnit test `frontend/discourse/tests/integration/components/dsa-appeal-thread-test.gjs`: role labels render, and user text is escaped.

### Implementation for User Story 5

- [ ] T115 [US5] Create `DsaAppeals::JoinCase` in `app/services/dsa_appeals/join_case.rb` (`Service::Base`). Requires a verified access grant. Creates a `DsaAppealParty` with role `notice_submitter` when the email matches a notice on the case (`dsa_notice_id`), otherwise `representative`, with `role_label_key`. Writes a `party_joined` event (FR-011). Depends on T104, T020, T021.
- [ ] T116 [US5] Create `DsaAppeals::PostMessage` in `app/services/dsa_appeals/post_message.rb` (`Service::Base`). Cooks `raw` with `PrettyText`, sets `team_name` for reviewer messages, refuses when the case is decided (FR-012, FR-034, FR-038). Depends on T022.
- [ ] T117 [US5] Create `Jobs::DsaAppealMemberEmail` in `app/jobs/regular/dsa_appeal_member_email.rb`. For non-account parties, sends one email per case per hour with a link to the case (FR-050). Depends on T085.
- [ ] T118 [US5] Add `POST /appeals/cases/:reference/join` (201) and `POST /appeals/cases/:reference/messages` (201) to the controllers (contracts/http-api.md). Depends on T115, T116.
- [ ] T119 [US5] Update `app/serializers/dsa_appeal_case_serializer.rb` so the thread shows role labels only to parties, with no identities (FR-034, FR-035). Depends on T040.
- [ ] T120 [US5] Frontend: `frontend/discourse/app/routes/appeals/join.js` and `frontend/discourse/app/components/dsa-appeals/join-form.gjs` (FormKit). Depends on T118.
- [ ] T121 [US5] Frontend: extend `thread.gjs` (T046) with a reply form that posts to `/appeals/cases/:reference/messages`. Depends on T118.

**Checkpoint**: Representatives can join and post, and the thread is shared.

---

## Phase 8: User Story 6 - Forum links become evidence cards (Priority: P2)

**Goal**: Evidence can be uploaded files, links to other websites, or links to forum posts. A forum link the party can see is shown as a card, and the card keeps its captured text.

**Independent Test**: File an appeal with a forum link and an external link. Confirm the forum post is a card with its text, the external link has a preview, and the card still shows the text after the post is hidden.

### Tests for User Story 6

- [ ] T122 [P] [US6] Spec in `spec/services/dsa_appeals/add_evidence_spec.rb`: the 11th item is refused with a limit of 10 message. Positions are ordered (FR-016; `dsa_appeal_evidence_items.position`). Upload and link kinds are validated (`dsa_appeal_evidence_items.kind`).
- [ ] T123 [P] [US6] Spec in `spec/services/dsa_appeals/build_evidence_card_spec.rb`: a visible post gives a card with author, date, category, text, post id and topic id. A post the party cannot see, or a missing or purged post, gives a plain link and captures no content (FR-017). The card does not change after the post is edited, hidden or deleted (FR-020; `dsa_appeal_evidence_items.card`).
- [ ] T124 [P] [US6] Spec in `spec/services/dsa_appeals/build_link_preview_spec.rb`: an external link stores an Oneboxer preview snapshot. No new outbound request is made outside `FinalDestination` (FR-018; CLAUDE.md SSRF).
- [ ] T125 [P] [US6] Request spec additions in `spec/requests/dsa_appeals_controller_spec.rb`: evidence on filing and on a reply follows the same limit (FR-016). Cards are identical for party and reviewer (FR-019).
- [ ] T126 [P] [US6] QUnit tests `frontend/discourse/tests/integration/components/dsa-appeal-evidence-card-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeal-evidence-form-test.gjs`.

### Implementation for User Story 6

- [ ] T127 [US6] Create `DsaAppeals::AddEvidence` in `app/services/dsa_appeals/add_evidence.rb` (`Service::Base`). Within a transaction it checks the count is at most 10 per case and assigns `position`. Uploads use existing upload limits. Writes an `evidence_added` event (FR-016; data-model.md `dsa_appeal_evidence_items.position`). Depends on T023.
- [ ] T128 [US6] Create `DsaAppeals::BuildEvidenceCard` in `app/services/dsa_appeals/build_evidence_card.rb`. Resolves the forum URL with the helper confirmed in T005 (O5). Checks `guardian.can_see_post?` for the party (FR-017). Captures author, `created_at`, category, cooked text, post id and topic id. Write-once (FR-020). Depends on T005.
- [ ] T129 [US6] Create `DsaAppeals::BuildLinkPreview` in `app/services/dsa_appeals/build_link_preview.rb`. Stores the Oneboxer snapshot in `dsa_appeal_evidence_items.preview` at filing (FR-018). Depends on T023.
- [ ] T130 [US6] Accept `evidence[]` in `DsaAppeals::FileAppeal` (T039) and in `DsaAppeals::PostMessage` (T116), routed through `AddEvidence`, `BuildEvidenceCard` and `BuildLinkPreview` (FR-016). Depends on T127, T128, T129, T039, T116.
- [ ] T131 [US6] Update `app/serializers/dsa_appeal_case_serializer.rb` to return evidence items to parties and reviewers using the same card data (FR-019). Depends on T040.
- [ ] T132 [US6] Frontend: `frontend/discourse/app/components/dsa-appeals/evidence-card.gjs` and `frontend/discourse/app/components/dsa-appeals/evidence-form.gjs` (FormKit: upload, external link, forum link). Depends on T131.
- [ ] T133 [US6] Add the evidence form to `file-appeal-form.gjs` (T044) and to the thread reply form (T121). Depends on T132.

**Checkpoint**: Evidence works on filing and in replies, with the card rules.

---

## Phase 9: User Story 7 - Public appeals register and transparency export (Priority: P3)

**Goal**: Anyone can open the register without signing in. Admins can export it as CSV and view a dashboard.

**Independent Test**: With several decided cases, open the register while signed out, filter by year and by outcome, and export the CSV as an admin. Confirm no usernames or content appear.

### Tests for User Story 7

- [ ] T134 [P] [US7] Spec in `spec/lib/dsa/appeal_register_spec.rb`: one row per recorded decision with its reference. No usernames, content or party data. Filters by year and outcome. `days_to_decide` computed (FR-039, SC-009).
- [ ] T135 [P] [US7] Request spec in `spec/requests/dsa_appeals/register_controller_spec.rb`: anonymous 200, cacheable, filters work (FR-039).
- [ ] T136 [P] [US7] Request spec in `spec/requests/admin/dsa_appeals_controller_spec.rb`: CSV has the same fields as the register (FR-040). Dashboard shows filed count, percentage overturned, and median days grouped by decision type (FR-041; `percentile_cont(0.5)`).
- [ ] T137 [P] [US7] QUnit tests `frontend/discourse/tests/integration/components/dsa-appeal-register-table-test.gjs` and `frontend/discourse/tests/integration/components/dsa-appeal-dashboard-test.gjs`.

### Implementation for User Story 7

- [ ] T138 [US7] Migration in `db/migrate/` (concurrent) adding an index on `dsa_statement_of_records.created_at`. Use `.skills/discourse-migration`. Depends on T011.
- [ ] T139 [US7] Create `lib/dsa/appeal_register.rb`: a plain query object that left-joins decision records to `dsa_appeal_cases`. Columns: reference, decision date, decision type, community rule, appealed, outcome, days to decide. Filters: year and outcome. Used by the register, the CSV and the dashboard (D12). Depends on T019, T020.
- [ ] T140 [US7] Create `app/controllers/dsa_appeals/register_controller.rb`: `GET /appeals/register.json` (anonymous, cacheable, paged, filters). Depends on T027, T139.
- [ ] T141 [US7] Create `app/controllers/admin/dsa_appeals_controller.rb`: `GET /admin/dsa/appeals/dashboard.json` and `GET /admin/dsa/appeals/register.csv` (`text/csv`). Depends on T139.
- [ ] T142 [US7] Frontend: `frontend/discourse/app/routes/appeals/register.js` and `frontend/discourse/app/components/dsa-appeals/register-table.gjs` (`d-table`, year and outcome filters). Depends on T140.
- [ ] T143 [US7] Frontend: admin route `admin-dsa-appeals.js` under `admin.dsa.appeals`, plus `frontend/discourse/app/components/dsa-appeals/dashboard.gjs` and an export action. Follow `.skills/discourse-admin-ui` (DPageHeader, d-table). Depends on T141.

---

## Phase 10: User Story 8 - Party downloads the case file (Priority: P3)

**Goal**: Any party can download a case file containing the decision, the case history as parties may see it, and the thread, with no individual moderator, reviewer or reporter named.

**Independent Test**: As a party, open a decided case and download the case file. Confirm it contains the decision, thread and outcome, and no moderator, reviewer or reporter name.

### Tests for User Story 8

- [ ] T144 [P] [US8] Spec in `spec/services/dsa_appeals/build_case_file_spec.rb`: contains the decision details, the history (team names only) and the thread. Names no individual moderator, reviewer or reporter (FR-042, SC-004).
- [ ] T145 [P] [US8] Request spec additions in `spec/requests/dsa_appeals_controller_spec.rb`: a party gets 200 with an attachment. A non-party gets the same 404 as an unknown reference (FR-014).

### Implementation for User Story 8

- [ ] T146 [US8] Create `DsaAppeals::BuildCaseFile` in `app/services/dsa_appeals/build_case_file.rb` (`Service::Base`) and the view `app/views/dsa_appeals/case_file.html.erb`. Output is escaped (D13). Uses the party allowlist from T040. Depends on T040.
- [ ] T147 [US8] Add `GET /appeals/cases/:reference/file` in `app/controllers/dsa_appeals_controller.rb`, as an attachment for parties only (FR-042). Depends on T106, T146.
- [ ] T148 [US8] Frontend: download link on the case page. Depends on T147.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that cut across stories, and final checks.

- [ ] T149 Show dispute-settlement body links from `dsa_dispute_settlement_body_links` on the case page. The list is empty by default (FR-048). Depends on T006, T045.
- [ ] T150 Browser-language interface text on appeal pages: use the visitor's `Accept-Language` for anonymous visitors and the user's locale for signed-in users. Missing translations fall back to English. User text is never translated (FR-049; D14). Depends on T041.
- [ ] T151 Admin notice (FR-045): add a problem check in `app/services/admin_notices/` when `dsa_moderation_appeal_email` is set and `dsa_appeals_enabled` is off. Add a spec. Depends on T006.
- [ ] T152 Verify the appeal-mode allowlist: a suspended session loads My appeals with no console errors, and the bootstrap endpoints are included (plan Risks). Depends on T062, T065.
- [ ] T153 Accessibility and mobile checks for the appeal pages, including the appeals layout (plan Technical Context: mobile layout is required).
- [ ] T154 Confirm the party-facing surfaces never name a moderator, reviewer or reporter: spec sweep across serializers, emails, notifications and the case file (FR-035; SC-004).
- [ ] T155 Confirm the register has no usernames or content across the public and CSV outputs (FR-039, SC-009). Depends on T139.
- [ ] T156 Reconcile `specs/001-moderation-appeals/contracts/http-api.md` with FR-047. Open cases stay readable, messageable and decidable when appeals are off, while new filing, joining and access requests return 404. Update the gate wording in the contract and in `dsa_appeals_gate.rb` (T027) to match. Depends on T027.
- [ ] T157 Run the automated checks in `specs/001-moderation-appeals/quickstart.md` and fix failures: `bin/rspec` on the listed spec paths, `bin/qunit` on the listed test paths. Report any failing output.
- [ ] T158 Run `bin/lint --fix --recent` once implementation is complete and before handing off. Fix remaining lint findings.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. O1 must finish before US4 notice tasks.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: All depend on Foundational. P1 stories (US1 to US3) come first. P2 stories depend on US1's filing and on US3's decision path for the outcome they contest.
- **Polish (Phase 11)**: Depends on the stories it touches.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependency. This is the MVP.
- **US2 (P1)**: Starts after Foundational. Uses `Dsa::AppealMode` (T057), which needs the case model only.
- **US3 (P1)**: Starts after Foundational and needs US1's `FileAppeal` to have a case to decide. Test with a seeded case if US1 is not merged.
- **US4 (P2)**: Needs US1 (filing) and US3 (apply outcome, T109). Needs O1 (T001).
- **US5 (P2)**: Needs US4's access grant (T104) and US1's thread.
- **US6 (P2)**: Needs US1's `FileAppeal` and US5's `PostMessage`.
- **US7 (P3)**: Needs the decision data and cases from US1 and US3. Independent of the other user-facing flows.
- **US8 (P3)**: Needs the party allowlist (T040) and the access checks (T106).

### Within Each User Story

- Tests first where they are written as specs. They are not required to fail first.
- Models before services. Services before controllers. Controllers before frontend.
- Story complete before moving to the next priority.

### Parallel Opportunities

- Phase 1: T002 to T005 and T007 run in parallel (research only, different sections).
- Phase 2: T013 to T016 and T020 to T025 run in parallel (different files).
- Each story's spec files (`[P]` tests) can be written in parallel.
- US2 and US3 can proceed in parallel after Foundational, with US3's decide path using a seeded case.
- US7 and US8 can proceed in parallel once US1 and US3 are merged.

---

## Parallel Example: User Story 1

```text
# Specs (different files):
T030 spec/lib/dsa/appeal_instructions_spec.rb
T031 spec/models/dsa_statement_of_record_spec.rb
T032 spec/services/dsa_appeals/file_appeal_spec.rb
T033 spec/requests/dsa_appeals_controller_spec.rb
T034 frontend/discourse/tests/integration/components/dsa-appeal-my-appeals-test.gjs

# Components (different files, after T041):
T043 my-appeals-list.gjs
T044 file-appeal-form.gjs
T045 decision-panel.gjs
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 (Setup) and Phase 2 (Foundational), including the O1 result.
2. Phase 3 (US1). Stop and validate with Scenarios 1 and 2 in quickstart.md.
3. Do not ship a decision message with a link to a case that cannot be decided. Phase 5 (US3) is needed before the feature is turned on for any site.

### Incremental Delivery

1. Foundation, then US1 (filing), then US2 (suspended sign-in), then US3 (decisions). These three are the P1 set and make the feature complete for suspended members and for the review queue.
2. Then US4, US5 and US6 (P2) in that order: notice submitters, representatives, evidence.
3. Then US7 and US8 (P3): register, export and case file.
4. Polish last.

### Notes

- Appeals stay off by default (FR-043). Test with the setting on and off.
- Every state change is a POST, PUT or DELETE with CSRF, per CLAUDE.md.
- Commit only when asked. Run `bin/lint --fix` on changed files before handing off.
