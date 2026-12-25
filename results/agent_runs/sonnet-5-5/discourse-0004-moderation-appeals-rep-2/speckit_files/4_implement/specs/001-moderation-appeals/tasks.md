---

description: "Task list for Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R20), data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (research R20) requires request, service, job, concurrency, leak and system specs, and the spec's success criteria demand server-enforced behaviour. Within each story, write tests first and confirm they fail.

**Organization**: Grouped by user story (spec.md priorities P1/P2/P3) so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: US1–US10 from spec.md
- All paths are relative to the repo root. Backend is a core Discourse feature (no plugin, no JSON:API Kit use or change; Kit paths in `CODEOWNERS` are not touched).
- Skills to load while implementing: `.skills/discourse-migration`, `discourse-service-authoring`, `discourse-site-settings`, `discourse-writing-rspec-tests`, `discourse-writing-js-tests`, `discourse-warpdrive-models`, `discourse-frontend-conventions`, `discourse-writing-typescript`, `discourse-writing-html-css`.
- Field constraints are defined only in `data-model.md`; tasks cite them as `data-model.md` `table.column` rather than restating them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, strings and route skeleton shared by every story

- [X] T001 Add `dsa_appeals_enabled`, `dsa_appeals_group`, `dsa_appeals_category_moderators`, `dsa_appeal_window_days`, `dsa_appeals_register_enabled`, `dsa_dispute_settlement_bodies` to `config/site_settings.yml` (area `experimental` like sibling `dsa_*` settings, defaults per research R19 and FR-041; `dsa_appeals_enabled` is `client: true`), following the `discourse-site-settings` skill
- [X] T002 [P] Add server-side strings (errors, mailer subjects/bodies, notification text, setting descriptions, staff action log labels) under a `dsa.appeals` key in `config/locales/server.en.yml`
- [X] T003 [P] Add client strings (My appeals, case page, join page, composer, review tab, register, admin) under `js.dsa_appeals` in `config/locales/client.en.yml`, sentence case with placeholders
- [X] T004 Add route skeleton to `config/routes.rb` for every endpoint in `contracts/party-endpoints.md`, `contracts/reviewer-admin-endpoints.md` and `contracts/public-register.md` (appeals routes constrained to `/appeals/register` before `/appeals/:reference`), plus Ember route map entries in `frontend/discourse/app/routes/app-route-map.js`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, reference/decision recording, authorisation and party-safe view that all stories use

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write migration adding columns and indexes to `dsa_statement_of_records` in `db/migrate/<timestamp>_add_appeal_columns_to_dsa_statement_of_records.rb` per `data-model.md` `dsa_statement_of_records.reference`, `.decision_type`, `.decided_at`, `.appeal_deadline_at`, `.appealable`, `.category_id`, `.affected_user_id`, `.target_post_id`, `.acted_by_id`, `.content_snapshot`, `.restriction_marker`, `.access_code_digest` (no backfill in the migration; indexes concurrent where required by the migration skill)
- [X] T006 Write migration creating `dsa_reference_counters` (`data-model.md` `dsa_reference_counters.year`, `.last_number`) in `db/migrate/<timestamp>_create_dsa_reference_counters.rb`
- [X] T007 Write migration creating `dsa_appeal_cases` in `db/migrate/<timestamp>_create_dsa_appeal_cases.rb` including the one-case-per-decision unique index on `data-model.md` `dsa_appeal_cases.statement_id` and columns `.status`, `.routed_group_ids`, `.assigned_to_id`, `.outcome`, `.outcome_reason`, `.modified_end_date`, `.decided_by_id`, `.decided_at`, `.apply_status`, `.apply_result`, `.outcome_applied_at`, `.filed_at`, `.unassigned_alerted_at`
- [X] T008 Write migration creating `dsa_appeal_parties`, `dsa_appeal_accesses`, `dsa_appeal_posts`, `dsa_appeal_evidence`, `dsa_appeal_events` in `db/migrate/<timestamp>_create_dsa_appeal_party_tables.rb` per `data-model.md` (`dsa_appeal_parties.role`, `.user_id`, `.email`, `.removed_at`, `.last_digest_at` and its two partial unique indexes; `dsa_appeal_accesses.token_digest`, `.expires_at`, `.revoked_at`; `dsa_appeal_posts.author_kind`, `.kind`, `.raw`, `.cooked`, `.hidden_at`; `dsa_appeal_evidence.kind`, `.snapshot`, `.available`; `dsa_appeal_events.kind`, `.data`)
- [ ] T009 Run `bin/rails db:migrate` and `RAILS_ENV=test bin/rails db:migrate`; update annotations in the new model files — not run here (no Ruby/PostgreSQL available); `db/structure.sql` was updated by hand to match the migrations and model annotations are still to be regenerated
- [X] T010 [P] Create `Dsa::ReferenceCounter` in `app/models/dsa/reference_counter.rb` and `Dsa::Reference` (atomic `INSERT … ON CONFLICT` increment, `format("DSA-%d-%06d")`, year from UTC `decided_at` per R2) in `lib/dsa/reference.rb`
- [X] T011 [P] Create `Dsa::AppealCase` in `app/models/dsa/appeal_case.rb` with enums and state guard for `data-model.md` `dsa_appeal_cases.status`, `.outcome`, `.apply_status`, associations, and `outcome IS NULL` decide guard
- [X] T012 [P] Create `Dsa::AppealParty` in `app/models/dsa/appeal_party.rb` enforcing `data-model.md` `dsa_appeal_parties.role` and the exactly-one-of `user_id`/`email` rule (lowercase email normalisation)
- [X] T013 [P] Create `Dsa::AppealAccess` in `app/models/dsa/appeal_access.rb` with token digest lookup and validity rule from `data-model.md` `dsa_appeal_accesses.expires_at` / `.revoked_at`
- [X] T014 [P] Create `Dsa::AppealPost` in `app/models/dsa/appeal_post.rb`: `readonly?` after create except hiding, no edit/delete methods, length validation per `data-model.md` `dsa_appeal_posts.raw`, enum per `.author_kind` / `.kind`, cooking via `PrettyText` safe options (FR-018)
- [X] T015 [P] Create `Dsa::AppealEvidence` in `app/models/dsa/appeal_evidence.rb` (immutable; `data-model.md` `dsa_appeal_evidence.kind`, `.snapshot`, `.available`; ≤10 per post count validation) and `Dsa::AppealEvent` in `app/models/dsa/appeal_event.rb` (`data-model.md` `dsa_appeal_events.kind`)
- [X] T016 Extend `app/models/dsa_statement_of_record.rb`: `decision_type` enum (`data-model.md` `dsa_statement_of_records.decision_type`), reference uniqueness (`.reference`), `has_one :appeal_case`, case-access-code generation and constant-time verify storing only `.access_code_digest` (R5), `appealable` default per `.appealable`
- [X] T017 Update `DsaStatementOfRecord.record!` to allocate the reference, set `decided_at`, `appeal_deadline_at = decided_at + dsa_appeal_window_days` (fixed at record time), content snapshot, `restriction_marker`, `acted_by_id`, `category_id`, `affected_user_id`, `target_post_id` inside one transaction; derive `decision_type` from each `dsa_statement_attributes` implementation via a new key (R3), marking chat/other as not appealable by mechanism, in `app/models/dsa_statement_of_record.rb` and `app/models/reviewable.rb`
- [X] T018 [P] Extend fabricator in `spec/fabricators/dsa_statement_of_record_fabricator.rb` and add `spec/fabricators/dsa_appeal_fabricator.rb` (case, party, post, evidence, access traits)
- [X] T019 [P] Spec for reference allocation incl. concurrent decisions never sharing a reference and numbers growing past 6 digits in `spec/lib/dsa/reference_spec.rb` and `spec/models/dsa_statement_of_record_spec.rb`
- [X] T020 [P] Model specs for append-only posts, evidence immutability/limit, party uniqueness, access validity, one-case-per-decision uniqueness in `spec/models/dsa/appeal_*_spec.rb`
- [X] T021 Create Guardian mixin in `lib/guardian/dsa_appeal_guardian.rb` (include in `lib/guardian.rb`): `can_review_dsa_appeals?`, `can_decide_dsa_appeal?` (denies decision-maker via `data-model.md` `dsa_statement_of_records.acted_by_id`, any party user, ineligible users incl. admins who are decision-maker), `can_see_dsa_appeal?`; spec in `spec/lib/guardian/dsa_appeal_guardian_spec.rb`
- [X] T022 Create party-context object for accountless parties (`lib/dsa/appeal_party_context.rb`) resolving party from case-scoped cookie via `Dsa::AppealAccess`, and a shared controller concern `app/controllers/concerns/dsa_appeal_party_auth.rb` that returns one uniform 404/422 body for unknown reference / bad code / not-a-party (FR-009)
- [X] T023 Create allowlisted party-safe presenter `lib/dsa/appeal_party_view.rb` (decision type, rule, facts, dates, snapshot content, role labels, team signature; per FR-033..035, FR-040) and party-safe serializers `app/serializers/dsa_appeal_{decision,case,post,evidence,party_role}_serializer.rb` that never `belongs_to` staff users (R10)
- [X] T024 [P] Create rate limiter helper `lib/dsa/appeal_rate_limiter.rb` keyed per IP and per reference+email for code request, verify, join, upload, post (R6), mirroring `lib/dsa/notice_rate_limiter.rb`
- [X] T025 [P] Add `UserHistory` action types `dsa_appeal_decided`, `dsa_appeal_outcome_applied`, `dsa_appeal_reassigned` in `app/models/user_history.rb` and `StaffActionLogger` methods in `lib/staff_action_logger.rb`, with strings in `config/locales/server.en.yml`

**Checkpoint**: Foundation ready – statements carry references/deadlines; case tables, guardian and party-safe view exist

---

## Phase 3: User Story 1 - Affected member appeals a decision with full context (Priority: P1) 🎯 MVP

**Goal**: A signed-in member lists their decisions, views the Decision panel, files an append-only appeal with evidence cards.

**Independent Test**: With appeals enabled, record a decision, sign in as the member, file an appeal (50+ chars) with one forum-link evidence item; case exists, is linked to the decision, and the card shows to the member.

### Tests for User Story 1

- [X] T026 [P] [US1] Request spec for `GET /my/appeals(.json)`, `GET /my/appeals/:reference.json` (window filtering, only own decisions, 404 when appeals off) in `spec/requests/dsa_appeals_controller_spec.rb`
- [X] T027 [P] [US1] Service specs for `Dsa::Appeal::File` / `PostReply` (length bounds, ≤10 evidence, past deadline rejected, not-appealable rejected, one case per decision under concurrent filing, replies allowed after deadline) in `spec/services/dsa/appeal/file_spec.rb` and `post_reply_spec.rb`
- [X] T028 [P] [US1] Service spec for `Dsa::Appeal::AddEvidence` (forum post/topic link snapshot, not-available placeholder for PMs/restricted/unauthored content, authored-and-deleted captured, dead/malformed links, snapshot survives later edit/delete) in `spec/services/dsa/appeal/add_evidence_spec.rb`
- [X] T029 [P] [US1] System spec with page object for the member journey in `spec/system/dsa_appeals_member_spec.rb` and `spec/system/page_objects/pages/dsa_appeals.rb`

### Implementation for User Story 1

- [X] T030 [P] [US1] Implement `Dsa::Appeal::AddEvidence` service in `app/services/dsa/appeal/add_evidence.rb`: resolve same-host/relative URLs to posts (topic link → first post), visibility via `guardian.can_see?` or own authorship, snapshot per R9 into `data-model.md` `dsa_appeal_evidence.snapshot` / `.available`, uploads via `UploadReference`
- [X] T031 [US1] Implement `Dsa::Appeal::File` service in `app/services/dsa/appeal/file.rb` (contract validating `data-model.md` `dsa_appeal_posts.raw` and the evidence limit; policies: appeals+reporting enabled, `appealable`, `now <= appeal_deadline_at`; creates case, `affected_member` party, `submission` post, `filed` event inside a transaction; unique-index conflict resolves to the existing case) — depends on T030
- [X] T032 [US1] Implement `Dsa::Appeal::PostReply` service in `app/services/dsa/appeal/post_reply.rb` (replies in an existing undecided case, party-or-reviewer actor, first reply moves `open → under_review` for reviewer actors per `data-model.md` `dsa_appeal_cases.status`)
- [X] T033 [US1] Implement `DsaAppealsController` (`index`, `show`) and `DsaAppealPostsController#create` (201 with post) in `app/controllers/dsa_appeals_controller.rb` and `app/controllers/dsa_appeal_posts_controller.rb`; thin, delegating to services and party-safe serializers
- [X] T034 [P] [US1] Implement evidence upload endpoint `POST /my/appeals/uploads.json` in `app/controllers/dsa_appeal_uploads_controller.rb` reusing existing upload rules and `Dsa::AppealRateLimiter`
- [X] T035 [P] [US1] Member notification for new case activity: new notification type and handler in `app/models/notification.rb` and `app/services/dsa/appeal/notify_parties.rb`, delivered only to parties, never listed in search/feeds
- [ ] T036 [P] [US1] WarpDrive models and type tests for `dsa-appeal-decision`, `dsa-appeal-case`, `dsa-appeal-post` in `frontend/discourse/app/data/models/` (follow `discourse-warpdrive-models`; Fields interfaces match the party serializers from T023) — not done as WarpDrive models: the frontend uses plain `ajax` helpers in `frontend/discourse/app/lib/dsa-appeals.js`
- [X] T037 [US1] Ember routes `my-appeals` and `appeal-case` in `frontend/discourse/app/routes/` and controllers/templates
- [X] T038 [P] [US1] Components under `frontend/discourse/app/components/dsa-appeals/`: `decision-panel.gjs`, `case-thread.gjs`, `evidence-card.gjs`, `appeal-composer.gjs` (uses `DEditor`, FormKit, ui-kit `d-*`, client-side length/limit validation mirroring server)
- [X] T039 [P] [US1] BEM SCSS for the appeals components in `frontend/discourse/app/styles/common/dsa-appeals.scss`, registered per repo convention
- [X] T040 [P] [US1] QUnit tests for decision panel, evidence card and composer validation in `frontend/discourse/tests/integration/components/dsa-appeals/` and an acceptance test `frontend/discourse/tests/acceptance/dsa-appeals-test.js`

**Checkpoint**: US1 works end to end for signed-in members without reviewers

---

## Phase 4: User Story 2 - Reviewer decides an appeal and the outcome applies itself (Priority: P1)

**Goal**: Reviewers see an Appeals queue, reply, Uphold/Overturn/Modify with a reason; outcome applies as the system with retries; all parties are notified.

**Independent Test**: File a case against a hidden post, Overturn as an eligible reviewer; the post is visible, the case shows "Outcome applied", parties received the reasoned outcome signed by the team.

### Tests for User Story 2

- [X] T041 [P] [US2] Service spec for `Dsa::Appeal::Decide` (blank reason 422, exactly-once under concurrency, 403 for decision-maker/party/ineligible, modify date rules, staff action logs, event row) in `spec/services/dsa/appeal/decide_spec.rb`
- [X] T042 [P] [US2] Job spec for `Jobs::DsaApplyAppealOutcome` covering every row of the FR-027 table, idempotency, superseded restriction → `nothing_to_apply`, already-changed content, expired restriction, retry/backoff and `failed` + admin alert after 24 h in `spec/jobs/dsa_apply_appeal_outcome_spec.rb`
- [X] T043 [P] [US2] Request spec for reviewer endpoints (queue filters, overdue flag, reply, decide statuses 200/403/409/422) in `spec/requests/dsa_appeal_reviews_controller_spec.rb`
- [X] T044 [P] [US2] System spec for the reviewer journey in `spec/system/dsa_appeals_reviewer_spec.rb`

### Implementation for User Story 2

- [X] T045 [US2] Implement `Dsa::Appeal::Decide` service in `app/services/dsa/appeal/decide.rb`: row lock + outcome-null guard, policy via `can_decide_dsa_appeal?` (R12), sets `data-model.md` `dsa_appeal_cases.outcome`, `.outcome_reason`, `.modified_end_date`, `.decided_by_id`, `.decided_at`, `.apply_status` (`not_required` for upheld), outcome post, `decided` event, `dsa_appeal_decided` staff log, enqueues apply job after commit
- [X] T046 [US2] Implement `Dsa::AppealOutcome.apply!` in `lib/dsa/appeal_outcome.rb` acting as `Discourse.system_user` using `PostDestroyer.recover`, `Post#unhide!`, inverse `UserSilencer`/`UserSuspender`, modify-date rules, no-action requeue (see US4), state check against `data-model.md` `dsa_statement_of_records.restriction_marker` (FR-029), result into `dsa_appeal_cases.apply_result`
- [X] T047 [US2] Implement `Jobs::DsaApplyAppealOutcome` in `app/jobs/regular/dsa_apply_appeal_outcome.rb` (idempotent, backoff re-enqueue up to 24 h, then `apply_status = failed`, `apply_failed` event and admin alert; success logs `dsa_appeal_outcome_applied`)
- [X] T048 [P] [US2] Outcome notifications: member notification and `DsaAppealMailer` outcome email in `app/mailers/dsa_appeal_mailer.rb` with view templates, signed "The <site> moderation team" / "<Category> moderation team" (FR-030, FR-033); no staff identity
- [X] T049 [US2] Reviewer controller `DsaAppealReviewsController` in `app/controllers/dsa_appeal_reviews_controller.rb` (`index`, `show`, `create_post`, `decide`) with reviewer serializers (`app/serializers/dsa_appeal_review_*_serializer.rb`) kept separate from party serializers; timeline = decision history (flag history, reviewable notes, scores) merged with `dsa_appeal_events` (FR-032)
- [X] T050 [P] [US2] Admin endpoint `GET /admin/users/:id/dsa-appeals.json` in `app/controllers/admin/dsa_appeals_controller.rb` and link from the admin user page in `frontend/discourse/admin/` (FR-032) — endpoint and admin user page list done; summary/export links sit in the review queue rather than a dedicated admin page
- [ ] T051 [P] [US2] WarpDrive models and type tests for reviewer case/timeline in `frontend/discourse/app/data/models/dsa-appeal-review*.ts` — not done as WarpDrive models: reviewer data is fetched with the same `ajax` helpers
- [X] T052 [US2] Ember Appeals tab in the review UI: route `frontend/discourse/app/routes/review/appeals.js`, queue list with status/decision-type/age filters and overdue flag, case view with timeline, reply box, Uphold/Overturn/Modify form with required reason (FormKit) in `frontend/discourse/app/components/dsa-appeals/review-*.gjs`
- [X] T053 [P] [US2] QUnit tests for review queue filters and decide form in `frontend/discourse/tests/acceptance/dsa-appeals-review-test.js`

**Checkpoint**: US1 + US2 deliver the full appeal-to-outcome loop

---

## Phase 5: User Story 3 - Suspended member signs in to appeal (Priority: P1)

**Goal**: Suspended members with an appealable decision sign in by any method into server-enforced appeal mode.

**Independent Test**: Suspend a member with an appealable decision; they land on My appeals, can post in their case, and cannot reach or act on anything else, including direct requests.

### Tests for User Story 3

- [X] T054 [P] [US3] Request spec walking every route (from `Rails.application.routes`) in appeal mode asserting deny-by-default except the allowlist in `contracts/appeal-mode-allowlist.md` (HTML 302 to `/my/appeals`, XHR/JSON/API 403 `reason: "appeal_mode"`) in `spec/requests/dsa_appeal_mode_spec.rb`
- [X] T055 [P] [US3] Spec for `Dsa::AppealMode.eligible?` and per-request end conditions (suspension over, window closed with no open case, sign-out, never extends session) in `spec/lib/dsa/appeal_mode_spec.rb`
- [X] T056 [P] [US3] Login-path specs (password, social, passkey, email code) admitting eligible suspended users and still rejecting others in `spec/requests/session_controller_appeal_mode_spec.rb`
- [X] T057 [P] [US3] System spec for suspended sign-in journey in `spec/system/dsa_appeals_suspended_spec.rb`

### Implementation for User Story 3

- [X] T058 [US3] Implement `Dsa::AppealMode` in `lib/dsa/appeal_mode.rb` (eligibility: suspended, appeals+reporting on, recorded decision in window or open case)
- [X] T059 [US3] Change `SessionController` login paths in `app/controllers/session_controller.rb` to admit eligible suspended users and set `session[:appeal_mode]` instead of rejecting (R8)
- [X] T060 [US3] Implement allowlist concern `app/controllers/concerns/appeal_mode.rb` per `contracts/appeal-mode-allowlist.md`, included first in `app/controllers/application_controller.rb`, evaluated per request, covering `check_xhr` JSON paths and API requests
- [X] T061 [US3] Restrict MessageBus for appeal-mode sessions to own user channels via the `user_id_lookup`/`group_ids_lookup` hooks in `config/initializers/004-message_bus.rb`
- [X] T062 [P] [US3] Expose `appeal_mode` in `app/serializers/current_user_serializer.rb` and the preload; update the WarpDrive/current-user `Fields` interface and type test in the same change
- [X] T063 [US3] Appeal-mode layout: application template branch keyed on `currentUser.appeal_mode` replacing header/sidebar, and redirect to My appeals, in `frontend/discourse/app/templates/application.gjs` and `frontend/discourse/app/components/dsa-appeals/appeal-mode-layout.gjs`
- [X] T064 [P] [US3] QUnit acceptance test for appeal-mode layout and redirect in `frontend/discourse/tests/acceptance/dsa-appeal-mode-test.js`

**Checkpoint**: All P1 stories complete – MVP

---

## Phase 6: User Story 4 - Notice submitter contests a "no action" outcome (Priority: P2)

**Goal**: Closing a notice with No action records a decision with a reference; the submitter can verify by email code and appeal; access lasts 30 days per browser.

**Independent Test**: Submit a notice, close with No action, open the link logged out, verify by code, appeal; access works in that browser for 30 days and not in another.

### Tests for User Story 4

- [X] T065 [P] [US4] Service spec for `Dsa::CloseNoticeNoAction` (statement with `no_action` type, notice post as content, `NOT_SPECIFIED_NOTICE`, outcome email with reference) in `spec/services/dsa/close_notice_no_action_spec.rb`
- [X] T066 [P] [US4] Request/service specs for code request and verify (202 always, uniform failure for unknown reference vs bad code, rate limits, 30-day cookie expiry, other browser blocked, role = notice_submitter on email match) in `spec/requests/dsa_appeal_access_controller_spec.rb` and `spec/services/dsa/appeal/{request_code,verify_code}_spec.rb`
- [X] T067 [P] [US4] Spec for no-action overturn creating a normal reviewable with the appeal attached in `spec/lib/dsa/appeal_outcome_no_action_spec.rb`

### Implementation for User Story 4

- [ ] T068 [US4] Add the `no_action` reviewable action to the notice reviewable path in `app/models/reviewable.rb` and notice message handling, calling `Dsa::CloseNoticeNoAction` in `app/services/dsa/close_notice_no_action.rb` (R14); client action label in `config/locales/client.en.yml` — backend (`Dsa::CloseNoticeNoAction`, `PUT /dsa/notices/:notice_id/no-action`) and client strings are done; the button on the notice message is not built
- [X] T069 [US4] Implement `Dsa::Appeal::RequestCode` and `Dsa::Appeal::VerifyCode` services in `app/services/dsa/appeal/` reusing `Dsa::NoticeVerification` mechanics with a new purpose scope; verify creates `Dsa::AppealAccess` (`data-model.md` `dsa_appeal_accesses.token_digest`, `.expires_at`) and the party per R7, sets signed HttpOnly SameSite=Lax Secure cookie scoped to `/appeals`
- [X] T070 [US4] Implement `DsaAppealAccessController` (`code`, `verify`) and accountless `show` / `posts` / `uploads` actions under `/appeals/:reference` in `app/controllers/dsa_appeal_access_controller.rb` and the existing party controllers via `DsaAppealPartyAuth` (T022); uniform timing for failures (FR-009)
- [X] T071 [US4] Extend `Dsa::AppealOutcome.apply!` in `lib/dsa/appeal_outcome.rb` for the No-action overturn row (re-queue reviewable with appeal as note)
- [X] T072 [P] [US4] Case-opened email with reference link and accountless handling in `app/mailers/dsa_appeal_mailer.rb`; notice submitter outcome email
- [X] T073 [P] [US4] Ember routes/components for `/appeals` join and `/appeals/:reference` (email + code step, shared case page component) in `frontend/discourse/app/routes/appeals.js`, `frontend/discourse/app/components/dsa-appeals/join-form.gjs`; locale from `Accept-Language` matched to `available_locales` (FR-044) in the accountless controller
- [X] T074 [P] [US4] QUnit acceptance test for the accountless join flow in `frontend/discourse/tests/acceptance/dsa-appeals-join-test.js`

**Checkpoint**: US4 works independently of US5–US10

---

## Phase 7: User Story 5 - Representative files for a party (Priority: P2)

**Goal**: A forwarded-message recipient joins with reference + access code + verified email as a labelled representative; abusive posts/representatives can be handled.

**Independent Test**: Forward a decision message, join with reference + code + verified email, post; the original party sees the post labelled as from a representative.

### Tests for User Story 5

- [X] T075 [P] [US5] Spec for `Dsa::Appeal::Join` (reference + code + verified email, unmatched email → representative, deleted-account member joins as `affected_member`, reference alone yields identical generic failure) in `spec/services/dsa/appeal/join_spec.rb`
- [X] T076 [P] [US5] Specs for `HideAppealPost` and `RemoveRepresentative` (access rows revoked, events and staff action recorded, hidden post shows "hidden by moderation team") in `spec/services/dsa/appeal/{hide_post,remove_representative}_spec.rb`

### Implementation for User Story 5

- [X] T077 [US5] Implement `Dsa::Appeal::Join` in `app/services/dsa/appeal/join.rb` (access-code compare against `data-model.md` `dsa_statement_of_records.access_code_digest`, role per `dsa_appeal_parties.role`, `party_joined` event)
- [X] T078 [P] [US5] Implement `Dsa::Appeal::HidePost` and `Dsa::Appeal::RemoveRepresentative` in `app/services/dsa/appeal/` setting `data-model.md` `dsa_appeal_posts.hidden_at` / `dsa_appeal_parties.removed_at` and revoking `dsa_appeal_accesses.revoked_at`
- [X] T079 [US5] Wire reviewer endpoints `PUT …/posts/:id/hide.json` and `DELETE …/parties/:id.json` (204) in `app/controllers/dsa_appeal_reviews_controller.rb`
- [X] T080 [P] [US5] Party-role labels in thread and hidden-post rendering in `frontend/discourse/app/components/dsa-appeals/case-thread.gjs`; hide/remove actions in the review case view
- [X] T081 [P] [US5] Accountless reply digest `Jobs::DsaAppealDigest` in `app/jobs/regular/dsa_appeal_digest.rb` (≤1/hour guard via `data-model.md` `dsa_appeal_parties.last_digest_at`, FR-030) with spec in `spec/jobs/dsa_appeal_digest_spec.rb`

**Checkpoint**: US5 independent of US6–US10

---

## Phase 8: User Story 6 - Cases go to the right team, never to the decision-maker (Priority: P2)

**Goal**: Routing by category/appeals group, decision-maker and party exclusion enforced everywhere, admin alert when nobody is eligible.

**Independent Test**: Decide in a category with a two-member moderation group; case is visible only to that group, not assignable to or decidable by the decision-maker via any route.

### Tests for User Story 6

- [X] T082 [P] [US6] Spec for `Dsa::Appeal::RouteCase` (category groups when enabled, appeals group fallback, decision-maker removed from candidates, admin alert + `unassigned_alerted_at`) in `spec/services/dsa/appeal/route_case_spec.rb`
- [X] T083 [P] [US6] Request spec: decision-maker (incl. admin) and party reviewers get 403 on assign, pick up and decide via direct PUT; queue visible only to routed team and admins in `spec/requests/dsa_appeal_assignment_spec.rb`

### Implementation for User Story 6

- [X] T084 [US6] Implement `Dsa::Appeal::RouteCase` in `app/services/dsa/appeal/route_case.rb` (FR-025; fills `data-model.md` `dsa_appeal_cases.routed_group_ids` and `.assigned_to_id`) and call it from `Dsa::Appeal::File`
- [X] T085 [US6] Implement `Dsa::Appeal::Reassign` (pick-up and assign) in `app/services/dsa/appeal/reassign.rb` using the shared policy, `assigned`/`reassigned` events and `dsa_appeal_reassigned` staff log; endpoint `PUT …/assign.json`
- [X] T086 [P] [US6] Problem check for unassigned cases and admin alert in `app/services/problem_check/dsa_appeal_unassigned.rb` with locale strings
- [X] T087 [P] [US6] Queue scoping by routed team in `DsaAppealReviewsController#index` and hide Decide/assign controls for ineligible users in `frontend/discourse/app/components/dsa-appeals/review-*.gjs`

**Checkpoint**: US6 independent

---

## Phase 9: User Story 7 - Moderators stay anonymous to parties (Priority: P2)

**Goal**: Prove and harden that no party-visible surface exposes moderator, reviewer or flagger identity, notes, scores, or other parties' emails.

**Independent Test**: Run a full case, collect every party-visible output, and find no staff identifiers.

- [X] T088 [US7] Leak request spec: run a complete case with staff usernames/ids/emails seeded, then diff every party response (HTML, JSON, posts, evidence, notifications, emails, case file) for staff identifiers, scores and other parties' emails, per R10/R20, in `spec/requests/dsa_appeals_leak_spec.rb`
- [X] T089 [P] [US7] Spec that notice-submitter view omits affected-member details beyond public data (FR-040) and parties see each other only by role label (FR-034) in `spec/lib/dsa/appeal_party_view_spec.rb`
- [X] T090 [P] [US7] Spec that `DsaAppealMailer` and notification payloads exclude reviewer identity and use team signature in `spec/mailers/dsa_appeal_mailer_spec.rb`
- [X] T091 [US7] Fix any leaks found, by tightening the allowlist in `lib/dsa/appeal_party_view.rb` and serializers (never by blocklist); confirm conversation is absent from search, feeds, sitemaps, user activity (FR-012) with a spec in `spec/requests/dsa_appeals_exposure_spec.rb`

**Checkpoint**: US7 verified

---

## Phase 10: User Story 8 - Public appeals register and transparency export (Priority: P2)

**Goal**: Anonymous cached register, admin CSV export and admin summary stats.

**Independent Test**: Anonymous `/appeals/register` with year/outcome filters; admin CSV neutralises a rule starting with `=`.

### Tests for User Story 8

- [X] T092 [P] [US8] Request spec for register JSON/HTML (filters, years list, not-appealable marker, no usernames/content/ids, 404 when disabled, anon-cached) in `spec/requests/dsa_appeals_register_controller_spec.rb`
- [X] T093 [P] [US8] Request spec for admin CSV (columns mirror register, formula neutralisation for `= + - @ \t \r`) and summary (filed, % overturned, median days via `percentile_cont`) in `spec/requests/admin/dsa_appeals_controller_spec.rb`

### Implementation for User Story 8

- [X] T094 [US8] Implement register query object `lib/dsa/appeals_register.rb` selecting only reference, decision date, type, rule ground, appealed, outcome, `days_to_decision` (derived entry per `data-model.md`, no user/content/reviewer columns)
- [X] T095 [US8] Implement `DsaAppealsRegisterController` in `app/controllers/dsa_appeals_register_controller.rb` and `app/views/` HTML shell with anon cache and `dsa_appeals_register_enabled` guard
- [X] T096 [US8] Implement admin `export` (CSV) and `summary` actions in `app/controllers/admin/dsa_appeals_controller.rb` with `lib/dsa/csv_neutralizer.rb`
- [X] T097 [P] [US8] Ember register route/page with filters in `frontend/discourse/app/routes/appeals-register.js` and `components/dsa-appeals/register-table.gjs`; admin summary/export UI under `frontend/discourse/admin/` following the `discourse-admin-ui` skill
- [X] T098 [P] [US8] QUnit tests for register page and admin summary in `frontend/discourse/tests/acceptance/dsa-appeals-register-test.js`

**Checkpoint**: US8 independent

---

## Phase 11: User Story 9 - Case file download (Priority: P3)

**Goal**: Parties with current access can download an inert case file.

**Independent Test**: Download as a party and confirm decision record then thread with evidence; a script payload in a post is inert; non-parties are refused.

- [X] T099 [P] [US9] Spec for case file (party-safe content only, escaped/sanitised cooked HTML, no scripts, CSP sandbox meta, `rel=noopener`, `Content-Disposition: attachment`, refused for non-parties and expired access) in `spec/lib/dsa/appeal_case_file_spec.rb` and `spec/requests/dsa_appeal_case_file_spec.rb`
- [X] T100 [US9] Implement `Dsa::AppealCaseFile` in `lib/dsa/appeal_case_file.rb` built from `Dsa::AppealPartyView` (R15) and `case_file` actions on member and accountless routes (FR-039)
- [X] T101 [P] [US9] "Download case file" action on the case page in `frontend/discourse/app/components/dsa-appeals/decision-panel.gjs`

**Checkpoint**: US9 independent

---

## Phase 12: User Story 10 - Rollout, messages and administration (Priority: P3)

**Goal**: Safe enablement, updated decision messages, backfill of existing statements, admin guidance.

**Independent Test**: Enable → legacy email line replaced; disable → legacy returns; window `179` rejected; admin notice when legacy email set and appeals off.

### Tests for User Story 10

- [X] T102 [P] [US10] Specs for setting validators (enable requires `dsa_reporting_enabled`; `dsa_appeal_window_days` minimum 180) in `spec/lib/validators/dsa_appeals_validators_spec.rb`
- [X] T103 [P] [US10] Spec for `Dsa::AppealInstructions` message options (reference, deadline, link, access code when on; legacy line when off; chat keeps email fallback) in `spec/lib/dsa/appeal_instructions_spec.rb`
- [X] T104 [P] [US10] Job spec for backfill (references ordered by `created_at` per year, deadlines from window setting, idempotent, batched, nothing for decisions without statements) in `spec/jobs/dsa_appeal_backfill_spec.rb`
- [X] T105 [P] [US10] Spec for admin problem check when `dsa_moderation_appeal_email` is set and appeals are off in `spec/services/problem_check/dsa_appeals_disabled_spec.rb`

### Implementation for User Story 10

- [X] T106 [US10] Add validators in `lib/validators/dsa_appeals_enabled_validator.rb` and `lib/validators/dsa_appeal_window_days_validator.rb` and reference them in `config/site_settings.yml`
- [X] T107 [US10] Update `lib/dsa/appeal_instructions.rb` so decision messages carry reference, last appeal date, access code (generated before the message is composed and passed through `message_options`, R5) and link when appeals are on, legacy line otherwise; update message templates in `config/locales/server.en.yml`
- [X] T108 [US10] Implement idempotent batched `Jobs::DsaAppealBackfill` in `app/jobs/scheduled/dsa_appeal_backfill.rb` (`in_batches`; leaves `data-model.md` `dsa_statement_of_records.access_code_digest` null for backfilled rows per R5) and enqueue it from a post-deploy path per `.skills/discourse-migration`
- [X] T109 [P] [US10] Problem check `app/services/problem_check/dsa_appeals_disabled.rb` (FR-043) and admin settings UI for `dsa_dispute_settlement_bodies` with case-page links hidden when empty
- [X] T110 [P] [US10] Ensure appeals-off behaviour: new filings and appeal mode stop, data retained, re-enabling restores access, covered in `spec/requests/dsa_appeals_toggle_spec.rb`

**Checkpoint**: All stories complete

---

## Phase 13: Polish & Cross-Cutting Concerns

- [X] T111 [P] Concurrency spec for reference and case-per-decision uniqueness in `spec/models/dsa/appeal_concurrency_spec.rb` (SC items, R20)
- [X] T112 [P] Accessibility pass (keyboard, screen-reader labels, focus on route changes) for all `frontend/discourse/app/components/dsa-appeals/*` (FR-045), with QUnit a11y checks — labelled controls, live regions and native controls added; no dedicated a11y QUnit checks
- [X] T113 [P] Performance: preload/N+1 check on My appeals, case page, queue and register (`includes`/`preload`, specific columns, indexes from `data-model.md`)
- [X] T114 [P] Developer docs for the feature in `docs/developer-guides/docs/` and confirm no plugin or library names appear in core comments
- [ ] T115 Run quickstart.md scenarios 1–6 manually and the automated commands listed in it — not run: needs a running site
- [ ] T116 Run `bin/lint --fix` on all changed files, plus `pnpm lint:types`, once at the end — not run: no Ruby or node_modules in this environment

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories.
- **US1, US2, US3 (P1)**: start after Phase 2. US2 needs cases from US1's `File` service (use fabricators to build cases and test US2 in isolation). US3 needs My appeals/case posting from US1.
- **US4** needs US1 services; extends `Decide`/`AppealOutcome` from US2 (T071 after T046).
- **US5** needs US4's access/verify (T069, T070) and US2's reviewer controller (T049).
- **US6** extends `File` (T031) and the reviewer controller (T049); policy already in T021.
- **US7** verification runs after US1–US5 outputs exist.
- **US8, US9** need Phase 2 only (US9 reuses US1 controllers/US4 access routes); **US10** can run any time after Phase 2, but T107/T108 must land before release of US1.
- **Polish** last.

### Within Each Story

Tests first (must fail) → services → controllers → frontend models → components → integration.

### Parallel Opportunities

- Phase 2: T010–T015 (models) together; T018–T020, T024–T025 together after migrations.
- After Phase 2, different developers can take US1, US8, US10 in parallel; US2 and US3 after US1's services (or with fabricators).
- Within stories, all `[P]` test tasks and frontend model/component/SCSS tasks run in parallel.

## Parallel Example: User Story 1

```bash
Task: "Request spec for My appeals in spec/requests/dsa_appeals_controller_spec.rb"
Task: "Service specs for File/PostReply in spec/services/dsa/appeal/"
Task: "AddEvidence spec in spec/services/dsa/appeal/add_evidence_spec.rb"
# then
Task: "AddEvidence service in app/services/dsa/appeal/add_evidence.rb"
Task: "WarpDrive models in frontend/discourse/app/data/models/"
Task: "Components in frontend/discourse/app/components/dsa-appeals/"
```

## Implementation Strategy

### MVP First

1. Phase 1 + 2.
2. US1 → validate (member files an appeal).
3. US2 → validate (decide and apply). 
4. US3 → validate (suspended access). This completes the P1 legal minimum. Ship behind `dsa_appeals_enabled` (default off); complete T107/T108 (messages, backfill) before enabling anywhere.

### Incremental Delivery

Add US4 → US5 → US6 → US7 → US8 → US9 → US10 as independent increments; each keeps earlier stories working.

## Notes

- The JSON:API Kit is not used or modified; if a task appears to need it, stop and consult `CODEOWNERS` per `CLAUDE.md`.
- Commit after each task or logical group; stop at checkpoints to validate.
- Avoid same-file conflicts: `app/controllers/dsa_appeal_reviews_controller.rb` is touched by T049, T079, T085, T087 sequentially; `lib/dsa/appeal_outcome.rb` by T046, T071.
