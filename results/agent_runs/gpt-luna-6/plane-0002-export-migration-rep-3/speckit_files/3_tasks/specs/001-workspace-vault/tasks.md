---

description: "Task list for Workspace Vault implementation"
---

# Tasks: Workspace Vault

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: plan.md and spec.md; research.md, data-model.md, contracts/, and quickstart.md

**Tests**: Include focused API unit/contract tests and web tests because the implementation plan and repository guidance require feature coverage.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Django API: `apps/api/plane/`
- Workspace web app: `apps/web/`
- Shared constants, types, and translations: `packages/constants/`, `packages/types/`, and `packages/i18n/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Install the one new runtime client and establish the web test runner specified by the plan.

- [ ] T001 [P] Add the official Google Cloud Storage client to `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` with the repository-pinned uv version.
- [ ] T002 [P] Add the Vitest configuration in `apps/web/vitest.config.ts` and a `test` script in `apps/web/package.json`, following `apps/live/vitest.config.ts` and the existing Vitest catalog dependency.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persistent job/archive/key records, shared job authorization and state handling, authenticated archive encryption, and private storage before story work begins.

**⚠️ CRITICAL**: Complete this phase before implementing user stories.

- [ ] T003 Create all persistent Vault records and their generated migration in `apps/api/plane/db/models/vault.py` and `apps/api/plane/db/migrations/`, register them in `apps/api/plane/db/models/__init__.py`, and commit the generated `apps/api/migrations_lockfile.txt`; implement canonical definitions for `VaultJob.id`, `VaultJob.workspace`, `VaultJob.source_workspace_id`, `VaultJob.initiated_by`, `VaultJob.schedule`, `VaultJob.job_type`, `VaultJob.status`, `VaultJob.phase`, `VaultJob.progress`, `VaultJob.started_at`, `VaultJob.finished_at`, `VaultJob.error_code`, `VaultJob.error_summary`, `VaultJob.result_report`, `VaultJob.created_at`, and `VaultJob.updated_at`; `VaultArchive.id`, `VaultArchive.job`, `VaultArchive.storage_key`, `VaultArchive.archive_format_version`, `VaultArchive.source_schema_version`, `VaultArchive.manifest_digest`, `VaultArchive.workspace_wrapped_data_key`, `VaultArchive.recovery_wrapped_data_key`, `VaultArchive.workspace_key_version`, `VaultArchive.recovery_key_version`, `VaultArchive.archive_size`, `VaultArchive.entity_counts`, `VaultArchive.asset_count`, `VaultArchive.created_at`, `VaultArchive.retain_until`, and `VaultArchive.available`; `VaultWorkspaceKey.id`, `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.key_version`, `VaultWorkspaceKey.encrypted_key_material`, `VaultWorkspaceKey.status`, `VaultWorkspaceKey.created_at`, and `VaultWorkspaceKey.retired_at`; `VaultDownloadAccess.id`, `VaultDownloadAccess.job`, `VaultDownloadAccess.workspace`, `VaultDownloadAccess.user`, `VaultDownloadAccess.issued_at`, `VaultDownloadAccess.expires_at`, `VaultDownloadAccess.outcome`, and `VaultDownloadAccess.request_id`; `VaultRecoveryAudit.id`, `VaultRecoveryAudit.archive`, `VaultRecoveryAudit.operator_id`, `VaultRecoveryAudit.reason`, `VaultRecoveryAudit.used_at`, and `VaultRecoveryAudit.request_id`; `VaultSchedule.id`, `VaultSchedule.workspace`, `VaultSchedule.created_by`, `VaultSchedule.cadence`, `VaultSchedule.weekday`, `VaultSchedule.time_of_day`, `VaultSchedule.timezone`, `VaultSchedule.retention_days`, `VaultSchedule.destination`, `VaultSchedule.enabled`, `VaultSchedule.next_run_at`, `VaultSchedule.last_run_at`, `VaultSchedule.created_at`, and `VaultSchedule.updated_at`; and `VaultDestination.id`, `VaultDestination.workspace`, `VaultDestination.name`, `VaultDestination.provider`, `VaultDestination.configuration`, `VaultDestination.encrypted_credentials`, `VaultDestination.credential_key_version`, `VaultDestination.validated_at`, `VaultDestination.last_delivery_at`, `VaultDestination.last_delivery_status`, `VaultDestination.created_at`, and `VaultDestination.updated_at`, all as defined in `specs/001-workspace-vault/data-model.md`, including each entity's validation and lifecycle rules.
- [ ] T004 [P] Implement shared queued/running/terminal state transitions, idempotent Celery claims, active-member/admin authorization checks, and safe job visibility for clone initiators in `apps/api/plane/utils/vault/jobs.py` and `apps/api/plane/utils/vault/permissions.py`.
- [ ] T005 [P] Implement versioned workspace and recovery key wrapping plus chunked authenticated archive encryption/decryption in `apps/api/plane/utils/vault/crypto.py`; read deployment key material from configured secrets and keep plaintext keys out of persistent records and logs.
- [ ] T006 [P] Implement private archive object put/get/delete, storage-key-only persistence, byte-range-compatible downloads, and staged-object cleanup in `apps/api/plane/utils/vault/storage.py` using the configured S3-compatible storage.

**Checkpoint**: Core persistence, authorization, job lifecycle, crypto, and private storage are ready for story implementation.

---

## Phase 3: User Story 1 - Export and securely download a workspace (Priority: P1) 🎯 MVP

**Goal**: Let workspace admins create one manual export at a time, let active members monitor jobs and issue short-lived audited resumable downloads, and emit safe completion metadata to configured audit webhooks.

**Independent Test**: Export representative live data and assets; verify job progress and an encrypted downloadable archive, soft-deleted exclusion, resume by byte range, denial for non-members, a link lifetime of at most 600 seconds, download audit, and duplicate manual-export rejection.

### Tests for User Story 1

- [ ] T007 [P] [US1] Write failing API unit and contract tests for admin-only export creation, member-only status/download, single active manual export, soft-delete filtering, link expiry/resume metadata, and download audit in `apps/api/plane/tests/unit/test_vault_export.py` and `apps/api/plane/tests/contract/test_vault_export.py`.
- [ ] T008 [P] [US1] Write failing web service, polling, download action, and role-gated page tests in `apps/web/tests/vault/vault-export.test.tsx`.

### Implementation for User Story 1

- [ ] T009 [P] [US1] Implement allowlisted, bounded-batch serialization of workspace/project settings, live domain records, membership/grants, supported role definitions, and associated assets, excluding soft-deleted rows and sensitive credentials, in `apps/api/plane/utils/vault/export.py`.
- [ ] T010 [US1] Implement the Celery manual-export task in `apps/api/plane/bgtasks/vault_task.py`, including conditional single-active-export enforcement, progress updates, authenticated archive creation, stable failure reporting, and completion metadata delivery to configured workspace audit webhooks.
- [ ] T011 [US1] Implement export request, job list/detail, and audited download-link views with current membership/admin checks, a maximum 600-second URL, and no URL in status responses in `apps/api/plane/app/views/vault/jobs.py` and `apps/api/plane/app/serializers/vault.py`.
- [ ] T012 [P] [US1] Add typed export/job/download API methods in `apps/web/services/vault.service.ts`, Vault job/download types in `packages/types/src/vault.ts`, and Vault fetch keys in `packages/constants/src/fetch-keys.ts`.
- [ ] T013 [US1] Add SWR-backed job polling and export/download actions in `apps/web/store/workspace/vault.store.ts` and `apps/web/components/vault/vault-job-list.tsx`.
- [ ] T014 [US1] Build the member-visible job/status/download experience and admin-only export controls in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`, including clear queued, running, completed, failed, and unavailable states.

**Checkpoint**: User Story 1 can be exercised without backup configuration or import features and is the suggested MVP.

---

## Phase 4: User Story 2 - Schedule and retain backups (Priority: P2)

**Goal**: Let admins configure recurring backups, retention, and customer-owned destinations; dispatch backups reliably and show safe delivery outcomes.

**Independent Test**: Configure a daily schedule with a 30-day retention and a destination; verify due-job dispatch, successful delivery, destination credential redaction, retention expiry, and safe failure for invalid/private HTTPS targets or unavailable destinations.

### Tests for User Story 2

- [ ] T015 [P] [US2] Write failing API unit and contract tests for schedule/destination validation, admin authorization, encrypted write-only credentials, due dispatch idempotency, provider outcomes, retention, and HTTPS address rejection in `apps/api/plane/tests/unit/test_vault_backups.py` and `apps/api/plane/tests/contract/test_vault_backups.py`.
- [ ] T016 [P] [US2] Write failing web tests for schedule and destination forms, validation feedback, secret write-only behavior, and delivery status in `apps/web/tests/vault/vault-backups.test.tsx`.

### Implementation for User Story 2

- [ ] T017 [P] [US2] Implement schedule and destination serializer validation in `apps/api/plane/app/serializers/vault.py` after T011, using canonical definitions for `VaultSchedule.id`, `VaultSchedule.workspace`, `VaultSchedule.created_by`, `VaultSchedule.cadence`, `VaultSchedule.weekday`, `VaultSchedule.time_of_day`, `VaultSchedule.timezone`, `VaultSchedule.retention_days`, `VaultSchedule.destination`, `VaultSchedule.enabled`, `VaultSchedule.next_run_at`, `VaultSchedule.last_run_at`, `VaultSchedule.created_at`, and `VaultSchedule.updated_at` from `specs/001-workspace-vault/data-model.md`, plus `VaultDestination.id`, `VaultDestination.workspace`, `VaultDestination.name`, `VaultDestination.provider`, `VaultDestination.configuration`, `VaultDestination.encrypted_credentials`, `VaultDestination.credential_key_version`, `VaultDestination.validated_at`, `VaultDestination.last_delivery_at`, `VaultDestination.last_delivery_status`, `VaultDestination.created_at`, and `VaultDestination.updated_at` from `specs/001-workspace-vault/data-model.md`; enforce ownership, supported values, retention bounds, and secret redaction.
- [ ] T018 [P] [US2] Implement S3, S3-compatible, GCS, and HTTPS destination adapters with encrypted credential handling and sanitized provider failures in `apps/api/plane/utils/vault/destinations.py`; use the existing pinned HTTP client and validate every DNS result/redirect for HTTPS.
- [ ] T019 [US2] Implement admin-only schedule and destination list/create/update/delete views in `apps/api/plane/app/views/vault/schedules.py` and `apps/api/plane/app/views/vault/destinations.py`, extending the serializers from T017 and rejecting deletion when an enabled schedule references a destination.
- [ ] T020 [US2] Extend the Celery task module after T010 with atomic due-schedule dispatch, daily/weekly timezone recurrence, scheduled backup execution through destination adapters, and retention processing in `apps/api/plane/bgtasks/vault_task.py`; implement deferred object cleanup for active downloads/imports in `apps/api/plane/utils/vault/retention.py`.
- [ ] T021 [US2] Add typed schedule and destination service methods and request/response types after T012 in `apps/web/services/vault.service.ts` and `packages/types/src/vault.ts`.
- [ ] T022 [US2] Build admin schedule and destination management forms, including cadence/timezone/retention fields, provider settings, write-only credentials, and backup outcome status in `apps/web/components/vault/vault-backup-settings.tsx`; the shared route composition is completed in T041.

**Checkpoint**: User Story 2 can schedule and deliver backups independently of importing archives.

---

## Phase 5: User Story 3 - Restore, migrate, or clone a workspace (Priority: P2)

**Goal**: Import an uploaded archive into an admin-authorized existing workspace while preserving IDs, or create a new workspace after preflight and remap IDs for clone; restore live content, assets, and representable grants.

**Independent Test**: Import a representative archive to an existing target and a new clone; verify target authorization, preserved versus remapped identifiers, live records/assets, matched member grants, invitations for unmatched users, custom role handling, and conflict reporting without partial target writes.

### Tests for User Story 3

- [ ] T023 [P] [US3] Write failing API tests for uploaded restore/clone authorization, preflight-before-write behavior, identifier preservation/remapping and collision reports, asset restoration, member matching/invitations, and safe role/grant mapping in `apps/api/plane/tests/unit/test_vault_import.py` and `apps/api/plane/tests/contract/test_vault_import.py`.

### Implementation for User Story 3

- [ ] T024 [US3] Implement uploaded archive intake and restore/clone job creation in `apps/api/plane/app/views/vault/imports.py` and `apps/api/plane/app/serializers/vault.py`, extending the shared serializer after T019; require target admin authority for restore and an eligible authenticated workspace creator for clone.
- [ ] T025 [US3] Implement import staging and preflight for archive version/schema, size limits, target identifier conflicts, supported records, and representable grants in `apps/api/plane/utils/vault/importer.py`, with no target writes before successful preflight.
- [ ] T026 [US3] Implement transactional restore and clone application for live records, remapped relationships, staged assets, matched memberships, preserved-grant invitations, and supported roles in `apps/api/plane/utils/vault/restore.py` and `apps/api/plane/bgtasks/vault_task.py`; make retries idempotent and clean staged objects on failure.
- [ ] T027 [US3] Extend the typed import/job service methods and result types in `apps/web/services/vault.service.ts` and `packages/types/src/vault.ts` after T012 and T021.
- [ ] T028 [US3] Add restore/clone mode selection, archive upload, target workspace selection, job progress, and actionable conflict/incompatibility feedback in `apps/web/components/vault/vault-import.tsx`; the shared route composition is completed in T041.

**Checkpoint**: User Story 3 completes uploaded archive restore and clone using target authorization and the shared preflight pipeline.

---

## Phase 6: User Story 4 - Transform and verify an archive (Priority: P2)

**Goal**: Verify archive integrity and apply only ordered, validated, bounded declarative transformations before any target changes.

**Independent Test**: Import valid archives using each supported operation and verify declared order; reject altered content, invalid directives, unknown helpers, excessive helper bounds, unsafe paths, and unsupported versions before target data changes.

### Tests for User Story 4

- [ ] T029 [P] [US4] Write failing API unit tests for digest/authentication failures, manifest path validation, supported operation arguments and order, helper count/size/depth/work limits, and rejection before target writes in `apps/api/plane/tests/unit/test_vault_transforms.py`.

### Implementation for User Story 4

- [ ] T030 [P] [US4] Implement versioned manifest encoding and validation for `format_version`, `source`, `workspace`, `entities`, `assets`, `transformations`, `helpers`, `integrity`, and `encryption` from `data-model.md` in `apps/api/plane/utils/vault/manifest.py`; reject path traversal, duplicate/unlisted/missing paths, unknown entities, and unsupported format/schema versions.
- [ ] T031 [P] [US4] Implement the fixed declarative transform engine for `enum_map`, `rename_field`, `sort_array`, bounded string substitution, and static table lookup in `apps/api/plane/utils/vault/transforms.py`; enforce the plan's helper count, size, nesting, and total-operation limits without evaluating executable expressions.
- [ ] T032 [US4] Integrate full authenticated-content and manifest digest verification plus ordered transformation validation into import preflight in `apps/api/plane/utils/vault/importer.py`, citing canonical `Archive Manifest.format_version`, `Archive Manifest.source`, `Archive Manifest.workspace`, `Archive Manifest.entities`, `Archive Manifest.assets`, `Archive Manifest.transformations`, `Archive Manifest.helpers`, `Archive Manifest.integrity`, and `Archive Manifest.encryption` definitions in `data-model.md`.

**Checkpoint**: Story 3's import pipeline now rejects altered or unsupported archives and applies only validated transformations before restoration.

---

## Phase 7: User Story 5 - Restore from a remote archive (Priority: P3)

**Goal**: Let an authorized operator start and track an import from a public HTTPS archive location using the same validation and restore rules as uploaded archives.

**Independent Test**: Start remote restore from a publicly reachable HTTPS archive and verify completion; repeat with non-HTTPS, private/loopback/link-local or mixed DNS, redirect-to-private, oversized, and unavailable locations and verify safe failure without target changes.

### Tests for User Story 5

- [ ] T033 [P] [US5] Write failing API tests for target authorization, pinned HTTPS fetch, prohibited DNS results, redirect revalidation, size/time limits, remote failures, and no target writes before the shared import checks pass in `apps/api/plane/tests/unit/test_vault_remote_import.py` and `apps/api/plane/tests/contract/test_vault_remote_import.py`.

### Implementation for User Story 5

- [ ] T034 [US5] Implement bounded remote archive retrieval with `plane.utils.url_security.pinned_fetch`/`pinned_fetch_following_redirects`, HTTPS-only validation, redirect-hop revalidation, and isolated staging in `apps/api/plane/utils/vault/remote_fetch.py`.
- [ ] T035 [US5] Add the remote-restore request variant and job dispatch to `apps/api/plane/app/views/vault/imports.py`, `apps/api/plane/app/serializers/vault.py`, and `apps/api/plane/bgtasks/vault_task.py`; require target admin authority and route the fetched object through the same `apps/api/plane/utils/vault/importer.py` preflight as uploaded archives.
- [ ] T036 [US5] Add typed remote-restore service support and an HTTPS archive URL form with target selection, job progress, and safe failure feedback in `apps/web/services/vault.service.ts` and `apps/web/components/vault/vault-import.tsx`.

**Checkpoint**: Remote restore uses the same integrity, transformation, authorization, and target-write safeguards as uploaded restore.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared API/UI registration, translations, and the feature validation path across all stories.

- [ ] T037 [P] Write a failing API unit test for the authorized operational recovery flow, required justification, and append-only audit record in `apps/api/plane/tests/unit/test_vault_recovery.py`.
- [ ] T038 [P] Implement restricted operational recovery-key use, authorization, required reason capture, and append-only audit logging in `apps/api/plane/utils/vault/recovery.py`, using `VaultRecoveryAudit` without recording key material or plaintext archive data.
- [ ] T039 [P] Register the completed Vault API URL patterns in `apps/api/plane/app/urls/vault.py` and include them from `apps/api/plane/app/urls/__init__.py`, covering exports, jobs, downloads, schedules, destinations, uploaded imports, and remote imports per `specs/001-workspace-vault/contracts/vault-api.yaml`.
- [ ] T040 [P] Add Vault labels, validation feedback, job states, and error strings to `packages/i18n/src/locales/en/workspace-settings.json` and every matching `packages/i18n/src/locales/*/workspace-settings.json` locale, then verify key parity with `pnpm --filter=@plane/i18n sync:check`.
- [ ] T041 [P] Compose the export, backup, and import components in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and add the Vault workspace-settings navigation entry in `packages/constants/src/settings/workspace.ts`.
- [ ] T042 Run the API, web, and type/lint commands documented in `specs/001-workspace-vault/quickstart.md` and resolve any implementation gaps in the source files identified by those results.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; T001 and T002 can run in parallel.
- **Foundational (Phase 2)**: Starts after Setup; complete T003-T006 before user stories.
- **User Stories (Phase 3+)**: Start after Foundational. US1, US2, and US3 can begin after the foundation, but sequence edits to shared serializer, Celery, and web service/type files as called out in their tasks. US4 depends on the US3 import pipeline (T024-T026). US5 depends on the US3 and US4 import pipeline (T024-T032).
- **Polish (Phase 8)**: Depends on all selected stories; recovery-key auditing, URL registration, localization, route composition, and quickstart validation follow the story implementations.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Foundational; no dependency on another story. MVP scope.
- **User Story 2 (P2)**: Starts after Foundational; backup schedule and destination behavior is independent of import. Extend shared serializers, Celery task, and web service/type files after US1 tasks T011, T010, and T012 respectively to avoid overlapping edits.
- **User Story 3 (P2)**: Starts after Foundational; establishes uploaded archive preflight and restore/clone behavior. Extend shared web service/type files after US1 and US2 service/type tasks to avoid overlapping edits.
- **User Story 4 (P2)**: Extends the US3 importer and must follow T024-T026.
- **User Story 5 (P3)**: Reuses the US3 importer and US4 validation, so follows T024-T032.

### Within Each User Story

- Tests precede story implementation tasks.
- Persistence and shared utilities precede services, tasks, endpoints, and UI integration.
- Import transformation and remote retrieval work reuses the validated base import pipeline.
- Complete a story's independent test criteria before treating that story as delivered.

### Parallel Opportunities

- T001 and T002 are independent setup tasks.
- Within US1, T007 and T008 can run together; after those tests are written, T009 and T012 can run together after foundation.
- Within US2, T015 and T016 can run together; after them, T017 and T018 can run together because they modify separate files.
- US1, US2, and US3 tests and isolated backend modules/components can be staffed in parallel after the foundation; changes to shared serializer, Celery, service/type, and route files should follow the task dependencies above.
- Within US4, complete T029 first; then T030 and T031 can run in parallel, followed by T032 integration.
- Within US5, complete T033 first; then T034 and T036 can run in parallel, followed by T035 integration with the importer.

## Parallel Example: User Story 1

```bash
# Write independent API and web tests together:
Task: "Add API export, authorization, and download tests in apps/api/plane/tests/unit/test_vault_export.py and apps/api/plane/tests/contract/test_vault_export.py"
Task: "Add export service and role-gated UI tests in apps/web/tests/vault/vault-export.test.tsx"

# After tests exist, implement separate archive and typed client modules together:
Task: "Implement bounded workspace snapshot serialization in apps/api/plane/utils/vault/export.py"
Task: "Add typed export and download methods in apps/web/services/vault.service.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational.
3. Complete Phase 3: User Story 1.
4. Validate export, access controls, audited resumable download, and status independently using the US1 criteria.
5. Deliver US1 as the first useful Vault increment.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Deliver US1 export and secure download.
3. Deliver US2 schedules, destinations, retention, and delivery.
4. Deliver US3 uploaded restore and clone.
5. Deliver US4 integrity and transformations, then US5 remote restore.
6. Complete cross-cutting registration, translation parity, and quickstart validation.

### Parallel Team Strategy

1. Complete Setup and Foundational work together.
2. After the foundation, assign US1, US2, and US3 tests and isolated modules/components to separate owners; sequence edits to shared serializer, Celery, and web service/type files.
3. Start US4 after the US3 import preflight and restore pipeline are in place.
4. Start US5 after the shared importer and transformation checks are complete.
5. Integrate routes and translations during the final phase.

## Notes

- `[P]` tasks use separate files and have no dependency on incomplete work.
- `[US#]` labels map implementation work to the corresponding story in `spec.md`.
- Data-model tasks cite each constrained entity field to its canonical definition in `data-model.md`; archive-manifest fields are cited in the implementing validation task.
- Test tasks are included because the plan and repository guidance require feature coverage.
