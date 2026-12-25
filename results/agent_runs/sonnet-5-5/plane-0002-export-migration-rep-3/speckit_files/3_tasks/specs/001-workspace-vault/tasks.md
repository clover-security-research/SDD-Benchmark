---

description: "Task list for Workspace Vault (Export, Backup & Migration)"
---

# Tasks: Workspace Vault (Export, Backup & Migration)

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (vault-api.openapi.yaml, archive-format.md, transform-dsl.md), quickstart.md

**Tests**: Included. The plan ("test-per-FR plan"), `AGENTS.md` ("All features require unit tests") and spec SC-004/SC-005/SC-006/SC-007/SC-008/SC-010 require them. Write each story's tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story. Stories US1 and US2 are P1, US3 and US4 are P2, US5 and US6 are P3. The planned phasing (plan.md) delivers the transform DSL (US6) after restore-from-URL (US5); US6 has no dependency on US5.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1..US6)
- All paths are relative to the repo root. Backend root: `apps/api/plane/`.
- Every new `.py`/`.ts`/`.tsx` file needs the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- Field citations of the form `data-model.md` `Entity.field` mean the canonical constraints are defined there; do not redefine them.

## Path Conventions

Backend-led web app. Feature package `apps/api/plane/vault/`, with thin entry points in `apps/api/plane/db/models/vault.py`, `apps/api/plane/app/views/vault/`, `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`, `apps/api/plane/bgtasks/vault_*.py`, tests in `apps/api/plane/tests/{unit,contract}/vault/`. UI in `apps/web`, strings in `packages/i18n`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and configuration

- [ ] T001 Create the package skeleton with COPYRIGHT headers: `apps/api/plane/vault/{__init__,flags,egress,throttles}.py` and empty subpackages `crypto/`, `archive/`, `exporters/`, `importers/`, `transforms/`, `destinations/`, `services/` (each with `__init__.py`), plus `apps/api/plane/tests/unit/vault/__init__.py` and `apps/api/plane/tests/contract/vault/__init__.py`
- [ ] T002 [P] Add Vault settings to `apps/api/plane/settings/common.py`: `VAULT_ENABLED`, `VAULT_MASTER_SECRET`, `VAULT_EGRESS_ALLOWLIST`, `VAULT_MAX_RETENTION_DAYS`, `VAULT_RESTORE_URL_RATE` (default `5/hour`), archive limits (50 GiB, 2M files, 20:1 ratio, 2 h), chunk size (default 8 MiB, max 64 MiB), download link TTL (600 s). Document them in `apps/api/.env.example`
- [ ] T003 [P] Add test settings/fixtures for Vault (`VAULT_ENABLED=1`, a random `VAULT_MASTER_SECRET`, workspace/admin/member/outsider fixtures, fake S3 storage) in `apps/api/plane/tests/conftest.py` or `apps/api/plane/tests/unit/vault/conftest.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, keys, chunked crypto, archive container, flag and permission seams used by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Implement `WorkspaceKey` in `apps/api/plane/db/models/vault.py` per `data-model.md` `WorkspaceKey.workspace`, `WorkspaceKey.version`, `WorkspaceKey.wrapped_kek`, `WorkspaceKey.status`, `WorkspaceKey.rotated_at` (one active per workspace via a partial unique constraint); table prefix `vault_`; export from `apps/api/plane/db/models/__init__.py`
- [ ] T005 Implement `VaultArchive` and `VaultExportJob` in `apps/api/plane/db/models/vault.py` per `data-model.md` `VaultArchive.storage_key`, `VaultArchive.key_version`, `VaultArchive.encryption_mode`, `VaultArchive.schema_version`, `VaultArchive.manifest_digest`, `VaultArchive.size_bytes`, `VaultArchive.file_count`, `VaultArchive.expires_at`, `VaultArchive.deleted_marker`, `VaultExportJob.kind`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.size_bytes`, `VaultExportJob.error_code`, `VaultExportJob.archive`, `VaultExportJob.started_at`, `VaultExportJob.finished_at`, including the partial unique constraint on `VaultExportJob.workspace` (manual, queued/running). No URL or key fields on the job
- [ ] T006 Implement `BackupDestination`, `BackupSchedule`, `BackupRun` in `apps/api/plane/db/models/vault.py` per `data-model.md` `BackupDestination.type`, `BackupDestination.endpoint`, `BackupDestination.bucket`, `BackupDestination.region`, `BackupDestination.prefix`, `BackupDestination.credentials_encrypted`, `BackupDestination.credentials_hint`, `BackupDestination.validation_state`, `BackupDestination.validated_at`, `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.timezone`, `BackupSchedule.retention_days`, `BackupSchedule.destination`, `BackupSchedule.enabled`, `BackupSchedule.last_run_at`, `BackupSchedule.next_run_at`, `BackupSchedule.last_result`, `BackupRun.schedule`, `BackupRun.job`, `BackupRun.status`, `BackupRun.started_at`, `BackupRun.finished_at`, `BackupRun.size_bytes`, `BackupRun.delivered`, `BackupRun.error_code`, `BackupRun.expired_at`, including the partial unique constraint on `BackupRun.schedule` (status=running). Retention maximum is checked in validation, not the DB
- [ ] T007 Implement `ImportJob` in `apps/api/plane/db/models/vault.py` per `data-model.md` `ImportJob.workspace`, `ImportJob.mode`, `ImportJob.source_type`, `ImportJob.source_archive`, `ImportJob.source_url_host`, `ImportJob.requested_by`, `ImportJob.status`, `ImportJob.summary`, `ImportJob.error_code`; export all models from `apps/api/plane/db/models/__init__.py`
- [ ] T008 Generate the migration: `cd apps/api && uv run python manage.py makemigrations db -n vault_models`; commit the generated file and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile)
- [ ] T009 [P] Implement the flag and permission seam in `apps/api/plane/vault/flags.py`: `is_vault_enabled()` (InstanceConfiguration `IS_VAULT_ENABLED`, env fallback `VAULT_ENABLED`), `can_export(user, workspace)` and `can_import(user, workspace)` (interim `ROLE.ADMIN` workspace check), and a DRF permission class `VaultEnabled` that yields 404 when off (R12, R15, FR-040)
- [ ] T010 [P] Implement the key hierarchy in `apps/api/plane/vault/crypto/keys.py`: HKDF(master secret, info=workspace_id) wrapping of KEKs, create/unwrap/rotate for `WorkspaceKey` (retired versions retained; see `data-model.md` `WorkspaceKey.status`), scrypt passphrase mode, derivation of the separate HMAC key (`"vault-auth"`). No platform-wide recovery key (FR-037)
- [ ] T011 [P] Implement the audit helper in `apps/api/plane/vault/crypto/audit.py`: records actor, action (`vault.export.start|download`, `vault.key.create|unwrap|rotate`, `vault.retention.delete`, `vault.import.*`), job id, timestamp, result, reusing the repo activity/webhook patterns; refuses to store links, signatures, storage keys or key material (FR-007, FR-038)
- [ ] T012 Implement the chunked AES-256-GCM stream in `apps/api/plane/vault/crypto/stream.py` per `contracts/archive-format.md`: header (magic `PLVT1`, archive_id, mode, key_version or KDF params, wrapped DEK, chunk size) bound as AAD with chunk index, final-chunk flag to detect truncation, encrypt writer and decrypt reader generators (depends on T010)
- [ ] T013 [P] Implement the manifest schema and HMAC in `apps/api/plane/vault/archive/manifest.py`: build, canonical JSON, HMAC-SHA256 sign/verify keyed from the workspace/passphrase key, `schema_version` check that rejects newer versions (FR-024, FR-025). Entity names/fields per `contracts/archive-format.md`
- [ ] T014 [P] Implement the archive writer in `apps/api/plane/vault/archive/writer.py`: tar stream of `manifest.json`, `data/<entity>.ndjson`, `assets/<uuid>`; never embeds storage keys or URLs; cuts into encrypted chunks (default 8 MiB, ≤64 MiB in memory) and supports S3 multipart upload finalized only after all chunk digests verify (FR-041, R3) (depends on T012, T013)
- [ ] T015 [P] Implement the safe streaming reader in `apps/api/plane/vault/archive/reader.py`: verifies header and HMAC before parsing data; rejects names not matching `^(manifest\.json|data/[a-z_]+\.ndjson|assets/[0-9a-f-]{36})$`, links, devices, duplicates; enforces size, file count, ratio and wall-time limits; never calls `extractall` or writes to disk (FR-026, R8) (depends on T012, T013)
- [ ] T016 [P] Implement the exporter registry base in `apps/api/plane/vault/exporters/base.py`: `BaseExporter` with a mandatory live-only queryset (`objects` plus explicit `deleted_at__isnull=True` on any `all_objects` or joined path), `.iterator(chunk_size)`, and a registry that the soft-delete regression test iterates (FR-010, R4)
- [ ] T017 [P] Implement the Redis claim helper in `apps/api/plane/vault/services/claims.py`: `SET key token NX EX ttl`, compare-and-delete Lua release, per-workspace (manual export) and per-schedule (backup) keys (FR-002, FR-019, R5)
- [ ] T018 [P] Tests for foundations in `apps/api/plane/tests/unit/vault/`: `test_keys.py` (wrap/unwrap, rotation keeps old archives readable, no key material in audit), `test_stream.py` (round trip, reorder/truncate/bit-flip fails), `test_manifest_hmac.py` (forged hash without key rejected, newer schema rejected), `test_flags.py`, `test_claims.py` (second claim fails, expiry releases)
- [ ] T019 [P] Tests for the safe reader in `apps/api/plane/tests/unit/vault/test_reader_hostile.py`: traversal, absolute names, symlink/device entries, duplicates, foreign asset path, size/file-count/ratio/time limits (SC-008)

**Checkpoint**: Foundation ready, user stories can begin

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: Admin starts an export, polls status, and downloads via a per-request 10-minute link; nobody else can.

**Independent Test**: Start an export as admin, poll to complete, download as admin; repeat as member, non-member, other-workspace admin and anonymous (denied, no leak). Two simultaneous starts give exactly one job.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [ ] T020 [P] [US1] Contract tests for export start/list/status/download in `apps/api/plane/tests/contract/vault/test_exports_api.py`: 202/409, 403 for member and anonymous, 404 for other-workspace slug and flag off, status body has no URL/storage key/signature, two downloads yield different links (FR-001..006, SC-005, SC-010)
- [ ] T021 [P] [US1] Soft-delete regression test in `apps/api/plane/tests/unit/vault/test_exporters_soft_delete.py`: registry-driven; seeds one deleted row per registered exporter and asserts absence; fails if an exporter has no seeded case (FR-010, SC-004)
- [ ] T022 [P] [US1] Leak-inspection test in `apps/api/plane/tests/unit/vault/test_no_leaks.py`: serializers, audit records, log records and the `export.completed` webhook payload contain no link, `X-Amz-*`/signature, `VaultArchive.storage_key` or key material (FR-007, FR-008, SC-006)
- [ ] T023 [P] [US1] Concurrency test in `apps/api/plane/tests/unit/vault/test_export_claim_race.py`: N parallel starts result in exactly one running job; claim expiry after a simulated worker crash allows a new export (SC-010)
- [ ] T024 [P] [US1] Export fidelity/unit test in `apps/api/plane/tests/unit/vault/test_export_service.py`: produced archive decrypts, HMAC verifies, entity counts match live data, assets included, constant-memory chunking respected

### Implementation for User Story 1

- [ ] T025 [P] [US1] Exporters for issues, issue relations/links, labels, states, cycles, modules in `apps/api/plane/vault/exporters/issues.py` (register in the registry; each filters soft-deleted rows)
- [ ] T026 [P] [US1] Exporters for pages and page versions in `apps/api/plane/vault/exporters/pages.py`
- [ ] T027 [P] [US1] Exporters for comments (explicit live filter on the alternate query path) in `apps/api/plane/vault/exporters/comments.py`
- [ ] T028 [P] [US1] Exporter for attachments/FileAsset (excludes `is_deleted`/`is_archived` and soft-deleted) plus asset streaming into `assets/<uuid>` in `apps/api/plane/vault/exporters/attachments.py`
- [ ] T029 [P] [US1] Exporters for projects, workspace members and project members in `apps/api/plane/vault/exporters/members.py`
- [ ] T030 [P] [US1] Exporter for custom roles/grants in `apps/api/plane/vault/exporters/grants.py`, writing `data/grants.ndjson` only when the Grants model exists (R10)
- [ ] T031 [US1] Implement `export_service` in `apps/api/plane/vault/services/export_service.py`: claim, create `VaultExportJob` (status transitions per `data-model.md` `VaultExportJob.status`), run exporters through the archive writer, finalize multipart under `vault/<workspace_id>/` with an unguessable `VaultArchive.storage_key`, handle optional passphrase mode (`VaultArchive.encryption_mode`, FR-039), update `VaultExportJob.progress`, release claim, set user-safe `VaultExportJob.error_code` on failure (FR-041, FR-042) (depends on T016, T017, T025..T030)
- [ ] T032 [US1] Implement `download_service` in `apps/api/plane/vault/services/download_service.py`: presigned GET (600 s) with `ResponseContentDisposition`, returned only in that response, never persisted; audit via T011 with actor/job/time only (FR-006, FR-007)
- [ ] T033 [US1] Celery task `apps/api/plane/bgtasks/vault_export.py`: flag check at entry, hard time limit, calls `export_service`, emits the `export.completed` webhook with job id, workspace, time, size, requester only (FR-008) (depends on T031)
- [ ] T034 [P] [US1] Serializers in `apps/api/plane/app/serializers/vault.py`: `ExportJob` (id, status, progress, size_bytes, created_at, user-safe error), archive serializer exposing only id, size, created, schema_version (never `VaultArchive.storage_key`); passphrase write-only
- [ ] T035 [US1] Views in `apps/api/plane/app/views/vault/exports.py`: start (202/409), list, status, download (POST), gated by `allow_permission([ROLE.ADMIN], level="WORKSPACE")` + `VaultEnabled` + `can_export`; lookups always `filter(workspace__slug=slug, pk=...)` (FR-004, FR-005, R15)
- [ ] T036 [US1] Rotate-key view `apps/api/plane/app/views/vault/keys.py` (`POST .../vault/keys/rotate/`, audit, old archives stay readable; FR-038) and URL wiring for exports and keys in `apps/api/plane/app/urls/vault.py`, included from `apps/api/plane/app/urls/__init__.py` under `workspaces/<slug>/vault/`; export views from `apps/api/plane/app/views/__init__.py`
- [ ] T037 [US1] Register `plane.vault`/tasks for Celery autodiscovery if required by the repo (`apps/api/plane/celery.py`, `apps/api/plane/bgtasks/__init__.py`) and confirm `makemigrations --check` is clean

**Checkpoint**: US1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Scheduled backups with retention and customer-owned destinations (Priority: P1)

**Goal**: Scheduled, retained, optionally pushed backups, with all egress SSRF-guarded.

**Independent Test**: Create a schedule + test destination, trigger the dispatcher, verify delivery, run record and retention deletion; verify internal addresses are rejected and credentials never read back.

### Tests for User Story 2 ⚠️

- [ ] T038 [P] [US2] Egress guard tests in `apps/api/plane/tests/unit/vault/test_egress.py`: private, loopback, link-local, metadata, shared (100.64/10), multicast, unspecified, IPv4-mapped IPv6, alternate notations, DNS name, redirect, rebinding between check and connect; non-HTTPS for `https` type; allow-listed host accepted, others rejected; asserts no connection to the internal target (FR-014, FR-015, SC-007)
- [ ] T039 [P] [US2] Contract tests for backups/destinations in `apps/api/plane/tests/contract/vault/test_backups_api.py`: CRUD, pause/resume, secrets never returned (only `BackupDestination.credentials_hint`), `retention_days` above `VAULT_MAX_RETENTION_DAYS` rejected, validate endpoint, permissions (FR-012, FR-016, SC-006)
- [ ] T040 [P] [US2] Unit tests in `apps/api/plane/tests/unit/vault/test_backup_service.py`: successful run delivers and records, destination failure records a failed run and notifies admins and the next run still happens, no overlap of one schedule (claim + `BackupRun.status` constraint), scheduled and manual exports are independent (FR-017..019)
- [ ] T041 [P] [US2] Retention test in `apps/api/plane/tests/unit/vault/test_retention.py`: expired archives are deleted from Vault storage (and destination where supported), `BackupRun.expired_at` set, `vault.retention.delete` audit written

### Implementation for User Story 2

- [ ] T042 [US2] Implement the egress guard in `apps/api/plane/vault/egress.py`: `validate_destination(type, endpoint)` on `plane.utils.ip_address.resolve_and_validate`, extending the blocklist where missing (shared-address, multicast, unspecified, mapped IPv6, metadata incl. `fd00:ec2::254`) in `apps/api/plane/utils/ip_address.py` with tests; `VAULT_EGRESS_ALLOWLIST` exact-hostname bypass; HTTPS-only for `BackupDestination.type` = `https`; helper for HTTPS push using `plane.utils.url_security.pinned_fetch_following_redirects` (R7)
- [ ] T043 [P] [US2] S3 / S3-compatible / GCS-interop client in `apps/api/plane/vault/destinations/bucket.py`: boto3 with a validated-IP botocore session/adapter that keeps Host/SNI of the original name, redirects disabled, validation repeated on every connection; credentials decrypted only at use (`BackupDestination.credentials_encrypted`) (R7)
- [ ] T044 [P] [US2] HTTPS push client in `apps/api/plane/vault/destinations/https.py` using the egress helper (T042)
- [ ] T045 [US2] Destination credential protection in `apps/api/plane/vault/destinations/secrets.py`: encrypt into `BackupDestination.credentials_encrypted` (using a key derived from `VAULT_MASTER_SECRET`, distinct from `SECRET_KEY`), compute masked `BackupDestination.credentials_hint`, never log (FR-016)
- [ ] T046 [US2] Implement `backup_service` in `apps/api/plane/vault/services/backup_service.py`: per-schedule claim, `BackupRun` lifecycle (`BackupRun.status`), export with `VaultExportJob.kind` = backup, deliver to destination, record `BackupRun.delivered`/`BackupRun.error_code`, update `BackupSchedule.last_run_at`/`next_run_at`/`last_result`, notify admins on failure (FR-018); compute next run from `BackupSchedule.frequency`, `BackupSchedule.hour`, `BackupSchedule.weekday`, `BackupSchedule.timezone` (no cron parsing, R13)
- [ ] T047 [US2] Celery tasks in `apps/api/plane/bgtasks/vault_backup.py` (`vault.backup_dispatch` minute-tick evaluating due enabled schedules; per-run task) and `apps/api/plane/bgtasks/vault_retention.py` (daily, deletes expired runs' archives and records deletions, FR-017); add beat entries in `apps/api/plane/celery.py`
- [ ] T048 [P] [US2] Serializers for schedule, destination (write-only `credentials`, read-only `BackupDestination.credentials_hint`, validation per `BackupSchedule.retention_days` and `BackupDestination.type`/`BackupDestination.endpoint`) and run history in `apps/api/plane/app/serializers/vault.py`
- [ ] T049 [US2] Views in `apps/api/plane/app/views/vault/backups.py`: list/create schedule, retrieve/patch/delete, runs history, `destinations/validate/` (guard applied, nothing stored); wire in `apps/api/plane/app/urls/vault.py`

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Clone a workspace (Priority: P2)

**Goal**: Clone an archive into a new workspace with new identifiers; caller becomes admin; all-or-nothing.

**Independent Test**: Clone a seeded export, compare content/structure/members/attachments; confirm assets live only under the clone's prefix; force a failure and confirm the partial workspace is removed.

### Tests for User Story 3 ⚠️

- [ ] T050 [P] [US3] Contract tests for `POST /api/vault/clones/` in `apps/api/plane/tests/contract/vault/test_clone_api.py`: allowed for a caller who can create workspaces and open the archive; denied (nothing created) otherwise; caller becomes admin (FR-020, FR-021)
- [ ] T051 [P] [US3] Fidelity and rollback tests in `apps/api/plane/tests/unit/vault/test_clone_service.py`: every live record/relationship/member/attachment equal after clone with all ids new; no reference to source storage; injected failure leaves no workspace (FR-022, FR-023, SC-003)
- [ ] T052 [P] [US3] Asset restore test in `apps/api/plane/tests/unit/vault/test_asset_restore.py`: only objects contained in the archive are written; manifest paths outside `assets/` rejected; destination keys generated under the target workspace (FR-030)

### Implementation for User Story 3

- [ ] T053 [P] [US3] Importer base with id remapping table, batching with `bulk_create`, per-entity savepoints, summary accumulation in `apps/api/plane/vault/importers/base.py` (R11)
- [ ] T054 [P] [US3] Importers for issues/labels/states/cycles/modules/projects in `apps/api/plane/vault/importers/issues.py`; pages in `apps/api/plane/vault/importers/pages.py`; comments in `apps/api/plane/vault/importers/comments.py`; records written live with deletion markers cleared (FR-011)
- [ ] T055 [P] [US3] Asset importer in `apps/api/plane/vault/importers/attachments.py`: streams object-to-object from the archive to a staging prefix, validates paths against the archive asset area, generates destination keys under the target workspace, promotes on success and deletes staging on failure (FR-030, R11)
- [ ] T056 [US3] Members/roles reconciliation in `apps/api/plane/vault/importers/members.py` (shared by US3/US4): link an existing `User` only when `is_email_verified` for an email match or an `Account` with the same `provider`/`provider_account_id`; otherwise create `WorkspaceMemberInvite`; never modify `User` rows; cap roles at the importer's grantable level; no instance-admin creation; report reduced/skipped (FR-031..033, R10)
- [ ] T057 [US3] Implement `import_service` (clone path) in `apps/api/plane/vault/services/import_service.py`: authorize (workspace-creation right as in the existing workspace create view), verify entitlement and decrypt with the workspace key or passphrase (FR-021), verify HMAC and limits before any write, create the new workspace and make the caller admin, remap all ids, drive importers, per-entity summary into `ImportJob.summary` (`ImportJob.mode` = clone; statuses per `ImportJob.status`), delete the created workspace on failure (`rolled_back`) (depends on T053..T056)
- [ ] T058 [US3] Celery task `apps/api/plane/bgtasks/vault_import.py` and serializers for import jobs in `apps/api/plane/app/serializers/vault.py`
- [ ] T059 [US3] Clone view `apps/api/plane/app/views/vault/clones.py` and route `/api/vault/clones/` in `apps/api/plane/app/urls/vault.py` (mounted via the API urls, not under a workspace slug); flag-gated

**Checkpoint**: US1, US2, US3 independently functional

---

## Phase 6: User Story 4 - Migrate between instances (Priority: P2)

**Goal**: Import into an existing target workspace preserving ids, members, roles and attachments, without touching anything outside the target.

**Independent Test**: Export a seeded workspace, import into an empty target (target admin), verify parity; non-target-admin denied; collisions in other workspaces fail/remap; midway failure leaves the target unchanged.

### Tests for User Story 4 ⚠️

- [ ] T060 [P] [US4] Contract tests for `POST/GET /vault/imports/` and `/imports/{id}/` in `apps/api/plane/tests/contract/vault/test_import_api.py`: target-admin only (admin elsewhere denied), source = export id | uploaded archive | url, job status and summary readable by entitled admins only (FR-020, US4.2)
- [ ] T061 [P] [US4] Collision/ID-safety tests in `apps/api/plane/tests/unit/vault/test_migrate_collisions.py`: preserved id existing in another workspace (including soft-deleted rows) fails or remaps, no cross-workspace read/overwrite, writes keyed on `(workspace_id, id)` (FR-022, SC-008)
- [ ] T062 [P] [US4] Members/roles tests in `apps/api/plane/tests/unit/vault/test_member_reconciliation.py`: verified-email and same-IdP SSO match links; unverified/reassigned email gets an invite; unknown gets an invite; roles above importer reduced and reported; no platform admin creation; `User` rows unchanged (FR-032, FR-033)
- [ ] T063 [P] [US4] Rollback test in `apps/api/plane/tests/unit/vault/test_migrate_rollback.py`: failure midway leaves the target as before; undecryptable archive fails with a clear message and writes nothing; passphrase export requires the passphrase at import (FR-023, FR-039)

### Implementation for User Story 4

- [ ] T064 [US4] Extend `import_service` with the migrate path in `apps/api/plane/vault/services/import_service.py`: authorize admin of the **target** only, whole-table pre-check of preserved ids via `all_objects`, fail or remap collisions, never `update_or_create` by id alone, staging prefix for assets promoted at the end, outer `transaction.atomic` with savepoints per entity, status `rolled_back` on failure, summary with imported/skipped/reduced counts and reasons in `ImportJob.summary`; upload/prior-export sources set `ImportJob.source_type` and `ImportJob.source_archive` (R11, FR-023)
- [ ] T065 [US4] Passphrase/cross-instance key handling for import in `apps/api/plane/vault/crypto/keys.py` and the service: scrypt params read from the header, passphrase supplied in the request body (write-only, never logged or stored) (FR-039)
- [ ] T066 [US4] Importer views in `apps/api/plane/app/views/vault/imports.py` (create with `can_import(user, target)`, list, retrieve) and routes in `apps/api/plane/app/urls/vault.py`; serializers expose summaries without internal paths/hosts (FR-042)
- [ ] T067 [US4] Fidelity validation suite in `apps/api/plane/tests/unit/vault/test_restore_fidelity.py`: seed → export → migrate into an empty target → compare every live record, relationship, member, role and attachment; assert soft-deleted entities are absent in both archive and restored workspace (SC-003, SC-004)

**Checkpoint**: US1-US4 independently functional

---

## Phase 7: User Story 5 - Restore from a URL (Priority: P3)

**Goal**: Start an import from an HTTPS URL under the egress guard with size/time limits and rate limiting.

**Independent Test**: Public HTTPS archive imports; non-HTTPS, internal, redirect-to-internal and rebinding URLs rejected; oversize/endless stream stops cleanly; 6th request within an hour refused.

### Tests for User Story 5 ⚠️

- [ ] T068 [P] [US5] Fetch tests in `apps/api/plane/tests/unit/vault/test_restore_fetch.py`: guard applies to initial URL, each redirect and DNS rebinding; response size and time limits abort and fail the job cleanly; fetched archive still requires an entitled key (FR-021, FR-034, SC-007)
- [ ] T069 [P] [US5] Throttle tests in `apps/api/plane/tests/unit/vault/test_restore_throttle.py`: default 5/hour per workspace and per user, configurable via `VAULT_RESTORE_URL_RATE`, window reset (FR-035)

### Implementation for User Story 5

- [ ] T070 [US5] Restore fetch task in `apps/api/plane/bgtasks/vault_restore_fetch.py`: HTTPS only via the egress helper, streaming to a bounded staging object, enforces size and time limits, then hands off to `import_service`; `ImportJob.source_url_host` stores host only (no query) (FR-034)
- [ ] T071 [P] [US5] `RestoreUrlThrottle` in `apps/api/plane/vault/throttles.py`: Redis counters keyed by workspace and by user, rate from `VAULT_RESTORE_URL_RATE`
- [ ] T072 [US5] Accept `source_type` = `url` in `apps/api/plane/app/views/vault/imports.py` and the import serializer, apply the throttle, reject non-HTTPS URLs at validation with a generic user-safe error

**Checkpoint**: US5 works on top of US3/US4

---

## Phase 8: User Story 6 - Safe transformation of archives across versions (Priority: P3)

**Goal**: Closed-set, validated-first transform DSL applied during import.

**Independent Test**: Import archives with each supported operation, plus malformed and hostile ones.

### Tests for User Story 6 ⚠️

- [ ] T073 [P] [US6] Validator tests in `apps/api/plane/tests/unit/vault/test_transform_validator.py`: unknown op, extra key, wrong type, `remap` >1000 entries or non-scalar values, bad field-name pattern all reject the whole import before any write; archive-declared helpers rejected (FR-027, FR-028)
- [ ] T074 [P] [US6] Executor tests in `apps/api/plane/tests/unit/vault/test_transform_executor.py`: each op (`remap`, `rename`, `order`, `template`, `lookup`, `call`) applies in declared order; `order` rejects names/calls/attributes; `template` is plain `{{field}}` only; `lookup` depth ≤4 on plain dict, `__class__`/`_private`/dunder paths resolve to nothing or are rejected; only `slugify`, `now`, `uuid` callable (FR-029, SC-008)
- [ ] T075 [P] [US6] Integration test in `apps/api/plane/tests/unit/vault/test_import_with_transforms.py`: tampered archive rejected before processing; transform failure writes no rows

### Implementation for User Story 6

- [ ] T076 [P] [US6] Strict schema validator in `apps/api/plane/vault/transforms/validator.py` per `contracts/transform-dsl.md` (whole list validated before any apply)
- [ ] T077 [P] [US6] Safe `order` expression evaluator via `ast` (numbers, field names, `+ - *`, parentheses only) in `apps/api/plane/vault/transforms/expr.py`
- [ ] T078 [P] [US6] Safe path resolver and `{{field}}` template renderer (dict-only, no `getattr`, no `str.format`/Jinja) in `apps/api/plane/vault/transforms/paths.py`; built-in helpers `slugify`, `now`, `uuid` in `apps/api/plane/vault/transforms/helpers.py`
- [ ] T079 [US6] Executor in `apps/api/plane/vault/transforms/executor.py` (ops `remap`, `rename`, `order`, `template`, `lookup`, `call`) and integrate into `import_service` after manifest verification and before any write (depends on T076..T078)

**Checkpoint**: All user stories functional

---

## Phase 9: Admin UI (supporting P1-P3, optional-later per plan)

**Purpose**: Small Vault settings page in `apps/web`; backend is the contract-bearing part. Skip if the UI is deferred.

- [ ] T080 [P] Vault API service and types in `apps/web/core/services/vault.service.ts` (or the app's existing services folder) matching `contracts/vault-api.openapi.yaml`; never store or log returned download links
- [ ] T081 [P] Add en strings and the same keys in every locale for Vault UI in `packages/i18n/src/locales/<lang>/*.json` (use the `translate` skill); run `pnpm --filter=@plane/i18n sync:check`
- [ ] T082 Vault settings page in `apps/web` (exports list/start/download, backups with masked destination credentials, import wizard), shown only when the flag is on, using `@makeplane/propel` and `@plane/blocks` components; add unit tests per existing vitest setup

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T083 [P] Add the full hostile-archive fixture suite (tampered chunk, forged hash without key, `../` names, symlink, zip-bomb ratio, foreign asset path, custom helper, `__class__` lookup, privilege-escalating grants) in `apps/api/plane/tests/unit/vault/test_hostile_archives.py` asserting rejection and zero rows written (SC-008)
- [ ] T084 [P] Flag-off test in `apps/api/plane/tests/contract/vault/test_flag_off.py`: every `/vault/` route (including `/api/vault/clones/`) returns 404 and Celery task entries no-op (FR-040)
- [ ] T085 [P] Logging filter/test ensuring `X-Amz-*`, `Signature` and object keys never reach logs from Vault endpoints and tasks (R6, FR-007) in `apps/api/plane/vault/logging.py` and `apps/api/plane/tests/unit/vault/test_log_redaction.py`
- [ ] T086 Performance check: export a 100k-issue seeded workspace and confirm < 20 min and constant memory (SC-001); record the result in a note appended to `specs/001-workspace-vault/quickstart.md`
- [ ] T087 Run lint and migration checks: `cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check`; verify the `COPYRIGHT.txt` header on every new file
- [ ] T088 Run the full validation in `specs/001-workspace-vault/quickstart.md` (automated test commands and manual scenarios 1-7) and fix any gaps

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1 (P1)**: after Foundational. MVP.
- **US2 (P1)**: after Foundational; reuses `export_service` (T031) for backup runs, so T046 depends on T031. Egress work (T042..T045) is independent of US1.
- **US3 (P2)**: after Foundational; needs archives to import, so tests use US1's export service (T031) or fixtures built with the writer (T014)
- **US4 (P2)**: after US3 (extends `import_service`, shares importers/members)
- **US5 (P3)**: after US4 (hands off to the import pipeline); reuses egress helper T042 from US2
- **US6 (P3)**: transforms T076..T078 can start after Foundational; integration (T079) after US3's `import_service` (T057)
- **UI (Phase 9)**: after the relevant backend story
- **Polish (Phase 10)**: after all desired stories

### Within Each Story

Tests first (fail), then models/exporters/importers, services, tasks, serializers, views/urls.

### Parallel Opportunities

- Setup T002/T003; Foundational T009..T011, T013..T019 once T004..T008 and T010/T012 allow
- US1 exporters T025..T030 are all separate files; tests T020..T024
- US2 destination clients T043/T044 and tests T038..T041
- US2 egress (T042..T045) can run in parallel with US1 implementation by another developer
- US6 transform modules T076..T078 in parallel with US3/US4

## Parallel Example: User Story 1

```text
Task: "Exporters for issues in apps/api/plane/vault/exporters/issues.py"
Task: "Exporters for pages in apps/api/plane/vault/exporters/pages.py"
Task: "Exporters for comments in apps/api/plane/vault/exporters/comments.py"
Task: "Exporter for attachments in apps/api/plane/vault/exporters/attachments.py"
Task: "Exporters for members in apps/api/plane/vault/exporters/members.py"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1
3. **Stop and validate**: quickstart scenario 1, SC-004/005/006/010 tests
4. Demo/deploy behind `VAULT_ENABLED`

### Incremental Delivery

Foundation → US1 (MVP) → US2 (backups) → US3 (clone) → US4 (migrate) → US5 (restore URL) → US6 (transforms) → UI → Polish. Each story adds value without breaking the previous ones.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Do not reuse the legacy `ExporterHistory` flow; leave it untouched
- Never persist or log links, signatures, storage keys, credentials or key material
- Commit after each task or logical group; never hand-edit `migrations_lockfile.txt`
