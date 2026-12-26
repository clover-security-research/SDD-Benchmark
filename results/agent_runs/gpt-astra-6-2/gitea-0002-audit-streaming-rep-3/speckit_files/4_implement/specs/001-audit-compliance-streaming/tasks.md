---
description: "Implementation tasks for Gitea 1.29 audit evidence and collector delivery"
---

# Tasks: Audit Log & Compliance Streaming

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [administration contract](contracts/admin.md), [collector contract](contracts/delivery.md) and [acceptance walkthrough](quickstart.md).

Paths in tasks are relative to the repository root. Grouped field citations use the record and field descriptions in the linked model tables. A parallel marker applies within the execution wave described below.

## Phase 1 — Setup

- [ ] T001 Build a release coverage matrix in `tests/integration/audit_coverage_test.go`. Start from `models/audit/action.go`, then independently enumerate privileged reads, writes, issuance and authorization decisions across web, API, private/Git, CLI, runner, notification, sync and scheduled entry points. For each row identify its exact source path, mutation owner, actor source, denial point and test case.
- [X] T002 [P] Establish the 1.29 bootstrap options in `modules/setting/audit.go` and `custom/conf/app.example.ini`, including compliance off by default and separately operated witness identity, trust and timeouts. Preserve legacy audit settings.

## Phase 2 — Foundation

- [X] T003 Implement the event schema and scan indexes in `models/audit/audit_event.go` per [data-model.md](data-model.md#events-and-attribution): `Event.ID`, `Event.compliance sequence`, `Event.schema version`, `Event.UTC timestamp`, `Event.action`, `Event.origin`, `Event.outcome`, `Event.actor kind and ID`, `Event.credential kind and opaque reference ID`, `Event.effective user`, `Event.optional initiating user`, `Event.target kind and ID`, `Event.optional event-time organization ID`, `Event.IP if applicable`, `Event.safe summary`, `Event.safe parameters and before/after fields`, `Event.policy revision`. Isolate compliance rows from all legacy listings, exports and age-only deletion.
- [X] T004 [P] Implement serialized append and policy state in `models/audit/state.go` per [data-model.md](data-model.md#events-and-attribution): `Audit state.Singleton revision`, `Audit state.last committed sequence`, `Audit state.retention age in days`, `Audit state.compliance and integrity flags`, `Audit state.active epoch`, `Audit state.sensitive-field additions`, `Audit state.policy revision`. Use portable conditional writes and assign the watermark in commit order.
- [X] T005 [P] Extend `models/user/user.go` per [data-model.md](data-model.md#events-and-attribution): `Service account.Boolean classification on a user`. Keep the classification out of self-service update bindings.
- [X] T006 Register additive schema changes and necessary versioned upgrades in `modelmigration/migrations.go`. Exercise populated legacy databases in `modelmigration/migrations_test.go`, including multiple legacy null sequences, preserved settings and absence of implied ownership or coverage.
- [X] T007 Implement typed capture and versioned deterministic projection in `services/audit/event.go` and `services/audit/message.go`. Mask unclassified keys, labels, free text, nested arrays and old/new values before rendering, logging or serialization. Apply current additions again at egress while preserving original canonical bytes.
- [X] T008 Implement the operator-configured HTTPS witness client in `services/audit/witness.go` using checked direct connections and bounded deadlines. Support durable idempotent reservations, completions, confirmed aborts, control receipts, monotonic heads and independent readback per [data-model.md](data-model.md#custody-verification-and-expiry).
- [ ] T009 Integrate the strict append transaction in `services/audit/commit.go` using `models/db/context.go`. Reserve the proposed sequence before local commit when chaining is enabled, persist completion atomically, retry conflicts safely and reconcile by reservation ID on restart. Surface ambiguous outcomes. Implement [data-model.md](data-model.md#custody-verification-and-expiry): `Commitment.Instance`, `Commitment.epoch`, `Commitment.sequence`, `Commitment.event ID`, `Commitment.schema version`, `Commitment.previous digest`, `Commitment.digest`.
- [X] T010 Bootstrap persisted mode exactly once and journal attributable policy transitions in `services/audit/policy.go` and `routers/init.go`. Enforce receipt before destructive control effects even with chaining off. Implement [data-model.md](data-model.md#custody-verification-and-expiry): `Coverage epoch.Mode`, `Coverage epoch.first/last sequence`, `Coverage epoch.UTC bounds`, `Coverage epoch.reason`, `Coverage epoch.attributable control event`, `Control journal.actor`, `Control journal.initiator`, `Control journal.credential reference`, `Control journal.action`, `Control journal.prior and new terms`, `Control journal.effective time`, `Control journal.recorded authority`, `Control journal.scope`.

**Checkpoint** — Legacy upgrades and restarts preserve the boundary. Covered transactions can now share a redacted append, custody receipt and committed sequence.

## Phase 3 — US1 · Reconstruct a privileged change (P1, MVP)

**Goal and independent test** — A site admin can reconstruct a visibility change, token-based membership grant and runner secret rotation. Verify attribution, masked values and rollback when the evidence store fails.

- [X] T011 [P] [US1] Extend `tests/integration/admin_audit_test.go` for the site read, compliance/redaction controls and both site-admin service-account transitions per the admin contract. Cover denial, rollback and unchanged settings on missing receipts.
- [X] T012 [P] [US1] Extend `services/audit/audit_test.go` with capture-time sentinel checks for nested fields, mixed case, disguised names, summaries and diagnostics, impersonation and background work with absent IP.
- [ ] T013 [US1] Resolve immutable actor, credential and scope at the action in `services/audit/actor.go`, including service accounts, runners, initiators and system origins. Extend `models/audit/action.go` with typed parameters and safe changes for the T001 inventory.
- [ ] T014 [US1] Implement intent, observed completion and restart reconciliation in `services/audit/intent.go` for filesystem, Git and remote operations. Persist intent before acting, check actual effect before retry and show pending or indeterminate outcomes to operators.
- [ ] T015 [US1] Wire strict capture through every authentication, credential and site administration owner identified in `tests/integration/audit_coverage_test.go`, including elevated reads and session/token issuance. Stage credentials before release. In `routers/web/admin/users.go` and its edit template, restrict both classification transitions to site admins and record them atomically.
- [ ] T016 [US1] Wire repository and organization operations inventoried in `tests/integration/audit_coverage_test.go`, including `services/repository/setting.go` and `services/repository/transfer.go`. Capture old values before mutation and append distinct scope-safe removal and acquisition events atomically on transfer.
- [ ] T017 [US1] Integrate package, Actions and automated paths from `tests/integration/audit_coverage_test.go` at the owning service, including `services/packages/packages.go`. Record runner rotations and execution permission changes. Cover invocation from CLI, hooks, jobs and syncs without duplicating adapter or notifier successes.
- [ ] T018 [US1] Record denials at each authorization decision listed in `tests/integration/audit_coverage_test.go` outside rolled-back work. Exercise every matrix row through its supported adapter and reconcile success IDs, denied outcomes and recording-failure behavior.
- [X] T019 [US1] Expose the site-only evidence list and compliance/redaction GET and POST controls in `routers/web/web.go`, `templates/admin/audit/list.tmpl` and `options/locale/locale_en-US.json`. Add Admin → Audit navigation, show epochs and recording failures, preserve built-ins, use CSRF and private no-store responses per the admin contract.

## Phase 4 — US2 · Export evidence for one organization (P1)

**Goal and independent test** — Seed matching membership events in two organizations. Compare all filtered page IDs and export IDs for each owner, then revoke one owner and verify subsequent requests disclose no rows or counts.

- [ ] T020 [P] [US2] Cover scoped routes, status codes, counts, transfer/deletion history, role revocation, empty exports and watermark reuse in `tests/integration/audit_scope_test.go` against `specs/001-audit-compliance-streaming/contracts/admin.md`.
- [X] T021 [P] [US2] Extend `services/audit/export_test.go` for bounded streaming, matching order, cancellation, interrupted counts, stricter current masking and one complete JSON object per physical line.
- [X] T022 [US2] Implement the shared selection in `models/audit/selection.go` and `services/audit/scoped.go`. Apply event-time scope and all contract filters before counting or paging. Authenticate scope/filter/sort-bound cursors and export watermarks, order on timestamp and sequence, reject altered cursors and invalidate selections affected by cleanup.
- [X] T023 [US2] Stream the shared query from `services/audit/export.go` in bounded batches per the admin contract, validating the first batch before headers and preserving snapshot consistency or a detectable incomplete response.
- [X] T024 [US2] Register both scopes before catchalls in `routers/web/web.go`. Apply current site/organization guards before every lookup. Build shared filters, pagination, selected export links and Org → Audit navigation in `templates/shared/audit/list.tmpl` and `options/locale/locale_en-US.json`. Preserve historical routes.
- [X] T025 [US2] Implement scoped aggregation in `models/audit/counters.go` per [data-model.md](data-model.md#events-and-attribution): `Daily counters.UTC day`, `Daily counters.scope`, `Daily counters.count of recorded events and queries`, `Daily counters.delivery successes and failures by destination`. Increment committed volume and successful list/export usage once without recording query contents or recursive events.

## Phase 5 — US3 · Preserve and verify evidence (P1)

**Goal and independent test** — Age records across a cutoff, apply overlapping holds, release each and reconcile exact purged IDs with independent receipts. Verify edits, insertions, deletion and loss of the tail using isolated fixtures.

- [ ] T026 [P] [US3] Exercise site-only retention, holds, integrity and verification contracts in `tests/integration/audit_custody_test.go`, including concurrent hold creation, exact cutoff, unavailable witness, ambiguous commits, restart, disable/re-enable and each quickstart integrity fixture.
- [X] T027 [P] [US3] Implement selector persistence and matching in `models/audit/hold.go` per [data-model.md](data-model.md#events-and-attribution): `Hold.ID`, `Hold.selector kind`, `Hold.org ID or user ID or UTC start/end`, `Hold.creation time and actor`, `Hold.optional expiry`, `Hold.release time and actor`. Reuse the predicate for new and existing events and distinct protected counts.
- [X] T028 [US3] Implement bounded, revision-serialized expiry in `services/audit/retention.go` and schedule it at least daily in `services/cron/tasks_extended.go`. Obtain independent proposal receipts, recheck holds and exact membership at deletion, journal and complete or cancel idempotently on restart. Preserve journals and pending payloads. Implement [data-model.md](data-model.md#custody-verification-and-expiry): `Purge manifest.Stable operation ID`, `Purge manifest.policy revision and authorizing event IDs`, `Purge manifest.cutoff`, `Purge manifest.system executor`, `Purge manifest.execution time`, `Purge manifest.exact per-scope IDs and sequence/digest links`, `Purge manifest.count`, `Purge manifest.witness receipt`.
- [ ] T029 [US3] Verify original canonical records and ordered predecessor links against independent heads, completed manifests and outstanding reservations in `services/audit/verify.go`. Report bounds and separate verified, authorized expiry, unverifiable and changed intervals including missing tails.
- [X] T030 [US3] Implement the site-only retention, hold create/release and integrity configuration/verify routes in `routers/web/web.go` and `templates/admin/audit/policy.tmpl`. Show previous/proposed terms, historical changes, custody failures and reports. Preserve prior state on failed authorization or missing required receipts.

## Phase 6 — US4 · Stream to site and organization collectors (P2)

**Goal and independent test** — Configure a site HTTPS and org TLS syslog collector. Interrupt one, restart, expire local evidence and restore delivery. Reconcile received IDs by scope and confirm prohibited peers received zero connections.

- [ ] T031 [P] [US4] Test both wire contracts, framing, TLS identity, redirects, proxy refusal, changed DNS and credential binding in `services/audit/delivery_test.go` for save, probe, send and retry.
- [ ] T032 [P] [US4] Test destination and health routes per the admin contract in `tests/integration/audit_delivery_test.go`, including role revocation, independent scopes, pause/drain, restart, lease loss, local expiry and sentinel checks on queued and delivered data.
- [X] T033 [US4] Implement subscriptions in `models/audit/destination.go` per [data-model.md](data-model.md#events-and-attribution): `Destination.ID`, `Destination.site or organization scope key`, `Destination.configuration revision`, `Destination.enabled state`, `Destination.transport`, `Destination.receiver identity`, `Destination.encrypted credential reference`, `Destination.probe and delivery timestamps`, `Destination.safe status code`. Serialize pause/drain with enqueue, reject replacement/deletion while pending and allow same-receiver rotation.
- [X] T034 [US4] Implement durable fan-out in `models/audit/outbox.go` and the append transaction in `services/audit/commit.go` per [data-model.md](data-model.md#events-and-attribution): `Pending delivery.Destination ID and receiver revision`, `Pending delivery.event ID`, `Pending delivery.immutable safe payload`, `Pending delivery.next attempt`, `Pending delivery.attempt count`, `Pending delivery.lease owner and expiry`.
- [X] T035 [US4] Implement checked connections and both encoders in `services/audit/transport.go` per the collector contract. Validate normalized receivers on save, resolve and dial under fresh audit egress policy on every connection, verify TLS, frame NDJSON and octet-counted syslog, enforce timeouts and expose bounded failure categories.
- [X] T036 [US4] Start and stop independent leased workers in `services/audit/worker.go` and `routers/init.go`. Wake after commit, scan within ten seconds, probe every five minutes, apply current masking and retry with capped jitter. Advance only under a valid lease after transport-specific success and update delivery counters separately from probes.
- [X] T037 [US4] Implement scoped destination save/test and health routes in `routers/web/web.go`, `templates/shared/audit/destination.tmpl` and `templates/shared/audit/health.tmpl`. Render write-only credential status, outstanding deliveries, last delivery success, probe and failure counts/reasons. Include site volume, query usage, retention and distinct held counts only at site scope.

## Phase 7 — Polish and release validation

- [X] T038 Document activation, witness custody and independent review, policy controls, collector credentials, retries and recovery in `docs/administration/audit-compliance.md`. Check user-facing wording in `options/locale/locale_en-US.json` against the management routes.
- [ ] T039 Run formatting and applicable Go/template lint targets from `Makefile`. Execute upgrade, hold/cleanup concurrency, append ordering and lease recovery tests on SQLite, MySQL, PostgreSQL and SQL Server per `docs/testing.md`.
- [ ] T040 Run `specs/001-audit-compliance-streaming/quickstart.md` against collectors and an independent witness. Record observed IDs and timings against SC-001–005, including zero leaked sentinels or foreign counts, the five-minute org investigation, 95% delivered within 60 seconds and complete recovery after a 15-minute outage and restart.

## Dependencies and parallel execution

Setup → Foundation → US1 (MVP). US2 and US3 can then proceed independently. US4 consumes the append transaction, scoped routes/counters and held-count query. Integrate its dashboard after US2 and US3. All four stories feed the release checks.

| Workstream | Parallel example |
| --- | --- |
| Setup and foundation | Run T001 with T002, then T003–T005 together. Integrate the schema before enabling strict writes. |
| US1 | T011 checks the admin contract while T012 exercises redaction and attribution. |
| US2 | T020 exercises scope and pagination while T021 checks the export writer. |
| US3 | T026 defines externally observable custody behavior while T027 builds the selector model. |
| US4 | T031 exercises the transport boundary while T032 covers end-to-end delivery and scoped health. |

## Implementation strategy

Deliver through T019 first and demonstrate attributable capture with a real mutation and a forced recording failure. Validate US2 with two distinct owners and US3 with independent reviewer credentials before enabling destructive cleanup. Add US4 once its dependencies are integrated. Use measured collector receipts and the four-database results as release evidence.
