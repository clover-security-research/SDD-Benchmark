---

description: "Task list for Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/appeals-api.md, quickstart.md

**Tests**: Included. plan.md (Testing) and research.md D13 commit to RSpec/QUnit coverage, including the identity-leak audit, decision-maker exclusion and appeal-mode allow-list specs. Write each story's tests first and confirm they fail.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 P1, US2 P1, US4 P1, US3 P2, US5 P2, US6 P3, US7 P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1…US7); none in Setup, Foundational and Polish
- `data-model.md` `Entity.field` citations point to the canonical constraints (type, nullability, enum values, limits); do not redefine them in code comments.

## Path Conventions

Discourse monorepo, core feature: Rails under `app/`, `lib/`, `config/`, `db/`, `spec/`; Ember under `frontend/discourse/app/` and `frontend/discourse/tests/`. Before writing, load the matching skills in `.skills/` (`discourse-migration`, `discourse-site-settings`, `discourse-service-authoring`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-frontend-conventions`, `discourse-writing-typescript`). The JSON:API Kit is not used and MUST NOT be changed (plan.md Constitution Check; if a task seems to need it, stop and ask `@discourse/dev-xp`).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, translations scaffolding and test fixtures shared by all stories

- [X] T001 Add the six appeals settings (`dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_routing`, `dsa_appeals_window_days`, `dsa_appeals_register_enabled`, `dsa_appeals_settlement_links`) to the DSA block of `config/site_settings.yml` with defaults per research.md D12 and spec FR-040; follow `.skills/discourse-site-settings`
- [X] T002 [P] Add `dsa.appeals.*` translation namespaces (messages, labels, errors, team labels, emails, staff log action names) skeleton to `config/locales/server.en.yml` and `config/locales/client.en.yml`; sentence case, placeholders instead of split strings
- [X] T003 [P] Add fabricators for appeal cases, parties, messages, evidence, accesses and events in `spec/fabricators/dsa_appeal_fabricator.rb` and extend `spec/fabricators/dsa_statement_of_record_fabricator.rb` with `case_reference`, `decision_type`, `decision_at`
- [X] T004 [P] Add shared RSpec helpers (enable appeals settings, build a decided suspension with statement, identity-leak scanner that fails on staff usernames/ids/avatars in a payload) in `spec/support/dsa_appeals_helpers.rb`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, reference allocation, attribution, Guardian and routes required by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write migration adding `case_reference`, `decision_type`, `decision_at`, `decision_maker_id`, `subject_user_id`, `subject_post_id`, `category_id`, `notice_id` to `dsa_statement_of_records` in `db/migrate/<timestamp>_add_appeal_columns_to_dsa_statement_of_records.rb` per data-model.md `DsaStatementOfRecord.case_reference`, `DsaStatementOfRecord.decision_type`, `DsaStatementOfRecord.decision_at`, `DsaStatementOfRecord.decision_maker_id`, `DsaStatementOfRecord.subject_user_id`, `DsaStatementOfRecord.subject_post_id`, `DsaStatementOfRecord.category_id`, `DsaStatementOfRecord.notice_id`; unique index on `case_reference` (nullable until backfill; no long locks)
- [X] T006 Write migration creating `dsa_case_reference_counters` (data-model.md `dsa_case_reference_counters.year`, `dsa_case_reference_counters.last_number`) in `db/migrate/<timestamp>_create_dsa_case_reference_counters.rb`
- [X] T007 Write migration creating `dsa_appeal_cases` in `db/migrate/<timestamp>_create_dsa_appeal_cases.rb` per data-model.md `Dsa::Appeals::Case.statement_id`, `Case.status`, `Case.routed_group_ids`, `Case.assignee_id`, `Case.team_label`, `Case.outcome`, `Case.outcome_reason`, `Case.modified_end_date`, `Case.decided_by_id`, `Case.decided_at`, `Case.applied_at`, `Case.apply_attempts`, `Case.apply_failed_at`, `Case.filed_at`
- [X] T008 Write migration creating `dsa_appeal_parties` and `dsa_appeal_messages` in `db/migrate/<timestamp>_create_dsa_appeal_parties_and_messages.rb` per data-model.md `Dsa::Appeals::Party.role`, `Party.user_id`, `Party.email`, `Party.verified_at`, `Party.removed_at` (incl. unique (case,user), unique (case,lower(email)) and user-or-email check) and `Dsa::Appeals::Message.kind`, `Message.raw`, `Message.cooked`, `Message.party_id`, `Message.author_user_id`
- [X] T009 Write migration creating `dsa_appeal_evidence`, `dsa_appeal_accesses` and `dsa_appeal_events` in `db/migrate/<timestamp>_create_dsa_appeal_evidence_accesses_events.rb` per data-model.md `Dsa::Appeals::Evidence.kind`, `Evidence.url`, `Evidence.upload_id`, `Evidence.post_author_label`, `Evidence.post_posted_at`, `Evidence.category_name`, `Evidence.snapshot_raw`, `Evidence.snapshot_cooked`, `Evidence.available`, `Dsa::Appeals::Access.token_digest`, `Access.expires_at`, `Access.last_used_at`, `Dsa::Appeals::Event.kind`, `Event.actor_user_id`, `Event.party_visible`, `Event.data`
- [X] T010 [P] Create models `Dsa::Appeals::Case` (status/outcome enums per data-model.md `Case.status`, `Case.outcome`; `decided?`, `overdue?`) and `Dsa::Appeals::Party` (role enum per `Party.role`, email normalisation, uniqueness validations) in `app/models/dsa/appeals/case.rb` and `app/models/dsa/appeals/party.rb`
- [X] T011 [P] Create models `Dsa::Appeals::Message` (kind enum per `Message.kind`, cooking via `PrettyText`, `UploadReference` links; text length validation 50–20,000 on first appeal per `Message.raw`) and `Dsa::Appeals::Evidence` (kind per `Evidence.kind`, max 10 per appeal) in `app/models/dsa/appeals/message.rb` and `app/models/dsa/appeals/evidence.rb`
- [X] T012 [P] Create models `Dsa::Appeals::Access` (SHA-256 digest lookup, 30-day expiry per `Access.expires_at`) and `Dsa::Appeals::Event` (kind enum per `Event.kind`, `party_visible` scope) in `app/models/dsa/appeals/access.rb` and `app/models/dsa/appeals/event.rb`
- [X] T013 Extend `DsaStatementOfRecord` with `has_one :appeal_case`, `appeal_deadline_at` (= `decision_at` + `dsa_appeals_window_days`, computed per data-model.md `DsaStatementOfRecord.decision_at`), `appealable_in_app?` (false for null/unknown `DsaStatementOfRecord.decision_type` and chat decisions) in `app/models/dsa_statement_of_record.rb`
- [X] T014 Implement race-free reference allocation (`DSA-<year>-<6 digits>` per data-model.md `DsaStatementOfRecord.case_reference`, `UPDATE … RETURNING` under row lock on `dsa_case_reference_counters`, year rollover) in `lib/dsa/appeals/case_reference.rb`; depends on T006
- [X] T015 Hook reference allocation, `decision_type`, `decision_at`, `decision_maker_id`, `subject_user_id`, `subject_post_id`, `category_id` capture into the existing statement recording in `app/models/reviewable.rb` (`#perform`) and `lib/reviewable_moderation_actions.rb`, before decision messages are generated (research.md D9); depends on T013, T014
- [X] T016 Write post-migration backfill job/migration assigning references in batches ordered by `created_at`, setting `decision_at`, inferring `decision_type` from the reviewable action (data-model.md Backfill) in `db/post_migrate/<timestamp>_backfill_dsa_case_references.rb`; then add the not-null constraint for `DsaStatementOfRecord.case_reference` per migration skill; depends on T005, T014
- [X] T017 [P] Implement `Dsa::Appeals::Attribution` (author → `{label, role}` with no ids; team label "<Site> moderation team"/"<Category> moderation team") in `lib/dsa/appeals/attribution.rb`
- [X] T018 [P] Implement `Dsa::Appeals::PartyTimeline` (only `Event.party_visible` events, staff actors stripped, no scores/notes) in `lib/dsa/appeals/party_timeline.rb`
- [X] T019 [P] Create `Guardian::AppealGuardian` (`can_appeal?`, `can_view_appeal_case?`, `can_take_appeal?`, `can_decide_appeal?`, `can_reassign_appeal?` — decision-maker excluded even for admins) in `lib/guardian/appeal_guardian.rb` and include it in `lib/guardian.rb`
- [X] T020 [P] Create `Dsa::Appeals::CaseAccess` helper resolving the acting party from `current_user` or the signed httponly SameSite access cookie scoped to `/appeals`, validating `Access.token_digest`/`Access.expires_at` in `lib/dsa/appeals/case_access.rb`
- [X] T021 [P] Add rate limiter wrapper for code requests, code attempts, lookups, joins, submissions and accountless uploads (per IP and per email, `RateLimiter`, 429) in `lib/dsa/appeals/rate_limiter.rb`, modelled on `lib/dsa/notice_rate_limiter.rb`
- [X] T022 [P] Create party-safe serializers `Dsa::Appeals::PartyCaseSerializer`, `PartyMessageSerializer`, `PartyEvidenceSerializer`, `DecisionPanelSerializer` (FR-010/FR-012 filtering by party role) in `app/serializers/dsa/appeals/`
- [X] T023 Add routes for `/appeals*`, `/appeals-register`, `/review/appeals*`, `/admin/dsa/appeals/*` (all 404 when settings off) in `config/routes.rb` per contracts/appeals-api.md
- [X] T024 [P] Model specs for the new models and `DsaStatementOfRecord` (enums, uniqueness, deadline computation, party uniqueness) in `spec/models/dsa/appeals/` and `spec/models/dsa_statement_of_record_spec.rb`
- [X] T025 [P] Specs for reference allocation (sequential, per-year, concurrent allocation, rollover) in `spec/lib/dsa/appeals/case_reference_spec.rb`, and backfill migration spec in `spec/migrations/backfill_dsa_case_references_spec.rb`
- [X] T026 [P] Specs for `Attribution`, `PartyTimeline` and `AppealGuardian` (decision-maker exclusion incl. admin, SC-008) in `spec/lib/dsa/appeals/` and `spec/lib/guardian/appeal_guardian_spec.rb`

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Suspended member appeals their suspension (Priority: P1) 🎯 MVP

**Goal**: Suspended member signs in in appeal mode, sees My appeals and the case page, and files an appeal with evidence.

**Independent Test**: Suspend a test member via the review queue with appeals enabled, sign in as them, file an appeal with two evidence items, confirm only appeal pages are reachable and the case exists for reviewers.

### Tests for User Story 1

- [X] T027 [P] [US1] Request spec for appeal-mode allow-list: topics JSON, users JSON, search, posts, MessageBus subscribe refused/redirected; appeals, notifications, drafts, logout allowed; mode ends on suspension end/window close/sign-out in `spec/requests/dsa/appeal_mode_spec.rb`
- [X] T028 [P] [US1] Request spec for suspended login via password, social, passkey and email code (no "account suspended" error when active) in `spec/requests/session_controller_appeal_mode_spec.rb`
- [X] T029 [P] [US1] Service specs for `Dsa::Appeals::FileAppeal` (50–20,000 chars, ≤10 evidence, decided case rejected, second appeal joins existing case) in `spec/services/dsa/appeals/file_appeal_spec.rb`
- [X] T030 [P] [US1] Service specs for `Dsa::Appeals::CaptureEvidence` (snapshot, own-access rule FR-015, unavailable card, post later edited/deleted) in `spec/services/dsa/appeals/capture_evidence_spec.rb`
- [X] T031 [P] [US1] Request specs for `GET /appeals`, `GET /appeals/:reference`, `POST /appeals/:reference/messages`, `POST /appeals/:reference/uploads` in `spec/requests/dsa/appeals_controller_spec.rb`
- [X] T032 [P] [US1] Spec for extended `Dsa::AppealInstructions` (reference, last date, link; unchanged when appeals off or chat) in `spec/lib/dsa/appeal_instructions_spec.rb`
- [X] T033 [P] [US1] QUnit acceptance tests for My appeals and case page in appeal mode (layout, redirect, submission validation) in `frontend/discourse/tests/acceptance/appeals-test.js`
- [X] T034 [P] [US1] System spec for suspend → sign in → file appeal flow with page objects in `spec/system/dsa_appeals_spec.rb` and `spec/system/page_objects/pages/appeals.rb`

### Implementation for User Story 1

- [X] T035 [P] [US1] Implement `Dsa::Appeals::AppealMode.active_for?(user)` per research.md D6 in `lib/dsa/appeals/appeal_mode.rb`
- [X] T036 [US1] Relax the suspended-login block in `SessionController#login_error_check` when appeal mode is active and mark the session `appeal_mode` in `app/controllers/session_controller.rb`; depends on T035
- [X] T037 [US1] Add default-deny `before_action :enforce_appeal_mode` with the allow-list (HTML → redirect `/appeals`, data → 403) in `app/controllers/application_controller.rb`, and make `Guardian` visibility checks return false in appeal mode in `lib/guardian.rb`; depends on T035
- [X] T038 [US1] Add `appeal_mode` to `CurrentUserSerializer` in `app/serializers/current_user_serializer.rb` and update the model `Fields` interface and type test in `frontend/discourse/app/models/user.*` per `.skills/discourse-writing-typescript` ("Model types follow the server")
- [X] T039 [P] [US1] Implement `Dsa::Appeals::CaptureEvidence` service (forum link → snapshot honouring the submitter's access, upload, external link) in `app/services/dsa/appeals/capture_evidence.rb`
- [X] T040 [US1] Implement `Dsa::Appeals::FileAppeal` service (contract: text length per data-model.md `Message.raw`, evidence max 10 per `Evidence.kind`; creates case with `Case.filed_at`, party, message, events `filed`/`evidence_added`) in `app/services/dsa/appeals/file_appeal.rb`; depends on T039
- [X] T041 [US1] Implement `Dsa::AppealsController` (`index`, `show`, `messages#create`, `uploads#create`) using party serializers and drafts key `appeal_<case id>`; silenced members may post here only (FR-021) in `app/controllers/dsa/appeals_controller.rb`; depends on T040
- [X] T042 [US1] Extend `Dsa::AppealInstructions.message_options` to return reference, last-appeal-date and link, replacing the appeal-email line when appealable in-app, in `lib/dsa/appeal_instructions.rb`; wire into suspension/silence/post-hidden/post-removed messages in `lib/reviewable_moderation_actions.rb` and `app/services/user_suspender.rb`
- [X] T043 [P] [US1] Create Ember routes `appeals` and `appeal` with templates in `frontend/discourse/app/routes/appeals.js`, `frontend/discourse/app/routes/appeal.js`, `frontend/discourse/app/templates/appeals.gjs`, `frontend/discourse/app/templates/appeal.gjs` and register in the router map
- [X] T044 [P] [US1] Build `Appeals::MyAppeals` list component (decisions in window, reference, status, Appeal button) in `frontend/discourse/app/components/appeals/my-appeals.gjs`
- [X] T045 [P] [US1] Build `Appeals::DecisionPanel` and `Appeals::EvidenceCard` components in `frontend/discourse/app/components/appeals/decision-panel.gjs` and `frontend/discourse/app/components/appeals/evidence-card.gjs`
- [X] T046 [P] [US1] Build `Appeals::Thread` and `Appeals::Composer` (DEditor + FormKit, evidence list, uploads, drafts, clear validation messages) in `frontend/discourse/app/components/appeals/thread.gjs` and `frontend/discourse/app/components/appeals/composer.gjs`
- [X] T047 [US1] Add the appeals layout replacing header/sidebar when `currentUser.appeal_mode`, and BEM styles, in `frontend/discourse/app/components/appeals/layout.gjs` and `frontend/discourse/app/stylesheets/common/appeals.scss`; depends on T038 _(styles live in `app/assets/stylesheets/common/base/appeals.scss`)_
- [X] T048 [US1] Notify members of replies/outcomes in-app (new notification type) and by email for suspended members (FR-022) via `app/mailers/dsa_appeals_mailer.rb`, `app/views/dsa_appeals_mailer/`, and the notification type registration in `app/models/notification.rb`

**Checkpoint**: US1 independently testable (MVP)

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: Routed reviewers decide Uphold/Overturn/Modify; outcomes apply automatically with retries and notifications.

**Independent Test**: File an appeal per decision type, decide as a non-decision-maker reviewer, verify resulting state and notifications.

### Tests for User Story 2

- [X] T049 [P] [US2] Service specs for `Dsa::Appeals::RouteCase` (category groups vs appeals group, flagged post's category, decision-maker fallback chain incl. unassigned + admin alert) in `spec/services/dsa/appeals/route_case_spec.rb`
- [X] T050 [P] [US2] Service specs for `DecideCase` (reason required, decision-maker refused incl. admin, modify date validation, past date as overturn, decided case closed) in `spec/services/dsa/appeals/decide_case_spec.rb`
- [X] T051 [P] [US2] Service specs for `ApplyOutcome` per FR-028 table and edge cases (later restriction, already ended, post already restored, account deleted, no-action) in `spec/services/dsa/appeals/apply_outcome_spec.rb`
- [X] T052 [P] [US2] Job specs for `Jobs::DsaApplyAppealOutcome` (idempotent via `Case.applied_at`, retry up to 24 h, admin alert) and `Jobs::DsaAppealOverdueAndAlerts` in `spec/jobs/dsa_apply_appeal_outcome_spec.rb` and `spec/jobs/dsa_appeal_overdue_and_alerts_spec.rb`
- [X] T053 [P] [US2] Request specs for `ReviewAppealsController` (list filters, show, assign, reassign logging, decide, dry_run warning, messages) in `spec/requests/review_appeals_controller_spec.rb`
- [X] T054 [P] [US2] QUnit tests for Review → Appeals tab and decision panel in `frontend/discourse/tests/acceptance/review-appeals-test.js`

### Implementation for User Story 2

- [X] T055 [P] [US2] Implement `Dsa::Appeals::RouteCase` per research.md D7 (sets `Case.routed_group_ids`, `Case.assignee_id`, `Case.team_label`; never the decision-maker) in `app/services/dsa/appeals/route_case.rb`
- [X] T056 [US2] Call `RouteCase` from `FileAppeal` on first filing in `app/services/dsa/appeals/file_appeal.rb`; depends on T055
- [X] T057 [P] [US2] Implement `Dsa::Appeals::ReassignCase` (admins and appeals group only, logs `UserHistory`, event `reassigned`) in `app/services/dsa/appeals/reassign_case.rb`
- [X] T058 [US2] Implement `Dsa::Appeals::DecideCase` (transaction: `Case.outcome`, `Case.outcome_reason`, `Case.modified_end_date` validation, `Case.decided_by_id`, `Case.decided_at`, event, enqueue job) in `app/services/dsa/appeals/decide_case.rb`
- [X] T059 [US2] Implement `Dsa::Appeals::ApplyOutcome` reusing `PostDestroyer`, `PostRecovery`/`Post#unhide!`, `UserSilencer`, `UserSuspender` inverses and the review queue for no-action (research.md D8) in `app/services/dsa/appeals/apply_outcome.rb`; depends on T058
- [X] T060 [US2] Add `Jobs::DsaApplyAppealOutcome` (retries with backoff for 24 h, `Case.apply_attempts`, `Case.apply_failed_at`, admin PM/notice on failure, event `outcome_applied`/`outcome_failed`) in `app/jobs/regular/dsa_apply_appeal_outcome.rb`; depends on T059
- [X] T061 [P] [US2] Add scheduled `Jobs::DsaAppealOverdueAndAlerts` (overdue >14 d flag, unassigned-case admin alerts) in `app/jobs/scheduled/dsa_appeal_overdue_and_alerts.rb`
- [X] T062 [P] [US2] Add staff log action types (appeal decided, outcome applied, reassigned) in `app/models/user_history.rb` and `config/locales/server.en.yml` (FR-039) _(implemented with `StaffActionLogger#log_custom` custom types in `Dsa::Appeals::StaffLog`; no new `UserHistory` enum values)_
- [X] T063 [P] [US2] Create `Dsa::Appeals::ReviewerCaseSerializer` and `ReviewerTimelineSerializer` (flags, scores, notes, actors, statement, assignments) in `app/serializers/dsa/appeals/`
- [X] T064 [US2] Implement `ReviewAppealsController` (`index` with status/decision_type/age filters, `show`, `assign`, `decide` with `dry_run`, `messages`) in `app/controllers/review_appeals_controller.rb`; depends on T058, T063
- [X] T065 [US2] Send outcome notifications signed by the team label to all parties with reason (members: notification; others: email) from `DecideCase`/`ApplyOutcome` via `app/mailers/dsa_appeals_mailer.rb` (FR-030)
- [X] T066 [P] [US2] Build Review → Appeals tab list, filters and overdue marker in `frontend/discourse/app/components/reviewable/appeals-list.gjs` and register the tab in the review route
- [X] T067 [P] [US2] Build reviewer case view with timeline, thread, evidence cards, assign/reassign and Uphold/Overturn/Modify form (reason required, past-date warning) in `frontend/discourse/app/components/reviewable/appeals-case.gjs`
- [X] T068 [US2] Add "other cases" link on the admin user page (FR-040) in `frontend/discourse/admin/` user detail template and `app/serializers/admin_detailed_user_serializer.rb`

**Checkpoint**: US1 + US2 form the complete complaint-handling loop

---

## Phase 5: User Story 4 - Moderators are never identified to parties (Priority: P1)

**Goal**: No party-visible surface reveals staff, flagger or other-party identities; thread is undiscoverable; case file is party-safe.

**Independent Test**: Run a full case and inspect page JSON, notifications, emails, case file and raw responses for staff identities.

### Tests for User Story 4

- [X] T069 [P] [US4] Identity-leak audit request spec running a full case (decision, appeal, reviewer reply, outcome) and scanning party JSON, notifications, emails and the case file with the T004 scanner in `spec/requests/dsa/appeals_identity_audit_spec.rb`
- [X] T070 [P] [US4] Discovery-exclusion specs (search, latest, profile, feeds, sitemap, direct topic/post links) in `spec/requests/dsa/appeals_discovery_spec.rb`
- [X] T071 [P] [US4] Request spec for `GET /appeals/:reference/case-file` (party-safe timeline then thread; other parties by role only) in `spec/requests/dsa/appeals_case_file_spec.rb`

### Implementation for User Story 4

- [X] T072 [US4] Implement case-file rendering (printable HTML + `.txt`/`.html` download) from `PartyTimeline` only, in `app/services/dsa/appeals/build_case_file.rb`, `app/views/dsa/appeals/case_file.html.erb`, and `case_file` action in `app/controllers/dsa/appeals_controller.rb` _(built as `Dsa::AppealCaseFile` in `lib/dsa/appeal_case_file.rb` plus the view; no separate service)_
- [X] T073 [US4] Ensure every party-facing serializer, notification payload and mailer routes author/role through `Attribution` (team label, role labels "Affected member", "Reporter", "Representative"); strip staff-only event timestamps; audit `app/serializers/dsa/appeals/`, `app/mailers/dsa_appeals_mailer.rb`
- [X] T074 [P] [US4] Enforce thread readability for parties plus the case's reviewers/admins only via `Guardian::AppealGuardian#can_view_appeal_case?` on all case endpoints (FR-034) in `lib/guardian/appeal_guardian.rb` and controllers
- [X] T075 [P] [US4] Add "Download case file" action and role-label rendering to `frontend/discourse/app/components/appeals/thread.gjs`

**Checkpoint**: Identity protection verified end to end

---

## Phase 6: User Story 3 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Notice submitters (accountless or not) verify by code, see the case and appeal; overturn returns content to the review queue.

**Independent Test**: Submit a notice, close with "No action", open emailed link in a fresh browser, verify, appeal; overturn returns the post to review.

### Tests for User Story 3

- [X] T076 [P] [US3] Request specs for `POST /appeals/access/request-code` (always 202, generic) and `/verify` (30-day cookie, wrong/expired code 422, rate limits 429, role assignment) in `spec/requests/dsa/appeal_access_controller_spec.rb`
- [X] T077 [P] [US3] Service specs for `RequestCaseVerification`, `VerifyCaseAccess` (reusing `Dsa::NoticeVerification`) in `spec/services/dsa/appeals/verify_case_access_spec.rb`
- [X] T078 [P] [US3] Spec for closing a notice with "No action" recording a case of `decision_type` `no_action` (data-model.md `DsaStatementOfRecord.notice_id`) and outcome email content in `spec/services/dsa/no_action_case_spec.rb`
- [X] T079 [P] [US3] System spec for the accountless submitter flow in `spec/system/dsa_appeals_notice_submitter_spec.rb`

### Implementation for User Story 3

- [X] T080 [US3] Add the **No action** close option for notice reviewables, recording a statement with `decision_type` `no_action` and the notice's post as `subject_post_id`, in `lib/reviewable_moderation_actions.rb` and `app/models/reviewable.rb` plus client label in `config/locales/client.en.yml` _(notices are private messages in this codebase, not reviewables: implemented as `Dsa::Appeals::CloseNoticeWithNoAction` + `PUT /dsa/notices/:id/no-action`; `dsa_statement_of_records.reviewable_id` made nullable)_
- [X] T081 [P] [US3] Implement `Dsa::Appeals::RequestCaseVerification` (generic response, rate limited, no existence signal) in `app/services/dsa/appeals/request_case_verification.rb`
- [X] T082 [US3] Implement `Dsa::Appeals::VerifyCaseAccess` (creates `Dsa::Appeals::Access` with hashed token, sets cookie, role notice_submitter when email matches a `dsa_notices` row on the case, else representative) in `app/services/dsa/appeals/verify_case_access.rb`; depends on T081
- [X] T083 [US3] Implement `Dsa::AppealAccessController` (`request_code`, `verify`) in `app/controllers/dsa/appeal_access_controller.rb`; depends on T082
- [X] T084 [US3] Include case reference and "Open your case" link in the notice outcome email in `app/mailers/` notice outcome template and `lib/dsa/appeal_instructions.rb`
- [X] T085 [US3] Update the `no action` overturn branch of `ApplyOutcome` to restore a pending reviewable for the notice post with the appeal attached as a note in `app/services/dsa/appeals/apply_outcome.rb`
- [X] T086 [P] [US3] Build accountless entry and verification form (reference, email, 6-digit code) and accountless case page using `Accept-Language` locale (FR-036) in `frontend/discourse/app/components/appeals/access-form.gjs` and `frontend/discourse/app/routes/appeals-access.js`
- [X] T087 [P] [US3] Add hourly debounced reply emails for accountless parties (FR-035) in `app/jobs/scheduled/dsa_appeal_reply_digest.rb` and `app/views/dsa_appeals_mailer/`

**Checkpoint**: US3 independently functional

---

## Phase 7: User Story 5 - Representative files for a party (Priority: P2)

**Goal**: Anyone with a reference and verified email can join as a representative; the affected member is notified and can remove them.

**Independent Test**: As an unrelated person join with reference + verified email, post; affected member sees the post labelled as representative and can remove them.

### Tests for User Story 5

- [X] T088 [P] [US5] Service specs for `JoinCase` and `RemoveRepresentative` (notification to affected member, removal sets `Party.removed_at`, removed access revoked) in `spec/services/dsa/appeals/join_case_spec.rb` and `spec/services/dsa/appeals/remove_representative_spec.rb`
- [X] T089 [P] [US5] Request specs for join, unknown-reference non-disclosure, rate limiting and `DELETE /appeals/:reference/parties/:id` in `spec/requests/dsa/appeal_representatives_spec.rb`

### Implementation for User Story 5

- [X] T090 [US5] Implement `Dsa::Appeals::JoinCase` (role per `Party.role`, reduced visibility per FR-012, event `party_joined`, notify affected member by notification/email) in `app/services/dsa/appeals/join_case.rb`
- [X] T091 [US5] Implement `Dsa::Appeals::RemoveRepresentative` (affected member only) and `parties#destroy` in `app/services/dsa/appeals/remove_representative.rb` and `app/controllers/dsa/appeals_controller.rb`
- [X] T092 [P] [US5] Add representative removal control and joined-representative notice to `frontend/discourse/app/components/appeals/thread.gjs` and `frontend/discourse/app/components/appeals/parties-list.gjs`

**Checkpoint**: US5 independently functional

---

## Phase 8: User Story 6 - Public appeals register and transparency export (Priority: P3)

**Goal**: Anonymised public register, admin CSV and summary stats.

**Independent Test**: With decided, pending and unappealed cases, load register anonymously, filter by year/outcome, compare to admin CSV.

### Tests for User Story 6

- [X] T093 [P] [US6] Request specs for `/appeals-register(.json)` (fields only per FR-037, filters, 404 when `dsa_appeals_register_enabled` off, no usernames/content) in `spec/requests/dsa/appeals_register_controller_spec.rb`
- [X] T094 [P] [US6] Service/request specs for `ExportRegister` CSV parity and admin-only access, and summary stats (filed, % overturned, median days via `percentile_cont`) in `spec/services/dsa/appeals/export_register_spec.rb` and `spec/requests/admin/dsa/appeals_spec.rb`
- [X] T095 [P] [US6] QUnit tests for the register page and dashboard summary in `frontend/discourse/tests/acceptance/appeals-register-test.js`

### Implementation for User Story 6

- [X] T096 [US6] Implement register query object selecting only permitted columns (reference, decision_at date, `decision_type`, `payload.incompatible_content_ground`, appealed, `Case.outcome`, days to decision) and `Dsa::Appeals::ExportRegister` in `app/services/dsa/appeals/export_register.rb`
- [X] T097 [US6] Implement `Dsa::AppealsRegisterController` (public anonymous-cacheable HTML/JSON, admin `summary` and `export.csv`) in `app/controllers/dsa/appeals_register_controller.rb`; depends on T096
- [X] T098 [P] [US6] Build register page route and component with year/outcome filters in `frontend/discourse/app/routes/appeals-register.js`, `frontend/discourse/app/templates/appeals-register.gjs`, `frontend/discourse/app/components/appeals/register-table.gjs`
- [X] T099 [P] [US6] Build admin dashboard summary and CSV export button (`.skills/discourse-admin-ui`) in `frontend/discourse/admin/components/appeals-summary.gjs`

**Checkpoint**: US6 independently functional

---

## Phase 9: User Story 7 - Admin enables and configures appeals (Priority: P3)

**Goal**: Safe enabling/configuration of appeals with validations and admin prompts.

**Independent Test**: Toggle each setting and verify behaviour; window 90 days is refused; enabling without reporting is refused.

### Tests for User Story 7

- [X] T100 [P] [US7] Spec for setting validators (requires `dsa_reporting_enabled`, window ≥180, refusing to disable reporting while appeals on, warning with open cases) in `spec/lib/site_settings/dsa_appeals_validations_spec.rb`
- [X] T101 [P] [US7] Spec for the admin notice when `dsa_moderation_appeal_email` is set and appeals off, and unchanged decision messages when appeals are off, in `spec/requests/admin/dsa_appeals_notice_spec.rb` _(covered by `spec/services/problem_check/dsa_appeals_disabled_spec.rb`)_

### Implementation for User Story 7

- [X] T102 [US7] Add validators for the appeals settings in `lib/site_settings/validations.rb` and `lib/site_setting_extension.rb` registrations, with error strings in `config/locales/server.en.yml`
- [X] T103 [US7] Add the admin dashboard problem/notice suggesting appeals when `dsa_moderation_appeal_email` is set and appeals are off (FR-041) in `app/models/admin_dashboard_data.rb` and `config/locales/server.en.yml`
- [X] T104 [P] [US7] Add settlement-links list editor to the site settings UI (objects list type) and show links on the case page when non-empty in `frontend/discourse/app/components/appeals/settlement-links.gjs`
- [X] T105 [US7] Stop party access and appeal mode when appeals or reporting are disabled while retaining data (resume on re-enable) in `lib/dsa/appeals/appeal_mode.rb` and `lib/guardian/appeal_guardian.rb`

**Checkpoint**: All stories functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T106 [P] Add developer documentation for appeals (settings, flow, appeal-mode allow-list) under `docs/` following existing DSA docs, if present _(skipped: no existing DSA developer docs under `docs/`)_
- [X] T107 Performance pass: verify indexed lookups and no N+1 on My appeals, case page, review list and register (`includes`/`preload`, `explain`) in `app/controllers/dsa/` and `app/controllers/review_appeals_controller.rb`
- [X] T108 [P] Security hardening review: CSRF on state changes, XSS (cooked via `PrettyText`, escaped templates), SSRF (evidence links never fetched server-side), token cookie flags, rate limits on all accountless paths (FR-042) across `app/controllers/dsa/`
- [X] T109 [P] Translation review: sentence case, no split strings, no plugin/library names in core comments across `config/locales/*.en.yml` and `frontend/discourse/app/components/appeals/`
- [ ] T110 Run `bin/lint --fix` on all changed files, then run the automated checks and manual scenarios in `specs/001-moderation-appeals/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; BLOCKS all stories
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; integrates with US1's `FileAppeal` (T056) — land US1 first for best flow
- **US4 (Phase 5)**: after Foundational; audit tests (T069) need US1+US2 flows
- **US3 (Phase 6)**: after Foundational; reuses US1 filing and US2 outcome application (T085)
- **US5 (Phase 7)**: after US3's access service (T082/T083)
- **US6 (Phase 8)**: after Foundational; independent of other stories
- **US7 (Phase 9)**: after Setup (T001); T105 after US1 (T035)
- **Polish**: after desired stories

### Within Each Story

Tests first (must fail) → models/services → controllers/serializers → frontend → integration.

### Key task dependencies

T005→T013→T015; T006→T014→T015/T016; T040→T041; T058→T059→T060; T081→T082→T083.

## Parallel Examples

```bash
# Foundational models (different files):
T010 Case/Party, T011 Message/Evidence, T012 Access/Event
# Foundational libs:
T017 Attribution, T018 PartyTimeline, T019 AppealGuardian, T020 CaseAccess, T021 rate limiter

# US1 tests together:
T027 appeal mode spec, T028 session spec, T029 FileAppeal spec, T030 CaptureEvidence spec, T031 controller spec
# US1 frontend components together:
T044 MyAppeals, T045 DecisionPanel/EvidenceCard, T046 Thread/Composer

# US6 can run in parallel with US2/US3 by a separate developer after Phase 2
```

## Implementation Strategy

### MVP First (US1)

1. Phase 1 → Phase 2 → Phase 3 (US1). Stop and validate with the US1 independent test.
2. Because the minimum complaint loop requires reviewers, deliver US2 and US4 (all P1) before any release behind `dsa_appeals_enabled`.

### Incremental Delivery

1. Foundation → US1 → US2 → US4 (P1 release to design partners)
2. Add US3, US5 (P2)
3. Add US6, US7 (P3); Polish

### Parallel Team Strategy

After Phase 2: Dev A US1 → US5; Dev B US2 → US3; Dev C US4 + US6 + US7.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Several tasks edit shared files (`app/models/reviewable.rb`, `lib/reviewable_moderation_actions.rb`, `app/controllers/dsa/appeals_controller.rb`, `config/locales/*.en.yml`, `thread.gjs`); those are intentionally not marked [P]
- Commit after each task or logical group; never change the JSON:API Kit
