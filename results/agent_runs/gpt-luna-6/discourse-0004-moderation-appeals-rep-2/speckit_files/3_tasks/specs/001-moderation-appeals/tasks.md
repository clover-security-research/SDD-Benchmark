---
description: "Task list for the Moderation Appeals feature"
---

# Tasks: Moderation Appeals

**Input**: Design documents from `/specs/001-moderation-appeals/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/appeals-api.md`, `quickstart.md`

**Tests**: Included because the feature specification defines independent testing scenarios and `quickstart.md` calls for backend and frontend coverage.

**Organization**: Tasks are grouped by user story in specification priority order. Each phase includes its own independent test criterion.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches separate files and has no unfinished dependencies.
- **[Story]**: User story from `spec.md`; setup, foundational, and polish tasks have no story label.
- Paths follow the Discourse core layout documented in `plan.md`.

## Phase 1: Setup (Shared Configuration)

**Purpose**: Establish the feature's site configuration and HTTP entry points.

- [ ] T001 [P] Add typed appeal enablement, team, category-routing, minimum-180-day appeal-period, public-register, and dispute-resolution settings in `config/site_settings.yml`.
- [ ] T002 [P] Add party, reviewer, register, and admin export route declarations in `config/routes.rb` following `specs/001-moderation-appeals/contracts/appeals-api.md`.
- [ ] T003 [P] Add English labels and descriptions for appeal settings and core navigation in `config/locales/server.en.yml` and `config/locales/client.en.yml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Provide the feature gate and shared authorization boundary used by all story endpoints.

- [ ] T004 [P] Implement the shared DSA-reporting-and-appeals feature gate in `app/services/appeals/feature_enabled.rb`, honoring the defaults in `specs/001-moderation-appeals/research.md`.
- [ ] T005 [P] Implement case access and reviewer eligibility checks in `app/policies/appeal_case_policy.rb`, returning the same not-found result for unknown and unauthorized case references as specified in `specs/001-moderation-appeals/contracts/appeals-api.md`.
- [ ] T006 Add shared party-safe and reviewer serializers in `app/serializers/appeal_case_serializer.rb` and `app/serializers/reviewer_appeal_case_serializer.rb`, keeping reviewer identity and internal notes out of party responses.

**Checkpoint**: Feature configuration, route entry points, feature gating, and server-side case authorization are available.

---

## Phase 3: User Story 1 - Appeal a moderation decision (Priority: P1)

**Goal**: Give affected members a durable case for each eligible moderation decision and a way to file and follow an appeal.

**Independent Test**: Record an eligible explained decision, open its linked case as the affected member, file an appeal with evidence, and verify a reviewer can read and decide that case without another case or workflow.

### Tests for User Story 1

- [ ] T007 [P] [US1] Add model and capture-service coverage for eligible decision snapshots, unique references, and idempotent capture in `spec/models/moderation_decision_spec.rb` and `spec/services/appeals/capture_decision_spec.rb`.
- [ ] T008 [P] [US1] Add request coverage for My appeals, case reads, filing-window boundaries, and party-safe responses in `spec/requests/my_appeals_controller_spec.rb` and `spec/requests/appeals_controller_spec.rb`.
- [ ] T009 [P] [US1] Add member journey coverage for My appeals, case details, and filing validation in `frontend/discourse/tests/acceptance/appeals-test.js`.

### Implementation for User Story 1

- [ ] T010 [US1] Create `db/migrate/20261222000001_create_moderation_decisions.rb`, `app/models/moderation_decision.rb`, and `app/models/appeal_reference_sequence.rb`; implement `AppealReferenceSequence.year` and `AppealReferenceSequence.next_number` plus the canonical definitions for `ModerationDecision.id`, `ModerationDecision.reference`, `ModerationDecision.decision_year`, `ModerationDecision.yearly_sequence`, `ModerationDecision.decision_type`, `ModerationDecision.decided_at`, `ModerationDecision.source_type`, `ModerationDecision.source_id`, `ModerationDecision.user_history_id`, `ModerationDecision.reviewable_id`, `ModerationDecision.notice_id`, `ModerationDecision.affected_user_id`, `ModerationDecision.post_id`, `ModerationDecision.topic_id`, `ModerationDecision.category_id`, `ModerationDecision.rule_snapshot`, `ModerationDecision.facts_snapshot`, `ModerationDecision.reason_snapshot`, `ModerationDecision.content_snapshot`, `ModerationDecision.original_actor_id`, and `ModerationDecision.restriction_ends_at` from `specs/001-moderation-appeals/data-model.md`.
- [ ] T011 [US1] Create `db/migrate/20261222000002_create_appeal_cases_and_submissions.rb`, `app/models/appeal_case.rb`, and `app/models/appeal_submission.rb`; implement `AppealCase.moderation_decision_id`, `AppealCase.status`, `AppealCase.filed_at`, `AppealCase.appeal_deadline_at`, `AppealCase.review_group_id`, `AppealCase.assigned_reviewer_id`, `AppealCase.first_response_at`, `AppealCase.decided_at`, `AppealCase.outcome_type`, `AppealCase.outcome_reason`, `AppealCase.application_status`, `AppealCase.application_error`, `AppealCase.applied_at`, `AppealSubmission.appeal_case_id`, `AppealSubmission.appeal_party_id`, `AppealSubmission.author_user_id`, `AppealSubmission.kind`, `AppealSubmission.body`, and `AppealSubmission.submitted_at` according to `specs/001-moderation-appeals/data-model.md`.
- [ ] T012 [US1] Implement immutable decision capture, yearly reference allocation, and source adapters for moderation actions in `app/services/appeals/capture_decision.rb`, `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb`, `app/models/reviewable_user.rb`, `app/models/reviewable_queued_post.rb`, `app/services/user_suspender.rb`, `app/services/user_silencer.rb`, and `app/services/staff_action_logger.rb`.
- [ ] T013 [US1] Implement bounded, resumable legacy decision enrollment in `app/jobs/appeals/enroll_legacy_decisions.rb`, excluding decisions without explanations and making retries idempotent.
- [ ] T014 [US1] Implement appeal filing, deadline validation, conversation pagination, and the `GET /my/appeals`, `GET /appeals/:reference`, and `POST /appeals/:reference/submissions` actions in `app/services/appeals/file_appeal.rb`, `app/controllers/my_appeals_controller.rb`, and `app/controllers/appeals_controller.rb`.
- [ ] T015 [US1] Implement My appeals and the party case timeline, including separate cases per decision, deadlines, filing state, and form validation, in `frontend/discourse/app/routes/my-appeals.js`, `frontend/discourse/app/routes/appeal.js`, `frontend/discourse/app/components/appeal-case.gjs`, and `frontend/discourse/app/components/appeal-submission-form.gjs`.
- [ ] T016 [US1] Add case references and appeal links to eligible decision messages while retaining existing email instructions when appeals are disabled in `app/serializers/user_history_serializer.rb`, `app/serializers/reviewable_serializer.rb`, and `app/models/dsa/notice.rb`.

**Checkpoint**: Affected members can find, open, and file a distinct appeal for an eligible decision within its appeal period.

---

## Phase 4: User Story 2 - Appeal while suspended (Priority: P1)

**Goal**: Let suspended members authenticate and use appeal pages while keeping other site areas unavailable.

**Independent Test**: Sign in as a suspended member with an appealable decision, file or reply to a case, and verify attempts to visit other site areas return to My appeals; verify the exception ends when suspension/access eligibility ends or the member signs out.

### Tests for User Story 2

- [ ] T017 [P] [US2] Add request and authentication coverage for the appeals-only session, allowlisted endpoints, termination conditions, and denied non-appeal actions in `spec/requests/suspended_appeals_access_spec.rb`.
- [ ] T018 [P] [US2] Add frontend coverage for suspended-member entry, redirect boundaries, and appeal-only navigation in `frontend/discourse/tests/acceptance/suspended-appeals-test.js`.

### Implementation for User Story 2

- [ ] T019 [US2] Implement the server-side appeals-only access grant and route gate after local and OAuth authentication in `app/services/appeals/suspended_access.rb`, `app/controllers/session_controller.rb`, `app/controllers/users/omniauth_callbacks_controller.rb`, and `app/controllers/application_controller.rb`; expire access on sign-out, unsuspension, and loss of all in-window decisions.
- [ ] T020 [US2] Add private per-case drafts and their `GET`/`PUT` endpoints in `db/migrate/20261222000003_create_appeal_drafts.rb`, `app/models/appeal_draft.rb`, `app/controllers/appeal_drafts_controller.rb`, and `app/services/appeals/save_draft.rb`; implement `AppealDraft.body` and `AppealDraft.updated_at` as author-private mutable draft fields per `specs/001-moderation-appeals/data-model.md`, keeping drafts out of shared timelines until submission.
- [ ] T021 [US2] Implement suspended-member appeal navigation, draft save/resume, and appeal-only route handling in `frontend/discourse/app/routes/my-appeals.js`, `frontend/discourse/app/routes/appeal.js`, and `frontend/discourse/app/components/appeal-draft-editor.gjs`.

**Checkpoint**: A suspended member can use appeal routes after normal authentication, while server authorization continues to deny unrelated site operations.

---

## Phase 5: User Story 3 - Contest a notice outcome or join as a representative (Priority: P1)

**Goal**: Let notice submitters contest notice outcomes and let verified representatives join a shared case.

**Independent Test**: Resolve a notice with no action, verify the submitter can access and appeal by email code, then use a separate case reference and verified email to join another case as a representative.

### Tests for User Story 3

- [ ] T022 [P] [US3] Add coverage for notice no-action decision capture, email-code attempts/expiry, notice-submitter matching, representative admission, and 30-day grant expiry in `spec/services/appeals/verify_case_access_spec.rb` and `spec/requests/appeal_access_codes_controller_spec.rb`.
- [ ] T023 [P] [US3] Add accountless party journey coverage for verification, joining, and shared conversation access in `frontend/discourse/tests/acceptance/appeal-accountless-access-test.js`.

### Implementation for User Story 3

- [ ] T024 [US3] Capture explained no-action notice resolutions and link the submitter to the resulting case in `app/models/dsa/notice.rb` and `app/services/appeals/capture_notice_decision.rb`.
- [ ] T025 [US3] Create `db/migrate/20261222000004_create_appeal_parties_and_access_grants.rb`, `app/models/appeal_party.rb`, and `app/models/appeal_access_grant.rb`; implement `AppealParty.appeal_case_id`, `AppealParty.user_id`, `AppealParty.email`, `AppealParty.role`, `AppealParty.verified_at`, `AppealParty.joined_at`, `AppealParty.last_notified_at`, `AppealAccessGrant.token_digest`, `AppealAccessGrant.appeal_party_id`, `AppealAccessGrant.expires_at`, and `AppealAccessGrant.revoked_at` from `specs/001-moderation-appeals/data-model.md`, including case-scoped uniqueness and verified-party access rules.
- [ ] T026 [US3] Implement `AppealAccessChallenge.case_reference`, `AppealAccessChallenge.normalized_email`, `AppealAccessChallenge.code`, `AppealAccessChallenge.attempt_limit`, and `AppealAccessChallenge.expires_at` as short-lived verification state in Redis; implement six-digit email codes, rate limiting, secure verification, grant-cookie issuance/revocation, and notice-submitter-versus-representative matching in `app/services/appeals/request_access_code.rb`, `app/services/appeals/verify_access_code.rb`, `app/controllers/appeal_access_codes_controller.rb`, and `app/controllers/appeal_parties_controller.rb` according to `specs/001-moderation-appeals/data-model.md`.
- [ ] T027 [US3] Add accountless verification and representative join pages using the case reference and verified email in `frontend/discourse/app/routes/appeal-access.js`, `frontend/discourse/app/components/appeal-access-code-form.gjs`, and `frontend/discourse/app/components/appeal-join-form.gjs`.

**Checkpoint**: Notice submitters and representatives can join only after case-scoped email verification and participate in the same conversation.

---

## Phase 6: User Story 4 - Review and decide an appeal (Priority: P1)

**Goal**: Route cases to qualified reviewers, preserve reviewer independence, communicate team-attributed decisions, and apply supported outcomes.

**Independent Test**: File an appeal routed to a category moderation team, exclude the original decision-maker from assignment, exchange a team-attributed message, and decide supported outcomes with reasons while confirming applied or pending status.

### Tests for User Story 4

- [ ] T028 [P] [US4] Add service coverage for category/fallback routing, reviewer eligibility, original-actor exclusion, outcome validation, and idempotent application in `spec/services/appeals/route_case_spec.rb` and `spec/services/appeals/apply_outcome_spec.rb`.
- [ ] T029 [P] [US4] Add reviewer request coverage for queue filters, assignments, team-attributed messages, status updates, outcome reasons, and party-safe serializers in `spec/requests/review_appeals_controller_spec.rb`.
- [ ] T030 [P] [US4] Add reviewer queue, decision, pending-application, and party notification UI coverage in `frontend/discourse/tests/acceptance/review-appeals-test.js`.

### Implementation for User Story 4

- [ ] T031 [US4] Implement category-team routing, appeals-team fallback, reviewer assignment eligibility, reassignment history, and the original-decision-maker exclusion in `app/services/appeals/route_case.rb` and `app/services/appeals/assign_reviewer.rb`.
- [ ] T032 [US4] Implement the paginated reviewer queue and authorized reviewer timeline endpoints with status, decision type, age, category, and team filters in `app/controllers/review_appeals_controller.rb` and `app/serializers/reviewer_appeal_case_serializer.rb`.
- [ ] T033 [US4] Implement reviewer messages, status updates after the 14-day target, and outcome decisions requiring a reason in `app/controllers/review_appeal_submissions_controller.rb`, `app/controllers/review_appeal_decisions_controller.rb`, `app/services/appeals/record_review_message.rb`, and `app/services/appeals/decide_case.rb`.
- [ ] T034 [US4] Implement `AppealOutcome.type`, `AppealOutcome.reason`, `AppealOutcome.reviewer`, `AppealOutcome.decided_at`, `AppealOutcome.application_status`, and `AppealOutcome.applied_at` on the case or as its immutable outcome record according to `specs/001-moderation-appeals/data-model.md`; apply supported overturn/modify actions through existing moderation services and persist retryable application state in `app/services/appeals/apply_outcome.rb` and `app/jobs/appeals/apply_outcome.rb`, including re-registration invitations without restoring deleted accounts.
- [ ] T035 [US4] Send member notifications and hourly-coalesced accountless email digests for reviewer messages and decisions in `app/jobs/appeals/notify_parties.rb`, `app/mailers/appeal_mailer.rb`, and `app/services/appeals/party_notification.rb`.
- [ ] T036 [US4] Implement reviewer queue, assignment, timeline, message, status-update, and outcome controls with team attribution in `frontend/discourse/app/routes/review-appeals.js`, `frontend/discourse/app/routes/review-appeal.js`, and `frontend/discourse/app/components/review-appeal-decision-form.gjs`.

**Checkpoint**: Qualified reviewers can independently decide appeals, parties see team-attributed reasons and application state, and failures remain pending for retry with staff notification.

---

## Phase 7: User Story 5 - Review evidence and keep a case record (Priority: P2)

**Goal**: Keep shared evidence stable and available, and let parties download their case history.

**Independent Test**: Submit forum evidence, an external link, and an upload; verify party and reviewer views match after source content changes, then download the party-visible case file.

### Tests for User Story 5

- [ ] T037 [P] [US5] Add coverage for immutable forum snapshots, unavailable sources, external-link validation, upload authorization, evidence limits, and case-file contents in `spec/services/appeals/capture_evidence_spec.rb` and `spec/requests/appeal_evidence_controller_spec.rb`.
- [ ] T038 [P] [US5] Add frontend coverage for evidence submission, shared evidence rendering, upload download, and case-file download in `frontend/discourse/tests/acceptance/appeal-evidence-test.js`.

### Implementation for User Story 5

- [ ] T039 [US5] Create `db/migrate/20261222000005_create_appeal_evidence.rb` and `app/models/appeal_evidence.rb`; represent the constrained `AppealEvidence.forum_snapshot`, `AppealEvidence.external_link`, and `AppealEvidence.upload` item types defined in `specs/001-moderation-appeals/data-model.md`, including the initial-appeal item limit.
- [ ] T040 [US5] Implement immutable forum post/topic snapshots, safe retained external URLs without server-side fetching, upload references, and fresh case authorization for evidence reads in `app/services/appeals/capture_evidence.rb`, `app/services/appeals/attach_upload.rb`, and `app/controllers/appeal_evidence_controller.rb`.
- [ ] T041 [US5] Implement party/reviewer evidence display and case-file download containing the caller's authorized decision history and conversation in `app/controllers/appeal_downloads_controller.rb`, `app/serializers/appeal_case_file_serializer.rb`, and `frontend/discourse/app/components/appeal-evidence-list.gjs`.

**Checkpoint**: Authorized parties and reviewers see the same durable evidence, and case downloads respect each caller's visibility.

---

## Phase 8: User Story 6 - See appeal transparency information (Priority: P2)

**Goal**: Publish a privacy-safe register and let administrators export the same data as CSV.

**Independent Test**: Create appealed and unappealed decisions across years, filter the public register by year and outcome, and confirm an administrator CSV contains the same fields and rows without identities or content.

### Tests for User Story 6

- [ ] T042 [P] [US6] Add query, request, privacy, filtering, and CSV parity coverage in `spec/requests/appeal_register_controller_spec.rb` and `spec/services/appeals/register_query_spec.rb`.
- [ ] T043 [P] [US6] Add public register and administrator export UI coverage in `frontend/discourse/tests/acceptance/appeal-register-test.js`.

### Implementation for User Story 6

- [ ] T044 [US6] Implement a dedicated paginated register query and serializer exposing only the fields in FR-023 in `app/services/appeals/register_query.rb` and `app/serializers/appeal_register_entry_serializer.rb`.
- [ ] T045 [US6] Implement public year/outcome filtering and administrator CSV export from the same register projection in `app/controllers/appeal_register_controller.rb` and `app/controllers/admin/appeal_register_controller.rb`.
- [ ] T046 [US6] Implement the public appeal register, year/outcome filters, and admin export action in `frontend/discourse/app/routes/appeal-register.js` and `frontend/discourse/app/components/appeal-register-table.gjs`.

**Checkpoint**: Visitors can inspect only privacy-safe register fields, and administrator exports match the register projection.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Validate operational behavior and close cross-story gaps.

- [ ] T047 [P] Add indexed paginated case/register query paths and bounded batch processing for decision enrollment in `db/migrate/20261222000006_add_appeal_query_indexes.rb` and `app/jobs/appeals/enroll_legacy_decisions.rb`.
- [ ] T048 [P] Add generated admin configuration help and dispute-resolution link display for relevant party case pages in `config/locales/server.en.yml`, `frontend/discourse/app/components/appeal-case.gjs`, and `frontend/discourse/app/components/appeal-dispute-resolution-links.gjs`.
- [ ] T049 Run the backend and frontend validation scenarios in `specs/001-moderation-appeals/quickstart.md` and update that file with the final implemented paths and commands.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; settings, routes, and translations can be prepared in parallel.
- **Foundational (Phase 2)**: Depends on route/configuration setup and blocks story endpoints until feature gating and authorization are in place.
- **User stories (Phases 3–8)**: Start after Phase 2 and follow the dependency graph below. Test tasks within each phase precede that story's implementation.
- **Polish (Phase 9)**: Depends on all stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; supplies decision/case records and member filing used by later workflows.
- **US2 (P1)**: Depends on US1 case and filing routes; adds the suspended-member access exception and private drafts.
- **US3 (P1)**: Depends on US1 case records; adds notice submitters, representatives, and accountless access.
- **US4 (P1)**: Depends on US1 cases/submissions and US3 party identities to route, review, and notify all case parties.
- **US5 (P2)**: Depends on US1 submissions and US3 party access; adds durable evidence and case-file export.
- **US6 (P2)**: Depends on US1 decision and case records; its public projection remains isolated from party/reviewer serializers.

### Parallel Opportunities

- Setup tasks T001–T003 can proceed in parallel across settings, routes, and translations.
- Story test tasks marked `[P]` can be authored in parallel because they use separate test files.
- After US1, US2, US3, and US6 can be implemented in parallel by separate owners; US4 and US5 begin when their stated party/submission dependencies are ready.
- US4 routing, reviewer endpoints, notification work, and reviewer UI touch separate files; sequence them after routing/service contracts are established.
- US5 evidence tests and frontend tests can proceed in parallel; evidence persistence and capture service remain ordered.

### Parallel Example: User Story 1

```text
Task T007: Add model and capture-service coverage in spec/models/moderation_decision_spec.rb and spec/services/appeals/capture_decision_spec.rb
Task T008: Add request coverage in spec/requests/my_appeals_controller_spec.rb and spec/requests/appeals_controller_spec.rb
Task T009: Add member journey coverage in frontend/discourse/tests/acceptance/appeals-test.js
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 decision capture, case listing, filing, and member case experience.
3. Validate US1 independently using its backend and frontend test tasks and the corresponding quickstart journey.
4. Deliver the core member appeal workflow before adding accountless, reviewer, evidence-export, and register increments.

### Incremental Delivery

1. Add US2 for suspended members and private drafts.
2. Add US3 for notice submitters and representatives.
3. Add US4 for reviewer routing, decisions, outcomes, and notifications.
4. Add US5 for durable shared evidence and case files.
5. Add US6 for public transparency and CSV export.
6. Complete cross-cutting query, settings-help, and quickstart validation tasks.

## Notes

- Every task has a checkbox, sequential ID, applicable parallel/story labels, and concrete repository paths.
- Data-model field constraints are referenced by exact `Entity.field` names in the implementing persistence/model tasks.
- The feature gate and `AppealCasePolicy` are server-side prerequisites; frontend route visibility does not grant access.
- Public register responses and CSV use a separate projection from private case serializers.
