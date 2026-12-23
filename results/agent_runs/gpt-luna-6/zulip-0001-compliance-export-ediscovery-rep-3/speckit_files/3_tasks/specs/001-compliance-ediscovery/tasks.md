---

description: "Task list for the Compliance Export & eDiscovery API feature"
---

# Tasks: Compliance Export & eDiscovery API

**Input**: Design documents from `/specs/001-compliance-ediscovery/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/compliance-api.md`, `quickstart.md`

**Tests**: Backend regression tests are included because the plan and quickstart require coverage for authorization, retention/deletion, export fidelity and restore, retries, secret handling, and audit durability.

**Organization**: Tasks are grouped by user story in priority order so each story can be implemented and checked as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it changes a different file and has no dependency on an incomplete task.
- **[Story]**: User story served by the task (US1–US6).
- All tasks name the implementation or validation file they change.

## Path Conventions

- Zulip backend paths are relative to the repository root.
- Django migrations are generated under `zerver/migrations/` after their model changes.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure.

The existing Zulip Django project and feature directory are already initialized, so no separate setup task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the durable audit ledger and transactional writer required by every compliance workflow.

- [ ] T001 Create the append-only `ComplianceAuditEvent` model in `zerver/models/compliance.py` and export it from `zerver/models/__init__.py`; implement the canonical fields and lifecycle constraints cited in `data-model.md` as `ComplianceAuditEvent.realm`, `ComplianceAuditEvent.event_type`, `ComplianceAuditEvent.actor_user_id`, `ComplianceAuditEvent.actor_identity_snapshot`, `ComplianceAuditEvent.credential_identifier`, `ComplianceAuditEvent.matter_identifier`, `ComplianceAuditEvent.timestamp`, `ComplianceAuditEvent.scope_snapshot`, `ComplianceAuditEvent.safe_destination_snapshot`, and `ComplianceAuditEvent.outcome`.
- [ ] T002 Generate the initial compliance audit schema migration in `zerver/migrations/` for the durable actor/action/scope snapshots; add nullable `SET_NULL` references to holds, jobs, and destinations in the migrations that create those target models so audit history survives their deletion.
- [ ] T003 Implement a transactional, append-only audit-event writer in `zerver/actions/compliance.py` that snapshots safe actor, matter, scope, destination, and outcome data and never accepts message content, endpoint secrets, access tokens, or signed URLs as event details.

**Checkpoint**: Material compliance actions can write durable audit records before story-specific workflows are added.

---

## Phase 3: User Story 1 - Grant compliance access (Priority: P1) 🎯 MVP prerequisite

**Goal**: Owners can enable the feature and grant or revoke operator and auditor access without granting general administration privileges.

**Independent Test**: With the feature enabled, an owner grants and revokes a member's role; the granted member can access only the matching compliance operations, while an ungranted member, an administrator without a grant, and all users while the feature is disabled are denied without data disclosure.

### Tests for User Story 1

- [ ] T004 [US1] Add backend tests for owner-only feature setting and grant changes, default-off behavior, operator/auditor capability boundaries, admin-without-grant denial, revocation, and realm isolation in `zerver/tests/test_compliance.py`.

### Implementation for User Story 1

- [ ] T005 [US1] Add `Realm.compliance_exports_enabled` in `zerver/models/realms.py` and the `ComplianceAccessGrant` model in `zerver/models/compliance.py`, exporting the new model from `zerver/models/__init__.py`; enforce the canonical constraints cited in `data-model.md` as `Realm.compliance_exports_enabled`, `ComplianceAccessGrant.realm`, `ComplianceAccessGrant.member`, `ComplianceAccessGrant.capability`, `ComplianceAccessGrant.granted_by`, `ComplianceAccessGrant.active`, `ComplianceAccessGrant.revoked_by`, and `ComplianceAccessGrant.revoked_at`, including the unique active `(realm, member, capability)` grant and same-realm grantor/subject rules.
- [ ] T006 [US1] Generate a migration in `zerver/migrations/` for the default-off realm setting and compliance access grants, including the active-grant uniqueness constraint.
- [ ] T007 [P] [US1] Implement owner-authorized setting, grant, and revoke actions in `zerver/actions/compliance.py`; write the matching audit event in the same database transaction and do not infer compliance access from owner or administrator status.
- [ ] T008 [P] [US1] Implement shared compliance authorization checks in `zerver/lib/compliance_authorization.py` for enabled realms, active same-realm member grants, operator versus auditor capabilities, and denial after grant revocation or feature disablement.
- [ ] T009 [US1] Implement `PUT /compliance/settings` and grant/revoke handlers for `/compliance/operators/{user_id}` in `zerver/views/compliance.py`, using owner-only checks and the shared authorization conventions.
- [ ] T010 [US1] Register compliance REST routes in `zproject/urls.py` for settings and owner-managed access grants.

**Checkpoint**: An owner can enable the feature and grant/revoke a least-privilege compliance capability; no ordinary administrator gains access implicitly.

---

## Phase 4: User Story 2 - Preserve custodians' content (Priority: P1)

**Goal**: Operators can create and release confidential holds while custodians' messages and identity context remain preserved across deletion and retention cleanup until every overlapping hold is released.

**Independent Test**: Hold active and deactivated custodians, exercise manual deletion and retention expiry, and verify that only held custodians' archived content remains protected; release overlapping holds one at a time and confirm normal cleanup becomes eligible only after the final release.

### Tests for User Story 2

- [ ] T011 [US2] Add backend tests for hold validation and confidentiality, custodian identity preservation on deletion, mixed-archive partitioning, manual deletion and retention races, overlapping holds, and final release behavior in `zerver/tests/test_compliance.py`.

### Implementation for User Story 2

- [ ] T012 [US2] Add `ComplianceHold`, `ComplianceHoldCustodian`, and `CompliancePreservationArchive` models in `zerver/models/compliance.py` and export them from `zerver/models/__init__.py`; enforce canonical constraints cited in `data-model.md` as `ComplianceHold.matter_identifier`, `ComplianceHold.state`, `ComplianceHold.created_by`, `ComplianceHoldCustodian.hold`, `ComplianceHoldCustodian.custodian`, `ComplianceHoldCustodian.source_user_id`, `ComplianceHoldCustodian.identity_snapshot`, `CompliancePreservationArchive.realm`, `CompliancePreservationArchive.custodian_identity_key`, `CompliancePreservationArchive.archive_transaction`, and `ComplianceAuditEvent.hold`, including non-empty matter IDs, at least one same-realm active or deactivated custodian, unique hold/custodian and transaction references, durable identity snapshots, active-to-released-only transitions, and a nullable `SET_NULL` audit relation.
- [ ] T013 [US2] Generate a migration in `zerver/migrations/` for hold, custodian snapshot, and custodian-isolated archive-link tables and their uniqueness constraints.
- [ ] T014 [US2] Implement hold-preservation helpers in `zerver/actions/compliance.py` and `zerver/lib/retention.py` that migrate retained archived messages into custodian-only transactions in bounded batches, protect transactions while any hold is active, and unprotect only after the final hold is released.
- [ ] T015 [US2] Integrate manual message deletion, retention archival, and custodian deletion paths with hold-preservation checks in `zerver/actions/message_delete.py`, `zerver/lib/retention.py`, and `zerver/actions/users.py`, rechecking preservation state transactionally to avoid races and keeping holds confidential from custodians.
- [ ] T016 [P] [US2] Implement atomic hold create and release actions in `zerver/actions/compliance.py`; reject unknown or cross-realm custodians without partial writes, allow deactivated same-realm custodians, prevent duplicate release, and audit both lifecycle events.
- [ ] T017 [US2] Implement paginated hold listing/detail and hold create/release handlers in `zerver/views/compliance.py`, returning custodian identity snapshots only to authorized operators.

**Checkpoint**: Held content survives deletion and vacuum without retaining unrelated users' messages, and final release only restores eligibility for ordinary cleanup.

---

## Phase 5: User Story 3 - Run a complete scoped export (Priority: P1)

**Goal**: Operators can request an asynchronous, realm-scoped export and retrieve a private encrypted bundle only when every required in-scope component is present and restorable.

**Independent Test**: Export custodians with public/private channel activity, DMs, edits, reactions, and attachments; verify UTC scope and channel-filter behavior, inspect empty and failed scopes, then restore a completed bundle into a clean realm and compare its in-scope records with the source.

### Tests for User Story 3

- [ ] T018 [US3] Add backend tests for invalid-scope rejection before job creation, UTC inclusive date bounds, historical participation resolution, channel filters that retain DMs, empty scopes, private content without portability consent, omission-driven failure, bundle encryption, short-lived downloads, deletion, worker idempotency, and clean-realm restore in `zerver/tests/test_compliance.py`.

### Implementation for User Story 3

- [ ] T019 [US3] Add `ComplianceExportJob` and `ComplianceExportArtifact` models in `zerver/models/compliance.py` and export them from `zerver/models/__init__.py`; enforce canonical constraints cited in `data-model.md` as `ComplianceExportJob.realm`, `ComplianceExportJob.matter_identifier`, `ComplianceExportJob.state`, `ComplianceExportJob.requested_scope`, `ComplianceExportJob.resolved_scope_summary`, `ComplianceExportJob.range_start_utc`, `ComplianceExportJob.range_end_utc`, `ComplianceExportJob.completeness_status`, `ComplianceExportJob.sanitized_error_list`, `ComplianceExportJob.source_version`, `ComplianceExportJob.manifest_version`, `ComplianceExportArtifact.job`, `ComplianceExportArtifact.private_storage_key`, `ComplianceExportArtifact.encryption_format`, `ComplianceExportArtifact.key_version`, `ComplianceExportArtifact.plaintext_checksum`, `ComplianceExportArtifact.ciphertext_checksum`, `ComplianceExportArtifact.expires_at`, `ComplianceExportArtifact.deleted_at`, and `ComplianceAuditEvent.job`; implement valid job transitions, idempotent job identity, encrypted private artifacts, 30-day default expiry for undelivered artifacts, completion only after all required manifest checks pass, and a nullable `SET_NULL` audit relation.
- [ ] T020 [US3] Generate a migration in `zerver/migrations/` for export jobs and encrypted artifact metadata, including indexes needed for realm-scoped status and expiry queries.
- [ ] T021 [P] [US3] Implement validation and historical scope resolution in `zerver/lib/compliance_exports.py` using custodian `UserMessage` and archived recipient participation, UTC-normalized inclusive boundaries, and channel filters that never remove DM coverage.
- [ ] T022 [US3] Implement streaming/chunked scoped bundle serialization and manifest completeness checks in `zerver/lib/compliance_exports.py`, including messages, conversation context, edits, reactions, attachments, custodian records, required configuration, explicit omissions, and valid empty manifests.
- [ ] T023 [P] [US3] Implement private local/S3 artifact storage, authenticated encryption, checksums, key-version metadata, and short-lived fetch capability support in `zerver/lib/compliance_storage.py`; do not use a public-read export fallback or include delivery credentials in bundles.
- [ ] T024 [US3] Implement the scoped bundle restore/import path with ID/reference remapping for a clean realm in `zerver/lib/compliance_exports.py`, matching the bundle manifest format used by the exporter.
- [ ] T025 [US3] Implement durable queued export processing in `zerver/worker/compliance_exports.py`, persisting progress and terminal outcomes, processing idempotently by job ID, and refusing to mark jobs completed when required content is missing or restore-format validation fails.
- [ ] T026 [US3] Implement export create/list/detail/download/delete actions in `zerver/actions/compliance.py` and handlers in `zerver/views/compliance.py`; validate all supplied IDs and dates before job creation, enqueue work on commit, recheck feature/grant state before download issuance, and audit download and deletion events.
- [ ] T027 [US3] Register export job, download, and delete REST routes in `zproject/urls.py`.

**Checkpoint**: A completed job has a verified, encrypted, restorable bundle; invalid and incomplete requests cannot appear as successful exports.

---

## Phase 6: User Story 6 - Review the compliance audit trail (Priority: P1)

**Goal**: Operators and read-only auditors can search and export durable, realm-scoped compliance audit evidence that survives job, bundle, destination, and user deletion.

**Independent Test**: Create hold and export events, then confirm an authorized operator and read-only auditor can filter and export the actor, timestamp, matter, scope, safe destination, and outcome; delete related records and verify the history remains available without secrets.

### Tests for User Story 6

- [ ] T028 [US6] Add backend tests for operator/auditor read boundaries, period and event filters, audit export completeness, append-only behavior, survival after related object deletion, and exclusion of secrets, signed URLs, and message content in `zerver/tests/test_compliance.py`.

### Implementation for User Story 6

- [ ] T029 [US6] Implement realm-scoped paginated audit-log reads and validated period-scoped JSONL/CSV audit export in `zerver/actions/compliance.py` and `zerver/views/compliance.py`, allowing operators and auditors to read/export without mutation capability and auditing audit-export requests and outcomes.
- [ ] T030 [US6] Register audit-log read and export REST routes in `zproject/urls.py` and ensure audit-export output uses only the durable snapshots in `ComplianceAuditEvent`, including events whose related jobs or destinations have been deleted.

**Checkpoint**: A read-only auditor can independently review the complete retained compliance history without receiving operator capabilities or secret values.

---

## Phase 7: User Story 4 - Deliver exports automatically (Priority: P2)

**Goal**: Operators can deliver one-time and recurring exports to HTTPS webhooks or customer-configured S3-compatible destinations, with visible retry state and no skipped content after a failed run.

**Independent Test**: Deliver to a test HTTPS webhook and customer-hosted S3-compatible endpoint; inject temporary and permanent failures; verify backoff and retained bundles, and show that a failed scheduled run does not advance the next successful incremental boundary.

### Tests for User Story 4

- [ ] T031 [US4] Add backend tests for webhook and S3 delivery, RFC1918 customer endpoints, HTTPS and endpoint validation, link-local/metadata and redirect rejection, secret redaction, retry/backoff, destination disablement, recurring dispatch, and successful-boundary advancement only after required success in `zerver/tests/test_compliance.py`.

### Implementation for User Story 4

- [ ] T032 [US4] Add `ComplianceDeliveryDestination`, `ComplianceDeliveryAttempt`, and `ComplianceExportSchedule` models in `zerver/models/compliance.py` and export them from `zerver/models/__init__.py`; enforce canonical constraints cited in `data-model.md` as `ComplianceDeliveryDestination.type`, `ComplianceDeliveryDestination.webhook_url`, `ComplianceDeliveryDestination.endpoint_url`, `ComplianceDeliveryDestination.bucket`, `ComplianceDeliveryDestination.region`, `ComplianceDeliveryDestination.encrypted_credentials`, `ComplianceDeliveryAttempt.state`, `ComplianceDeliveryAttempt.attempt_number`, `ComplianceDeliveryAttempt.next_attempt_at`, `ComplianceDeliveryAttempt.outcome_code`, `ComplianceDeliveryAttempt.sanitized_error_category`, `ComplianceExportSchedule.cadence`, `ComplianceExportSchedule.timezone`, `ComplianceExportSchedule.next_run_at`, `ComplianceExportSchedule.last_successful_boundary`, `ComplianceExportSchedule.enabled`, `ComplianceExportSchedule.idempotency_key`, and `ComplianceAuditEvent.destination`; enforce the supported destination types, UTC schedule timezone, persisted attempts, cursor advancement rules, and a nullable `SET_NULL` audit relation.
- [ ] T033 [US4] Generate a migration in `zerver/migrations/` for delivery destinations, attempts, and schedules, with indexes for queued retries and due schedule dispatch.
- [ ] T034 [US4] Implement destination creation/update/disable actions in `zerver/actions/compliance.py` with encrypted write-only credentials and safe audit snapshots, and implement validation plus webhook/S3 delivery adapters in `zerver/lib/compliance_storage.py` that allow supported private customer endpoints while rejecting unsafe schemes, URL user-info, link-local/metadata targets, and unsafe redirects.
- [ ] T035 [US4] Implement delivery-attempt processing in `zerver/worker/compliance_exports.py` with bounded network timeouts, sanitized outcomes, webhook notices containing only safe metadata and short-lived URLs, S3 uploads using configured endpoint/region/credentials, idempotency, and retry backoff that retains failed bundles.
- [ ] T036 [US4] Implement one-time and recurring schedule create/list/update/pause/delete actions and handlers in `zerver/actions/compliance.py` and `zerver/views/compliance.py`, preserving the last successful boundary across failed export or delivery runs.
- [ ] T037 [US4] Implement due-schedule dispatch in `zerver/management/commands/run_compliance_schedules.py`, persist each run's idempotency key, enqueue export jobs without advancing the successful boundary at dispatch time, and register its supervised process in `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `tools/run-dev`, and `scripts/restart-server`.
- [ ] T038 [US4] Implement destination, delivery-attempt, schedule, and explicit delivery-retry REST handlers in `zerver/views/compliance.py`, returning only sanitized destination and attempt metadata.
- [ ] T039 [US4] Register destination, schedule, and retry-delivery REST routes in `zproject/urls.py`.

**Checkpoint**: Successful delivery is observable; failed delivery retains the artifact for later retrieval/retry and failed schedules cannot skip intervening content.

---

## Phase 8: User Story 5 - Automate compliance work (Priority: P2)

**Goal**: Operators can issue revocable, narrowly scoped credentials for approved integrations, with immediate authorization loss when the token or associated grant is revoked.

**Independent Test**: Create a compliance credential, use it for allowed workflows, confirm unrelated realm administration is denied, revoke the token and then the operator grant, and verify routine polling adds no ordinary session/audit-list noise while material actions remain in the compliance audit trail.

### Tests for User Story 5

- [ ] T040 [US5] Add backend tests for one-time token display, verifier-only storage, allowed capability enforcement, rejection on unrelated API routes, immediate denial after token or grant revocation/feature disablement, realm scoping, and ordinary session/audit-list noise in `zerver/tests/test_compliance.py`.

### Implementation for User Story 5

- [ ] T041 [US5] Add the `ComplianceAutomationCredential` model in `zerver/models/compliance.py` and export it from `zerver/models/__init__.py`; enforce canonical constraints cited in `data-model.md` as `ComplianceAutomationCredential.realm`, `ComplianceAutomationCredential.creator`, `ComplianceAutomationCredential.identifier`, `ComplianceAutomationCredential.secret_verifier`, `ComplianceAutomationCredential.capabilities`, `ComplianceAutomationCredential.created_at`, `ComplianceAutomationCredential.last_used_at`, and `ComplianceAutomationCredential.revoked_at`, storing only a verifier and a non-secret identifier.
- [ ] T042 [US5] Generate a migration in `zerver/migrations/` for compliance automation credentials and their realm-scoped identifier lookup.
- [ ] T043 [P] [US5] Implement credential creation, listing, and revocation actions in `zerver/actions/compliance.py`; generate the secret once, return it only in the creation response, persist only its verifier, constrain capabilities, and audit create/revoke events.
- [ ] T044 [P] [US5] Integrate compliance-only HTTP Basic credential resolution into `zerver/lib/compliance_authorization.py`, rechecking the enabled realm, active operator grant, credential verifier, and requested compliance capability on every compliance request without creating ordinary session or audit-list entries.
- [ ] T045 [US5] Implement credential create/list/revoke handlers in `zerver/views/compliance.py` and register their REST routes in `zproject/urls.py`, ensuring responses never repeat the secret after creation.

**Checkpoint**: Automation tokens authorize only their compliance capabilities and lose access immediately when revoked or when their associated operator grant is removed.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete public API documentation and run the feature's end-to-end implementation validation.

- [ ] T046 Update `zerver/openapi/zulip.yaml` for all compliance endpoints and add the matching double-entry API changelog entry in `api_docs/unmerged.d/ZF-XXXXXX.md`, documenting the endpoint behavior, authorization, request/response fields, and error cases in `api_docs/changelog.md` style.
- [ ] T047 Run and complete the backend validation scenarios in `specs/001-compliance-ediscovery/quickstart.md`, including focused tests and lint for changed files; resolve failures in the implementation and keep completed status gated on restore-fidelity and retention/deletion results.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No new project initialization is required.
- **Foundational (Phase 2)**: Creates the durable audit model and writer; all user story mutation work depends on this phase.
- **User Stories (Phases 3–8)**: Each story depends on the foundational audit ledger and the shared access control from US1. US4 also depends on export jobs and encrypted artifacts from US3.
- **Polish (Phase 9)**: Depends on all six user stories so the OpenAPI contract and end-to-end validation cover the complete API.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Establishes feature gating and operator/auditor authorization used by the remaining stories.
- **US2 (P1)**: Starts after US1; no dependency on export, delivery, automation, or audit review features.
- **US3 (P1)**: Starts after US1; no dependency on holds, delivery, automation, or audit review features.
- **US6 (P1)**: Starts after US1 and Phase 2; review/export of the ledger does not depend on other story implementations, though its audit records gain coverage as those stories land.
- **US4 (P2)**: Starts after US1 and US3 because delivery and schedules consume export jobs and artifacts.
- **US5 (P2)**: Starts after US1; credentials are independent of hold, export, and delivery implementation.

### Within Each User Story

- Write that story's regression tests before implementing its behavior.
- Add or migrate models before actions, workers, and endpoints that use them.
- Complete authorization and validation before exposing an endpoint.
- Verify terminal export/delivery state only after required content or destination outcomes are checked.

### Parallel Opportunities

- After T020, T021 (scope resolution) and T023 (private encrypted storage) can proceed in parallel because they modify separate modules.
- After US1, US2, US3, and US6 are separate P1 increments; US5 is independent after US1. Their planned shared `zerver/models/compliance.py`, `zerver/actions/compliance.py`, `zerver/views/compliance.py`, and `zerver/tests/test_compliance.py` files require coordinated ownership to avoid edit conflicts.
- Delivery work in US4 depends on US3's job and artifact contract; destination adapter implementation can proceed independently from schedule dispatch once T032–T033 are complete, provided separate files are assigned.

---

## Parallel Examples by User Story

### User Story 1

```bash
# After T006, owner actions and the authorization helper touch separate files:
Task: "Implement owner setting/grant/revoke actions in zerver/actions/compliance.py"
Task: "Implement shared grant and feature checks in zerver/lib/compliance_authorization.py"
```

### User Story 2

```bash
# After T014, deletion/retention integration and hold actions touch separate action modules:
Task: "Integrate preservation into zerver/actions/message_delete.py, zerver/lib/retention.py, and zerver/actions/users.py"
Task: "Implement atomic hold create/release actions in zerver/actions/compliance.py"
```

### User Story 3

```bash
# After T020, split work across the independent export and storage modules:
Task: "Implement UTC scope validation and historical participation resolution in zerver/lib/compliance_exports.py"
Task: "Implement encrypted private artifact storage and short-lived fetch capabilities in zerver/lib/compliance_storage.py"
```

### User Story 4

Delivery configuration, worker processing, and schedule dispatch depend on each other or share action/view/worker files, so keep these tasks in their listed order.

### User Story 5

```bash
# After T042, token management and compliance-only credential lookup touch separate files:
Task: "Implement credential create/list/revoke actions in zerver/actions/compliance.py"
Task: "Integrate HTTP Basic compliance credential resolution in zerver/lib/compliance_authorization.py"
```

### User Story 6

Audit read and export handlers share `zerver/actions/compliance.py` and `zerver/views/compliance.py`; keep them together to avoid conflicting edits.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: Foundational audit ledger.
2. Complete Phase 3: User Story 1 feature setting, owner-managed grants, and authorization checks.
3. Validate grant/revoke, feature-disabled, and least-privilege behavior independently.
4. Deliver this access-control increment before adding preservation or export workflows.

### Incremental Delivery

1. Complete the audit foundation and US1 access gates.
2. Add US2 holds and prove the retention/deletion invariant.
3. Add US3 scoped export and restore fidelity.
4. Add US4 delivery/schedules and verify retries preserve the successful-run boundary.
5. Add US6 audit review after US1, then US4 delivery/schedules after US3 and US5 automation credentials after US1.
6. Complete API documentation and quickstart validation after the endpoint set is stable.

### Parallel Team Strategy

1. Complete Phase 2 and US1 together because all later requests use their audit and authorization foundations.
2. After US1, assign US2, US3, US6, and US5 to separate owners with explicit coordination for shared model, action, view, and test files.
3. Start US4 after US3 defines and persists the job/artifact contract; divide destination adapters and schedule dispatch across separate modules.
4. Complete Phase 9 after the full endpoint and test set is available.

## Notes

- `[P]` is reserved for tasks with separate files and no incomplete-task dependency.
- Each user story has an independent test criterion in its phase header.
- API changes require both the OpenAPI description and an unmerged double-entry changelog entry.
- The audit ledger is a prerequisite because every material mutation and download issuance must be durable and survive related-object deletion.
