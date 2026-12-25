# Tasks: Workspace Export, Backup & Migration ("Vault")

**Input**: Design documents from `/specs/001-vault-export-migration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/vault-api.yaml, quickstart.md

**Tests**: Included. Neither spec.md nor the user asked for TDD, but plan.md defines a concrete test tree (unit, contract, smoke) and `AGENTS.md` requires tests for every feature. Each story's test tasks come before its implementation tasks and must fail first.

**Organization**: Tasks are grouped by user story (US1 to US5, in spec priority order) after a Setup and a Foundational phase. Phase numbering follows plan.md's delivery phases: Phase 0 is Foundational, Phases 1 to 5 are US1 to US5.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: Which user story the task belongs to (US1 to US5). Setup, Foundational and Polish tasks have no story label.
- All paths are repository-relative. Backend code lives under `apps/api/`.
- Field citations use the form `data-model.md` `Entity.field`.

## Path Conventions

- Pure logic: `apps/api/plane/utils/vault/`
- Models and migration: `apps/api/plane/db/models/vault.py`, `apps/api/plane/db/migrations/`
- Celery tasks: `apps/api/plane/bgtasks/vault_*.py`
- Views, serializers, URLs: `apps/api/plane/app/views/vault/`, `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`
- Tests: `apps/api/plane/tests/unit/vault/`, `apps/api/plane/tests/unit/bg_tasks/`, `apps/api/plane/tests/contract/app/`, `apps/api/plane/tests/smoke/`
- Every new `.py` file starts with the three-line header from `COPYRIGHT.txt`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration surface and package skeletons. No behavior change.

- [ ] T001 Add `FEATURE_VAULT` (default `0`), `VAULT_MASTER_KEY`, `VAULT_RECOVERY_KEY` and `VAULT_MAX_ARCHIVE_BYTES` (default 10 GiB) to `apps/api/plane/settings/common.py`, read from environment as the existing `ENABLE_*` flags are (research R19, R5, R11)
- [ ] T002 [P] Document the four Vault variables in `apps/api/.env.example`, including the 32-byte base64 key generation command from quickstart.md Prerequisites
- [ ] T003 [P] Create the empty package `apps/api/plane/utils/vault/__init__.py` and the empty package `apps/api/plane/app/views/vault/__init__.py`, both with the copyright header
- [ ] T004 [P] Create test package `__init__.py` files with the copyright header in `apps/api/plane/tests/unit/vault/`, `apps/api/plane/tests/unit/bg_tasks/` (if absent) and `apps/api/plane/tests/smoke/` (if absent)
- [ ] T005 [P] Confirm no dependency change is needed: run `uv sync` in `apps/api` and verify `apps/api/uv.lock` and `apps/api/pyproject.toml` are unchanged (research R21)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared models, crypto, archive container, claims, outbound guard, audit writer, admin permission and feature-flag gating. Every user story depends on these.

**CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation (write first, must fail)

- [ ] T006 [P] Write `apps/api/plane/tests/unit/vault/test_crypto.py`: AES-256-GCM round trip, nonce uniqueness across chunks, AAD binding (swapped or reordered chunks fail), DEK wrap and unwrap under both `VAULT_MASTER_KEY` and `VAULT_RECOVERY_KEY`, tamper detection (research R5, FR-050, FR-051)
- [ ] T007 [P] Write `apps/api/plane/tests/unit/vault/test_archive_integrity.py`: rejection before any record is written for a modified entity file, a per-entity hash mismatch, a manifest with a forged or missing HMAC, and an attachment path that escapes the attachment tree (SC-006, FR-033, FR-034)
- [ ] T008 [P] Write `apps/api/plane/tests/unit/vault/test_claims.py`: `SET NX` acquire, release only by the owning job (Lua compare-and-delete), TTL expiry releases a crashed worker's claim, TTL refresh, and the hourly rate-limit counter (FR-006, FR-007, research R3, R11)
- [ ] T009 [P] Write `apps/api/plane/tests/unit/vault/test_outbound_guard.py`: refuses private, loopback, link-local, `169.254.169.254` metadata, non-HTTPS schemes, and redirects to any of these, with no connection attempted (SC-003, FR-040 to FR-043)
- [ ] T010 [P] Write `apps/api/plane/tests/unit/vault/test_audit.py`: `VaultAuditEvent` refuses any `path` containing `?` or `X-Amz-`, requires `ticket_ref` for `recovery_key_used`, and exposes no update or delete path (FR-014, FR-015, FR-051)
- [ ] T011 [P] Write `apps/api/plane/tests/contract/app/test_vault_feature_flag.py`: with `FEATURE_VAULT=0` every `/api/workspaces/{slug}/vault/...` path returns 404 and no Vault beat entry is registered (research R19, A-1)

### Implementation

- [ ] T012 Create the typed error hierarchy in `apps/api/plane/utils/vault/errors.py`: a `VaultError` base and subclasses whose `code` values match the contract's `Error.code` enum (`export_already_running`, `restore_rate_limited`, `restore_in_progress`, `destination_invalid`, `outbound_target_refused`, `archive_rejected`, `key_unavailable`, `validation_error`, `feature_disabled`). Include the `error_category` values for `VaultBackupRun` (`destination_unreachable`, `credential_error`, `validation_error`, `limit_exceeded`, `internal`; data-model `VaultBackupRun.error_category`). Messages must never contain keys, storage keys or URLs (FR-017)
- [ ] T013 Implement `apps/api/plane/utils/vault/keys.py`: load and validate `VAULT_MASTER_KEY` and `VAULT_RECOVERY_KEY`, each 32 bytes after base64 decoding, and fail startup when `FEATURE_VAULT=1` and either is missing or the wrong length (research R5). Wire the check into app startup so it runs only when the flag is on
- [ ] T014 Implement `apps/api/plane/utils/vault/crypto.py`: AES-256-GCM encrypt and decrypt with a random 96-bit nonce stored as `nonce(12) || ciphertext || tag(16)`; generate a 256-bit DEK; wrap and unwrap the DEK under the master key and under the recovery key; derive the manifest HMAC key from the DEK with HKDF-SHA256 and info `vault-manifest`; build the per-chunk AAD from archive id, entity name and chunk index (research R5, R6)
- [ ] T015 Implement `apps/api/plane/utils/vault/archive.py`: zip container with `manifest.json`, `entities/{name}.ndjson.enc.NNNN` chunks and `attachments/<relative_path>.enc`; NDJSON chunk writer and reader that stream to disk; manifest writer that computes per-entity SHA-256 and the HMAC over canonical JSON of every other field; verifier that checks HMAC and hashes before any record is yielded; attachment paths must be relative and inside `attachments/` (research R4, R6, FR-034, data-model Manifest section)
- [ ] T016 Create the Vault models in `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Each model inherits `BaseModel`, as data-model.md specifies. Apply these constraints:
  - `VaultWorkspaceKey`: `workspace` unique with `CASCADE` (`data-model.md` `VaultWorkspaceKey.workspace`); `wrapped_dek` and `recovery_wrapped_dek` are never serialized (`VaultWorkspaceKey.recovery_wrapped_dek`); `dek_revealed_at` nullable (`VaultWorkspaceKey.dek_revealed_at`)
  - `VaultExportJob`: `status` choices `running`, `completed`, `failed` (`VaultExportJob.status`); `archive` nullable (`VaultExportJob.archive`); `download_url_ciphertext` and `download_url_expires_at` (`VaultExportJob.download_url_expires_at`); `failure_reason` (`VaultExportJob.failure_reason`)
  - `VaultArchive`: `origin` (`VaultArchive.origin`); `schema_version` (`VaultArchive.schema_version`); `storage_backend` (`VaultArchive.storage_backend`); `storage_key` (`VaultArchive.storage_key`); `content_sha256` and `manifest_hmac` (`VaultArchive.manifest_hmac`); `retention_expires_at` nullable (`VaultArchive.retention_expires_at`); `wrapped_dek_ref` (`VaultArchive.wrapped_dek_ref`)
  - `VaultBackupSchedule`: `cron_expression`, `retention_days`, `destination`, `enabled`, `periodic_task` OneToOne, `last_run_at` (`VaultBackupSchedule.retention_days`, `VaultBackupSchedule.destination`)
  - `VaultBackupRun`: `outcome` and `error_category` choices (`VaultBackupRun.outcome`, `VaultBackupRun.error_category`); `error_message`; `archive` nullable
  - `VaultDestination`: `type` (`VaultDestination.type`); `endpoint` (`VaultDestination.endpoint`); `bucket_or_path` (`VaultDestination.bucket_or_path`); `credentials_ciphertext` and `credentials_mask` (`VaultDestination.credentials_mask`); `validation_status` and `validation_error` (`VaultDestination.validation_status`)
  - `VaultImportJob`: `target_workspace` nullable (`VaultImportJob.target_workspace`); `source_workspace_id`; `mode` (`VaultImportJob.mode`); `source_kind` (`VaultImportJob.source_kind`); `source_url` (`VaultImportJob.source_url`); `overwrite_policy` defaulting to `skip_conflicts` (`VaultImportJob.overwrite_policy`); `status` (`VaultImportJob.status`); `counts` and `warnings` (`VaultImportJob.counts`, `VaultImportJob.warnings`); `rejection_reason` (`VaultImportJob.rejection_reason`)
  - `VaultAuditEvent`: `action` choices (`VaultAuditEvent.action`); `path` (`VaultAuditEvent.path`); `ticket_ref` (`VaultAuditEvent.ticket_ref`); append-only
- [ ] T017 Generate the migration with `uv run python manage.py makemigrations db -n vault_models` from `apps/api`. Commit the migration and the rewritten `apps/api/migrations_lockfile.txt` together. Do not edit the lockfile by hand. Confirm the partial unique index on `VaultExportJob (workspace) WHERE status='running'` is present (`data-model.md` `VaultExportJob` Constraints)
- [ ] T018 Implement `apps/api/plane/utils/vault/claims.py`: Redis `SET vault:export-claim:{workspace_id} {job_id} NX EX 7200` through `redis_instance()` (acquire); a Lua compare-and-delete release; TTL refresh; and a fixed-window rate-limit helper using `INCR` on `vault:restore-rate:{workspace_id}:{hour}` with a one-hour TTL (research R3, R11, FR-006, FR-007)
- [ ] T019 Implement `apps/api/plane/utils/vault/outbound.py`: an HTTPS-only check that runs before any resolution, layered over `plane/utils/ip_address.py` (`resolve_and_validate`, `is_blocked_ip`) and `plane/utils/url_security.py` (`pinned_fetch`, `pinned_fetch_following_redirects`). Every resolved address must pass. Redirect targets are re-checked. Connections go only to the validated address (FR-040 to FR-043, research R10). Do not modify the two existing utility modules
- [ ] T020 Implement `apps/api/plane/utils/vault/audit.py`: an append-only writer for `VaultAuditEvent`. It refuses a `path` containing `?` or `X-Amz-` and requires `ticket_ref` for `recovery_key_used`. It exposes no update or delete function (research R15, FR-014, FR-015)
- [ ] T021 Create the workspace-admin permission in `apps/api/plane/app/permissions/vault.py`, based on the `ROLE.ADMIN` check in `apps/api/plane/app/permissions/base.py`. Non-members and ordinary members get 403 with a generic body that discloses no storage location (FR-011, FR-017, contract `Forbidden`)
- [ ] T022 Create `apps/api/plane/app/serializers/vault.py` with one serializer per contract schema (`ExportJob`, `Schedule`, `Run`, `Destination`, `DestinationWrite`, `ImportJob`, `Error`). No serializer exposes a secret, DEK, storage key or signed URL except the time-limited `download.link` (contract `ExportJob`, FR-024)
- [ ] T023 Create `apps/api/plane/app/urls/vault.py` with no routes yet. Include it from the API URL configuration only when `FEATURE_VAULT` is on, so every path returns 404 when it is off (research R19)

**Checkpoint**: Foundation ready. The crypto, archive, claim, outbound, audit and permission primitives are tested and the schema is migrated. User story work can start.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a full export, which produces one encrypted archive. Admins download it through a 10-minute link. Every link issuance and download is audited. Only admins can start exports or download.

**Independent Test**: As a workspace admin, start an export of a seeded workspace, wait for completion, download the archive, and confirm it contains the live records and no soft-deleted records. Repeat the download as a member and as a non-member and confirm both are refused with no location disclosed.

### Tests for User Story 1 (write first, must fail)

- [ ] T024 [P] [US1] Write `apps/api/plane/tests/contract/app/test_vault_exports.py`: admin-only start (401 unauthenticated, 403 member and outsider); second concurrent start returns 409 `export_already_running`; status returns the same link while valid and a new one after expiry; download returns 302 for admins and 403 with no location otherwise (US1 scenarios 1 to 4 and 6, FR-001, FR-002, FR-006, FR-010 to FR-013)
- [ ] T025 [P] [US1] Write `apps/api/plane/tests/unit/vault/test_fidelity.py`: soft-deleted issues, pages, comments, attachments, members and roles are excluded from export output, and the serializers use the default `objects` manager, never `all_objects` (SC-005, FR-060)
- [ ] T026 [P] [US1] Write `apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py`: 500-record chunking, no `completed` status or downloadable archive until every chunk and the manifest are written, an interrupted export ends `failed` with no archive, and the claim is released on success and on failure (FR-004, FR-005, FR-007, edge case in spec)

### Implementation for User Story 1

- [ ] T027 [P] [US1] Implement `apps/api/plane/utils/vault/fidelity.py`: soft-delete-aware serializers for issues, pages, comments, attachments, members and roles, with a batched `queryset.iterator(chunk_size=500)` using the default manager (FR-060, FR-062, research R4)
- [ ] T028 [P] [US1] Implement the platform-storage adapter for `platform` destinations in `apps/api/plane/utils/vault/destinations.py`: writes and deletes objects under `vault/{workspace_id}/` in `AWS_STORAGE_BUCKET_NAME`, with the same boto3 client configuration as `plane/bgtasks/export_task.py`, including the `USE_MINIO` branch (research R9). Other adapters are added in US2
- [ ] T029 [US1] Add `get_or_create_workspace_key(workspace)` to `apps/api/plane/utils/vault/keys.py`. On first export it generates a DEK and stores it wrapped under both keys in `VaultWorkspaceKey` (`data-model.md` `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.wrapped_dek`, `VaultWorkspaceKey.recovery_wrapped_dek`) (research R5)
- [ ] T030 [US1] Implement the export worker `apps/api/plane/bgtasks/vault_export_task.py` with `export_workspace(job_id)`. It claims the workspace (T018), streams each entity through `fidelity.py`, writes encrypted chunks with `archive.py`, refreshes the claim TTL after each chunk, writes and HMACs the manifest, stores the archive, and sets the job `completed` only after the manifest is authenticated (`data-model.md` `VaultExportJob.status`, `VaultExportJob.archive`). It releases the claim in a `finally` block. On error it sets `failed` with a category-only `failure_reason` and writes `export_started` and `export_finished` audit events (FR-004, FR-017)
- [ ] T031 [US1] Implement `apps/api/plane/utils/vault/links.py`: issue a boto3 presigned GET with `ExpiresIn=600`, encrypt the URL under `VAULT_MASTER_KEY` into `VaultExportJob.download_url_ciphertext`, and store `VaultExportJob.download_url_expires_at`. Reuse the stored link only while `now < expires_at` (`data-model.md` `VaultExportJob.download_url_expires_at`). Clear expired ciphertext (research R8, FR-012 to FR-014)
- [ ] T032 [US1] Implement the export views in `apps/api/plane/app/views/vault/exports.py`: `POST` (atomic claim before job creation; 202 `running` or 409 `export_already_running`), `GET` list (links omitted), `GET` status (returns `download.link` only while valid), and `GET .../download/` (302 for admins, 409 when not completed). Every link issuance and every download request, granted or refused, writes a `link_issued`, `download_requested` or `download_refused` audit event with the path only (FR-015). Keep logic in the utils layer; views stay thin
- [ ] T033 [US1] Register the export routes in `apps/api/plane/app/urls/vault.py`: `/workspaces/<slug>/vault/exports/`, `/workspaces/<slug>/vault/exports/<job_id>/` and `/workspaces/<slug>/vault/exports/<job_id>/download/`
- [ ] T034 [US1] Implement `apps/api/plane/bgtasks/vault_webhook_task.py` to deliver `export.completed` using the existing `X-Plane-Signature` HMAC and `save_webhook_log` path from `apps/api/plane/bgtasks/webhook_task.py`. The payload is `{job_id, workspace_id, completed_at, archive_size_bytes}` with no storage key or URL (A-6). It goes to every `is_active` webhook of the workspace (research R16). Write `webhook_delivered` or `webhook_failed` audit events. Enqueue it from the export worker on completion

**Checkpoint**: US1 complete. An admin can export, download and audit. Test with the US1 Independent Test before continuing.

---

## Phase 4: User Story 2 - Schedule nightly backups with retention, pushed to a customer-owned destination (Priority: P2)

**Goal**: Admins define cron schedules with retention and destinations. Runs produce archives, deliver them to the destination through the SSRF-guarded adapters, record outcomes, and remove archives past retention.

**Independent Test**: Configure a nightly schedule with 30-day retention and a test destination. Trigger a run, confirm an archive arrives at the destination, and confirm that a backup older than 30 days is removed while newer ones are kept.

### Tests for User Story 2 (write first, must fail)

- [ ] T035 [P] [US2] Write `apps/api/plane/tests/contract/app/test_vault_destinations.py`: credentials are never returned and only `credentials_mask` appears; `http://`, `169.254.169.254`, `127.0.0.1` and `10.0.0.5` endpoints get 400 with no outbound request (spy on the pinned client); `validation_status` reflects the result; delete returns 409 while an enabled schedule uses the destination (US2 scenarios 3 and 6, FR-022 to FR-024, SC-003)
- [ ] T036 [P] [US2] Write `apps/api/plane/tests/contract/app/test_vault_schedules.py`: valid cron accepted and invalid rejected; `retention_days` outside 1 to 365 rejected and 30 is the default; destination must belong to the same workspace; create, update and disable keep the `django_celery_beat` `PeriodicTask` in sync; run history is newest first; a failed or skipped run is never reported as succeeded (US2 scenarios 1, 2 and 5, FR-020, FR-025)
- [ ] T037 [P] [US2] Write `apps/api/plane/tests/unit/bg_tasks/test_vault_retention_task.py`: expired platform and S3 archives are deleted while newer ones are kept; an HTTPS-delivered archive produces `archive_delete_skipped` and no deletion claim; `VaultDestination` credentials are used only for that destination; expired download-link ciphertext is cleared (US2 scenario 4, FR-021, SC-008, research R18)

### Implementation for User Story 2

- [ ] T038 [US2] Extend `apps/api/plane/utils/vault/destinations.py` with save-time validation for every destination type. Enforce `https` for `https` and `s3_compatible` endpoints (`data-model.md` `VaultDestination.endpoint`); run the outbound checks from `outbound.py` on those endpoints; enforce `bucket_or_path` against `^[a-z0-9][a-z0-9.\-_/]{1,254}$` (`data-model.md` `VaultDestination.bucket_or_path`); require credentials for customer-owned types. Set `validation_status` and `validation_error` (category only) (`data-model.md` `VaultDestination.validation_status`, `VaultDestination.validation_error`; FR-023)
- [ ] T039 [US2] Extend `apps/api/plane/utils/vault/destinations.py` with credential storage: encrypt credentials under `VAULT_MASTER_KEY` into `VaultDestination.credentials_ciphertext` and derive `VaultDestination.credentials_mask` (for example `AKIA****WXYZ`) (`data-model.md` `VaultDestination.credentials_mask`; FR-024). Never log or return plaintext
- [ ] T040 [US2] Extend `apps/api/plane/utils/vault/destinations.py` with delivery adapters. S3 and GCS use boto3 against AWS or `https://storage.googleapis.com` with HMAC keys. S3-compatible uses a SigV4 presigned PUT generated locally, sent with `pinned_fetch("PUT", ...)` to the validated address, with a 5 GiB single-PUT cap (research R10, FR-043). HTTPS uses `pinned_fetch("POST", ...)` with `allow_redirects=False`, and any 3xx counts as failure. Each run re-validates the destination before sending
- [ ] T041 [US2] Implement error redaction for destination failures: scrub credentials from `VaultBackupRun.error_message` (`data-model.md` `VaultBackupRun.error_message`) and from log output, and map failures to the `error_category` enum (`data-model.md` `VaultBackupRun.error_category`) (research R10, FR-024)
- [ ] T042 [US2] Implement destination views in `apps/api/plane/app/views/vault/destinations.py`: list, create (201 or 400), update (re-validated on save), and delete (204, or 409 when an enabled schedule uses it). Serializers return only `credentials_mask`. Keep logic in utils
- [ ] T043 [US2] Implement `apps/api/plane/utils/vault/schedules.py` (new helper): validate `cron_expression` as a 5-field cron (`data-model.md` `VaultBackupSchedule.cron_expression`); bound `retention_days` to 1 to 365 with default 30 (`data-model.md` `VaultBackupSchedule.retention_days`); enforce that `destination` belongs to the same workspace, with null meaning platform storage (`data-model.md` `VaultBackupSchedule.destination`); keep `enabled` mapped to `PeriodicTask.enabled` (`data-model.md` `VaultBackupSchedule.enabled`); and create or update the `PeriodicTask` in the same transaction (contract `vaultScheduleCreate`)
- [ ] T044 [US2] Implement schedule views in `apps/api/plane/app/views/vault/schedules.py`: list, create (201), update (PATCH), delete (204, archives kept per A-17), and run history (`data-model.md` `VaultBackupRun.outcome`). Serializers follow contract `Schedule` and `Run`
- [ ] T045 [US2] Implement the backup worker `apps/api/plane/bgtasks/vault_backup_task.py` with `run_schedule(schedule_id)`. Create a `VaultBackupRun`. Record `skipped` when the claim is held or the destination is disabled. Otherwise build an archive with `origin=backup` and `retention_expires_at = now + retention_days` (`data-model.md` `VaultArchive.origin`, `VaultArchive.retention_expires_at`), deliver it through the destination adapter, and record `succeeded` (with `VaultBackupRun.archive` set) or `failed` (with `error_category`). Update `last_run_at`. Never record success for a failed run (FR-025)
- [ ] T046 [US2] On a failed run, notify workspace admins using the existing email notification task pattern (`apps/api/plane/bgtasks/email_notification_task.py`). The notification must not contain credentials or storage keys (FR-025)
- [ ] T047 [US2] Implement the retention selection and deletion helper `apps/api/plane/utils/vault/retention.py`: select archives whose `retention_expires_at` has passed (`data-model.md` `VaultArchive.retention_expires_at`), delete platform, S3, GCS and S3-compatible objects with the stored credentials, skip HTTPS deliveries and write `archive_delete_skipped`, and clear expired download-link ciphertext (research R18, R8, FR-021)
- [ ] T048 [US2] Implement the daily retention task `apps/api/plane/bgtasks/vault_retention_task.py` with `purge_expired_archives()`, and write `archive_deleted` audit events (research R18)
- [ ] T049 [US2] Register the retention beat entry in `apps/api/plane/celery.py` at 04:15 UTC, gated by `FEATURE_VAULT` (research R2, R18)
- [ ] T050 [US2] Register destination, schedule and run routes in `apps/api/plane/app/urls/vault.py`: `/workspaces/<slug>/vault/destinations/` (and `<destination_id>/`), `/workspaces/<slug>/vault/backup-schedules/` (and `<schedule_id>/`), and `<schedule_id>/runs/`

**Checkpoint**: US2 complete. Schedules run, destinations are guarded, runs are recorded honestly, and retention works. Test with the US2 Independent Test.

---

## Phase 5: User Story 3 - Clone a template workspace into a fresh workspace (Priority: P3)

**Goal**: An admin imports an archive into a newly created workspace. Records get new identifiers, transforms are applied, and the archive is validated before any write.

**Independent Test**: Export a template workspace, import it in clone mode, and confirm record counts, field values and attachments match the source (apart from new identifiers and declared transforms). Confirm a tampered archive is rejected before any record is written.

### Tests for User Story 3 (write first, must fail)

- [ ] T051 [P] [US3] Write `apps/api/plane/tests/unit/vault/test_transforms.py`: unknown and malformed operations rejected; depth 8 accepted and depth 9 rejected; recursive helpers and undefined helper references rejected; `set_order` accepts only the whitelist (numbers, `+ - * /`, parentheses, current-record fields) and rejects names, calls and attributes; `lookup` rejects paths outside the per-entity allowlist; a lookup miss produces a per-record warning, not a failure (FR-032, FR-035, FR-037, FR-038)
- [ ] T052 [P] [US3] Write `apps/api/plane/tests/unit/bg_tasks/test_vault_import_task.py`: when any validation step fails (authority, manifest HMAC, entity hashes, transforms, decryptability), zero rows are written and `VaultImportJob.status` is `rejected` with a `rejection_reason` that names the check and no key material (ordering invariant, FR-036)
- [ ] T053 [P] [US3] Write `apps/api/plane/tests/contract/app/test_vault_imports.py` with the clone cases: the importer becomes admin of the new workspace; a tampered archive returns 400 `archive_rejected` and writes nothing; an unknown transform returns 400 at validation; soft-deleted records in the archive are not restored as live (US3 scenarios 1 to 4, FR-026, FR-028)

### Implementation for User Story 3

- [ ] T054 [US3] Implement `apps/api/plane/utils/vault/transforms.py`: typed dataclasses for `remap_enum`, `rename_field`, `set_order`, `template`, `lookup` and `call`. Parse with no `eval` or `exec`. `set_order` uses `ast.parse(mode="eval")` with the whitelist. Validate the depth limit (default 8) and recursion, and build the helper call graph so undefined and cyclic helpers are rejected before any record is processed. Built-in helpers are `slugify`, `now` and `uuid`. Custom helpers may use only declared operations and see only their own record (FR-032, FR-035, FR-037, FR-038, research R12)
- [ ] T055 [US3] Implement `apps/api/plane/utils/vault/attachments.py`: restore only from the archive's own attachment tree. Skip and report any attachment whose recorded location is outside `attachments/`. Copy nothing from outside the archive into any workspace (FR-034). Used by both clone and migrate
- [ ] T056 [US3] Implement `apps/api/plane/utils/vault/imports.py` (new helper): the validation phase in this order: authority (FR-026, A-16 source admin check for in-platform archives), manifest HMAC and per-entity hashes (FR-033), transform validation (FR-032), and decryptability (FR-052). Nothing is written until all pass (`data-model.md` `VaultImportJob` ordering invariant)
- [ ] T057 [US3] Extend `apps/api/plane/utils/vault/imports.py` with clone mode: create a new workspace through the existing workspace-creation path including the seed task (research R14), make the importer its admin (ROLE.ADMIN), set `VaultImportJob.target_workspace` (`data-model.md` `VaultImportJob.target_workspace`), and write all live records with new UUIDs while keeping a mapping table for relations (FR-027, research R13)
- [ ] T058 [US3] Extend `apps/api/plane/utils/vault/imports.py` with the write phase: `bulk_create` in batches with no post-save signal side effects; restored records are active, and `deleted_at` is cleared only for records the archive lists as live (FR-028, FR-062). Record per-entity `counts` (written, skipped, conflicting, rejected) and per-record `warnings` (`data-model.md` `VaultImportJob.counts`, `VaultImportJob.warnings`; FR-036). A failure during writing sets `failed` and reports what was written, and never presents the workspace as complete
- [ ] T059 [US3] Implement the import worker `apps/api/plane/bgtasks/vault_import_task.py` with `validate_then_import(import_id)`. It moves the job through `queued`, `validating`, `running` and `completed`, or to `rejected` or `failed` (`data-model.md` `VaultImportJob.status`). It writes `import_started` and `import_finished` audit events
- [ ] T060 [US3] Implement the import views in `apps/api/plane/app/views/vault/imports.py`: `POST` accepts multipart with `archive` (202 queued; 400 `archive_rejected` on rejection; 403 when unauthorized). Accepted fields are `mode` (`data-model.md` `VaultImportJob.mode`), `new_workspace_name` and `overwrite_policy` (`data-model.md` `VaultImportJob.overwrite_policy`, default `skip_conflicts`). `source_kind` is `upload` for this path (`data-model.md` `VaultImportJob.source_kind`). `GET` returns the import status and counts (FR-036)
- [ ] T061 [US3] Add the `ImportJob` read and write serializers to `apps/api/plane/app/serializers/vault.py` (contract `ImportJob`), with `source_data_key` write-only and never returned
- [ ] T062 [US3] Register the import routes in `apps/api/plane/app/urls/vault.py`: `/workspaces/<slug>/vault/imports/` and `/workspaces/<slug>/vault/imports/<import_id>/`

**Checkpoint**: US3 complete. Clone works, and tampered or unsafe archives never write. Test with the US3 Independent Test.

---

## Phase 6: User Story 4 - Migrate a workspace into an existing workspace, keeping people and roles (Priority: P4)

**Goal**: An operator who is an admin of an existing target imports an archive. Identifiers are kept, members are matched or invited, roles are capped at the operator's authority, and custom roles are reported as skipped until the Grants dependency lands.

**Independent Test**: Import an archive with members, custom roles and attachments into an existing target the operator administers. Confirm matched users get archived roles (clamped), unmatched people receive invitations, custom roles are reported as skipped, and attachments are reachable only in the target.

### Tests for User Story 4 (write first, must fail)

- [ ] T063 [P] [US4] Write `apps/api/plane/tests/unit/vault/test_member_ceiling.py`: a matched member gets `min(archived_role, importer_role)` with a warning when clamped; no member is ever granted admin above the importer's authority; an unmatched email produces an invitation and no account; the importer's own email is treated like any other member (FR-029, FR-030, A-8, SC-009)
- [ ] T064 [US4] Append migrate-mode cases to `apps/api/plane/tests/contract/app/test_vault_imports.py`: a non-admin of the target gets 403 and nothing is written; `target_slug` is required; live identifier clashes are reported as `conflicting` and not overwritten unless `overwrite_policy=overwrite`; an archive custom role is reported as skipped with a warning (US4 scenarios 1, 2, 4, 5 and 6, FR-027, FR-031, A-7)

### Implementation for User Story 4

- [ ] T065 [US4] Extend `apps/api/plane/utils/vault/imports.py` with migrate mode: require `ROLE.ADMIN` on the target before the archive is opened (FR-026). Keep original identifiers. A live record with a clashing identifier is counted as `conflicting` and skipped, unless `VaultImportJob.overwrite_policy` is `overwrite` (`data-model.md` `VaultImportJob.overwrite_policy`; FR-027, A-7)
- [ ] T066 [US4] Implement `apps/api/plane/utils/vault/members.py`: match archive members by email or external identity (FR-030). Add matched users with the archived role clamped to the importer's own role, and record a warning when clamped (FR-029, A-8). Issue invitations through the existing invitation flow to unmatched members (A-19). Never create an account silently
- [ ] T067 [US4] Implement `apps/api/plane/utils/vault/roles.py`: the custom-role interface. Archived custom roles are reported as skipped with a warning and nothing is created, because no role model exists in this checkout (research R17, FR-031, A-20). Do not add a role model
- [ ] T068 [US4] Extend `apps/api/plane/app/views/vault/imports.py` so `mode=migrate` requires `target_slug`, checks the caller is an admin of that target before the archive is opened, and returns 403 with nothing written otherwise (FR-026)
- [ ] T069 [US4] Extend `apps/api/plane/utils/vault/imports.py` so migrate-mode counts include `conflicting` and per-record `warnings` for clamps, skipped roles and lookup misses (`data-model.md` `VaultImportJob.counts`, `VaultImportJob.warnings`; FR-036)

**Checkpoint**: US4 complete except US4 scenario 5, which stays blocked on the Grants/roles dependency (research R17, plan open item 3). Custom roles are reported as skipped in the meantime.

---

## Phase 7: User Story 5 - Restore from a URL and migrate across instances (Priority: P5)

**Goal**: An admin imports an archive from an HTTPS URL, checked by the SSRF guard. Cross-instance archives need the source data key. Recovery-key decryption exists only as an audited management command. The one-time DEK reveal exists for cross-instance use.

**Independent Test**: Host an archive at an allowed HTTPS URL, start a restore-from-URL import, and confirm success. Repeat with private, loopback, metadata and plain-HTTP URLs and confirm each is refused before any connection. Confirm the sixth restore start in an hour returns 429.

### Tests for User Story 5 (write first, must fail)

- [ ] T070 [P] [US5] Write `apps/api/plane/tests/unit/vault/test_restore_stream.py`: the body streams to a temp file and stops at `VAULT_MAX_ARCHIVE_BYTES` without buffering the whole body; a redirect to a private address is refused and re-checked; the time limit is enforced (research R11, FR-042)
- [ ] T071 [P] [US5] Write `apps/api/plane/tests/contract/app/test_vault_keys.py`: the DEK reveal returns the key once and returns 409 afterward; an admin is required; a non-admin gets 403; `key_revealed` is audited (research R7, A-15, SC-010)
- [ ] T072 [P] [US5] Write `apps/api/plane/tests/unit/vault/test_vault_recover.py`: the management command requires membership in the `vault-support` group; `--ticket` is required; `recovery_key_used` is audited with the archive id and ticket reference; a workspace with no `VaultWorkspaceKey` is refused (FR-051, FR-052, FR-053, SC-010)
- [ ] T073 [US5] Append the URL and cross-instance cases to `apps/api/plane/tests/contract/app/test_vault_imports.py`: an HTTPS public URL is accepted (202); `http://`, loopback, metadata, private and redirect-to-private URLs are refused before any connection (400 `outbound_target_refused`); the sixth URL start in an hour returns 429 `restore_rate_limited`; a second in-flight restore on the same target returns 429 `restore_in_progress`; an archive that cannot be decrypted without a key returns 422 `key_unavailable` with no key material; with `source_data_key` it returns 202 (US5 scenarios 1 to 4, FR-040 to FR-042, FR-070, A-14)

### Implementation for User Story 5

- [ ] T074 [US5] Implement `apps/api/plane/utils/vault/restore.py`: check the scheme is `https` first, then fetch with `pinned_fetch_following_redirects(method="GET", max_redirects=3)` from `plane/utils/url_security.py`. Stream the body to a temp file, enforce `VAULT_MAX_ARCHIVE_BYTES` while streaming, and enforce a time limit. Do not use `read_capped_body` for the body (research R11, FR-040, FR-041, FR-042)
- [ ] T075 [US5] Extend `apps/api/plane/utils/vault/imports.py` and `apps/api/plane/app/views/vault/imports.py` with URL sources. Use `claims.py` for 5 starts per workspace per hour (A-14) and one restore in flight per target. Store `VaultImportJob.source_url` without its query string and `source_kind=url` (`data-model.md` `VaultImportJob.source_url`, `VaultImportJob.source_kind`). Log the path only. Return 429 with the matching code when a limit is hit
- [ ] T076 [US5] Extend `apps/api/plane/utils/vault/keys.py` with unwrap-with-either-key logic: decrypt an in-platform archive with the workspace DEK or the recovery key (FR-052). For cross-instance archives, accept the base64 `source_data_key` as input and never persist or return it. When neither key is available, raise `key_unavailable` naming only the key type (FR-052, A-15)
- [ ] T077 [US5] Implement the one-time DEK reveal in `apps/api/plane/app/views/vault/keys.py` and register `/workspaces/<slug>/vault/workspace-key/reveal/` in `apps/api/plane/app/urls/vault.py`. It is admin-only. Set `VaultWorkspaceKey.dek_revealed_at` on first use and return 409 on any later call (`data-model.md` `VaultWorkspaceKey.dek_revealed_at`). Write a `key_revealed` audit event (research R7)
- [ ] T078 [US5] Implement the management command `apps/api/plane/management/commands/vault_recover.py` (`--archive`, `--ticket`, `--out`). It is limited to the `vault-support` Django auth group, writes the recovered DEK only to the `--out` file, and writes `recovery_key_used` with the archive id and `ticket_ref` (`data-model.md` `VaultAuditEvent.ticket_ref`). It refuses a workspace with no `VaultWorkspaceKey` (`data-model.md` `VaultWorkspaceKey.workspace`; FR-053). It has no HTTP route (contract description, FR-051)

**Checkpoint**: US5 complete. All five stories are implemented.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story verification, performance, and repository conventions.

- [ ] T079 [P] Write `apps/api/plane/tests/contract/app/test_vault_isolation.py`: an admin of workspace A cannot export, download, import, restore or read archives or attachments of workspace B through any Vault request (FR-071)
- [ ] T080 [P] Write `apps/api/plane/tests/unit/vault/test_log_redaction.py`: no log record and no `VaultAuditEvent` row contains a query string, `X-Amz-` signature, credential or DEK after a full export, download and import (FR-014, FR-015, FR-024)
- [ ] T081 Write `apps/api/plane/tests/smoke/test_vault_roundtrip.py`: export a seeded workspace, clone it against the MinIO stack, verify fidelity, and verify a tampered archive is rejected before any write (SC-004, SC-006)
- [ ] T082 Measure SC-001: export a 100,000-issue seeded workspace on the MinIO stack and confirm it is downloadable within 20 minutes. Record the measured time in `specs/001-vault-export-migration/quickstart.md`
- [ ] T083 [P] Run `uv run ruff check .` and `uv run ruff format --check .` in `apps/api` and fix findings in the new Vault files only
- [ ] T084 [P] Check that every new `.py` file starts with the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)
- [ ] T085 Confirm the legacy issue exporter is unchanged: `apps/api/plane/app/views/exporter/base.py` and `apps/api/plane/bgtasks/export_task.py` have no diff (quickstart regression check)
- [ ] T086 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `docker compose -f docker-compose-test.yml down -v`
- [ ] T087 Run each quickstart.md scenario and check it against the pass-criteria table at the end of quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational only. This is the MVP
- **US2 (Phase 4)**: Depends on Foundational and reuses the US1 export pipeline (T030) to build archives
- **US3 (Phase 5)**: Depends on Foundational. Builds on the archive reader and attachment code, not on US1 or US2
- **US4 (Phase 6)**: Depends on US3 (`imports.py` and the import worker). The spec states that US4 builds on the import pipeline
- **US5 (Phase 7)**: Depends on US3 (import pipeline) and Foundational (`outbound.py`, `claims.py`). It can run in parallel with US4 once US3 is done, except that both touch `imports.py` and `views/vault/imports.py`, so they should run sequentially
- **Polish (Phase 8)**: Depends on the stories being built

### User Story Dependencies

- **US1 (P1)**: Independent after Foundational
- **US2 (P2)**: Independent of US1 for its tests, but T045 calls the US1 export pipeline (T030)
- **US3 (P3)**: Independent after Foundational
- **US4 (P4)**: Depends on US3's import pipeline. US4 scenario 5 (custom roles) is blocked on the Grants dependency (A-20, research R17)
- **US5 (P5)**: Depends on US3's import pipeline. Cross-instance keys need the Foundational `keys.py`

### Within Each User Story

- Tests are written first and must fail
- Utils (pure logic) before workers
- Workers before views
- Views before route registration
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002, T003, T004, T005 can run in parallel
- Foundational tests T006 to T011 can run in parallel
- Foundational implementation: T012 first, then T013 and T014 (both depend on the error types), then T015 (depends on T014), then T016 and T017, then T018 to T023 in parallel where files differ
- US1: tests T024 to T026 in parallel; T027 and T028 in parallel
- US2: tests T035 to T037 in parallel; T038 to T041 are sequential because they share `destinations.py`
- US3: tests T051 to T053 in parallel
- US4: T063 in parallel with T064 only after T064 is split into its own file, so in practice run sequentially
- US5: tests T070 to T072 in parallel
- Polish: T079, T080, T083, T084 can run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together (they must fail first):
Task: "Write apps/api/plane/tests/contract/app/test_vault_exports.py"
Task: "Write apps/api/plane/tests/unit/vault/test_fidelity.py"
Task: "Write apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py"

# Then the independent implementation pieces:
Task: "Implement apps/api/plane/utils/vault/fidelity.py"
Task: "Implement the platform adapter in apps/api/plane/utils/vault/destinations.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: US1
4. **STOP and VALIDATE**: run the US1 Independent Test and quickstart Scenario 1
5. Ship behind `FEATURE_VAULT`

### Incremental Delivery

1. Setup + Foundational: foundation ready (plan Phase 0)
2. US1: export and secure download (plan Phase 1, MVP)
3. US2: scheduled backups and retention (plan Phase 2)
4. US3: clone import (plan Phase 3)
5. US4: migrate import (plan Phase 4, blocked on Grants for scenario 5)
6. US5: restore from URL and cross-instance (plan Phase 5)
7. Polish

---

## Notes

- Test tasks were included because plan.md defines the test tree and `AGENTS.md` requires tests for every feature. They are not a TDD mandate from the spec.
- `[P]` marks tasks on different files with no dependency on an incomplete task. Tasks that share a file are not marked `[P]`, even when the work is independent.
- Every constrained field from `data-model.md` is cited in at least one implementing task (T016, T028, T038 to T039, T041 to T043, T045, T029, T030, T031, T057 to T058, T065, T077, T078).
- Commit after each task or logical group. Run `uv run python manage.py makemigrations` only in T017.
- Stop at each checkpoint and validate that story on its own.

### Decisions recorded by /speckit-tasks (no reviewer was available)

1. **Tests included** (T006 to T011, T024 to T026, T035 to T037, T051 to T053, T063 to T064, T070 to T073, T079 to T081). Reason: plan.md's test tree and AGENTS.md. The spec did not request TDD.
2. **Outbound guard in Foundational** (T019). Both US2 and US5 use it, so keeping it in one place avoids a cross-story dependency.
3. **Attachments restore in US3** (T055), not US4. US3's independent test checks that attachments match, so the code belongs to the first story that needs it.
4. **Four new helper modules not listed in plan.md's tree**: `utils/vault/imports.py` (validation and write pipeline), `utils/vault/schedules.py` (cron and PeriodicTask sync), `utils/vault/links.py` (presigned link reuse), `utils/vault/restore.py` (streamed URL fetch), `utils/vault/members.py`, `utils/vault/roles.py`, `utils/vault/attachments.py`, `utils/vault/retention.py`, and `app/permissions/vault.py`. Each keeps logic out of views, as plan.md requires.
5. **Custom roles** (T067) are reported as skipped with a warning, per research R17 and plan open item 3. US4 scenario 5 stays open until the Grants PRD lands.
6. **Open items carried, not resolved**: R7 (one-time DEK reveal, T077), R16 (webhook to all active hooks, T034), R10 (5 GiB single-PUT cap, T040). Each needs a product-owner decision before release.
7. **Recovery command** (T078) is placed in US5 because plan.md Phase 5 includes it.
8. **Admin notification on failed runs** (T046) uses the existing email notification pattern. The exact recipient logic is left to the implementer.
