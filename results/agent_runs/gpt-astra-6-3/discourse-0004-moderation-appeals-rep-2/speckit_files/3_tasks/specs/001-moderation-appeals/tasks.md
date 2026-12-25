# Tasks: Moderation appeals

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/http.md](contracts/http.md) and [quickstart.md](quickstart.md). Source paths start at the repository root. Each field list following data-model.md maps directly to the named entity in that document, using snake_case for prose names. Apply its types, constraints, relationships and indexes. Migration filenames below are proposed.

## Phase 1: Setup

- [ ] T001 [P] Map existing action, statement and deferred message call sites in app/models/reviewable.rb, app/models/dsa_statement_of_record.rb and lib/dsa/appeal_instructions.rb to the capture sequence in research.md. Identify which paths must retain email fallback.
- [ ] T002 [P] Prepare synthetic two-year fixtures with multiple actions per member, missing history, linked notices and independent reviewers in spec/support/appeal_helpers.rb using quickstart.md.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Specify frozen-time setting gates, default values, dependency validation and rollback in spec/models/appeal_settings_spec.rb.
- [ ] T004 [P] Exercise concurrent allocation during resumable import, year rollover, late classification and missing provenance in spec/services/dsa/import_appeal_decisions_spec.rb.
- [ ] T005 Implement FR-01 settings and localized descriptions in config/site_settings.yml and config/locales/server.en.yml with admin authorization, reporting dependency and minimum-window validation. Gate activation on reconciliation and the plan's beta and general release schedule in lib/dsa/appeal_availability.rb.
- [ ] T006 Create decision, counter, reservation and notice association tables in db/migrate/20261223000100_create_appeal_decisions.rb and map app/models/appeal_decision.rb per data-model.md (AppealDecision.statement_id, AppealDecision.reference, AppealDecision.year, AppealDecision.ordinal, AppealDecision.decided_at, AppealDecision.filing_deadline, AppealDecision.type, AppealDecision.rule_id, AppealDecision.safe_label, AppealDecision.facts, AppealDecision.original_actor_id, AppealDecision.affected_user_id, AppealDecision.account_label, AppealDecision.reviewable_id, AppealDecision.action_id, AppealDecision.category_id, AppealDecision.post_id, AppealDecision.revision_snapshot, AppealDecision.restriction_identity, AppealDecision.restriction_start, AppealDecision.restriction_end, AppealDecision.delivery_contact, AppealDecision.notice_ids). Avoid Rails STI for decision type.
- [ ] T007 Add participation and routing tables in db/migrate/20261223000200_create_appeals.rb and associations in app/models/appeal_party.rb and app/models/appeal.rb per data-model.md (AppealParty.decision_id, AppealParty.role, AppealParty.user_id, AppealParty.email, Appeal.decision_id, Appeal.filed_at, Appeal.status, Appeal.routed_group_ids, Appeal.team_label, Appeal.assignee_id, Appeal.outcome, Appeal.reason, Appeal.reviewer_id, Appeal.resolved_at, Appeal.replacement_end, Appeal.application_state). Include routing membership rows.
- [ ] T008 Implement timeline recording and transactional delivery intents in app/models/appeal_event.rb and app/models/appeal_delivery.rb with schema in db/migrate/20261223000300_create_appeal_events.rb per data-model.md (AppealEvent.decision_id, AppealEvent.kind, AppealEvent.actor_id, AppealEvent.occurred_at, AppealEvent.audience, AppealEvent.payload, AppealEvent.source_key, AppealDelivery.event_id, AppealDelivery.recipient_id, AppealDelivery.channel, AppealDelivery.dispatch, AppealDelivery.provider_idempotency_key).
- [ ] T009 Implement serialized historical range reservation and transactional live numbering in app/services/dsa/allocate_appeal_reference.rb using data-model.md (AppealYearCounter.year, AppealYearCounter.ordinal) and the Decision and provenance ordering rules.
- [ ] T010 Capture pre-action context and private assets in app/models/reviewable.rb and lib/dsa/appeal_snapshot.rb per data-model.md (Snapshot.source_ids, Snapshot.author_display, Snapshot.posted_time, Snapshot.category, Snapshot.sanitized_cooked_body, Snapshot.captured_time). Persist only successful statements in app/models/dsa_statement_of_record.rb, seed parties and history, freeze deadlines and allow rule completion without renumbering.
- [ ] T011 Implement bounded restartable import and reconciliation in app/services/dsa/import_appeal_decisions.rb and lib/tasks/appeals.rake. Reconstruct provable history only, mark gaps unavailable and verify coverage including chat and unclassified statements before activation.
- [ ] T012 Wire lib/guardian/appeal_guardian.rb into lib/guardian.rb for live availability, first filing, pending participation, scoped reads and separate staff permissions. Default unimplemented grants and reviewer rights to denied.
- [ ] T013 Establish shared request handling in app/controllers/appeals/base_controller.rb for contracts/http.md authentication, CSRF, parameter filtering, private caching, localized safe errors and status codes.

**Checkpoint** Run foundational specs and verify stable references on a second import before starting stories.

## Phase 3: User Story 1 - Challenge a decision while suspended (P1, MVP)

**Goal** Let affected members reach and pursue each decision privately.

**Independent test** Use quickstart.md steps 2, 4 and 5 with a seeded team reply. Exercise all login methods, separate decisions, immutable evidence, draft recovery, notification links, deadline races and immediate session changes.

### Tests

- [ ] T014 [P] [US1] Cover My appeals, case, file, draft, uploads and submissions contracts including cross-case denial, redaction, private caching and stale writes in spec/requests/appeals_spec.rb.
- [ ] T015 [P] [US1] Test Unicode and item boundaries, concurrent filings, replay, draft revision races, historical cards and pending replies in spec/services/dsa/submit_appeal_spec.rb.
- [ ] T016 [P] [US1] Exercise restricted authentication, navigation, API isolation, logout, pending access and restoration in spec/system/appeals_spec.rb.
- [ ] T017 [P] [US1] Test quoted drafts, validation recovery, evidence, notifications and read-only rendering in frontend/discourse/tests/acceptance/appeals-test.js.
- [ ] T018 [P] [US1] Verify exact decision links, fixed deadlines, disabled and chat fallbacks in spec/lib/dsa/appeal_instructions_spec.rb.

### Implementation

- [ ] T019 [US1] Add db/migrate/20261223000400_create_appeal_messages.rb and app/models/appeal_draft.rb per data-model.md (AppealDraft.decision_id, AppealDraft.principal, AppealDraft.raw, AppealDraft.evidence_references, AppealDraft.revision, AppealDraft.updated_at). Include staged file ownership and request deduplication.
- [ ] T020 [US1] Map message and card validations in app/models/appeal_submission.rb and app/models/appeal_evidence.rb per data-model.md (AppealSubmission.appeal_id, AppealSubmission.party_id, AppealSubmission.reviewer_id, AppealSubmission.public_byline, AppealSubmission.timestamp, AppealSubmission.raw, AppealSubmission.cooked, AppealSubmission.request_id, AppealEvidence.submission_id, AppealEvidence.slot, AppealEvidence.kind, AppealEvidence.canonical_url, AppealEvidence.upload_id, AppealEvidence.snapshot, AppealEvidence.preview, AppealEvidence.availability).
- [ ] T021 [P] [US1] Resolve local topic and post URLs, historical hidden/deleted content and safe external previews in app/services/dsa/capture_appeal_evidence.rb. Enforce original visibility, exclude PMs and notes, preserve private assets and return correctable unavailable cards.
- [ ] T022 [P] [US1] Implement revision-aware saves and validated private file staging in app/services/dsa/save_appeal_draft.rb and app/services/dsa/stage_appeal_upload.rb. Expire only abandoned files in app/jobs/scheduled/clean_appeal_uploads.rb.
- [ ] T023 [US1] Implement locked, replay-safe first filing and replies in app/services/dsa/submit_appeal.rb. Recheck time and permissions, sanitize formatting, validate all evidence before commit, append events and delivery intents, and clear only the matching draft. Keep messages outside topics and search.
- [ ] T024 [US1] Build an allowlisted shared view in app/serializers/appeal_case_serializer.rb including FR-05 details, capabilities, ordered history, paginated thread, cards and progress. Centralize Article 21 links in lib/dsa/appeal_links.rb and strip official identities and metadata throughout.
- [ ] T025 [US1] Wire member and case routes in config/routes.rb and app/controllers/appeals/cases_controller.rb including scoped draft and upload reads/writes, submissions and escaped self-contained chronology then full thread in app/views/appeals/cases/file.html.erb.
- [ ] T026 [US1] Deliver linked member reply notifications idempotently in app/jobs/regular/deliver_appeal.rb and app/models/notification.rb. Carry committed decision IDs through deferred suspension, silence, hidden and removed messages into lib/dsa/appeal_instructions.rb and config/locales/server.en.yml.
- [ ] T027 [US1] Enforce live restricted sessions in lib/auth/default_current_user_provider.rb and app/controllers/application_controller.rb before permitting login. Allow only the plan's scoped resources, redirect other HTML, deny unrelated data and API access, suppress normal preloads and MessageBus, revoke or restore access on state change.
- [ ] T028 [US1] Share the eligibility predicate across password, code, passkey and social flows in app/controllers/session_controller.rb, app/controllers/users/omniauth_callbacks_controller.rb and lib/auth/result.rb. Preserve lifetime and clear access on logout.
- [ ] T029 [US1] Register My appeals and case routes in frontend/discourse/app/routes/app-route-map.js and implement restricted navigation, decision list, details, shared timeline, downloads and notification entry in frontend/discourse/app/components/appeal-case.gjs and frontend/discourse/app/templates/my-appeals.gjs.
- [ ] T030 [US1] Build FormKit submission and reply controls in frontend/discourse/app/components/appeal-composer.gjs with formatting, quotes, autosave, ordered uploads and links, privacy warning, localized errors, retry keys and decided state. Add responsive styles in app/assets/stylesheets/common/appeals.scss and translations in config/locales/client.en.yml.

## Phase 4: User Story 2 - Contest a notice outcome or represent a party (P1)

**Goal** Enable notice closure and case-specific mailbox participation.

**Independent test** Run quickstart.md step 3 with separate browsers. Verify reporter precedence, unrelated representative access, shared replies, failed and expired verification, isolation and digest limits.

### Tests

- [ ] T031 [P] [US2] Cover notice closure, reference shell, challenge and confirmation contracts, throttling, replay, expiry and restricted-session isolation in spec/requests/appeal_verifications_spec.rb.
- [ ] T032 [P] [US2] Test overlapping notice closures, deleted-account mail and cross-case digest coalescing in spec/jobs/deliver_appeal_spec.rb.
- [ ] T033 [P] [US2] Exercise PM confirmation, anonymous entry, language fallback and shared participation in frontend/discourse/tests/acceptance/appeals-verification-test.js.

### Implementation

- [ ] T034 [US2] Add db/migrate/20261223000500_create_appeal_grants.rb and app/models/appeal_grant.rb per data-model.md (AppealGrant.party_id, AppealGrant.browser_token_digest, AppealGrant.expiry, AppealGrant.revocation, AppealDigest.last_sent_time, AppealDigest.unread_cursor).
- [ ] T035 [US2] Implement PM authorization, local content_url matching, sorted locks and single closure in app/services/dsa/close_appeal_notices.rb. Create completed notice reviewable and No action statement, exclude from violation processing in app/models/dsa_statement_of_record.rb and link reporters for all notice outcomes.
- [ ] T036 [US2] Share the Redis challenge mechanism in app/models/dsa/notice_verification.rb and app/services/dsa/verify_appeal_email.rb. Apply contract purpose, reference, mailbox, rate and attempt bounds, atomic consumption, role deduplication and join events.
- [ ] T037 [US2] Implement shell, request, confirmation and notice endpoints in config/routes.rb, app/controllers/appeals/verifications_controller.rb and app/controllers/appeals/notice_decisions_controller.rb. Resolve secure scoped cookies in lib/guardian/appeal_guardian.rb without expanding suspended access and revoke on logout in app/controllers/session_controller.rb.
- [ ] T038 [US2] Send verification, reporter outcome and deletion reference mail in app/mailers/appeal_mailer.rb and config/locales/server.en.yml. Serialize hourly mailbox digests with case links across cases in app/jobs/regular/deliver_appeal.rb.
- [ ] T039 [US2] Add PM target and notice confirmation in frontend/discourse/app/components/appeal-notice-decision.gjs and reference/direct-link verification in frontend/discourse/app/components/appeal-verification.gjs. Mount in PM and case templates via frontend/discourse/app/routes/app-route-map.js, warn about shared access before joining and localize via config/locales/client.en.yml and app/controllers/appeals/base_controller.rb.

## Phase 5: User Story 3 - Review independently and apply the result (P1)

**Goal** Route cases to independent reviewers and carry confirmed outcomes through to audited effects.

**Independent test** Seed pending cases and run quickstart.md step 6. Verify actor exclusion, rerouting, team replies, one outcome and effect under races, and visible conflict and retry states.

### Tests

- [ ] T040 [P] [US3] Cover queue, detail, profile, claim, reassignment and decision contracts including membership loss, original admin exclusion and shared download parity in spec/requests/review_appeals_spec.rb.
- [ ] T041 [P] [US3] Exercise every FR-17 matrix cell, stale assignment, confirmation, reason, end dates and concurrent resolution in spec/services/dsa/decide_appeal_spec.rb.
- [ ] T042 [P] [US3] Test replay, departed actors, expiry, supersession, retry cutoff, audit and independent outcome delivery in spec/jobs/apply_appeal_spec.rb.
- [ ] T043 [P] [US3] Test filters, timeline, team bylines, reassignment, confirmation and failure visibility in frontend/discourse/tests/acceptance/appeals-review-test.js.

### Implementation

- [ ] T044 [US3] Add durable work records in db/migrate/20261223000600_create_appeal_applications.rb and app/models/appeal_application.rb per data-model.md (AppealApplication.appeal_id, AppealApplication.action_key, AppealApplication.attempts, AppealApplication.next_attempt, AppealApplication.first_attempt, AppealApplication.error_code, AppealApplication.completion).
- [ ] T045 [US3] Route on filing and membership changes in app/services/dsa/route_appeal.rb and app/services/dsa/submit_appeal.rb. Apply captured category, fallback and unstaffed rules, refresh existing pending cases and enforce live independence and explicit assignment in lib/guardian/appeal_guardian.rb. Block uncertain provenance until verified from logs.
- [ ] T046 [US3] Implement locked claim, reassignment and eligibility-loss transitions in app/services/dsa/assign_appeal.rb. Record staff changes through lib/staff_action_logger.rb and enable scoped team replies in app/services/dsa/submit_appeal.rb.
- [ ] T047 [US3] Implement confirmed idempotent resolution in app/services/dsa/decide_appeal.rb with locked authority and FR-17 validation, frozen conversation, audit, application and immediate per-party outcome intents. Bypass digests in app/jobs/regular/deliver_appeal.rb.
- [ ] T048 [P] [US3] Implement system-run post recovery, hiding, unhiding and linked staff-only re-review in app/services/dsa/apply_post_appeal.rb per plan.md.
- [ ] T049 [P] [US3] Implement matching sanction removal, shortening and expiry scheduling, expired reversal history and one deletion reversal invitation in app/services/dsa/apply_account_appeal.rb.
- [ ] T050 [US3] Dispatch after commit in app/jobs/regular/apply_appeal.rb. Lock work and target, check original identity, handle uphold and conflict, commit effects with completion and reviewer-context logs, and recover delayed applications and deliveries in app/jobs/scheduled/recover_appeals.rb with FR-18 escalation.
- [ ] T051 [US3] Expose scoped indexed queue filters, cursor, full internal history, eligible actions and commands in config/routes.rb, app/controllers/review_appeals_controller.rb and app/serializers/review_appeal_serializer.rb. Add admin-only related cases in app/controllers/admin/users_controller.rb.
- [ ] T052 [US3] Wire Review → Appeals in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/components/review-appeals.gjs with filters, internal timeline, shared cards, replies, assignment, constrained outcome confirmation and progress. Add admin profile links and failure alerts in frontend/discourse/admin/components/admin-user-appeals.gjs and strings in config/locales/client.en.yml.

## Phase 6: User Story 4 - Account for decisions publicly (P2)

**Goal** Reconcile safe public rows with private annual reporting.

**Independent test** Run quickstart.md step 7 with seeded cross-year cases. Expect four rows, three filings, half overturned and a four-day median. Disable publication and repeat admin reads.

### Tests

- [ ] T053 [P] [US4] Test register, CSV and dashboard contracts, publication and role checks, exact columns, zero decisions and type reconciliation in spec/requests/appeal_reports_spec.rb.
- [ ] T054 [P] [US4] Test anonymous pagination, year and outcome filters and admin-only reporting controls in frontend/discourse/tests/acceptance/appeals-report-test.js.

### Implementation

- [ ] T055 [US4] Build the non-chat decision left join and explicit safe projection in lib/dsa/appeal_report.rb. Apply research.md cohort math, blank results, controlled labels, exact medians, overall and type aggregates and contract cursor ordering.
- [ ] T056 [US4] Register routes in config/routes.rb and enforce publication before retrieval in app/controllers/appeals/register_controller.rb. Independently authorize annual JSON and streamed spreadsheet-safe CSV in app/controllers/admin/appeal_reports_controller.rb.
- [ ] T057 [US4] Mount public filters and rows in frontend/discourse/app/routes/app-route-map.js and frontend/discourse/app/templates/appeals/register.gjs and annual dashboard and export in frontend/discourse/admin/components/appeal-report.gjs with config/locales/client.en.yml translations.

## Phase 7: Polish and cross-cutting concerns

- [ ] T058 [P] Add the general availability opt-in prompt for eligible configured admins in frontend/discourse/admin/components/appeal-availability.gjs and config/locales/client.en.yml. Verify disabling preserves records, completes committed work and restores email.
- [ ] T059 [P] Check EXPLAIN and query counts for multi-year and long-thread fixtures in spec/requests/appeals_spec.rb and spec/requests/appeal_reports_spec.rb. Verify bounded import, preloading, pagination and export memory.
- [ ] T060 [P] Add text-free operational counters and mature monthly filing cohort measurements in lib/dsa/appeal_metrics.rb. Document writer drain, reconciliation, rollback, backlog monitoring, persona walkthroughs and SC-01–05 measurement including zero baseline in specs/001-moderation-appeals/quickstart.md.
- [ ] T061 Audit changed model payloads against frontend/discourse/app/models/notification.ts and corresponding Fields and type tests wherever affected. Check localization, keyboard and mobile flows, safe downloads and identity redaction across roles using spec/system/appeals_spec.rb.
- [ ] T062 Run migrations and checks in specs/001-moderation-appeals/quickstart.md plus every additional spec named above, Appeals QUnit modules and bin/lint --fix on changed implementation files. Rerun affected suites after fixes and record results separately from future partner measurements.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish is the delivery order. US2 and US3 share US1 participation. US3 routing can use seeded parties while US2 proceeds, but complete US2 before end-to-end No action and mailbox delivery checks. US4 can use seeded decisions after foundation and needs US3 for live reconciliation. Serialize shared routes, locales, Guardian and delivery edits. Within each phase write tests first, then complete persistence, services, endpoints and UI in order unless marked parallel.

## Parallel examples

- US1 runs T014–T018 together, then T021 alongside T022 after T020.
- US2 runs T031–T033 together against the HTTP contract.
- US3 runs T040–T043 together and splits T048 and T049 after T047.
- US4 runs T053 and T054 together with the same cohort expectations.

## Implementation strategy

Validate US1 first on a disposable site with seeded replies. Keep production exposure off through mailbox and independent review integration. Validate each story checkpoint separately, reconcile reporting and complete release checks before staged opt-in. Use the settings rollback without deleting history or resetting numbering.
