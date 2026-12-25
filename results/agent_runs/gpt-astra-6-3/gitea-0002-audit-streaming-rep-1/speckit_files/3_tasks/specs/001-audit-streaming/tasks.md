# Tasks: Audit Log & Compliance Streaming

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/audit.md) and [validation](quickstart.md).

Paths are repository-relative. [P] marks independent work within the indicated wave. Story labels follow spec order. Model citations use the table's entity names and descriptive field names because it supplies no code identifiers. Apply the cited row's constraints and indexes together.

## Phase 1: Setup

- [ ] T001 Run make help, read the applicable development, backend, frontend, refactoring and testing guides under docs/ and map every FR-002 operation to owning service, channel, actor and applicable outcomes in tests/integration/audit_matrix_test.go using research.md.
- [ ] T002 Add opt-in compliance and journal settings in modules/setting/audit.go and custom/conf/app.example.ini, preserving legacy defaults and requiring usable protected shared storage only when enabled.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Register separate compliance tables and durable transaction receipts in models/audit/ledger.go per data-model.md Ledger state.revision, Ledger state.committed sequence, Ledger state.policy revision, Ledger state.current coverage epoch, Ledger state.head, Event.UUID, Event.sequence, Event.operation ID, Event.schema version, Event.occurred_at, Event.action, Event.outcome, Event.channel, Event.IP, Event.initiator kind/ID, Event.effective actor kind/ID, Event.credential reference, Event.target kind/ID, Event.organization ID, Event.safe fields, Event.parameters, Event.before/after, Event.epoch, Event.previous digest, Event.digest, Event subject.event, Event subject.user ID and Event subject.role.
- [ ] T004 [P] Register control tables and initial policy in models/audit/controls.go per data-model.md Service classification.user ID, Service classification.service flag, Service classification.revision, Policy revision.retention days, Policy revision.chaining, Policy revision.normalized custom sensitive names, Policy revision.revision, Policy revision.effective time, Policy revision.actor, Policy revision.reason code, Policy revision.old/new policy, Hold.UUID, Hold.selector (Hold.organization ID, Hold.user ID, Hold.UTC interval), Hold.creator, Hold.created time, Hold.release actor/time and Hold.reason code.
- [ ] T005 [P] Register routing and queue tables in models/audit/destination.go per data-model.md Destination.scope kind, Destination.scope ID, Destination.current generation, Destination.transport, Destination.endpoint, Destination.credential, Destination.state, Destination.lease owner/deadline, Destination.next probe, Destination.last probe, Destination.delivery success, Destination.failure category, Destination.retry time, Pending.generation, Pending.event, Pending.attempt count, Pending.next attempt and Pending.lease.
- [ ] T006 [P] Register handles and transactional counter helpers in models/audit/report.go per data-model.md Cursor and preview.handle, Cursor and preview.principal, Cursor and preview.area, Cursor and preview.selection, Cursor and preview.watermark, Cursor and preview.last ordering key, Cursor and preview.decision revision, Cursor and preview.affected count, Cursor and preview.expiration, Cursor and preview.proposed change, Daily counters.UTC date, Daily counters.scope, Daily counters.generation, Daily counters.event/query totals, Daily counters.send successes/failures, Daily counters.expired pending count, Daily counters.last cleanup time, Daily counters.count and Daily counters.result.
- [ ] T007 Add and register the additive schema and indexes in modelmigration/v29/v370.go and modelmigration/migrations.go. Check upgrade, defaults and legacy isolation in modelmigration/v29/v370_test.go.
- [ ] T008 Implement conditional ledger serialization, fresh transaction retries and receipt lookup in models/audit/ledger.go. Coordinate exclusive journal access, synced prepare/resolve and recovery from receipts in services/audit/journal.go per data-model.md lifecycle steps 1–2. Block writes and alert on ambiguous proof.
- [ ] T009 Provide shared live authorization, area resolution and safe contract errors in services/audit/access.go. Mount enabled-only API and web groups in routers/api/v1/api.go and routers/web/web.go with token scopes or session and CSRF enforcement per contracts/audit.md.

**Checkpoint** Migrations preserve existing logs. Disabled processes leave journal and workers untouched and new routes return 404.

## Phase 3: User Story 1 – Reconstruct a privileged change (P1, MVP)

**Goal and independent test** Grant membership with a service token and replace a secret as a runner. Check both identities and safe changes, then fail recording and verify visibility stays unchanged.

### Tests

- [ ] T010 [P] [US1] Exercise service and sensitive-field control contracts, role denials, failed authentication, delegated attribution and rollback across the T001 matrix in tests/integration/audit_matrix_test.go.
- [ ] T011 [P] [US1] Seed nested aliases, unsafe keys, URLs and free text in services/audit/projection_test.go and assert no marker in evidence, journal, legacy output or diagnostics.
- [ ] T012 [P] [US1] Exercise concurrency, duplicate suppression, sync and commit failures, interrupted intents, restart gaps and disabled behavior in tests/integration/audit_recovery_test.go.

### Implementation

- [ ] T013 [US1] Extend models/audit/action.go and services/audit/actor.go with typed operations, trusted delegation, service snapshots, credentials, runner/system identities, unknown sign-ins, origin and pre-change ownership.
- [ ] T014 [US1] Build allowlisted recursive projections per data-model.md Sanitization in services/audit/projection.go and reuse for duplicate legacy emissions and errors in services/audit/event.go.
- [ ] T015 [US1] Implement services/audit/writer.go with canonical versioned SHA-256 links, subject rows, event counters and matching active generation references in the mutation transaction. Resolve journal before acknowledgment, record denials and post-rollback failures separately and return safe 503 errors with operator alerts. Exclude recursive internal work.
- [ ] T016 [US1] Add private staging, durable intent, finalization and restart reconciliation with compensation or unresolved alerts in services/audit/intent.go. Wire enabled process lifecycle in cmd/main.go and routers/init.go including checkpoints, shutdown, disabled intervals and uncertain restarts.
- [ ] T017 [US1] Capture pre-dispatch failures and trusted request context in routers/common/audit.go and services/auth/audit.go. Gate sessions and protected responses on durable evidence and deduplicate by operation ID across handlers.
- [ ] T018 [P] [US1] Connect T001 authentication, credential, grant, membership and role operations to the writer in services/auth/audit.go and services/org/audit.go and their mapped web, API and internal callers.
- [ ] T019 [P] [US1] Instrument creation, deletion, visibility and transfer in services/repository/audit.go and services/repository/transfer.go plus mapped Git HTTP and SSH paths. Emit separate side-local transfer IDs with site-only correlation and exclude personal scope from org routing.
- [ ] T020 [P] [US1] Cover package protocols, workflows, runners, RPC and secret operations at mapped effect boundaries in services/packages/audit.go, services/actions/audit.go and services/secrets/audit.go.
- [ ] T021 [P] [US1] Cover site administration, CLI, jobs and remaining internal operations from T001 in routers/web/admin/audit_capture.go, cmd/audit.go and services/cron/audit.go. Verify matrix coverage for every applicable outcome.
- [ ] T022 [US1] Implement site-only service toggles and prospective sensitive-name additions/removals in services/audit/policy.go with immutable journaled decisions even when chaining is off. Reject baseline weakening and audit reads, successes and rejections.
- [ ] T023 [US1] Expose PUT users/{id}/service and GET/PATCH policy for sensitivity in modules/structs/audit.go and routers/api/v1/admin/audit.go. Add localized Admin Audit navigation and forms in routers/web/admin/audit.go, templates/admin/audit.tmpl and options/locale/locale_en-US.json.

## Phase 4: User Story 2 – Investigate within authorized boundaries (P1)

**Goal and independent test** Compare two organizations sharing an actor against a site export. Confirm exact filtered IDs despite new arrivals, reject foreign cursors and stop export after revocation.

### Tests

- [ ] T024 [P] [US2] Test both events and export contracts, status codes, token scopes, time boundaries, ties, concurrent inserts, transfers, malformed filters, expired handles and midstream failure in tests/integration/audit_query_test.go.
- [ ] T025 [P] [US2] Exercise both Audit pages, combined filters, navigation, denied access and downloaded selection in tests/e2e/audit-query.test.ts.

### Implementation

- [ ] T026 [P] [US2] Implement indexed conjunctive seek queries and 30-minute principal-bound cursors in models/audit/query.go per research.md and contracts/audit.md including both actor roles and paired targets.
- [ ] T027 [P] [US2] Encode site and reduced organization records with string IDs, safe escaping and one LF per event in services/audit/record.go per contracts/audit.md.
- [ ] T028 [US2] Implement services/audit/query.go with authorization before selection, watermark before read evidence, query counters, current rights per batch, cancellation and progressive bounded export. Audit rejected reads and abort incomplete streams.
- [ ] T029 [US2] Mount GET events and export for both bases in routers/api/v1/audit/query.go and routers/api/v1/api.go with contract limits, X-Next-Cursor and NDJSON headers.
- [ ] T030 [US2] Wire shared localized filter, paging and export controls in routers/web/admin/audit.go, routers/web/org/audit.go, templates/audit/events.tmpl, templates/admin/audit.tmpl, templates/org/audit.tmpl and options/locale/locale_en-US.json using the same query service.

## Phase 5: User Story 3 – Preserve and verify evidence (P1)

**Goal and independent test** Release overlapping holds separately across two cleanup cycles. Verify survivors, policy decisions and authorized gaps, then distinguish a missing row from absent witness material.

### Tests

- [ ] T031 [P] [US3] Test policy, holds, preview, release, verify and summary contracts including unauthorized attempts, stale or reused confirmations, reason validation and durable decisions in tests/integration/audit_policy_test.go.
- [ ] T032 [P] [US3] Test incoming and deleted subjects, boundary times, racing holds, leases, pending expiry and two clock-driven cleanup cycles in tests/integration/audit_cleanup_test.go.
- [ ] T033 [P] [US3] Seed each quickstart.md discrepancy, authorized holes, chain toggles and missing journal proof in services/audit/verify_test.go.

### Implementation

- [ ] T034 [US3] Implement indexed overlapping hold predicates, distinct affected counts and serialized hold creation in models/audit/holds.go. Include retained and incoming actor and target matches independent of live identities.
- [ ] T035 [US3] Extend services/audit/policy.go for retention, chain epochs and hold release. Bind single-use previews to changes, recheck counts and revisions under lock, require confirmation and enumerated reason per contract and journal decisions before effect.
- [ ] T036 [P] [US3] Implement startup catch-up and hourly bounded cleanup in services/audit/cleanup.go and services/cron/tasks_extended.go per data-model.md step 3, including lease exclusion, final hold checks, purge manifests, atomic pending expiry, counters and 24-hour lag monitoring.
- [ ] T037 [P] [US3] Implement ordered verification in services/audit/verify.go per data-model.md step 4 with terminal heads, interval verdicts, discrepancy IDs and inconclusive results for incomplete witnesses.
- [ ] T038 [US3] Aggregate content-free UTC daily counts, destination totals, age, distinct held/eligible counts and cleanup results in services/audit/summary.go.
- [ ] T039 [US3] Complete site policy and add holds, preview, release, verify and summary handlers in routers/api/v1/admin/audit.go and modules/structs/audit.go with audited outcomes and contract errors. Expose no manual purge.
- [ ] T040 [US3] Add localized confirmation, policy history context, hold management, gap reports and summary views in routers/web/admin/audit.go, templates/admin/audit.tmpl and options/locale/locale_en-US.json.

## Phase 6: User Story 4 – Forward evidence to independent monitors (P1)

**Goal and independent test** Interrupt one of two scoped collectors, restart and recover. Compare original IDs and framing, healthy progress and zero prohibited connections after DNS changes.

### Tests

- [ ] T041 [P] [US4] Test both destination bases and test action, write-only credentials, pause/resume, replacement, retired backlog, scope isolation and audited failures in tests/integration/audit_destination_test.go.
- [ ] T042 [P] [US4] Test HTTPS and syslog contracts with controlled TLS, DNS and connection counters in services/audit/transport_test.go including redirects, policy changes, probes, retries and multiline Unicode framing.
- [ ] T043 [P] [US4] Exercise independent queues, uncertain acknowledgments, restart, replacement and cleanup races with deterministic clocks in tests/integration/audit_delivery_test.go.

### Implementation

- [ ] T044 [P] [US4] Implement fresh policy-checked connections in services/audit/dial.go using modules/egress NewWebhookPolicy, CheckHostIPs and NewDialContext for configuration and every attempt. Enforce contracts/audit.md URL, port, proxy, redirect, identity and certificate rules.
- [ ] T045 [P] [US4] Implement fair due selection, expiring generation and batch leases, acknowledgment, frozen retired backlog and transactional delivery metrics in models/audit/queue.go.
- [ ] T046 [US4] Implement scoped destination lifecycle in services/audit/destination.go with modules/secret encryption, origin-bound credential replacement, lease coordination, redacted status and audited changes.
- [ ] T047 [US4] Reuse T027 in services/audit/transport.go for HTTPS POST and RFC 5424 over TLS with RFC 5425 byte framing. Apply contract acknowledgment rules, content-free probes and safe failure categories.
- [ ] T048 [US4] Add enabled-only startup recovery and bounded workers in services/audit/deliver.go and routers/init.go. Wake after commit from services/audit/writer.go, poll every five seconds, probe every four minutes, enforce ten-second deadlines and persist exponential whole-batch retries from five seconds to five minutes. Recheck eligibility and generation before I/O outside ledger locks.
- [ ] T049 [US4] Expose audited GET/PUT destination and POST destination/test for both areas in routers/api/v1/audit/destination.go, modules/structs/audit.go and routers/api/v1/api.go with live permissions and contract status including retired and expired counts.
- [ ] T050 [US4] Add localized configuration, test and health panels in templates/audit/destination.tmpl, templates/admin/audit.tmpl, templates/org/audit.tmpl, routers/web/admin/audit.go, routers/web/org/audit.go and options/locale/locale_en-US.json.

## Phase 7: Polish & cross-cutting concerns

- [ ] T051 Document coordinated drain, enable/disable, shared journal protection, paired backup/restore, incomplete exports and receiver deduplication in custom/conf/app.example.ini and prepare companion configuration cheat sheet text per plan.md.
- [ ] T052 Run make fmt, make generate-swagger, make lint-go and make lint-templates plus applicable frontend lint for tests/e2e/audit-query.test.ts. Review generated API definitions against specs/001-audit-streaming/contracts/audit.md.
- [ ] T053 Run specs/001-audit-streaming/quickstart.md build, migration, unit, integration and browser checks including crash and concurrent cleanup on SQLite, PostgreSQL, MySQL and SQL Server. Compare disabled and reactivated installations and check every T001 outcome and disclosure surface against SC-001/002/005.
- [ ] T054 Conduct the specs/001-audit-streaming/quickstart.md 100,000-event pilot and timed dual-collector outage trial. Record SC-003/004 results against spec.md thresholds, counting unique IDs and checking probe intervals.

## Dependencies & execution order

Setup → foundation → US1 → US2 and US3. US4 requires US1 and the US2 record encoder (T027). US3 and US4 can finish independently using pending fixtures and a shared lease contract. All stories → polish. Serialize edits to common route, template, DTO and locale files in phase order.

Write the listed tests before their implementations and check each phase against its independent scenario before integration. T003–T006 can run together before T007.

## Parallel examples

- US1 runs T010–T012 together, then splits T018–T021 by owning subsystem after T017. Complete the matrix review after joining.
- US2 pairs T024 with T025, then T026 with T027 before T028.
- US3 runs T031–T033 together and pairs T036 with T037 after T035.
- US4 runs T041–T043 together and pairs T044 with T045 before T046.

## Implementation strategy

Deliver US1 first on a disposable instance and inspect stored evidence directly. Add scoped investigation, then preservation and forwarding in independent increments. Keep compliance disabled by default and complete the combined release checks before rollout.
