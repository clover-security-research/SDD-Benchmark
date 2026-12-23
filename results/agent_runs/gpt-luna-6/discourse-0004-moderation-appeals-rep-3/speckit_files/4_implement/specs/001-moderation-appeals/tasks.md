---
description: "Task list for the Moderation Appeals feature"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/appeals-api.md](contracts/appeals-api.md)

**Tests**: Include focused RSpec, system, and QUnit tasks specified by [quickstart.md](quickstart.md).

**Organization**: Tasks are grouped by user story so each increment can be implemented and validated independently after the shared schema is ready.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the feature enablement setting and its translated labels before building appeal flows.

- [x] T001 Add the `moderation_appeals_enabled` site setting, defaulting off and dependent on moderation reporting, in `config/site_settings.yml`
- [x] T002 [P] Add server and client translation keys for the enablement setting in `config/locales/server.en.yml` and `config/locales/client.en.yml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared persistence and model relationships used by every user story.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [x] T003 Create `db/migrate/<timestamp>_create_moderation_appeals.rb` for `ModerationAppeal` (`id`, `reference`, `reference_year`, `reviewable_id`, `dsa_statement_of_record_id`, `decision_type`, `decision_at`, `appeal_deadline`, `decision_snapshot`, `affected_user_id`, `source_category_id`, `status`, `assigned_group_id`, `assigned_reviewer_id`, `filed_at`, `outcome`, `outcome_reason`, `decided_at`, `application_error`), `ModerationAppealReferenceCounter` (`year`, `last_number`), `ModerationAppealParty` (`id`, `moderation_appeal_id`, `user_id`, `email`, `role`, `verified_at`, `last_verified_at`, `source_notice_id`, `created_at`), `ModerationAppealSubmission` (`id`, `moderation_appeal_id`, `appeal_party_id`, `author_user_id`, `kind`, `body`, `visibility`, `created_at`), `ModerationAppealEvidence` (`id`, `appeal_submission_id`, `kind`, `upload_id`, `url`, `snapshot`, `created_at`), and `ModerationAppealEvent` (`id`, `moderation_appeal_id`, `event_type`, `actor_user_id`, `appeal_party_id`, `details`, `created_at`, `party_visible`), following the field rules and indexes in `data-model.md` for `Moderation Appeal.id`, `Moderation Appeal.reference`, `Moderation Appeal.reference_year`, `Moderation Appeal.reviewable_id`, `Moderation Appeal.dsa_statement_of_record_id`, `Moderation Appeal.decision_type`, `Moderation Appeal.decision_at`, `Moderation Appeal.appeal_deadline`, `Moderation Appeal.decision_snapshot`, `Moderation Appeal.affected_user_id`, `Moderation Appeal.source_category_id`, `Moderation Appeal.status`, `Moderation Appeal.assigned_group_id`, `Moderation Appeal.assigned_reviewer_id`, `Moderation Appeal.filed_at`, `Moderation Appeal.outcome`, `Moderation Appeal.outcome_reason`, `Moderation Appeal.decided_at`, `Moderation Appeal.application_error`, `Reference Counter.year`, `Reference Counter.last_number`, `Appeal Party.id`, `Appeal Party.moderation_appeal_id`, `Appeal Party.user_id`, `Appeal Party.email`, `Appeal Party.role`, `Appeal Party.verified_at`, `Appeal Party.last_verified_at`, `Appeal Party.source_notice_id`, `Appeal Party.created_at`, `Appeal Submission.id`, `Appeal Submission.moderation_appeal_id`, `Appeal Submission.appeal_party_id`, `Appeal Submission.author_user_id`, `Appeal Submission.kind`, `Appeal Submission.body`, `Appeal Submission.visibility`, `Appeal Submission.created_at`, `Appeal Evidence Item.id`, `Appeal Evidence Item.appeal_submission_id`, `Appeal Evidence Item.kind`, `Appeal Evidence Item.upload_id`, `Appeal Evidence Item.url`, `Appeal Evidence Item.snapshot`, `Appeal Evidence Item.created_at`, `Appeal Event.id`, `Appeal Event.moderation_appeal_id`, `Appeal Event.event_type`, `Appeal Event.actor_user_id`, `Appeal Event.appeal_party_id`, `Appeal Event.details`, `Appeal Event.created_at`, and `Appeal Event.party_visible`
- [x] T004 [P] Implement `ModerationAppeal` associations, eligibility checks, state validation, and indexes-backed scopes in `app/models/moderation_appeal.rb`, using `data-model.md` rules for `Moderation Appeal.reference`, `Moderation Appeal.reference_year`, `Moderation Appeal.reviewable_id`, `Moderation Appeal.decision_type`, `Moderation Appeal.appeal_deadline`, `Moderation Appeal.decision_snapshot`, `Moderation Appeal.status`, `Moderation Appeal.outcome`, `Moderation Appeal.outcome_reason`, and `Moderation Appeal.application_error`
- [x] T005 [P] Implement the yearly counter model in `app/models/moderation_appeal_reference_counter.rb`, using `data-model.md` rules for `Reference Counter.year` and `Reference Counter.last_number`
- [x] T006 [P] Implement party associations and normalized identity uniqueness validation in `app/models/moderation_appeal_party.rb`, using `data-model.md` rules for `Appeal Party.moderation_appeal_id`, `Appeal Party.user_id`, `Appeal Party.email`, `Appeal Party.role`, `Appeal Party.verified_at`, `Appeal Party.last_verified_at`, and `Appeal Party.source_notice_id`
- [x] T007 [P] Implement submission validation and visibility defaults in `app/models/moderation_appeal_submission.rb`, using `data-model.md` rules for `Appeal Submission.moderation_appeal_id`, `Appeal Submission.appeal_party_id`, `Appeal Submission.author_user_id`, `Appeal Submission.kind`, `Appeal Submission.body`, and `Appeal Submission.visibility`
- [x] T008 [P] Implement evidence source validation and parent-case associations in `app/models/moderation_appeal_evidence.rb`, using `data-model.md` rules for `Appeal Evidence Item.appeal_submission_id`, `Appeal Evidence Item.kind`, `Appeal Evidence Item.upload_id`, `Appeal Evidence Item.url`, and `Appeal Evidence Item.snapshot`
- [x] T009 [P] Implement append-only event creation and party visibility handling in `app/models/moderation_appeal_event.rb`, using `data-model.md` rules for `Appeal Event.moderation_appeal_id`, `Appeal Event.event_type`, `Appeal Event.details`, and `Appeal Event.party_visible`

**Checkpoint**: Shared appeal records and their invariants are available to all story work.

---

## Phase 3: User Story 1 - An affected member appeals a decision (Priority: P1) 🎯 MVP

**Goal**: Affected members can review eligible decisions, file an appeal with evidence, and follow the shared case while suspended members remain confined to appeal routes.

**Independent Test**: Create an eligible decision, sign in as its affected member, file an appeal with evidence, and verify member and reviewer views contain the same decision snapshot and conversation. Repeat while suspended and confirm unrelated site areas remain unavailable.

### Tests for User Story 1

- [x] T010 [P] [US1] Add model coverage for decision eligibility, appeal windows, snapshots, reference allocation, and backfill idempotency in `spec/models/moderation_appeal_spec.rb`
- [x] T011 [P] [US1] Add member endpoint coverage for My appeals, case reads, submissions, evidence authorization, and case export in `spec/requests/appeals_controller_spec.rb`
- [x] T012 [P] [US1] Add the affected-member, evidence, and suspended-member journeys in `spec/system/moderation_appeals_spec.rb`
- [x] T013 [P] [US1] Add member route and component acceptance coverage in `frontend/discourse/tests/acceptance/moderation-appeals-test.js`

### Implementation for User Story 1

- [x] T014 [P] [US1] Implement locked year-scoped `DSA-<year>-<6-digit number>` allocation in `app/services/moderation_appeal/reference_allocator.rb`
- [x] T015 [US1] Create eligible appeal records and immutable decision snapshots from DSA-aware moderation decisions in `app/services/moderation_appeal/create_from_decision.rb` and connect it to the moderation decision recording flow
- [x] T016 [US1] Create appeal records for no-action notice closures and attach the source notice and reported content in `app/services/moderation_appeal/create_from_notice_outcome.rb`
- [x] T017 [US1] Add the resumable, idempotent batch backfill for in-window decisions with statements of reasons in `app/jobs/backfill_moderation_appeals.rb` and enqueue it from `db/post_migrate/<timestamp>_enqueue_moderation_appeals_backfill.rb`
- [x] T018 [US1] Add case references, deadlines, and appeal links to eligible decision messages, replacing email-only appeal instructions when enabled, in `app/models/reviewable.rb`, `app/mailers/dsa_notice_mailer.rb`, `app/serializers/reviewable_serializer.rb`, and `config/locales/server.en.yml`
- [x] T019 [US1] Implement party-safe case projection and server-side authorization for member case reads and submissions in `app/serializers/moderation_appeal_serializer.rb`, `app/controllers/appeals_controller.rb`, and `lib/guardian/`
- [x] T020 [US1] Implement initial filing validation (50–20,000 characters, deadline check, one initial filing) and follow-up submission creation in `app/services/moderation_appeal/file_submission.rb`
- [x] T021 [US1] Implement upload attachment checks and immutable community-content evidence snapshots in `app/services/moderation_appeal/create_evidence.rb` and authorize downloads through the case in `app/controllers/uploads_controller.rb`
- [x] T022 [US1] Add signed-in My appeals and case route loaders in `frontend/discourse/app/routes/my/appeals.js` and `frontend/discourse/app/routes/appeals.js`, page templates in `frontend/discourse/app/templates/my/appeals.hbs` and `frontend/discourse/app/templates/appeals.hbs`, and endpoint routes in `config/routes.rb`
- [x] T023 [US1] Add the member case timeline, decision snapshot, evidence display, and initial/follow-up composer in `frontend/discourse/app/components/appeal-case.gjs` and translate its strings in `config/locales/client.en.yml`
- [x] T024 [US1] Add narrow suspended-member appeal mode and redirect non-appeal requests to My appeals in `lib/auth/default_current_user_provider.rb`, `app/controllers/application_controller.rb`, and `lib/guardian.rb`
- [x] T025 [US1] Add the case-file export endpoint using only the party-visible projection in `app/controllers/appeals_controller.rb`

**Checkpoint**: The affected member can independently find, file, and follow an appeal with a stable decision-time record.

---

## Phase 4: User Story 3 - A reviewer independently decides an appeal (Priority: P1)

**Goal**: Authorized reviewers can triage and communicate about cases, while only a reviewer other than the original decision-maker can decide and apply a supported outcome.

**Independent Test**: Route a case to its category team or fallback group, exclude the original decision-maker, decide with a reason, and verify the restriction/content effect, retry behavior, party notice, and case status.

### Tests for User Story 3

- [x] T026 [P] [US3] Add routing, assignment eligibility, state transitions, supported outcomes, and application retry coverage in `spec/services/moderation_appeal/route_case_spec.rb`, `spec/services/moderation_appeal/apply_outcome_spec.rb`, and `spec/models/moderation_appeal_spec.rb`
- [x] T027 [P] [US3] Add reviewer queue, assignment, submissions, outcome, and staff-versus-party serialization coverage in `spec/requests/review_appeals_controller_spec.rb`
- [x] T028 [P] [US3] Add independent-review, outcome-effect, and team-attributed notification journeys in `spec/system/moderation_appeals_spec.rb`
- [x] T029 [P] [US3] Add reviewer queue and decision acceptance coverage in `frontend/discourse/tests/acceptance/moderation-appeals-test.js`

### Implementation for User Story 3

- [x] T030 [US3] Implement case routing to category moderators with fallback to the configured appeals group and original-decision-maker exclusion in `app/services/moderation_appeal/route_case.rb`
- [x] T031 [US3] Implement paginated reviewer queues with status, decision-type, and age filters and assigned-team authorization in `app/controllers/review/appeals_controller.rb` and `app/serializers/review_moderation_appeal_serializer.rb`
- [x] T032 [US3] Implement claim and assignment validation, including appeals-group fallback when no eligible reviewer remains, in `app/services/moderation_appeal/assign_case.rb`
- [x] T033 [US3] Implement reviewer replies and reviewer-only internal notes with distinct projections in `app/services/moderation_appeal/create_submission.rb` and `app/serializers/review_moderation_appeal_submission_serializer.rb`
- [x] T034 [US3] Implement decision-specific uphold, overturn, and modify eligibility with a required party-visible reason in `app/services/moderation_appeal/select_outcome.rb` and `app/controllers/review/appeals_controller.rb`
- [x] T035 [US3] Apply post recovery/hiding, suspension or silence changes, no-action requeue, and account-deletion outcomes through existing moderation services in `app/services/moderation_appeal/apply_outcome.rb`
- [x] T036 [US3] Persist pending application errors, make retries idempotent, and mark cases decided only after the moderation effect succeeds in `app/jobs/apply_moderation_appeal_outcome.rb`
- [x] T037 [US3] Record assignments, reviewer actions, outcome selection/application, and party-visible timeline events in `app/services/moderation_appeal/record_event.rb`
- [x] T038 [US3] Notify account parties and non-account parties only after successful application, attributing notices to the site or moderation team in `app/services/moderation_appeal/notify_parties.rb`
- [x] T039 [US3] Add the reviewer queue and case route loaders in `frontend/discourse/app/routes/review/appeals.js` and `frontend/discourse/app/routes/review/appeal.js`, templates in `frontend/discourse/app/templates/review/appeals.hbs` and `frontend/discourse/app/templates/review/appeal.hbs`, and controls in `frontend/discourse/app/components/review-appeal.gjs`

**Checkpoint**: Reviewers can complete an independent, auditable decision and parties are told only after its effect succeeds.

---

## Phase 5: User Story 2 - A notice submitter or representative joins a case (Priority: P2)

**Goal**: A notice submitter or representative can verify an email address, join a case, and participate in the same conversation without an account.

**Independent Test**: Join a no-action case with the notice email, join again with a different verified address as a representative, exchange messages with a reviewer, and verify browser access lasts 30 days and email replies are digested at most hourly.

### Tests for User Story 2

- [x] T040 [P] [US2] Add code request, verification, party join, credential expiry, and generic-response coverage in `spec/requests/appeals_access_controller_spec.rb`
- [x] T041 [P] [US2] Add notice-submitter and representative participation journeys in `spec/system/moderation_appeals_spec.rb`
- [x] T042 [P] [US2] Add accountless access and shared-conversation acceptance coverage in `frontend/discourse/tests/acceptance/moderation-appeals-test.js`

### Implementation for User Story 2

- [x] T043 [US2] Implement rate-limited six-digit code request and verification using secure comparison and one-time code consumption in `app/services/moderation_appeal/request_access_code.rb`, `app/services/moderation_appeal/verify_access_code.rb`, and `app/controllers/appeals_access_controller.rb`
- [x] T044 [US2] Issue a case- and party-scoped credential digest with a maximum 30-day expiry in Redis and set it in a secure HttpOnly SameSite cookie in `app/services/moderation_appeal/access_grant.rb`, citing `data-model.md` fields `Case Access Grant.case reference`, `Case Access Grant.party id`, `Case Access Grant.credential digest`, and `Case Access Grant.expires_at`
- [x] T045 [US2] Resolve verified emails to notice-submitter parties or create representative parties without exposing other party addresses in `app/services/moderation_appeal/join_party.rb` and `app/serializers/moderation_appeal_party_serializer.rb`
- [x] T046 [US2] Add the public code request and verification routes with generic responses for unknown references or email matches in `config/routes.rb`
- [x] T047 [US2] Deliver non-account party reply email through an hourly digest job and include a case link without staff identities in `app/jobs/deliver_moderation_appeal_digest.rb` and `app/mailers/moderation_appeal_mailer.rb`
- [x] T048 [US2] Add reference and email verification route loaders in `frontend/discourse/app/routes/appeals/access.js`, the page in `frontend/discourse/app/templates/appeals/access.hbs`, and accountless case session handling in `frontend/discourse/app/services/appeal-access.js`

**Checkpoint**: Verified accountless participants can join and share the case stream without weakening member or reviewer authorization.

---

## Phase 6: User Story 4 - The public and administrators review appeal activity (Priority: P3)

**Goal**: Visitors can consult an anonymous, filterable register, while administrators can export the same rows and configure appeals routing and publication.

**Independent Test**: Create unfiled, open, and decided records across years, filter the public register, compare its allow-listed fields to the staff CSV, and confirm disabling publication hides the endpoint.

### Tests for User Story 4

- [x] T049 [P] [US4] Add register filters, pagination, blank undecided fields, and field allow-list coverage in `spec/requests/appeals_register_controller_spec.rb`
- [x] T050 [P] [US4] Add CSV authorization, column order, filtering, and parity coverage in `spec/requests/admin/appeals_register_controller_spec.rb`
- [x] T051 [P] [US4] Add public register and filter acceptance coverage in `frontend/discourse/tests/acceptance/moderation-appeals-register-test.js`

### Implementation for User Story 4

- [x] T052 [P] [US4] Add appeals group, category routing, minimum-180-day appeal window, and public-register settings with specified defaults and DSA dependency in `config/site_settings.yml` and `config/locales/server.en.yml`
- [x] T053 [US4] Implement a paginated anonymous register query and allow-listed serializer exposing only the contract fields in `app/queries/moderation_appeal_register.rb` and `app/serializers/moderation_appeal_register_serializer.rb`, using `data-model.md` rules for `Moderation Appeal.reference`, `Moderation Appeal.decision_at`, `Moderation Appeal.decision_type`, `Moderation Appeal.status`, `Moderation Appeal.filed_at`, `Moderation Appeal.outcome`, and `Moderation Appeal.decided_at`
- [x] T054 [US4] Implement the public register endpoint with year/outcome filters and not-found behavior when disabled in `app/controllers/appeals_register_controller.rb` and `config/routes.rb`
- [x] T055 [US4] Implement the staff-authorized CSV endpoint with the exact public projection and column order in `app/controllers/admin/appeals_register_controller.rb`
- [x] T056 [US4] Add the public register route, anonymous row display, and year/outcome filters in `frontend/discourse/app/routes/appeals-register.js`, `frontend/discourse/app/templates/appeals-register.hbs`, and `frontend/discourse/app/components/appeals-register.gjs`
- [x] T057 [US4] Add the administrator CSV export action to `frontend/discourse/admin/routes/admin-config/appeals.js` and `frontend/discourse/admin/templates/admin-config/appeals.hbs`
- [x] T058 [US4] Add the administrator-maintained out-of-court dispute settlement link to the party case page in `frontend/discourse/app/components/appeal-case.gjs` and `config/locales/client.en.yml`

**Checkpoint**: Public reporting and administrative export expose the same anonymous data, with configuration controlling availability.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validate integration boundaries, accessibility, and the quickstart flow after all desired stories are implemented.

- [x] T059 [P] Review party-facing projections and delivery paths for identity and internal-note leakage in `app/serializers/moderation_appeal_serializer.rb`, `app/serializers/moderation_appeal_register_serializer.rb`, `app/controllers/appeals_controller.rb`, `app/controllers/uploads_controller.rb`, and `app/mailers/moderation_appeal_mailer.rb`
- [x] T060 [P] Verify register and queue queries use pagination and the indexes defined in `app/queries/moderation_appeal_register.rb`, `app/controllers/review/appeals_controller.rb`, and `db/migrate/<timestamp>_create_moderation_appeals.rb`
- [ ] T061 Validate the end-to-end scenarios and quality gates in `specs/001-moderation-appeals/quickstart.md` (blocked: Ruby is not installed, so the RSpec, QUnit, and `bin/lint --fix` commands cannot start)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; establishes the feature enablement setting and labels.
- **Foundational (Phase 2)**: Depends on setup and blocks all story implementation.
- **User Stories (Phases 3–6)**: Depend on the shared schema and models. US1 is the MVP increment; US2, US3, and US4 can then be developed independently, subject to shared-file coordination.
- **Polish (Phase 7)**: Depends on the user stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. No dependency on another user story.
- **US3 (P1)**: Starts after Phase 2; consumes eligible cases and submissions, and is independently verifiable with seeded cases.
- **US2 (P2)**: Starts after Phase 2; uses the case conversation and records established by the schema, but implements its own accountless access flow.
- **US4 (P3)**: Starts after Phase 2; consumes appeal records and outcome state, and is independently verifiable with seeded records.

### Within Each User Story

- Add the listed tests before implementation and use them to verify the story's independent test criteria.
- Complete decision capture and case authorization before member UI integration in US1.
- Complete email verification and party creation before accountless case UI integration in US2.
- Complete routing and outcome services before reviewer UI integration in US3.
- Complete the shared register projection before exposing public and admin endpoints in US4.

### Parallel Opportunities

- T002 can run independently of T001 once the setting name is agreed; model tasks T004–T009 can proceed in parallel after T003.
- In US1, test files T010–T013 are independent; reference allocation (T014), no-action creation (T016), and frontend acceptance coverage (T013) touch separate files.
- In US2, tests T040–T042 can proceed in parallel; verification services and accountless UI work can proceed on separate files after the contract is agreed.
- In US3, tests T026–T029 can proceed in parallel; queue/UI work and outcome application work can proceed in parallel after shared service interfaces are established.
- In US4, tests T049–T051 can proceed in parallel; site-setting definitions (T052) and register query/serializer work (T053) touch separate files.
- User stories can proceed in parallel after Phase 2 if contributors coordinate shared controller, locale, and acceptance-test files.

## Parallel Example: User Story 1

```bash
# Independent coverage can be prepared together:
Task: "Add model coverage in spec/models/moderation_appeal_spec.rb"
Task: "Add member endpoint coverage in spec/requests/appeals_controller_spec.rb"
Task: "Add member journey coverage in spec/system/moderation_appeals_spec.rb"

# Separate implementation areas can be developed concurrently after interfaces are agreed:
Task: "Implement reference allocation in app/services/moderation_appeal/reference_allocator.rb"
Task: "Implement no-action notice appeal creation in app/services/moderation_appeal/create_from_notice_outcome.rb"
Task: "Add member routes and templates under frontend/discourse/app/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, including its focused tests.
3. Validate the affected-member journey and suspended-member route boundary independently.
4. Deliver the member appeal flow as the first usable increment.

### Incremental Delivery

1. Add US1 for affected members.
2. Add US3 for independent review and applied outcomes.
3. Add US2 for notice submitters and representatives.
4. Add US4 for the public register and administrator export.
5. Complete cross-cutting privacy and quickstart validation.

## Notes

- Every task uses the required checkbox, sequential ID, optional `[P]`, story label where applicable, and a concrete repository file path.
- Data-model field constraints are cited in the schema and implementing tasks; `data-model.md` remains canonical for those constraints.
- Tasks T010–T013, T040–T042, T040–T043, and T049–T051 are test work; tests are included because the feature quickstart specifies focused automated coverage.
