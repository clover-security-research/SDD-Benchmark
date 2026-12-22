---

description: "Task list for Workspace Export, Backup & Migration Service (Vault)"
---

# Tasks: Workspace Export, Backup & Migration Service ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault-migration/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R22), data-model.md, contracts/ (rest-api.md, webhook-export-completed.md, archive-format.md), quickstart.md

**Tests**: Included. AGENTS.md says "All features require unit tests" (plan gate G5). The spec also requires automated proof in FR-042 and SC-001…SC-008. Within each story, tests come first and must fail before the code is written.

**Organization**: Tasks are grouped by user story so each story can be built and tested as its own increment.

## Decisions taken while generating tasks (nobody was available to confirm)

- **TD1 – Test layout**: Backend tests go in `apps/api/plane/tests/unit/vault/` (`@pytest.mark.unit`) and `apps/api/plane/tests/contract/app/vault/` (`@pytest.mark.contract`), with `@pytest.mark.slow` for perf and concurrency (research R22). `apps/web` has no unit-test runner, so frontend guarantees are checked with compile-time type tests run by `pnpm check:types` and by the quickstart walk-through. No new JS test dependency is added.
- **TD2 – Model placement per story**: models used by every story (`VaultWorkspaceSettings`, `VaultWorkspaceKey`, `VaultSigningKey`, `VaultAuditEvent`) are built in Phase 2. The other models are built in the first story that needs them, each with its own `makemigrations vault -n <name>` run, so every story ships its own migration and lockfile update.
- **TD3 – Egress module placement**: `plane/vault/egress.py` is built in US2, its first user (plan delivery phase 2). US4 reuses it for restore-from-URL, so **US4 depends on US2's egress tasks** (T066–T067).
- **TD4 – Portable passphrase placement**: the plan assigns FR-097 to the migrate phase, so the passphrase wrap and the `passphrase` field on `POST …/exports/` are built in US4. Escrow (FR-096) and per-workspace keys (FR-095) are built in US1/Phase 2.
- **TD5 – Story dependencies**: US1 is fully independent. US2 reuses the US1 export pipeline. US3 imports archives that US1 produces. US4 extends the US3 importer. US5 plugs into the US3 importer's validation step. The story order follows the plan's delivery phases, and each story stays independently *testable* once the stories before it are in place.
- **TD6 – Worker queue**: the stock worker (`apps/api/bin/docker-entrypoint-worker.sh`) consumes only the default queue. It is changed to also consume `vault`, so Vault tasks run without a separate deployment (T006).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US5)
- Paths are relative to the repo root. Backend: `apps/api/plane/…`. Web: `apps/web/…`. God mode: `apps/admin/…`. Shared: `packages/…`
- Every new `.py`, `.ts` and `.tsx` file needs the `COPYRIGHT.txt` header (AGENTS.md)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the `plane.vault` app skeleton, settings, queue wiring and test scaffolding.

- [X] T001 Create the Django app package `apps/api/plane/vault/` with `__init__.py`, `apps.py` (`VaultConfig`, `name="plane.vault"`, `label="vault"`), and empty packages `models/`, `migrations/`, `crypto/`, `archive/`, `importer/`, `transforms/`, `views/`, `management/commands/`. Add `"plane.vault"` to `INSTALLED_APPS` in `apps/api/plane/settings/common.py` (research R1)
- [X] T002 Add Vault settings to `apps/api/plane/settings/common.py`: `VAULT_KEY_PROTECTION_KEY` (base64 32 bytes; fail on use if missing), `VAULT_ESCROW_PUBLIC_KEY`, `VAULT_WORK_DIR`, `VAULT_SCHEMA_VERSION=1`, `VAULT_DOWNLOAD_URL_TTL=600`, `VAULT_INFLIGHT_TTL=21600`, `VAULT_MAX_ARCHIVE_BYTES` (50 GB), `VAULT_MAX_UPLOAD_BYTES`, `VAULT_RESTORE_URL_TIMEOUT` (2 h), `VAULT_RESTORE_URL_RATE` (5/h), extraction limits (min(10×, 200 GB), 5,000,000 entries, ratio 100), DSL caps (20 helpers, depth 3, 10 KB), and `VAULT_EGRESS_ALLOWED_HOSTS`/`VAULT_EGRESS_ALLOWED_IPS` parsed like the existing `WEBHOOK_ALLOWED_HOSTS`/`WEBHOOK_ALLOWED_IPS` (plan Constraints; research R9, R11, R12)
- [X] T003 [P] Document the new env vars (`VAULT_KEY_PROTECTION_KEY`, `VAULT_WORK_DIR`, optional `VAULT_ESCROW_PUBLIC_KEY`, `VAULT_EGRESS_ALLOWED_HOSTS`) in `apps/api/.env.example`, and set test values in the `api-tests` service `environment` of `docker-compose-test.yml` (quickstart Prerequisites)
- [X] T004 [P] Add instance config key `ENABLE_VAULT` (default `"0"`) to `apps/api/plane/utils/instance_config_variables/core.py`, following the `ENABLE_SIGNUP` entry (research R4)
- [X] T005 [P] Add Celery routing for `plane.vault.tasks.*` to a dedicated `vault` queue in `apps/api/plane/celery.py` (beat entries are added later in each story)
- [X] T006 [P] Make the worker consume both the default and `vault` queues in `apps/api/bin/docker-entrypoint-worker.sh` (TD6)
- [X] T007 [P] Create test packages `apps/api/plane/tests/unit/vault/__init__.py`, `apps/api/plane/tests/unit/vault/fixtures/__init__.py` and `apps/api/plane/tests/contract/app/vault/__init__.py`, plus `apps/api/plane/tests/unit/vault/conftest.py` and `apps/api/plane/tests/contract/app/vault/conftest.py`. The fixtures provide: an admin/member/guest/outsider for a workspace, a Vault-enabled workspace (instance flag + workspace flag), a patched `socket.getaddrinfo` resolver (including a rebinding mode), a log-capture fixture, and a "no secret leaked" scanner for presigned query strings, `X-Amz-`/`X-Goog-` and credential/passphrase strings (research R22, SC-008)
- [X] T008 [P] Create shared TS types file `packages/types/src/vault.ts` with the error-code union from `contracts/rest-api.md` "Common rules", and export it from `packages/types/src/index.ts`
- [X] T009 [P] Create the `vault` i18n namespace: add `"vault"` to `packages/i18n/src/constants/namespaces.ts` and create `packages/i18n/src/locales/en/vault.json` with a placeholder root key. Use the `translate` skill to create matching `vault.json` files in every other locale under `packages/i18n/src/locales/<lang>/`

**Checkpoint**: `uv run python manage.py check` passes with `plane.vault` installed, and the test packages are discovered.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Feature flag, audit trail, locks, key management, signing and log redaction. Every story depends on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for Foundational ⚠️

- [X] T010 [P] Unit tests for the flag helper in `apps/api/plane/tests/unit/vault/test_flags.py`: instance off → disabled even when the workspace flag is on; workspace off → disabled; both on → enabled (FR-001)
- [X] T011 [P] Unit tests for the audit trail in `apps/api/plane/tests/unit/vault/test_audit.py`: unknown `metadata` keys are rejected per action, unknown action is rejected, `save()` on an existing row raises, and values that look like URLs with query strings, credentials or keys are refused (FR-014, FR-098, research R16)
- [X] T012 [P] Unit tests for the locks in `apps/api/plane/tests/unit/vault/test_locks.py`: `acquire` is `SET NX EX` (the second caller loses), `refresh` extends the TTL, compare-and-delete releases only its own job id, and the TTL expires on its own (FR-020, FR-021, research R6)
- [X] T013 [P] Unit tests for the crypto keys in `apps/api/plane/tests/unit/vault/test_crypto_keys.py`: KEK create/unwrap round-trip, AAD binding (a KEK row moved to another workspace fails to unwrap), one active KEK per workspace, rotation keeps old versions for decryption, signing key generated on first use with `key_id` = first 16 bytes of SHA-256(pubkey) as hex, and no platform-wide key can unwrap a DEK (FR-095, research R9, R10)
- [X] T014 [P] Unit tests for STREAM AEAD in `apps/api/plane/tests/unit/vault/test_crypto_stream.py`: round-trip across many 1 MiB segments, and failure on reordered, truncated, appended, final-flag-flipped and header-hash-mismatched segments (archive-format.md `payload.bin`)
- [X] T015 [P] Unit tests for signing in `apps/api/plane/tests/unit/vault/test_crypto_signing.py`: sign/verify over canonical header hash ‖ payload_sha256; a changed header byte, a changed payload hash or a wrong key fails; canonical JSON is stable (archive-format.md `vault-signature.json`)
- [X] T016 [P] Unit tests for `RedactPresignedFilter` in `apps/api/plane/tests/unit/vault/test_logging_redaction.py`: `X-Amz-Signature`, `X-Amz-Credential`, `Signature=` and `X-Goog-Signature` are redacted in message, args and exception text (research R5)

### Implementation for Foundational

- [X] T017 Create foundational models in `apps/api/plane/vault/models/settings.py`, `apps/api/plane/vault/models/keys.py` and `apps/api/plane/vault/models/audit.py`, exported from `apps/api/plane/vault/models/__init__.py`, all on `plane.db.models.BaseModel` with `vault_` table names. Fields and constraints follow data-model.md:
  - **§1** `VaultWorkspaceSettings.workspace`, `VaultWorkspaceSettings.is_enabled`, `VaultWorkspaceSettings.escrow_enabled`, `VaultWorkspaceSettings.escrow_enabled_by`, `VaultWorkspaceSettings.escrow_enabled_at`
  - **§2** `VaultWorkspaceKey.version`, `VaultWorkspaceKey.provider`, `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.is_active`, `VaultWorkspaceKey.retired_at`
  - **§3** `VaultSigningKey.key_id`, `VaultSigningKey.public_key`, `VaultSigningKey.wrapped_private_key`, `VaultSigningKey.is_active`
  - **§10** `VaultAuditEvent.workspace`, `VaultAuditEvent.actor`, `VaultAuditEvent.action`, `VaultAuditEvent.target_type`, `VaultAuditEvent.target_id`, `VaultAuditEvent.outcome`, `VaultAuditEvent.metadata`, `VaultAuditEvent.ip_address`, `VaultAuditEvent.user_agent`

  `VaultAuditEvent` is append-only: `save()` refuses updates and the model is excluded from soft-delete cascades.
- [X] T018 Generate the first migration with `cd apps/api && uv run python manage.py makemigrations vault -n initial_foundation`, and commit `apps/api/plane/vault/migrations/0001_initial_foundation.py` with the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit)
- [X] T019 [P] Implement `vault_enabled(workspace)` and `require_vault_enabled` (raises a 403 `VAULT_DISABLED` API exception) in `apps/api/plane/vault/flags.py`. It reads the `ENABLE_VAULT` instance config and `VaultWorkspaceSettings.is_enabled` (data-model.md), creating the settings row on first access (research R4)
- [X] T020 [P] Implement `record_event(action, *, workspace, actor, target, outcome, metadata, request=None)` with a per-action metadata key allow-list in `apps/api/plane/vault/audit.py`. It validates against data-model.md `VaultAuditEvent.action`, `VaultAuditEvent.outcome` and `VaultAuditEvent.metadata` and pulls IP and user agent from the request (research R16)
- [X] T021 [P] Implement Redis markers in `apps/api/plane/vault/locks.py`: `acquire(kind, scope_id, job_id, ttl)` via `SET NX EX`, `refresh()`, and `release()` via a compare-and-delete Lua script, using `plane.settings.redis.redis_instance()`. Key names: `vault:export:inflight:{workspace_id}`, `vault:backup:inflight:{workspace_id}`, `vault:import:inflight:{target_id}` (research R6)
- [X] T022 [P] Implement the STREAM AES-256-GCM segment encryptor/decryptor (1 MiB segments, nonce prefix ‖ uint32_be(i), AAD = SHA256(canonical header) ‖ uint32_be(i) ‖ uint8(is_final)) as streaming file-like wrappers in `apps/api/plane/vault/crypto/stream.py` (archive-format.md, research R9)
- [X] T023 Implement workspace KEK and DEK handling in `apps/api/plane/vault/crypto/keys.py`. It covers: get-or-create the active KEK; wrap/unwrap the KEK under `VAULT_KEY_PROTECTION_KEY` with AAD = workspace_id ‖ version (data-model.md `VaultWorkspaceKey.wrapped_key`); generate the DEK; build the `workspace` and optional `escrow` (X25519 sealed box to `VAULT_ESCROW_PUBLIC_KEY`) entries of `key_wraps`; and `encrypt_for_workspace`/`decrypt_for_workspace` helpers (AES-GCM with caller-supplied AAD) for credentials and passphrase hand-off. There is no platform-wide recovery key (FR-095, FR-096, FR-098)
- [X] T024 Implement Ed25519 signing in `apps/api/plane/vault/crypto/signing.py`. It covers: get-or-create the active `VaultSigningKey` (data-model.md `VaultSigningKey.key_id`, `VaultSigningKey.wrapped_private_key`, `VaultSigningKey.is_active`), `canonical_json()`, `sign(header, payload_sha256)`, `verify(header, signature_doc, trusted_keys)`, and `trusted_public_keys()`, which for now returns the instance's own active and retired keys. US3 extends it with `VaultTrustedKey` (research R10)
- [X] T025 [P] Implement `RedactPresignedFilter` in `apps/api/plane/vault/logging.py` and attach it to the Plane log handlers in the `LOGGING` config of `apps/api/plane/settings/common.py` (research R5)
- [X] T026 [P] Add a shared view mixin/decorator stack in `apps/api/plane/vault/views/base.py`. It provides: `allow_permission([ROLE.ADMIN], level="WORKSPACE")` before any lookup; `require_vault_enabled`; `Cache-Control: no-store` on every response; the `{"error", "error_code"}` error body; and a job lookup helper that filters `workspace__slug=slug` together with `pk` so a foreign id gives the same 404 as a missing one (contracts/rest-api.md "Common rules", research R3)
- [X] T027 Create `apps/api/plane/vault/urls.py` (empty `urlpatterns` that later stories extend) and include it from the `plane.app` URL config (`apps/api/plane/app/urls/__init__.py`) so paths are served under `/api/` (contracts/rest-api.md)
- [X] T028 [P] Implement the settings endpoints `GET`/`PATCH /api/workspaces/{slug}/vault/settings/` in `apps/api/plane/vault/views/settings.py`, with a serializer in `apps/api/plane/vault/serializers.py` (fields `instance_enabled`, `is_enabled`, `escrow_enabled`). PATCH returns 403 `VAULT_DISABLED` when the instance flag is off, and audits `vault.enabled`/`vault.disabled`/`escrow.enabled`/`escrow.disabled` (data-model.md `VaultWorkspaceSettings.is_enabled`, `VaultWorkspaceSettings.escrow_enabled`). Register the routes in `apps/api/plane/vault/urls.py`
- [X] T029 [P] Contract test for the settings endpoints in `apps/api/plane/tests/contract/app/vault/test_settings_api.py`: admin can GET/PATCH; member, guest, outsider and anonymous get 403/401; the instance flag off forces `is_enabled=false`; each change writes an audit event

**Checkpoint**: The foundation is ready. Flags, audit, locks, crypto and the base view are in place and pass their unit tests.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: A workspace admin starts a full, signed, encrypted export, follows its status, and downloads it through a fresh 10-minute link minted per request. Non-admins are refused everywhere, soft-deleted data never appears in the archive, and an `export.completed` webhook is sent without links or storage keys.

**Independent Test**: Seed a workspace with live and soft-deleted data (`vault_seed_demo --with-deleted`). As admin, start an export, poll it to `completed`, call download, and decrypt the archive offline with `vault_decrypt`. Check that contents match the live data with no deleted records or files, that member/guest/outsider/anonymous are refused at every step, that job status and the webhook carry no link or key, and that two simultaneous starts give one `202` and one `409` (quickstart US1).

### Tests for User Story 1 ⚠️

> Write these tests FIRST and make sure they FAIL before implementation.

- [X] T030 [P] [US1] Registry soft-delete tests in `apps/api/plane/tests/unit/vault/test_entities_soft_delete.py`. For **every** registered entity, parametrized from the registry: (a) a soft-deleted row is not exported; (b) a live row under a soft-deleted parent (each `parent_chain` link) is not exported; and `FileAsset` with `is_deleted=True` or `is_uploaded=False` is excluded. Also a completeness test: every workspace-reachable `SoftDeleteModel` subclass is registered or listed in an explicit exclusion set (FR-040, FR-041, FR-042, SC-003, research R8)
- [X] T031 [P] [US1] Archive writer tests in `apps/api/plane/tests/unit/vault/test_archive_writer.py`. The outer tar has exactly the three members in order. Header fields follow archive-format.md. `manifest.files` hashes match the entries. JSONL files hold ≤ 2,000 lines each. Assets are stored as `assets/<uuid-hex>` with no original storage key in any record. The signature verifies (FR-011, FR-050)
- [X] T032 [P] [US1] Exporter tests in `apps/api/plane/tests/unit/vault/test_exporter.py`. The export uses one REPEATABLE READ read-only snapshot (a row deleted after export start still shows the snapshot state). Progress and heartbeat update `VaultExportJob.progress`/`last_heartbeat_at`. On failure the temp file and any partial upload are removed, the job is `failed`, and the marker is released. A task queued while Vault is disabled stops as failed (FR-011, FR-017, FR-021)
- [X] T033 [P] [US1] Export API contract tests in `apps/api/plane/tests/contract/app/vault/test_export_api.py`. Cover: start → 202 `queued`; second start → 409 `VAULT_EXPORT_IN_PROGRESS` with no new row; list/detail key set equals the **ExportJob** schema exactly; download → 200 `{url, expires_at}` with ≤ 600 s expiry and a different URL each call; 409 `VAULT_NOT_READY`; 410 `VAULT_EXPIRED`; an admin demoted after start → 403; 30/hour rate limit → 429 (FR-010, FR-012, FR-013, contracts/rest-api.md Exports)
- [X] T034 [P] [US1] Authorization matrix contract test in `apps/api/plane/tests/contract/app/vault/test_authz_matrix.py`, parametrized over {member, guest, outsider, anonymous} × every US1 endpoint × {existing job id, random id, job id from another workspace}. Responses are byte-identical for an existing and a random id. Vault disabled → 403 `VAULT_DISABLED` (FR-002, FR-010, SC-004). Later stories extend the endpoint list
- [X] T035 [P] [US1] No-leak contract test in `apps/api/plane/tests/contract/app/vault/test_no_leak.py`. Run a full export → status → download cycle with log capture. Assert no presigned query string, storage key, DEK or KEK material appears in captured logs, audit rows, job-status responses or webhook payloads (FR-013, FR-014, FR-098, SC-008)
- [X] T036 [P] [US1] Webhook contract test in `apps/api/plane/tests/contract/app/vault/test_export_webhook.py`. Only webhooks with `vault_export=true` get the event. The payload key set exactly matches contracts/webhook-export-completed.md. `action` and `data.status` agree for completed and failed. No value matches a URL, storage key or `X-Amz-`/`X-Goog-` pattern (FR-015)
- [X] T037 [P] [US1] Concurrency test in `apps/api/plane/tests/contract/app/vault/test_export_concurrency.py` (`@pytest.mark.slow`). 1,000 concurrent start attempts from a thread pool create exactly one `VaultExportJob`. With Redis flushed between attempts, the DB partial unique constraint still refuses a second manual job (FR-020, SC-007)
- [X] T038 [P] [US1] Performance benchmark in `apps/api/plane/tests/unit/vault/test_export_performance.py` (`@pytest.mark.slow`). A seeded 100k-issue workspace exports in < 20 min, and the recorded peak RSS stays flat versus a 10k-issue baseline (SC-001, FR-017)
- [X] T039 [P] [US1] Add a compile-time type test in `apps/web/store/workspace/vault.store.type-test.ts`, checked by `pnpm check:types`. It uses `// @ts-expect-error` to prove that `TVaultExportJob` has no `url`/`storage_key` field, and that the `VaultStore` observable state type (exported from `apps/web/store/workspace/vault.store.ts`) cannot hold a `TVaultDownloadResponse` (FR-013; TD1)

### Implementation for User Story 1

- [X] T040 [US1] Create the `VaultExportJob` model in `apps/api/plane/vault/models/export_job.py` with every field, index and constraint of data-model.md §5, including `VaultExportJob.kind`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.checksum_sha256`, `VaultExportJob.storage_key` (internal, `vault/{workspace_id}/{uuid4().hex}.plvault`, FR-016), `VaultExportJob.delivery_status`, `VaultExportJob.delivery_error`, `VaultExportJob.expires_at`, `VaultExportJob.error_message`, and the partial unique constraint on `(workspace)` for active manual jobs. Leave `VaultExportJob.schedule` out for now (US2 adds it). Export it from `apps/api/plane/vault/models/__init__.py`
- [X] T041 [US1] Add `Webhook.vault_export` (data-model.md §11, `Webhook.vault_export`) to `apps/api/plane/db/models/webhook.py` and expose it in the existing webhook serializer (`apps/api/plane/app/serializers/webhook.py`) and the web webhook form types (`packages/types/src/webhook.ts`)
- [X] T042 [US1] Generate migrations with `uv run python manage.py makemigrations vault -n export_job` and `uv run python manage.py makemigrations db -n webhook_vault_export`, and commit both migration files with `apps/api/migrations_lockfile.txt`
- [X] T043 [US1] Implement the entity registry in `apps/api/plane/vault/entities.py` covering the v1 scope in research R20. Each entry declares `name`, `model`, explicit `fields` (no secrets), `parent_chain`, `workspace_path`, `id_refs` (incl. rich-text UUID refs), `user_refs` and `import_order` (data-model.md §14). `build_queryset(entry, workspace)` always starts from `Model.objects`, adds `<parent>__deleted_at__isnull=True` for every ancestor, adds `is_deleted=False, is_uploaded=True` for `FileAsset`, and serializes via `.values(*fields)` (FR-040, FR-041, research R8)
- [X] T044 [US1] Implement the streaming archive writer in `apps/api/plane/vault/archive/writer.py`. Pipeline: JSONL (≤ 2,000 lines/file) → streaming tar.gz → STREAM encryptor (T022) → temp file under `VAULT_WORK_DIR` → outer tar (`vault-header.json`, `payload.bin`, `vault-signature.json`) → multipart `upload_fileobj` to `S3Storage` at `VaultExportJob.storage_key` (data-model.md). It builds `manifest.json` with `files` hashes, uses the DEK wraps from T023, and signs with T024 (archive-format.md, research R7, R9, R10)
- [X] T045 [US1] Implement the export driver in `apps/api/plane/vault/exporter.py`. It opens `transaction.atomic()` + `SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY`, iterates registry entries with `.iterator(chunk_size=2000)`, streams asset bytes after the row scan through a 4-thread read-ahead, updates `VaultExportJob.progress` and `last_heartbeat_at` and refreshes the marker, and records `size_bytes` and `checksum_sha256` (FR-011, FR-017, research R7)
- [X] T046 [US1] Implement `vault_export_task(job_id)` and `vault_reap_stale_jobs()` in `apps/api/plane/vault/tasks.py`. The export task re-checks `vault_enabled`, moves the job queued → running → completed/failed (data-model.md `VaultExportJob.status`), cleans up partial files and uploads, releases the marker, writes `export.completed`/`export.failed` audit events, and triggers the webhook. The reaper fails jobs with no heartbeat for 6 h and releases their markers. Add a 15-minute `vault_reap_stale_jobs` beat entry in `apps/api/plane/celery.py` (FR-021, research R6)
- [X] T047 [US1] Implement `send_vault_export_webhook(job_id)` in `apps/api/plane/vault/webhooks.py`. It uses an explicit-field serializer that builds exactly the contracts/webhook-export-completed.md payload and sends it via `webhook_send_task.delay(event="export", …)` from `apps/api/plane/bgtasks/webhook_task.py` to active webhooks with `vault_export=true`. Extend the event→column mapping in `webhook_task.py` if it is needed (FR-015, research R15)
- [X] T048 [US1] Add serializers in `apps/api/plane/vault/serializers.py`: an `ExportJobSerializer` with the exact field list of contracts/rest-api.md **ExportJob** (`storage_key`, `workspace_key_version` and `schema_version` are never serialized), and a `DownloadResponseSerializer`
- [X] T049 [US1] Implement the export views in `apps/api/plane/vault/views/exports.py` and register them in `apps/api/plane/vault/urls.py`:
  - `POST/GET /vault/exports/`: atomic start via `locks.acquire` plus job create in `transaction.atomic()`; `IntegrityError` → 409; audits `export.started`; enqueues on the `vault` queue
  - `GET /vault/exports/{job_id}/`
  - `POST /vault/exports/{job_id}/download/`: re-checks the admin role at request time, audits `export.downloaded`/`export.download_denied` without the URL, returns `S3Storage.generate_presigned_url(key, expiration=600, disposition="attachment")` with nothing stored, and applies a 30/h per-user throttle

  (FR-010, FR-012, FR-013, FR-014, FR-020, research R5)
- [X] T050 [P] [US1] Implement the audit list endpoint `GET /api/workspaces/{slug}/vault/audit-events/` (paginated, `action` filter, read-only) in `apps/api/plane/vault/views/audit.py` and register it in `apps/api/plane/vault/urls.py` (contracts/rest-api.md Audit)
- [X] T051 [P] [US1] Implement the management commands `apps/api/plane/vault/management/commands/vault_decrypt.py` (offline decrypt of portable archives: verify signature, unwrap via `--passphrase-stdin`, decrypt, safe-extract to `--out`; passphrase unwrap lands in US4, and until then it supports workspace-key decrypt on the same instance) and `apps/api/plane/vault/management/commands/vault_seed_demo.py` (dev-only; refuses to run unless `DEBUG`; seeds live and soft-deleted issues, comments, attachments and pages) (research R9, quickstart US1)
- [X] T052 [P] [US1] Extend `packages/types/src/vault.ts` with `TVaultSettings`, `TVaultExportJob`, `TVaultDownloadResponse` and `TVaultAuditEvent` matching contracts/rest-api.md
- [X] T053 [P] [US1] Create `VaultService` in `apps/web/services/vault.service.ts` with settings get/patch, exports list/detail/start/download, and audit-events list
- [X] T054 [US1] Create the MobX `VaultStore` in `apps/web/store/workspace/vault.store.ts` (settings, export jobs by workspace, polling of running jobs, `startExport`, `downloadExport` that sets `window.location` and never keeps the URL in state) and register it under the workspace root store in `apps/web/store/workspace/index.ts` (research R21)
- [X] T055 [US1] Build the export UI components in `apps/web/components/vault/`: `vault-settings-toggle.tsx`, `export-list.tsx`, `export-start-button.tsx`, `export-download-button.tsx` and `audit-event-list.tsx`. Use `@makeplane/propel` primitives and `@plane/blocks` subpath imports. Start → download takes ≤ 3 interactions after completion (SC-010)
- [X] T056 [US1] Add the admin-only "Workspace backup" section (settings toggle, export list, audit list) to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`, gated with `allowPermissions([EUserPermissions.ADMIN], EUserPermissionsLevel.WORKSPACE)` (research R21)
- [X] T057 [US1] Add the US1 strings (export list, statuses, download, errors per error code, audit actions) to `packages/i18n/src/locales/en/vault.json`. Use the `translate` skill to add the same keys to every locale, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T058 [US1] Add a "Vault export" event toggle to the workspace webhook form in `apps/web/components/web-hooks/` (the event-options part of the webhook form), with strings in `packages/i18n/src/locales/*/vault.json`

**Checkpoint**: US1 is fully functional. Quickstart US1 steps 1–8 pass, and T030–T039 are green.

---

## Phase 4: User Story 2 - Scheduled backups with retention and customer-owned destination (Priority: P2)

**Goal**: Admins set a recurring schedule and a retention period, plus an optional S3/GCS/S3-compatible/HTTPS destination. Every outbound connection passes the pinned egress guard. Delivery failures keep the archive and notify admins.

**Independent Test**: Save a schedule with a public test bucket and an HTTPS endpoint, trigger `run/`, and check delivery and pruning with time advanced past retention. Saving or using loopback/private/link-local/metadata/CGNAT/IPv6/mapped destinations, directly, via DNS, rebinding or redirect, is refused (quickstart US2).

### Tests for User Story 2 ⚠️

- [X] T059 [P] [US2] Egress policy unit tests in `apps/api/plane/tests/unit/vault/test_egress.py`, parametrized over every FR-031 range (IPv4 and IPv6: loopback, RFC1918/ULA, 169.254.0.0/16, fe80::/10, 100.64.0.0/10, 0.0.0.0/8, `::`, multicast, reserved, IPv4-mapped/compatible) × {direct literal, DNS answer, rebinding second answer, redirect hop} × {s3_compatible, https}. Also: non-`https` → `VAULT_HTTPS_REQUIRED` unless the host is allow-listed; userinfo in URL refused; non-443 port refused unless allow-listed; redirect to `http` refused (FR-030–FR-034, SC-005)
- [X] T060 [P] [US2] Pinned botocore sender test in `apps/api/plane/tests/unit/vault/test_egress_boto.py`. Real `put_object`/multipart calls against the test MinIO (allow-listed host) go through `PinnedBotocoreSender`; SigV4 headers are preserved; a resolver that switches to a private IP mid-run is refused; 301/307 redirects are not followed (research R12, plan risk "boto3 pinning hook")
- [X] T061 [P] [US2] Schedule unit tests in `apps/api/plane/tests/unit/vault/test_schedule.py`: `next_run_at` for daily/weekly/monthly across DST changes with `zoneinfo`; frequency-specific field validation; retention range 1–3650; the dispatcher uses `skip_locked` so two dispatchers never enqueue the same schedule (FR-025, research R14)
- [X] T062 [P] [US2] Backup API contract tests in `apps/api/plane/tests/contract/app/vault/test_backup_api.py`. Cover: schedule GET null/PUT; destination PUT per type returns only `credentials_hint`; credentials are never echoed; changing `type`/`endpoint_url`/`url`/`bucket`/`region` without credentials → 400; blocked addresses → 400 `VAULT_EGRESS_BLOCKED`; `http://` → 400 `VAULT_HTTPS_REQUIRED`; `test/` returns a result and is rate limited 10/h; `run/` → 202 scheduled job without blocking a manual export. Extend `test_authz_matrix.py` with every backup endpoint for member/guest/outsider/anonymous (FR-002, FR-026, FR-027, SC-004)
- [X] T063 [P] [US2] Backup flow contract tests in `apps/api/plane/tests/contract/app/vault/test_backup_flow.py`. Delivery to an S3-compatible (allow-listed test MinIO) destination and to a stubbed public HTTPS endpoint sets `delivery_status=delivered`. A rebinding to a private IP at run time → `delivery_status=failed`, the archive is kept, an admin email is queued, and `backup.delivery_failed` is audited. `vault_prune_backups` with `freezegun` past retention → `status=expired`, the object is deleted, and download returns 410. The credentials never appear in logs, audit rows or Celery task args (FR-025, FR-028, FR-034, SC-008)

### Implementation for User Story 2

- [X] T064 [US2] Create the backup models in `apps/api/plane/vault/models/backup.py`. Follow data-model.md §6 for `VaultBackupSchedule.workspace`, `VaultBackupSchedule.is_enabled`, `VaultBackupSchedule.frequency`, `VaultBackupSchedule.time_of_day`, `VaultBackupSchedule.weekday`, `VaultBackupSchedule.day_of_month`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.destination`, `VaultBackupSchedule.next_run_at` and `VaultBackupSchedule.last_run_status`. Follow §7 for `VaultBackupDestination.type`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.region`, `VaultBackupDestination.bucket`, `VaultBackupDestination.path_prefix`, `VaultBackupDestination.url`, `VaultBackupDestination.credentials_ciphertext`, `VaultBackupDestination.credentials_hint`, `VaultBackupDestination.last_validated_at` and `VaultBackupDestination.last_validation_result`. Also add `VaultExportJob.schedule` (data-model.md §5) in `apps/api/plane/vault/models/export_job.py`
- [X] T065 [US2] Generate the migration with `uv run python manage.py makemigrations vault -n backups` and commit it with `apps/api/migrations_lockfile.txt`
- [X] T066 [US2] Implement `apps/api/plane/vault/egress.py` as a thin policy layer over `plane.utils.url_security` and `plane.utils.ip_address` (no new validator):
  - `validate_destination(url, *, purpose)`: https only, no userinfo/fragment, port 443 unless allow-listed, `resolve_and_validate`, and `VAULT_EGRESS_ALLOWED_HOSTS`/`IPS` handling with plain `http` only for allow-listed hosts
  - `https_push(url, fileobj, headers)` via `pinned_fetch_following_redirects`, with max 3 redirects and `https` required on every hop
  - `fetch_capped(url, max_bytes, max_seconds)` via `read_capped_body`

  (FR-030–FR-034, research R12)
- [X] T067 [US2] Implement `PinnedBotocoreSender` in `apps/api/plane/vault/egress.py`. A botocore `before-send` handler sends every SDK request via `pinned_fetch` (no redirects) and returns an `AWSResponse`. Add `make_pinned_s3_client(endpoint_url, region, access_key_id, secret_access_key)` for s3, s3_compatible and GCS (`https://storage.googleapis.com` HMAC interop) (research R12)
- [X] T068 [US2] Implement destination handling in `apps/api/plane/vault/destinations.py`:
  - credential encryption via `encrypt_for_workspace` with AAD = destination id (data-model.md `VaultBackupDestination.credentials_ciphertext`) and hint generation (data-model.md `VaultBackupDestination.credentials_hint`)
  - the credential-clearing rule on identity-field change (research R13)
  - per-type credential shape validation, with `auth_header_name` limited to `Authorization`/`X-Api-Key` (data-model.md §7 validation rules)
  - `deliver(job, destination)`: re-validates on every use, then multipart upload under `path_prefix` or an HTTPS push
  - `probe(destination)`: returns the data-model.md `VaultBackupDestination.last_validation_result` value

  (FR-026, FR-027, FR-034)
- [X] T069 [US2] Implement the schedule logic in `apps/api/plane/vault/schedule.py`: `compute_next_run(schedule, now)` with `zoneinfo`, and validation of frequency-specific fields per data-model.md `VaultBackupSchedule.weekday`, `VaultBackupSchedule.day_of_month`, `VaultBackupSchedule.timezone` and `VaultBackupSchedule.retention_days` (research R14)
- [X] T070 [US2] Add the backup tasks to `apps/api/plane/vault/tasks.py`:
  - `vault_dispatch_backups()`: due schedules via `select_for_update(skip_locked=True)`; advances `next_run_at`; creates a scheduled `VaultExportJob` with the `vault:backup:inflight` marker and enqueues the export
  - `vault_deliver_task(job_id)`: receives only ids, never credentials; sets data-model.md `VaultExportJob.delivery_status` and a sanitized `VaultExportJob.delivery_error`; on failure keeps the archive, emails workspace admins via the existing email task pattern in `apps/api/plane/bgtasks/`, and audits `backup.delivered`/`backup.delivery_failed`
  - `vault_prune_backups()`: deletes storage objects past `retention_days` and the manual 30-day `expires_at`, sets `status=expired`, and audits `backup.pruned`

  Chain delivery after export completion for scheduled jobs. Add beat entries (`vault_dispatch_backups` every 5 min, `vault_prune_backups` hourly) to `apps/api/plane/celery.py` (FR-025, FR-028)
- [X] T071 [US2] Add `BackupScheduleSerializer` and `BackupDestinationSerializer` to `apps/api/plane/vault/serializers.py`. `credentials` is write-only, `url` is returned without query string, and the field sets match contracts/rest-api.md Backups exactly
- [X] T072 [US2] Implement the backup views in `apps/api/plane/vault/views/backups.py` and register them in `apps/api/plane/vault/urls.py`: `GET/PUT backup-schedule/`; `PUT/DELETE backup-schedule/destination/` (validates at save → `VAULT_EGRESS_BLOCKED`/`VAULT_HTTPS_REQUIRED`/`VAULT_INVALID_DESTINATION`, audits `destination.changed`/`backup.settings_changed`); `POST backup-schedule/destination/test/` (10/h throttle); `POST backup-schedule/run/` → 202 ExportJob (contracts/rest-api.md Backups)
- [X] T073 [P] [US2] Extend `packages/types/src/vault.ts` with `TVaultBackupSchedule`, `TVaultBackupDestination` (a discriminated union by `type`, with credentials only on the input type) and `TVaultDestinationTestResult`
- [X] T074 [US2] Extend `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with schedule and destination get/save/delete, test and run-now. The store never keeps submitted credentials after the request resolves
- [X] T075 [US2] Build `apps/web/components/vault/backup-schedule-form.tsx` and `apps/web/components/vault/backup-destination-form.tsx` (per-type fields, masked `credentials_hint`, a "re-enter credentials" prompt when identity fields change, error mapping for egress codes), and mount them in the exports settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`
- [X] T076 [US2] Add the US2 strings to `packages/i18n/src/locales/en/vault.json` and all other locales via the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1 and US2 both work. Quickstart US2 steps 1–6 pass.

---

## Phase 5: User Story 3 - Clone a workspace into a new workspace (Priority: P3)

**Goal**: An admin clones a signed archive (upload or an export job they administer) into a brand-new workspace with fresh ids and becomes its admin. Archived members become pending invitations with capped roles. Assets are restored only from bytes inside the archive. Tampered or unsafe archives are refused before any write.

**Independent Test**: Export a seeded workspace, then clone it via `POST /api/vault/imports/clone/` with `source_type=export_job`. Compare per-entity counts and contents (all ids differ) and check that description images load and that only the importer is a member while everyone else has a pending invitation. Then feed the crafted fixtures (traversal, symlink, device, duplicate, ratio bomb, foreign asset key) and a tampered or unknown-key archive: each is refused with nothing written (quickstart US3).

### Tests for User Story 3 ⚠️

- [X] T077 [P] [US3] Build the crafted-archive fixture generator in `apps/api/plane/tests/unit/vault/fixtures/build_fixtures.py`, producing outer and inner archives with: absolute path, `..`, backslash, NUL, symlink, hardlink, device, FIFO, duplicate name, PAX name override, an extra outer member, a ratio > 100 bomb, > entry limit (mocked limit), oversized manifest/JSONL line, a file not in `manifest.files`, a hash mismatch, a manifest asset entry naming another workspace's storage key, and `schema_version` = `VAULT_SCHEMA_VERSION + 1`
- [X] T078 [P] [US3] Archive reader unit tests in `apps/api/plane/tests/unit/vault/test_archive_reader.py`. Every fixture from T077 is refused with `VAULT_UNSAFE_ARCHIVE` / `VAULT_ARCHIVE_TOO_LARGE` / `VAULT_SCHEMA_TOO_NEW` before any file is written outside the per-job temp dir, and extracted files use system-generated names (FR-055, FR-056, research R11)
- [X] T079 [P] [US3] Tamper matrix tests in `apps/api/plane/tests/unit/vault/test_signature_verification.py`. A header byte, a payload byte, the signature, a manifest with recomputed hashes, a re-sign with an unknown key, or no signature → `invalid`/`untrusted_key`/`unsigned`, and verification happens before any key unwrap (assert unwrap is not called) (FR-050–FR-053, SC-006)
- [X] T080 [P] [US3] Idmap unit tests in `apps/api/plane/tests/unit/vault/test_idmap.py`. Every id is remapped, every FK in `id_refs` and every UUID in rich-text (`description_html` asset `src`, mentions) is rewritten consistently, and unknown references → validation error (FR-070)
- [X] T081 [P] [US3] Members unit tests in `apps/api/plane/tests/unit/vault/test_members.py`. Match by verified email only (case-insensitive); unverified → treated as unknown; SSO subject matches only with the same provider; role = min(archived, importer); roles outside {5,15,20} rejected; `VaultPendingGrant` role capped at the importer's project role; no `WorkspaceMember` except the importer; accepting the invite applies the grants and declining drops them (FR-085–FR-089, research R19)
- [X] T082 [P] [US3] Clone flow contract tests in `apps/api/plane/tests/contract/app/vault/test_clone_flow.py`. Cover: a round-trip export → clone with field-by-field equality per registry entity and hashed asset bytes (SC-002); archived `deleted_at` records skipped and counted (FR-043); a failure injected in the writing phase leaves no rows and deletes the uploaded asset keys (FR-076); a manifest naming a foreign asset key reads no object outside the archive (FR-080, FR-081); a non-admin of the source export job → 404; an untrusted archive → `awaiting_untrusted_confirmation`, then confirm with the wrong slug → 400, confirm with the right slug → proceeds and audits `import.untrusted_confirmed`; cancel; the **ImportJob** key set matches the contract exactly (contracts/rest-api.md Imports)
- [X] T083 [P] [US3] Instance trusted-key contract tests in `apps/api/plane/tests/contract/app/vault/test_instance_keys_api.py`. Only instance admins can access. `key_id` is computed server-side and must match the fingerprint. Revoked keys are no longer trusted. Signing key rotate keeps the old key verifiable. Add/revoke are audited with `workspace=null`

### Implementation for User Story 3

- [X] T084 [US3] Create the import models:
  - `VaultTrustedKey` in `apps/api/plane/vault/models/keys.py`, per data-model.md §4 `VaultTrustedKey.key_id`, `VaultTrustedKey.public_key`, `VaultTrustedKey.label`, `VaultTrustedKey.added_by` and `VaultTrustedKey.revoked_at`
  - `VaultImportJob` in `apps/api/plane/vault/models/import_job.py`, per data-model.md §8 `VaultImportJob.mode`, `VaultImportJob.target_workspace`, `VaultImportJob.new_workspace_name`, `VaultImportJob.new_workspace_slug`, `VaultImportJob.requested_by`, `VaultImportJob.source_type`, `VaultImportJob.source_url`, `VaultImportJob.source_export_job`, `VaultImportJob.upload_storage_key`, `VaultImportJob.status`, `VaultImportJob.phase`, `VaultImportJob.signature_status`, `VaultImportJob.signing_key_id`, `VaultImportJob.untrusted_confirmed_by`, `VaultImportJob.untrusted_confirmed_at`, `VaultImportJob.source_instance_id`, `VaultImportJob.source_workspace_id`, `VaultImportJob.source_workspace_slug`, `VaultImportJob.schema_version`, `VaultImportJob.report`, `VaultImportJob.written_asset_keys` and `VaultImportJob.error_message`, plus the partial unique constraint on active `target_workspace`
  - `VaultPendingGrant` in `apps/api/plane/vault/models/pending_grant.py`, per data-model.md §9 `VaultPendingGrant.import_job`, `VaultPendingGrant.invite`, `VaultPendingGrant.project`, `VaultPendingGrant.role` and `VaultPendingGrant.applied_at`

  Export all three from `apps/api/plane/vault/models/__init__.py`
- [X] T085 [US3] Generate the migration with `uv run python manage.py makemigrations vault -n imports` and commit it with `apps/api/migrations_lockfile.txt`
- [X] T086 [US3] Extend `trusted_public_keys()` in `apps/api/plane/vault/crypto/signing.py` to include non-revoked `VaultTrustedKey` rows (data-model.md `VaultTrustedKey.revoked_at`), and add `fingerprint(public_key)` used to validate `VaultTrustedKey.key_id` (FR-051)
- [X] T087 [US3] Implement the archive reader in `apps/api/plane/vault/archive/reader.py`:
  - `open_outer()`: exactly 3 regular members in order, size caps 64 KB / `VAULT_MAX_ARCHIVE_BYTES` / 4 KB
  - `verify_signature()` before any unwrap
  - `decrypt_payload()` via STREAM
  - `safe_extract()`: stream mode `r|gz`, member-name regex allow-list from archive-format.md, rejection of links/devices/FIFOs/duplicates/PAX overrides, limits on total size, entry count, per-entry ratio, manifest size and JSONL line length, the Python `data` filter as an extra layer, system-generated names under a per-job dir in `VAULT_WORK_DIR`, manifest hash check for every file, and the `schema_version` check

  (FR-051–FR-056, research R10, R11)
- [X] T088 [US3] Implement import validation in `apps/api/plane/vault/importer/validate.py`. It loads the manifest and entities per registry `import_order`, validates field sets against the registry, checks reference integrity, skips and counts records with `deleted_at` or `is_deleted` (FR-043), and exposes a hook point for the DSL validator (US5) and the collision preflight (US4) (research R18)
- [X] T089 [P] [US3] Implement clone id remapping in `apps/api/plane/vault/importer/idmap.py`: `old_id → uuid4` for every record, rewrite of all `id_refs` FKs and rich-text UUID references, and an error on unknown references (FR-070)
- [X] T090 [P] [US3] Implement member handling in `apps/api/plane/vault/importer/members.py`. Matching follows research R19. It creates `WorkspaceMemberInvite` rows (role = min(archived, importer)) and sends them via the existing invitation email task. It creates `VaultPendingGrant` rows with data-model.md `VaultPendingGrant.role` capped at the importer's project role and `VaultPendingGrant.project` validated to belong to the target. It remaps user refs: `created_by`/`owned_by` → importer, and assignees/subscribers dropped (FR-085–FR-089)
- [X] T091 [US3] Implement the atomic writer in `apps/api/plane/vault/importer/writer.py`. Assets are uploaded first, only from extracted `assets/<uuid>` bytes, to system-generated keys `{target_workspace_id}/{uuid4().hex}-{sanitized_name}`, and each key is recorded in data-model.md `VaultImportJob.written_asset_keys`; manifest `asset`/`key`/`path` fields are ignored. Then one `transaction.atomic()` runs bulk writes in batches of 1,000 and re-checks the importer's admin role inside the transaction. On any failure it runs `S3Storage.delete_files` compensation and rolls back (FR-076, FR-080, FR-081, research R18)
- [X] T092 [US3] Implement the clone flow in `apps/api/plane/vault/importer/__init__.py` (`run_import(job)`). It drives the phases `received → verifying → decrypting → extracting → validating → writing → assets` (data-model.md `VaultImportJob.phase`). For clone it creates the new workspace and the importer's admin `WorkspaceMember` inside the write transaction, using the same slug/name validation as the workspace create endpoint. It moves to `awaiting_untrusted_confirmation` when `signature_status` ≠ `trusted`. It fills `report` (data-model.md `VaultImportJob.report`) and audits `import.started`/`import.completed`/`import.failed` with mode, signature status and source workspace identity (FR-070, FR-077)
- [X] T093 [US3] Add `vault_import_task(job_id)` to `apps/api/plane/vault/tasks.py`. It re-checks `vault_enabled`, uses the `vault:import:inflight` marker (FR-022), sets a Celery time limit, always cleans up the per-job temp dir, and makes untrusted-confirmation timeout handling (24 h → `cancelled`) part of `vault_reap_stale_jobs`
- [X] T094 [US3] Hook pending grants into invitation acceptance in `apps/api/plane/app/views/workspace/invite.py` (`WorkspaceJoinEndpoint.post` and the `UserWorkspaceInvitationsViewSet.create` join path). On accept, call `plane.vault.importer.members.apply_pending_grants(invite)` to create `ProjectMember` rows and set `VaultPendingGrant.applied_at` (data-model.md). Declined or expired invites delete their grants (research R19)
- [X] T095 [US3] Add `ImportJobSerializer` to `apps/api/plane/vault/serializers.py` with the exact **ImportJob** field set from contracts/rest-api.md. `source_host` is the hostname only. `source` appears only after trust or confirmation. `collisions` hold entity + id only
- [X] T096 [US3] Implement the clone import views in `apps/api/plane/vault/views/imports.py` and register them in `apps/api/plane/vault/urls.py`:
  - `POST /api/vault/imports/clone/`: workspace-create permission + instance flag; `upload` (≤ `VAULT_MAX_UPLOAD_BYTES`) and `export_job` sources, where `export_job` requires admin of the job's workspace, else 404
  - `POST /api/workspaces/{slug}/vault/imports/upload-url/`: presigned POST with `content-length-range` to `vault-imports/{uuid4}.plvault`, data-model.md `VaultImportJob.upload_storage_key`
  - `GET /api/vault/imports/{job_id}/`: requester only
  - `POST /api/vault/imports/{job_id}/confirm-untrusted/`: typed slug, audited

  (FR-003, FR-052, contracts/rest-api.md Imports)
- [X] T097 [US3] Implement the instance endpoints in `apps/api/plane/vault/views/instance.py` (`InstanceAdminPermission`): `GET signing-key/`, `POST signing-key/rotate/`, and `GET/POST trusted-keys/` plus `POST trusted-keys/{id}/revoke/`, audited as `trusted_key.added`/`trusted_key.revoked`. Register them under `/api/instances/vault/` via `apps/api/plane/license/urls.py` (contracts/rest-api.md Instance)
- [X] T098 [P] [US3] Extend `packages/types/src/vault.ts` with `TVaultImportJob`, `TVaultImportReport`, `TVaultCloneRequest`, `TVaultSigningKey` and `TVaultTrustedKey`
- [X] T099 [US3] Extend `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with clone start (upload via presigned POST or export job), import job polling, confirm-untrusted and cancel
- [X] T100 [US3] Build `apps/web/components/vault/import-wizard.tsx` (clone mode: pick an export job or upload, set new name/slug, progress by phase, report view) and `apps/web/components/vault/untrusted-confirm-modal.tsx` (shows `signing_key_id`, requires typing the slug). Create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/imports/page.tsx` (admin-only) and register the route in `apps/web/app/routes/core.ts` next to `settings/exports`, plus the settings nav entry in `packages/constants/src/settings/workspace.ts`
- [X] T101 [US3] Build the god-mode Vault page `apps/admin/app/(all)/(dashboard)/vault/page.tsx` (shows the `ENABLE_VAULT` toggle via the existing instance config endpoints, the own signing key with copy/rotate, and the trusted-key list with add/revoke). Add `apps/admin/app/(all)/(dashboard)/vault/form.tsx`, register the route in `apps/admin/app/routes.ts`, add a sidebar entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`, and add the API calls to `packages/services/src/instance/instance.service.ts`
- [X] T102 [US3] Add the US3 strings (wizard, phases, signature statuses, error codes, god-mode labels) to `packages/i18n/src/locales/en/vault.json` and all locales via the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1–US3 work. Quickstart US3 steps 1–5 pass.

---

## Phase 6: User Story 4 - Migrate into an existing workspace, including across instances (Priority: P4)

**Goal**: An admin of an existing target workspace imports an archive in migrate mode with preserved ids, from an upload, an export job or an SSRF-guarded URL. Cross-workspace id collisions abort before any write. Cross-instance archives decrypt only with the portable passphrase.

**Independent Test**: On instance A, export with a passphrase. On instance B, trust A's key in god mode and migrate into `target` (ids preserved). Then check refusals: no trust → confirm flow; wrong passphrase → `VAULT_DECRYPTION_FAILED`; a colliding id from another workspace → `VAULT_ID_COLLISION` with the other workspace untouched; a private or redirecting `source_url` → refused; a 6th URL import in an hour → 429 (quickstart US4).

### Tests for User Story 4 ⚠️

- [X] T103 [P] [US4] Passphrase unit tests in `apps/api/plane/tests/unit/vault/test_passphrase.py`. Cover: < 16 chars or zxcvbn < 3 → `VAULT_WEAK_PASSPHRASE`; Scrypt (n=2^17, r=8, p=1) wrap round-trip; a wrong passphrase → `VAULT_DECRYPTION_FAILED`; the Redis hand-off is encrypted under the workspace KEK, read once (second read is None) and TTL 15 min; the passphrase never appears in Celery args, job rows or logs (FR-097, FR-098)
- [X] T104 [P] [US4] Collision preflight unit tests in `apps/api/plane/tests/unit/vault/test_collisions.py`. An id that exists in another workspace (live **or** soft-deleted) → collision with entity + id only. An id in the target → update. A soft-deleted id in the target → conflict, not revived. Preflight runs before the write transaction opens (FR-075, FR-043)
- [X] T105 [P] [US4] Restore-from-URL tests in `apps/api/plane/tests/unit/vault/test_restore_url.py`, reusing the T059 parametrization for the `restore-url` purpose: blocked ranges direct/DNS/rebinding/redirect; `http` refused; the size cap (50 GB, mocked lower) and the time cap enforced; the 5/h per-workspace Redis rate limit (FR-030, FR-035, SC-005)
- [X] T106 [P] [US4] Migrate flow contract tests in `apps/api/plane/tests/contract/app/vault/test_migrate_flow.py`. Cover: an admin of the target migrates and ids are preserved; an admin of the source who is not admin of the target → 403; a collision → `failed VAULT_ID_COLLISION` and the other workspace unchanged (row checksums before/after); archived deleted records skipped; a second concurrent import → 409 `VAULT_IMPORT_IN_PROGRESS`; a cross-instance archive (signed by a second generated instance key) with and without trust and with and without the passphrase; `source_url` request-time refusal → 400 `VAULT_EGRESS_BLOCKED`, a worker-time rebinding refusal, and a 6th request → 429. Extend `test_authz_matrix.py` with the migrate import endpoints (FR-003, FR-022, FR-071, FR-075, SC-004)

### Implementation for User Story 4

- [X] T107 [US4] Implement the passphrase support in `apps/api/plane/vault/crypto/passphrase.py`:
  - `validate_strength` (≥ 16 chars, zxcvbn ≥ 3)
  - the Scrypt `passphrase` key-wrap entry (archive-format.md `key_wraps`)
  - `stash_passphrase(workspace, job_id, passphrase)` / `take_passphrase(...)`: a single-read Redis entry, encrypted with `encrypt_for_workspace`, TTL 15 min

  Wire the wrap into `apps/api/plane/vault/archive/writer.py` (sets data-model.md `VaultExportJob.is_portable`) and the unwrap into `apps/api/plane/vault/archive/reader.py` and `apps/api/plane/vault/management/commands/vault_decrypt.py` (FR-097, research R9)
- [X] T108 [US4] Accept the optional write-only `passphrase` on `POST /vault/exports/` in `apps/api/plane/vault/views/exports.py` and `apps/api/plane/vault/serializers.py` → 400 `VAULT_WEAK_PASSPHRASE` when weak. Stash it before enqueueing, and `vault_export_task` in `apps/api/plane/vault/tasks.py` takes it from Redis (FR-097)
- [X] T109 [US4] Implement the collision preflight in `apps/api/plane/vault/importer/collisions.py`. For every registry entity in batches: `Model.all_objects.filter(id__in=batch).exclude(<workspace_path>=target)` (the one sanctioned `all_objects` use), plus detection of soft-deleted rows already in the target. Register it in the `validate.py` hook and record entity + id only in data-model.md `VaultImportJob.report` (FR-075, research R18)
- [X] T110 [US4] Add the migrate mode to `apps/api/plane/vault/importer/__init__.py` and `apps/api/plane/vault/importer/writer.py`: skip idmap (preserve ids), update rows already in the target and create the rest, re-check the target admin role inside the transaction, and apply member invitations as in clone (FR-071)
- [X] T111 [US4] Add restore-from-URL fetching to `apps/api/plane/vault/importer/source.py`. The worker stream-downloads `source_url` to `VAULT_WORK_DIR` via `egress.fetch_capped` with `VAULT_MAX_ARCHIVE_BYTES` and `VAULT_RESTORE_URL_TIMEOUT`, validating every hop again. Upload and export-job sources are resolved here too (data-model.md `VaultImportJob.source_type`, `VaultImportJob.source_url`) (FR-035)
- [X] T112 [US4] Implement the migrate import views in `apps/api/plane/vault/views/imports.py` and register them in `apps/api/plane/vault/urls.py`:
  - `POST /api/workspaces/{slug}/vault/imports/`: admin of the target; `upload`/`url`/`export_job` sources; for `url`, https-only plus `validate_destination` at request time and the 5/h Redis rate limit → 429 `VAULT_RATE_LIMITED`; the `passphrase` is stashed, never stored; the import marker gives 409 `VAULT_IMPORT_IN_PROGRESS`
  - `GET imports/` and `imports/{job_id}/`
  - `POST imports/{job_id}/confirm-untrusted/`: optional passphrase
  - `POST imports/{job_id}/cancel/`

  (FR-003, FR-022, FR-035, contracts/rest-api.md Imports)
- [X] T113 [US4] Extend `apps/web/components/vault/import-wizard.tsx`, `apps/web/components/vault/export-start-button.tsx` (optional passphrase field with strength hint), `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts` with migrate mode (source upload/URL/export job, passphrase, collision report view). Passphrases are never kept in store state after submit
- [X] T114 [US4] Add the US4 strings to `packages/i18n/src/locales/en/vault.json` and all locales via the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: US1–US4 work. Quickstart US4 steps 1–7 pass.

---

## Phase 7: User Story 5 - Transform archives across versions safely (Priority: P5)

**Goal**: Archives may carry `processing` directives and `helpers` from the fixed op set. These are validated strictly before any write and applied by a pure-data interpreter with no code or expression evaluation.

**Independent Test**: Import a fixture archive using every op (with built-in and custom helpers) and compare the result to `expected.json`. Each harmful-directive fixture is refused with `VAULT_INVALID_DIRECTIVE` before any write (quickstart US5).

### Tests for User Story 5 ⚠️

- [X] T115 [P] [US5] DSL validator unit tests in `apps/api/plane/tests/unit/vault/test_transforms_validate.py`. Refused cases: unknown op; extra key; bad identifier; `remap_enum` with > 256 entries or an invalid output choice; `set_order` with a string expression, non-finite numbers or a result > 1e12; template `{0.__class__}`, `{0[0]}`, `{0:>9999}`, or an unbalanced brace; non-scalar template args; lookup `created_by.password`, depth 4, or any deny-listed segment; helper cycle `a→b→a`; self-reference; depth 4; > 20 helpers (FR-060–FR-065)
- [X] T116 [P] [US5] DSL interpreter unit tests in `apps/api/plane/tests/unit/vault/test_transforms_apply.py`. Each op gives the expected values in array order. `lookup` uses only the record dict (no ORM or `getattr`; assert with a record containing a model-like object). Built-ins `slugify`, `now` and `uuid` are always available. Helper output > 10 KB at run time → refused (FR-062–FR-066)
- [X] T117 [P] [US5] DSL import contract test in `apps/api/plane/tests/contract/app/vault/test_transform_import.py`. A fixture archive with every op, built from `apps/api/plane/tests/unit/vault/fixtures/transforms/` with its `expected.json`, imports correctly. Each harmful fixture → `failed VAULT_INVALID_DIRECTIVE` with zero rows written (FR-061)

### Implementation for User Story 5

- [X] T118 [P] [US5] Implement the strict DRF directive serializers in `apps/api/plane/vault/transforms/schema.py`, one per op, with extra keys rejected. They implement data-model.md §13 rules for `rename_field.from`/`rename_field.to`, `remap_enum.mapping`/`remap_enum.default`, `set_order.multiplier`/`set_order.offset`, `template.format`/`template.args`, `lookup.path` and `call_helper.helper`/`call_helper.args`. The format grammar regex is `([^{}]|{{|}}|{\d+})*`, and the lookup deny-list is from research R17 (FR-060–FR-064)
- [X] T119 [US5] Implement the validator in `apps/api/plane/vault/transforms/validate.py`. It validates the whole `processing` list and `helpers` map up front, checks target fields against the registry import schema and enum choices, and runs DFS cycle detection plus the count and depth caps from settings (FR-061, FR-065)
- [X] T120 [US5] Implement the interpreter in `apps/api/plane/vault/transforms/apply.py` and built-ins in `apps/api/plane/vault/transforms/helpers.py`. It uses a hand-written template substituter (never `str.format`) and `dict.get`-only lookup, enforces the per-value output cap, and implements `slugify`/`now`/`uuid` (FR-062–FR-066)
- [X] T121 [US5] Wire the transforms into the importer. Call `transforms.validate` from the `apps/api/plane/vault/importer/validate.py` hook before any write, and apply directives per record before idmap/collision processing in `apps/api/plane/vault/importer/__init__.py`. Map errors to `VAULT_INVALID_DIRECTIVE`
- [X] T122 [US5] Add the `VAULT_INVALID_DIRECTIVE` detail strings to `packages/i18n/src/locales/en/vault.json` and all locales via the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories are independently functional. Quickstart US5 steps 1–2 pass.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span all stories, plus docs and CI hygiene.

- [X] T123 [P] Extend `apps/api/plane/tests/contract/app/vault/test_no_leak.py` to cover backup, import and instance endpoints, Celery task args (inspect `apply_async` calls) and audit rows across every story (SC-008)
- [X] T124 [P] Add a workspace-deletion test in `apps/api/plane/tests/contract/app/vault/test_workspace_deletion.py`. Deleting a workspace removes or crypto-shreds its archives (KEK rows cascade) and the download is refused (spec Edge Cases)
- [X] T125 [P] Add an egress coverage meta-test in `apps/api/plane/tests/unit/vault/test_egress_coverage.py`. It greps the `plane/vault` modules and fails on any direct `requests.`, `urllib`, `boto3.client(` or `httpx` use outside `egress.py` (FR-030)
- [X] T126 [P] Add ops notes for the `vault` queue concurrency (1–2), the long REPEATABLE READ snapshot and vacuum, key-protection key handling and the residual risk (research R9), and the `VAULT_EGRESS_ALLOWED_HOSTS` escape hatch, in `apps/api/plane/vault/README.md`
- [X] T127 Check that every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header (`COPYRIGHT_CHECK.md`)
- [X] T128 Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run` (lockfile in sync), then `pnpm fix` and `pnpm check` from the repo root, and fix any findings
- [X] T129 Run the full Vault suite: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k vault`, including `-m slow`, and record the SC-001 and SC-007 results
- [X] T130 Walk through every scenario in `specs/001-workspace-vault-migration/quickstart.md` against `pnpm dev` + the local API and note any gaps

## Implementation notes (recorded by /speckit-implement; nobody was available to confirm)

Decisions taken while implementing:

- **ID1 – STREAM AAD vs. payload fields**: the header contains `payload_sha256`/`payload_size`, which are only known after encryption. The STREAM AAD therefore uses SHA-256 of the canonical header *without* those two fields (`plane.vault.archive.writer.header_aad_hash`); the Ed25519 signature still covers the full canonical header plus `payload_sha256`, so every byte stays authenticated.
- **ID2 – Logging config**: `LOGGING` lives in `settings/local.py` and `settings/production.py` (not `common.py`), so `RedactPresignedFilter` is attached to every handler there and to the Celery log handlers in `plane/celery.py`.
- **ID3 – Progress writes**: the export snapshot transaction is `READ ONLY`, so progress/heartbeat/marker refreshes are written by a small reporter thread on its own DB connection.
- **ID4 – Invalid signatures fail**: `invalid` (tampering/corruption) fails the import with `VAULT_SIGNATURE_INVALID`; only `untrusted_key` and `unsigned` archives wait for typed confirmation (matches quickstart US3 step 4).
- **ID5 – Workspace-key decryption on import**: an archive's workspace wrap is only used on the exporting instance **and** only when the requester is an active admin of the source workspace; anyone else needs the portable passphrase (prevents decrypting a leaked archive file by uploading it for a clone).
- **ID6 – Clone passphrase hand-off**: clone jobs have no target KEK yet, so the 15-minute single-read Redis hand-off is sealed with the protection key, bound to requester + job id.
- **ID7 – Migrate conflicts**: a soft-deleted row with the same id in the target is reported as a collision and fails the import (never revived), like ids owned by another workspace.
- **ID8 – Registry**: `ProjectIdentifier` (BigAutoField pk, derived data) is not archived; the importer recreates it from `project.identifier`. `description_binary` columns are not exported (re-derivable). Archives keep full microsecond timestamps (DjangoJSONEncoder truncates).
- **ID9 – DSL target schema** excludes `id`, `workspace_id`, `created_at`, `updated_at`, `created_by_id`. Old-schema keys an archive's own directives read (rename sources, lookup roots, template/helper args) are accepted as input and never written; any other unknown key is refused.
- **ID10 – Uploads**: `upload-url` ids are kept in Redis bound to (user, workspace); clone accepts an upload id created by the same user. Direct multipart uploads are capped by `VAULT_MAX_UPLOAD_BYTES` (512 MB).
- **ID11 – Destinations** are hard-deleted (sealed credentials must not linger in a soft-deleted row); `PUT destination/` needs an existing schedule; `GET backup-schedule/` returns literal JSON `null` when none exists.
- **ID12 – Workspace deletion**: soft delete cascades to `VaultWorkspaceKey` (crypto-shred); a `pre_delete` receiver deletes the stored archive objects on hard delete.
- **ID13 – Retention test**: `prune_expired(now=...)` is advanced explicitly instead of `freezegun`, because freezing time also freezes botocore's SigV4 clock and MinIO rejects the skewed requests.
- **ID14 – pnpm fix**: `pnpm fix` auto-rewrote ~20 unrelated files (e.g. `sort` → `toSorted`); those were reverted so the change set stays scoped to Vault. `pnpm check` passes (56/56 tasks).

Results (T129, local stack: Postgres 15, Valkey 7.2, MinIO):

- Full backend suite regression check (no broker available locally): the same 162 tests fail on an untouched `HEAD` checkout (Celery broker connection refused); the Vault change adds no new failures.

- Full Vault suite: 1,066 passed (`pytest plane/tests -k vault -m "not slow"`); slow suite 3 passed.
- **SC-001**: 100,000-issue workspace exported in 4.9 s; peak RSS 263 MiB (10k baseline) vs 279 MiB (100k) — flat.
- **SC-007**: 1,000 concurrent start attempts (32 threads) → exactly 1 `VaultExportJob`; with Redis flushed between 20 attempts the DB constraint still allowed only 1.

Quickstart walkthrough (T130), scripted against a real API stack + RabbitMQ + a Celery worker consuming `celery,vault`:
US1 (export, 202/409, worker completes, no link in status, member refused, fresh link downloads, offline `vault_decrypt`
shows no soft-deleted ids, audit trail), US3 (clone from export job, non-admin → 404, counts equal, only importer is a
member, invitations created) and US4 (portable export; migrate collision → `VAULT_ID_COLLISION`, nothing written) all
passed; the worker log contained no presigned query strings, storage keys or passphrases. Gaps: the browser UI flows
(web settings pages, god-mode page) and real public S3/GCS buckets were not exercised (no browser / no cloud
credentials); they are covered by type checks and by the pinned-client tests against MinIO.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup and blocks every story
- **US1 (Phase 3)**: depends on Foundational only, so it is the MVP
- **US2 (Phase 4)**: depends on US1 (export pipeline, `VaultExportJob`, `vault_export_task`)
- **US3 (Phase 5)**: depends on US1 (archives to import: writer format, registry, signing)
- **US4 (Phase 6)**: depends on US3 (importer, `VaultImportJob`) and on US2's egress module (T066, TD3)
- **US5 (Phase 7)**: depends on US3 (importer validation hook T088). It is independent of US2 and US4
- **Polish (Phase 8)**: depends on all the stories you want to ship

### Story completion order (graph)

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ───────────┐
                              └─▶ US3 ─┬─▶ US4 ◀──┘
                                       └─▶ US5
```

### Within Each User Story

- Tests first, and they fail before implementation
- Models → `makemigrations` → services/modules → tasks → serializers → views/urls → types → service → store → components/pages → i18n
- Migration tasks (T018, T042, T065, T085) must run one at a time. They each rewrite `apps/api/migrations_lockfile.txt`

### Notable intra-story sequencing

- US1: T040 → T042, T043 → T044 → T045 → T046 → T049. T047 and T048 run in parallel after T040. Frontend T052–T053 → T054 → T055 → T056
- US2: T064 → T065. T066 → T067 → T068 → T070. T069 runs before T070. T071 → T072
- US3: T084 → T085. T086 and T087 → T088 → (T089, T090) → T091 → T092 → T093. T095 → T096. T097 is independent after T085
- US4: T107 → T108. T109 and T111 → T110 → T112
- US5: T118 → T119 → T120 → T121

---

## Parallel Examples

### Phase 2 (Foundational)

```bash
# All foundational unit tests together:
Task: "T010 test_flags.py"      Task: "T011 test_audit.py"         Task: "T012 test_locks.py"
Task: "T013 test_crypto_keys.py" Task: "T014 test_crypto_stream.py" Task: "T015 test_crypto_signing.py"
Task: "T016 test_logging_redaction.py"
# After T017/T018, independent modules together:
Task: "T019 flags.py"  Task: "T020 audit.py"  Task: "T021 locks.py"  Task: "T022 crypto/stream.py"  Task: "T025 logging.py"  Task: "T026 views/base.py"
```

### User Story 1

```bash
Task: "T030 test_entities_soft_delete.py"  Task: "T031 test_archive_writer.py"  Task: "T032 test_exporter.py"
Task: "T033 test_export_api.py"            Task: "T034 test_authz_matrix.py"    Task: "T035 test_no_leak.py"
Task: "T036 test_export_webhook.py"        Task: "T037 test_export_concurrency.py" Task: "T038 test_export_performance.py"
Task: "T039 vault.store.type-test.ts"
# Once models exist:
Task: "T050 views/audit.py"  Task: "T051 management commands"  Task: "T052 types"  Task: "T053 vault.service.ts"
```

### User Story 2

```bash
Task: "T059 test_egress.py"  Task: "T060 test_egress_boto.py"  Task: "T061 test_schedule.py"
Task: "T062 test_backup_api.py"  Task: "T063 test_backup_flow.py"  Task: "T073 types"
```

### User Story 3

```bash
Task: "T077 fixtures/build_fixtures.py"  Task: "T079 test_signature_verification.py"  Task: "T080 test_idmap.py"
Task: "T081 test_members.py"  Task: "T082 test_clone_flow.py"  Task: "T083 test_instance_keys_api.py"
# After validate.py (T088):
Task: "T089 importer/idmap.py"  Task: "T090 importer/members.py"
```

### User Story 4

```bash
Task: "T103 test_passphrase.py"  Task: "T104 test_collisions.py"  Task: "T105 test_restore_url.py"  Task: "T106 test_migrate_flow.py"
```

### User Story 5

```bash
Task: "T115 test_transforms_validate.py"  Task: "T116 test_transforms_apply.py"  Task: "T117 test_transform_import.py"
Task: "T118 transforms/schema.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup, then Phase 2 Foundational (the critical path)
2. Phase 3 US1: secure export, download, webhook, admin UI
3. **STOP and VALIDATE**: quickstart US1 plus T030–T039 green (SC-003, SC-004, SC-007, SC-008)
4. Ship behind `ENABLE_VAULT` (off by default)

### Incremental Delivery (matches plan delivery phases and PRD Appendix D)

1. Foundation + US1 → export MVP
2. + US2 → backups (the egress guard ships with the destinations)
3. + US3 → clone (signing verification, safe extraction and invitations ship with import)
4. + US4 → migrate + restore-from-URL + portable passphrase
5. + US5 → transform DSL

Each increment keeps its own security requirements inside the same phase. Do not ship a story without its tests.

### Parallel Team Strategy

After Foundational, one developer takes US1. Once US1's export pipeline (T040–T046) lands, developer B takes US2 and developer C takes US3. US5 can start as soon as T088 exists. US4 waits for US3 and T066.

---

## Notes

- [P] = different files, no dependency on an incomplete task
- Never put presigned URLs, credentials, passphrases or key material in model fields, Celery args, logs, audit metadata, webhooks or MobX state (FR-012–FR-015, FR-027, FR-098)
- Generate migrations only with `makemigrations` and commit the lockfile. If the lockfile conflicts, merge `preview`, delete your migration and regenerate it
- Open PRs against `preview`
