---

description: "Task list for implementing Moderation Appeals"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/appeals-api.md`, `quickstart.md`

**Tests**: No test tasks are included because the feature specification does not explicitly request tests or a test-first approach. Each story includes an independent acceptance criterion.

**Organization**: Tasks are grouped by user story to support incremental delivery. Shared schema and authorization prerequisites are in the Foundational phase.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses separate files and has no unfinished-task dependency.
- **[Story]**: User story label for story-phase tasks.
- Every task names its implementation file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the shared Rails route namespace used by member, accountless, reviewer, and public appeal flows.

- [X] T001 Add the `/appeals`, `/review/appeals`, and `/appeals/register` route namespaces in `config/routes.rb`, leaving endpoint actions to their story phases.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create the shared persistence model and case-level authorization boundary required by every story.

- [X] T002 Create the appeal tables, foreign keys, unique and lookup indexes, JSONB columns, and database constraints in `db/migrate/<timestamp>_create_appeal_records.rb`, covering the field rules in `data-model.md` for `AppealCase.id`, `AppealCase.reference`, `AppealCase.decision_year`, `AppealCase.sequence`, `AppealCase.dsa_statement_of_record_id`, `AppealCase.reviewable_id`, `AppealCase.decision_snapshot`, `AppealCase.decision_type`, `AppealCase.decision_at`, `AppealCase.appeal_deadline`, `AppealCase.status`, `AppealCase.review_group_id`, `AppealCase.assigned_reviewer_id`, `AppealCase.original_decision_maker_id`, `AppealCase.filed_at`, `AppealCase.outcome`, `AppealCase.outcome_reason`, `AppealCase.outcome_payload`, `AppealCase.application_state`, `AppealCase.outcome_applied_at`, `AppealCase.created_at`, `AppealCase.updated_at`, `AppealCaseReferenceSequence.year`, `AppealCaseReferenceSequence.last_sequence`, `AppealCaseNotice.id`, `AppealCaseNotice.appeal_case_id`, `AppealCaseNotice.dsa_notice_id`, `AppealCaseNotice.created_at`, `AppealCaseParty.id`, `AppealCaseParty.appeal_case_id`, `AppealCaseParty.user_id`, `AppealCaseParty.email`, `AppealCaseParty.role`, `AppealCaseParty.verified_at`, `AppealCaseParty.joined_at`, `AppealCaseParty.last_notified_at`, `AppealCaseParty.created_at`, `AppealCaseParty.updated_at`, `AppealSubmission.id`, `AppealSubmission.appeal_case_id`, `AppealSubmission.appeal_case_party_id`, `AppealSubmission.body`, `AppealSubmission.submission_type`, `AppealSubmission.created_at`, `AppealSubmission.updated_at`, `AppealEvidence.id`, `AppealEvidence.appeal_submission_id`, `AppealEvidence.kind`, `AppealEvidence.upload_id`, `AppealEvidence.url`, `AppealEvidence.snapshot`, `AppealEvidence.created_at`, `AppealCaseEvent.id`, `AppealCaseEvent.appeal_case_id`, `AppealCaseEvent.actor_party_id`, `AppealCaseEvent.event_type`, `AppealCaseEvent.details`, `AppealCaseEvent.created_at`, `AppealAccessGrant.id`, `AppealAccessGrant.appeal_case_party_id`, `AppealAccessGrant.token_digest`, `AppealAccessGrant.expires_at`, and `AppealAccessGrant.revoked_at`, and `AppealAccessGrant.created_at`.
- [X] T003 [P] Implement `AppealCase` associations, enums, and validations in `app/models/appeal_case.rb` and transactional yearly reference allocation in `app/models/appeal_case_reference_sequence.rb`, enforcing the rules cited in `data-model.md`: `AppealCase.reference`, `AppealCase.decision_year`, `AppealCase.sequence`, `AppealCase.dsa_statement_of_record_id`, `AppealCase.decision_at`, `AppealCase.appeal_deadline`, `AppealCase.status`, `AppealCase.assigned_reviewer_id`, `AppealCase.original_decision_maker_id`, `AppealCase.filed_at`, `AppealCase.outcome`, `AppealCase.outcome_reason`, `AppealCase.application_state`, `AppealCase.outcome_applied_at`, `AppealCase.created_at`, `AppealCase.updated_at`, `AppealCaseReferenceSequence.year`, and `AppealCaseReferenceSequence.last_sequence`.
- [X] T004 [P] Implement `AppealCaseNotice` and `AppealCaseParty` associations, identity normalization, role validation, and per-case identity uniqueness in `app/models/appeal_case_notice.rb` and `app/models/appeal_case_party.rb`, following `data-model.md`: `AppealCaseNotice.appeal_case_id`, `AppealCaseNotice.dsa_notice_id`, `AppealCaseNotice.created_at`, `AppealCaseParty.id`, `AppealCaseParty.appeal_case_id`, `AppealCaseParty.user_id`, `AppealCaseParty.email`, `AppealCaseParty.role`, `AppealCaseParty.verified_at`, `AppealCaseParty.joined_at`, and `AppealCaseParty.last_notified_at`.
- [X] T005 [P] Implement shared conversation and evidence models in `app/models/appeal_submission.rb` and `app/models/appeal_evidence.rb`, enforcing the field and validation rules in `data-model.md`: `AppealSubmission.appeal_case_id`, `AppealSubmission.appeal_case_party_id`, `AppealSubmission.body`, `AppealSubmission.submission_type`, `AppealSubmission.created_at`, `AppealSubmission.updated_at`, `AppealEvidence.id`, `AppealEvidence.appeal_submission_id`, `AppealEvidence.kind`, `AppealEvidence.upload_id`, `AppealEvidence.url`, and `AppealEvidence.snapshot`.
- [X] T006 [P] Implement append-only case events and case-scoped browser grants in `app/models/appeal_case_event.rb` and `app/models/appeal_access_grant.rb`, enforcing `data-model.md`: `AppealCaseEvent.appeal_case_id`, `AppealCaseEvent.actor_party_id`, `AppealCaseEvent.event_type`, `AppealCaseEvent.details`, `AppealCaseEvent.created_at`, `AppealAccessGrant.id`, `AppealAccessGrant.appeal_case_party_id`, `AppealAccessGrant.token_digest`, `AppealAccessGrant.expires_at`, and `AppealAccessGrant.revoked_at`, and `AppealAccessGrant.created_at`.
- [X] T007 Add appeal access and reviewer authorization methods in `lib/guardian/appeal_guardian.rb` and include the module from `lib/guardian.rb`, covering party membership, reviewer eligibility, case-scoped grants, and original-decision-maker recusal.

**Checkpoint**: Appeal records, sequence integrity, shared conversation models, and Guardian authorization are ready for story implementation.

---

## Phase 3: User Story 1 - Appeal a decision as an affected member (Priority: P1)

**Goal**: Let an affected member, including a suspended member in appeal mode, find a decision-specific case, review its captured context, submit an appeal, and follow the outcome.

**Independent Test**: Given an eligible recorded decision, verify its member can open the case, view its rule/reason/content snapshot and deadline, submit a 50–20,000 character explanation with up to 10 evidence items, exchange a reply with a reviewer, and see the final outcome and application state. Verify suspension does not block appeal pages and does block ordinary community pages.

### Implementation for User Story 1

- [X] T008 [US1] Implement idempotent case creation from eligible ready statements, sequence allocation using the decision timestamp's community-local year, decision snapshot capture, linked notice association, and resumable historical backfill in `app/services/appeals/create_case.rb`, `app/services/appeals/backfill_cases.rb`, and `app/jobs/appeals/backfill_cases.rb`, using `data-model.md: AppealCase.dsa_statement_of_record_id`, `AppealCase.reviewable_id`, `AppealCase.decision_snapshot`, `AppealCase.decision_at`, `AppealCase.appeal_deadline`, `AppealCaseNotice.appeal_case_id`, and `AppealCaseNotice.dsa_notice_id`.
- [X] T009 [US1] Record a statement of reasons and reported-content association for no-action moderation outcomes in `app/models/reviewable.rb` and `app/models/reviewable_flagged_post.rb`, then invoke case creation from the same decision lifecycle so each no-action decision has its own appeal case.
- [X] T010 [US1] Add the enabled-feature case reference, direct appeal URL, and deadline to applicable decision responses and member-facing decision messages in `app/serializers/appeal_case_serializer.rb`, `app/serializers/reviewable_serializer.rb`, and `config/locales/server.en.yml`; preserve configured legacy appeal instructions when appeals are disabled.
- [X] T011 [US1] Implement member case listing, case detail, appeal filing, and shared party conversation endpoints in `app/controllers/appeals_controller.rb`, `app/services/appeals/file_appeal.rb`, and `app/serializers/appeal_case_serializer.rb`, enforcing the contract paths and response codes in `contracts/appeals-api.md` and recording filing/submission events.
- [X] T012 [US1] Implement server-side explanation length and initial evidence-count validation, safe conversation rendering, and authorized upload handling in `app/services/appeals/file_appeal.rb`, `app/services/appeals/add_evidence.rb`, and `app/serializers/appeal_submission_serializer.rb`, following `data-model.md: AppealSubmission.body`, `AppealSubmission.submission_type`, `AppealEvidence.kind`, `AppealEvidence.upload_id`, and `AppealEvidence.url`.
- [X] T013 [P] [US1] Build the affected-member My appeals list and case detail/filing experience in `frontend/discourse/app/routes/my-appeals.js`, `frontend/discourse/app/routes/my-appeals/case.js`, and `frontend/discourse/app/components/appeal-case-page.gjs`, including status, deadline, decision facts, rule, content snapshot, evidence, conversation, outcome, and application-pending state.
- [X] T014 [US1] Add a narrowly scoped suspended-member appeal mode across `app/controllers/session_controller.rb`, `lib/current_user.rb`, `lib/auth/default_current_user_provider.rb`, and `app/controllers/appeals_controller.rb`, allowing only sign-in/session support and appeal routes while an eligible/open case exists, redirecting other routes to My appeals, and clearing mode on sign-out, restriction expiry, or loss of eligible/open cases.
- [X] T015 [P] [US1] Notify affected members when a case is filed, receives a reviewer response, or is decided in `app/jobs/appeals/notify_member_case_party.rb` and `app/services/appeals/notify_member_case_parties.rb`, sending outcome notices through the community and rendering reviewer-authored messages under the moderation-team identity.

**Checkpoint**: An affected member can independently use the full signed-in appeal lifecycle, including the suspended-member route boundary.

---

## Phase 4: User Story 2 - Challenge a notice outcome or represent a party (Priority: P1)

**Goal**: Let notice submitters and representatives verify their email, join the shared case conversation without an account, and return using a case/browser grant.

**Independent Test**: Given a no-action notice case, verify a matching reporter email joins as a notice submitter, a different verified email joins as a representative, unknown email/reference combinations receive indistinguishable responses, access expires after 30 days and can be renewed, and reply emails are sent at most hourly.

### Implementation for User Story 2

- [X] T016 [US2] Implement appeal verification-code requests by adapting the DSA verification flow in `app/services/appeals/request_access_code.rb` and `app/jobs/appeals/send_access_code.rb`, using normalized email, short-lived six-digit challenges, attempt limits, and generic acknowledgements for unknown references or emails.
- [X] T017 [US2] Implement code verification, notice-email matching, notice-submitter/representative role assignment, and 30-day case/browser grant issuance in `app/services/appeals/verify_case_access.rb` and `app/models/appeal_access_grant.rb`, storing only a digest and setting a Secure, HttpOnly, SameSite cookie per `data-model.md: AppealCaseParty.email`, `AppealCaseParty.role`, `AppealCaseParty.verified_at`, `AppealAccessGrant.token_digest`, `AppealAccessGrant.expires_at`, and `AppealAccessGrant.revoked_at`, and `AppealAccessGrant.created_at`.
- [X] T018 [US2] Add the request-code, verify-code, and grant-revocation actions to `app/controllers/appeals_controller.rb`, with case-scoped authorization, generic verification errors, response semantics, cookie clearing, and no credential values in JSON or logs.
- [X] T019 [US2] Implement accountless party case joins and hourly reply-email throttling in `app/services/appeals/join_case.rb`, `app/services/appeals/notify_accountless_case_parties.rb`, and `app/jobs/appeals/notify_accountless_case_party.rb`, emailing replies no more often than hourly and emailing outcome notices, while updating `last_notified_at` and recording party-join events.
- [X] T020 [P] [US2] Build the accountless case-reference/email/code access flow and accountless shared-conversation view in `frontend/discourse/app/routes/appeal-access.js`, `frontend/discourse/app/routes/appeal-access/case.js`, and `frontend/discourse/app/components/appeal-access-form.gjs`, supporting re-verification after grant expiry and displaying the same party-visible evidence and submissions as members.

**Checkpoint**: A notice submitter or representative can independently join, follow, and participate in a case without a Discourse account.

---

## Phase 5: User Story 3 - Review and decide an appeal independently (Priority: P1)

**Goal**: Route cases to eligible reviewers, prevent self-review, mask reviewer identities from parties, and record/apply reasoned outcomes.

**Independent Test**: Route a case to its category team when configured and otherwise to the appeals team; verify the original decision-maker cannot claim or decide it; then complete upheld, overturned, and modified outcomes with visible reasons and correct moderation effects, including re-queueing an overturned no-action report.

### Implementation for User Story 3

- [X] T021 [US3] Implement reviewer queue filtering and category/appeals-team routing with eligible-reviewer fallback in `app/services/appeals/route_case.rb` and `app/services/appeals/search_queue.rb`, persisting assignment changes and events while excluding the original decision-maker from available assignees.
- [X] T022 [US3] Implement reviewer queue, assignment, and case-detail endpoints in `app/controllers/appeals_controller.rb` and `app/serializers/appeal_reviewer_case_serializer.rb`, supporting status, decision-type, age, and pagination filters and rechecking team/category eligibility on every request.
- [X] T023 [US3] Implement reviewer conversation and decision rendering under the moderation-team identity in `app/serializers/appeal_submission_serializer.rb`, `app/serializers/appeal_reviewer_case_serializer.rb`, and `app/services/appeals/notify_case_parties.rb`, ensuring the original decision-maker identity is never exposed to parties.
- [X] T024 [US3] Implement reviewer decision validation, written reasons, outcome state transitions, and idempotent application through existing moderation domain services in `app/services/appeals/decide_case.rb` and `app/services/appeals/apply_outcome.rb`, supporting upheld, overturned, modified, restriction adjustment, content restoration, deleted-account non-restoration, and no-action report re-queue outcomes.
- [X] T025 [US3] Add retryable outcome-application processing and application-started/completed/failed events in `app/jobs/appeals/apply_outcome.rb` and `app/services/appeals/apply_outcome.rb`, keeping the case visibly pending until all required effects succeed and preventing duplicate effects on retry.
- [X] T026 [P] [US3] Build the reviewer queue, case timeline summary, assignment controls, shared reply composer, and outcome controls in `frontend/discourse/app/routes/review-appeals.js`, `frontend/discourse/app/routes/review-appeals/case.js`, and `frontend/discourse/app/components/appeal-review-controls.gjs`, showing pending application state and masking reviewer identities in party-visible content.

**Checkpoint**: Reviewers can independently route, assess, communicate, decide, and apply outcomes with enforced recusal and identity masking.

---

## Phase 6: User Story 4 - See and report appeal activity (Priority: P2)

**Goal**: Provide an anonymous public register plus administrator configuration, metrics, and CSV transparency export.

**Independent Test**: With completed appealed and unappealed decisions, verify public year/outcome filters return only the allowlisted anonymous fields, disabled register access returns not-found, admin metrics show all required aggregates, and the authorized CSV export matches the case-level register schema without private data.

### Implementation for User Story 4

- [X] T027 [US4] Add appeals enablement, moderation-reporting dependency, appeals group, category-routing, minimum-180-day window, and register-availability settings with specified defaults in `config/site_settings.yml` and their translated labels/descriptions in `config/locales/server.en.yml`; enqueue the idempotent historical case backfill when appeals are enabled.
- [X] T028 [US4] Implement the public register query, explicit anonymous projection, year/outcome filters, and paginated response in `app/controllers/appeals_controller.rb` and `app/serializers/public_appeal_entry_serializer.rb`, selecting only the fields defined by `contracts/appeals-api.md` and `data-model.md: Public appeal entry`.
- [X] T029 [P] [US4] Build the public appeal register page and year/outcome filters in `frontend/discourse/app/routes/appeal-register.js` and `frontend/discourse/app/components/appeal-register.gjs`, displaying case references, decision date/type, community rule, appealed status, outcome, and elapsed decision days without party or content details.
- [X] T030 [US4] Implement administrator metrics and date-range filtering in `app/controllers/admin/appeals_controller.rb` and `app/services/appeals/calculate_metrics.rb`, returning filed count, share overturned, median days to decision, and totals by decision type.
- [X] T031 [US4] Implement authorized, logged, queued CSV exports with case-level allowlisted rows and aggregate metric rows in `app/controllers/admin/appeals_controller.rb`, `app/services/appeals/build_export.rb`, and `app/jobs/appeals/export_cases.rb`, following the existing Discourse export job pattern.
- [X] T032 [P] [US4] Add the administrator metrics and export entry point to the existing admin reporting interface in `frontend/discourse/app/admin/reports/appeals.js` and `frontend/discourse/app/admin/reports/appeals.gjs`, showing generated metrics and export status without exposing case-private data.

**Checkpoint**: Public visitors see only anonymous register data, while administrators can configure appeals, review metrics, and request a protected export.

---

## Phase 7: User Story 5 - Preserve an accessible case record (Priority: P2)

**Goal**: Preserve evidence snapshots and chronological context, and let each participant download a case file that matches the authorized case record.

**Independent Test**: Add internal post/topic links, external links, uploads, replies, moderation history, assignments, and an outcome; edit or remove the linked post; then verify parties and reviewers retain the proper evidence/context and can download a case file with the permitted decision history and conversation.

### Implementation for User Story 5

- [X] T033 [P] [US5] Capture internal post/topic author, date, category, and text snapshots at evidence submission and apply existing upload authorization to file evidence in `app/services/appeals/add_evidence.rb` and `app/serializers/appeal_evidence_serializer.rb`, following `data-model.md: AppealEvidence.kind`, `AppealEvidence.upload_id`, `AppealEvidence.url`, and `AppealEvidence.snapshot`.
- [X] T034 [P] [US5] Build the chronological reviewer timeline from case events, linked reports, moderation actions, assignments, submissions, outcomes, and authorized review notes in `app/services/appeals/build_timeline.rb` and `app/serializers/appeal_reviewer_case_serializer.rb`, keeping internal notes out of party-visible conversation and downloads unless explicitly marked shareable.
- [X] T035 [P] [US5] Implement an authorized print-friendly HTML case-file download with decision history/reasons, evidence references, party-visible conversation, and outcome in `app/services/appeals/build_case_file.rb` and the file action in `app/controllers/appeals_controller.rb`; allow reviewer-only timeline material only for authorized reviewer downloads.
- [X] T036 [P] [US5] Add the configured out-of-court dispute-settlement information setting and expose its value on authorized case detail responses and the case page in `config/site_settings.yml`, `config/locales/server.en.yml`, `app/serializers/appeal_case_serializer.rb`, and `frontend/discourse/app/components/appeal-case-page.gjs`.
- [X] T037 [US5] Complete the accessible evidence, event timeline, and downloadable case-file presentation for member, accountless-party, and reviewer case views in `frontend/discourse/app/components/appeal-case-page.gjs`, `frontend/discourse/app/components/appeal-review-controls.gjs`, and `frontend/discourse/app/components/appeal-case-timeline.gjs`.

**Checkpoint**: Each authorized participant can inspect the preserved case record and obtain a comparable case file.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close privacy, localization, and query-efficiency requirements across all stories.

- [X] T038 [P] Add translated member, accountless, reviewer, public-register, and administrator strings for all appeal flows in `config/locales/client.en.yml` and complete translated server messages in `config/locales/server.en.yml`.
- [X] T039 Review party, reviewer, public-register, admin-export, and case-file serializers for explicit role-based field allowlists in `app/serializers/appeal_case_serializer.rb`, `app/serializers/appeal_reviewer_case_serializer.rb`, `app/serializers/public_appeal_entry_serializer.rb`, and `app/serializers/appeal_evidence_serializer.rb`; ensure credentials, private emails, original decision-maker identity, content, evidence, and conversation cannot leak through public/admin projections or logs.
- [X] T040 Add bounded pagination and query indexes for case queues, party lookup, public register, metrics, and export access patterns in `app/services/appeals/search_queue.rb`, `app/services/appeals/calculate_metrics.rb`, `app/services/appeals/build_export.rb`, and `db/migrate/<timestamp>_add_appeal_query_indexes.rb`.
- [X] T041 Reconcile implementation paths and end-to-end acceptance coverage with the scenarios documented in `specs/001-moderation-appeals/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes shared route roots and can start immediately.
- **Foundational (Phase 2)**: T002–T007 depend on the route namespace only where route authorization is integrated; they block all story work because they establish records and shared authorization.
- **User Stories (Phase 3+)**: All stories depend on the foundational phase. US1 establishes the signed-in case lifecycle. US2 and US3 extend the shared case conversation and may proceed in parallel after foundation, coordinating shared controller/serializer edits. US4 can proceed after foundation and the case projection fields are available. US5 depends on evidence submissions from US1 and reviewer/event history from US3.
- **Polish (Phase 8)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; provides the affected-member case and conversation lifecycle.
- **User Story 2 (P1)**: Starts after Phase 2; uses shared cases and conversations, with accountless verification and participation implemented in this phase.
- **User Story 3 (P1)**: Starts after Phase 2; uses shared case events/submissions and adds reviewer routing, decisions, and outcome application.
- **User Story 4 (P2)**: Starts after Phase 2; register rows derive from case data. Enabling appeals also connects to the US1 historical backfill service; metrics and exports require recorded appeal outcomes when those are present.
- **User Story 5 (P2)**: Requires evidence submission from US1 and case events/reviewer history from US3 to deliver the full case record.

### Within Each User Story

- Complete tasks in listed order unless marked `[P]` and explicitly independent.
- Case creation and endpoint services precede their frontend integrations.
- Reviewer decision/application services precede outcome controls and final case-file integration.
- Story completion is determined by its independent test criterion.

### Parallel Opportunities

- After T002, model files in T003–T006 are separable by entity groups, though their validations should be reconciled before completing Phase 2. T007 follows the model tasks because Guardian methods depend on those records.
- After Phase 2, US2 accountless verification and US3 reviewer routing can proceed in parallel, coordinating shared controller files.
- Within US1, T013 can proceed alongside backend services after endpoint shapes are agreed.
- Within US2, T020 can proceed alongside verification services after the contract response shape is agreed.
- Within US3, T026 can proceed alongside reviewer services after queue and decision payloads are agreed.
- Within US4, T029 and T032 can proceed in parallel with register/admin backend tasks.
- T038 can proceed in parallel with feature implementation once string keys are established; T039–T041 belong to final integration.

---

## Parallel Example: User Story 1

After the case endpoints and response fields are agreed, these separate-file tasks can be developed in parallel:

```text
T013 — Member My appeals and case page: frontend/discourse/app/routes/my-appeals.js, frontend/discourse/app/routes/my-appeals/case.js, frontend/discourse/app/components/appeal-case-page.gjs
T015 — Member case notifications: app/jobs/appeals/notify_member_case_party.rb, app/services/appeals/notify_member_case_parties.rb
```

## Parallel Example: User Story 2

After the accountless access response shape is agreed, the frontend and notification path can proceed separately:

```text
T019 — Accountless reply and outcome emails: app/services/appeals/join_case.rb, app/services/appeals/notify_accountless_case_parties.rb, app/jobs/appeals/notify_accountless_case_party.rb
T020 — Accountless access and conversation UI: frontend/discourse/app/routes/appeal-access.js, frontend/discourse/app/routes/appeal-access/case.js, frontend/discourse/app/components/appeal-access-form.gjs
```

## Parallel Example: User Story 3

Once queue and decision response shapes are established, reviewer UI and the retry worker can be implemented in separate files:

```text
T025 — Retryable outcome application worker: app/jobs/appeals/apply_outcome.rb, app/services/appeals/apply_outcome.rb
T026 — Reviewer queue and controls: frontend/discourse/app/routes/review-appeals.js, frontend/discourse/app/routes/review-appeals/case.js, frontend/discourse/app/components/appeal-review-controls.gjs
```

## Parallel Example: User Story 4

After the anonymous register fields and admin reporting contract are agreed, these separate UI tasks can be developed in parallel:

```text
T029 — Public register UI: frontend/discourse/app/routes/appeal-register.js, frontend/discourse/app/components/appeal-register.gjs
T032 — Admin reporting entry point: frontend/discourse/app/admin/reports/appeals.js, frontend/discourse/app/admin/reports/appeals.gjs
```

---

## Parallel Example: User Story 5

After US1 evidence and US3 event history are available, these separate tasks can proceed concurrently; final view integration follows them:

```text
T033 — Preserve evidence snapshots: app/services/appeals/add_evidence.rb, app/serializers/appeal_evidence_serializer.rb
T034 — Build reviewer timeline: app/services/appeals/build_timeline.rb, app/serializers/appeal_reviewer_case_serializer.rb
T035 — Build case-file download: app/services/appeals/build_case_file.rb, app/controllers/appeals_controller.rb
T036 — Expose dispute-settlement information: config/site_settings.yml, config/locales/server.en.yml, app/serializers/appeal_case_serializer.rb, frontend/discourse/app/components/appeal-case-page.gjs
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 to establish routes, durable cases, and shared authorization.
2. Complete Phase 3 to support decision-specific cases, filing, member access, and suspended-member appeal mode.
3. Validate US1 against its independent test criterion before expanding the MVP.

### Incremental Delivery

1. Add US2 accountless notice-submitter and representative access.
2. Add US3 independent reviewer routing, reasoned decisions, and retry-safe application.
3. Add US4 transparency register, configuration, metrics, and CSV export.
4. Add US5 complete preserved timeline and case-file download.
5. Complete cross-cutting privacy, accessibility, localization, and performance work.

### Parallel Team Strategy

1. Complete shared setup and foundational records/authorization first.
2. After Phase 2, assign US1, US2, US3, and US4 workstreams to separate owners, coordinating edits to shared controllers and serializers.
3. Start US5 after evidence submission and reviewer history contracts are stable.
4. Integrate and complete Phase 8 after the desired stories land.

## Notes

- `[P]` marks tasks that can proceed concurrently without modifying the same files or depending on incomplete work.
- `[US#]` maps each story task to the corresponding scenario in `spec.md`.
- Data-model citations point to canonical constraints; tasks do not duplicate the constraint prose.
- The suggested MVP is User Story 1 after the foundational phase.
