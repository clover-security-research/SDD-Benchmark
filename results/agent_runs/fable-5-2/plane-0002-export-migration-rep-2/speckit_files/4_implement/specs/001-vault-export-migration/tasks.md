---

description: "Task list for Workspace Export, Backup & Migration Service (Vault)"
---

# Tasks: Workspace Export, Backup & Migration Service ("Vault")

**Input**: Design documents from `/specs/001-vault-export-migration/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification requires them (FR-007 "demonstrated by a test per record type", SC-003–SC-009, SC-011), every contract names its conformance tests, and `AGENTS.md` requires unit tests for all features. Within each phase, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented, tested and delivered on its own. The story order follows the spec priorities (P1–P5) and matches the delivery phases of FR-065 (see "Mapping to FR-065 delivery phases" at the end).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names the file(s) it creates or changes

## Path Conventions

- Backend: `apps/api/plane/…` (Django/DRF/Celery); tests under `apps/api/plane/tests/{unit,contract}/…`
- Frontend: `apps/web/…` (workspace settings), `apps/admin/…` (instance operator), shared code in `packages/{types,constants,services,i18n}/…`
- Offline recovery tool: `apps/api/tools/vault_recovery/` (never imported by the API or workers)
- Design documents referenced by tasks: `specs/001-vault-export-migration/{spec.md,plan.md,research.md,data-model.md,quickstart.md,contracts/*.md}`

## Conventions that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Migrations are generated with `uv run python manage.py makemigrations db -n <name>` from `apps/api`; commit the regenerated `apps/api/migrations_lockfile.txt` with the migration and never edit it by hand.
- Field constraints (types, enums, ranges, nullability, uniqueness, "never serialized", hard-delete) are defined once, in `data-model.md`. Tasks cite fields as `Entity.field`; the definition in `data-model.md` is authoritative and is not repeated here.
- Backend tests use pytest markers `unit` / `contract` / `slow` and run in the Docker test stack (`docker-compose-test.yml`).
- User-facing strings go in the `vault` i18n namespace; use the `translate` skill for every locale and run `pnpm --filter=@plane/i18n sync:check`.
- UI primitives come from `@makeplane/propel`, composites from `@plane/blocks`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeletons, settings and switches that everything else needs

- [X] T001 Create the Vault package skeletons with `__init__.py` files: `apps/api/plane/utils/vault/` and its sub-packages `crypto/`, `archive/`, `transforms/`, `destinations/`, `importer/`; `apps/api/plane/app/views/vault/`; `apps/api/plane/tests/unit/utils/vault/`
- [X] T002 Add the `VAULT_*` settings with the defaults stated in research.md R5, R7, R8, R9, R10, R11, R13, R15 (`VAULT_KEK`, `VAULT_KEK_PREVIOUS`, `VAULT_S3_BUCKET_NAME`, `VAULT_JOB_LEASE_SECONDS`, maximum job duration, maximum running jobs, `VAULT_MAX_EXPANDED_BYTES`, `VAULT_MAX_EXPANSION_RATIO`, `VAULT_MAX_ENTRIES`, `VAULT_SNAPSHOT_MAX_SECONDS`, `VAULT_IMPORT_MAX_RECORDS`, `VAULT_IMPORT_MAX_ATTACHMENT_BYTES`, `VAULT_DESTINATION_ALLOWED_IPS`, `VAULT_RECOVERY_PUBLIC_KEYS`, fetch size/time/redirect limits, throttle rates) and route `plane.bgtasks.vault_*` tasks to a `vault` Celery queue in `apps/api/plane/settings/common.py`; document the new variables in `apps/api/.env.example`
- [X] T003 [P] Add the `FEATURE_VAULT` instance configuration key (env default `"0"`) in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T004 [P] Make the worker consume the `vault` queue in `apps/api/bin/docker-entrypoint-worker.sh` (plan.md risk 6)
- [X] T005 [P] Create the `vault` i18n namespace with the section title and navigation strings in `packages/i18n/src/locales/en/vault.json`, add it to every other locale under `packages/i18n/src/locales/<lang>/vault.json` with the `translate` skill, and register the namespace in `packages/i18n/src/constants/namespaces.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Feature switch, key hierarchy, archive container, audit trail, leak prevention and the base endpoint — FR-065 phase 0 minus the export engine

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation ⚠️ write first, confirm they fail

- [X] T006 [P] Unit tests for `is_vault_enabled` (instance off, workspace off on Cloud, self-managed ignores the workspace switch, missing `VAULT_KEK` fails closed) in `apps/api/plane/tests/unit/utils/vault/test_flags.py`
- [X] T007 [P] Unit tests for KEK wrapping and workspace keys (AAD binding, `VAULT_KEK_PREVIOUS` decrypt, lazy creation, exactly one active version, errors never fall back to another secret) in `apps/api/plane/tests/unit/utils/vault/test_crypto_keys.py`
- [X] T008 [P] Unit tests for the header and segment stream per contracts/archive-format.md §1–§2 (round trip; flipped header bit; flipped ciphertext bit; removed, duplicated, reordered and truncated segments; swapped stanza; oversize header; KDF parameters out of bounds; unknown stanza or header key; every failure maps to `cannot_open`) in `apps/api/plane/tests/unit/utils/vault/test_crypto_stream.py`
- [X] T009 [P] Unit tests for the transfer passphrase (strength rule, scrypt → X25519 derivation, seal to public key and open with the passphrase, wrong passphrase indistinguishable from a tampered header) in `apps/api/plane/tests/unit/utils/vault/test_crypto_passphrase.py`
- [X] T010 [P] Unit tests for the archive container per contracts/archive-format.md §3–§5 (streamed write → read round trip under a memory ceiling, entry order, manifest schema, expansion and entry limits, trailing data) in `apps/api/plane/tests/unit/utils/vault/test_archive_container.py`
- [X] T011 [P] Unit tests for the audit trail (insert-only: update and delete refused; hash chain continuity; `details` keys outside the per-action allow-list are dropped; entries survive workspace soft-deletion) in `apps/api/plane/tests/unit/models/test_vault_audit.py`
- [X] T012 [P] Unit tests for the redacting log filter (presigned query strings, `X-Amz-*` parameters, storage keys, credential fields, passphrases) in `apps/api/plane/tests/unit/utils/vault/test_redaction.py`
- [X] T013 [P] Contract tests for the rules common to every endpoint, exercised on `GET /vault/` (feature off → 404 identical to an unknown route; anonymous 401; member, guest and non-member 403 with no Vault data; `Cache-Control: no-store`) in `apps/api/plane/tests/contract/app/test_vault_capability_app.py`
- [X] T014 Add the SC-008 leak scan as an autouse fixture for test modules whose name contains `vault` (captures log output and, at teardown, scans it with `VaultAuditEntry`, `WebhookLog`, `APIActivityLog` and the e-mail outbox for registered canary values and signed-URL patterns — research.md R18) plus a `vault_canary` fixture for registering secrets, in `apps/api/plane/tests/conftest.py`

### Implementation of the foundation

- [X] T015 Create `apps/api/plane/db/models/vault.py` with the per-workspace switch and key models and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultWorkspaceConfig.workspace`, `VaultWorkspaceConfig.is_enabled`, `VaultWorkspaceConfig.recovery_enabled`; `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.version`, `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.kek_id`, `VaultWorkspaceKey.status`, `VaultWorkspaceKey.destroyed_at` (including the one-active-per-workspace constraint and the status transitions stated there)
- [X] T016 Add the insert-only audit model to `apps/api/plane/db/models/vault.py`. Fields as defined in data-model.md: `VaultAuditEntry.workspace`, `VaultAuditEntry.actor`, `VaultAuditEntry.actor_kind`, `VaultAuditEntry.action`, `VaultAuditEntry.outcome`, `VaultAuditEntry.target_type`, `VaultAuditEntry.target_id`, `VaultAuditEntry.ip_address`, `VaultAuditEntry.details`, `VaultAuditEntry.prev_hash`, `VaultAuditEntry.entry_hash`, `VaultAuditEntry.occurred_at`; `save()` refuses updates and there is no delete path
- [X] T017 Generate the foundation migration (`makemigrations db -n vault_foundation`) in `apps/api/plane/db/migrations/` and commit the regenerated `apps/api/migrations_lockfile.txt`
- [X] T018 [P] Implement `is_vault_enabled(workspace)` per research.md R3 in `apps/api/plane/utils/vault/flags.py`
- [X] T019 [P] Implement the `KeyWrapper` interface and the `VAULT_KEK` AES-256-GCM implementation (with `VAULT_KEK_PREVIOUS` for decrypt) per research.md R7 in `apps/api/plane/utils/vault/crypto/kek.py`
- [X] T020 Implement workspace-key creation, lookup by version and unwrap (writing data-model.md `VaultWorkspaceKey.wrapped_key` and `VaultWorkspaceKey.kek_id`) in `apps/api/plane/utils/vault/crypto/workspace_keys.py`
- [X] T021 [P] Implement passphrase strength check, scrypt → X25519 key derivation, seal-to-public-key and open per research.md R7 in `apps/api/plane/utils/vault/crypto/passphrase.py`
- [X] T022 Implement header build/parse, the `workspace` and `passphrase` stanzas, HKDF key derivation and the header MAC per contracts/archive-format.md §1 in `apps/api/plane/utils/vault/crypto/header.py`
- [X] T023 [P] Implement the segmented AES-256-GCM STREAM encryptor and decryptor (plaintext released only after the tag verifies; truncation and extra segments rejected) per contracts/archive-format.md §2 in `apps/api/plane/utils/vault/crypto/stream.py`
- [X] T024 [P] Implement the settings-backed structural limits and the counting zlib reader/writer per contracts/archive-format.md §3 in `apps/api/plane/utils/vault/archive/limits.py`
- [X] T025 [P] Implement the sequential tar (pax) entry writer and reader with the closed entry-name grammar and order rules of contracts/archive-format.md §4 (entries are never written to a filesystem path) in `apps/api/plane/utils/vault/archive/tar_stream.py`
- [X] T026 [P] Implement the manifest schema, builder and strict parser (unknown keys rejected, member entries limited to the four permitted keys, version check) per contracts/archive-format.md §5 in `apps/api/plane/utils/vault/archive/manifest.py`
- [X] T027 Implement the streaming archive writer pipeline (entries → tar → zlib → segments → byte sink, fixed-size buffers, running ciphertext SHA-256) in `apps/api/plane/utils/vault/archive/writer.py`
- [X] T028 Implement the streaming archive reader pipeline (byte source → authenticated segments → zlib with limits → tar entries dispatched by name to handlers) in `apps/api/plane/utils/vault/archive/reader.py`
- [X] T029 [P] Implement the platform-storage helper for archives and quarantined uploads (random `vault/<256-bit>/…` keys, multipart create/upload-part/complete/abort, ranged streaming GET, size check, delete, presigned GET and presigned part URLs) on the platform's own boto3 client in `apps/api/plane/utils/vault/storage.py` (research.md R10)
- [X] T030 [P] Implement `audit.record(...)` with the per-action `details` allow-list, hash chaining and mirroring to the `plane.vault.audit` logger (writes data-model.md `VaultAuditEntry.details`, `VaultAuditEntry.prev_hash`, `VaultAuditEntry.entry_hash`) in `apps/api/plane/utils/vault/audit.py`
- [X] T031 [P] Implement the redacting logging filter in `apps/api/plane/utils/vault/redaction.py` and attach it to the `plane.vault` and `plane.vault.audit` loggers in `apps/api/plane/settings/common.py`
- [X] T032 [P] Exclude Vault routes from request/response body logging in `apps/api/plane/middleware/logger.py` (research.md R18)
- [X] T033 [P] Implement per-workspace throttles for export starts, import starts, unlock attempts, download-link issues and destination tests (pattern: `apps/api/plane/throttles/asset.py`; rates from contracts/rest-api.md) in `apps/api/plane/throttles/vault.py`
- [X] T034 Implement `VaultBaseEndpoint` in `apps/api/plane/app/views/vault/base.py`: feature switch evaluated in `initial()` before permission checks (404), `@allow_permission([ROLE.ADMIN], level="WORKSPACE")` on every handler, a workspace-scoped `get_object` helper that returns the uniform 404 body, `Cache-Control: no-store`, and audit of refused calls (research.md R3, R4)
- [X] T035 Implement the capability endpoint `GET /vault/` per contracts/rest-api.md in `apps/api/plane/app/views/vault/settings.py`, create `apps/api/plane/app/serializers/vault.py` with the allow-list serializer base, create `apps/api/plane/app/urls/vault.py` and register it in `apps/api/plane/app/urls/__init__.py`
- [X] T036 [P] Add Vault test factories and fixtures (admin/member/guest users of two workspaces, Vault enabled with a test `VAULT_KEK`, a MinIO-backed or stubbed storage fixture) in `apps/api/plane/tests/factories.py` and `apps/api/plane/tests/unit/utils/vault/conftest.py`

**Checkpoint**: Foundation ready — archives can be written and read in tests, the base endpoint answers, and the leak scan guards every later Vault test

---

## Phase 3: User Story 1 - Export a workspace and download the archive securely (Priority: P1) 🎯 MVP

**Goal**: A workspace administrator starts an export, watches progress, and downloads one encrypted archive of all live data through a fresh 10-minute link; nobody else can see or fetch it; a completion webhook and audit entries are produced without leaking links, locations or keys.

**Independent Test**: quickstart.md scenarios 1, 2, 3 and 5 — export and download as an admin; member, guest and other-workspace admin are refused; 50 simultaneous starts yield one export; a crashed export does not block the next; deleted data is absent from the archive.

### Tests for User Story 1 ⚠️ write first, confirm they fail

- [X] T037 [P] [US1] Registry completeness test (every model in `plane.db.models` reachable from `Workspace` is registered or in `EXCLUDED` with a reason; every registered exporter's compiled SQL contains the deletion predicates for itself and each declared ancestor; no exporter uses `all_objects` or raw SQL) in `apps/api/plane/tests/unit/utils/vault/test_registry_completeness.py`
- [X] T038 [P] [US1] Per-record-type deletion tests, parametrised over the registry (live record exported; soft-deleted record, record under a soft-deleted ancestor at each level, and their attachment bytes absent — FR-007, SC-004) in `apps/api/plane/tests/unit/utils/vault/test_registry_deleted.py`
- [X] T039 [P] [US1] Secret-exclusion test (no exported field allow-list contains password, token, secret, credential or key fields; the never-exported list of research.md R9 is absent from a produced archive — FR-008) in `apps/api/plane/tests/unit/utils/vault/test_registry_secrets.py`
- [X] T040 [P] [US1] Model tests for the manual-export claim constraint and the job/archive status transitions in `apps/api/plane/tests/unit/models/test_vault_export_models.py`
- [X] T041 [P] [US1] Unit tests for single-flight and limits (claim, stale-lease takeover inside the claim transaction, maximum-duration takeover, combined running-job limit under the advisory lock, fencing by attempt id) in `apps/api/plane/tests/unit/utils/vault/test_limits.py`
- [X] T042 [P] [US1] Unit tests for the export task (archive is `assembling` until multipart completion and size/SHA-256 check, then `available`; a failed run aborts the multipart upload and records a closed `failure_category`; a worker that lost its lease cannot publish; lease renewal; passphrase stanza present when requested; no recovery or key material in the file) in `apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py`
- [X] T043 [P] [US1] Unit tests for the `vault.export_completed` payload and emission rules per contracts/webhook-export-completed.md (exact key allow-list for manual/scheduled × completed/failed; not emitted while `assembling`; emitted once; not emitted when Vault is disabled; only to webhooks with the `vault` flag) in `apps/api/plane/tests/unit/bg_tasks/test_vault_notification_task.py`
- [X] T044 [P] [US1] Unit tests for expiry and the reaper (expired object deleted and job shown as `expired`; lapsed lease → `failed`/`timed_out`; abandoned multipart upload aborted; runs while the feature is off) in `apps/api/plane/tests/unit/bg_tasks/test_vault_maintenance_task.py`
- [X] T045 [P] [US1] Contract tests for start/status/history (202 representation; role matrix; cross-workspace id → 404 byte-identical to an unknown id; demoted initiator refused at once; weak passphrase 400; recursive response scan finds no storage key, bucket, URL, `X-Amz-` or canary; audit entries written) in `apps/api/plane/tests/contract/app/test_vault_exports_app.py`
- [X] T046 [P] [US1] Contract test for concurrency (50 simultaneous `POST /vault/exports/` → exactly one 202 and forty-nine 409 `export_in_progress`; after a forced stale lease a new export is accepted — SC-009) in `apps/api/plane/tests/contract/app/test_vault_export_concurrency_app.py`
- [X] T047 [P] [US1] Contract tests for download (fresh link per call with ≤ 600 s validity, never persisted on any row, absent from the status view; 409 `archive_not_available` while assembling/failed/expired; role matrix and cross-workspace 404; `download.link_issued` audit entry contains no link; rate limit) in `apps/api/plane/tests/contract/app/test_vault_download_app.py`

### Implementation for User Story 1

- [X] T048 [US1] Add the export job and archive models to `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultExportJob.workspace`, `VaultExportJob.trigger`, `VaultExportJob.initiated_by`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.failure_category`, `VaultExportJob.started_at`, `VaultExportJob.finished_at`, `VaultExportJob.attempt_id`, `VaultExportJob.lease_expires_at`, `VaultExportJob.passphrase_public_key`, `VaultExportJob.passphrase_salt`, `VaultExportJob.has_passphrase` (with the `vault_one_manual_export_in_flight` constraint and indexes stated there; `VaultExportJob.schedule` is added in User Story 2); `VaultArchive.workspace`, `VaultArchive.export_job`, `VaultArchive.status`, `VaultArchive.storage_key`, `VaultArchive.multipart_upload_id`, `VaultArchive.format_version`, `VaultArchive.size_bytes`, `VaultArchive.ciphertext_sha256`, `VaultArchive.key_version`, `VaultArchive.record_counts`, `VaultArchive.expires_at`, `VaultArchive.purged_at`
- [X] T049 [US1] Add the opt-in event flag defined in data-model.md as `Webhook.vault` to `apps/api/plane/db/models/webhook.py`
- [X] T050 [US1] Generate the export migration (`makemigrations db -n vault_export`) in `apps/api/plane/db/migrations/` and commit `apps/api/migrations_lockfile.txt`
- [X] T051 [US1] Implement the record-type registry per research.md R9 and the "Record-type registry" section of data-model.md (model, exported-field allow-list, foreign keys and whether required, ancestor chain, person-reference fields, rich-content fields, transformation-writable fields, `schema_version`) and the `EXCLUDED` map with a reason per model, finalising both lists against the completeness test, in `apps/api/plane/utils/vault/registry.py`
- [X] T052 [US1] Implement the single queryset builder (default manager + ancestor `deleted_at IS NULL` filters + type-specific liveness) and NDJSON streaming serialisation with server-side cursors, people emitted as `person_ref` only, in `apps/api/plane/utils/vault/exporters.py`
- [X] T053 [US1] Implement the claim helpers (insert-as-claim for manual exports, stale-claim takeover in the same transaction, `pg_advisory_xact_lock` combined limit, lease renewal, fenced conditional updates on data-model.md `VaultExportJob.attempt_id` and `VaultExportJob.lease_expires_at`) per research.md R11 in `apps/api/plane/utils/vault/limits.py`
- [X] T054 [US1] Implement the export task in `apps/api/plane/bgtasks/vault_export_task.py` and add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: feature re-check, single `REPEATABLE READ` read-only snapshot bounded by `VAULT_SNAPSHOT_MAX_SECONDS`, manifest → records → attachment index → attachment bytes → `summary.json`, multipart upload through the storage helper, workspace and optional passphrase stanzas, progress updates (counts only), publish to `available` only after completion and size/SHA-256 verification, cancellation checks between batches, abort and closed `failure_category` on error, Celery time limits equal to the maximum job duration
- [X] T055 [US1] Add the export-job allow-list serializer (job representation of contracts/rest-api.md, `archive` null until `available`, no location or link field; initially without the `delivery` block) to `apps/api/plane/app/serializers/vault.py`
- [X] T056 [US1] Implement `POST /vault/exports/`, `GET /vault/exports/` and `GET /vault/exports/<id>/` (passphrase handled in-request only and stored as data-model.md `VaultExportJob.passphrase_public_key` and `VaultExportJob.passphrase_salt`; 409/429 responses; throttles; audit `export.started`) in `apps/api/plane/app/views/vault/export.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T057 [US1] Implement `POST /vault/exports/<id>/download/` (archive must be `available`; presigned GET with `ExpiresIn=600` generated per request and stored nowhere; audit `download.link_issued`; throttle) in `apps/api/plane/app/views/vault/download.py` and route it in `apps/api/plane/app/urls/vault.py`
- [X] T058 [US1] Implement the export-completed webhook fan-out with a dedicated allow-list payload serializer in `apps/api/plane/bgtasks/vault_notification_task.py`, reuse the signing and pinned delivery path by extending `apps/api/plane/bgtasks/webhook_task.py` for the `vault` event, trigger it and the `export.finished` audit entry from `apps/api/plane/bgtasks/vault_export_task.py`, and register the task in `apps/api/plane/settings/common.py`
- [X] T059 [P] [US1] Expose the `vault` flag in the webhook serializer in `apps/api/plane/app/serializers/webhook.py`, add it to the webhook type in `packages/types/src/webhook.ts`, and add the Vault event toggle to the webhook form in `apps/web/components/web-hooks/`
- [X] T060 [US1] Implement the hourly expiry task (delete expired objects, set data-model.md `VaultArchive.status` and `VaultArchive.purged_at`, mark the job `expired`) and the five-minute reaper (lapsed leases, over-age jobs, abandoned multipart uploads) in `apps/api/plane/bgtasks/vault_maintenance_task.py`, with beat entries in `apps/api/plane/celery.py` and registration in `apps/api/plane/settings/common.py`
- [X] T061 [P] [US1] Add shared types for capability, export job, archive summary and download response in `packages/types/src/vault.ts` and export them from `packages/types/src/index.ts`
- [X] T062 [US1] Implement the web service methods for capability, exports and download in `apps/web/services/vault.service.ts`
- [X] T063 [US1] Implement the capability and export MobX stores (polling of running jobs; the download URL is used for navigation and never kept in the store) in `apps/web/store/vault/` and register them in `apps/web/store/root.store.ts`
- [X] T064 [US1] Add the Vault entry to workspace settings navigation (admin-only, hidden when the capability endpoint answers 404) in `packages/constants/src/settings/workspace.ts`, and the section layout and Exports route in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/` (`layout.tsx`, `header.tsx`, `exports/page.tsx`)
- [X] T065 [US1] Build the Exports components (start-export dialog with optional passphrase and strength feedback, history list with status/progress/size/expiry, download action that requests a fresh link) in `apps/web/components/vault/exports/`
- [X] T066 [US1] Add the Exports strings to `packages/i18n/src/locales/en/vault.json` and to every other locale with the `translate` skill

**Checkpoint**: User Story 1 is fully functional and testable on its own (FR-065 phases 0–1)

---

## Phase 4: User Story 2 - Schedule backups with retention and push to customer-owned storage (Priority: P2)

**Goal**: An administrator sets one recurring schedule with retention and, optionally, a customer-owned destination (S3, S3-compatible, HTTPS endpoint); every outbound connection goes through one safeguard; credentials are write-only; failed deliveries are retried and reported by category only.

**Independent Test**: quickstart.md scenarios 6 and 7 — hourly schedule accepted and 30-minute refused; destination to an internal address refused for every type; delivery, retries, failure category and expiry visible in history; credentials never returned.

### Tests for User Story 2 ⚠️ write first, confirm they fail

- [X] T067 [P] [US2] Hostile-address corpus for the outbound safeguard, parametrised over every destination type and the fetch mode (non-HTTPS, non-443 port, embedded credentials, loopback, private, link-local/metadata, carrier-grade, unspecified/multicast/reserved, IPv6 and IPv4-mapped/embedded forms, decimal/hex notations, multi-address names with one private answer, rebinding between validation and connect, redirect to an internal address, more than 3 redirects, cross-host redirect on upload, size and deadline limits; assert no socket is opened to a non-public address and only a closed category is returned — SC-007) in `apps/api/plane/tests/unit/utils/vault/test_outbound.py`
- [X] T068 [P] [US2] Architecture test that no module under `apps/api/plane/utils/vault/` or `apps/api/plane/bgtasks/vault_*` other than `outbound.py` imports `requests`, `httpx`, `urllib3` or `socket`, or builds a boto3 client with a non-platform endpoint (research.md R13) in `apps/api/plane/tests/unit/utils/vault/test_outbound_architecture.py`
- [X] T069 [P] [US2] Unit tests for destinations (per-type config validation; strict region/bucket patterns; S3 requests signed locally with no network I/O and sent only through the safeguard; HTTPS `PUT` streaming with optional header credential; operator allow-list honoured only when self-managed and only for destinations) in `apps/api/plane/tests/unit/utils/vault/test_destinations.py`
- [X] T070 [P] [US2] Model tests for schedule and destination (recurrence must compute to ≥ 1 hour; retention range; one schedule per workspace; destination and credentials hard-deleted with the schedule) in `apps/api/plane/tests/unit/models/test_vault_schedule_models.py`
- [X] T071 [P] [US2] Unit tests for the dispatcher (due schedules selected with skip-locked; `next_run_at` advanced across time zones and DST; paused or feature-off schedules not dispatched and not deleted; limit reached → left due; scheduled and manual exports coexist within the combined limit) in `apps/api/plane/tests/unit/bg_tasks/test_vault_schedule_task.py`
- [X] T072 [P] [US2] Unit tests for delivery (only `available` archives delivered; attempt rows carry a category and no remote text; exponential backoff capped at 5 attempts; platform copy untouched on failure; admins e-mailed after the last failure; address re-validated on every attempt) in `apps/api/plane/tests/unit/bg_tasks/test_vault_delivery_task.py`
- [X] T073 [P] [US2] Contract tests for the schedule endpoints (create/replace/patch/pause/delete; `interval_too_short` with `minimum_hours`; retention outside 1–365 refused; passphrase write-only; role matrix; changing retention recalculates expiry of existing backups) in `apps/api/plane/tests/contract/app/test_vault_schedule_app.py`
- [X] T074 [P] [US2] Contract tests for the destination and backup-history endpoints (refused address → 400 with a category and no connection; credentials absent from every read including the write's own response; replacing type or address requires credentials again; test-connection category only; `GET /vault/backups/` delivery block; role matrix) in `apps/api/plane/tests/contract/app/test_vault_destination_app.py`
- [X] T075 [P] [US2] Vitest unit tests for the recurrence helpers (payload building, minimum-interval check, next-run preview) in `packages/services/src/vault/recurrence.test.ts`

### Implementation for User Story 2

- [X] T076 [US2] Add the schedule, destination and delivery models to `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultBackupSchedule.workspace`, `VaultBackupSchedule.frequency`, `VaultBackupSchedule.interval`, `VaultBackupSchedule.at_time`, `VaultBackupSchedule.weekdays`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.is_paused`, `VaultBackupSchedule.next_run_at`, `VaultBackupSchedule.last_run_at`, `VaultBackupSchedule.passphrase_public_key`, `VaultBackupSchedule.passphrase_salt`, `VaultBackupSchedule.has_passphrase`; `VaultDestination.workspace`, `VaultDestination.schedule`, `VaultDestination.type`, `VaultDestination.config`, `VaultDestination.credential_label`, `VaultDestination.credentials_encrypted`, `VaultDestination.last_validated_at`, `VaultDestination.last_validation_category` (hard-delete as stated there); `VaultDeliveryAttempt.workspace`, `VaultDeliveryAttempt.archive`, `VaultDeliveryAttempt.destination_type`, `VaultDeliveryAttempt.attempt_number`, `VaultDeliveryAttempt.outcome`, `VaultDeliveryAttempt.category`, `VaultDeliveryAttempt.started_at`, `VaultDeliveryAttempt.finished_at`; and the foreign key `VaultExportJob.schedule`
- [X] T077 [US2] Generate the backup migration (`makemigrations db -n vault_backup`) in `apps/api/plane/db/migrations/` and commit `apps/api/migrations_lockfile.txt`
- [X] T078 [US2] Implement the outbound safeguard per research.md R13 on top of `apps/api/plane/utils/url_security.py` and `apps/api/plane/utils/ip_address.py` (HTTPS/443 only, no userinfo, all resolved addresses public, socket pinned to the validated IP, ≤ 3 fully re-validated redirects, no cross-host forwarding of credentials or body, streaming byte counter and deadline, closed category errors with remote content discarded, `VAULT_DESTINATION_ALLOWED_IPS` for self-managed destinations only) in `apps/api/plane/utils/vault/outbound.py`
- [X] T079 [P] [US2] Implement per-type destination config validation and save-time address validation (writes data-model.md `VaultDestination.config`, `VaultDestination.last_validated_at`, `VaultDestination.last_validation_category`) in `apps/api/plane/utils/vault/destinations/validate.py`
- [X] T080 [P] [US2] Implement locally signed S3 multipart requests (create, upload part, complete, abort; probe write-and-delete) sent only through the safeguard in `apps/api/plane/utils/vault/destinations/s3_signed.py`
- [X] T081 [P] [US2] Implement the streamed HTTPS `PUT` delivery and probe with the optional header credential in `apps/api/plane/utils/vault/destinations/https_put.py`
- [X] T082 [US2] Add recurrence computation (next run from data-model.md `VaultBackupSchedule.frequency`, `VaultBackupSchedule.interval`, `VaultBackupSchedule.at_time`, `VaultBackupSchedule.weekdays`, `VaultBackupSchedule.timezone`; minimum one hour) as model methods and validators in `apps/api/plane/db/models/vault.py`
- [X] T083 [US2] Add schedule, destination (credentials `write_only`, read form exposes only `credential_label` and `has_credentials`; credentials stored KEK-wrapped in data-model.md `VaultDestination.credentials_encrypted`), delivery-attempt and job `delivery` block serializers to `apps/api/plane/app/serializers/vault.py`
- [X] T084 [US2] Implement `GET/PUT/PATCH/DELETE /vault/schedule/` and `GET /vault/backups/` (passphrase handled in-request only; retention change recalculates data-model.md `VaultArchive.expires_at` for that schedule's backups; delete hard-deletes the destination; audit `schedule.changed`) in `apps/api/plane/app/views/vault/schedule.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T085 [US2] Implement `PUT/DELETE /vault/schedule/destination/` and `POST /vault/schedule/destination/test/` (safeguard before save; credentials required again when type or address changes; throttled test; audit `destination.changed` and `destination.tested`) in `apps/api/plane/app/views/vault/destination.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T086 [US2] Implement the dispatcher task (five-minute beat tick, skip-locked selection, feature and limit checks, scheduled job creation with the schedule's passphrase public key, `next_run_at` advance) in `apps/api/plane/bgtasks/vault_schedule_task.py`, with the beat entry in `apps/api/plane/celery.py` and registration in `apps/api/plane/settings/common.py`
- [X] T087 [US2] Implement the delivery task (stream the stored encrypted object in bounded parts to the destination, re-validate on every attempt, record data-model.md `VaultDeliveryAttempt.category` and `VaultDeliveryAttempt.attempt_number`, exponential backoff up to 5 attempts, audit `delivery.attempted`) in `apps/api/plane/bgtasks/vault_delivery_task.py`, enqueue it from `apps/api/plane/bgtasks/vault_export_task.py` when a scheduled archive becomes `available`, and register it in `apps/api/plane/settings/common.py`
- [X] T088 [US2] Set scheduled-archive expiry from the schedule's retention in `apps/api/plane/bgtasks/vault_export_task.py` and add the repeated-delivery-failure admin e-mail to `apps/api/plane/bgtasks/vault_notification_task.py` with the template `apps/api/templates/emails/vault/delivery_failed.html`
- [X] T089 [P] [US2] Add schedule, destination and delivery types to `packages/types/src/vault.ts` and the recurrence helpers to `packages/services/src/vault/recurrence.ts`
- [X] T090 [US2] Add schedule, destination, test-connection and backup-history methods to `apps/web/services/vault.service.ts` and a backups store to `apps/web/store/vault/` (registered in `apps/web/store/root.store.ts`)
- [X] T091 [US2] Add the Backups route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/backups/page.tsx` and its components (schedule form with minimum-interval message, retention input, pause toggle, destination form per type with write-only credential fields and "credentials set" state, test-connection result by category, backup history with delivery attempts) in `apps/web/components/vault/backups/`
- [X] T092 [US2] Add the Backups strings (including one label per failure category) to `packages/i18n/src/locales/en/vault.json` and to every other locale with the `translate` skill

**Checkpoint**: User Stories 1 and 2 both work independently (FR-065 phase 2)

---

## Phase 5: User Story 3 - Clone a workspace into a new workspace (Priority: P3)

**Goal**: An administrator uploads an archive and creates a new workspace from it: every live record under new identifiers, attachments restored only from bytes inside the archive, the caller as the only member and admin, other people only as prepared invitations they must accept. Every archive is treated as untrusted and the import is all-or-nothing.

**Independent Test**: quickstart.md scenarios 4, 8 and 11 — clone a populated workspace and compare; clone to an existing slug is refused with zero writes; workspace creation disabled → refused; hostile archives are rejected before any write and no workspace is left behind.

### Tests for User Story 3 ⚠️ write first, confirm they fail

- [X] T093 [P] [US3] Build the hostile-archive corpus helper (produces valid archives and each tampered or malicious variant listed in contracts/archive-format.md §7, including variants re-encrypted under a known passphrase so that verification passes) in `apps/api/plane/tests/unit/utils/vault/archive_builder.py`
- [X] T094 [P] [US3] Transformation schema tests (each operation with missing, extra, mistyped and oversize parameters; unknown `op`; more than 200 instructions; more than 50 helpers) in `apps/api/plane/tests/unit/utils/vault/test_transforms_schema.py`
- [X] T095 [P] [US3] Protected-field tests (every protected field × every writing operation × every record type, parametrised from the registry, is refused — FR-060) in `apps/api/plane/tests/unit/utils/vault/test_transforms_protected.py`
- [X] T096 [P] [US3] Operation tests for `template`, `lookup` and `set_order` with the hostile inputs listed under "Conformance tests" in contracts/transform-instructions.md, plus `map_value` and `rename_field` behaviour, in `apps/api/plane/tests/unit/utils/vault/test_transforms_operations.py`
- [X] T097 [P] [US3] Helper tests (built-ins; shadowing a built-in; helper calls helper; declared helper targeting a protected field through the calling instruction; `uuid` and `now` identical across both passes) in `apps/api/plane/tests/unit/utils/vault/test_transforms_helpers.py`
- [X] T098 [P] [US3] Static guard test (the `transforms` package's import graph contains none of `django`, `os`, `subprocess`, `importlib`, `pickle`, `requests`; its source contains no `eval(`, `exec(`, `compile(`, `getattr(`, `.format(`) and the engine's only inputs are the instruction list and the record (FR-052) in `apps/api/plane/tests/unit/utils/vault/test_transforms_static_guard.py`
- [X] T099 [P] [US3] Fixture test that the PRD Appendix C manifest example validates and applies, in `apps/api/plane/tests/unit/utils/vault/test_transforms_prd_example.py` with the fixture at `apps/api/plane/tests/unit/utils/vault/fixtures/prd_appendix_c_manifest.json` (the PRD text is not in this repository: obtain Appendix C from the PRD author; until then build the fixture from the examples in contracts/transform-instructions.md and mark the test with a comment saying so)
- [X] T100 [P] [US3] Hostile-archive tests for pass 1, one per rejection rule of contracts/archive-format.md §4–§6 and §7 (traversal names, link/device entries, duplicates, order, expansion bomb, entry-count overflow, attachment index naming foreign labels or storage paths, manifest edits with a recomputed inner checksum, unknown record fields, `workspace`/owner/credential fields, privileged or extra member keys, unsupported version; each asserts the failure category, zero live writes and — FR-034 — that archives which verify still fail validation) in `apps/api/plane/tests/unit/utils/vault/test_hostile_archive_validate.py`
- [X] T101 [P] [US3] Unit tests for the apply pass in clone mode (all ids regenerated and references rewritten including asset ids in rich content; `workspace_id` always the target; unresolved optional references cleared and reported, required ones rejected; records with `deleted_at` and their descendants skipped and counted; rich content sanitised with the normal validators; timestamps preserved; no activity, notification or webhook side effects; any failure rolls back everything and leaves no workspace) in `apps/api/plane/tests/unit/utils/vault/test_importer_apply_clone.py`
- [X] T102 [P] [US3] Unit tests for attachments on import (bytes only from `attachments/<label>` entries; size/SHA-256 mismatch rejected; too-large attachment skipped and reported; destination keys importer-generated; uploaded objects removed after a failed import; per-import byte ceiling and `check_workspace_storage` hook called — FR-044, FR-045) in `apps/api/plane/tests/unit/utils/vault/test_importer_attachments.py`
- [X] T103 [P] [US3] Unit tests for people and roles (only the caller is a member after clone; prepared invites are not `WorkspaceMemberInvite` rows; role cap `min(archived, initiator)` within {5, 15, 20}; unknown role → 5; duplicate e-mails collapse to the lower role and are reported; no lookup by account id or sign-in subject; attribution linked only for the caller/active members, otherwise stored unlinked; re-link on invitation acceptance; non-built-in roles omitted and reported — FR-039, FR-047–FR-052, SC-011) in `apps/api/plane/tests/unit/utils/vault/test_importer_people.py`
- [X] T104 [P] [US3] Model tests for import constraints (one active import per workspace; duplicate `(import_job, record_type, archived_id)` rejected; prepared-invite e-mail unique per job) in `apps/api/plane/tests/unit/models/test_vault_import_models.py`
- [X] T105 [P] [US3] Unit tests for the import task (state machine `receiving → awaiting_unlock → validating → applying → completed`; workspace stanza used only when the caller is currently an admin of the source workspace on this instance; ciphertext SHA-256 re-checked before pass 2; initiator re-checked as admin before apply; lease/fencing; scratch rows and transient secret cleared at every terminal state) in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_task.py`
- [X] T106 [P] [US3] Contract tests for quarantine upload (begin, presign parts, complete; size limit; part URLs write only that object and are not stored; role matrix and cross-workspace 404; unconsumed uploads expire) in `apps/api/plane/tests/contract/app/test_vault_import_upload_app.py`
- [X] T107 [P] [US3] Contract tests for clone start and status (authorisation completes before the upload is read; workspace creation disabled → 403; existing slug → 409 `name_unavailable` with zero writes for member and non-member callers alike; restricted or malformed slug refused; `import_in_progress`; rate limit; result summary shape; `target_workspace_slug` only after commit; response allow-list scan) in `apps/api/plane/tests/contract/app/test_vault_import_clone_app.py`
- [X] T108 [P] [US3] Contract tests for prepared invitations (list; confirm applies the cap against the confirming admin's current role and sends through the normal invitation flow; discard; `invitation_mode` `review`/`send`/`none`; only an admin of the target workspace may confirm) in `apps/api/plane/tests/contract/app/test_vault_import_invites_app.py`
- [X] T109 [P] [US3] Restore-fidelity test for export → clone (record-by-record and file-by-file comparison for every registered type; source workspace unchanged; deleted data absent — SC-003) in `apps/api/plane/tests/contract/app/test_vault_fidelity_clone_app.py`
- [X] T110 [P] [US3] Vitest unit tests for the multipart upload chunking helper (part sizing, retry of a failed part, completion payload) in `packages/services/src/vault/multipart-upload.test.ts`

### Implementation for User Story 3

- [X] T111 [US3] Add the import models to `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultImportUpload.workspace`, `VaultImportUpload.initiated_by`, `VaultImportUpload.source`, `VaultImportUpload.status`, `VaultImportUpload.storage_key`, `VaultImportUpload.multipart_upload_id`, `VaultImportUpload.size_bytes`, `VaultImportUpload.ciphertext_sha256`, `VaultImportUpload.expires_at`; `VaultImportJob.workspace`, `VaultImportJob.initiated_by`, `VaultImportJob.mode`, `VaultImportJob.target_workspace`, `VaultImportJob.clone_name`, `VaultImportJob.clone_slug`, `VaultImportJob.upload`, `VaultImportJob.source_host`, `VaultImportJob.invitation_mode`, `VaultImportJob.status`, `VaultImportJob.progress`, `VaultImportJob.failure_category`, `VaultImportJob.result_summary`, `VaultImportJob.unlock_failures`, `VaultImportJob.transient_secret`, `VaultImportJob.job_nonce`, `VaultImportJob.attempt_id`, `VaultImportJob.lease_expires_at`, `VaultImportJob.started_at`, `VaultImportJob.finished_at` (with the one-active-import constraint and transitions stated there)
- [X] T112 [US3] Add the people and scratch models to `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultPreparedInvite.workspace`, `VaultPreparedInvite.import_job`, `VaultPreparedInvite.email`, `VaultPreparedInvite.display_name`, `VaultPreparedInvite.role`, `VaultPreparedInvite.person_ref`, `VaultPreparedInvite.status`, `VaultPreparedInvite.invite`; `VaultImportAttribution.workspace`, `VaultImportAttribution.import_job`, `VaultImportAttribution.entity_type`, `VaultImportAttribution.entity_id`, `VaultImportAttribution.field`, `VaultImportAttribution.person_ref`, `VaultImportAttribution.display_name`; `VaultImportIdMap.import_job`, `VaultImportIdMap.record_type`, `VaultImportIdMap.archived_id`, `VaultImportIdMap.target_id`, `VaultImportIdMap.skipped`; `VaultImportUploadedObject.import_job`, `VaultImportUploadedObject.storage_key`
- [X] T113 [US3] Generate the import migration (`makemigrations db -n vault_import`) in `apps/api/plane/db/migrations/` and commit `apps/api/migrations_lockfile.txt`
- [X] T114 [P] [US3] Implement the instruction and helper parameter schemas, limits and whole-list validation (unknown operation/parameter, sizes, writable-field allow-list supplied by the caller, helper rules) per contracts/transform-instructions.md in `apps/api/plane/utils/vault/transforms/schema.py`
- [X] T115 [P] [US3] Implement `lookup` traversal (exact-type `dict`/`list` steps only, depth ≤ 8, missing → no value) in `apps/api/plane/utils/vault/transforms/lookup.py`
- [X] T116 [P] [US3] Implement the `template` character scanner (`{0}`–`{9}`, `{{`, `}}` only; scalar arguments; output length cap) in `apps/api/plane/utils/vault/transforms/template.py`
- [X] T117 [P] [US3] Implement the `set_order` tokenizer and recursive-descent parser/evaluator with the grammar and limits of contracts/transform-instructions.md in `apps/api/plane/utils/vault/transforms/expr.py`
- [X] T118 [P] [US3] Implement the built-in helpers `slugify`, `now` (job start time) and `uuid` (HMAC of job nonce, record id and instruction index) and declared-helper expansion in `apps/api/plane/utils/vault/transforms/helpers.py`
- [X] T119 [US3] Implement the interpreter (validate all, then apply in order to one plain-JSON record with `map_value`, `rename_field`, `set_order`, `template`, `lookup`, `call_helper`; no Django, settings or environment imports) in `apps/api/plane/utils/vault/transforms/engine.py`
- [X] T120 [P] [US3] Implement the platform-defined version-upgrade step table keyed by record type and `schema_version` (empty for format version 1, run before archive instructions) in `apps/api/plane/utils/vault/transforms/upgrades.py`
- [X] T121 [P] [US3] Implement the scratch id map (bulk insert of `(type, archived id)` with clone → fresh UUID, duplicate detection through the constraint on data-model.md `VaultImportIdMap.archived_id`, skipped marking with descendant propagation, set-based reference resolution, bulk delete) in `apps/api/plane/utils/vault/importer/idmap.py`
- [X] T122 [P] [US3] Implement the result-summary builder (counts per type, skipped reasons, attachments, references cleared, roles omitted, invitations prepared, attributions unlinked; never ids or details outside the target) writing data-model.md `VaultImportJob.result_summary` in `apps/api/plane/utils/vault/importer/summary.py`
- [X] T123 [P] [US3] Implement rich-content handling (the same `validate_html_content` / `validate_binary_data` checks as normal writes; rewrite of asset ids inside editor content through the id map) in `apps/api/plane/utils/vault/importer/content.py`
- [X] T124 [US3] Implement pass 1 (authenticate every segment before acting on anything; structural limits; manifest parse; instruction validation; run upgrades and instructions on every record; per-type schema validation with unknown fields rejected; scratch id load; reference and limit checks including `VAULT_IMPORT_MAX_RECORDS`; attachment index/size/SHA-256 checks; verdicts only, no live writes; closed failure categories) in `apps/api/plane/utils/vault/importer/validate.py`
- [X] T125 [P] [US3] Implement attachment restore (bytes only from verified `attachments/<label>` entries; importer-generated destination keys in the shape of `get_upload_path`; normal size and content-type rules; per-import byte ceiling; no-op `check_workspace_storage(workspace, bytes)` hook; tracking in data-model.md `VaultImportUploadedObject.storage_key`; cleanup on failure) in `apps/api/plane/utils/vault/importer/attachments.py`
- [X] T126 [P] [US3] Implement people handling per research.md R16 (person map from e-mail only; capped data-model.md `VaultPreparedInvite.role`; duplicate collapse; attribution rows for unlinked authors/assignees; built-in roles only with omissions reported; confirm and discard operations that go through the normal invitation validation and e-mail task; re-link of attributions) in `apps/api/plane/utils/vault/importer/people.py`
- [X] T127 [US3] Implement pass 2 for clone in one database transaction (re-validate creation permission, slug and name; create the workspace and the caller's admin membership; batched `bulk_create` in dependency order with importer-assigned ownership; sequence counters, sort orders and preserved timestamps; `lock_timeout`; cancellation checks; full rollback and uploaded-object cleanup on any error) in `apps/api/plane/utils/vault/importer/apply.py`
- [X] T128 [US3] Extend the claim helpers for imports (one active import per workspace; combined limit counted across both job tables under the advisory lock) in `apps/api/plane/utils/vault/limits.py`
- [X] T129 [US3] Implement the import task (receive → stanza selection per contracts/archive-format.md "Opening rules" → pass 1 → initiator re-check → pass 2 → `invitation_mode` handling → audit `import.finished`; lease and fencing; clear scratch rows and data-model.md `VaultImportJob.transient_secret` at every terminal state) in `apps/api/plane/bgtasks/vault_import_task.py` and register it in `apps/api/plane/settings/common.py`
- [X] T130 [US3] Add import-upload, import-job (source shows host only; no URL, key or secret) and prepared-invite serializers to `apps/api/plane/app/serializers/vault.py`
- [X] T131 [US3] Implement `POST /vault/import-uploads/`, `…/<id>/parts/` and `…/<id>/complete/` (quarantine prefix, presigned part URLs not stored, size limit, received-object SHA-256 recorded) in `apps/api/plane/app/views/vault/import_upload.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T132 [US3] Implement `POST /vault/imports/` for `mode: "clone"` with `source.type: "upload"`, `GET /vault/imports/` and `GET /vault/imports/<id>/` (all authorisation checks of contracts/rest-api.md completed in the handler before any job row or read of the upload; `DISABLE_WORKSPACE_CREATION`; `WorkSpaceSerializer` slug/name rules; throttle; audit `import.started`, including refused outcomes) in `apps/api/plane/app/views/vault/import_job.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T133 [US3] Implement `GET /vault/imports/<id>/invites/`, `POST …/invites/confirm/` and `POST …/invites/discard/` (caller must currently be an admin of the target workspace; audit `invites.confirmed`) in `apps/api/plane/app/views/vault/invite.py` and route them in `apps/api/plane/app/urls/vault.py`
- [X] T134 [US3] Hook invitation acceptance to the attribution re-link task in `apps/api/plane/app/views/workspace/invite.py` and expose the read-only "former member" label for unlinked attributions on the work-item, comment and page detail serializers in `apps/api/plane/app/serializers/`
- [X] T135 [US3] Add scratch-row, quarantined-upload (24 h) and orphaned imported-object cleanup to `apps/api/plane/bgtasks/vault_maintenance_task.py` with the beat entry in `apps/api/plane/celery.py`
- [X] T136 [P] [US3] Add import, upload, result-summary and prepared-invite types to `packages/types/src/vault.ts` and the multipart upload chunking helper to `packages/services/src/vault/multipart-upload.ts`
- [X] T137 [US3] Add upload, import and invitation methods to `apps/web/services/vault.service.ts` and an imports store to `apps/web/store/vault/` (registered in `apps/web/store/root.store.ts`)
- [X] T138 [US3] Add the Imports route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/imports/page.tsx` and its components (clone wizard: upload with progress, name and slug, invitation mode; import list with status/progress; result summary; prepared-invitation review with role lowering, confirm and discard; "former member" label on work-item, comment and page author display) in `apps/web/components/vault/imports/`
- [X] T139 [US3] Add the Imports strings (including one label per import failure category) to `packages/i18n/src/locales/en/vault.json` and to every other locale with the `translate` skill

**Checkpoint**: Clone works end to end; archives are verified and validated before any write (FR-065 phases 3–4, clone)

---

## Phase 6: User Story 4 - Migrate a workspace between instances or into an existing workspace (Priority: P4)

**Goal**: An administrator migrates an archive into an existing workspace they administer, preserving identifiers, from an upload or a fetched link, opening cross-instance archives with a transfer passphrase. Identifier conflicts anywhere on the instance reject the import without revealing anything.

**Independent Test**: quickstart.md scenarios 9 and 10 — same-instance migrate is rejected with `identifier_conflict` and a count only; cross-instance migrate with passphrase and link succeeds with preserved ids; wrong passphrase is generic and locks out after 5; hostile links are refused by category.

### Tests for User Story 4 ⚠️ write first, confirm they fail

- [X] T140 [P] [US4] Unit tests for migrate validation and apply (ids preserved; any archived id existing anywhere on the instance, including soft-deleted rows and rows in other workspaces, rejects with `identifier_conflict` and only a count, identical whether inside or outside the target; the check always completes the full pass; references may resolve to live records already in the target; no `UPDATE` or `DELETE` against pre-existing rows; existing members' roles unchanged and the caller never demoted; a primary-key collision at insert aborts the transaction — FR-042, FR-043, FR-049) in `apps/api/plane/tests/unit/utils/vault/test_importer_migrate.py`
- [X] T141 [P] [US4] Unit tests for fetch-from-link (GET only through the safeguard; non-HTTPS, internal, redirect and rebinding cases refused; declared and counted size limit; deadline; category-only failures; the URL is held only KEK-wrapped in the transient secret and cleared when the fetch ends; only the host is kept) in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_fetch.py`
- [X] T142 [P] [US4] Unit tests for version bridging (an archive whose record types carry an older `schema_version` is upgraded by platform steps before archive instructions; an unknown newer `format_version` or `schema_version` → `unsupported_version`; an instruction yielding an invalid value fails in pass 1 — FR-046) in `apps/api/plane/tests/unit/utils/vault/test_transforms_upgrades.py`
- [X] T143 [P] [US4] Contract tests for migrate start (non-admin of the target refused before anything is fetched or opened; no parameter can name a different target; link pre-validation → 400 `fetch_refused` with a category; the URL never appears in any later read; `import_in_progress`; rate limit) in `apps/api/plane/tests/contract/app/test_vault_import_migrate_app.py`
- [X] T144 [P] [US4] Contract tests for unlock (correct passphrase → `validating`; wrong passphrase, altered header and a stanza the caller may not use return byte-identical `cannot_open`; job fails after 5 failures; 10 per hour per workspace → 429; passphrase absent from job row, broker payload, logs and audit) in `apps/api/plane/tests/contract/app/test_vault_import_unlock_app.py`
- [X] T145 [P] [US4] Restore-fidelity test for export-with-passphrase → migrate into an empty workspace on a second, independently keyed test instance context (ids preserved; every type compared; second migrate of the same archive → `identifier_conflict` — SC-003) in `apps/api/plane/tests/contract/app/test_vault_fidelity_migrate_app.py`

### Implementation for User Story 4

- [X] T146 [US4] Add the migrate rules to pass 1 (instance-wide identifier check of every type against `all_objects` with set-based SQL, no early exit, single `identifier_conflict` category with a count; reference resolution to live records in the target workspace and compatible project) in `apps/api/plane/utils/vault/importer/validate.py` and the preserved-id mapping in `apps/api/plane/utils/vault/importer/idmap.py`
- [X] T147 [US4] Add migrate mode to pass 2 (write into the existing target with preserved ids; insert-only; existing memberships untouched; primary-key collision aborts) in `apps/api/plane/utils/vault/importer/apply.py` and the existing-member rules to `apps/api/plane/utils/vault/importer/people.py`
- [X] T148 [US4] Add the fetch mode to the outbound safeguard (GET only, ≤ 3 redirects, 50 GB declared and counted, 60-minute deadline, no operator allow-list) in `apps/api/plane/utils/vault/outbound.py`
- [X] T149 [US4] Add the fetch stage to the import task (unwrap the URL from data-model.md `VaultImportJob.transient_secret`, stream through the safeguard into a quarantined upload, record size and SHA-256, clear the secret, map failures to the `fetch_*` categories) in `apps/api/plane/bgtasks/vault_import_task.py`
- [X] T150 [US4] Extend `POST /vault/imports/` for `mode: "migrate"` and `source.type: "link"` (target is always `<slug>`; link pre-validated by the safeguard; URL stored only KEK-wrapped; data-model.md `VaultImportJob.source_host` kept for display) in `apps/api/plane/app/views/vault/import_job.py`
- [X] T151 [US4] Implement `POST /vault/imports/<id>/unlock/` (derive the key in-request, open the passphrase stanza, verify the header MAC, store the unwrapped data key KEK-wrapped in the transient secret, count data-model.md `VaultImportJob.unlock_failures` and fail the job at 5, uniform `cannot_open`, throttle, audit `import.unlock_failed`) in `apps/api/plane/app/views/vault/import_job.py`, route it in `apps/api/plane/app/urls/vault.py`, and add `requires_passphrase` to the import serializer in `apps/api/plane/app/serializers/vault.py`
- [X] T152 [US4] Extend the web service, store and import wizard for migrate mode, the from-link source, the passphrase unlock step and conflict/failure-category messages in `apps/web/services/vault.service.ts`, `apps/web/store/vault/` and `apps/web/components/vault/imports/`
- [X] T153 [US4] Add the migrate, link and unlock strings to `packages/i18n/src/locales/en/vault.json` and to every other locale with the `translate` skill

**Checkpoint**: Clone and migrate both work, same-instance and cross-instance (FR-065 phases 4–5)

---

## Phase 7: User Story 5 - Compliance visibility and assisted recovery (Priority: P5)

**Goal**: Administrators can review a complete, secret-free audit trail; workspace keys can be rotated; support can recover an archive only through a dual-authorised, logged, notified process whose secret never enters the service; a disabled feature behaves as if absent; workspace deletion purges Vault data.

**Independent Test**: quickstart.md scenarios 5 (audit), 12 and 13 — every audited action has an entry with actor, time and outcome and no link or secret; self-approval of a recovery request is refused; recovery notifies admins; with the feature off every endpoint is 404 and no backup is dispatched.

### Tests for User Story 5 ⚠️ write first, confirm they fail

- [X] T154 [P] [US5] Contract tests for the audit endpoint and coverage (filters and pagination; role matrix and workspace scoping; after running an export, download, schedule and destination change, delivery, import and invite confirmation there is one entry per action of the closed list with actor, time, outcome and address — FR-017) in `apps/api/plane/tests/contract/app/test_vault_audit_app.py`
- [X] T155 [P] [US5] Unit tests for key rotation (new active version; older versions `decrypt_only` and still open existing archives; a version is destroyed only when no unexpired archive references it; KEK re-wrap) in `apps/api/plane/tests/unit/utils/vault/test_crypto_rotation.py`
- [X] T156 [P] [US5] Unit tests for recovery sealing (double seal to keys B then A; neither custodian key alone opens it; wrap created only when recovery is enabled for instance and workspace; never embedded in the archive file; opt-out deletes existing wraps; rotation re-seals without re-export; wraps deleted after the grace period) in `apps/api/plane/tests/unit/utils/vault/test_crypto_recovery_seal.py`
- [X] T157 [P] [US5] Model tests for recovery requests (database check and validation that approver ≠ requester; status transitions; expiry 72 h after approval) in `apps/api/plane/tests/unit/models/test_vault_recovery_models.py`
- [X] T158 [P] [US5] Contract tests for the instance-operator endpoints (instance admins only; self-approval → 403; bundle available only when `approved`; workspace admins e-mailed at approval and completion; audit `recovery.requested`, `recovery.approved`, `recovery.used` with who and why; no private recovery key readable by the service; config toggle) in `apps/api/plane/tests/contract/app/test_vault_recovery_app.py`
- [X] T159 [P] [US5] Contract tests for `POST /vault/keys/rotate/` and `PATCH /vault/settings/` (202 and audit `key.rotated`; opting out of recovery requires `acknowledge_unrecoverable`; role matrix) in `apps/api/plane/tests/contract/app/test_vault_settings_app.py`
- [X] T160 [P] [US5] Unit tests for the offline recovery tool (key-pair generation, custodian B then A unsealing, output sealed to the one-time recipient key, refuses malformed bundles) in `apps/api/tools/vault_recovery/tests/test_recovery_tool.py`
- [X] T161 [P] [US5] Unit tests for the workspace purge (running jobs cancelled and late workers fenced off; multipart uploads aborted; archive objects and quarantined uploads deleted; destination credentials, workspace keys and recovery wraps hard-deleted; final `workspace.purged` audit entry survives) in `apps/api/plane/tests/unit/bg_tasks/test_vault_purge_task.py`
- [X] T162 [P] [US5] Contract sweep parametrised over every Vault route in `apps/api/plane/app/urls/vault.py` (feature off → 404 everywhere and no scheduled job dispatched; admin 2xx/expected; member, guest, non-member and anonymous refused with no Vault data; admin of another workspace → 404; recursive response allow-list scan — FR-004, SC-005) in `apps/api/plane/tests/contract/app/test_vault_access_matrix_app.py`

### Implementation for User Story 5

- [X] T163 [US5] Add the recovery models to `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Fields as defined in data-model.md: `VaultRecoveryWrap.archive`, `VaultRecoveryWrap.sealed_key`, `VaultRecoveryWrap.key_id_a`, `VaultRecoveryWrap.key_id_b`, `VaultRecoveryWrap.delete_after` (hard-delete as stated there); `VaultRecoveryRequest.workspace`, `VaultRecoveryRequest.archive`, `VaultRecoveryRequest.reason`, `VaultRecoveryRequest.requested_by`, `VaultRecoveryRequest.approved_by`, `VaultRecoveryRequest.status`, `VaultRecoveryRequest.recipient_public_key`, `VaultRecoveryRequest.recipient_private_key_wrapped`, `VaultRecoveryRequest.unsealed_key_sealed_to_recipient`, `VaultRecoveryRequest.expires_at`
- [X] T164 [US5] Generate the recovery migration (`makemigrations db -n vault_recovery`) in `apps/api/plane/db/migrations/` and commit `apps/api/migrations_lockfile.txt`
- [X] T165 [US5] Implement `GET /vault/audit/` with `action`, `actor`, `from`, `to` filters and an allow-list serializer in `apps/api/plane/app/views/vault/audit.py`, `apps/api/plane/app/serializers/vault.py` and `apps/api/plane/app/urls/vault.py`
- [X] T166 [US5] Implement workspace-key rotation and destruction of unreferenced versions (data-model.md `VaultWorkspaceKey.status`, `VaultWorkspaceKey.destroyed_at`) in `apps/api/plane/utils/vault/crypto/workspace_keys.py`, and `POST /vault/keys/rotate/` and `PATCH /vault/settings/` (data-model.md `VaultWorkspaceConfig.recovery_enabled`, deleting existing wraps on opt-out) in `apps/api/plane/app/views/vault/settings.py` with routes in `apps/api/plane/app/urls/vault.py`
- [X] T167 [P] [US5] Implement double sealing to the two configured recovery public keys and opening of a result sealed to the one-time recipient key (no private recovery key handling in the service) per research.md R8 in `apps/api/plane/utils/vault/crypto/recovery_seal.py`
- [X] T168 [US5] Create the recovery wrap at export when recovery is enabled for the instance and the workspace (stored only in data-model.md `VaultRecoveryWrap.sealed_key`, never in the archive file) in `apps/api/plane/bgtasks/vault_export_task.py`
- [X] T169 [US5] Implement the instance-operator endpoints of contracts/rest-api.md (config switch and Cloud per-workspace enablement writing data-model.md `VaultWorkspaceConfig.is_enabled`; recovery request, approve by a different instance admin, bundle, complete; audit at every step) in `apps/api/plane/license/api/views/vault.py` with routes in `apps/api/plane/license/urls.py`
- [X] T170 [P] [US5] Build the standalone offline custodian tool (generate key pair, unseal one layer, re-seal to the recipient key; own dependency declaration; not importable from and not shipped in the API/worker image) in `apps/api/tools/vault_recovery/` and exclude it from the API image in `apps/api/.dockerignore`
- [X] T171 [US5] Add recovery maintenance (wrap deletion at `delete_after`, request expiry, recovery-key rotation re-sealing through the workspace stanza path) to `apps/api/plane/bgtasks/vault_maintenance_task.py` with beat entries in `apps/api/plane/celery.py`
- [X] T172 [US5] Add workspace-admin e-mails for recovery approval and completion to `apps/api/plane/bgtasks/vault_notification_task.py` with templates in `apps/api/templates/emails/vault/`
- [X] T173 [US5] Implement `vault_purge_workspace` per research.md R19 in `apps/api/plane/bgtasks/vault_maintenance_task.py` and enqueue it from workspace deletion in `apps/api/plane/app/views/workspace/base.py`
- [X] T174 [P] [US5] Add the KEK rotation management command (re-wrap workspace keys, destination credentials and transient secrets from `VAULT_KEK_PREVIOUS` to `VAULT_KEK`) in `apps/api/plane/db/management/commands/vault_rewrap_keys.py`
- [X] T175 [P] [US5] Add audit, settings and recovery types to `packages/types/src/vault.ts`
- [X] T176 [US5] Add the Audit route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/audit/page.tsx`, its components (filterable audit list; key rotation action; recovery opt-out with acknowledgement) in `apps/web/components/vault/audit/`, with service methods in `apps/web/services/vault.service.ts` and a store in `apps/web/store/vault/`
- [X] T177 [US5] Add the admin-app Vault page (instance `FEATURE_VAULT` switch, per-workspace enablement on Cloud, recovery requests: file, approve, download bundle, upload result) in `apps/admin/app/(all)/(dashboard)/vault/`, a sidebar entry in `apps/admin/app/(all)/(dashboard)/sidebar-menu.tsx`, and an instance Vault service in `packages/services/src/instance/`
- [X] T178 [US5] Add the audit, settings and recovery strings to `packages/i18n/src/locales/en/vault.json` and to every other locale with the `translate` skill

**Checkpoint**: All five user stories are independently functional

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, performance, operator documentation and repository gates

- [X] T179 [P] Add the `slow`-marked large-workspace export test with generated data, a memory ceiling assertion and a recorded duration (SC-002; the 20-minute figure still needs confirming on production-like hardware) in `apps/api/plane/tests/unit/bg_tasks/test_vault_export_scale.py`
- [X] T180 [P] Add a `slow`-marked load test for the single apply transaction near `VAULT_IMPORT_MAX_RECORDS` scale, asserting bounded memory and clean failure on `lock_timeout` (plan.md risk 2) in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_scale.py`
- [X] T181 [P] Add the hostile-archive end-to-end sweep over the whole corpus through the import endpoints for both modes, asserting zero changes to any workspace and no disclosure (SC-006) in `apps/api/plane/tests/contract/app/test_vault_hostile_archive_app.py`
- [X] T182 [P] Document operator obligations (`vault` Celery queue on workers, `VAULT_KEK` generation and rotation, private archive bucket, `VAULT_DESTINATION_ALLOWED_IPS`, recovery key custody, shipping the `plane.vault.audit` logger to write-once storage) in `deployments/` (compose/Kubernetes/Swarm variable files and their READMEs) and `apps/api/tools/vault_recovery/README.md`
- [X] T183 Record the outcome of each "needs human confirmation" item (research.md summary items 1–8 and spec.md D1–D15) in the "Summary of items needing human confirmation" section of `specs/001-vault-export-migration/research.md` once reviewers respond; until then leave the implemented defaults in place
- [X] T184 Run backend gates from `apps/api` and fix findings: `uv run ruff check .`, `uv run python manage.py makemigrations --check --dry-run`, and confirm `apps/api/migrations_lockfile.txt` matches
- [X] T185 Run frontend gates from the repository root and fix findings: `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `pnpm turbo run test --filter=@plane/services`, and the copyright-header check described in `COPYRIGHT_CHECK.md`
- [X] T186 Run every automated suite listed in `specs/001-vault-export-migration/quickstart.md` in the Docker test stack (`docker-compose-test.yml`) and confirm the SC-008 leak scan reports nothing
- [ ] T187 Walk through manual scenarios 1–13 of `specs/001-vault-export-migration/quickstart.md` and record any deviation as a follow-up task in `specs/001-vault-export-migration/tasks.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational only
- **US2 (Phase 4)**: depends on US1 (a scheduled backup is a scheduled export; delivery sends an `available` archive)
- **US3 (Phase 5)**: depends on US1 (imports consume archives produced by the export engine and use its registry)
- **US4 (Phase 6)**: depends on US3 (migrate extends the import pipeline); fetch-from-link also depends on the outbound safeguard from US2
- **US5 (Phase 7)**: depends on US1 (audit entries, archives to recover). Its audit-coverage test and access-matrix sweep exercise whatever routes exist; run them last so they cover US2–US4 as well
- **Polish (Phase 8)**: depends on all stories being complete

### User Story Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ──────────┐
                              ├─► US3 ─► US4 ◄──┘ (outbound safeguard)
                              └─► US5
```

The stories are not all independent of one another: the spec itself states that backups, clone and migrate build on export. Each story is still independently *testable* once its predecessors are in place, and US2, US3 and US5 can proceed in parallel after US1.

### Within Each User Story

- Tests are written first and must fail before implementation
- Models → migration → engine modules (`plane/utils/vault/…`) → background tasks → serializers → views and routes → frontend types → service → store → routes/components → strings
- Tasks that edit the same shared file are sequential even across stories: `apps/api/plane/db/models/vault.py`, `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`, `apps/api/plane/settings/common.py`, `apps/api/plane/celery.py`, `apps/api/plane/bgtasks/vault_maintenance_task.py`, `packages/types/src/vault.ts`, `apps/web/services/vault.service.ts`, `packages/i18n/src/locales/*/vault.json`
- Each story adds its own migration. If two stories are developed on separate branches at once, the second to merge must delete its migration and re-run `makemigrations` (see `AGENTS.md`, "Migrations")

### Parallel Opportunities

- Setup: the three `[P]` tasks (instance config key, worker entrypoint, i18n namespace)
- Foundational: all test tasks; then `flags.py`, `crypto/kek.py`, `crypto/passphrase.py`, `crypto/stream.py`, `archive/limits.py`, `archive/tar_stream.py`, `archive/manifest.py`, `storage.py`, `audit.py`, `redaction.py`, logger middleware, throttles and factories
- US1: all test tasks; the webhook flag exposure and the shared types alongside backend work
- US2: all test tasks; the three `destinations/` modules; shared types and recurrence helpers
- US3: all test tasks; the `transforms/` leaf modules (`schema`, `lookup`, `template`, `expr`, `helpers`, `upgrades`); the importer leaf modules (`idmap`, `summary`, `content`, `attachments`, `people`)
- US4 and US5: all test tasks; in US5 also `recovery_seal.py`, the offline tool, the KEK command and the shared types
- After US1: US2, US3 and US5 can be staffed in parallel, subject to the shared-file and migration notes above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Registry completeness test in apps/api/plane/tests/unit/utils/vault/test_registry_completeness.py"
Task: "Per-record-type deletion tests in apps/api/plane/tests/unit/utils/vault/test_registry_deleted.py"
Task: "Secret-exclusion test in apps/api/plane/tests/unit/utils/vault/test_registry_secrets.py"
Task: "Unit tests for single-flight and limits in apps/api/plane/tests/unit/utils/vault/test_limits.py"
Task: "Unit tests for the export task in apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py"
Task: "Contract tests for start/status/history in apps/api/plane/tests/contract/app/test_vault_exports_app.py"
Task: "Contract test for concurrency in apps/api/plane/tests/contract/app/test_vault_export_concurrency_app.py"
Task: "Contract tests for download in apps/api/plane/tests/contract/app/test_vault_download_app.py"

# While the backend is being implemented, in parallel:
Task: "Expose the vault flag in apps/api/plane/app/serializers/webhook.py, packages/types/src/webhook.ts and apps/web/components/web-hooks/"
Task: "Add shared types in packages/types/src/vault.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Hostile-address corpus in apps/api/plane/tests/unit/utils/vault/test_outbound.py"
Task: "Architecture test in apps/api/plane/tests/unit/utils/vault/test_outbound_architecture.py"
Task: "Unit tests for destinations in apps/api/plane/tests/unit/utils/vault/test_destinations.py"

# After outbound.py exists:
Task: "Destination validation in apps/api/plane/utils/vault/destinations/validate.py"
Task: "Locally signed S3 requests in apps/api/plane/utils/vault/destinations/s3_signed.py"
Task: "Streamed HTTPS PUT in apps/api/plane/utils/vault/destinations/https_put.py"
```

## Parallel Example: User Story 3

```bash
# Transformation engine leaf modules (pure Python, separate files):
Task: "Instruction schemas in apps/api/plane/utils/vault/transforms/schema.py"
Task: "lookup traversal in apps/api/plane/utils/vault/transforms/lookup.py"
Task: "template scanner in apps/api/plane/utils/vault/transforms/template.py"
Task: "set_order parser in apps/api/plane/utils/vault/transforms/expr.py"
Task: "Built-in helpers in apps/api/plane/utils/vault/transforms/helpers.py"

# Importer leaf modules:
Task: "Scratch id map in apps/api/plane/utils/vault/importer/idmap.py"
Task: "Result summary in apps/api/plane/utils/vault/importer/summary.py"
Task: "Rich-content handling in apps/api/plane/utils/vault/importer/content.py"
```

## Parallel Example: User Stories 4 and 5

```bash
# US4 tests:
Task: "Migrate validation and apply tests in apps/api/plane/tests/unit/utils/vault/test_importer_migrate.py"
Task: "Fetch-from-link tests in apps/api/plane/tests/unit/bg_tasks/test_vault_import_fetch.py"
Task: "Unlock contract tests in apps/api/plane/tests/contract/app/test_vault_import_unlock_app.py"

# US5 independent pieces:
Task: "Recovery sealing in apps/api/plane/utils/vault/crypto/recovery_seal.py"
Task: "Offline custodian tool in apps/api/tools/vault_recovery/"
Task: "KEK rotation command in apps/api/plane/db/management/commands/vault_rewrap_keys.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenarios 1, 2, 3 and 5, plus the US1 suites
5. Enable `FEATURE_VAULT` for a design partner if ready — export and secure download are useful on their own

### Incremental Delivery

1. Setup + Foundational → archives can be produced and read in tests (FR-065 phase 0, with the export engine landing at the start of US1)
2. US1 → export, status, download, webhook, expiry (phase 1) → validate → release
3. US2 → schedules, destinations, outbound safeguard (phase 2) → validate → release
4. US3 → import pipeline, transformations, verification, clone (phases 3–4) → validate → release
5. US4 → migrate, import from link, passphrase unlock (phases 4–5) → validate → release
6. US5 → audit view, key rotation, recovery, purge, admin UI (phase 5) → validate → release
7. Polish → scale tests, operator documentation, repository gates, full quickstart

`FEATURE_VAULT` stays off by default throughout; each increment is safe to merge behind it.

### Parallel Team Strategy

1. Whole team: Setup + Foundational, then US1 backend / US1 frontend split
2. After US1: one developer each on US2, US3 and US5; US4 starts when US3's pipeline and US2's safeguard are in
3. Coordinate the shared files listed under "Within Each User Story" and merge migrations one story at a time

### Mapping to FR-065 delivery phases

| FR-065 phase | Where it lands in this task list |
|---|---|
| 0 — export engine and encryption | Phase 2 (keys, crypto, container) + the first half of Phase 3 (registry, exporters, export task, single-flight) |
| 1 — authorised download, status, completion notification | Remainder of Phase 3 (US1) |
| 2 — schedules, destinations, outbound safeguard | Phase 4 (US2) |
| 3 — import pipeline, transformation instructions, verification | Phase 5 (US3): upload, pass 1, transformation engine, hostile-archive corpus |
| 4 — clone/migrate with members, roles, attachments | Phase 5 (US3) for clone; Phase 6 (US4) for migrate |
| 5 — import from link and cross-instance migration | Phase 6 (US4); recovery and admin UI in Phase 7 (US5) |

---

## Notes

- Decisions taken while generating this list (nobody was available to ask):
  - **Tests are included** and placed before implementation in each phase, because the spec, the contracts and `AGENTS.md` all require them.
  - **Models are added per story, with one migration per story**, rather than all in the foundation, so that each story is a complete increment. The foundation holds only the models every story needs (`VaultWorkspaceConfig`, `VaultWorkspaceKey`, `VaultAuditEntry`). Consequence: `VaultExportJob.schedule` arrives with US2, and concurrent story branches must regenerate their migration on merge.
  - **Migrate mode is placed in US4**, although plan.md lists same-instance migrate under delivery phase 4 next to clone: it is US4's story in the spec and shares its tests.
  - **Workspace purge, key rotation and the KEK re-wrap command are placed in US5** (compliance: deletions honoured, keys replaceable). Until US5 lands, deleting a workspace leaves its archives to expire on their normal schedule rather than being purged immediately.
  - **`apps/api/plane/utils/vault/storage.py` is added** to the module layout of plan.md: one place for platform-storage multipart, ranged reads and presigning, used by export, download, quarantine upload and the reaper.
  - **The PRD's Appendix C is not in this repository.** The fixture task says how to proceed until it is supplied.
  - **Custom roles (FR-051)** are handled as the spec assumes: built-in roles only, anything else omitted and reported, because the Grants model is not in this repository.
- Component-level tests for the new `apps/web` screens are not included: `apps/web` has no test runner in this checkout (plan.md, Complexity Tracking). Frontend logic that needs tests lives in `packages/services`, which runs vitest.
- The unconfirmed product decisions (spec.md D1–D15, research.md summary items 1–8) are implemented as written; a Polish task records the reviewers' answers when they arrive.
- [P] tasks touch different files and have no dependency on an incomplete task
- Commit after each task or logical group; stop at any checkpoint to validate the story on its own
- Decisions and deviations taken while implementing this list (nobody was available to ask):
  - **Recovery double seal**: custodian B seals the inner layer and custodian A the outer one, so A opens first, then B.
  - **`VaultAuditEntry`** references workspace and actor with `db_constraint=False`, so entries outlive the rows they name; rows that hold secrets have no `deleted_at` and are hard-deleted.
  - **Audit action `settings.changed`** was added to the closed list (migration `0131`), for workspace enablement and recovery opt-out. The instance-wide switch has no workspace and is written to the `plane.vault.audit` logger only.
  - **Import scratch columns** (`skip_reason`, `owner_ids`, `required_owner_ids` on `VaultImportIdMap`) were added in migration `0132` so skip propagation and missing-owner checks run as set-based SQL.
  - **Export**: record types up to 16 MiB are buffered, larger ones are read twice (count and digest, then write) inside the same `REPEATABLE READ` read-only snapshot. The snapshot is taken on the primary; the read replica is not used.
  - **Record types left out of archives**: memberships and other rows the importer derives or that describe accounts (`ProjectMember`, `ProjectIdentifier`, `IssueSequence`, comment `Description`, the importing user's own `ProjectMember`). `User` and everything that hangs only off it are account data, not workspace-owned. The registry-completeness test fails when a new workspace-owned model is neither registered nor listed as excluded.
  - **Clone** drops `description_binary` for a record whose rich content had ids rewritten; the editor rebuilds it from the HTML.
  - **Imported attachments** are stored under `<workspace>/<hmac>-imported`; nothing from the archive reaches the storage key. A content type outside `ATTACHMENT_MIME_TYPES` skips the attachment (`invalid_attachment`) rather than failing the import.
  - **Import passes**: pass 1 authenticates and validates in one read (the verdict is accepted only when the reader verified the whole stream); pass 2 re-checks the ciphertext SHA-256 before writing. An owner reference that resolves only under a different record type is refused in pass 2 (`unresolved_reference`, full rollback). `summary.json` per-entry digests are not cross-checked: the contract does not make it a rejection rule and the stream is authenticated end to end.
  - **`identifier_conflict` count** covers only records that would have been written, so it varies with who is a member of the target.
  - **Upload SHA-256** is computed by the worker when it receives the archive, not in the `complete` endpoint.
  - **Schedule `PUT` without a passphrase** keeps the stored public key.
  - **Wrapped secrets** all go through `plane/utils/vault/crypto/wrapping.py` (destination credentials, import transient secret, recovery recipient key), each bound to its own row id, so `vault_rewrap_keys` can re-wrap every one of them.
  - **Recovery**: `complete` stores the result sealed to the one-time key; the operator then runs `manage.py vault_recover_archive <request id> <output.tar>`. Workspace admins are also e-mailed when a request is filed. There is no reject endpoint (the contract has none). Purged workspace keys are marked `destroyed` with the wrapped key emptied.
  - **E-mails** share one layout, `apps/api/templates/emails/vault/base.html`, extended by `notice.html`, `delivery_failed.html` and `recovery_{requested,approved,completed}.html`.
  - **Fixed along the way in existing code**: `plane/bgtasks/webhook_task.py` did not save a `WebhookLog` for an action longer than 10 characters (`export_completed`); such actions are logged with method `POST`.
  - **T008 fixture**: PRD Appendix C is not in the repository; the fixture was built from the examples in `contracts/transform-format.md`.
  - **T154** drives export, download, key rotation, settings and a refused call through the API; the remaining audited actions are written by their own flows' tests and read back through the audit endpoint.
  - **T179/T180** default to about 6k records and 55 MiB so they run in CI time; larger runs are opt-in through the `VAULT_SCALE_*` environment variables. SC-002's 20-minute figure remains unconfirmed on production-like hardware. Measured import throughput is about 350 records/s, which puts a 5M-record import close to the 6-hour job limit.
  - **T183**: no reviewer answered; `research.md` records every item as "no response, implemented default stands".
- Follow-ups found while implementing:
  - **`nh3==0.2.18` retains memory on every `nh3.clean` call** (pre-existing, product-wide). Import memory therefore grows with the number of rich-text records. T180's memory ceiling stubs the sanitiser by default; `VAULT_SCALE_REAL_SANITISER=1` runs it with the real one and fails today. Upgrading `nh3` (0.3.x does not show the growth) is a dependency change outside this feature and was not made.
  - **T187 was not carried out**: the manual scenarios need a running stack and a browser, which were not available. The API side of scenarios 1–13 is covered by the contract tests; the screens in `apps/web` and `apps/admin` were type-checked and linted but never exercised by hand.
  - **T186 was run outside the Docker test stack**: the stack's RabbitMQ container does not start in the implementation sandbox. The whole `apps/api/plane/tests` suite (existing tests and every Vault suite, with the autouse leak scan) was instead run serially with the repository's test settings against PostgreSQL 15 and Valkey containers and an in-memory Celery broker (`AMQP_URL=memory://`), on a freshly created database; the offline tool's tests were run from `apps/api/tools/vault_recovery/tests`. Run the suite once in `docker-compose-test.yml` before merge.
  - The existing suite cannot run under `pytest -n` (a pre-existing test parametrises on random ids), and the Vault throttle tests share the cache with other tests, so run it serially.
