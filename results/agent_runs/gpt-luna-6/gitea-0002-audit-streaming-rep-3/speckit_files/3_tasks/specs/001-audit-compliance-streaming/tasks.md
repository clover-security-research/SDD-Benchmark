---

description: "Task list for Audit Log and Compliance Streaming"
---

# Tasks: Audit Log and Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/audit-api.yaml

**Tests**: The specification defines independent acceptance criteria but does not request test-first development or test tasks. Verification criteria are listed for each story; implementation should use the repository's existing test guidance while delivering them.

**Organization**: Tasks are grouped by user story to enable independent implementation and verification of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel after dependencies are complete (different files, no incomplete-task dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- Include repository file paths in task descriptions

## Phase 1: Setup (Shared Persistence Model)

**Purpose**: Define the shared event, policy, and account model used by all stories.

- [ ] T001 Extend `models/audit/audit_event.go` with structured event fields, add `models/audit/audit_settings.go`, add `is_service_account` to `models/user/user.go`, and register the model types in `models/db/models.go`; follow `data-model.md` for `Audit event.event_id`, `Audit event.action`, `Audit event.actor_type`, `Audit event.actor_credential`, `Audit event.scope_type`, `Audit event.organization_id`, `Audit event.outcome`, `Audit event.occurred_at`, `Audit event.source_ip`, `Audit event.context`, `Audit settings.retention_days`, `Audit settings.sensitive_fields`, and `Service-account designation.is_service_account`.
- [ ] T002 Add `models/audit/audit_destination.go` and `models/audit/audit_delivery.go`, and register both in `models/db/models.go`; follow `data-model.md` for `Audit destination.scope_type`, `Audit destination.scope_id`, `Audit destination.protocol`, `Audit destination.format`, `Audit destination.endpoint`, `Audit destination.authentication`, `Audit destination.enabled`, `Audit destination.health_status`, `Audit destination.last_success_at`, `Audit destination.last_failure_at`, `Audit destination.last_error`, `Audit destination.deleted_at`, `Audit delivery.event_id`, `Audit delivery.destination_id`, `Audit delivery.status`, `Audit delivery.attempt_count`, `Audit delivery.next_attempt_at`, `Audit delivery.delivered_at`, `Audit delivery.last_status_code`, and `Audit delivery.last_error`.
- [ ] T003 Add `models/audit/audit_hold.go` and `models/audit/audit_integrity.go`, and register both in `models/db/models.go`; follow `data-model.md` for `Legal hold.scope_type`, `Legal hold.scope_id`, `Legal hold.from_time`, `Legal hold.until_time`, `Legal hold.reason`, `Legal hold.released_at`, `Integrity manifest.sequence`, `Integrity manifest.event_id`, `Integrity manifest.payload_digest`, `Integrity manifest.previous_digest`, `Integrity manifest.entry_digest`, and `Integrity manifest.payload_pruned_at`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist the shared model portably and initialize runtime policy before story work begins.

**⚠️ CRITICAL**: All user stories depend on this phase.

- [ ] T004 Add the next v29 schema migration in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go` for the extended event/user columns and new settings, destination, delivery, hold, and integrity tables.
- [ ] T005 Initialize the audit settings singleton from `modules/setting/audit.go` and the migration in `modelmigration/v29/v370.go`, retaining `[audit].RECORD_OUTPUT` as disabled by default, using 365 days when no retention override exists, and preserving any explicit `[audit].RETENTION_DAYS` value.

**Checkpoint**: Shared persistence and default-off configuration are ready; story implementation can begin.

---

## Phase 3: User Story 1 - Record and protect privileged activity (Priority: P1) 🎯 MVP

**Goal**: Record attributable privileged events with useful change context while redacting secrets before persistence.

**Independent Test**: With compliance auditing enabled, perform covered authentication, repository, organization, package, Actions, and administration changes; confirm events contain actor, action, target, outcome, time, source IP or unavailable marker, and relevant context; confirm before/after fields and nested sensitive values are stored safely; confirm ordinary service-account activity is omitted while audit, security, identity, and designation changes remain recorded.

### Implementation for User Story 1

- [ ] T006 [US1] Implement recursive, case-insensitive sensitive-field redaction before event serialization in `services/audit/event.go`; use `data-model.md` as canonical for `Audit settings.sensitive_fields` and `Audit event.context`.
- [ ] T007 [US1] Extend event creation and actor resolution in `services/audit/event.go` and `services/audit/actor.go` to populate stable IDs, actor kind/reference, scope and target, outcome, UTC time, explicit unavailable source IP, relevant before/after context, and surfaced write failures; follow `data-model.md` for `Audit event.event_id`, `Audit event.actor_type`, `Audit event.actor_credential`, `Audit event.scope_type`, `Audit event.organization_id`, `Audit event.outcome`, `Audit event.occurred_at`, and `Audit event.source_ip`.
- [ ] T008 [P] [US1] Instrument authentication and site-administration privileged changes and identifiable denied/failed attempts in `routers/web/auth/*.go`, `routers/api/v1/admin/*.go`, and `services/auth/*.go`, passing action-specific target and safe change context to `services/audit`.
- [ ] T009 [P] [US1] Instrument repository, organization, package, and Actions privileged changes and identifiable denied/failed attempts in `routers/web/repo/*.go`, `routers/web/org/*.go`, `routers/web/package/*.go`, `routers/api/v1/repo/*.go`, `routers/api/v1/org/*.go`, `routers/api/v1/packages/*.go`, and `routers/api/v1/user/runners.go`.
- [ ] T010 [US1] Apply service-account filtering and protected-action exceptions in `services/audit/event.go`, then add site-admin mark/unmark handling in `routers/api/v1/admin/user.go`, register it in `routers/api/v1/api.go`, and document it in `routers/api/v1/swagger/user.go`; use `data-model.md` for `Service-account designation.is_service_account`.

**Checkpoint**: A representative privileged action can be traced in the stored event with secrets masked and service-account exceptions respected.

---

## Phase 4: User Story 2 - Search and export authorized audit activity (Priority: P1)

**Goal**: Let site administrators search all retained events and organization administrators search only their own organization's events, with matching NDJSON export.

**Independent Test**: Seed instance and multiple-organization events; verify role-specific scope enforcement for every query and export, filters and stable pagination, no cross-organization or instance-only disclosure, and redacted newline-delimited JSON matching the interactive query.

### Implementation for User Story 2

- [ ] T011 [US2] Extend the shared query and export logic in `models/audit/audit_event.go`, `services/audit/scoped.go`, and `services/audit/export.go` with time, actor, action, target, scope filters, authorization-derived organization boundaries, stable ordering, pagination, and NDJSON serialization; follow `data-model.md` for `Audit event.scope_type`, `Audit event.organization_id`, and `Audit event.occurred_at`.
- [ ] T012 [US2] Add site and organization audit search/export handlers in `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, register routes in `routers/api/v1/api.go`, and document contract parameters and responses in `routers/api/v1/swagger/admin.go` and `routers/api/v1/swagger/org.go` according to `contracts/audit-api.yaml`.
- [ ] T013 [US2] Extend `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/admin/audit/list.tmpl`, and `templates/org/settings/audit_logs.tmpl` with authorized filters, paging, and NDJSON export controls using the shared scoped query behavior.

**Checkpoint**: Site and organization administrators can independently query and export only the events within their authorization scope.

---

## Phase 5: User Story 3 - Forward events to an external SIEM (Priority: P2)

**Goal**: Configure site and organization destinations and reliably deliver redacted events in NDJSON or RFC 5424 over TLS with visible health.

**Independent Test**: Configure site and organization destinations, generate events at both scopes, and verify additive scope routing, redacted delivery in each selected format, retries and retained outbox records during an outage, administrator-visible status, and rejection of destinations disallowed by egress policy.

### Implementation for User Story 3

- [ ] T014 [P] [US3] Implement destination validation and secret handling in `services/audit/destination.go`, encrypting authentication through `modules/secret` and `setting.SecretKey`, requiring HTTPS or TLS syslog, and enforcing `modules/egress` policy at configuration, dial, and redirect time; follow `data-model.md` for `Audit destination.protocol`, `Audit destination.format`, `Audit destination.endpoint`, and `Audit destination.authentication`.
- [ ] T015 [P] [US3] Create durable, unique event/destination outbox rows and scope-additive routing in `services/audit/delivery.go`; follow `data-model.md` for `Audit destination.scope_type`, `Audit destination.scope_id`, `Audit delivery.event_id`, and `Audit delivery.destination_id`.
- [ ] T016 [US3] Implement bounded asynchronous batch delivery for NDJSON and TLS RFC 5424, at-least-once retry/backoff, sanitized health state, and periodic probes in `services/audit/stream.go` and `services/cron/tasks_extended.go`; follow `data-model.md` for `Audit delivery.status`, `Audit delivery.attempt_count`, `Audit delivery.next_attempt_at`, `Audit delivery.delivered_at`, `Audit delivery.last_status_code`, `Audit delivery.last_error`, `Audit destination.health_status`, `Audit destination.last_success_at`, `Audit destination.last_failure_at`, and `Audit destination.last_error`.
- [ ] T017 [US3] Add site and organization destination management handlers in `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, register them in `routers/api/v1/api.go`, and document requests/responses in `routers/api/v1/swagger/admin.go` and `routers/api/v1/swagger/org.go` according to `contracts/audit-api.yaml`; never return destination authentication values.
- [ ] T018 [US3] Add site and organization destination configuration and delivery-health views in `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/admin/audit/list.tmpl`, and `templates/org/settings/audit_logs.tmpl`, limiting organization administrators to their own destination.

**Checkpoint**: Administrators can configure destinations and observe delivery health while failed deliveries remain available for retry.

---

## Phase 6: User Story 4 - Retain evidence and verify its integrity (Priority: P2)

**Goal**: Apply configurable retention with legal holds, preserve pending deliveries, and report tampering or unexplained loss through an integrity check.

**Independent Test**: Apply a retention cutoff and overlapping organization, user, and time-range holds; confirm only expired unheld events without pending deliveries are pruned; release a hold and repeat cleanup; verify valid history, then check controlled payload edits, unexplained omissions, and reordered manifest entries are reported.

### Implementation for User Story 4

- [ ] T019 [P] [US4] Implement hold creation/release provenance and retention cleanup in `models/audit/audit_event.go`, `models/audit/audit_hold.go`, `services/audit/retention.go`, and `services/cron/tasks_extended.go`, preserving events matching active holds or pending deliveries and marking pruned payloads in the manifest; follow `data-model.md` for `Audit settings.retention_days`, `Legal hold.scope_type`, `Legal hold.scope_id`, `Legal hold.from_time`, `Legal hold.until_time`, `Legal hold.reason`, `Legal hold.released_at`, `Audit delivery.status`, and `Integrity manifest.payload_pruned_at`.
- [ ] T020 [P] [US4] Append a hash-linked integrity manifest entry atomically with each event and advance the shared chain head with conflict retry in `models/audit/audit_integrity.go` and `services/audit/event.go`; follow `data-model.md` for `Integrity manifest.sequence`, `Integrity manifest.event_id`, `Integrity manifest.payload_digest`, `Integrity manifest.previous_digest`, and `Integrity manifest.entry_digest`.
- [ ] T021 [US4] Implement integrity verification for sequence continuity, hash links, event presence, and retained payload digests in `services/audit/integrity.go`, then expose the result through `routers/api/v1/admin/audit.go`, `routers/api/v1/api.go`, and `routers/api/v1/swagger/admin.go` according to `contracts/audit-api.yaml`.
- [ ] T022 [US4] Add site-admin audit settings and legal-hold API handlers in `routers/api/v1/admin/audit.go`, register them in `routers/api/v1/api.go`, and document their contracts in `routers/api/v1/swagger/admin.go`; audit every settings, hold, and release change.
- [ ] T023 [US4] Add retention, sensitive-field, legal-hold, and integrity-check controls to `routers/web/admin/audit.go` and `templates/admin/audit/list.tmpl`, displaying hold and validation status without exposing event mutation or deletion controls.

**Checkpoint**: Retention honors holds and delivery state, and an administrator can verify integrity and inspect reported failures.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Keep operator guidance aligned with the delivered configuration and verification flow.

- [ ] T024 Update the `[audit]` and audit cleanup comments in `custom/conf/app.example.ini` and reconcile operator steps in `specs/001-audit-compliance-streaming/quickstart.md` with the default-off gate, 365-day default, runtime controls, destination setup, holds, and integrity verification.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Defines the shared persisted entities; complete T001–T003 before migrations.
- **Foundational (Phase 2)**: T004 depends on Phase 1; T005 depends on T004. This phase blocks all stories.
- **User Stories (Phase 3+)**: Each starts after Phase 2. US1 provides the shared event-writing behavior consumed by streaming and integrity work. US2 is otherwise independent. US3 delivery and US4 integrity integration depend on US1 event creation/redaction (T006–T007); their administrative/query interfaces can be implemented against seeded records after the foundation.
- **Polish (Phase 7)**: Depends on all selected stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **User Story 2 (P1)**: Starts after Phase 2; query/export can be verified with seeded events and is independent of US1 instrumentation.
- **User Story 3 (P2)**: Destination administration can start after Phase 2; event delivery integration depends on US1's redacted event writer (T006–T007).
- **User Story 4 (P2)**: Hold and retention administration can start after Phase 2; integrity appends depend on US1's event writer (T006–T007).

### Within Each User Story

- Shared models and migrations precede story work.
- Redaction and event construction precede event-source instrumentation and delivery/integrity integration.
- Query logic precedes API handlers; handlers precede UI integration.
- Destination validation and outbox creation can proceed in parallel; the worker depends on outbox persistence.
- Hold-aware cleanup and integrity append work can proceed in parallel after the event model is available; verification depends on manifest writes.

### Parallel Opportunities

- T008 and T009 can proceed in parallel after T006–T007 because they instrument separate action-domain files.
- T014 and T015 can proceed in parallel after the event writer is ready; they implement separate destination and outbox files.
- T019 and T020 can proceed in parallel after the event writer is ready; they implement separate retention and integrity model/service paths.
- US2 can proceed alongside US1, and destination/hold administration can proceed alongside the dependent event-delivery and integrity work after Phase 2.

---

## Parallel Examples

### User Story 1

```text
After T006–T007:
Task: T008 Instrument authentication and site-administration actions in routers/web/auth/, routers/api/v1/admin/, and services/auth/.
Task: T009 Instrument repository, organization, package, and Actions in their router files.
```

### User Story 2

```text
After Phase 2:
Task: T011 Extend shared scoped query and export logic in models/audit/audit_event.go and services/audit/.
```

### User Story 3

```text
After T006–T007:
Task: T014 Validate and protect site/org destinations in services/audit/destination.go.
Task: T015 Persist applicable event/destination deliveries in services/audit/delivery.go.
```

### User Story 4

```text
After T006–T007:
Task: T019 Implement legal holds and cleanup in models/audit/, services/audit/retention.go, and services/cron/tasks_extended.go.
Task: T020 Append integrity evidence in models/audit/audit_integrity.go and services/audit/event.go.
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational migrations and default-off configuration.
3. Complete Phase 3: User Story 1 recording, attribution, redaction, and service-account behavior.
4. Verify User Story 1 independently using its acceptance criteria.
5. Deliver the protected audit record as the MVP; add search/export, streaming, and retention/integrity in subsequent increments.

### Incremental Delivery

1. Complete Setup + Foundational → persistence ready.
2. Add User Story 1 → verify event capture and redaction → MVP.
3. Add User Story 2 → verify scope-safe query and export.
4. Add User Story 3 → verify durable external delivery and health reporting.
5. Add User Story 4 → verify holds, retention, and integrity evidence.

### Parallel Team Strategy

1. Complete shared model and migration work together.
2. After Phase 2, assign US1 action-domain instrumentation and US2 query/API work in parallel.
3. After the event writer is ready, develop destination delivery and retention/integrity paths alongside their separate administration interfaces.

---

## Notes

- `[P]` tasks touch separate files and have no dependency on unfinished tasks.
- `[Story]` labels map tasks to the user stories in `spec.md`.
- `data-model.md` is the canonical source for constrained field behavior; model tasks cite each constrained entity field explicitly.
- Test tasks were omitted because the feature specification does not request TDD or new tests.
