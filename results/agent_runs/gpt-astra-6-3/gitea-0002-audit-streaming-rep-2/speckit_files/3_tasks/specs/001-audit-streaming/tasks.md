# Tasks: Audit Log & Compliance Streaming

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md) and [contracts/interfaces.md](contracts/interfaces.md). Paths are repository-relative. Proposed new files sit beside existing implementations. [P] marks independent work within the groups below.

## Phase 1 — Setup

Establish implementation boundaries and validation fixtures.

- [ ] T001 [P] Map privileged entry points to outcome owners, transaction boundaries and external effects in tests/integration/audit_matrix_test.go using plan.md §2 and existing services/audit/ conventions.
- [ ] T002 [P] Prepare synthetic principals, two organizations, controlled time and fault injection helpers in tests/integration/audit_fixture_test.go following quickstart.md.

## Phase 2 — Foundational prerequisites

Complete before any story. Keep activation gated until capture is wired.

- [ ] T003 [P] Load the independent default-off switch and operator-only witness configuration in modules/setting/audit.go and custom/conf/app.example.ini.
- [ ] T004 [P] Register separate portable XORM tables and indexes without live-object cascades in models/audit/compliance.go. Implement locked allocation and rollback per data-model.md State.mode, State.generation, State.last covered UTC, State.committed sequence, State.policy revision and State.active epoch.
- [ ] T005 [P] Implement authenticated append-if-next, immutable resolution and ordered independent reads in services/audit/witness.go per contracts/interfaces.md, transmitting only commitments and sequence metadata.
- [ ] T006 Implement immutable indexed storage and versioned canonical encoding in models/audit/event.go per data-model.md Event.sequence, Event.UUID, Event.server occurrence time, Event.operation ID, Event.action, Event.privileged flag, Event.outcome, Event.origin, Event.IP, Event.actor kind, Event.stable ID, Event.credential ID, Event.owner, Event.initiator, Event.impersonator, Event.service designation snapshot, Event.target type, Event.target ID, Event.historical organization ID, Event.safe parameters, Event.before/after fields and Event.reason code.
- [ ] T007 Implement SHA-256 predecessor linking and witnessed boundaries in services/audit/epoch.go per data-model.md Epoch.start/end sequence, Epoch.coverage status, Epoch.predecessor commitment and Epoch.externally stored boundaries.
- [ ] T008 Stage durable operation IDs, witness heads under lock, finalize from transaction markers and reconcile crashes before writes in services/audit/commit.go and routers/init.go. Block unresolved proposals for independent review.
- [ ] T009 Centralize live role, scope, token permission, CSRF and mode checks plus safe contract errors in services/audit/access.go and routers/api/v1/audit/access.go. Require accountable control recording for authenticated decisions.

## Phase 3 — User Story 1 — Reconstruct privileged activity safely (P1, MVP)

**Independent check** — Compare visibility, membership and secret changes with the operation ledger. Inspect every copy for leaked literals and inject recording failure to prove rollback.

- [ ] T010 [P] [US1] Cover policy and designation authorization, disabled routes, witness interruptions and withheld success in tests/integration/audit_capture_test.go against contracts/interfaces.md.
- [ ] T011 [P] [US1] Exercise nested aliases, copied literals, opaque errors, URLs, headers, control characters and safe typed values in services/audit/redact_test.go.
- [ ] T012 [US1] Store revisions in models/audit/policy.go per data-model.md Policy.revision, Policy.effective UTC, Policy.author, Policy.retention days, Policy.extra sensitive keys and Policy.chaining flag. Implement two-pass action-specific masking before any copy and current-policy remasking in services/audit/redact.go.
- [ ] T013 [US1] Resolve trusted identities, proxy IP, origin, historical scope, paired transfer projections and designation history in services/audit/context.go and models/audit/designation.go following data-model.md Evidence and identity.
- [ ] T014 [US1] Implement fallible db.WithTx capture, independent denial and post-rollback writes, safe alerts, sanitized legacy output and recursion guards in services/audit/capture.go. Preserve data-model.md Control history.accountable principal, Control history.sanitized reason and Control history.changes permanently.
- [ ] T015 [US1] Gate external publication on committed visibility with private staging, durable intent and idempotent recovery in services/audit/effects.go. Block unadapted operations.
- [ ] T016 [P] [US1] Instrument authentication, early guards and credential issuance in services/auth/, routers/web/auth/ and routers/api/v1/ using T001 in tests/integration/audit_matrix_test.go. Withhold sessions and tokens until commit.
- [ ] T017 [P] [US1] Instrument permission, visibility, transfer, team and role outcomes in services/repository/ and services/org/ using T001 in tests/integration/audit_matrix_test.go.
- [ ] T018 [P] [US1] Instrument publication, removal, runner and secret operations in services/packages/, routers/api/packages/ and services/actions/ using T001 in tests/integration/audit_matrix_test.go.
- [ ] T019 [US1] Complete T001 coverage across site administration, CLI, protocol guards and jobs in routers/web/admin/, routers/api/v1/, cmd/ and services/cron/. Reconcile each outcome once in tests/integration/audit_matrix_test.go.
- [ ] T020 [US1] Expose site-only designation changes and sensitive-key policy reads and updates in routers/api/v1/admin/audit.go and routers/web/admin/audit.go with templates/admin/audit/settings.tmpl and options/locale/locale_en-US.json. Register in routers/api/v1/api.go and routers/web/web.go.
- [ ] T021 [US1] Coordinate worker drain, mixed-mode rejection, witnessed closing, dormant preservation and reactivation gaps in routers/init.go and services/audit/lifecycle.go. Hide disabled routes and navigation and show uncertain coverage in templates/admin/audit/settings.tmpl.

## Phase 4 — User Story 2 — Investigate within authorized boundaries (P1)

**Independent check** — Compare filtered pages and complete exports across two organizations and site scope during concurrent inserts. Reject borrowed handles and stop on revocation.

- [ ] T022 [P] [US2] Cover event, export and health contracts, transfer isolation, tied times, expiry, interruption and role loss in tests/integration/audit_query_test.go.
- [ ] T023 [P] [US2] Exercise Admin and Org navigation, combined filters, human view and export in tests/e2e/audit-investigation.test.ts.
- [ ] T024 [US2] Implement intersecting validated filters, bounded descending keysets and expiring bound snapshot handles in models/audit/query.go per contracts/interfaces.md. Snapshot before logging reads and invalidate on relevant purge.
- [ ] T025 [US2] Implement audience projections, interactive human filtering and complete resumable NDJSON streaming in services/audit/query.go. Reauthorize and remask each chunk, return handle headers and record start, completion and interruption.
- [ ] T026 [US2] Maintain scoped durable aggregates in models/audit/counters.go per data-model.md Daily counters.UTC day, Daily counters.historical scope, Daily counters.appends, Daily counters.queries, Daily counters.confirmed deliveries, Daily counters.unconfirmed writes and Daily counters.failures. Wire append and read accounting in services/audit/capture.go and services/audit/query.go.
- [ ] T027 [P] [US2] Register both scopes for events, export and health in routers/api/v1/api.go and routers/api/v1/audit/query.go with Swagger annotations and contract negotiation.
- [ ] T028 [P] [US2] Wire both web scopes and conditional navigation in routers/web/web.go, templates/admin/audit/list.tmpl and templates/org/audit/list.tmpl with shared escaped filters, paging, export, coverage and health strings in options/locale/locale_en-US.json.

## Phase 5 — User Story 3 — Preserve and verify evidence (P1)

**Independent check** — Run two cleanup cycles with overlapping holds and seeded pending references. Compare exact survivors and verify altered copies including both truncated ends.

- [ ] T029 [P] [US3] Cover policy, preview, holds, verification, stale confirmations, concurrent cleanup and witness failure in tests/integration/audit_preservation_test.go per quickstart.md step 5.
- [ ] T030 [P] [US3] Exercise confirmation counts, reasons, cancellation and renewed previews in tests/e2e/audit-preservation.test.ts.
- [ ] T031 [US3] Implement locked selector matching and release in models/audit/hold.go per data-model.md Hold.ID, Hold.author, Hold.reason, Hold.effective time, Hold.selector, Hold.release author, Hold.release reason and Hold.release time.
- [ ] T032 [US3] Create indexed pending references and all-generation expiry guard in models/audit/delivery.go per data-model.md Delivery.event, Delivery.generation, Delivery.state, Delivery.next attempt, Delivery.attempt count, Delivery.lease expiry and Delivery.batch ID.
- [ ] T033 [US3] Compute distinct overlapping age, hold and pending totals for site health and implement five-minute bound previews with locked recheck, reasons and conflict handling in services/audit/retention.go. Never delete on policy changes or release.
- [ ] T034 [US3] Implement witnessed chain toggles, asynchronous verification and interval reporting in services/audit/verify.go. Compare original bytes, membership, links and endpoints with independent proof including finalized expiry, gaps and unavailable states.
- [ ] T035 [US3] Schedule daily bounded locked cleanup in services/cron/tasks_extended.go and models/audit/purge.go. Recheck cutoff, controls, holds, outstanding work and proof each batch. Witness exact manifests, atomically delete approved members with permanent receipts and snapshot invalidation, then reconcile resolutions in services/audit/commit.go.
- [ ] T036 [P] [US3] Register site policy extensions, holds, release, preview and verification start/status in routers/api/v1/admin/audit.go and routers/api/v1/api.go per contracts/interfaces.md.
- [ ] T037 [P] [US3] Add site-only preservation, confirmation, interval and health views in routers/web/admin/audit.go, routers/web/web.go, templates/admin/audit/settings.tmpl and options/locale/locale_en-US.json.

## Phase 6 — User Story 4 — Forward evidence to security teams (P2)

**Independent check** — Interrupt one of two receivers through restart. Reconcile scoped identities, uninterrupted healthy delivery and backlog. Confirm prohibited addresses receive no connections.

- [ ] T038 [P] [US4] Cover destination reads and updates, test, restore, scoped health, generation fencing and recovery in tests/integration/audit_stream_test.go.
- [ ] T039 [P] [US4] Exercise controlled TLS receivers, authentication, redirects, DNS changes, certificate rejection, empty probes and byte framing in services/audit/transport_test.go.
- [ ] T040 [US4] Implement scoped generation storage in models/audit/destination.go per data-model.md Destination.scope, Destination.generation, Destination.protocol, Destination.validated address, Destination.encrypted write-only credential reference, Destination.enabled state, Destination.last probe, Destination.last confirmed success, Destination.last write, Destination.safe error class and Destination.failure streak.
- [ ] T041 [US4] Enforce modules/egress policy at configuration and every dial including retries and probes in services/audit/dial.go per contracts/interfaces.md. Prevent redirect, proxy and pooling bypasses.
- [ ] T042 [P] [US4] Implement authenticated HTTPS NDJSON, whole-batch acceptance and HEAD probes in services/audit/https.go.
- [ ] T043 [P] [US4] Implement TLS RFC 5424 messages with RFC 5425 framing, handshake probes, unconfirmed writes and authenticated ID reconciliation in services/audit/syslog.go.
- [ ] T044 [US4] Fence and drain sends on edits, freeze old work and require audited same-recipient restoration after revalidation in services/audit/destination.go.
- [ ] T045 [US4] Insert site and historical organization references atomically in services/audit/capture.go and implement due scans, leases and restart reclamation in models/audit/delivery.go.
- [ ] T046 [US4] Wire postcommit wakes, startup and periodic scans in routers/init.go and services/audit/worker.go. Apply plan.md §5 fairness, batch limits, timeouts, jitter and blocking rules. Recheck generation, scope and masking before send with stable IDs.
- [ ] T047 [US4] Schedule five-minute probes in services/cron/tasks_extended.go and persist scoped backlog, safe failures, writes and confirmations in models/audit/counters.go for health reads.
- [ ] T048 [P] [US4] Expose both destination scopes, tests, restoration and health with safe credential-free responses in routers/api/v1/audit/destination.go and routers/api/v1/api.go.
- [ ] T049 [P] [US4] Wire scoped destination forms and generation health in routers/web/web.go, templates/admin/audit/destination.tmpl, templates/org/audit/destination.tmpl and options/locale/locale_en-US.json.

## Phase 7 — Polish & cross-cutting concerns

All four stories are required for release.

- [ ] T050 [P] Document activation, trust provisioning, gaps, delivery recovery and retention in custom/conf/app.example.ini and docs/audit.md.
- [ ] T051 [P] Verify fresh schema, upgrades, concurrent transactions and recovery across all four plan databases in tests/integration/audit_schema_test.go.
- [ ] T052 Run make fmt, make generate-swagger and applicable repository lint targets from Makefile. Check generated operations against specs/001-audit-streaming/contracts/interfaces.md.
- [ ] T053 Execute specs/001-audit-streaming/quickstart.md including build, suites, off/on recovery, leakage inspection, contention, 100,000-event investigator pilot, 10,000-event throughput and outage recovery. Record measured SC-001–005 results and any unmet gates in the validation report.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish.

US2 consumes US1 identities and redaction. US3 extends US2 snapshots and health. US4 reuses US3 delivery storage so cleanup protects pending work from the first send. Use seeded references for US3 before workers exist. Within each story write the checks first, complete shared services before handlers and pass the independent check before advancing.

## Parallel execution examples

- Setup and foundation — T001 with T002, then T003–T005 together.
- US1 — T010 with T011, then T016–T018 after T015.
- US2 — T022 with T023, then T027 with T028 after T026.
- US3 — T029 with T030, then T036 with T037 after T035.
- US4 — T038 with T039, T042 with T043 after T041, then T048 with T049 after T047.
- Polish — T050 with T051 before generated output and release validation.

## Implementation strategy

Demonstrate US1 as the internal MVP using the operation ledger and injected failures. Add scoped investigation, then preservation, then live forwarding. Repeat earlier checks after each increment, especially cleanup with real queues. Keep compliance opt-in and require all release gates before launch.
