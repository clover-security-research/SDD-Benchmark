---

description: "Task list for Workspace Export, Backup & Migration (Vault)"
---

# Tasks: Workspace Export, Backup & Migration ("Vault")

**Input**: Design documents from `specs/001-workspace-vault-export/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, archive-format.md, transform-dsl.md, webhook-export-completed.md), quickstart.md

**Tests**: Included. The spec requires automated suites explicitly (FR-023; SC-002 to SC-009 are defined as test-suite outcomes), and `AGENTS.md` requires unit tests for every feature. Within each story, tests are written first and must fail before implementation.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US6)
- Paths are relative to the repository root

## Conventions that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header (CI-checked).
- Field constraints are canonical in `data-model.md`. Tasks cite `data-model.md` + `Entity.field` instead of restating them.
- Every Vault query is scoped by `workspace`. Every Vault view returns 404 when the feature flag is off (rest-api.md "Common rules").
- All audit writes go through `plane.vault.audit.record()`. Nothing logs URLs with query strings, storage keys or credentials.
- Backend tests use pytest markers `unit` / `contract` / `slow` and run with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest …`.

## Decisions made while generating tasks (no one available to ask)

1. **All models in Phase 2.** data-model.md requires a single `db` migration plus a lockfile entry, so all 10 new models and `Webhook.vault_export` are created in the Foundational phase even though some are used only by later stories.
2. **Export engine is part of US1.** Building and finalizing archives is what US1 delivers. US2 (scheduled runs) and US3/US4 (tests that import a real export) therefore depend on US1. Archive format, crypto, keys and the egress guard are Foundational because several stories share them.
3. **Transforms come after import.** Until US6 lands, the import validator rejects any archive with a non-empty `manifest.transforms` block (`transform_invalid`). This fails closed, keeps FR-061 satisfied and lets US3/US4 ship first. Archives exported by this codebase always have an empty block.
4. **`vault_decrypt` ships with US1** (not rollout phase 5), because the US1 quickstart uses it to inspect archives offline.
5. **Manual-export retention expiry (`vault_expire_archives`) ships with US1**, because manual jobs also get `expires_at` (spec edge case "Downloading after expiry"). US2 adds the per-schedule `retention_days`.
6. **No frontend unit-test tasks.** `apps/web` and `apps/admin` have no test runner today (no `test` script, no `*.test.ts` files). Frontend work is checked with `pnpm check`, i18n `sync:check` and the manual quickstart scenarios. The backend contract suites cover the security behaviour the UI depends on.
7. **Migration number.** The latest `db` migration is `0125_reset_project_deploy_board_identity`, so the Vault migration is expected to be `0126_vault`. Use whatever number `makemigrations` produces.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons and settings.

- [X] T001 Create the domain package skeleton `apps/api/plane/vault/` with `__init__.py` files for `apps/api/plane/vault/`, `apps/api/plane/vault/keys/`, `apps/api/plane/vault/archive/`, `apps/api/plane/vault/export/`, `apps/api/plane/vault/importer/`, `apps/api/plane/vault/transforms/` and `apps/api/plane/vault/egress/`, plus `apps/api/plane/app/views/vault/__init__.py` (plan.md "Source Code"; plain package, not a Django app, per research R1)
- [X] T002 [P] Create test packages `apps/api/plane/tests/unit/vault/__init__.py` and `apps/api/plane/tests/contract/app/vault/__init__.py`
- [X] T003 [P] Add Vault settings to `apps/api/plane/settings/common.py`: `VAULT_KEY_PROVIDER` (default `local`), `VAULT_KEK`, `VAULT_KMS_KEY_ID`, `VAULT_KMS_REGION`, `VAULT_MAX_JOB_SECONDS` (21600), `VAULT_WORK_DIR`, `VAULT_MAX_ARCHIVE_BYTES` (50 GiB), `VAULT_MAX_ENTRIES` (2,000,000), `VAULT_DOWNLOAD_LINK_SECONDS` (600), `VAULT_CHUNK_ROWS` (5000), `VAULT_MULTIPART_PART_BYTES` (64 MiB), and a `vault` logger named `plane.vault` (research R5, R7, R10–R12; quickstart.md "Prerequisites")
- [X] T004 [P] Document the new environment variables (with the KEK generation command from quickstart.md) in `apps/api/.env.example`, and set test overrides (`VAULT_ENABLED=1`, `VAULT_KEY_PROVIDER=local`, a fixed test `VAULT_KEK`, temp `VAULT_WORK_DIR`) in `apps/api/plane/settings/test.py`
- [X] T005 [P] Create the shared frontend types in `packages/types/src/vault.ts` (`TVaultStatus`, `TVaultExportJob`, `TVaultExportGrant`, `TVaultSchedule`, `TVaultDestination`, `TVaultImportJob`, `TVaultImportReport`, `TVaultAuditEvent`, `TVaultTrustedSource`) matching the response shapes in contracts/rest-api.md exactly (no URL field on `TVaultExportJob`), and export them from `packages/types/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and migration, flag, policy, audit, keys, archive format, egress guard, the status endpoint and frontend/admin scaffolding. Every user story depends on this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models and migration (one migration, data-model.md)

- [X] T006 Create `VaultExportJob` and `VaultExportChunk` in `apps/api/plane/db/models/vault.py` extending `BaseModel`, with fields, choices, indexes and constraints exactly as in data-model.md: `VaultExportJob.workspace`, `VaultExportJob.initiated_by`, `VaultExportJob.trigger`, `VaultExportJob.schedule`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.started_at`, `VaultExportJob.finished_at`, `VaultExportJob.lock_expires_at`, `VaultExportJob.checkpoint`, `VaultExportJob.archive_object_key`, `VaultExportJob.size_bytes`, `VaultExportJob.archive_id`, `VaultExportJob.has_transfer_wrap`, `VaultExportJob.expires_at`, `VaultExportJob.delivery_status`, `VaultExportJob.failure_code`, `VaultExportJob.failure_message`, the `VaultExportJob` constraint `vault_export_one_active_per_trigger` and its three indexes; `VaultExportChunk.workspace`, `VaultExportChunk.job`, `VaultExportChunk.entity`, `VaultExportChunk.seq`, `VaultExportChunk.object_key`, `VaultExportChunk.row_count`, `VaultExportChunk.sha256` and the unique `(job, entity, seq)`. Do not add any URL field (FR-011)
- [X] T007 Add `VaultExportGrant`, `VaultBackupSchedule` and `VaultBackupDestination` to `apps/api/plane/db/models/vault.py` per data-model.md: `VaultExportGrant.workspace`, `VaultExportGrant.member`, `VaultExportGrant.granted_by` and its partial unique `(workspace, member)`; `VaultBackupSchedule.workspace` (partial unique: one live schedule per workspace), `VaultBackupSchedule.cron`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.is_paused`, `VaultBackupSchedule.next_run_at`, `VaultBackupSchedule.transfer_key_wrapped`, `VaultBackupSchedule.transfer_salt / transfer_kdf_params`, `VaultBackupSchedule.last_run_job`, `VaultBackupSchedule.last_run_status`; `VaultBackupDestination.workspace`, `VaultBackupDestination.schedule`, `VaultBackupDestination.kind`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.bucket`, `VaultBackupDestination.region`, `VaultBackupDestination.path_prefix`, `VaultBackupDestination.credentials_ciphertext`, `VaultBackupDestination.credentials_hint`, `VaultBackupDestination.last_check_at`, `VaultBackupDestination.last_check_status`. Field-level validation logic (cron, path rules) is added in US2 (T071, T072)
- [X] T008 Add `VaultImportJob`, `VaultMemberIntent`, `VaultTrustedSource`, `VaultSigningKey`, `VaultWorkspaceKey` and `VaultAuditEvent` to `apps/api/plane/db/models/vault.py` per data-model.md: `VaultImportJob.workspace`, `VaultImportJob.mode`, `VaultImportJob.clone_name / clone_slug`, `VaultImportJob.source_kind`, `VaultImportJob.source_url_host`, `VaultImportJob.source_object_key`, `VaultImportJob.initiated_by`, `VaultImportJob.status`, `VaultImportJob.stage`, `VaultImportJob.lock_expires_at`, `VaultImportJob.source_workspace_id / source_instance_id`, `VaultImportJob.signer_key_id`, `VaultImportJob.authorized_via`, `VaultImportJob.validation_errors`, `VaultImportJob.report`, `VaultImportJob.failure_code / failure_message` and both `VaultImportJob` partial unique constraints; `VaultMemberIntent.workspace`, `VaultMemberIntent.import_job`, `VaultMemberIntent.invite`, `VaultMemberIntent.email`, `VaultMemberIntent.project_roles`, `VaultMemberIntent.sso_subject_hint`; `VaultTrustedSource.workspace`, `VaultTrustedSource.label`, `VaultTrustedSource.signer_key_id`, `VaultTrustedSource.public_key`, `VaultTrustedSource.added_by` and partial unique `(workspace, signer_key_id)`; `VaultSigningKey.key_id`, `VaultSigningKey.public_key`, `VaultSigningKey.private_key_wrapped`, `VaultSigningKey.is_active` (exactly one active; not workspace-scoped); `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.key_wrapped`, `VaultWorkspaceKey.kms_key_ref`; `VaultAuditEvent.workspace`, `VaultAuditEvent.actor`, `VaultAuditEvent.action` (closed enum as `TextChoices`), `VaultAuditEvent.target_type / target_id`, `VaultAuditEvent.outcome`, `VaultAuditEvent.ip_address`, `VaultAuditEvent.metadata` and its two indexes. `VaultAuditEvent` extends `TimeAuditModel` only
- [X] T009 [P] Add `Webhook.vault_export` (data-model.md: `Webhook.vault_export`) to `apps/api/plane/db/models/webhook.py`
- [X] T010 Export all Vault models from `apps/api/plane/db/models/__init__.py` (depends on T006–T008)
- [X] T011 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n vault`, producing `apps/api/plane/db/migrations/0126_vault.py` and the rewritten `apps/api/migrations_lockfile.txt`; commit both and never hand-edit the lockfile (depends on T009, T010)

### Foundational tests (write first; they must fail)

- [X] T012 [P] Shared test fixtures in `apps/api/plane/tests/contract/app/vault/conftest.py`: workspace `acme` with Admin, Member, Guest, a Member holding a `VaultExportGrant`, an Admin of another workspace, an anonymous client; `vault_enabled` settings/instance-config override; an in-memory fake for `S3Storage` (put/get/multipart/presign/delete/copy) so tests need no MinIO; a `make_archive(...)` builder and a `make_hostile_archive(...)` helper (tampered byte, extra entry, foreign signer, malicious manifest labels, custom transforms block) built on `plane.vault.archive.writer`
- [X] T013 [P] Unit tests for the archive format in `apps/api/plane/tests/unit/vault/test_archive_format.py`: header/envelope round-trip, canonical JSON, flip one byte in header / envelope / each segment / manifest → rejected with the contract codes, truncation (missing last segment) and trailing data rejected, wrong signer key, wrong transfer secret, KDF parameter bounds (`m_kib`, `t`, `p`), `format_version` too new → `upgrade_required` (contracts/archive-format.md §1–4, §8; SC-006)
- [X] T014 [P] Unit tests for safe extraction in `apps/api/plane/tests/unit/vault/test_safe_tar.py`: absolute paths, `..`, backslash, NUL, symlink, hardlink, device, FIFO, duplicate names, names outside the allowed pattern, entry-count limit, per-entry gzip ratio > 100, total decompressed limit; extracted files use generated names only (archive-format.md §5; FR-053)
- [X] T015 [P] Unit tests for the egress guard in `apps/api/plane/tests/unit/vault/test_egress_guard.py`: non-HTTPS refused; every non-public range (private, loopback, link-local incl. all of 169.254.0.0/16 and fe80::/10, CGNAT, ULA, unspecified, multicast, reserved, IPv4-mapped forms); decimal/octal/hex IP notations; DNS rebinding via a mocked resolver (connects only to the validated address); 3xx responses are not followed; operator allow-list `VAULT_EGRESS_ALLOWED_HOSTS` admits a listed private host; refusals raise `EgressRefused(reason_code)` and are audited (FR-030–FR-033; SC-005)
- [X] T016 [P] Unit tests for redaction and audit in `apps/api/plane/tests/unit/vault/test_redaction.py`: credential/URL/key-named keys dropped, query strings replaced with `[REDACTED]`, values that look like `vault/…` storage keys rejected, nested structures, and `audit.record()` never persists unscrubbed metadata (data-model.md: `VaultAuditEvent.metadata`; FR-013)
- [X] T017 [P] Unit tests for policy and flags in `apps/api/plane/tests/unit/vault/test_policy.py`: `can_manage_exports` true for active Admin, true for active Member with live grant, false for Guest with grant, inactive member, revoked (soft-deleted) grant, plain Member, other workspace; `role_cap` never exceeds the importer's role or Admin; `is_vault_enabled` with `VAULT_ENABLED` off/on and `VAULT_WORKSPACE_ALLOWLIST` (research R2, R4; FR-010, FR-082)
- [X] T018 [P] Unit tests for key providers and signing in `apps/api/plane/tests/unit/vault/test_keys.py`: `local` wrap/unwrap with AAD = workspace id (unwrap under another workspace id fails), lazy per-workspace key creation, `aws_kms` provider with a stubbed boto3 KMS client asserting the encryption context, the system check refusing `local` when `IS_SELF_MANAGED=False`, signing key lazy creation, rotation keeps old public keys verifiable, `key_id` = SHA-256 of the public key (research R7, R8; FR-070, FR-071)

### Foundational implementation

- [X] T019 [P] Implement `is_vault_enabled(workspace)` in `apps/api/plane/vault/flags.py` reading `VAULT_ENABLED` and `VAULT_WORKSPACE_ALLOWLIST` through `get_configuration_value` with env fallback (research R4; FR-082)
- [X] T020 [P] Implement `apps/api/plane/vault/policy.py`: `is_workspace_admin(user, workspace)`, `can_manage_exports(user, workspace)` (active Admin role 20, or active Member role ≥ 15 holding a live grant per data-model.md `VaultExportGrant.member`), `member_role(user, workspace)`, `role_cap(archived_role, importer_role)` (never above the importer, never above Admin, never Owner) (research R2, R3; FR-010, FR-046)
- [X] T021 [P] Implement `scrub(value)` in `apps/api/plane/vault/redaction.py` (research R5)
- [X] T022 Implement `record(workspace, actor, action, outcome, target=None, request=None, metadata=None)` in `apps/api/plane/vault/audit.py` writing `VaultAuditEvent` (data-model.md: `VaultAuditEvent.action`, `VaultAuditEvent.outcome`, `VaultAuditEvent.metadata`, `VaultAuditEvent.ip_address`) through `scrub()` and emitting the same scrubbed JSON to the `plane.vault` logger; no update/delete helpers (depends on T021)
- [X] T023 [P] Implement the `KeyProvider` interface and `get_key_provider()` in `apps/api/plane/vault/keys/base.py`, plus a Django system check in `apps/api/plane/vault/checks.py` that refuses `VAULT_KEY_PROVIDER=local` when `settings.IS_SELF_MANAGED` is false; register the check from the `db` app config's `ready()` in `apps/api/plane/db/apps.py` (research R8; plan.md Complexity Tracking)
- [X] T024 [P] Implement the `local` provider in `apps/api/plane/vault/keys/local.py`: lazily create the per-workspace 256-bit key wrapped by `VAULT_KEK` with AES-GCM and AAD = workspace id (data-model.md: `VaultWorkspaceKey.key_wrapped`, `VaultWorkspaceKey.workspace`); wrap/unwrap archive data keys and generic secrets (used for destination credentials and schedule transfer keys)
- [X] T025 [P] Implement the `aws_kms` provider in `apps/api/plane/vault/keys/aws_kms.py` using boto3 `kms` `GenerateDataKey`/`Decrypt` with `EncryptionContext={"plane_workspace_id", "purpose": "vault"}`, recording the key ref (data-model.md: `VaultWorkspaceKey.kms_key_ref`) (research R8)
- [X] T026 Implement the instance signing identity in `apps/api/plane/vault/keys/signing.py`: lazily create the Ed25519 pair, store the private key wrapped by the key provider under an instance-scoped context (data-model.md: `VaultSigningKey.key_id`, `VaultSigningKey.public_key`, `VaultSigningKey.private_key_wrapped`, `VaultSigningKey.is_active`), `sign(bytes)`, `verify(public_key, sig, bytes)`, `is_own_key(key_id)`, `rotate()` (depends on T023)
- [X] T027 [P] Implement the container header and envelope in `apps/api/plane/vault/archive/format.py`: magic, `format_version`, `envelope_length` ≤ 65536, canonical JSON, signature-excluded signing payload, parse with limit checks and the error codes from contracts/archive-format.md §1–2
- [X] T028 [P] Implement AES-256-GCM STREAM encrypt/decrypt iterators in `apps/api/plane/vault/archive/stream_cipher.py` (1 MiB segments, nonce = 8-byte prefix ‖ uint32_be counter, AAD = archive_id ‖ is_last; fails closed on tag failure, truncation and trailing data) per archive-format.md §4
- [X] T029 [P] Implement the transfer-secret wrap in `apps/api/plane/vault/archive/transfer.py`: Argon2id (m=64 MiB, t=3, p=4, 16-byte salt) key derivation, AES-GCM wrap with AAD = archive_id, importer-side KDF bounds, minimum secret length 16; expose `derive_wrapping_key()` separately so schedules can store a derived key (archive-format.md §2; research R8; FR-072)
- [X] T030 [P] Implement streaming safe extraction in `apps/api/plane/vault/archive/safe_tar.py` (`tarfile` `r|` mode only, never `extractall`; rules and limits from archive-format.md §5 and research R12; hashes each entry while writing to generated filenames under a per-import dir in `VAULT_WORK_DIR`)
- [X] T031 Implement the streaming writer in `apps/api/plane/vault/archive/writer.py`: takes the manifest dict plus iterators of `(entry_name, byte_stream)` for data chunks and assets, builds the inner POSIX tar, computes per-entry SHA-256/size into the manifest inventory, writes `manifest.json`, encrypts with a fresh data key, adds the `workspace` wrap and optional `transfer` wrap, records ciphertext length/SHA-256 and `manifest_sha256`, signs the envelope and streams to a file-like sink in constant memory (archive-format.md §2, §4–6; depends on T026–T029)
- [X] T032 Implement the verifying reader in `apps/api/plane/vault/archive/reader.py` following archive-format.md §3 steps 1–7 in order, with injected `trust_check(signer_key_id, public_key)` and `unlock(envelope)` callbacks, raising typed errors whose codes match rest-api.md "Rejection codes"; no output leaves the private work dir until step 7 passes (depends on T027–T030)
- [X] T033 [P] Implement Vault storage helpers in `apps/api/plane/vault/storage.py` on top of `S3Storage`: unguessable object keys `vault/{workspace_id}/{job_id}/{token_hex(16)}.plvault` (data-model.md: `VaultExportJob.archive_object_key`) and chunk keys (data-model.md: `VaultExportChunk.object_key`), a multipart-upload sink file object (64 MiB parts), streaming reads, `presign_download(key, filename, expires_in ≤ VAULT_DOWNLOAD_LINK_SECONDS)` forcing `attachment`, `presign_import_upload(key, max_bytes)`, delete helpers (FR-008)
- [X] T034 [P] Implement the egress guard in `apps/api/plane/vault/egress/guard.py`: an HTTPS-only wrapper over `plane.utils.url_security.pinned_fetch` that never follows redirects (treats 3xx as failure), applies `VAULT_EGRESS_ALLOWED_HOSTS` from instance configuration as `allowed_hosts`, enforces byte caps and wall-clock deadlines, maps failures to `EgressRefused(reason_code)` / `EgressFailed(reason_code)` without echoing URLs or credentials, and audits `egress_refused` (research R13; FR-030–FR-033)
- [X] T035 Implement DRF permission classes in `apps/api/plane/app/permissions/vault.py`: `VaultFeatureEnabled` (404 when the flag is off), `VaultCanManageExports` (401 anonymous, 404 non-member or object in another workspace, 403 + audit for members without permission) and `VaultWorkspaceAdmin`, all built only on `plane.vault.policy` (rest-api.md "Common rules"; FR-010, FR-015; depends on T019, T020, T022)
- [X] T036 Implement `GET /api/workspaces/{slug}/vault/status/` in `apps/api/plane/app/views/vault/status.py`, create `apps/api/plane/app/urls/vault.py` with it, and register the module in `apps/api/plane/app/urls/__init__.py` (rest-api.md "Status"; returns `200 {"enabled": false}` when off)
- [X] T037 Register `VAULT_ENABLED`, `VAULT_WORKSPACE_ALLOWLIST`, `VAULT_EGRESS_ALLOWED_HOSTS` and `VAULT_MAX_ARCHIVE_BYTES` as instance configuration keys in `apps/api/plane/license/management/commands/configure_instance.py` (research R4; rest-api.md "Instance configuration")

### Frontend and admin scaffolding

- [X] T038 [P] Create `apps/web/services/vault.service.ts` (extends the existing `APIService`) with `getStatus(workspaceSlug)`
- [X] T039 Create the MobX store `apps/web/store/workspace/vault.store.ts` (status loading, per-workspace maps) and register it in `apps/web/store/workspace/index.ts`; document in the file that the store never holds download URLs (research R19; depends on T038)
- [X] T040 [P] Add a Vault page to the admin app at `apps/admin/app/(all)/(dashboard)/vault/page.tsx` (+ form component) editing `VAULT_ENABLED`, `VAULT_WORKSPACE_ALLOWLIST` and `VAULT_MAX_ARCHIVE_BYTES` through the existing instance configuration endpoints; register the route in `apps/admin/app/routes.ts` and the sidebar entry in `apps/admin/hooks/use-sidebar-menu`, using `@makeplane/propel` primitives

**Checkpoint**: Foundation ready. Foundational unit suites (T013–T018) pass.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: Admins (and export-grant holders) start a full, encrypted, signed export of live data only, watch progress, and download through a fresh ≤10-minute link per request. Nobody else can see or download it, and no link, storage key or credential leaks into status, logs or webhooks.

**Independent Test**: quickstart.md "US1". Seed live and soft-deleted issues/pages/comments/attachments, export as Admin, download and decrypt with `vault_decrypt`; no deleted ids appear; Member, Guest, other-workspace Admin and anonymous callers are refused (403/404/401) and audited.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T041 [P] [US1] Exporter registry tests in `apps/api/plane/tests/unit/vault/test_export_registry.py`: every `plane.db` model with a workspace FK is either registered or on the explicit out-of-scope list; registered names equal the archive-format.md §7 v1 list; a grep test fails if `all_objects` appears anywhere under `apps/api/plane/vault/export/` (research R11)
- [X] T042 [P] [US1] Deletion-fidelity contract test in `apps/api/plane/tests/contract/app/vault/test_deletion_fidelity.py`, parametrized over the registry: for each entity seed a live row, a soft-deleted row and a live child under a deleted parent (incl. comments on deleted issues, attachments of deleted pages, archived projects, removed members' data); run the export synchronously, decrypt, assert no deleted id appears anywhere, including inside JSON fields (FR-020–FR-023; SC-003)
- [X] T043 [P] [US1] Lock contract test in `apps/api/plane/tests/contract/app/vault/test_export_lock.py`: 50 concurrent threads POST `…/vault/exports/` → exactly one job and 49 × `409 export_in_progress`; an active job past `lock_expires_at` is swept on creation and by `vault_reap_stale_jobs`; a scheduled active job does not block a manual one (FR-005, FR-006, FR-035; SC-009)
- [X] T044 [P] [US1] Export pipeline tests in `apps/api/plane/tests/contract/app/vault/test_export_pipeline.py`: status transitions follow the data-model.md `VaultExportJob.status` state machine; progress updates; finalize refuses on a missing or hash-mismatched chunk (`chunk_missing`); failure and cancel delete chunks and release the lock; retry resumes from `checkpoint`; the archive object key is under `vault/{workspace_id}/` with a random component; flag off makes the task a no-op (FR-002, FR-006–FR-008)
- [X] T045 [P] [US1] Authorization matrix in `apps/api/plane/tests/contract/app/vault/test_vault_authz_matrix.py` covering status, exports (list/create/get/cancel/delete), download-link, grants and audit-events for Admin, grant holder, Member, Guest, other-workspace Admin and anonymous; 404 for another workspace's job id and when the flag is off; 403s audited as `download_denied` / `job_view_denied`; later stories add their endpoints to this file (FR-010, FR-015; SC-004)
- [X] T046 [P] [US1] No-leak tests in `apps/api/plane/tests/contract/app/vault/test_no_link_leak.py`: job get/list responses contain exactly the rest-api.md `ExportJob` keys; two download-link calls return different URLs and nothing is persisted on any model; `Cache-Control: no-store`; `410 archive_expired` / `409 not_ready`; audit metadata and `caplog` output contain no URL query, storage key or credential; `APITokenLogMiddleware` stores no body for `/vault/` paths (FR-011–FR-013; SC-004)
- [X] T047 [P] [US1] Webhook payload unit test in `apps/api/plane/tests/unit/vault/test_export_webhook.py`: payload key set equals contracts/webhook-export-completed.md exactly (top level and `data`), sent only to active webhooks with `vault_export=True`, header `X-Plane-Event: export`, not sent for failed jobs (FR-014)
- [X] T048 [P] [US1] Performance benchmark in `apps/api/plane/tests/contract/app/vault/test_export_performance.py` marked `slow`: seed 100k issues with comments and attachments, export, assert < 20 minutes and bounded worker memory (SC-001)

### Implementation for User Story 1

- [X] T049 [US1] Implement atomic job creation in `apps/api/plane/vault/export/locks.py`: `create_export_job(workspace, trigger, initiated_by, schedule=None, transfer_secret=None)` that, in one transaction, fails expired active jobs for that workspace/trigger (`failure_code="timed_out"`), inserts the job with `lock_expires_at` and maps `IntegrityError` on `vault_export_one_active_per_trigger` to `ExportInProgress(job_id)` (data-model.md: `VaultExportJob.lock_expires_at`, `VaultExportJob.trigger`, `VaultExportJob.status`, `VaultExportJob.has_transfer_wrap`); `release(job, status, failure_code)` (research R10)
- [X] T050 [US1] Implement the exporter base class and registry in `apps/api/plane/vault/export/registry.py`: `Exporter` declares `name`, `model`, `fields`, `parent_filters`, `queryset(workspace)` starting from `Model.objects` only; `register()`, `all_exporters()` in topological (FK dependency) order, and `OUT_OF_SCOPE_MODELS` with a reason for each (research R11)
- [X] T051 [US1] Implement one exporter per v1 entity (archive-format.md §7 list, 32 entities) in `apps/api/plane/vault/export/entities.py` with explicit parent-liveness filters (e.g. comments: `issue__deleted_at__isnull=True, project__deleted_at__isnull=True, project__archived_at__isnull=True`; page attachments: `page__deleted_at__isnull=True`; removed members' data excluded per product rules), user references emitted as `member_ref` into `workspace_member` (with `email`, `email_verified`, `display_name`, `role`, `sso_subject_hint`), and the `roles` section data (`workspace_roles`, empty `custom_roles`, `export_grants`) (FR-003, FR-020–FR-022; research R3, R11; depends on T050)
- [X] T052 [US1] Implement chunking in `apps/api/plane/vault/export/chunker.py`: keyset-paginated `.values(*fields).order_by("id").iterator(chunk_size=2000)` in `VAULT_CHUNK_ROWS` chunks written as gzipped JSONL to storage, recording `VaultExportChunk` rows (data-model.md: `VaultExportChunk.entity`, `VaultExportChunk.seq`, `VaultExportChunk.object_key`, `VaultExportChunk.row_count`, `VaultExportChunk.sha256`) and updating `VaultExportJob.checkpoint` and `VaultExportJob.progress` (data-model.md) after each chunk (FR-007; depends on T051)
- [X] T053 [P] [US1] Implement asset streaming in `apps/api/plane/vault/export/assets.py`: iterate live `FileAsset` rows of this workspace (respecting parent liveness), stream bytes from storage as `assets/{asset_id}` entries and produce the manifest `assets[]` items with `label` as display name only (archive-format.md §6; research R11)
- [X] T054 [US1] Implement finalize in `apps/api/plane/vault/export/finalize.py`: verify every expected chunk exists with matching SHA-256, build the manifest (archive-format.md §6), stream chunks and assets through `archive.writer` into the multipart sink at a key from `storage.py`, set `VaultExportJob.archive_object_key`, `VaultExportJob.size_bytes`, `VaultExportJob.archive_id`, `VaultExportJob.expires_at` (manual default 30 days) and `VaultExportJob.finished_at` (data-model.md), then hard-delete chunk rows/objects; on any failure delete chunks and partial uploads and set a closed `VaultExportJob.failure_code` with a scrubbed `VaultExportJob.failure_message` (data-model.md) (FR-004, FR-007, FR-008; depends on T031, T033, T052, T053)
- [X] T055 [US1] Implement Celery tasks `vault_export_run` and `vault_export_finalize` in `apps/api/plane/bgtasks/vault_export_task.py`: re-check the flag at start, `time_limit = VAULT_MAX_JOB_SECONDS`, `queued → running → assembling → completed|failed` transitions, release the lock in every terminal path, audit `export_completed` / `export_failed`, and on completion enqueue the webhook task (T061) (FR-002, FR-006; depends on T049, T054)
- [X] T056 [US1] Implement `vault_reap_stale_jobs` (fail active jobs past `lock_expires_at` and clean their chunks) and `vault_expire_archives` (delete archive objects past `expires_at`, set status `expired`, clear `archive_object_key`, audit `archive_expired`) in `apps/api/plane/bgtasks/vault_maintenance_task.py`; add beat entries (reap every 5 min, expire hourly) to `apps/api/plane/celery.py` and the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` (FR-006, FR-027; data-model.md `VaultExportJob` state machine)
- [X] T057 [US1] Create allow-listed serializers in `apps/api/plane/app/serializers/vault.py`: `VaultExportJobSerializer` emitting exactly the rest-api.md `ExportJob` fields (never `archive_object_key`, `checkpoint`, `lock_expires_at`), `VaultExportGrantSerializer`, `VaultAuditEventSerializer`; validate `transfer_secret` length 16..1024 write-only
- [X] T058 [US1] Implement export views in `apps/api/plane/app/views/vault/exports.py`: `POST`/`GET …/vault/exports/` (create via `locks.create_export_job`, `409 export_in_progress` with `job_id`, audit `export_started`, cursor pagination newest first), `GET`/`DELETE …/exports/{job_id}/` (delete is admin-only; deletes the object, job → `expired`), `POST …/exports/{job_id}/cancel/`; all lookups `filter(workspace__slug=slug, id=…)` (rest-api.md "Export jobs"; FR-001, FR-002, FR-005, FR-015; depends on T035, T049, T055, T057)
- [X] T059 [US1] Implement `POST …/vault/exports/{job_id}/download-link/` in `apps/api/plane/app/views/vault/download_link.py`: re-check policy on every call, `409 not_ready` / `410 archive_expired`, mint a fresh presigned GET via `storage.presign_download` (≤ 600 s, attachment, filename `plane-<slug>-<date>.plvault`), persist nothing, respond with `Cache-Control: no-store`, audit `download_link_issued` / `download_denied` without the URL (rest-api.md; FR-011–FR-013; research R6)
- [X] T060 [US1] Implement grants views in `apps/api/plane/app/views/vault/grants.py` (admin-only list/create/delete; `400 member_not_eligible` for Guests or inactive members per data-model.md `VaultExportGrant.member`; revoke = soft delete; audit `export_grant_added` / `export_grant_removed`) and audit-events list in `apps/api/plane/app/views/vault/audit.py` (authorized, `?action=` filter, cursor pagination); register all US1 routes in `apps/api/plane/app/urls/vault.py` (rest-api.md "Export grants", "Audit")
- [X] T061 [P] [US1] Implement the `export.completed` webhook in `apps/api/plane/bgtasks/vault_webhook_task.py`: build the payload from a fixed allow-list exactly matching contracts/webhook-export-completed.md and deliver via the existing `webhook_send_task` to active webhooks with `vault_export=True` (research R18; FR-014)
- [X] T062 [P] [US1] Expose `vault_export` (data-model.md: `Webhook.vault_export`) in the webhook serializer in `apps/api/plane/app/serializers/webhook.py`
- [X] T063 [P] [US1] Skip request/response body persistence for any path containing `/vault/` in `APITokenLogMiddleware` in `apps/api/plane/middleware/logger.py` (research R6, defence in depth)
- [X] T064 [P] [US1] Implement the offline decrypt command in `apps/api/plane/db/management/commands/vault_decrypt.py` (`--in`, `--secret-file`, `--out`): verifies signature and ciphertext hash, unwraps via the transfer wrap only, safe-extracts and decompresses `data/*` without database access (research R8; quickstart.md US1 step 6)
- [X] T065 [P] [US1] Add `vault_export` to the web webhook types in `packages/types/src` (webhook type file) and an "Export" event toggle in `apps/web/components/web-hooks/form/individual-event-options.tsx` and `apps/web/components/web-hooks/utils.ts`
- [X] T066 [US1] Extend `apps/web/services/vault.service.ts` with `listExports`, `getExport`, `createExport`, `cancelExport`, `deleteExport`, `createDownloadLink`, `listGrants`, `createGrant`, `deleteGrant`, `listAuditEvents`, and `apps/web/store/workspace/vault.store.ts` with export jobs (polling while active), grants and audit events; the download action calls `createDownloadLink` and navigates to the URL immediately without putting it in observable state (research R19)
- [X] T067 [US1] Add the "Backup & migration" settings route `:workspaceSlug/settings/backups` in `apps/web/app/routes/core.ts`, create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/backups/page.tsx` and `header.tsx`, and add the nav item in `packages/constants/src/settings/workspace.ts` shown only when status reports `enabled` and `can_manage_exports`
- [X] T068 [US1] Build the export UI in `apps/web/components/vault/`: `export-panel.tsx` (Export now, optional transfer secret with the FR-073 "unrecoverable if both are lost" warning, `export_in_progress` message), `export-job-list.tsx` (status, progress, expiry, delivery status), `download-button.tsx`, `export-grants.tsx` (admin only) and `audit-list.tsx`, using `@makeplane/propel` primitives and `@plane/blocks` composites (FR-002, FR-073)
- [X] T069 [US1] Add all US1 strings under `vault.*` in `packages/i18n/src/locales/en/workspace-settings.json` and the same keys in every other locale's `workspace-settings.json` using the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Scheduled backups with retention to a customer-owned destination (Priority: P2)

**Goal**: Admins configure an at-most-hourly backup schedule with 1–365 day retention and an optional S3 / GCS / S3-compatible / HTTPS destination. All destination traffic goes through the egress guard on save and on use. Failed deliveries keep the archive and notify admins.

**Independent Test**: quickstart.md "US2". `*/10 * * * *` is rejected with `min_interval_minutes: 60`; non-public destinations are refused on save and on use; dispatching runs a scheduled job that delivers to an allow-listed MinIO; a revoked key yields `delivery_failed` while the archive stays downloadable; the flag off pauses schedules without deleting them.

**Depends on**: US1 export engine (T049–T056).

### Tests for User Story 2 ⚠️ (write first, must fail)

- [X] T070 [P] [US2] Schedule validation unit tests in `apps/api/plane/tests/unit/vault/test_schedule.py`: `0 2 * * *` and `0 * * * *` accepted; `*/10 * * * *`, `0,30 * * * *` and `* * * * *` → `schedule_too_frequent`; malformed cron → `invalid_cron`; unknown timezone; retention 0/366 rejected and default 30; `next_run_at` across DST in the schedule's zone (data-model.md: `VaultBackupSchedule.cron`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.next_run_at`; FR-026)
- [X] T071 [P] [US2] botocore hook unit tests in `apps/api/plane/tests/unit/vault/test_boto_pinned.py`: PutObject, multipart (create/upload part/complete/abort), HeadBucket and DeleteObject all go through `pinned_fetch` (no botocore socket opened); 301/307 not followed; non-HTTPS endpoint refused; SigV4 Host header preserved (research R13; plan.md Risks)
- [X] T072 [P] [US2] Destination contract tests in `apps/api/plane/tests/contract/app/vault/test_vault_destinations.py`: for every kind, endpoints resolving to 169.254.169.254, `127.0.0.1.nip.io`, `[::ffff:10.0.0.1]` and a 302 to an internal address → `422 egress_refused` + audit; credentials never returned (only `credentials_hint`) and absent from errors, logs and audit; changing `kind`/`endpoint_url`/`bucket` without credentials → `400 credentials_required`; `path_prefix` with `..` or leading `/` rejected; `…/destination/check/` re-runs the guard (FR-028–FR-033)
- [X] T073 [P] [US2] Dispatch and delivery contract tests in `apps/api/plane/tests/contract/app/vault/test_backup_schedule.py`: due schedule produces a `scheduled` job and advances `next_run_at`; concurrent dispatchers claim once (`skip_locked`); paused, flag-off and deleted-workspace schedules only advance (no job, row kept); a manual export does not block a scheduled run or vice versa; successful delivery sets `delivery_status=delivered`; a failing destination after 3 retries sets `delivery_status=failed`, schedule `last_run_status=delivery_failed`, keeps the archive downloadable, notifies admins and audits `delivery_failed`; retention expiry deletes the stored archive and audits; schedule transfer secret adds a transfer wrap to scheduled archives (FR-025–FR-027, FR-034, FR-035, FR-072, FR-082)
- [X] T074 [US2] Add schedule and destination endpoints to the authorization matrix in `apps/api/plane/tests/contract/app/vault/test_vault_authz_matrix.py` (admin-only; grant holders get 403)

### Implementation for User Story 2

- [X] T075 [P] [US2] Implement `apps/api/plane/vault/schedule.py`: `validate_cron(expr)` with `celery.schedules.crontab` (expanded minute set must have exactly one value), `validate_timezone(name)`, `compute_next_run(cron, tz, after)` returning UTC, raising the rest-api.md error codes (data-model.md: `VaultBackupSchedule.cron`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.next_run_at`; research R14)
- [X] T076 [US2] Add `VaultBackupSchedule.clean()` (cron, timezone, `retention_days` per data-model.md `VaultBackupSchedule.retention_days`) and `VaultBackupDestination.clean()` (kind-dependent requirements for data-model.md `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.bucket`, `VaultBackupDestination.path_prefix`) in `apps/api/plane/db/models/vault.py` (no schema change; depends on T075)
- [X] T077 [P] [US2] Implement the botocore `before-send` hook in `apps/api/plane/vault/egress/boto_pinned.py` converting `AWSPreparedRequest` into a guarded `pinned_fetch` call and returning an `AWSResponse`; `make_s3_client(endpoint_url, region, credentials, path_style)` registers it (research R13)
- [X] T078 [US2] Implement `apps/api/plane/vault/egress/destinations.py`: credential encryption under the workspace key with AAD = destination id and hint generation (data-model.md: `VaultBackupDestination.credentials_ciphertext`, `VaultBackupDestination.credentials_hint`); endpoint resolution per kind (data-model.md: `VaultBackupDestination.kind`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.region`; GCS via `https://storage.googleapis.com` S3-interop); `check(destination)` (HeadBucket, or HEAD/OPTIONS for HTTPS) updating `VaultBackupDestination.last_check_at` / `VaultBackupDestination.last_check_status` (data-model.md); `deliver(destination, archive_stream, name)` with multipart for buckets under `VaultBackupDestination.path_prefix` (data-model.md) and streamed HTTPS PUT with the auth header; errors mapped to reason codes only (FR-028–FR-032; depends on T034, T077)
- [X] T079 [US2] Extend `apps/api/plane/vault/export/locks.py` and `apps/api/plane/vault/export/finalize.py` for scheduled runs: `expires_at` from the schedule's retention, transfer wrap from the schedule's stored derived key (data-model.md: `VaultBackupSchedule.transfer_key_wrapped`, `VaultBackupSchedule.transfer_salt / transfer_kdf_params`), `delivery_status` set to `pending` when a destination exists, else `not_applicable` (data-model.md: `VaultExportJob.delivery_status`)
- [X] T080 [US2] Implement `vault_dispatch_due_backups` (every minute; `select_for_update(skip_locked=True)` on due, live schedules of live workspaces; creates the scheduled job via `locks.create_export_job`; flag off or paused → only advance `next_run_at`) and `vault_deliver_backup` (3 retries with backoff; on final failure keep the archive, set `delivery_status=failed` and `VaultBackupSchedule.last_run_status` (data-model.md), notify admins, audit) in `apps/api/plane/bgtasks/vault_schedule_task.py`; enqueue delivery from `vault_export_finalize` in `apps/api/plane/bgtasks/vault_export_task.py`; add the beat entry in `apps/api/plane/celery.py` and `CELERY_IMPORTS` (research R14; FR-034, FR-035, FR-082; depends on T078, T079)
- [X] T081 [P] [US2] Add the delivery-failure admin notification: email template `apps/api/templates/emails/vault/delivery_failed.html` and a send helper in `apps/api/plane/bgtasks/vault_schedule_task.py` following the existing email task pattern, with no credentials, endpoints or storage keys in the content (FR-034)
- [X] T082 [US2] Add `VaultScheduleSerializer` and `VaultDestinationSerializer` to `apps/api/plane/app/serializers/vault.py` with write-only `credentials` and `transfer_secret`, `clear_transfer_secret`, output shapes exactly as rest-api.md `Schedule` / `Destination` (FR-029)
- [X] T083 [US2] Implement admin-only views in `apps/api/plane/app/views/vault/schedule.py` (`GET`/`PUT`/`DELETE …/vault/schedule/`; PUT recomputes `next_run_at`, stores only the derived transfer key, audits `schedule_created/updated/paused/deleted`) and `apps/api/plane/app/views/vault/destination.py` (`PUT …/schedule/destination/` runs the egress guard and a connectivity check before saving, requires re-entered credentials when kind/endpoint/bucket change; `POST …/destination/check/`; `DELETE`; audits `destination_saved/deleted/checked`, `egress_refused`); register routes in `apps/api/plane/app/urls/vault.py` (rest-api.md "Backup schedule", "Destination"; depends on T076, T078, T082)
- [X] T084 [P] [US2] Add the "Allowed egress hosts" (`VAULT_EGRESS_ALLOWED_HOSTS`) field to the admin Vault page in `apps/admin/app/(all)/(dashboard)/vault/` (FR-033; operators only)
- [X] T085 [US2] Extend `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with schedule and destination CRUD and connectivity check
- [X] T086 [US2] Build `apps/web/components/vault/schedule-form.tsx` (cron presets plus custom cron, timezone, retention 1–365, pause, recovery secret with the FR-073 warning, server error messages incl. minimum interval) and `apps/web/components/vault/destination-form.tsx` (kind-specific fields, write-only credentials, masked hint, last check status, re-enter credentials on endpoint change) and add them to the backups page
- [X] T087 [US2] Add US2 strings to `packages/i18n/src/locales/*/workspace-settings.json` for every locale using the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Clone a template workspace into a new workspace (Priority: P2)

**Goal**: A user allowed to create workspaces uploads an archive and clones it into a new workspace with new ids. The cloner becomes Admin, archived members become capped pending invitations, assets come only from archive bytes, and a failed clone leaves nothing behind.

**Independent Test**: quickstart.md "US3". Export a seeded workspace, clone with slug `acme-copy`; content matches with new ids, attachments open, members are pending invitations with role ≤ cloner's; slug `acme` → `409 slug_taken`; a hostile archive with foreign asset labels is rejected and copies nothing.

**Depends on**: US1 (to produce archives in tests). Shares the import pipeline with US4–US6.

### Tests for User Story 3 ⚠️ (write first, must fail)

- [X] T088 [P] [US3] Import verification tests in `apps/api/plane/tests/contract/app/vault/test_archive_integrity.py`: every `make_hostile_archive` variant (byte flipped in header/envelope/segment/manifest/transform block, truncated, extra entry, missing entry, unsafe tar entry, foreign signer, newer `schema_version`) fails with the contract code and DB row counts and storage outside the work dir are unchanged; same-instance archive of workspace A imported by a non-authorized caller without the transfer secret → `decrypt_not_authorized`; with the secret it proceeds (FR-042, FR-050–FR-054; SC-006)
- [X] T089 [P] [US3] Round-trip fidelity test in `apps/api/plane/tests/contract/app/vault/test_roundtrip_clone.py`: export → clone → diff live content and relationships over every registered entity with an id map, 0 differences; all ids new; deleted rows injected into the archive are dropped and counted (FR-024, FR-040; SC-002)
- [X] T090 [P] [US3] Member and role tests in `apps/api/plane/tests/contract/app/vault/test_import_members.py`: only `WorkspaceMemberInvite`s created, no active membership without acceptance; invite role = `min(archived, importer)` and never Owner; matching uses verified email only (unverified email and SSO-subject-only members skipped and reported); deactivated user still invited; project roles applied from `VaultMemberIntent` on acceptance and capped against the inviter's current role; archived export grants not recreated and listed in `permissions_reduced` (FR-044–FR-047; SC-008)
- [X] T091 [P] [US3] Hostile asset and reference tests in `apps/api/plane/tests/contract/app/vault/test_import_assets_refs.py`: manifest `assets[].label` set to another workspace's storage key is ignored and never read; destination keys are system-chosen under the target; an FK pointing outside the archive inventory → `reference_outside_archive` (FR-043, FR-048)
- [X] T092 [P] [US3] Clone lifecycle tests in `apps/api/plane/tests/contract/app/vault/test_clone_lifecycle.py`: failure during writing rolls back the workspace and compensating task deletes uploaded assets; `409 slug_taken` and reserved slugs; concurrent clones of the same slug → one `409 import_in_progress`; `DISABLE_WORKSPACE_CREATION` honoured; upload presigned POST uses the system key with a size cap; the import report is present in every terminal state; a non-empty `transforms` block is rejected with `transform_invalid` (FR-041, FR-049, FR-083)
- [X] T093 [US3] Add clone import endpoints (create, start, get, list) to `apps/api/plane/tests/contract/app/vault/test_vault_authz_matrix.py` (initiator sees own clones only)

### Implementation for User Story 3

- [X] T094 [P] [US3] Implement `unlock_archive(envelope, initiator, transfer_secret)` in `apps/api/plane/vault/importer/unlock.py`, the only caller of `KeyProvider.unwrap` for imports: the `workspace` wrap only if this instance produced it and `can_manage_exports(initiator, source_workspace_from_signed_envelope)` passes; otherwise the `transfer` wrap; sets `VaultImportJob.authorized_via` and `VaultImportJob.source_workspace_id / source_instance_id` (data-model.md) (research R9; FR-042)
- [X] T095 [P] [US3] Implement `apps/api/plane/vault/importer/validate.py`: `schema_version` support (`upgrade_required`), per-entity row schemas from the exporter registry, drop rows with non-null `deleted_at` and count them, reject any non-empty `manifest.transforms` with `transform_invalid` (replaced in US6, decision 3), collect at most 1,000 errors in data-model.md `VaultImportJob.validation_errors` format (FR-024, FR-054, FR-061)
- [X] T096 [P] [US3] Implement reference closure in `apps/api/plane/vault/importer/references.py`: every FK value must be null or an id in the archive inventory; workspace/project FKs are never read from the archive (research R15; FR-043)
- [X] T097 [P] [US3] Implement `apps/api/plane/vault/importer/members.py`: match archived `workspace_member` rows by case-insensitive `User.email` with `is_email_verified=True` only; create capped `WorkspaceMemberInvite`s via `policy.role_cap`, sending through the existing `workspace_invitation` task; leave existing pending invites unchanged; store `VaultMemberIntent` rows (data-model.md: `VaultMemberIntent.invite`, `VaultMemberIntent.email`, `VaultMemberIntent.project_roles`, `VaultMemberIntent.sso_subject_hint`); map user references to active target members or fall back to the importer / drop and count; audit `member_invited` and `permissions_reduced` (FR-044–FR-047; research R3, R15)
- [X] T098 [US3] Apply `VaultMemberIntent` project roles (capped again against the inviter's current role) and delete the intent when an invite is accepted, in every accept path in `apps/api/plane/app/views/workspace/invite.py` (`WorkspaceJoinEndpoint` and `UserWorkspaceInvitationsViewSet`); delete intents when the invite is deleted (data-model.md `VaultMemberIntent`; depends on T097)
- [X] T099 [P] [US3] Implement `apps/api/plane/vault/importer/assets.py`: upload bytes only from verified `assets/<uuid>` work-dir entries to system-chosen keys `{target_workspace_id}/{new_asset_id}`, create `FileAsset` rows, track uploaded keys for compensation; never read any manifest field as a storage path (FR-048)
- [X] T100 [P] [US3] Implement the report builder in `apps/api/plane/vault/importer/report.py` producing data-model.md `VaultImportJob.report` (entities, conflicts, members, permissions_reduced, user_refs, transforms) in every terminal state (FR-083)
- [X] T101 [US3] Implement the clone writer in `apps/api/plane/vault/importer/writer.py`: one `transaction.atomic()` with raised `SET LOCAL statement_timeout`; create the `Workspace` (data-model.md: `VaultImportJob.clone_name / clone_slug`) and the importer's Admin `WorkspaceMember`; id map with new UUIDs; `bulk_create` per entity in registry topological order with workspace/project FKs from the target; `external_source="plane_vault"` / `external_id` where available; set `VaultImportJob.workspace` (data-model.md) inside the transaction (research R15; FR-040, FR-043, FR-049; depends on T096, T097, T099)
- [X] T102 [US3] Implement the staged pipeline in `apps/api/plane/vault/importer/pipeline.py`: `fetching → verifying → validating → writing` recorded in data-model.md `VaultImportJob.stage` and `VaultImportJob.status`; uses `archive.reader` with a trust check (own signing keys, or transfer secret supplied) and `unlock_archive`; writes `VaultImportJob.signer_key_id` (data-model.md); no write before verification and validation succeed; cleans the work dir; audits `import_started/completed/failed/rejected` (contracts/archive-format.md §3; depends on T032, T094–T101)
- [X] T103 [US3] Implement `vault_import_run` (time limit, lock expiry per data-model.md `VaultImportJob.lock_expires_at`, flag re-check) and `vault_import_cleanup_assets` (compensating deletion after rollback) in `apps/api/plane/bgtasks/vault_import_task.py`; extend `vault_reap_stale_jobs` in `apps/api/plane/bgtasks/vault_maintenance_task.py` to fail expired import jobs (depends on T102)
- [X] T104 [US3] Add `VaultImportJobSerializer` (rest-api.md `ImportJob` shape; never the source object key or full URL) and the import create serializer to `apps/api/plane/app/serializers/vault.py`
- [X] T105 [US3] Implement clone import views in `apps/api/plane/app/views/vault/imports.py`: `POST /api/vault/imports/` (mode `clone`, upload source; workspace-creation permission and `DISABLE_WORKSPACE_CREATION`; slug validation against existing and reserved slugs → `409 slug_taken`; partial-unique violation → `409 import_in_progress`; returns a presigned POST for the system key per data-model.md `VaultImportJob.source_object_key` with `content-length-range` ≤ `VAULT_MAX_ARCHIVE_BYTES`), `POST …/imports/{id}/start/` (object exists and size ≤ cap), `GET …/imports/{id}/`, `GET …/imports/`; register non-workspace routes in `apps/api/plane/app/urls/vault.py` (rest-api.md "Imports"; depends on T103, T104)
- [X] T106 [US3] Extend `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with clone import create/upload/start/poll
- [X] T107 [US3] Build `apps/web/components/vault/clone-modal.tsx` ("Clone into new workspace": name, slug, file upload to the presigned POST, optional transfer secret, progress, report view with invited/skipped members and reduced permissions, failure reason) and add it to the backups page
- [X] T108 [US3] Add US3 strings to `packages/i18n/src/locales/*/workspace-settings.json` for every locale using the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1, US2 and US3 work independently.

---

## Phase 6: User Story 4 - Migrate a workspace between instances (Priority: P3)

**Goal**: An Admin of an existing target workspace imports a signed archive from this or a trusted instance (or with the transfer secret), preserving ids. Any id that already exists stops the import before writing.

**Independent Test**: quickstart.md "US4". Register instance 1's public key (or supply the secret) on instance 2, migrate into an empty workspace, ids preserved and references resolve; re-running yields `id_conflict` with the target unchanged; a modified manifest is rejected before any write; non-admins are denied.

**Depends on**: US3 import pipeline (T094–T103).

### Tests for User Story 4 ⚠️ (write first, must fail)

- [X] T109 [P] [US4] Migrate conflict tests in `apps/api/plane/tests/contract/app/vault/test_migrate_conflicts.py`: archive ids that exist anywhere (other workspace, the target, or soft-deleted rows) → `id_conflict` listing up to 1,000 ids plus a total, nothing written; transforms cannot target identifiers or FKs in migrate mode (FR-043, FR-067)
- [X] T110 [P] [US4] Migrate round-trip tests in `apps/api/plane/tests/contract/app/vault/test_migrate_roundtrip.py`: ids preserved, relations/links resolve, no row outside the target workspace created, changed or deleted (row counts per workspace before/after), members become capped invitations; failed migrate leaves the target unchanged; a second concurrent migrate into the same target → `409 import_in_progress` (FR-040, FR-043, FR-049)
- [X] T111 [P] [US4] Trusted source tests in `apps/api/plane/tests/contract/app/vault/test_trusted_sources.py`: archive from an unknown signer → `untrusted_source`; accepted after registering its key at workspace level or instance level; accepted with transfer secret and no registration; workspace trust does not apply to other workspaces; instance-identity endpoint returns this instance's key (FR-052)
- [X] T112 [US4] Add migrate import, trusted-source and instance-identity endpoints to `apps/api/plane/tests/contract/app/vault/test_vault_authz_matrix.py` (non-admin migrate denied; instance endpoints only for instance admins)

### Implementation for User Story 4

- [X] T113 [P] [US4] Implement the migrate conflict check in `apps/api/plane/vault/importer/conflicts.py`: one query per entity over `all_objects` for archive ids; any hit is a conflict (allowed only in `plane/vault/importer/`, not in `export/`) (research R15; FR-043)
- [X] T114 [US4] Add migrate mode to `apps/api/plane/vault/importer/writer.py` (preserve archive ids, workspace/project FKs always from the target, create-only, no clone workspace creation) and call `conflicts.py` from the validating stage in `apps/api/plane/vault/importer/pipeline.py` (depends on T113)
- [X] T115 [US4] Extend the trust check in `apps/api/plane/vault/importer/pipeline.py` to accept signers registered in `VaultTrustedSource` for the target workspace or instance-wide (data-model.md: `VaultTrustedSource.workspace`, `VaultTrustedSource.signer_key_id`, `VaultTrustedSource.public_key`), verifying that `key_id` equals the SHA-256 of the public key (archive-format.md §3 step 2)
- [X] T116 [US4] Implement `POST /api/workspaces/{slug}/vault/imports/` (admin-only, mode `migrate`, upload source) and workspace-scoped get/list/start in `apps/api/plane/app/views/vault/imports.py`; register the routes in `apps/api/plane/app/urls/vault.py` (rest-api.md "Imports"; FR-041)
- [X] T117 [P] [US4] Implement workspace trusted sources (admin-only `GET`/`POST`/`DELETE …/vault/trusted-sources/`, storing the fingerprint per data-model.md `VaultTrustedSource.signer_key_id` and `VaultTrustedSource.label`, audit `trusted_source_added/removed`) and `GET …/vault/instance-identity/` in `apps/api/plane/app/views/vault/trusted_sources.py`; register them in `apps/api/plane/app/urls/vault.py`
- [X] T118 [P] [US4] Implement instance-wide trusted sources (`GET`/`POST`/`DELETE /api/instances/vault/trusted-sources/`, instance admins only, `VaultTrustedSource.workspace` = null per data-model.md) in `apps/api/plane/license/api/views/vault.py` and register them in `apps/api/plane/license/urls.py`
- [X] T119 [P] [US4] Add a "Trusted instances" section to the admin Vault page in `apps/admin/app/(all)/(dashboard)/vault/`
- [X] T120 [US4] Extend `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with migrate imports, trusted sources and instance identity
- [X] T121 [US4] Build `apps/web/components/vault/import-wizard.tsx` (migrate into this workspace: upload, transfer secret, progress, validation errors, conflicts, report) and `apps/web/components/vault/trusted-sources.tsx` (list/add/remove, show this instance's identity to copy) and add them to the backups page
- [X] T122 [US4] Add US4 strings to `packages/i18n/src/locales/*/workspace-settings.json` for every locale using the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Cross-instance migration works on top of US3.

---

## Phase 7: User Story 5 - Restore from a URL (Priority: P3)

**Goal**: Admins start a clone or migrate by giving a public HTTPS URL. Only guarded, size-capped, time-limited, rate-limited fetches go through.

**Independent Test**: quickstart.md "US5". A public HTTPS URL imports; `http://`, private-resolving and redirecting URLs are refused and audited; oversized or stalling sources fail with a clear reason; the sixth attempt within an hour returns `429 rate_limited`.

**Depends on**: US3 import pipeline (clone path) and the Foundational egress guard. The migrate path also needs US4.

### Tests for User Story 5 ⚠️ (write first, must fail)

- [X] T123 [P] [US5] Restore-from-URL contract tests in `apps/api/plane/tests/contract/app/vault/test_restore_from_url.py`: `http://` → `400 https_required`; URLs resolving (directly, via DNS rebinding mock, or via redirect) to non-public addresses → `400 egress_refused` + audit; oversized `Content-Length` and oversized streamed body → `archive_too_large`; stalled read → timeout failure; 6th attempt per workspace (migrate) or per user (clone) within an hour → `429 rate_limited` with `retry_after`; only the host is stored (data-model.md `VaultImportJob.source_url_host`); a valid URL proceeds through the normal verification (FR-030, FR-080; SC-005)

### Implementation for User Story 5

- [X] T124 [P] [US5] Implement `fetch_archive(url, sink, max_bytes)` in `apps/api/plane/vault/egress/fetch.py` on the egress guard: HTTPS only, no redirects, connect/read timeouts 10 s/60 s, total deadline 2 h, rejects a larger `Content-Length` up front and stops streaming at the cap (research R17)
- [X] T125 [P] [US5] Implement `VaultRestoreUrlThrottle(SimpleRateThrottle)` in `apps/api/plane/throttles/vault.py` keyed on workspace id (migrate) or user id (clone), scope `vault_restore_url`, and add `"vault_restore_url": "5/hour"` to `DEFAULT_THROTTLE_RATES` in `apps/api/plane/settings/common.py` (FR-080)
- [X] T126 [US5] Accept `source.kind = "url"` in the clone and migrate create views in `apps/api/plane/app/views/vault/imports.py` (guard pre-check on create, throttle applied only to URL sources, store host only in data-model.md `VaultImportJob.source_url_host`, `202` response) and implement the URL `fetching` stage in `apps/api/plane/vault/importer/pipeline.py` streaming into the system-chosen source key (depends on T124, T125)
- [X] T127 [US5] Add the "From URL" source option to `apps/web/components/vault/clone-modal.tsx` and `apps/web/components/vault/import-wizard.tsx`, and the corresponding service/store method changes in `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts`
- [X] T128 [US5] Add US5 strings to `packages/i18n/src/locales/*/workspace-settings.json` for every locale using the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: Restore from URL works for clone (and migrate when US4 is present).

---

## Phase 8: User Story 6 - Apply transforms across schema versions safely (Priority: P3)

**Goal**: The importer applies the six declarative transform operations from the signed manifest, never evaluating archive-supplied code, and rejects every malicious directive at validation, before any write.

**Independent Test**: quickstart.md "US6". A fixture using all six operations imports with the expected values; every fixture in the malicious corpus fails with `transform_invalid` naming the directive path, and the DB is unchanged.

**Depends on**: US3 import pipeline. Replaces the fail-closed placeholder from T095.

### Tests for User Story 6 ⚠️ (write first, must fail)

- [X] T129 [P] [US6] Transform validation unit tests in `apps/api/plane/tests/unit/vault/test_transform_validation.py` covering every item of the contracts/transform-dsl.md "Required test corpus" plus unknown keys/ops, malformed args, index ≥ `len(fields)`, > 500 directives, > 256 enum entries, > 8 call args, and protected targets; each rejected with a precise path such as `directives[3].args.template` (FR-060–FR-065, FR-067; SC-007)
- [X] T130 [P] [US6] Transform interpreter unit tests in `apps/api/plane/tests/unit/vault/test_transform_interpreter.py`: expected results for `remap_enum` (with/without default), `rename_field`, `set_order` (both forms, clamping), `template` (escapes, null values, output cap), `lookup` (FK following inside archive data only, depth 4), `call` (built-ins and nested custom helpers with `$param` and `{"result": true}`); per-record budget (64 ops / 50 ms) and per-import budget → `budget_exceeded`; a grep test that `eval`, `exec`, `compile`, `.format(`, `%`-formatting, `attrgetter` and `getattr` do not appear in `apps/api/plane/vault/transforms/` (FR-066; transform-dsl.md "Non-goals")
- [X] T131 [P] [US6] Import-with-transforms contract test in `apps/api/plane/tests/contract/app/vault/test_import_transforms.py`: archives built with `make_archive` carrying a valid all-operations block import with expected values and `report.transforms.applied`; each malicious corpus block fails with `validation_errors[0].code = transform_invalid` and DB row counts unchanged (US6 acceptance scenarios 1–4)

### Implementation for User Story 6

- [X] T132 [P] [US6] Implement the `set_order` parser/evaluator in `apps/api/plane/vault/transforms/order.py` (dict form or the full-string regex from transform-dsl.md; `|n| ≤ 1e9`; NaN/Inf rejected; result clamped to the `sort_order` range)
- [X] T133 [P] [US6] Implement the template parser/renderer in `apps/api/plane/vault/transforms/template.py` (only `{0}`–`{9}` and `{{`/`}}`; values must be `str`/`None`; template ≤ 2,000 chars, output ≤ 10,000 chars; no `str.format`)
- [X] T134 [P] [US6] Implement path resolution in `apps/api/plane/vault/transforms/lookup.py` over plain dicts of archived rows (segment regex, no leading `_`, depth ≤ 4, FK ids followed only into rows of the same archive, protected `workspace_member` fields refused)
- [X] T135 [P] [US6] Implement budgets in `apps/api/plane/vault/transforms/budget.py` (per-record operation count and `time.thread_time()` CPU limit, per-import wall-clock limit, raising `BudgetExceeded`)
- [X] T136 [US6] Implement helpers in `apps/api/plane/vault/transforms/helpers.py`: built-ins `slugify`, `now` (UTC), `uuid`; custom helper definitions (≤ 32 helpers, ≤ 16 steps, ≤ 4 KiB each, nesting depth ≤ 4) with a DFS call-graph cycle check
- [X] T137 [US6] Implement the strict validator in `apps/api/plane/vault/transforms/schema.py`: closed key sets, typed args per operation, known entities and valid target names, protected targets (incl. any FK field in migrate mode), all limits from contracts/transform-dsl.md, returning errors with directive paths (depends on T132–T134, T136)
- [X] T138 [US6] Implement the interpreter in `apps/api/plane/vault/transforms/interpreter.py` applying directives in order per entity file group (computing `position`), evaluating `Value` forms, enforcing budgets (depends on T135–T137)
- [X] T139 [US6] Replace the fail-closed placeholder in `apps/api/plane/vault/importer/validate.py` with `transforms.schema` validation (mode-aware), apply transforms in `apps/api/plane/vault/importer/pipeline.py` after validation and before reference closure and writing, and record `report.transforms.applied` via `apps/api/plane/vault/importer/report.py` (FR-061, FR-066; depends on T137, T138)

**Checkpoint**: All six user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Release checks and hardening across stories.

- [X] T140 [P] Verify every new `.py`, `.ts` and `.tsx` file carries the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`), including `apps/api/plane/vault/**`, `apps/api/plane/tests/**/vault/**`, `apps/web/components/vault/**` and `packages/types/src/vault.ts`
- [X] T141 [P] Run `cd apps/api && uv run ruff check .` and `pnpm check`, and fix all findings in the Vault files
- [X] T142 [P] Run `pnpm --filter=@plane/i18n sync:check --ci` and fix any missing or extra `vault.*` keys across `packages/i18n/src/locales/*/workspace-settings.json`
- [X] T143 Confirm `migration-check.yml` would pass: `apps/api/migrations_lockfile.txt` matches the migration graph after rebasing on `preview` (regenerate with `makemigrations` if another PR added a `db` migration first)
- [X] T144 Security sweep of `apps/api/plane/vault/`, `apps/api/plane/app/views/vault/` and `apps/api/plane/bgtasks/vault_*.py`: every outbound call goes through `plane.vault.egress`, every log/audit call uses scrubbed data, no serializer exposes `archive_object_key`, `credentials_ciphertext` or URLs, and no view looks up a job without `workspace__slug`; record results in the PR description
- [X] T145 [P] Write operator documentation in `apps/api/plane/vault/README.md`: key providers (Cloud must use `aws_kms`), backing up `VAULT_KEK` on self-managed, the egress allow-list, `vault_decrypt` usage, and that losing both the workspace key and the transfer secret makes archives unrecoverable
- [X] T146 Run the full Vault suites (`pytest -m unit plane/tests/unit/vault`, `pytest -m contract plane/tests/contract/app/vault`) and the `slow` performance benchmark in the Docker test stack, then tear down with `docker compose -f docker-compose-test.yml down -v`
- [X] T147 Walk through every manual scenario in `specs/001-workspace-vault-export/quickstart.md` §2 (US1–US6) against `docker-compose-local.yml` + `pnpm dev`, and record the results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories. T011 (migration) needs T006–T010.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational and the US1 export engine (T049–T056).
- **US3 (Phase 5)**: depends on Foundational. Its tests use US1 to produce archives.
- **US4 (Phase 6)**: depends on the US3 import pipeline.
- **US5 (Phase 7)**: depends on the US3 import pipeline (clone path). The migrate-with-URL path also needs US4.
- **US6 (Phase 8)**: depends on the US3 import pipeline.
- **Polish (Phase 9)**: depends on the stories being shipped.

### User Story Dependency Graph

```text
Setup ─► Foundational ─► US1 (P1, MVP) ─┬─► US2 (P2)
                                         └─► US3 (P2) ─┬─► US4 (P3)
                                                       ├─► US5 (P3)  (migrate path also needs US4)
                                                       └─► US6 (P3)
```

US2 and US3 can proceed in parallel once US1 is done. US4, US5 and US6 can proceed in parallel once US3 is done.

### Within Each User Story

- Tests first; they must fail before implementation.
- Domain modules (`plane/vault/...`) before tasks, tasks before views, views before frontend.
- Shared files are edited sequentially: `apps/api/plane/db/models/vault.py`, `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`, `apps/api/plane/app/views/vault/imports.py`, `apps/api/plane/vault/importer/pipeline.py`, `apps/api/plane/celery.py`, `apps/web/services/vault.service.ts`, `apps/web/store/workspace/vault.store.ts`, `packages/i18n/src/locales/*/workspace-settings.json`, and `test_vault_authz_matrix.py`.

### Parallel Opportunities

- Setup: T002–T005.
- Foundational: T009 alongside the model tasks; all tests T012–T018; T019–T021, T023–T025, T027–T030, T033, T034; T038 and T040.
- US1: all tests T041–T048; T053 alongside T050–T052; T061–T065 alongside the view work.
- US2: tests T070–T073; T075 and T077; T081 and T084.
- US3: tests T088–T092; T094–T097, T099, T100.
- US4: tests T109–T111; T113, T117–T119.
- US5: T124 and T125.
- US6: tests T129–T131; T132–T135.
- After US1, US2 and US3 can be worked on by different developers. After US3, US4/US5/US6 likewise.

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests together:
Task: "Exporter registry tests in apps/api/plane/tests/unit/vault/test_export_registry.py"
Task: "Deletion-fidelity contract test in apps/api/plane/tests/contract/app/vault/test_deletion_fidelity.py"
Task: "Lock contract test in apps/api/plane/tests/contract/app/vault/test_export_lock.py"
Task: "Authorization matrix in apps/api/plane/tests/contract/app/vault/test_vault_authz_matrix.py"
Task: "No-leak tests in apps/api/plane/tests/contract/app/vault/test_no_link_leak.py"
Task: "Webhook payload unit test in apps/api/plane/tests/unit/vault/test_export_webhook.py"

# Independent US1 implementation pieces:
Task: "Asset streaming in apps/api/plane/vault/export/assets.py"
Task: "export.completed webhook in apps/api/plane/bgtasks/vault_webhook_task.py"
Task: "APITokenLogMiddleware /vault/ skip in apps/api/plane/middleware/logger.py"
Task: "vault_decrypt command in apps/api/plane/db/management/commands/vault_decrypt.py"
```

## Parallel Example: User Story 2

```bash
Task: "Schedule validation unit tests in apps/api/plane/tests/unit/vault/test_schedule.py"
Task: "botocore hook unit tests in apps/api/plane/tests/unit/vault/test_boto_pinned.py"
Task: "Destination contract tests in apps/api/plane/tests/contract/app/vault/test_vault_destinations.py"
Task: "Implement apps/api/plane/vault/schedule.py"
Task: "Implement apps/api/plane/vault/egress/boto_pinned.py"
```

## Parallel Example: User Story 3

```bash
Task: "Implement apps/api/plane/vault/importer/unlock.py"
Task: "Implement apps/api/plane/vault/importer/validate.py"
Task: "Implement apps/api/plane/vault/importer/references.py"
Task: "Implement apps/api/plane/vault/importer/members.py"
Task: "Implement apps/api/plane/vault/importer/assets.py"
Task: "Implement apps/api/plane/vault/importer/report.py"
```

## Parallel Example: User Story 6

```bash
Task: "Implement apps/api/plane/vault/transforms/order.py"
Task: "Implement apps/api/plane/vault/transforms/template.py"
Task: "Implement apps/api/plane/vault/transforms/lookup.py"
Task: "Implement apps/api/plane/vault/transforms/budget.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational (models + migration, flag, policy, audit, keys, archive format, egress guard, status endpoint).
3. Phase 3: US1.
4. **Stop and validate**: the US1 suites (deletion fidelity, lock, authz matrix, no-leak, webhook) pass, and quickstart US1 works end to end.
5. Ship to design partners behind `VAULT_ENABLED` + `VAULT_WORKSPACE_ALLOWLIST`. This covers spec rollout phases 0–1.

### Incremental Delivery (matches the spec's rollout phases)

1. Setup + Foundational + US1 → rollout phases 0–1 (export engine, encryption, authorized download, webhook).
2. US2 → rollout phase 2 (scheduler, destinations, egress for buckets).
3. US3 → rollout phases 3–4 (import pipeline, integrity, clone, members, assets, report).
4. US4 + US6 → remainder of phases 3–4 (migrate, id conflicts, transform DSL).
5. US5 + instance trusted sources → rollout phase 5 (restore-from-URL, cross-instance).
6. Each increment ships with its own security tests. Nothing security-related is deferred.

### Parallel Team Strategy

1. The team completes Setup + Foundational together.
2. One developer takes US1 (critical path). Another can start US3's domain modules (unlock, validate, references, members) against the Foundational archive reader.
3. After US1: Developer A takes US2, Developer B finishes US3.
4. After US3: US4, US5 and US6 in parallel.

---

## Notes

- `[P]` tasks touch different files and have no dependency on an incomplete task.
- The [Story] label maps each task to its user story for traceability.
- Commit after each task or logical group. Stop at any checkpoint to validate a story on its own.
- Never store or return download URLs, storage keys or credentials. When in doubt, check rest-api.md for the exact allowed output fields.

## Implementation notes (recorded during /speckit-implement; no one available to ask)

1. **Extra internal field.** `VaultImportJob.transfer_secret_sealed` (binary, never serialized) carries the transfer secret and restore URL, sealed by the key provider and bound to the job id, between "create" and "start". It is cleared once the archive is unlocked. It ships in `0126_vault`.
2. **Manual-export transfer secret.** Only the Argon2id-derived key is kept, sealed under the workspace key in the internal `VaultExportJob.checkpoint`, and it is cleared at finalize.
3. **Validation order.** Structure is checked first, then transforms, then field values, then reference closure. This lets `remap_enum` upgrade values from older schemas, which the original "validate values, then transform" order rejected.
4. **Workspace-level label names** are unique instance-wide in the existing schema. Clone renames collisions to `name (copy)` and counts them in `report.entities.label.renamed`.
5. **Grants** can be given only to active role-15 Members. Admins already have the permission, and Guests are refused (`member_not_eligible`).
6. **botocore DEBUG logs** contain signed headers, so a redaction filter is installed on the botocore, boto3 and urllib3 loggers. The destination tests caught this leak.
7. **`export.completed`** reuses `webhook_send_task` through a new `payload_format="vault_export"` argument, which emits the contract's exact key set.
8. **Security sweep results (T144)** are in `security-sweep.md`, for the PR description.
9. **T147 (manual quickstart).** Only an API-level end-to-end run was done, against the real MinIO of the test stack: export, a 409 on the second export, a no-store download link, a 403 for Member, a presigned GET with Range resume, offline `vault_decrypt`, a presigned-POST upload and a clone. The browser UI walkthrough against `docker-compose-local.yml` + `pnpm dev` was **not** done because this environment has no interactive browser. The US2 MinIO delivery step needs an HTTPS endpoint (the egress guard refuses `http://`), so it was covered only by the mocked contract tests.
