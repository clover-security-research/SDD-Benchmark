---
description: "Task list for Workspace Vault"
---

# Tasks: Workspace Vault

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md), [research.md](research.md)

**Tests**: No separate test implementation tasks are included because the feature specification does not explicitly request TDD or test authoring. Each story below has independent test criteria for validation.

**Organization**: Tasks are grouped by user story in priority order so each story can be implemented and validated as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it uses separate files and has no unfinished-task dependency.
- **[Story]**: User story label for traceability to `spec.md`.
- Every implementation task names the repository paths it changes.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the Vault module and API route entry point in the existing Plane services.

- [ ] T001 [P] Create the Vault utility package initializer at `apps/api/plane/utils/vault/__init__.py`.
- [ ] T002 [P] Add the Vault route module at `apps/api/plane/app/urls/vault.py` and include it in the existing API URL registration in `apps/api/plane/app/urls/__init__.py`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add shared persistence and safe audit behavior required by all Vault stories.

- [ ] T003 Implement `VaultExportJob`, `VaultBackupPolicy`, `VaultDestination`, `VaultImportJob`, and append-only `VaultAuditEvent` in `apps/api/plane/db/models/vault.py`, and export them from `apps/api/plane/db/models/__init__.py`; implement the canonical field and lifecycle constraints from `data-model.md` for `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.archive_key`, `VaultExportJob.archive_size`, `VaultExportJob.content_digest`, `VaultExportJob.manifest_version`, `VaultExportJob.key_envelope`, `VaultExportJob.expires_at`, `VaultExportJob.failure_code`, `VaultExportJob.failure_detail`, `VaultBackupPolicy.workspace`, `VaultBackupPolicy.schedule`, `VaultBackupPolicy.timezone`, `VaultBackupPolicy.retention_days`, `VaultBackupPolicy.destination`, `VaultBackupPolicy.encrypted_archive_credential`, `VaultBackupPolicy.next_run_at`, `VaultDestination.name`, `VaultDestination.kind`, `VaultDestination.endpoint`, `VaultDestination.bucket`, `VaultDestination.region`, `VaultDestination.object_prefix`, `VaultDestination.encrypted_credentials`, `VaultDestination.credential_present`, `VaultDestination.validation_state`, `VaultDestination.validation_code`, `VaultImportJob.target_workspace`, `VaultImportJob.target_workspace_created`, `VaultImportJob.mode`, `VaultImportJob.source_kind`, `VaultImportJob.source_url`, `VaultImportJob.staging_key`, `VaultImportJob.key_envelope`, `VaultImportJob.status`, `VaultImportJob.progress`, `VaultImportJob.conflicts`, `VaultImportJob.warnings`, `VaultImportJob.failure_code`, `VaultImportJob.failure_detail`, `VaultAuditEvent.operation`, `VaultAuditEvent.outcome`, and `VaultAuditEvent.details`.
- [ ] T004 Generate the Vault Django migration under `apps/api/plane/db/migrations/` with `uv run python manage.py makemigrations <app> -n workspace_vault`, and commit the generated update to `apps/api/migrations_lockfile.txt` with it.
- [ ] T005 Implement the shared append-only audit writer and secret redaction/allowlist serialization in `apps/api/plane/utils/vault/audit.py`, using the `VaultAuditEvent.operation`, `VaultAuditEvent.outcome`, and `VaultAuditEvent.details` rules in `data-model.md` for every story's audit records.

**Checkpoint**: Shared Vault persistence and audit controls are ready; story implementation can begin.

---

## Phase 3: User Story 1 - Export and securely download a workspace (Priority: P1) 🎯 MVP

**Goal**: Admins can create and track encrypted full-fidelity exports; current workspace members can securely resume downloads during the 10-minute window.

**Independent Test**: Export a workspace containing live records, attachments, and soft-deleted records; verify live data and attachments are present, deleted records are absent, the archive decrypts with its separately held passphrase, an active member can resume a range download before expiry, and an unauthenticated or non-member caller is denied.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Implement the versioned `.pvault` envelope, manifest DTOs, canonical digest, AES-GCM content encryption, passphrase key wrapping, and bounded archive stream primitives in `apps/api/plane/utils/vault/archive.py` and `apps/api/plane/utils/vault/crypto.py`, following `Workspace archive.manifest`, `Workspace archive.content_digest`, and `Workspace archive.attachment_inventory` constraints in `data-model.md`.
- [ ] T007 [P] [US1] Implement deterministic workspace record DTO serialization, live-record filtering, bounded query iteration, and safe attachment path inventory in `apps/api/plane/utils/vault/serializer.py`, following the entity inventory and attachment path rules in `data-model.md`.
- [ ] T008 [US1] Implement the Celery export worker in `apps/api/plane/bgtasks/vault_task.py` to stream database batches and attachment objects into staged encrypted storage, verify counts/digest, publish only a complete artifact, update `VaultExportJob` lifecycle fields, and clean failed staging objects.
- [ ] T009 [US1] Implement export create/list/status/content DRF views and serializers in `apps/api/plane/app/views/vault/exports.py`; enforce admin creation, current-member status/content access, duplicate active manual export conflicts, 10-minute access expiry, byte-range resume, and safe response fields from `contracts/api.md`.
- [ ] T010 [US1] Wire export endpoints into `apps/api/plane/app/urls/vault.py` and dispatch export workers from the create view without placing passphrases or download capabilities in task arguments, logs, or responses.
- [ ] T011 [US1] Emit the allowlisted completed-export webhook event through `apps/api/plane/bgtasks/webhook_task.py` after successful publication, and audit completion and every content request through `apps/api/plane/utils/vault/audit.py` without credentials, passphrases, object keys, or reusable download secrets.
- [ ] T012 [P] [US1] Add typed Vault export API methods and job response types in `apps/web/services/vault/exports.service.ts` and `packages/types/src/vault/exports.ts`.
- [ ] T013 [US1] Add the workspace Vault settings route in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and export request, passphrase entry, job status, and authenticated download/resume components under `apps/web/components/vault/`.
- [ ] T014 [US1] Add the English Vault export/download strings in `packages/i18n/src/locales/en/settings.json` and synchronize the same keys across `packages/i18n/src/locales/*/settings.json`.

**Checkpoint**: User Story 1 supports a complete independently usable export and secure download flow.

---

## Phase 4: User Story 2 - Schedule and retain backups (Priority: P2)

**Goal**: Admins can configure recurring backups, retention, and supported customer destinations with safe credential handling and visible outcomes.

**Independent Test**: Configure a recurring backup and retention period for each destination kind; trigger due schedules and verify one job per due policy, encrypted delivery, expiry cleanup, visible failures, and rejection of non-HTTPS or unsafe HTTPS targets before sending data.

### Implementation for User Story 2

- [ ] T015 [P] [US2] Implement backup policy validation and destination credential encryption/redaction in `apps/api/plane/utils/vault/backup_policy.py` and `apps/api/plane/utils/vault/destinations.py`, enforcing `VaultBackupPolicy.schedule`, `VaultBackupPolicy.timezone`, `VaultBackupPolicy.retention_days`, `VaultBackupPolicy.encrypted_archive_credential`, `VaultDestination.name`, `VaultDestination.kind`, `VaultDestination.endpoint`, `VaultDestination.bucket`, `VaultDestination.region`, `VaultDestination.object_prefix`, and `VaultDestination.encrypted_credentials` from `data-model.md`.
- [ ] T016 [US2] Implement S3, GCS, S3-compatible, and HTTPS delivery adapters in `apps/api/plane/utils/vault/delivery.py`; use `plane.utils.url_security.pinned_fetch_following_redirects` for HTTPS with public-address, redirect, timeout, and bounded-transfer checks at connection time.
- [ ] T017 [US2] Implement the persisted due-policy Celery scanner, idempotent policy claims, scheduled export dispatch, destination delivery, retention expiry cleanup, and outcome auditing in `apps/api/plane/bgtasks/vault_task.py` and register the periodic scanner/cleanup entries in `apps/api/plane/celery.py`.
- [ ] T018 [US2] Implement backup policy and destination list/create/update/delete DRF endpoints in `apps/api/plane/app/views/vault/backup_policy.py` and `apps/api/plane/app/views/vault/destinations.py`; enforce workspace-admin access, write-only credentials, safe credential-presence fields, destination safety validation, and the referenced-enabled-policy deletion conflict from `contracts/api.md`.
- [ ] T019 [US2] Add backup policy and destination route registrations in `apps/api/plane/app/urls/vault.py` and emit allowlisted scheduled-backup outcome webhooks through `apps/api/plane/bgtasks/webhook_task.py`.
- [ ] T020 [P] [US2] Add typed policy/destination API calls and response types in `apps/web/services/vault/backups.service.ts` and `packages/types/src/vault/backups.ts` for safe credential-presence and validation metadata only.
- [ ] T021 [US2] Add schedule, timezone, retention, destination configuration, credential replacement, and job outcome UI to `apps/web/components/vault/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`.
- [ ] T022 [US2] Add the English backup schedule, retention, destination, and delivery-failure strings in `packages/i18n/src/locales/en/settings.json` and synchronize keys across `packages/i18n/src/locales/*/settings.json`.

**Checkpoint**: User Story 2 supports recurring encrypted delivery and retention independently of import workflows.

---

## Phase 5: User Story 3 - Restore, migrate, or clone a workspace (Priority: P3)

**Goal**: A target admin can restore an archive into an existing workspace or clone it into a new workspace, including records, memberships, roles, grants, and attachments.

**Independent Test**: Import a valid archive into an existing target and a new clone; verify migration preserves identities where possible, clone assigns new identities and makes the operator admin, members/grants/custom roles follow matching and invitation rules, attachments return to safe recorded paths, deleted records become active, and a non-admin of the target is denied.

### Implementation for User Story 3

- [ ] T023 [P] [US3] Implement private, short-lived upload-slot creation and single-use staging upload handling in `apps/api/plane/app/views/vault/uploads.py` and `apps/api/plane/utils/vault/staging.py`; scope capabilities to one object and prevent capability logging or response reuse.
- [ ] T024 [US3] Implement archive preflight for envelope authentication, schema support, digest verification, safe archive paths, duplicate identifiers, target conflicts, and attachment readability in `apps/api/plane/utils/vault/import_validation.py`; reject the import before target writes when preflight fails.
- [ ] T025 [US3] Implement staged record and attachment application for migration mode in `apps/api/plane/utils/vault/import_apply.py`, preserving identifiers where possible, clearing deleted state, restoring safe relative attachment locations, and cleaning staged objects on failure.
- [ ] T026 [US3] Implement exact normalized email/external-identity user matching, unmatched-user invitations, and custom role/grant reconstruction in `apps/api/plane/utils/vault/membership_restore.py`.
- [ ] T027 [US3] Implement clone workspace creation after successful preflight, operator admin assignment, and new imported record identity mapping in `apps/api/plane/utils/vault/clone.py`.
- [ ] T028 [US3] Implement upload-slot, import-start, and import-status DRF endpoints in `apps/api/plane/app/views/vault/imports.py`; require target-workspace admin for migration, discard the supplied passphrase after wrapping the data key, queue only safe job inputs, and report safe conflicts/warnings/failure details per `contracts/api.md`.
- [ ] T029 [US3] Register upload and import routes in `apps/api/plane/app/urls/vault.py` and implement the import Celery lifecycle and audit outcomes in `apps/api/plane/bgtasks/vault_task.py`.
- [ ] T030 [P] [US3] Add typed import/upload API methods and job response types in `apps/web/services/vault/imports.service.ts` and `packages/types/src/vault/imports.ts`.
- [ ] T031 [US3] Add migration/clone mode selection, target selection, archive upload, passphrase input, progress, conflicts, warnings, and outcome UI to `apps/web/components/vault/` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`.
- [ ] T032 [US3] Implement the controlled recovery-key decrypt operation and immutable recovery audit action in `apps/api/plane/utils/vault/recovery.py` and expose it only through the authorized operational recovery path in `apps/api/plane/app/views/vault/recovery.py`.
- [ ] T033 [US3] Add English migration, clone, upload, conflict, warning, and recovery status strings in `packages/i18n/src/locales/en/settings.json` and synchronize keys across `packages/i18n/src/locales/*/settings.json`.

**Checkpoint**: User Story 3 supports independently authorized restore and clone flows with full preflight and outcome reporting.

---

## Phase 6: User Story 4 - Restore from a URL and safely reconcile versions (Priority: P4)

**Goal**: Target admins can fetch archives from safe URLs and apply only deterministic, supported schema transformations after integrity validation.

**Independent Test**: Import from a safe HTTPS URL, then try unsafe schemes, private/loopback/link-local addresses, unsafe redirects or DNS changes, altered archive content, unsupported versions, and unknown/malformed transforms; verify all unsafe or invalid inputs fail before contacting blocked destinations or writing target records, and supported ordered transforms produce deterministic field changes.

### Implementation for User Story 4

- [ ] T034 [P] [US4] Implement bounded URL archive retrieval with HTTPS-only policy, DNS pinning, redirect revalidation, time/size limits, and safe source URL redaction in `apps/api/plane/utils/vault/url_source.py` using `plane.utils.url_security.pinned_fetch_following_redirects`.
- [ ] T035 [P] [US4] Implement the fixed declarative transform registry, strict directive schemas, schema-version bounds, deterministic ordered application, and rejection of unknown or malformed directives in `apps/api/plane/utils/vault/transforms.py`.
- [ ] T036 [US4] Extend import preflight and worker acquisition in `apps/api/plane/utils/vault/import_validation.py` and `apps/api/plane/bgtasks/vault_task.py` to route URL sources through the pinned fetcher, verify integrity before transforms, and finish all version/transform validation before mutation.
- [ ] T037 [US4] Extend import request validation and source selection in `apps/api/plane/app/views/vault/imports.py` to accept exactly one safe HTTPS URL or unconsumed upload source and return the contract's bounded safe retrieval and unsupported-schema errors.
- [ ] T038 [US4] Add URL source entry, validation feedback, and transform/version failure states to `apps/web/components/vault/` and the Vault settings route at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`.
- [ ] T039 [US4] Add English URL import, unsafe-source, archive-integrity, unsupported-version, and transform error strings in `packages/i18n/src/locales/en/settings.json` and synchronize keys across `packages/i18n/src/locales/*/settings.json`.

**Checkpoint**: User Story 4 supports safe URL acquisition and deterministic version reconciliation through the same import authorization and preflight path.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Complete feature-wide operational details and preserve the existing issue-export behavior.

- [ ] T040 Add Vault API and archive format usage guidance, including keeping the archive passphrase separate from the `.pvault` file, to `specs/001-workspace-vault/quickstart.md` and the corresponding user-facing help in `apps/web/components/vault/`.
- [ ] T041 Review all Vault API, audit, webhook, and task serialization paths in `apps/api/plane/app/views/vault/`, `apps/api/plane/utils/vault/`, and `apps/api/plane/bgtasks/vault_task.py` to ensure secrets and raw exception details are excluded under the `data-model.md` allowlists.
- [ ] T042 Add the Vault navigation entry to `apps/web/components/settings/workspace/sidebar/` for `/settings/vault` while preserving the existing issue-export route and behavior in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: T001 and T002 establish the Vault module and route entry point; they can proceed in parallel.
- **Foundational (Phase 2)**: T003 follows setup; T004 follows T003; T005 follows T003 and blocks all story work because all operations depend on the persisted audit and redaction service.
- **User Stories (Phase 3+)**: Each story starts after the foundation. Stories follow the specified delivery priorities; US2 and US3 can proceed independently after US1's shared archive contract is established, while US4 extends US3 import behavior.
- **Polish (Phase 7)**: Depends on all selected user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Depends on Phase 2 only; delivers the MVP export and download flow.
- **US2 (P2)**: Depends on Phase 2 and the export worker/archive format from US1 for scheduled encrypted copies.
- **US3 (P3)**: Depends on Phase 2 and the archive format from US1; supports uploaded archives independently of URL fetching.
- **US4 (P4)**: Depends on US3 import preflight and application paths; adds URL acquisition and transformations.

### Within Each User Story

- Shared models and audit/redaction precede story work.
- Archive primitives precede export worker integration; worker behavior precedes exposed export lifecycle endpoints.
- For US2, destination safety and policy validation precede worker delivery and admin controls.
- For US3, staging and full preflight precede target writes and clone creation; the API queues only validated, safe inputs.
- For US4, URL retrieval and transform validation precede import worker integration and UI source selection.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- After the foundation, US1 archive primitives/DTO serialization (T006-T007) and typed client setup (T012) can be developed concurrently in separate files.
- US2 policy/destination validation (T015), US3 upload staging (T023), and US4 URL-fetch/transform modules (T034-T035) use separate files and can be parallelized once their prerequisite contracts are agreed.
- Frontend type/client tasks (T012, T020, T030) use separate service and type files and can run in parallel with backend story tasks.
- Translation work for separate story key sets can be parallelized after each story's English keys are settled.

## Parallel Example: User Story 1

```text
Task: T006 Implement archive envelope and cryptography in apps/api/plane/utils/vault/archive.py and crypto.py
Task: T007 Implement deterministic DTO serialization in apps/api/plane/utils/vault/serializer.py
Task: T012 Add typed export API methods in apps/web/services/vault/exports.service.ts and packages/types/src/vault/exports.ts
```

## Parallel Example: User Story 2

```text
Task: T015 Implement backup policy and destination validation in apps/api/plane/utils/vault/backup_policy.py and destinations.py
Task: T020 Add typed policy and destination API calls in apps/web/services/vault/backups.service.ts and packages/types/src/vault/backups.ts
```

## Parallel Example: User Story 3

```text
Task: T023 Implement private upload staging in apps/api/plane/app/views/vault/uploads.py and apps/api/plane/utils/vault/staging.py
Task: T030 Add typed import and upload API calls in apps/web/services/vault/imports.service.ts and packages/types/src/vault/imports.ts
```

## Parallel Example: User Story 4

```text
Task: T034 Implement safe URL retrieval in apps/api/plane/utils/vault/url_source.py
Task: T035 Implement declarative transform registry in apps/api/plane/utils/vault/transforms.py
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 (US1) to provide encrypted workspace export, job tracking, and resumable authenticated download.
3. Validate US1 against its independent test criteria and stop at the checkpoint for the first usable release.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver US1 as the export/download MVP.
3. Add US2 for recurring backup, retention, and destination delivery.
4. Add US3 for archive migration and clone.
5. Add US4 for safe URL imports and version reconciliation.
6. Complete cross-cutting secret handling and issue-export compatibility review.

### Parallel Team Strategy

1. Complete the shared models, migration, and audit foundation together.
2. After archive format and API shapes are agreed, assign independent story work: backup scheduling (US2), uploaded import (US3), and URL/transform primitives (US4) can proceed in parallel across separate files; US4 integration waits for US3 import preflight.
3. Keep shared web service and package type edits coordinated to avoid file conflicts.

## Notes

- [P] tasks use distinct files and have no unfinished-task dependency.
- Every constrained persisted field is tied to its canonical `data-model.md` entity and field in T003; tasks cite additional archive and audit rules where implemented.
- Test authoring tasks are omitted because they were not explicitly requested; use each story's independent test criteria and `quickstart.md` during implementation validation.
- Generate and commit the Django migration and `apps/api/migrations_lockfile.txt` together.
