---

description: "Task list for Workspace Vault — Export, Backup & Migration"
---

# Tasks: Workspace Vault — Export, Backup & Migration

**Input**: Design documents from `/specs/001-workspace-vault-export/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, archive-format.md, transform-directives.md), quickstart.md

**Tests**: Included. `AGENTS.md` requires unit tests for all features, plan.md mandates test-first per requirement, and FR-004 requires a soft-delete test per entity type. Write each story's tests first and confirm they FAIL before implementing.

**Organization**: Tasks are grouped by user story. The plan's delivery phases A–F (FR-032) map onto them: A = Phases 1–2, B = US1, C = US2, D/E = US3–US5 (+US7 compliance), F = US6.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US7)
- All paths are relative to the repository root. Backend root is `apps/api/plane/` (abbreviated below as `plane/` = `apps/api/plane/`).
- Every new `.py` file MUST start with the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`).
- Constrained-field citations (`data-model.md` `Entity.field`) point at the canonical constraint; do not restate it.

## Path Conventions

Single Django backend package `apps/api/plane/vault/` (see plan.md "Source Code"), thin views in `apps/api/plane/app/views/vault/`, Celery tasks in `apps/api/plane/bgtasks/vault_tasks.py`, tests in `apps/api/plane/tests/unit/vault/` and `apps/api/plane/tests/contract/app/test_vault_*.py`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, settings and dependencies

- [ ] T001 Create the package skeleton `apps/api/plane/vault/` with `__init__.py` and empty subpackages `crypto/`, `archive/`, `export/`, `destinations/`, `imports/`, `transforms/` (each with `__init__.py`), plus `apps/api/plane/app/views/vault/__init__.py`, and test dirs `apps/api/plane/tests/unit/vault/__init__.py`; all with the COPYRIGHT header
- [ ] T002 Add `google-cloud-storage` with `cd apps/api && uv add google-cloud-storage==<latest>` (updates `apps/api/pyproject.toml` and `apps/api/uv.lock`); check whether `croniter` is already available transitively, and if not, reuse `celery.schedules.crontab` (no new dep)
- [ ] T003 [P] Add env-driven `VAULT_*` settings to `apps/api/plane/settings/common.py`: `VAULT_ENABLED`, `VAULT_KEK`, `VAULT_SIGNING_PRIVATE_KEY`, `VAULT_TRUSTED_SIGNING_KEYS`, `VAULT_ALLOWED_INTERNAL_HOSTS`, `VAULT_ARCHIVE_HELPERS`, `VAULT_MAX_ARCHIVE_BYTES`, `VAULT_MAX_ENTRIES`, `VAULT_MAX_ENTRY_BYTES`, `VAULT_MAX_EXPANSION_RATIO`, `VAULT_FETCH_TIMEOUT`, and a dedicated Celery `vault` queue route; document each in `apps/api/.env.example`
- [ ] T004 [P] Implement the single feature-flag check in `apps/api/plane/vault/flags.py` (FR-032, research D1) as a reusable DRF permission/mixin returning 404 when `VAULT_ENABLED` is off

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, crypto, signing, archive container, export engine core, audit, guard. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundation (write first, must fail)

- [ ] T005 [P] Unit tests for AES-GCM frame stream (round-trip, reorder/truncation/tamper detection via AAD, 4 MiB frames) in `apps/api/plane/tests/unit/vault/test_crypto_stream.py`
- [ ] T006 [P] Unit tests for Ed25519 signing/verification (canonical manifest, untrusted key rejected, modified manifest rejected, unsigned rejected) in `apps/api/plane/tests/unit/vault/test_signing.py`
- [ ] T007 [P] Unit tests for key providers and per-workspace DEKs (distinct DEK per workspace, `LocalKeyProvider` wrap/unwrap, rotation keeps old versions, missing key → `key_unavailable`) in `apps/api/plane/tests/unit/vault/test_keys.py`
- [ ] T008 [P] Unit tests for archive writer/reader and limits (name regex, `..`, absolute, links/special entries, max bytes/entries/per-entry/expansion ratio) in `apps/api/plane/tests/unit/vault/test_archive.py`
- [ ] T009 [P] Unit tests for audit scrubbing (keys named url/link/token/secret/key/credential stripped) in `apps/api/plane/tests/unit/vault/test_audit.py`
- [ ] T010 [P] Unit tests for the outbound guard (non-https, private/loopback/link-local/metadata, redirect re-validation, DNS-rebinding pin, operator allow-list only) in `apps/api/plane/tests/unit/vault/test_guard.py`

### Implementation

- [ ] T011 Create models in `apps/api/plane/db/models/vault.py` extending `BaseModel`: `VaultExportJob` (`kind`, `status`, `progress`, `storage_key`, partial-unique constraint per data-model.md `VaultExportJob`), `VaultWorkspaceKey` (`provider`, `status`, unique `(workspace, version)`), `VaultRecoveryGrant`, `VaultDownloadGrant`, `VaultBackupSchedule`, `VaultBackupRun`, `VaultDestination`, `VaultImportJob`, `VaultImportedObject`, `VaultAuditRecord`; field constraints per `data-model.md` `VaultExportJob.kind`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.storage_key`, `VaultWorkspaceKey.provider`, `VaultWorkspaceKey.status`, `VaultDownloadGrant.user`, `VaultBackupSchedule.retention_days`, `VaultBackupRun.retention_outcome`, `VaultDestination.type`, `VaultImportJob.mode`, `VaultImportJob.source_type`, `VaultImportJob.status`, `VaultImportedObject.model`, `VaultAuditRecord.action`, `VaultAuditRecord.outcome`; export them from `apps/api/plane/db/models/__init__.py`
- [ ] T012 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n vault_models`; commit the generated `apps/api/plane/db/migrations/*_vault_models.py` and the regenerated `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile) (depends on T011)
- [ ] T013 [P] Implement `apps/api/plane/vault/crypto/stream.py`: chunked AES-256-GCM encrypt/decrypt streams (nonce = random prefix‖counter, AAD = header hash‖frame index‖final flag) per research D7 and `contracts/archive-format.md` (makes T005 pass)
- [ ] T014 [P] Implement `apps/api/plane/vault/crypto/signing.py`: Ed25519 sign/verify over canonical manifest JSON excluding `signature`, trusted-key lookup from `VAULT_TRUSTED_SIGNING_KEYS` plus instance public key (FR-018; makes T006 pass)
- [ ] T015 Implement `apps/api/plane/vault/crypto/keys.py`: `KeyProvider` interface, `LocalKeyProvider` (wrap under `VAULT_KEK`), `AwsKmsProvider` (per-workspace KMS key, workspace id in encryption context), get-or-create active `VaultWorkspaceKey` per workspace, rotation adding a version, `key_unavailable` reporting (FR-028–030; makes T007 pass) (depends on T011)
- [ ] T016 [P] Implement `apps/api/plane/vault/archive/limits.py` and `apps/api/plane/vault/archive/manifest.py` (manifest build, canonical JSON, schema_version check, entry-name validation `^[A-Za-z0-9._/-]+$`) per `contracts/archive-format.md`
- [ ] T017 Implement `apps/api/plane/vault/archive/writer.py` and `apps/api/plane/vault/archive/reader.py`: custom streamed container (no `tarfile`/`zipfile` extraction, nothing extracted to archive-derived paths), header + encrypted frames, enforcement of limits (FR-022; makes T008 pass) (depends on T013, T016)
- [ ] T018 [P] Implement `apps/api/plane/vault/audit.py`: `record_audit(workspace, actor, action, target, outcome, ip, metadata)` writing `VaultAuditRecord` and stripping/rejecting url|link|token|secret|key|credential metadata keys (FR-009, FR-033; makes T009 pass) (depends on T011)
- [ ] T019 [P] Implement `apps/api/plane/vault/destinations/guard.py`: outbound-address guard wrapping `plane/utils/url_security.py` `pinned_fetch_following_redirects` and `resolve_and_validate`, IP-pinned boto3/GCS HTTP adapter with SNI = hostname, AWS/GCS suffix allow-list, `VAULT_ALLOWED_INTERNAL_HOSTS` operator allow-list (FR-013, research D9; makes T010 pass)
- [ ] T020 Implement `apps/api/plane/vault/export/entities.py` with the registry of exported entities and the explicit `live(qs)` helper that always applies `deleted_at__isnull=True` (and `is_active` for members) independent of manager defaults (FR-004, research D5); cover issues, pages, comments, members, custom roles/grants, labels, states, and attachments (`FileAsset`, also filtered by parent liveness)
- [ ] T021 Implement `apps/api/plane/vault/export/engine.py`: single-pass streaming export using `.iterator(chunk_size)`, NDJSON per entity into the archive writer, asset streaming, manifest + signature, encryption with the workspace DEK, upload to `vault/<workspace_id>/<random>.vault` in the existing bucket (never public), progress updates (FR-003, FR-008) (depends on T015, T017, T020, T014)
- [ ] T022 [P] Implement `apps/api/plane/vault/export/lock.py`: Redis `SET NX EX` in-flight lock (value = job id, ttl = hard time limit + margin) via `plane.settings.redis`, release in `finally`/cancel (FR-002, research D4)
- [ ] T023 [P] Implement `apps/api/plane/vault/permissions.py`: `VaultAdminPermission`, `VaultDownloadEntitlement` (active ADMIN or active member with `VaultDownloadGrant`, re-checked on each call; removed members denied immediately) per research D2 and data-model.md `VaultDownloadGrant.user`
- [ ] T024 [P] Add `apps/api/plane/app/serializers/vault.py` base serializers (job status exposing only `id,status,progress,size_bytes,created_at,finished_at,error_code`; never `storage_key`) and create the URL module `apps/api/plane/app/urls/vault.py`, registered in `apps/api/plane/app/urls/__init__.py`

**Checkpoint**: Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: Admin starts an export, watches status, downloads via per-request short-lived link; unentitled users denied and audited; webhook carries metadata only.

**Independent Test**: Start export in a populated workspace, wait for completion, download as admin, verify archive decrypts and contains live data; download as guest/plain member/removed user → 403 + audit; two simultaneous starts → one 201, one 409.

### Tests for User Story 1 (write first, must fail)

- [ ] T025 [P] [US1] Contract tests for `POST/GET exports/`, `GET exports/<id>/`, `POST exports/<id>/cancel/` (status payload has no URL/key/storage_key; flag off → 404; non-admin denied) in `apps/api/plane/tests/contract/app/test_vault_export_app.py`
- [ ] T026 [P] [US1] Contract tests for `POST exports/<id>/download/` (admin and grant holder OK with `expires_in` ≤ 600; non-member, guest, member without grant, removed user → 403 + `download.denied` audit; SC-002 across roles) and `download-grants/` management in `apps/api/plane/tests/contract/app/test_vault_download_app.py`
- [ ] T027 [P] [US1] Concurrency test: two simultaneous manual export requests yield exactly one 201 and one 409, repeated N trials, plus DB partial-unique guard with Redis flushed (SC-008), and lock expiry after worker death, in `apps/api/plane/tests/unit/vault/test_export_lock.py`
- [ ] T028 [P] [US1] Unit tests for export task lifecycle (queued→running→completed/failed/cancelled, lock released, partial object deleted on failure/cancel) and webhook payload containing only `{event, workspace_id, job_id, status, size_bytes, finished_at}` in `apps/api/plane/tests/unit/vault/test_export_task.py`

### Implementation for User Story 1

- [ ] T029 [US1] Implement the Celery export task on the `vault` queue in `apps/api/plane/bgtasks/vault_tasks.py` (`run_export`): acquire/release lock, run engine, status/progress transitions per data-model.md `VaultExportJob.status` and `VaultExportJob.progress`, cleanup on failure/cancel, audit `export.complete`, send the metadata-only `export.completed` webhook via existing webhook machinery (FR-009) (depends on T021, T022)
- [ ] T030 [US1] Implement `apps/api/plane/app/views/vault/export.py`: `POST exports/` (admin only; take Redis lock then create job; catch DB unique violation → `409 export_in_progress`), `GET exports/`, `GET exports/<id>/`, `POST exports/<id>/cancel/`; audit `export.start` (FR-001, FR-002, FR-007)
- [ ] T031 [US1] Implement `apps/api/plane/app/views/vault/download.py`: `POST exports/<id>/download/` re-checking entitlement each call, generating a presigned S3 GET with `ExpiresIn=600` and `ResponseContentDisposition` at request time, no persistence/logging of the URL, audit `download.request` / `download.denied`; plus `GET/POST/DELETE download-grants/` (admin only) (FR-005, FR-006; research D3)
- [ ] T032 [US1] Wire the export/download/download-grants routes into `apps/api/plane/app/urls/vault.py` under `/api/workspaces/<slug>/vault/`, applying the flag permission (T004) to every view
- [ ] T033 [US1] Add a log-scrubbing guard so that request/response logging and Celery task logging in `apps/api/plane/vault/` and `apps/api/plane/app/views/vault/` never emit presigned URLs; add test asserting no URL in captured logs and activity records in `apps/api/plane/tests/contract/app/test_vault_no_leak_app.py` (SC-007)

**Checkpoint**: US1 is fully functional and testable independently (MVP).

---

## Phase 4: User Story 2 - Scheduled backups to a customer-owned destination (Priority: P1)

**Goal**: Admin schedules recurring backups with retention and optional customer destinations (S3, GCS, S3-compatible, HTTPS), all outbound traffic guarded.

**Independent Test**: Configure schedule + destination, run, confirm delivery and retention cleanup; internal-address destinations refused with `destination_blocked`; secrets never returned.

### Tests for User Story 2 (write first, must fail)

- [ ] T034 [P] [US2] Contract tests for `backups/` CRUD, pause/resume, runs, and non-admin denial in `apps/api/plane/tests/contract/app/test_vault_backup_app.py`
- [ ] T035 [P] [US2] Contract tests for `destinations/` CRUD and `test/`: credentials write-only (only `credential_hint` returned), `400 destination_blocked` for loopback/private/link-local/metadata at save and at use for every type including custom-endpoint buckets (SC-006) in `apps/api/plane/tests/contract/app/test_vault_destination_app.py`
- [ ] T036 [P] [US2] Unit tests for scheduler dispatch (cron + `last_run_at`, paused skipped, scheduled runs not blocked by manual lock), failure isolation (failed run recorded, admin notified, next run still attempted), and retention (default 30, max 365, platform object deleted, customer destination only with `allow_delete`, else `not_deleted_no_rights`) in `apps/api/plane/tests/unit/vault/test_backup_scheduler.py`
- [ ] T037 [P] [US2] Unit tests for destination drivers with mocked clients (S3, GCS, S3-compatible, HTTPS) including redirect-to-internal refusal in `apps/api/plane/tests/unit/vault/test_destinations.py`

### Implementation for User Story 2

- [ ] T038 [P] [US2] Implement `apps/api/plane/vault/destinations/base.py` (driver interface: validate, deliver, delete, test) and credential handling that encrypts a JSON blob with `plane/license/utils/encryption.py` `encrypt_data` into data-model.md `VaultDestination.credentials_enc` and derives data-model.md `VaultDestination.credential_hint` (research D10)
- [ ] T039 [P] [US2] Implement `apps/api/plane/vault/destinations/s3.py` (AWS S3 and S3-compatible with custom `endpoint` per data-model.md `VaultDestination.endpoint`, using the guard from T019)
- [ ] T040 [P] [US2] Implement `apps/api/plane/vault/destinations/gcs.py` using `google-cloud-storage` through the guard
- [ ] T041 [P] [US2] Implement `apps/api/plane/vault/destinations/https.py` using `pinned_fetch_following_redirects` (https only, per-hop validation)
- [ ] T042 [US2] Add cron/timezone validation and next-run computation (using `celery.schedules.crontab`) and retention bounds per data-model.md `VaultBackupSchedule.cron` and `VaultBackupSchedule.retention_days` in `apps/api/plane/app/serializers/vault.py`; destination serializer re-validates `endpoint` via the guard on save (data-model.md `VaultDestination.endpoint`) and returns only the hint
- [ ] T043 [US2] Implement `apps/api/plane/app/views/vault/destination.py` (CRUD + `test/`, admin only, `400 destination_blocked`, audit `destination.change`) and `apps/api/plane/app/views/vault/backup.py` (CRUD, pause/resume, runs) (depends on T038–T042)
- [ ] T044 [US2] Add tasks in `apps/api/plane/bgtasks/vault_tasks.py`: `vault.dispatch_schedules` (beat, every minute, creates `kind='scheduled'` jobs outside the manual lock), `run_backup` (export, re-validate destination via guard, deliver, record `VaultBackupRun`, notify admin on failure, audit `backup.run`), and daily `vault.apply_retention` (records `retention_outcome`); register beat entries in `apps/api/plane/celery.py` (FR-010, FR-014, FR-015; research D14)
- [ ] T045 [US2] Add backup/destination routes to `apps/api/plane/app/urls/vault.py`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 7 - Compliance: deletion and key guarantees (Priority: P1)

**Goal**: Prove deleted data is never exported, only per-workspace key holders can decrypt, and all actions are auditable.

**Independent Test**: Soft-delete one record of every entity type, export, decrypt, confirm none present; confirm no platform-wide key; read the audit trail.

### Tests for User Story 7 (write first, must fail)

- [ ] T046 [P] [US7] Parametrized soft-delete test: one test per registered entity in `export/entities.py` (issues, pages, comments, attachments incl. files, members, roles/grants, labels, states…) asserting absence from the archive, plus a test that fails if any soft-deletable model referenced by the registry lacks coverage (FR-004, SC-003) in `apps/api/plane/tests/unit/vault/test_export_soft_delete.py`
- [ ] T047 [P] [US7] Unit tests that archive A cannot be decrypted with workspace B's DEK, no code path uses a shared platform key, rotation keeps old archives readable, and revoked/missing key yields reported `key_unavailable` (FR-028–030) in `apps/api/plane/tests/unit/vault/test_key_isolation.py`
- [ ] T048 [P] [US7] Contract tests for `key/recovery/` (admin only, default disabled per data-model.md `VaultRecoveryGrant.enabled`, enable/revoke audited as `key.*`) and `audit/` (admin only, scrubbed) in `apps/api/plane/tests/contract/app/test_vault_key_audit_app.py`
- [ ] T049 [P] [US7] Secret-leak suite asserting no download link, credential or key in audit entries, webhook payloads, status responses, or logs across export/download/backup/import flows (SC-007) in `apps/api/plane/tests/contract/app/test_vault_secret_leak_app.py`

### Implementation for User Story 7

- [ ] T050 [US7] Fix any gaps found by T046 in `apps/api/plane/vault/export/entities.py` (e.g. models using non-default managers) and make "every imported record active, nothing absent from live set created" assertions available to the importer (FR-024) (depends on T046)
- [ ] T051 [US7] Implement key rotation and `key_unavailable` surfacing in `apps/api/plane/vault/crypto/keys.py` and `apps/api/plane/app/views/vault/key.py` (`GET/POST/DELETE key/recovery/` per data-model.md `VaultRecoveryGrant.enabled`, per-workspace, opt-in, revocable, audited)
- [ ] T052 [US7] Implement `GET audit/` in `apps/api/plane/app/views/vault/key.py` (or a new `audit.py`), admin only, paginated, plus routes in `apps/api/plane/app/urls/vault.py`; ensure denials and security-relevant failures are visible to admins/operators (FR-033)

**Checkpoint**: All P1 stories complete.

---

## Phase 6: User Story 3 - Clone a workspace into a new workspace (Priority: P2)

**Goal**: Admin of the source clones an archive into a brand-new workspace with new ids; caller becomes its admin; attachments live in the new workspace's storage.

**Independent Test**: Clone a seeded workspace; content matches, ids differ, caller is admin of the new workspace only, no role escalation.

> This phase builds the shared importer core (verification, extraction, id-mapping, job lifecycle) that US4, US5 and US6 reuse.

### Tests for User Story 3 (write first, must fail)

- [ ] T053 [P] [US3] Unit tests for importer core: signature/integrity verified before any write, newer `schema_version` rejected, limits enforced, tampered/unsigned/untrusted archives write zero rows (SC-005) in `apps/api/plane/tests/unit/vault/test_import_verify.py`
- [ ] T054 [P] [US3] Contract tests for `POST /api/vault/clone/` and `POST imports/` mode `clone` (new workspace, new ids, caller is admin, authorization before any read, non-admin of source denied) in `apps/api/plane/tests/contract/app/test_vault_clone_app.py`
- [ ] T055 [P] [US3] Unit tests for asset restore: only entries inside the archive's `assets/` tree, destination keys generated by the system for the target workspace, manifest-supplied paths and other-workspace references rejected (FR-021) in `apps/api/plane/tests/unit/vault/test_import_assets.py`
- [ ] T056 [P] [US3] Unit tests for round-trip fidelity of clone (live data, members, roles, attachments; SC-004) in `apps/api/plane/tests/unit/vault/test_import_roundtrip.py`

### Implementation for User Story 3

- [ ] T057 [US3] Implement `apps/api/plane/vault/imports/importer.py`: staged pipeline validate (signature, schema, limits, directives hook) → write in `transaction.atomic()` batches per entity group, job status per data-model.md `VaultImportJob.status`, `validation_report`/`conflict_report`/`summary`, id-map registry through `VaultImportedObject` (`model`, `source_id`, `target_id`; uniqueness per data-model.md `VaultImportedObject`), all records written active (FR-016–018, FR-024, research D13)
- [ ] T058 [P] [US3] Implement `apps/api/plane/vault/imports/assets.py`: copy attachment bytes only from the reader's `assets/` entries into freshly generated target-workspace storage keys, reject outside-tree/foreign-workspace references (FR-021)
- [ ] T059 [P] [US3] Implement `apps/api/plane/vault/imports/roles.py`: recreate custom roles without altering existing ones, report conflicts, cap at importer-grantable level (FR-019, FR-020)
- [ ] T060 [P] [US3] Implement `apps/api/plane/vault/imports/members.py`: verified-identity matching only (`User.is_email_verified` and verified `Account` subject), `WorkspaceMemberInvite` for matched and unknown people with `role = min(archived, importer role, target policy)`, never read platform-level flags from the archive (FR-019, research D12)
- [ ] T061 [US3] Implement clone flow in `apps/api/plane/app/views/vault/import_.py`: `POST /api/vault/clone/` (authenticated, admin of source; creates a new workspace owned by caller, clone mode assigns new identifiers per FR-017) and `POST imports/` for `mode=clone` and `source` `upload_id`|`export_job_id`; authorization occurs before reading/decrypting anything; audit `import.*`
- [ ] T062 [US3] Add the Celery `run_import` task in `apps/api/plane/bgtasks/vault_tasks.py` (queue `vault`), and routes (`POST /api/vault/clone/`, `imports/`, `GET imports/<id>/`) in `apps/api/plane/app/urls/vault.py`

**Checkpoint**: Clone works end-to-end; importer core is reusable.

---

## Phase 7: User Story 4 - Migrate into an existing workspace, including cross-instance (Priority: P2)

**Goal**: Admin of the target imports an archive in migrate mode, preserving identifiers, with verified member matching, role capping, conflict reporting and recoverable failure.

**Independent Test**: Export from instance A, import into an existing workspace on instance B as its admin; non-admin of target and tampered archive are rejected; mid-way failure rolls back or reports partial and retry is idempotent.

### Tests for User Story 4 (write first, must fail)

- [ ] T063 [P] [US4] Contract tests for `mode=migrate` (admin of target required; denial before any archive read/fetch; identifiers preserved; conflicting ids reported, nothing overwritten, other-workspace data never touched — FR-017) in `apps/api/plane/tests/contract/app/test_vault_migrate_app.py`
- [ ] T064 [P] [US4] Unit tests for member/role import: unverified email → no match + invite, verified match → invite not direct membership, no role above importer (SC-010, all role combinations), platform-level flags ignored, custom-role conflicts reported in `apps/api/plane/tests/unit/vault/test_import_members_roles.py`
- [ ] T065 [P] [US4] Unit tests for rollback and retry: injected failure mid-import → rows created by the job removed (`rolled_back`) or `partial` if cleanup fails; retry idempotent with no duplicates (FR-023) in `apps/api/plane/tests/unit/vault/test_import_rollback.py`
- [ ] T066 [P] [US4] Contract tests for `GET imports/<id>/` and `POST imports/<id>/retry/` (initiator/admin only, reports visible) in `apps/api/plane/tests/contract/app/test_vault_import_status_app.py`

### Implementation for User Story 4

- [ ] T067 [US4] Add migrate-mode semantics to `apps/api/plane/vault/imports/importer.py`: preserve identifiers, conflict detection against existing ids/other workspaces, never overwrite (FR-017); wire members/roles/assets modules from US3
- [ ] T068 [US4] Implement `apps/api/plane/vault/imports/rollback.py`: delete rows tracked in `VaultImportedObject` in reverse dependency order, set `rolled_back` or `partial`, and idempotent resume via get-or-create on mapped id (research D13)
- [ ] T069 [US4] Extend `apps/api/plane/app/views/vault/import_.py` with `mode=migrate`, `GET imports/<id>/` and `POST imports/<id>/retry/`; add cross-instance trust handling via `VAULT_TRUSTED_SIGNING_KEYS` and a clear rejection reason for untrusted/modified archives; add routes in `apps/api/plane/app/urls/vault.py`

**Checkpoint**: Clone and migrate both work independently.

---

## Phase 8: User Story 5 - Transform data during import (Priority: P3)

**Goal**: Closed, declarative transform engine; invalid directives reject the whole import before any write.

**Independent Test**: Valid directives apply in order; unknown op/helper, oversized or recursive definitions reject with zero rows written.

### Tests for User Story 5 (write first, must fail)

- [ ] T070 [P] [US5] Unit tests for directive schema validation (`additionalProperties: false`, ≤200 directives, ≤1 KiB strings, unknown op/field/helper rejected) in `apps/api/plane/tests/unit/vault/test_transform_schema.py`
- [ ] T071 [P] [US5] Unit tests for expression evaluator (`+ - * / % ()`, numbers, `record.<field>` only; ≤256 chars, depth ≤8; attribute access, calls, names, imports, `__class__` payloads all rejected) in `apps/api/plane/tests/unit/vault/test_transform_expr.py`
- [ ] T072 [P] [US5] Unit tests for ops and helpers (`remap`, `rename`, `order`, `template`, `lookup`, `helper` with `slugify`/`now`/`uuid`; same-record only) and for archive-declared helpers (≤20 steps, depth ≤3, no recursion direct/indirect, disabled unless `VAULT_ARCHIVE_HELPERS` allows and import opts in) in `apps/api/plane/tests/unit/vault/test_transform_ops.py`
- [ ] T073 [P] [US5] Integration test: import with an invalid directive writes zero rows; valid directives applied in order in `apps/api/plane/tests/unit/vault/test_transform_import.py`

### Implementation for User Story 5

- [ ] T074 [P] [US5] Implement `apps/api/plane/vault/transforms/schema.py` (strict validator for the closed op set per `contracts/transform-directives.md`)
- [ ] T075 [P] [US5] Implement `apps/api/plane/vault/transforms/expr.py` (hand-written tokenizer + shunting-yard, no `eval`/`ast` evaluation, bounded length and depth; research D6)
- [ ] T076 [P] [US5] Implement `apps/api/plane/vault/transforms/helpers.py` (`slugify`, `now`, `uuid` and archive-declared helper compositions with step/depth/recursion bounds and opt-in gating, FR-027)
- [ ] T077 [US5] Implement `apps/api/plane/vault/transforms/ops.py` applying the six ops in order to records (depends on T074–T076)
- [ ] T078 [US5] Integrate transforms into the importer validate stage (all directives validated before first write) and the per-record write path in `apps/api/plane/vault/imports/importer.py`; expose `allow_archive_helpers` on `POST imports/` in `apps/api/plane/app/views/vault/import_.py`

**Checkpoint**: Cross-version import works with transforms.

---

## Phase 9: User Story 6 - Restore from a URL (Priority: P3)

**Goal**: Admin starts an import from an https URL; guarded fetch with size/time limits and rate limits.

**Independent Test**: Public https archive imports; internal, redirected-to-internal, non-https, oversized or slow sources refused; 21st request in an hour returns 429.

### Tests for User Story 6 (write first, must fail)

- [ ] T079 [P] [US6] Unit tests for `restore_url` fetch: non-https, private/loopback/link-local/metadata, redirect to internal, DNS rebinding between check and fetch, max-size abort, timeout abort (SC-006) in `apps/api/plane/tests/unit/vault/test_restore_url.py`
- [ ] T080 [P] [US6] Contract tests for `POST imports/from-url/` (admin of target only, authorization before fetch, `source_ref` stored without credentials per data-model.md `VaultImportJob.source_ref`, 429 after 20/hour per workspace and per-user cap) in `apps/api/plane/tests/contract/app/test_vault_restore_url_app.py`

### Implementation for User Story 6

- [ ] T081 [US6] Implement `apps/api/plane/vault/restore_url.py`: stream-download via `pinned_fetch_following_redirects` with `VAULT_MAX_ARCHIVE_BYTES` and `VAULT_FETCH_TIMEOUT`, into temporary storage, then hand off to the importer (FR-031)
- [ ] T082 [P] [US6] Add DRF throttle classes (20/h per workspace, per-user cap) in `apps/api/plane/throttles/vault.py`
- [ ] T083 [US6] Implement `POST imports/from-url/` in `apps/api/plane/app/views/vault/import_.py` (https validation, throttle, `source_type='url'` per data-model.md `VaultImportJob.source_type`, audit `restore.*`), extend `run_import` for url sources in `apps/api/plane/bgtasks/vault_tasks.py`, and route in `apps/api/plane/app/urls/vault.py`
- [ ] T084 [US6] Minimal web UI (plan Phase F): admin settings page for exports, backup schedules and destinations in `apps/web/` (follow existing settings routes and `@plane/blocks`/propel conventions; strict TypeScript; COPYRIGHT header); add strings to `packages/i18n/src/locales/en/` and all locales using the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories complete.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T085 [P] Operator documentation (flag, `VAULT_KEK` vs KMS tradeoff from Complexity Tracking, trusted signing keys, allow-list, key loss behavior) in `docs/vault.md` or the existing docs location
- [ ] T086 [P] Add a performance test/benchmark script for a 100k-issue workspace asserting bounded memory and <20 min target (SC-001) in `apps/api/plane/tests/unit/vault/test_export_perf.py` (marked slow/skipped by default)
- [ ] T087 Run `cd apps/api && uv run ruff check . && uv run ruff format --check .` and fix findings; verify COPYRIGHT headers on all new files
- [ ] T088 Run the full vault suite per `quickstart.md`: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/vault plane/tests/contract/app -k vault`, then `docker compose -f docker-compose-test.yml down -v`
- [ ] T089 Walk through `quickstart.md` manual scenarios 1–7 and confirm `migration-check` consistency of `apps/api/migrations_lockfile.txt`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** → all user stories → **Polish (10)**
- Foundational blocks everything; T012 depends on T011; T015, T018 depend on T011.

### User Story Dependencies

- **US1 (P1)**: after Foundational. No story dependencies (MVP).
- **US2 (P1)**: after Foundational; reuses export engine and guard; independent of US1 views (uses `run_backup` creating its own jobs).
- **US7 (P1)**: after Foundational; tests exercise export engine; best after US1 so end-to-end archives exist, but unit tests can start earlier.
- **US3 (P2)**: after Foundational; builds importer core (needs export to produce test archives — T021).
- **US4 (P2)**: depends on US3 importer core (T057–T060).
- **US5 (P3)**: depends on US3 importer pipeline (T057) for integration (T078); T074–T077 are independent.
- **US6 (P3)**: depends on US3/US4 importer; fetch module T081–T082 independent.

### Within Each Story

Tests first (must fail) → models/engine → services → views/tasks → routes. Tasks editing the same file (`vault_tasks.py`, `import_.py`, `urls/vault.py`, `serializers/vault.py`) are intentionally not marked [P] against each other.

### Parallel Opportunities

- Setup: T003, T004. Foundation tests T005–T010 all [P]; T013, T014, T016, T018, T019, T022, T023, T024 [P].
- US1 tests T025–T028 in parallel; US2 drivers T038–T041 in parallel; US5 T074–T076 in parallel; US3 T058–T060 in parallel.
- After Foundational, US1, US2, US7 can proceed in parallel with separate developers; US3 can also start (importer core) alongside.

## Parallel Example: User Story 2

```bash
Task: "Unit tests for destination drivers in apps/api/plane/tests/unit/vault/test_destinations.py"
Task: "Contract tests for destinations in apps/api/plane/tests/contract/app/test_vault_destination_app.py"
Task: "Implement S3 driver in apps/api/plane/vault/destinations/s3.py"
Task: "Implement GCS driver in apps/api/plane/vault/destinations/gcs.py"
Task: "Implement HTTPS driver in apps/api/plane/vault/destinations/https.py"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1.
2. **STOP and VALIDATE**: export, authorized download, denial/audit, concurrency (SC-002, SC-008).
3. Ship behind `VAULT_ENABLED` (default off).

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (backups) → US7 (compliance proof; launch blocker for design partners — complete before any GA).
2. US3 clone → US4 migrate → US5 transforms → US6 restore-from-URL + minimal UI.
3. Each story adds value without breaking earlier ones; all remain behind the single flag (FR-032).

## Notes

- Decision recorded: tests are included because AGENTS.md and plan.md require them (no spec clarification was possible).
- Decision recorded: the importer core lives in US3 (first import story) rather than Foundational so the P1 stories stay independent of import code.
- Decision recorded: the web UI (T084) is deferred to the last story per plan Phase F and is optional for backend delivery.
- Commit after each task or logical group; stop at any checkpoint to validate.
