---
description: "Task list for Compliance Export & eDiscovery"
---

# Tasks: Compliance Export & eDiscovery

**Input**: Design documents from `/specs/001-compliance-export/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/compliance-export-api.md](contracts/compliance-export-api.md), [quickstart.md](quickstart.md)

**Tests**: Included because the plan calls for focused backend, API, export, retention, deletion, audit, and worker regression coverage.

**Organization**: Tasks are grouped by the six user stories in `spec.md`, in priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the same phase because they use different files and have no unfinished dependencies.
- **[Story]**: The user story from `spec.md` that the task implements.
- Every task names its target file or file location.

## Phase 1: Setup

**Purpose**: Establish the compliance model module used by the story implementations.

- [ ] T001 Create `zerver/models/compliance.py` and register it from `zerver/models/__init__.py` for compliance model definitions.

---

## Phase 2: Foundational

**Purpose**: Shared blocking prerequisites.

The feature reuses Zulip's existing Django, PostgreSQL, API routing, migration, and high-latency queue infrastructure. No separate feature-wide prerequisite is specified; shared authorization and worker behavior are implemented with the stories that first need them.

---

## Phase 3: User Story 1 - Assign compliance responsibility (Priority: P1) 🎯 MVP

**Goal**: Let owners enable compliance and grant/revoke a realm-scoped operator capability that does not change ordinary Zulip roles.

**Independent Test**: Enable the feature, grant a non-owner operator access, and verify compliance access succeeds while organization administration remains denied; verify disabled-feature and ungranted requests disclose no compliance data.

### Tests for User Story 1

- [ ] T002 [US1] Add backend tests for owner-only feature setting and operator grant/revocation, realm isolation, disabled-feature denial, and unchanged ordinary permissions in `zerver/tests/test_compliance.py`.

### Implementation for User Story 1

- [ ] T003 [US1] Implement realm compliance enablement and operator grant records in `zerver/models/compliance.py` and add an additive schema migration in `zerver/migrations/`; follow `specs/001-compliance-export/data-model.md` definitions for `Realm setting.enabled`, `Realm setting.changed_by`, `Realm setting.changed_at`, `ComplianceOperatorGrant.realm`, `ComplianceOperatorGrant.user_profile`, `ComplianceOperatorGrant.granted_by`, `ComplianceOperatorGrant.granted_at`, `ComplianceOperatorGrant.revoked_by`, and `ComplianceOperatorGrant.revoked_at`.
- [ ] T004 [US1] Implement owner-authorized enable/disable and grant/revoke state changes in `zerver/actions/compliance.py`, enforcing one active same-realm human grant per member as defined by `specs/001-compliance-export/data-model.md` `ComplianceOperatorGrant.realm` and `ComplianceOperatorGrant.user_profile`.
- [ ] T005 [US1] Implement shared compliance feature/grant authorization and typed settings/operator endpoints in `zerver/views/compliance.py`, and register `/api/v1/compliance` routes in `zerver/urls.py`.

**Checkpoint**: Owners can configure the feature and operator grants; unauthorized members and disabled realms cannot access compliance endpoints.

---

## Phase 4: User Story 2 - Preserve custodians' content (Priority: P1)

**Goal**: Create matters and confidential holds, retain custodian identity and evidence through overlapping holds, deletion, retention, and archive cleanup.

**Independent Test**: Place overlapping holds, exercise message deletion and retention cleanup, release one hold, and verify evidence remains preserved until the final hold is released; verify no custodian notification is sent.

### Tests for User Story 2

- [ ] T006 [P] [US2] Add matter and confidential hold API tests for valid/invalid custodians, release lifecycle, overlapping holds, and absence of custodian notifications in `zerver/tests/test_compliance.py`.
- [ ] T007 [P] [US2] Add held-message preservation regression tests for ordinary deletion and retention/archive cleanup in `zerver/tests/test_message_delete.py` and `zerver/tests/test_retention.py`.

### Implementation for User Story 2

- [ ] T008 [US2] Implement matter, legal hold, hold custodian snapshot, and stable-message coverage records in `zerver/models/compliance.py` with an additive migration in `zerver/migrations/`; follow `specs/001-compliance-export/data-model.md` definitions for `ComplianceMatter.realm`, `ComplianceMatter.name`, `ComplianceMatter.closed_at`, `ComplianceLegalHold.realm`, `ComplianceLegalHold.matter`, `ComplianceLegalHold.state`, `ComplianceLegalHold.custodians`, `ComplianceLegalHold.placed_by`, `ComplianceLegalHold.placed_at`, `ComplianceLegalHold.released_by`, `ComplianceLegalHold.released_at`, `ComplianceLegalHold.release_reason`, `ComplianceHoldCustodian.user_profile`, `ComplianceHoldCustodian.original_user_id`, `ComplianceHoldCustodian.display_name`, `ComplianceHoldCustodian.identity_snapshot`, `ComplianceHoldMessage.hold`, `ComplianceHoldMessage.realm`, `ComplianceHoldMessage.stable_message_id`, `ComplianceHoldMessage.first_covered_at`, and `ComplianceHoldMessage.source_state_metadata`.
- [ ] T009 [US2] Implement matter create/list/inspect/rename/close and hold place/list/inspect/release actions and typed endpoints in `zerver/actions/compliance.py` and `zerver/views/compliance.py`, requiring a nonempty same-realm custodian set as defined in `specs/001-compliance-export/data-model.md` `ComplianceLegalHold.custodians` and `ComplianceHoldCustodian.user_profile`, and keeping holds confidential.
- [ ] T010 [US2] Extend message deletion, retention/archive transitions, archive vacuum, attachment cleanup, and user deletion to preserve active hold coverage as defined in `specs/001-compliance-export/data-model.md` `ComplianceHoldMessage.hold` and custodian snapshots in `zerver/actions/message_delete.py`, `zerver/lib/retention.py`, `zerver/management/commands/archive_messages.py`, and `zerver/models/users.py`.

**Checkpoint**: Holds preserve covered evidence and identity across ordinary lifecycle cleanup; releasing one hold leaves any overlapping hold effective.

---

## Phase 5: User Story 3 - Create a complete scoped export (Priority: P1)

**Goal**: Queue a validated custodian/date/channel scope and produce a complete Zulip-importable bundle that includes private content and conversation context.

**Independent Test**: Export a known scope containing public/private conversations, DMs, edits, reactions, and attachments; verify scope boundaries and completeness, then import the bundle into a clean realm. Verify valid empty scope completes and unavailable required data yields an incomplete job without a completed download.

### Tests for User Story 3

- [ ] T011 [P] [US3] Add scoped job/API and completeness tests for custodians, channels, dates, private content, consent bypass, empty results, and incomplete results in `zerver/tests/test_compliance_exports.py`.
- [ ] T012 [P] [US3] Add importer compatibility and conversation-context regression coverage for compliance export bundles in `zerver/tests/test_realm_export.py`.

### Implementation for User Story 3

- [ ] T013 [US3] Implement durable export job and normalized custodian/channel scope records in `zerver/models/compliance.py` with an additive migration in `zerver/migrations/`; follow `specs/001-compliance-export/data-model.md` definitions for `ComplianceExportJob.realm`, `ComplianceExportJob.matter`, `ComplianceExportJob.requested_by`, `ComplianceExportJob.requested_at`, `ComplianceExportJob.state`, `ComplianceExportJob.start`, `ComplianceExportJob.end`, `ComplianceExportJob.scope_watermark`, `ComplianceExportJob.empty_result`, `ComplianceExportJob.source_counts`, `ComplianceExportJob.error_counts`, `ComplianceExportJob.completed_at`, `ComplianceExportJob.failed_at`, `ComplianceExportJob.custodian_rows`, and `ComplianceExportJob.channel_rows`.
- [ ] T014 [US3] Implement export scope validation and durable job creation in `zerver/actions/compliance.py` and `zerver/views/compliance.py`, using the same-realm custodian and optional participating-channel rules from `specs/001-compliance-export/data-model.md` `ComplianceExportJob.custodian_rows` and `ComplianceExportJob.channel_rows`, and rejecting unknown/cross-realm custodians, reversed inclusive UTC bounds, and channels without selected-custodian participation before creating a job.
- [ ] T015 [US3] Extend `zerver/lib/export.py` and implement `zerver/lib/compliance_exports.py` to select live and held archived records, include conversation context, edits, reactions, submessages, attachments, and required import records, and mark source-data failures incomplete rather than complete.
- [ ] T016 [US3] Dispatch and process compliance export jobs idempotently through `zerver/worker/deferred_work.py` and `zerver/worker/deferred_work_high_latency.py`, persisting progress and terminal export state.

**Checkpoint**: A valid scoped request yields a complete importer-compatible bundle or a clearly incomplete result with no completed download link.

---

## Phase 6: User Story 4 - Deliver and schedule exports (Priority: P2)

**Goal**: Deliver encrypted bundles to validated HTTPS webhooks or S3-compatible destinations and run recurring scopes without silently skipping failed intervals.

**Independent Test**: Deliver to webhook and S3-compatible test destinations, simulate transient/permanent failures, and verify retries, bundle availability, destination status, and schedule interval recovery.

### Tests for User Story 4

- [ ] T017 [P] [US4] Add encrypted bundle storage, webhook/S3 delivery, endpoint validation, retry/backoff, and sanitized failure tests in `zerver/tests/test_compliance_delivery.py`.
- [ ] T018 [P] [US4] Add recurring schedule interval, failed-run blocking, and rerun recovery tests in `zerver/tests/test_compliance_exports.py`.

### Implementation for User Story 4

- [ ] T019 [US4] Implement bundle, destination, delivery-attempt, and schedule records in `zerver/models/compliance.py` with additive migrations in `zerver/migrations/`; follow `specs/001-compliance-export/data-model.md` definitions for `ComplianceExportBundle.job`, `ComplianceExportBundle.private_storage_key`, `ComplianceExportBundle.wrapped_key`, `ComplianceExportBundle.checksum`, `ComplianceExportBundle.size`, `ComplianceExportBundle.created_at`, `ComplianceExportBundle.expires_at`, `ComplianceExportBundle.delivered_at`, `ComplianceExportBundle.deleted_at`, `ComplianceDeliveryDestination.realm`, `ComplianceDeliveryDestination.type`, `ComplianceDeliveryDestination.endpoint`, `ComplianceDeliveryDestination.encrypted_credentials`, `ComplianceDeliveryDestination.disabled_at`, `ComplianceDeliveryAttempt.job`, `ComplianceDeliveryAttempt.destination`, `ComplianceDeliveryAttempt.attempt_number`, `ComplianceDeliveryAttempt.retry_at`, `ComplianceDeliveryAttempt.outcome`, `ComplianceDeliveryAttempt.sanitized_error_category`, `ComplianceDeliveryAttempt.idempotency_key`, and `ComplianceExportSchedule.realm`, `ComplianceExportSchedule.matter`, `ComplianceExportSchedule.scope`, `ComplianceExportSchedule.destination`, `ComplianceExportSchedule.recurrence`, `ComplianceExportSchedule.next_interval_bounds`, and `ComplianceExportSchedule.enabled`.
- [ ] T020 [US4] Implement private per-bundle envelope encryption, storage, expiry, and retrieval capability support in `zerver/lib/compliance_delivery.py`, ensuring ciphertext-only storage and invalidation on bundle deletion.
- [ ] T021 [US4] Implement HTTPS webhook and S3-compatible delivery with secret masking, connection-time network revalidation, bounded retries with backoff/jitter, idempotency, and safe status recording in `zerver/lib/compliance_delivery.py` and `zerver/worker/deferred_work_high_latency.py`.
- [ ] T022 [US4] Implement destination and schedule create/list/update/disable endpoints, interval job creation, and rerun handling in `zerver/actions/compliance.py`, `zerver/views/compliance.py`, and `zerver/management/commands/scan_compliance_jobs.py`; keep failed intervals due until a successful rerun.

**Checkpoint**: Completed jobs can be delivered or retried, and schedules create distinct jobs without advancing past unresolved failures.

---

## Phase 7: User Story 5 - Manage, retrieve, and remove export jobs (Priority: P2)

**Goal**: Let current compliance operators inspect realm jobs, obtain short-lived download capabilities, and delete jobs and local bundles with realm isolation.

**Independent Test**: Inspect pending, ready, incomplete, and failed jobs; retrieve a seven-day link for a ready bundle; verify redemption and deletion behavior, link invalidation, auditability, and denial for unauthorized or cross-realm requests.

### Tests for User Story 5

- [ ] T023 [US5] Add job list/detail, state/scope visibility, download-link expiry and redemption, deletion, link invalidation, authorization, and cross-realm indistinguishability tests in `zerver/tests/test_compliance_exports.py`.

### Implementation for User Story 5

- [ ] T024 [US5] Implement paginated job listing and job detail endpoints with scope, export state, delivery state, counts, and bundle lifecycle metadata in `zerver/views/compliance.py`.
- [ ] T025 [US5] Implement authorized seven-day download capability creation/redemption and job/bundle deletion in `zerver/actions/compliance.py`, `zerver/views/compliance.py`, and `zerver/lib/compliance_delivery.py`, rejecting incomplete/expired bundles and invalidating capabilities on deletion.

**Checkpoint**: Operators can safely inspect and retrieve ready exports, and deletion removes stored data while preserving the lifecycle record for audit.

---

## Phase 8: User Story 6 - Automate and audit compliance work (Priority: P2)

**Goal**: Provide compliance-only automation credentials and an exportable append-only audit trail for substantive compliance actions.

**Independent Test**: Use a dedicated credential for permitted compliance actions and polling; verify unrelated routes reject it, polling is omitted from ordinary session/audit listings, and substantive actions export with actor, scope, destination when relevant, and timestamp.

### Tests for User Story 6

- [ ] T026 [P] [US6] Add credential issuance, one-time secret response, scope restriction, expiry/revocation, current issuer grant, and polling exclusion tests in `zerver/tests/test_compliance.py`.
- [ ] T027 [P] [US6] Add compliance audit event coverage, safe-field redaction, pagination, and JSON export tests in `zerver/tests/test_audit_log.py`.

### Implementation for User Story 6

- [ ] T028 [US6] Implement automation credential and append-only audit event records in `zerver/models/compliance.py` with an additive migration in `zerver/migrations/`; follow `specs/001-compliance-export/data-model.md` definitions for `ComplianceAutomationCredential.realm`, `ComplianceAutomationCredential.operator_grant`, `ComplianceAutomationCredential.secret_verifier`, `ComplianceAutomationCredential.scopes`, `ComplianceAutomationCredential.created_at`, `ComplianceAutomationCredential.expires_at`, `ComplianceAutomationCredential.revoked_at`, `ComplianceAutomationCredential.last_used_at`, and `ComplianceAuditEvent.realm`, `ComplianceAuditEvent.actor`, `ComplianceAuditEvent.credential`, `ComplianceAuditEvent.event_type`, `ComplianceAuditEvent.matter`, `ComplianceAuditEvent.job`, `ComplianceAuditEvent.hold`, `ComplianceAuditEvent.scope`, `ComplianceAuditEvent.destination`, `ComplianceAuditEvent.timestamp`, `ComplianceAuditEvent.outcome`, and `ComplianceAuditEvent.safe_metadata`.
- [ ] T029 [US6] Implement compliance-only credential authentication in `zerver/auth.py` and `zerver/views/compliance.py`, returning secrets once, storing only verifiers, restricting tokens to declared compliance scopes, and rechecking feature state and current issuer authority on each request.
- [ ] T030 [US6] Implement append-only compliance audit writes in `zerver/actions/compliance.py` and integrate them with setting/grant changes, holds, export creation, delivery, downloads, deletion, destination/schedule/credential changes, and material failures without storing secrets, keys, or signed links.
- [ ] T031 [US6] Implement credential create/list/revoke and paginated audit-log/JSON-export endpoints in `zerver/views/compliance.py`, excluding routine credential authentication and status polling from ordinary session and audit listings.

**Checkpoint**: Automation authority is limited to compliance operations and every substantive action is attributable in the dedicated exportable audit trail.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Publish the complete API contract and check the implementation against the feature's end-to-end validation guide.

- [ ] T032 Update all compliance endpoint schemas, request/response objects, and failure semantics in `zerver/openapi/zulip.yaml`; document the API in `api_docs/compliance.md` and add it to `api_docs/index.md`.
- [ ] T033 Validate the implemented authorization, hold, export/import, delivery, schedule recovery, credential, audit, and lifecycle scenarios in `specs/001-compliance-export/quickstart.md`, and fix any gaps in the corresponding implementation or focused test files.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 establishes the model module and must precede model implementation.
- **Foundational (Phase 2)**: No distinct feature-wide tasks; existing Zulip infrastructure is reused.
- **User Stories (Phases 3–8)**: Start after T001. Follow the story dependencies below for capabilities that consume earlier story data or authorization.
- **Polish (Phase 9)**: Depends on all six user stories because it documents and validates the complete API surface.

### User Story Dependencies

- **User Story 1 (P1)**: After T001; independent. Establishes the feature gate and operator authorization used by all later API stories.
- **User Story 2 (P1)**: After T001 and US1 authorization; creates matters and preservation obligations.
- **User Story 3 (P1)**: After T001, US1 authorization, and US2 matter/hold records; exports scoped content and held evidence.
- **User Story 4 (P2)**: After US3 job/bundle production; adds delivery and recurring schedules.
- **User Story 5 (P2)**: After US3 jobs and US4 bundle lifecycle; manages job retrieval and deletion.
- **User Story 6 (P2)**: Credential and audit foundations can begin after US1; audit integration is completed after the actions in US2–US5 exist.

### Within Each User Story

- Write the story's tests before its implementation tasks.
- Complete model/migration changes before actions that persist those records.
- Complete actions before endpoints or worker integration that call them.
- Keep each checkpoint independently verifiable using its stated test criteria.

### Parallel Opportunities

- **US1**: No separate parallel tasks; its single test task precedes the model, action, and endpoint sequence.
- **US2**: T006 and T007 can run in parallel because they cover different test files; implementation follows both.
- **US3**: T011 and T012 can run in parallel because feature API tests and importer compatibility coverage use different test files.
- **US4**: T017 and T018 can run in parallel because delivery and schedule tests use different test files.
- **US5**: No separate parallel tasks; the job lifecycle test task precedes its endpoint and capability work.
- **US6**: T026 and T027 can run in parallel because credential and audit tests use different test files.
- Story implementation should follow the dependency graph; US6 credential groundwork can proceed after US1 while US2–US5 proceed, but its cross-story audit integration waits for those actions.

## Parallel Example: User Story 2

```bash
# Run independent preservation test work in parallel:
Task: "T006 matter and hold API coverage in zerver/tests/test_compliance.py"
Task: "T007 deletion and retention regressions in zerver/tests/test_message_delete.py and zerver/tests/test_retention.py"
```

## Parallel Example: User Story 3

```bash
# Run these independent export test tasks in parallel:
Task: "T011 scoped API and completeness coverage in zerver/tests/test_compliance_exports.py"
Task: "T012 importer compatibility coverage in zerver/tests/test_realm_export.py"
```

## Parallel Example: User Story 4

```bash
# Run delivery and schedule test work in parallel:
Task: "T017 destination and retry coverage in zerver/tests/test_compliance_delivery.py"
Task: "T018 schedule recovery coverage in zerver/tests/test_compliance_exports.py"
```

## Parallel Example: User Story 6

```bash
# Run credential and audit test work in parallel:
Task: "T026 credential coverage in zerver/tests/test_compliance.py"
Task: "T027 audit coverage in zerver/tests/test_audit_log.py"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete T001.
2. Complete User Story 1 (T002–T005).
3. Verify owner assignment, limited compliance access, and disabled/ungranted denial independently.
4. Deliver this as the authorization foundation before adding preservation or export capabilities.

### Incremental Delivery

1. Complete US1 to establish feature gating and operator authorization.
2. Add US2 to preserve evidence under confidential holds.
3. Add US3 for complete scoped export bundles; this is the first end-to-end eDiscovery increment.
4. Add US4 delivery and schedules, then US5 job lifecycle operations.
5. Add US6 automation and comprehensive audit export, then complete Phase 9 documentation and quickstart validation.

### Parallel Team Strategy

1. Complete T001, then US1 authorization.
2. After US1, US2 and US6 credential groundwork may proceed concurrently; US3 follows the required matter/hold records.
3. After US3, US4 and the dependent job management work in US5 can proceed as their required bundle functionality is available.
4. Complete US6 audit integration after substantive action paths exist, then finish the cross-cutting API documentation and quickstart validation.

## Notes

- `[P]` marks tasks on distinct files with no dependency on unfinished work.
- Story labels map to the user stories in `spec.md`.
- Data model constraints are referenced at the implementing model tasks; `data-model.md` remains canonical for those definitions.
- Migration files are additive and must follow Zulip's online-safe migration practices.
