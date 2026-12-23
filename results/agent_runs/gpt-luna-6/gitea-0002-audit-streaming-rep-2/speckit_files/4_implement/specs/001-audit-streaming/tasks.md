---
description: "Task list for Audit Log and Compliance Streaming"
---

# Tasks: Audit Log and Compliance Streaming

**Input**: Design documents from `/specs/001-audit-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: No separate test tasks are listed because the feature specification does not explicitly request test-first or test implementation tasks. Each story retains its independent test criteria.

**Organization**: Tasks are grouped by the four prioritized user stories so each feature increment can be implemented and reviewed independently after shared prerequisites.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other tasks in the phase because it edits separate files and has no unfinished dependency.
- **[Story]**: User story label from spec.md.
- Every task names the implementation file or files.

## Path Conventions

- Go backend packages, routers, templates, and migrations use the repository paths shown in plan.md.
- API request and response types belong in `modules/structs/`; Swagger definitions belong in `routers/api/v1/swagger/`.

## Phase 1: Setup

**Purpose**: The existing Gitea repository, audit packages, and migration framework already provide the project structure needed by this feature; no project initialization task is required.

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish feature gating, persistent schema, and the required event-recording path before story work begins.

- [X] T001 Add the audit opt-in setting, disabled default, retention initialization, and shared setting accessors in `modules/setting/audit.go` and `modules/setting/setting.go`.
- [X] T002 Add the versioned schema migration for audit event target/actor fields and the destination, delivery, retention, hold, sensitive-rule, service-account, and integrity tables in `modelmigration/v29/v370.go`; register it in `modelmigration/migrations.go`.
- [X] T003 Add an error-returning required-event recording path that accepts the caller's transaction where available and propagates persistence failures before success in `services/audit/event.go` and `models/audit/audit_event.go`.
- [X] T004 Add a shared recursive, case-insensitive sensitive-field redaction helper and invoke it before event serialization and persistence in `services/audit/redact.go` and `services/audit/event.go`.

**Checkpoint**: Opt-in configuration, schema, durable recording, and pre-persistence redaction are ready for story implementation.

## Phase 3: User Story 1 - Investigate privileged activity (Priority: P1) 🎯 MVP

**Goal**: Record covered privileged changes durably and let authorized site and organization administrators filter, inspect, and export only the events they may access.

**Independent Test**: Perform representative privileged changes in authentication, repository, organization, package, Actions, and administration areas. Verify authorized site queries and NDJSON exports include actor (including unknown), action, target, time, source IP, and redacted context; verify organization owners see only their organization and cannot request another scope.

### Implementation for User Story 1

- [X] T005 [P] [US1] Extend event persistence and query filters for actor type, first-class target, permitted scope, and stable timestamp-plus-ID paging in `models/audit/audit_event.go` and `models/audit/entity.go`; follow the canonical constraints for `AuditEvent.ActorType`, `AuditEvent.ScopeType`, `AuditEvent.TargetType`, and `AuditEvent.TimestampUnix` in `data-model.md`.
- [X] T006 [US1] Replace best-effort audit calls with the required recorder for privileged state-changing handlers across authentication, repository, organization, package, Actions, and administration under `routers/web/` and `routers/api/`; preserve actor, scope, action, target, relevant context, and error propagation.
- [X] T007 [P] [US1] Add site and organization event query/export API handlers with server-fixed authorization scope, filters, pagination, total-count headers, and paged NDJSON responses in `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go`, and `routers/api/v1/swagger/audit.go`.
- [X] T008 [P] [US1] Extend shared site and organization audit screens and web export handlers to expose filters and incrementally stream matching NDJSON while enforcing the opt-in and scope boundaries in `routers/web/shared/audit/audit.go`, `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/admin/audit/list.tmpl`, and `templates/shared/audit/list.tmpl`.

**Checkpoint**: User Story 1 is usable through authorized APIs and management screens, and event acceptance fails clearly if required audit persistence fails.

## Phase 4: User Story 2 - Stream audit events to SIEMs (Priority: P2)

**Goal**: Let site and organization administrators configure secure destinations and inspect asynchronous delivery health while events remain queryable through outages.

**Independent Test**: Configure HTTPS and TLS syslog receivers, record matching events, and verify redacted NDJSON or RFC 5424 delivery, stable IDs on retries, visible failure and health state, and blocked connections for destinations disallowed by instance network policy.

### Implementation for User Story 2

- [X] T009 [P] [US2] Implement destination persistence and accessors in `models/audit/destination.go`; enforce the canonical constraints for `StreamDestination.ScopeType`, `StreamDestination.ScopeID`, `StreamDestination.Kind`, `StreamDestination.Endpoint`, `StreamDestination.CredentialsEncrypted`, and `StreamDestination.ClientCertificateEncrypted` from `data-model.md`.
- [X] T010 [P] [US2] Implement durable per-event/per-destination outbox persistence in `models/audit/delivery.go`; enforce the canonical constraints for `DeliveryOutboxRecord.EventID`, `DeliveryOutboxRecord.DestinationID`, `DeliveryOutboxRecord.PayloadJSON`, `DeliveryOutboxRecord.Status`, `DeliveryOutboxRecord.AttemptCount`, `DeliveryOutboxRecord.NextAttemptUnix`, `DeliveryOutboxRecord.LastAttemptUnix`, `DeliveryOutboxRecord.DeliveredUnix`, and `DeliveryOutboxRecord.LastError` from `data-model.md`.
- [X] T011 [US2] Validate destination transport and network policy at connection time, encrypt credentials with the existing secret helper, and expose write-only credential handling in `services/audit/destination.go` and `modules/secret/secret.go`.
- [X] T012 [US2] Create destination-specific outbox work transactionally with eligible events and deliver bounded HTTPS NDJSON batches and RFC 5424 TLS syslog messages with stable event IDs, verified TLS, sanitized errors, and retryable status in `services/audit/event.go` and `services/audit/delivery.go`.
- [X] T013 [US2] Add managed outbox retry scheduling and periodic destination health probes, preserving pending work through event retention and recording visible status in `services/cron/tasks_extended.go` and `services/audit/delivery.go`.
- [X] T014 [P] [US2] Add site and organization destination API handlers for create, read, update, delete, and health status with server-side scope checks and credential redaction in `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go`, and `routers/api/v1/swagger/audit.go`.
- [X] T015 [P] [US2] Add site and organization destination management screens for transport settings, enable state, and delivery/health status in `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `templates/admin/audit/destinations.tmpl`, and `templates/org/settings/audit_destination.tmpl`.

**Checkpoint**: User Story 2 delivers eligible records asynchronously, retries without losing event availability, and exposes sanitized destination health.

## Phase 5: User Story 3 - Retain records and preserve evidence (Priority: P3)

**Goal**: Apply site retention with overlapping legal holds and provide tamper-evident validation that distinguishes authorized purges from unexplained changes.

**Independent Test**: Create expired and current events, apply overlapping organization/user/time holds, run cleanup, lift a hold, and verify only unheld expired events are purged. Validate intact history and altered history, confirming findings identify affected ranges and recorded purges separately.

### Implementation for User Story 3

- [X] T016 [P] [US3] Implement site retention policy persistence and zero-means-no-expiry behavior in `models/audit/retention.go`; follow the canonical `RetentionPolicy.RetentionDays` definition in `data-model.md`.
- [X] T017 [US3] Implement hold creation, matching, and lifting with retained history in `models/audit/hold.go` and `services/audit/hold.go`; enforce canonical constraints for `LegalHold.ScopeType`, `LegalHold.ScopeID`, `LegalHold.StartUnix`, `LegalHold.EndUnix`, `LegalHold.Reason`, `LegalHold.Active`, `LegalHold.CreatedBy`, `LegalHold.CreatedUnix`, `LegalHold.LiftedBy`, and `LegalHold.LiftedUnix` from `data-model.md`.
- [X] T018 [US3] Update scheduled cleanup to evaluate active holds in the purge transaction, append a purge marker before deleting event details, and retain pending delivery snapshots in `services/audit/retention.go`, `models/audit/audit_event.go`, and `services/cron/tasks_extended.go`.
- [X] T019 [US3] Implement serialized append-only event/purge hash-chain recording and on-demand validation results in `models/audit/integrity.go` and `services/audit/integrity.go`; enforce canonical constraints for `IntegrityEvidence.Sequence`, `IntegrityEvidence.RecordType`, `IntegrityEvidence.EventID`, `IntegrityEvidence.PreviousHash`, `IntegrityEvidence.RecordHash`, and `IntegrityEvidence.CreatedUnix` from `data-model.md`.
- [X] T020 [P] [US3] Add site administration API and UI for retention settings, hold placement/lifting, and integrity check requests/results in `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/swagger/audit.go`, `routers/web/admin/audit.go`, `templates/admin/audit/retention.tmpl`, `templates/admin/audit/holds.tmpl`, and `templates/admin/audit/integrity.tmpl`.

**Checkpoint**: Retention leaves evidence, any active matching hold prevents purge, and administrators can inspect integrity findings and authorized purge records.

## Phase 6: User Story 4 - Protect sensitive values and focus the log (Priority: P4)

**Goal**: Let site administrators configure redaction rules and service-account classifications while preserving auditability for security-impacting actions and classification changes.

**Independent Test**: Record nested contexts containing configured sensitive field names and verify stored, queried, exported, HTTPS, and syslog representations show `***`. Classify and unclassify an account, verify routine activity follows the disclosed exclusion policy, and verify security-impacting actions and classification changes remain recorded.

### Implementation for User Story 4

- [X] T021 [P] [US4] Implement site-scoped sensitive-field rule persistence, normalized case-insensitive matching, default credential rules, and auditable updates in `models/audit/sensitive_field_rule.go` and `services/audit/redact.go`; follow canonical constraints for `SensitiveFieldRule.FieldName` and `SensitiveFieldRule.Active` in `data-model.md`.
- [X] T022 [US4] Connect configured sensitive-field rules to the shared redactor for nested objects/arrays and event fields before persistence, query, export, or stream serialization in `services/audit/redact.go`, `services/audit/event.go`, `services/audit/export.go`, and `services/audit/delivery.go`.
- [X] T023 [P] [US4] Implement mark/unmark persistence and the disclosed routine-activity exclusion policy while retaining security-impacting activity and classification changes in `models/audit/service_account.go` and `services/audit/actor.go`; follow canonical constraints for `ServiceAccountClassification.UserID` and `ServiceAccountClassification.Active` in `data-model.md`.
- [X] T024 [P] [US4] Add site administrator API operations for sensitive-field settings and service-account list/classification changes, recording each mutation as an audit event in `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, and `routers/api/v1/swagger/audit.go`.
- [X] T025 [P] [US4] Add site management controls for sensitive-field rules and service-account classifications, including the visible activity exclusion policy, in `routers/web/admin/audit.go`, `templates/admin/audit/settings.tmpl`, and `templates/admin/audit/service_accounts.tmpl`.

**Checkpoint**: Configured secrets are redacted across every representation, and routine service-account activity is excluded only under the disclosed policy.

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Align the completed feature surfaces and operating guidance with the approved contracts.

- [X] T026 [P] Reconcile API and stream response shapes, authorization notes, and generated Swagger documentation with `specs/001-audit-streaming/contracts/audit-api.md`, `specs/001-audit-streaming/contracts/audit-stream.md`, and `routers/api/v1/swagger/audit.go`.
- [X] T027 Update the feature operator quickstart with final setting names, destination setup, retention/hold behavior, integrity checks, and the disclosed service-account policy in `specs/001-audit-streaming/quickstart.md`.

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Existing repository structure already satisfies project initialization; no task is needed.
- **Foundational (Phase 2)**: Complete T001–T004 before any user story.
- **User Stories (Phase 3+)**: Each starts after Phase 2. Story-specific dependencies are listed below.
- **Polish (Phase 7)**: Complete after the desired user stories and their contracts are implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; delivers the MVP independently.
- **User Story 2 (P2)**: Requires User Story 1's durable event model and query/export representation; its delivery rendering also uses the configured redaction path from User Story 4.
- **User Story 3 (P3)**: Requires User Story 1's durable event records; can proceed independently of destination delivery and service-account classification.
- **User Story 4 (P4)**: Requires Phase 2's shared redactor and event recorder; it extends redaction configuration and classification behavior. Complete its rule integration before enabling User Story 2 stream delivery.

### Within Each User Story

- Complete models and services before their API and UI handlers.
- Required event recording must be wired before a covered mutation can report success.
- Destination delivery must consume persisted outbox rows; network errors never block event persistence.
- Retention hold matching, purge markers, and event deletion must share the cleanup transaction.

### Parallel Opportunities

- T005 and independent handler coverage in US1 can proceed after the recording foundation; API and web surfaces T007–T008 edit separate files.
- In US2, T009 and T010 are separate model files; after them, admin/org API and UI surfaces T014–T015 can proceed in parallel with worker integration where dependencies allow.
- In US3, T016 and T017 are independent model/service areas; T020 can proceed after its API/UI dependencies are available.
- In US4, T021 and T023 use separate model areas, and T024–T025 can proceed in parallel after their respective services exist.
- Different stories can be assigned independently after Phase 2 except for the stated US1, US4, and US2 dependencies.

## Parallel Example: User Story 1

After the required recorder and event query interfaces are ready, split the site API, organization API, and web surfaces across separate files:

```text
Task T007: Implement scoped event query and NDJSON API handlers in routers/api/v1/admin/audit.go and routers/api/v1/org/audit.go
Task T008: Implement paged web query and NDJSON export in routers/web/admin/audit.go and routers/web/org/setting/audit.go
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: opt-in settings, schema, durable recording, and shared redaction.
2. Complete Phase 3: User Story 1 recording, scoped query, and paged export.
3. Validate the independent criteria for User Story 1 using the disposable instance scenarios in `specs/001-audit-streaming/quickstart.md`.
4. Deliver the investigation and export increment before adding streaming, retention, and account controls.

### Incremental Delivery

1. Complete Phase 2 and User Story 1 for the investigation MVP.
2. Add User Story 2 for secure asynchronous delivery and visible health.
3. Add User Story 3 for holds, retention, and integrity evidence.
4. Add User Story 4 for managed sensitive-field rules and service-account policy.
5. Complete the operator guidance and contract alignment in Phase 7.

### Parallel Team Strategy

Complete Phase 2 together. Then assign User Story 1's independent API and web surfaces separately. Once the event foundation is stable, User Story 3 can proceed alongside User Story 2 and User Story 4; integrate User Story 4's configurable redaction rules before enabling stream delivery.

## Notes

- [P] means the task edits separate files and has no dependency on unfinished work.
- User story labels map directly to spec.md for traceability.
- The independent test criteria describe story-level verification; no standalone test tasks were requested by the feature specification.
- `data-model.md` is the canonical source for the field constraints cited in implementation task descriptions.
