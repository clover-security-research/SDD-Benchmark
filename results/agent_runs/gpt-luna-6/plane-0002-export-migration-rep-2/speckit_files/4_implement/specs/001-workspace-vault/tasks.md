---
description: "Task list for Workspace Vault"
---

# Tasks: Workspace Vault

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: `plan.md`, `spec.md`, `data-model.md`, `contracts/vault-api.md`, `research.md`, and `quickstart.md`

**Tests**: Included because the repository requires unit tests for features and the plan calls for focused archive, authorization, URL-safety, job, retention, and asset round-trip tests.

**Organization**: Tasks are grouped by prioritized user story. The import pipeline is delivered before remote restore, which reuses it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Work can proceed in parallel because it changes separate files and has no dependency on incomplete tasks.
- **[Story]**: Story label maps to the corresponding user story in `spec.md`.
- Every task includes the implementation or test file path.

## Phase 1: Setup

**Purpose**: Add the one new provider dependency and establish the Vault source layout.

- [X] T001 Add the pinned `google-cloud-storage` dependency and update `apps/api/pyproject.toml` and `apps/api/uv.lock` for native GCS backup delivery.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persist shared Vault state and provide archive, key, network-safety, and worker foundations used by the stories.

- [X] T002 Define Vault persistence models in `apps/api/plane/db/models/vault.py`, add the custom role/grant persistence extension in `apps/api/plane/db/models/role_grant.py`, and export the models from `apps/api/plane/db/models/__init__.py`; follow `specs/001-workspace-vault/data-model.md` for `ExportJob.id`, `ExportJob.workspace`, `ExportJob.requested_by`, `ExportJob.schedule`, `ExportJob.source`, `ExportJob.status`, `ExportJob.progress`, `ExportJob.object_key`, `ExportJob.archive_size`, `ExportJob.archive_sha256`, `ExportJob.schema_version`, `ExportJob.error_code`, `ExportJob.error_detail`, `ExportJob.scheduled_for`, `ExportJob.expires_at`, and `ExportJob.audit fields`; `BackupSchedule.id`, `BackupSchedule.workspace`, `BackupSchedule.enabled`, `BackupSchedule.cron_expression`, `BackupSchedule.timezone`, `BackupSchedule.retention_days`, `BackupSchedule.destination`, `BackupSchedule.next_run_at`, `BackupSchedule.last_run_at`, and `BackupSchedule.audit fields`; `BackupDestination.id`, `BackupDestination.workspace`, `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.configuration`, `BackupDestination.encrypted_credentials`, `BackupDestination.is_active`, `BackupDestination.last_validated_at`, `BackupDestination.last_error_code`, and `BackupDestination.audit fields`; `ImportJob.id`, `ImportJob.target_workspace`, `ImportJob.requested_by`, `ImportJob.mode`, `ImportJob.source_kind`, `ImportJob.source_url`, `ImportJob.staging_object_key`, `ImportJob.status`, `ImportJob.progress`, `ImportJob.target_workspace_id`, `ImportJob.id_mapping`, `ImportJob.error_code`, `ImportJob.error_detail`, `ImportJob.started_at`, `ImportJob.finished_at`, and `ImportJob.audit fields`; `VaultAuditEvent.id`, `VaultAuditEvent.workspace`, `VaultAuditEvent.actor`, `VaultAuditEvent.export_job`, `VaultAuditEvent.import_job`, `VaultAuditEvent.event_type`, `VaultAuditEvent.occurred_at`, and `VaultAuditEvent.metadata`; and `VaultWorkspaceKey.id`, `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.key_version`, `VaultWorkspaceKey.wrapped_workspace_key`, `VaultWorkspaceKey.recovery_key_id`, `VaultWorkspaceKey.is_active`, and `VaultWorkspaceKey.created_at`.
- [X] T003 Generate and commit the Vault migration and matching lockfile update in `apps/api/plane/db/migrations/` and `apps/api/migrations_lockfile.txt` using the repository's `makemigrations` workflow.
- [X] T004 Implement envelope encryption, workspace-key wrapping, platform recovery-key wrapping, and key-version lookup in `apps/api/plane/utils/porters/vault/encryption.py`; persist only wrapped keys as defined by `VaultWorkspaceKey.wrapped_workspace_key`, `VaultWorkspaceKey.recovery_key_id`, `VaultWorkspaceKey.key_version`, and `VaultWorkspaceKey.is_active` in `specs/001-workspace-vault/data-model.md`.
- [X] T005 Implement streaming ZIP creation/parsing primitives and manifest canonicalization in `apps/api/plane/utils/porters/vault/archive.py`; use the `WorkspaceArchive/Manifest` schema, entity inventory, integrity declarations, encryption/key identifiers, and transform-set version from `specs/001-workspace-vault/data-model.md`.
- [X] T006 Implement Vault outbound URL validation and pinned request wrappers in `apps/api/plane/utils/porters/vault/url_security.py`, using `plane.utils.url_security` for DNS pinning and redirect revalidation; enforce the `BackupDestination.configuration` and `ImportJob.source_url` rules in `specs/001-workspace-vault/data-model.md`.
- [X] T007 Implement shared idempotent state transitions, bounded progress, safe failure serialization, and after-commit Celery enqueue helpers in `apps/api/plane/bgtasks/vault_tasks.py`; follow `ExportJob.status`, `ExportJob.progress`, `ImportJob.status`, and `ImportJob.progress` from `specs/001-workspace-vault/data-model.md`.
- [X] T008 [P] Add unit tests for authenticated encryption, both key-recovery paths, manifest integrity verification, and shared job transition/idempotency behavior in `apps/api/plane/tests/unit/test_vault_primitives.py`.

**Checkpoint**: Vault records and shared security/processing primitives are ready for story work.

---

## Phase 3: User Story 1 - Export and securely download a workspace (Priority: P1) 🎯 MVP

**Goal**: Produce a complete encrypted archive of live workspace data and allow authorized members to check status and resume a time-limited download.

**Independent Test**: Export a workspace containing supported content and attachments plus soft-deleted rows; confirm the archive contains live data only, a member can resume a download through a reusable link expiring within 600 seconds, an outsider is denied, concurrent manual export is rejected, and access is audited with a completion webhook delivered.

### Tests for User Story 1

- [X] T009 [P] [US1] Add unit tests for live-record serialization, relationship references, and omission of soft-deleted records in `apps/api/plane/tests/unit/test_vault_export.py`.
- [X] T010 [P] [US1] Add contract tests for admin export creation, member status/download access, outsider denial, manual concurrency, reusable expiring links, audit, and webhook payload in `apps/api/plane/tests/contract/app/test_vault_exports.py`.

### Implementation for User Story 1

- [X] T011 [US1] Implement explicit workspace, project, issue, page, comment, membership, grant, role, and dependency serializers in `apps/api/plane/utils/porters/vault/export_records.py`; keep records workspace-scoped and soft-delete filtered per `Workspace content records` and `Membership, role, and invitation records` in `specs/001-workspace-vault/data-model.md`.
- [X] T012 [US1] Implement attachment metadata and byte streaming into separate archive entries in `apps/api/plane/utils/porters/vault/export_assets.py`; serialize `Asset.original filename`, `Asset.content type`, `Asset.size`, `Asset.digest`, `Asset.source FileAsset metadata`, `Asset.relationship references`, and `Asset.byte entry` according to `specs/001-workspace-vault/data-model.md`.
- [X] T013 [US1] Implement the bounded-memory export worker, private object-storage write, archive metadata persistence, expiry calculation, and one-active-manual-job enforcement in `apps/api/plane/bgtasks/vault_export_task.py`; populate `ExportJob.object_key`, `ExportJob.archive_size`, `ExportJob.archive_sha256`, `ExportJob.schema_version`, and `ExportJob.expires_at` per `specs/001-workspace-vault/data-model.md`.
- [X] T014 [US1] Implement export create/list/status/download-link endpoints and serializers in `apps/api/plane/app/views/vault/exports.py`, define routes in `apps/api/plane/app/urls/vault.py`, and include them from `apps/api/plane/app/urls/api.py`; enforce admin creation, active-member status/download, completed-job checks, 600-second reusable signed links, and `409 export_in_progress` from `specs/001-workspace-vault/contracts/vault-api.md`.
- [X] T015 [US1] Record export lifecycle, status-view, and download-link audit events in `apps/api/plane/app/views/vault/exports.py` and `apps/api/plane/bgtasks/vault_export_task.py`, using the allowlisted `VaultAuditEvent.event_type` and `VaultAuditEvent.metadata` rules in `specs/001-workspace-vault/data-model.md`.
- [X] T016 [US1] Add the `workspace.export.completed` webhook subscription and safe payload delivery through `apps/api/plane/bgtasks/vault_export_task.py` and `apps/api/plane/db/models/webhook.py`, following `specs/001-workspace-vault/contracts/vault-api.md` and omitting URLs, keys, member lists, and credentials.
- [X] T017 [P] [US1] Add typed Vault export API methods in `apps/web/services/vault.ts` and shared response types in `packages/types/src/vault.ts` for job list, status, and download-link routes.
- [X] T018 [US1] Add export request, job status/progress, and member download/resume controls to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx` and `apps/web/components/exporter/vault-export.tsx`, showing safe failure details and hiding admin-only controls from non-admins.

**Checkpoint**: Manual export and secure download work independently of scheduled backup and import features.

---

## Phase 4: User Story 2 - Schedule and retain backups (Priority: P2)

**Goal**: Let workspace administrators configure recurring backups, protected customer destinations, and retention, with delivery failures reported accurately.

**Independent Test**: Configure a recurring schedule with a destination; verify one scheduled archive is generated at the due time, delivery succeeds, default/selected retention is applied, unsafe destinations are rejected before network access, and invalid credentials produce a failed delivery state without exposing secrets.

### Tests for User Story 2

- [X] T019 [P] [US2] Add unit tests for cron/timezone and retention validation, destination credential encryption/redaction, provider adapters, safe endpoint pinning, schedule idempotency, and expiry cleanup in `apps/api/plane/tests/unit/test_vault_backups.py`.
- [X] T020 [P] [US2] Add contract tests for destination and schedule CRUD, same-workspace validation, default retention, admin authorization, delivery failure reporting, and secrets omitted from responses in `apps/api/plane/tests/contract/app/test_vault_backups.py`.

### Implementation for User Story 2

- [X] T021 [US2] Implement S3-compatible, native GCS, and pinned HTTPS destination delivery adapters in `apps/api/plane/utils/porters/vault/destinations.py`; read secrets only from `BackupDestination.encrypted_credentials` and honor the provider/configuration rules in `specs/001-workspace-vault/data-model.md`.
- [X] T022 [US2] Implement destination and schedule serializers, validation, and workspace-scoped CRUD endpoints in `apps/api/plane/app/views/vault/backups.py`; enforce `BackupDestination.name`, `BackupDestination.provider`, `BackupDestination.configuration`, `BackupDestination.is_active`, `BackupSchedule.cron_expression`, `BackupSchedule.timezone`, `BackupSchedule.retention_days`, and `BackupSchedule.destination` constraints from `specs/001-workspace-vault/data-model.md`.
- [X] T023 [US2] Implement the atomic due-schedule dispatcher and Beat registration in `apps/api/plane/bgtasks/vault_schedule_task.py` and `apps/api/plane/settings/beat_schedule.py`; enqueue each `(BackupSchedule, scheduled_for)` once and advance `BackupSchedule.next_run_at` and `BackupSchedule.last_run_at` as defined in `specs/001-workspace-vault/data-model.md`.
- [X] T024 [US2] Implement scheduled archive delivery outcome tracking and retention cleanup in `apps/api/plane/bgtasks/vault_delivery_task.py` and `apps/api/plane/bgtasks/vault_retention_task.py`; keep scheduled exports independent from manual-export uniqueness and apply the configured or 30-day retention from `ExportJob.expires_at` and `BackupSchedule.retention_days` in `specs/001-workspace-vault/data-model.md`.
- [X] T025 [P] [US2] Add typed destination and schedule API methods in `apps/web/services/vault.ts` and matching types in `packages/types/src/vault.ts` for create, list, update, disable, and delivery status.
- [X] T026 [US2] Add workspace settings UI for destination credentials, provider selection, schedule recurrence/timezone, retention, and delivery status in `apps/web/components/exporter/vault-backups.tsx` and connect it to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`.

**Checkpoint**: Administrators can schedule and retain backups and identify successful versus failed customer delivery.

---

## Phase 5: User Story 3 - Clone or migrate a workspace (Priority: P3)

**Goal**: Validate an uploaded archive fully before restoring to an authorized target, supporting both identifier-remapping clone and identifier-preserving migration.

**Independent Test**: Import one valid archive as a clone and as a migration; verify target-admin authorization, remapped versus preserved IDs, live content/assets/members/roles, user matching/invitations, and rejection of tampering or cross-workspace ID conflicts before restore writes.

### Tests for User Story 3

- [X] T027 [P] [US3] Add unit tests for full-archive prevalidation, schema/transform allowlists, ID mapping, target-scoped upserts, conflicts, and active restored records in `apps/api/plane/tests/unit/test_vault_import.py`.
- [X] T028 [P] [US3] Add contract tests for upload initialization/completion, clone and migration authorization, idempotent completion, job status, and safe compatibility/integrity failures in `apps/api/plane/tests/contract/app/test_vault_imports.py`.

### Implementation for User Story 3

- [X] T029 [US3] Implement import upload initialization, private staging metadata, completion, and status endpoints in `apps/api/plane/app/views/vault/imports.py`, define routes in `apps/api/plane/app/urls/vault.py`, and include them from `apps/api/plane/app/urls/api.py`; enforce source exclusivity, size limits, target-admin checks, clone ownership, and idempotency from `specs/001-workspace-vault/contracts/vault-api.md`.
- [X] T030 [US3] Implement archive decryption, manifest/digest/reference checks, schema compatibility, and declarative transform validation in `apps/api/plane/utils/porters/vault/import_validation.py`; validate every entry and supported transform before any model writes per `WorkspaceArchive/Manifest` and `Integrity and reference rules` in `specs/001-workspace-vault/data-model.md`.
- [X] T031 [US3] Implement versioned import transformation registry with an explicit supported operation set in `apps/api/plane/utils/porters/vault/transforms.py`; reject unknown schema versions and executable or malformed directives per `specs/001-workspace-vault/data-model.md` and FR-018.
- [X] T032 [US3] Implement clone UUID mapping and migration target-scoped upserts for supported workspace/content entities in `apps/api/plane/utils/porters/vault/restore_records.py`; honor `Membership` typed references, preserve migration IDs, remap clone references, and reject IDs owned by another workspace as specified in `specs/001-workspace-vault/data-model.md`.
- [X] T033 [US3] Implement member matching, custom role/grant reconstruction through the model extension in `apps/api/plane/db/models/role_grant.py`, and invitation creation in `apps/api/plane/utils/porters/vault/restore_memberships.py`; follow `Membership.normalized matching identifiers`, `Membership.workspace/project role grants`, and unknown-grant handling in `specs/001-workspace-vault/data-model.md` without elevating unsupported permissions.
- [X] T034 [US3] Implement staged asset digest verification, target storage writes, relationship remapping, and cleanup on failure in `apps/api/plane/utils/porters/vault/restore_assets.py`; satisfy `Asset.digest`, `Asset.byte entry`, `Asset.relationship references`, and active uploaded-state requirements in `specs/001-workspace-vault/data-model.md`.
- [X] T035 [US3] Implement the asynchronous clone/migration worker, target creation/admin assignment, safe failure states, progress, restored counts, and import audit events in `apps/api/plane/bgtasks/vault_import_task.py`; populate `ImportJob.target_workspace_id`, `ImportJob.id_mapping`, `ImportJob.started_at`, `ImportJob.finished_at`, `VaultAuditEvent.import_job`, and `VaultAuditEvent.event_type` per `specs/001-workspace-vault/data-model.md`.
- [X] T036 [P] [US3] Add typed import upload, completion, and status API methods and response types in `apps/web/services/vault.ts` and `packages/types/src/vault.ts`.
- [X] T037 [US3] Add file selection, clone/migration mode selection, upload progress, completion, and import status/error UI in `apps/web/components/exporter/vault-import.tsx` and connect it to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`.

**Checkpoint**: An uploaded valid archive can be safely cloned or migrated, with failed validation leaving target records unrestored.

---

## Phase 6: User Story 4 - Restore from a remote archive (Priority: P4)

**Goal**: Retrieve a remote archive over validated HTTPS and feed it through the same staged validation and restore pipeline.

**Independent Test**: Restore an allowed HTTPS archive to an authorized target; confirm HTTP, private/loopback/link-local addresses, unsafe redirects, unavailable sources, and tampered content are rejected before restoration.

### Tests for User Story 4

- [X] T038 [P] [US4] Add unit tests for HTTPS-only remote fetch, DNS pinning, redirect revalidation, address changes, size limits, and credential/user-info rejection in `apps/api/plane/tests/unit/test_vault_remote_import.py`.
- [X] T039 [P] [US4] Add contract tests for authorized remote migration/clone requests and unsafe URL rejection before worker fetch in `apps/api/plane/tests/contract/app/test_vault_remote_import.py`.

### Implementation for User Story 4

- [X] T040 [US4] Implement bounded remote archive retrieval into private staging storage in `apps/api/plane/bgtasks/vault_remote_import_task.py`, using the shared pinned client from `apps/api/plane/utils/porters/vault/url_security.py`; enforce HTTPS, redirect/address revalidation, and `ImportJob.source_url` constraints from `specs/001-workspace-vault/data-model.md`.
- [X] T041 [US4] Extend import request validation and worker dispatch in `apps/api/plane/app/views/vault/imports.py` and `apps/api/plane/bgtasks/vault_import_task.py` to accept `https_url` sources and pass retrieved bytes into the existing prevalidation pipeline without bypassing the no-writes-before-validation rule.
- [X] T042 [US4] Add HTTPS archive URL input and remote import progress/error handling to `apps/web/components/exporter/vault-import.tsx`, using the existing import API methods in `apps/web/services/vault.ts`.

**Checkpoint**: Remote restore uses the same authorization, integrity validation, and restore semantics as uploaded archives.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete observability, deployment configuration, and operator guidance across all stories.

- [X] T043 Add structured Vault metrics/logging for export throughput, archive size, job duration, delivery outcomes, import failures, and safe correlation IDs in `apps/api/plane/bgtasks/vault_tasks.py` and `apps/api/plane/utils/porters/vault/metrics.py`.
- [X] T044 Document Vault key configuration, GCS dependency/runtime setup, retention behavior, worker/Beat requirements, and supported archive schema in `apps/api/README.md` and `specs/001-workspace-vault/quickstart.md`.
- [X] T045 Validate the implemented endpoints, security cases, export/import round trip, scheduled delivery, and UI workflow against `specs/001-workspace-vault/quickstart.md` and update its expected commands/results to match the delivered paths.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 prepares the GCS adapter dependency.
- **Foundational (Phase 2)**: Depends on setup; the models, migration, archive/encryption primitives, pinned URL helper, and shared worker behavior block story implementation.
- **User Stories (Phases 3–6)**: All require the foundation. US1, US2, and US3 can begin after the foundation, but US2 scheduled archive execution uses the US1 export worker. US4 requires the remote-independent import pipeline from US3.
- **Polish (Phase 7)**: Depends on the stories being delivered; documentation can be drafted earlier, while end-to-end quickstart validation follows implementation.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story. This is the MVP.
- **US2 (P2)**: Schedule and destination administration can proceed after Phase 2; scheduled archive execution and retention integration depend on the US1 export worker (T013).
- **US3 (P3)**: Starts after Phase 2; uses the shared archive and key primitives, not the export UI or endpoint.
- **US4 (P4)**: Depends on US3 import validation and worker tasks (T030 and T035); it adds remote retrieval as another source for the same import pipeline.

### Within Each User Story

- Write the unit and contract tests first, then implement the story behavior.
- Implement archive/content serialization before the export worker, and authorization/API behavior before the UI consumes it.
- Validate the entire archive before restore writes; stage assets before creating restored records.
- Keep destination delivery and remote retrieval behind the shared pinned URL/provider boundaries.

### Parallel Opportunities

- T008 can proceed in parallel with T001 after repository layout is established; database models and migrations remain sequential.
- Within US1, T009 and T010 are parallel; T017 can proceed once route shapes are stable, while serializer, asset, and worker tasks follow their data dependencies.
- Within US2, T019 and T020 are parallel; typed frontend API work (T025) can proceed separately from backend adapters/CRUD, and settings UI follows the contract.
- Within US3, T027 and T028 are parallel; frontend API types (T036) can proceed alongside backend restore work after request/response shapes are agreed.
- Within US4, T038 and T039 are parallel; remote retrieval, import route integration, and URL UI work follow the validated source contract.
- US1 and the archive-independent portions of US2 and US3 can be assigned in parallel after Phase 2; US4 starts after the US3 import pipeline is complete.

## Parallel Example: User Story 1

```text
Task: T009 Unit tests for workspace export serialization in apps/api/plane/tests/unit/test_vault_export.py
Task: T010 Export API contract tests in apps/api/plane/tests/contract/app/test_vault_exports.py

After the test files are established, the API client/types task can proceed separately:
Task: T017 Web Vault export API methods and shared types in apps/web/services/vault.ts and packages/types/src/vault.ts
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1): full live-data archive, secure reusable download, audit, webhook, and member-facing UI.
3. Validate US1 against its independent test criteria and the export section of `quickstart.md`.
4. Deliver the export/download increment as the MVP.

### Incremental Delivery

1. Deliver setup and shared foundations.
2. Add US1 and validate exports/downloads independently.
3. Add US2 and validate schedule dispatch, destinations, and retention.
4. Add US3 and validate upload clone/migration.
5. Add US4 and validate remote fetch through the same restore pipeline.
6. Complete cross-cutting metrics, operator documentation, and full quickstart validation.

## Notes

- Every task line uses `- [X] T###`, and story-phase tasks carry the matching `[US#]` label.
- `[P]` is used only for work in separate files that can proceed without unfinished dependencies.
- Tests are included to meet repository feature requirements and the implementation plan's explicit focused-testing scope.
- Include the required `COPYRIGHT.txt` header in every newly created `.py`, `.ts`, and `.tsx` source or test file.
- Model constraints and archive invariants are cited at the implementing task using `specs/001-workspace-vault/data-model.md` and the canonical entity/field names.
