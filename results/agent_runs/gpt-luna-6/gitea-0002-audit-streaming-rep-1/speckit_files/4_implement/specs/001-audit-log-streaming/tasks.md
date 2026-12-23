---

description: "Task list for audit log and compliance streaming"
---

# Tasks: Audit Log and Compliance Streaming

**Input**: Design documents from `/specs/001-audit-log-streaming/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md), [research.md](research.md), [contracts/](contracts/)

**Tests**: The specification gives an independent test scenario for each user story; focused unit and integration test tasks are included.

**Organization**: Tasks are grouped by user story. Existing Gitea audit logging, routes, and pages are extended.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because files and prerequisites do not overlap.
- **[Story]**: User story the task implements.
- Every task names the source or test file to change.

## Phase 1: Setup

**Purpose**: Project initialization and basic structure.

The existing Gitea project and audit package structure already provide the required setup; no initialization task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Extend the shared event schema and recording path required by all stories.

**⚠️ CRITICAL**: Complete this phase before implementing any user story.

- [X] T001 [P] Add migration coverage for event and compliance schema changes in `modelmigration/v29/v370_test.go`.
- [X] T002 Add and register the next audit compliance migration in `modelmigration/v29/v370.go` and `modelmigration/migrations.go`; extend `audit_event`, add destination, outbox, hold, policy, and integrity tables, and persist the per-user service-account designation.
- [X] T003 Extend the event persistence model and indexes in `models/audit/audit_event.go`; use `data-model.md` definitions for Audit event.id, Audit event.timestamp, Audit event.action, Audit event.outcome, Audit event.actor, Audit event.impersonator, Audit event.target, Audit event.scope, Audit event.origin, Audit event.source_address, Audit event.context, Audit event.previous_hash, and Audit event.event_hash.
- [X] T004 Add site-wide audit policy persistence in `models/audit/policy.go`; use `data-model.md` definitions for Audit policy.retention_age, Audit policy.sensitive_field_names, Audit policy.integrity_enabled, and Audit policy.service_account_status.
- [X] T005 Add recursive, case-insensitive sensitive-field redaction in `services/audit/redact.go` for nested maps and arrays before event persistence or derived payload creation, with defaults covering common password, token, secret, and private-key field names.
- [X] T006 Extend event creation in `services/audit/event.go` to preserve event-time actor/target snapshots, stable identity, outcome, scope, and canonical redacted payload for query and delivery paths.

**Checkpoint**: Shared event storage and safe recording are ready for story work.

---

## Phase 3: User Story 1 - Investigate privileged activity (Priority: P1) 🎯 MVP

**Goal**: Let site and organization administrators search, page through, and export authorized audit events using the same filters and results.

**Independent Test**: Record a privileged organization change, find it through the web and REST interfaces using matching filters, verify paging/export completeness, and confirm an organization administrator cannot retrieve another organization's events.

### Tests for User Story 1

- [X] T007 [P] [US1] Add query-filter, ordering, and scope tests in `services/audit/scoped_test.go`.
- [X] T008 [P] [US1] Add REST authorization, web/API parity, pagination, and NDJSON export integration tests in `tests/integration/audit_query_test.go`.

### Implementation for User Story 1

- [X] T009 [US1] Complete the privileged action catalogue in `models/audit/action.go` for authentication, repository, organization, package, Actions, and administration operations covered by FR-001.
- [X] T010 [US1] Record covered privileged successes, denials, and failures with affected-field context across `routers/web/auth/`, `routers/web/repo/`, `routers/web/org/`, `routers/api/v1/`, and `routers/private/`.
- [X] T011 [US1] Implement time, actor, action, target, and scope filters with deterministic `(timestamp, id)` ordering and page bounds in `models/audit/audit_event.go`.
- [X] T012 [US1] Share the filtered query and high-water-bounded NDJSON export logic between web and API readers in `services/audit/search.go` and `services/audit/export.go`.
- [X] T013 [US1] Add event response types and site/organization list and export handlers from `contracts/audit-api.yaml` in `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go`, `routers/api/v1/api.go`, and `routers/api/v1/swagger/`.
- [X] T014 [US1] Add shared filters, event detail presentation, and scoped search behavior in `routers/web/shared/audit/audit.go` and `templates/shared/audit/list.tmpl`.
- [X] T015 [US1] Connect site and organization audit pages and export links in `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `routers/web/web.go`, `templates/admin/audit/list.tmpl`, and `templates/org/settings/audit_logs.tmpl`.

**Checkpoint**: A site administrator can search instance-wide; an organization administrator can search and export only their own events.

---

## Phase 4: User Story 2 - Send events to a SIEM (Priority: P1)

**Goal**: Configure site and organization destinations and deliver matching redacted events with durable retries and visible health.

**Independent Test**: Configure secure HTTPS and TLS syslog receivers, verify correct redacted event delivery and routing, interrupt one receiver, and confirm pending work, retry, stable event identity, and health recovery.

### Tests for User Story 2

- [X] T016 [P] [US2] Add destination validation, routing, retry-state, and payload-format tests in `services/audit/stream_test.go`.
- [X] T017 [P] [US2] Add HTTPS/syslog delivery, destination scope, retry, duplicate identity, and health integration tests in `tests/integration/audit_stream_test.go`.

### Implementation for User Story 2

- [X] T018 [P] [US2] Add destination persistence and ownership validation in `models/audit/destination.go`; follow `data-model.md` definitions for Stream destination.id, Stream destination.scope_type, Stream destination.scope_id, Stream destination.format, Stream destination.endpoint, Stream destination.authentication, Stream destination.active, Stream destination.owner_id, Stream destination.created_at, Stream destination.updated_at, Stream destination.health_status, Stream destination.last_success_at, Stream destination.last_failure_at, and Stream destination.last_error.
- [X] T019 [P] [US2] Add durable per-event delivery persistence in `models/audit/delivery.go`; follow `data-model.md` definitions for Delivery outbox row.id, Delivery outbox row.event_id, Delivery outbox row.destination_id, Delivery outbox row.status, Delivery outbox row.attempt_count, Delivery outbox row.next_attempt_at, Delivery outbox row.last_attempt_at, Delivery outbox row.delivered_at, and Delivery outbox row.last_error.
- [X] T020 [US2] Validate destination protocols and egress policy and encrypt optional credentials in `services/audit/destination.go` using `modules/egress/policy` and `modules/secret`.
- [X] T021 [US2] Route each event to its applicable site and organization destinations and create durable outbox rows in `services/audit/routing.go`.
- [X] T022 [US2] Implement batched NDJSON-over-HTTPS and RFC 5424-over-TLS delivery with bounded retries and unchanged event IDs in `services/audit/delivery.go`, following `contracts/audit-streaming.md`.
- [X] T023 [US2] Dispatch persisted pending work through `modules/queue`, restore work after restart, and update destination health from delivery and periodic connection checks in `services/audit/worker.go`.
- [X] T024 [US2] Add site and organization destination forms, server-side ownership checks, and health views in `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `routers/web/web.go`, `templates/admin/audit/destinations.tmpl`, `templates/org/settings/audit_destination.tmpl`, and `options/locale/locale_en-US.json`.

**Checkpoint**: Each destination receives only its authorized event set, and delivery failures remain visible and retryable.

---

## Phase 5: User Story 3 - Preserve and verify audit evidence (Priority: P2)

**Goal**: Apply configurable retention with legal-hold exemptions and let site administrators verify the retained event sequence.

**Independent Test**: Expire held and unheld records, run cleanup, verify only unheld expired records are removed, then validate intact and altered histories and review the visible status.

### Tests for User Story 3

- [X] T025 [P] [US3] Add hold matching, retention cleanup, and integrity-chain unit tests in `services/audit/retention_test.go` and `services/audit/integrity_test.go`.
- [X] T026 [P] [US3] Add cleanup, hold lifecycle, and altered/deleted/reordered event integration tests in `tests/integration/audit_retention_test.go`.

### Implementation for User Story 3

- [X] T027 [P] [US3] Add legal-hold persistence and matching queries in `models/audit/hold.go`; follow `data-model.md` definitions for Legal hold.id, Legal hold.organization_id, Legal hold.user_id, Legal hold.from, Legal hold.until, Legal hold.created_by, Legal hold.created_at, Legal hold.lifted_by, and Legal hold.lifted_at.
- [X] T028 [US3] Apply retention age and active-hold matching during cleanup, exempt events matching all specified hold criteria, and register cleanup with the existing cron task in `services/audit/retention.go` and `services/cron/tasks_extended.go`.
- [X] T029 [P] [US3] Create and validate the event hash chain and persisted integrity results in `models/audit/integrity.go` and `services/audit/integrity.go`; follow `data-model.md` definitions for Integrity checkpoint.last_covered_event_id, Integrity checkpoint.chain_head_digest, Integrity checkpoint.checkpoint_at, Integrity check result.check_at, Integrity check result.requesting_site_administrator, Integrity check result.status, Integrity check result.first_mismatched_or_missing_sequence_id, and Integrity check result.error_category, retaining checkpoints after payload cleanup.
- [X] T030 [US3] Add site-admin retention, legal-hold, and integrity actions with audit recording and persistent status display in `routers/web/admin/audit.go`, `templates/admin/audit/retention.tmpl`, and `templates/admin/audit/integrity.tmpl`.

**Checkpoint**: Retention preserves every event matched by an active hold, and integrity failures remain visible until resolved or a later valid check.

---

## Phase 6: User Story 4 - Manage audit scope and confidentiality (Priority: P2)

**Goal**: Give site administrators control of redaction, service-account policy, audit activation visibility, and instance-wide audit settings while limiting organization administrators to their own destination.

**Independent Test**: Configure case-insensitive nested-field redaction, verify stored and delivered values are masked, verify routine service-account actions are excluded while privileged activity and designation changes remain, and confirm inactive mode is reported accurately.

### Tests for User Story 4

- [X] T031 [P] [US4] Add nested/case-insensitive redaction and service-account policy tests in `services/audit/redact_test.go` and `services/audit/policy_test.go`.
- [X] T032 [P] [US4] Add settings authorization, opt-in/inactive state, redaction persistence, and service-account integration tests in `tests/integration/audit_controls_test.go`.

### Implementation for User Story 4

- [X] T033 [US4] Preserve the operator opt-in, expose whether recording is active, and prevent inactive audit surfaces from claiming compliance functions are running in `modules/setting/audit.go` and `services/audit/event.go`.
- [X] T034 [US4] Apply the configured sensitive-field policy before storage and delivery and enforce routine versus privileged service-account recording in `services/audit/redact.go`, `services/audit/event.go`, and `models/user/user.go`.
- [X] T035 [US4] Add site-admin redaction and service-account controls, audit each control change, and enforce server-side separation from organization destination settings in `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `routers/web/web.go`, `templates/admin/audit/policy.tmpl`, and `options/locale/locale_en-US.json`.

**Checkpoint**: Sensitive values are masked at source, service-account exclusions preserve privileged coverage, and administrators see only controls within their scope.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Align operator guidance and generated API documentation with the implemented workflows.

- [X] T036 [P] Update `specs/001-audit-log-streaming/quickstart.md` to match the final settings, routes, and validation steps after implementation.
- [X] T037 Refresh generated Swagger artifacts for the audit endpoints using `make generate-swagger` and review `routers/api/v1/swagger/`.
- [X] T038 Run the repository's relevant Go, template, and JSON lint targets from `Makefile` for the changed implementation files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No work required; the existing project structure is reused.
- **Foundational (Phase 2)**: Completes shared schema, event recording, and redaction before any story begins.
- **User Stories (Phases 3–6)**: Depend on the foundation. Stories can then proceed in parallel when separate files are assigned; within a story, tests precede implementation.
- **Polish (Phase 7)**: Depends on the stories selected for delivery.

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2; provides the query, event instrumentation, and server-enforced reader scope.
- **US2 (P1)**: Can start after Phase 2; uses the shared redacted event payload and can proceed independently of US1's UI/API query work.
- **US3 (P2)**: Can start after Phase 2; uses the shared event identity and recorder for audited retention, hold, and integrity changes.
- **US4 (P2)**: Can start after Phase 2; settings-change audit records use the foundational recorder. It shares the recording path with US1 and should integrate after that shared work is available.

### Within Each User Story

- Test tasks precede implementation tasks in their story.
- Persistence and service logic precede handlers and templates.
- Shared-file tasks are sequential; tasks marked `[P]` use separate files and have no unfinished dependencies.

### Parallel Opportunities

- T001 is independent of event implementation; T002–T006 follow the schema, policy, redaction, and recording dependencies.
- US1 query tests and integration tests (T007–T008) can run in parallel; catalogue completion (T009) starts instrumentation (T010).
- US2 delivery tests (T016–T017) can run in parallel; destination and outbox models (T018–T019) use separate files.
- US3 unit and integration tests (T025–T026) can run in parallel, as can integrity-chain and hold-model implementation (T027, T029) after the schema is ready.
- US4 redaction and policy tests (T031–T032) can run in parallel.
- After Phase 2, US1, US2, and US3 can proceed independently; US4 can begin in parallel but its settings-change auditing integrates with the shared recorder.

---

## Parallel Example: User Story 1

```bash
# Prepare the independent test files and catalogue work together:
Task: "Add query-filter, ordering, and scope tests in services/audit/scoped_test.go"
Task: "Add REST and export integration tests in tests/integration/audit_query_test.go"
Task: "Complete the privileged action catalogue in models/audit/action.go"
```

## Parallel Example: User Story 2

```bash
# These tasks use separate files after the event foundation is complete:
Task: "Add destination persistence in models/audit/destination.go"
Task: "Add delivery outbox persistence in models/audit/delivery.go"
Task: "Add delivery tests in services/audit/stream_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete the shared schema, event recording, and redaction foundation.
2. Complete User Story 1 and independently verify web/API parity, authorization, paging, and export.
3. Deploy or demonstrate searchable, scoped audit history before enabling SIEM delivery or compliance administration.

### Incremental Delivery

1. Complete Phase 2 and User Story 1 for queryable investigation (MVP).
2. Add User Story 2 for durable SIEM delivery.
3. Add User Story 3 for retention, legal holds, and integrity verification.
4. Add User Story 4 for policy controls, confidentiality, and service-account handling.

