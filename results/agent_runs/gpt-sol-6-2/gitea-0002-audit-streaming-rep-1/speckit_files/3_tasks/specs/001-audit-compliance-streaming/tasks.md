---
description: "Implementation tasks for Audit Log & Compliance Streaming"
---

# Tasks for Audit Log & Compliance Streaming

**Input** — `specs/001-audit-compliance-streaming/` contains the specification, plan, research, data model, HTTP and transport contracts, and validation guide.

**Format** — Each task names repository-relative paths. `[P]` marks work that can proceed in parallel with the identified peer tasks. `[USn]` identifies the owning story. Test tasks cover the specification's release acceptance scenarios and the plan's targeted verification.

## Phase 1 — Setup

- [ ] T001 Review `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `docs/guidelines-refactoring.md` as applicable. Use the GitHub and GitLab research in `specs/001-audit-compliance-streaming/research.md` and map privileged entry points from `models/audit/action.go` into the initial coverage matrix in `docs/audit-compliance.md`.

## Phase 2 — Foundational prerequisites

- [ ] T002 Add opt-in compliance configuration in `modules/setting/audit.go` and `custom/conf/app.example.ini`, forcing database recording only in compliance mode and preserving existing output and retention defaults outside it.
- [ ] T003 Extend `models/audit/audit_event.go` and add `models/audit/control.go` and an additive migration in `modelmigration/v29/v370.go` with registration in `modelmigration/migrations.go`. Preserve and mark legacy rows, add the query indexes, and implement the singleton control lock and sequence allocation. See `data-model.md` for Compliance event.UUID, Compliance event.committed sequence, Compliance event.action catalog key, Compliance event.UTC time, Compliance event.outcome, Compliance event.operation UUID, Compliance event.actor kind, Compliance event.stable account/runner ID, Compliance event.non-secret credential ID, Compliance event.impersonator, Compliance event.service-account flag, Compliance event.target kind, Compliance event.target stable ID, Compliance event.scope, Compliance event.source IP, Compliance event.origin, Compliance event.typed sanitized details, Compliance event.event-time snapshots, Audit control.revision, Audit control.committed sequence, Audit control.retention default, Audit control.purge revision, Audit control.redaction revision and Audit control.integrity epoch.
- [ ] T004 Establish shared role, scope, feature-gate and token-scope enforcement for future audit endpoints in `services/audit/access.go`, `routers/api/v1/audit/access.go` and `routers/web/shared/audit/audit.go`, using `contracts/http.md` under the feature directory.

## Phase 3 — US1 Investigate privileged activity (P1)

**Goal** — Capture attributable outcomes and provide scoped investigations and exports.

**Independent test** — Generate privileged events across two organizations and the instance. Query and export as site admin, org owner and regular user. Check actor attribution, outcomes, transfer scope, stable pagination, revocation, fail-closed recording and absence of seeded secrets.

- [ ] T005 [P] [US1] Add HTTP contract and scoped investigation tests in `tests/integration/audit_compliance_query_test.go` for disabled mode, role and token gates, filters, snapshot pagination, stale cursors, export completion and revocation.
- [ ] T006 [P] [US1] Add catalog-driven recording and confidentiality cases in `tests/integration/audit_compliance_capture_test.go` and sanitizer cases in `services/audit/compliance_test.go` for actor types, denials, failures, transfers, nested credentials and write failure before mutation or disclosure.
- [ ] T007 [US1] Persist policy and classification and implement typed safe projections and recursive normalized masking before rendering or persistence in `models/audit/policy.go`, `modelmigration/v29/v370.go`, `services/audit/redaction.go`, `services/audit/actor.go` and `services/audit/message.go`. See `data-model.md` for Redaction policy.normalized additive sensitive-field keys, Redaction policy.revision, Service-account designation.User ID, Service-account designation.enabled flag and Compliance event.service-account flag.
- [ ] T008 [US1] Implement the error-returning capture boundary in `services/audit/event.go`, `services/audit/compliance.go` and `routers/common/audit.go`. Commit successful DB effects with their events, record rollback failures and denials before response, and capture and reconcile durable intents for external effects before allowing them. Snapshot attribution and scope using the Compliance event definitions cited in T003.
- [ ] T009 [US1] Instrument privileged authentication and site-admin entry points using the coverage matrix in `docs/audit-compliance.md`, starting from `routers/web/admin/audit.go`, `routers/web/auth/auth.go` and `routers/api/v1/api.go`. Include sensitive administrative reads and failed and denied attempts at the owning boundary.
- [ ] T010 [US1] Instrument repository and organization actions, including Git entry points and dual scope-safe transfer events, using the coverage matrix in `docs/audit-compliance.md`, starting at `routers/web/repo/setting/setting.go`, `routers/web/org/setting/audit.go` and `cmd/hook.go`.
- [ ] T011 [US1] Instrument packages and Actions, including runner and worker paths, using the coverage matrix in `docs/audit-compliance.md`, starting from `routers/api/packages/api.go`, `routers/api/actions/runner/runner.go` and `models/audit/action.go`. Publish the complete action, outcome, scope and safe-field catalog.
- [ ] T012 [US1] Implement normalized filters, authenticated cursors and bounded export in `models/audit/audit_event.go`, `services/audit/scoped.go` and `services/audit/export.go`. Fix the sequence ceiling before auditing reads, bind continuation to principal, filters, scope and purge revision, and recheck current permissions before emitting each export record. Audit request and terminal outcome and emit completion only after terminal auditing succeeds.
- [ ] T013 [US1] Deliver events, export, redaction and service-account HTTP contracts in `modules/structs/audit.go`, `routers/api/v1/audit/investigation.go` and `routers/api/v1/api.go`. Audit policy writes with safe change details.
- [ ] T014 [US1] Wire Admin and Org Audit investigation and site-only policy controls into `routers/web/web.go`, `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/admin/audit/list.tmpl`, `templates/shared/audit/list.tmpl`, `templates/org/settings/audit_logs.tmpl` and `options/locale/locale_en-US.json`.

## Phase 4 — US2 Retain and verify audit evidence (P1)

**Goal** — Preserve held records and account for protected records and authorized expiry.

**Independent test** — Apply overlapping holds to aged records, run cleanup, lift holds and repeat. Verify authorized expiry, then check that seeded edits, forgeries, missing rows, a truncated tail and rollback fail verification. Check incomplete witness evidence reports inconclusive coverage.

- [ ] T015 [P] [US2] Cover retention, hold, integrity and verification HTTP contracts, overlapping holds, hold-versus-purge ordering, protected control changes and denied manual modification in `tests/integration/audit_compliance_retention_test.go`.
- [ ] T016 [P] [US2] Exercise the witness transport contract and verify edits, forged and reordered rows, gaps, truncation, rollback, witnessed expiry, crash recovery and unavailable evidence in `services/audit/integrity_test.go`.
- [ ] T017 [US2] Persist and validate holds and retention settings and implement bounded cleanup under the common control lock in `models/audit/retention.go`, `modelmigration/v29/v370.go`, `services/audit/retention.go` and `services/cron/tasks_basic.go`. See `data-model.md` for Audit control.retention default, Audit control.purge revision, Legal hold.ID, Legal hold.organization ID, Legal hold.account ID, Legal hold.UTC start, Legal hold.exclusive end and Legal hold.creation and lift metadata. Serialize hold changes with purge and recheck eligibility before deletion.
- [ ] T018 [US2] Implement versioned canonical hashes and durable transaction markers in `models/audit/integrity.go` and `modelmigration/v29/v370.go`. See `data-model.md` for Integrity metadata.installation ID, Integrity metadata.epoch ID, Integrity metadata.canonical format version, Integrity metadata.previous digest, Integrity metadata.current digest, Integrity metadata.committed range marker, Integrity metadata.witness operation ID and Audit control.integrity epoch.
- [ ] T019 [US2] Implement operator-configured authenticated witness reads and appends in `modules/setting/audit.go`, `custom/conf/app.example.ini` and `services/audit/witness.go` per the feature's `contracts/transport.md`. Coordinate prepare, commit/finalize and proven abort with append and purge in `services/audit/compliance.go` and `services/audit/retention.go`. Reconcile on restart via `routers/init.go`, fence protected commits while a prepare is unresolved, and record coverage transitions.
- [ ] T020 [US2] Implement verification against latest authenticated ordered witness history in `services/audit/integrity.go`. Compare exact retained coverage and digest continuity with authorized omissions, report gaps and affected ranges, and distinguish failed from inconclusive verification.
- [ ] T021 [US2] Expose site-only retention, hold and integrity contracts and controls in `routers/api/v1/audit/retention.go`, `routers/api/v1/api.go`, `modules/structs/audit.go`, `routers/web/admin/audit.go`, `routers/web/web.go`, `templates/admin/audit/controls.tmpl` and `options/locale/locale_en-US.json`. Audit control outcomes through the same protected append path and expose no manual event changes.

## Phase 5 — US3 Forward evidence to a SIEM (P2)

**Goal** — Deliver sanitized events over HTTPS and TLS syslog with scoped management and durable recovery.

**Independent test** — Configure both destination scopes, interrupt one receiver, restart, replace its destination and observe routing, retries, health, explicit cancellation and unchanged IDs. Confirm both wire formats and block a receiver with a changed site policy.

- [ ] T022 [P] [US3] Cover destination, stream listing and cancellation HTTP contracts, scope gates, write-only authentication, concurrent claims, restart, replacement, retention and cancellation in `tests/integration/audit_compliance_stream_test.go`.
- [ ] T023 [P] [US3] Cover wire formats, acknowledgments, TLS identity and authentication, guarded connections, probes and sanitized failures with isolated receivers in `services/audit/transport_test.go`, per the feature's `contracts/transport.md`.
- [ ] T024 [US3] Persist generations and pending deliveries and enqueue exact event-time fan-out in the capture transaction in `models/audit/destination.go`, `models/audit/delivery.go`, `modelmigration/v29/v370.go` and `services/audit/compliance.go`. See `data-model.md` for Destination generation.ID, Destination generation.scope, Destination generation.transport, Destination generation.validated endpoint, Destination generation.authentication, Destination generation.creation and retirement times, Destination generation.sanitized probe state, Destination generation.state, Pending delivery.Generation FK, Pending delivery.event ID, Pending delivery.immutable sanitized payload, Pending delivery.attempt count, Pending delivery.next due time, Pending delivery.lease ID/expiry, Pending delivery.last sanitized failure class and Pending delivery.state.
- [ ] T025 [P] [US3] Implement guarded HTTPS NDJSON and RFC 5424/5425 TLS syslog senders and TLS-only probes in `services/audit/transport.go`, reusing `modules/egress/policy/`. Enforce current policy on each fresh connection, disable redirects and proxies, and expose sanitized outcomes.
- [ ] T026 [P] [US3] Implement generation rotation, retirement, audited cancellation and cancellation/claim serialization in `services/audit/destination.go` after T024. Retain original encrypted credentials while draining and report any attempt already on the wire.
- [ ] T027 [US3] Implement independent leased delivery and periodic probes with bounded batches, jittered retry and restart recovery in `services/audit/delivery.go`, `services/cron/tasks_basic.go` and `routers/init.go` after T025 and T026. Keep IDs stable on uncertain sends and summarize backlog and failures by generation.
- [ ] T028 [US3] Wire scoped destination management and health in `routers/api/v1/audit/destination.go`, `routers/api/v1/api.go`, `modules/structs/audit.go`, `routers/web/web.go`, `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/shared/audit/destination.tmpl` and `options/locale/locale_en-US.json`.

## Phase 6 — Polish and cross-cutting validation

- [ ] T029 [P] Add daily site-only usage reporting independent of purgeable events in `models/audit/usage.go`, `modelmigration/v29/v370.go`, `services/audit/usage.go`, `routers/api/v1/audit/usage.go`, `routers/api/v1/api.go`, `routers/web/admin/audit.go` and `templates/admin/audit/usage.tmpl`. See `data-model.md` for Daily usage.UTC date, Daily usage.counters, Daily usage.effective retention and Daily usage.hold coverage. Wire counters to recording, queries, exports, delivery attempts and purge.
- [ ] T030 [P] Cover the privileged browser journeys and site-only usage contract in `tests/e2e/audit-compliance.test.ts` and `tests/integration/audit_compliance_usage_test.go`.
- [ ] T031 [P] Document enablement, legacy behavior, roles, evidence handling, witness provisioning, retention, receiver configuration and recovery in `docs/audit-compliance.md`.
- [ ] T032 Run `make fmt`, `make generate-swagger` and the applicable lint targets in `Makefile`, including Go and templates. Verify generated API documentation in `templates/swagger/v1-swagger.generated.json` and run the targeted package, integration and browser checks in the feature's `quickstart.md`.
- [ ] T033 Run supported database checks and release acceptance against `specs/001-audit-compliance-streaming/quickstart.md`, including the external SIEM outage and throughput pilot and the timed administrator exercise. Record results against SC-001–SC-006 in `specs/001-audit-compliance-streaming/acceptance-results.md` before broad rollout.

## Dependencies and execution order

```text
Setup → Foundation → US1 capture and investigation
                         ├─→ US2 retention and integrity ─┐
                         └─→ US3 destination and delivery ─┴─→ Polish and release acceptance
```

US2 and US3 each reuse the US1 capture boundary. Deliver US2 before US3 in priority order when working sequentially. If work overlaps, sequence edits to shared migration, capture, routing and startup files. The final hold-and-delivery regression requires both stories. Write each story's contract and regression tests before implementing the corresponding behavior.

### Parallel examples

- **US1** — T005 covers investigation while T006 covers capture and masking.
- **US2** — T015 covers administrator workflows while T016 exercises the witness interface and verification.
- **US3** — T022 covers management and durability while T023 exercises transport. After T024, T025 and T026 can proceed in parallel.
- **Polish** — T029 adds usage, T030 writes acceptance tests and T031 updates operator documentation. Run T032 after they converge, then T033.

## Implementation strategy

Deliver setup, foundation and US1 as the first independently testable increment. Add US2 for legal holds and witnessed integrity, then US3 for SIEM delivery. Complete cross-cutting reporting, supported database checks and the pilot before broad rollout. US1 is the suggested MVP for investigation validation.
