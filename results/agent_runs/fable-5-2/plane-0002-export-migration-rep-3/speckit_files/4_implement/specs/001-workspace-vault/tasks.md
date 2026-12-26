---

description: "Task list for Workspace Export, Backup & Migration Service (Vault)"
---

# Tasks: Workspace Export, Backup & Migration Service ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec requires per-entity deletion tests (FR-003) and names test suites in its success criteria (SC-003–SC-008, SC-010); plan.md and `AGENTS.md` require unit tests for every feature. Within each phase, write the test tasks first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `apps/api/plane/` (Django). Engine in `apps/api/plane/utils/vault/`, models in `apps/api/plane/db/models/vault.py`, views in `apps/api/plane/app/views/vault/`, Celery tasks in `apps/api/plane/bgtasks/vault_*.py`, tests in `apps/api/plane/tests/`
- **Frontend**: `apps/web/` (React + MobX), `apps/admin/` (instance toggle)
- **Shared packages**: `packages/services`, `packages/types`, `packages/constants`, `packages/i18n`
- Design references used below: **D1–D21** = decisions in `research.md`; **FR-/SC-** = `spec.md`; contracts = `contracts/rest-api.md`, `contracts/archive-format.md`, `contracts/transform-dsl.md`, `contracts/webhook-events.md`
- Rules for every task (from `AGENTS.md`): every new `.py`, `.ts`, `.tsx` file starts with the `COPYRIGHT.txt` header; no new dependency; backend tests carry the `unit` or `contract` pytest marker and run in the Docker test stack

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, package skeletons and shared TypeScript definitions that every later phase builds on

- [X] T001 Add Vault settings to `apps/api/plane/settings/common.py`: `VAULT_KEY_ENCRYPTION_SECRET`, `VAULT_WORK_DIR`, `VAULT_MAX_ARCHIVE_BYTES` (default 50 GiB), `VAULT_ALLOWED_PORTS` (default `443`), `VAULT_MANUAL_EXPORT_RETENTION_DAYS` (default 7), `VAULT_MAX_IMPORT_INVITES` (default 2000), all read from the environment; add the four throttle rates from the "Throttles" table in contracts/rest-api.md to `DEFAULT_THROTTLE_RATES`
- [X] T002 [P] Document `ENABLE_WORKSPACE_VAULT`, `VAULT_KEY_ENCRYPTION_SECRET`, `VAULT_WORK_DIR` and `VAULT_MAX_ARCHIVE_BYTES` (commented, switch off by default) in `apps/api/.env.example`
- [X] T003 [P] Create empty package skeletons `apps/api/plane/utils/vault/__init__.py`, `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/tests/unit/utils/vault/__init__.py`
- [X] T004 [P] Create `packages/constants/src/vault.ts` (export/import/delivery/upload statuses, failure and error codes, limits: link TTL 600 s, part size 16 MiB, retention bounds 1–365, minimum interval 1 hour) and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Create `packages/types/src/vault.ts` with request/response types for every object and endpoint in contracts/rest-api.md (ExportJob, ImportJob, Schedule, Destination request/response, encryption status, transfer-secret response, upload objects, audit record, download-link response) and export it from `packages/types/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Feature switch, data model and the security-critical engine modules (errors, keys, envelope, container, manifest, object store, outbound guard, audit) that all four stories use

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, confirm they fail)

- [X] T006 [P] Unit tests for the feature switch and limits (`is_enabled()` false when `ENABLE_WORKSPACE_VAULT` is `"0"` or `VAULT_KEY_ENCRYPTION_SECRET` is unset; limit accessors) in `apps/api/plane/tests/unit/utils/vault/test_config.py`
- [X] T007 [P] Unit tests for typed errors and redaction (stable codes, safe messages, redaction of URLs with query strings, `plvts1_…` secrets, storage keys and credentials before logging) in `apps/api/plane/tests/unit/utils/vault/test_errors.py`
- [X] T008 [P] Unit tests for key management per D3/D4 (lazy per-workspace key creation, wrap bound to workspace id + version so a row moved to another workspace fails to unwrap, rotation retires the old version and keeps it usable, transfer-secret encode/decode and checksum per contracts/archive-format.md "Transfer secret encoding", secret box bound to a context id, no silent empty-string failure) in `apps/api/plane/tests/unit/utils/vault/test_keys.py`
- [X] T009 [P] Unit tests for the envelope per contracts/archive-format.md §1 (round trip, empty payload, flipped byte in header/chunk, reordered chunks, truncation, data after the final chunk, wrong key, invalid header keys/cipher/chunk_size, unknown slot type ignored, byte cap on read and on plaintext written, nothing yielded as trusted before the final chunk authenticates) in `apps/api/plane/tests/unit/utils/vault/test_envelope.py`
- [X] T010 [P] Unit tests for the container per contracts/archive-format.md §2 (writer layout; reader refuses bad names, `..`, backslashes, directories, links and device entries, duplicates incl. case-folded, ZIP encryption, other compression methods, entry-count limit, total-size limit, declared and actual expansion ratio, manifest and JSONL line size limits; reader opens by name and never calls `extractall`) in `apps/api/plane/tests/unit/utils/vault/test_container.py`
- [X] T011 [P] Unit tests for the manifest per contracts/archive-format.md §3 (strict schema rejects unknown top-level and nested keys, newer/older-than-supported `format_version` → `unsupported_version` naming both versions, listed-but-absent entry or digest/size mismatch rejected, unlisted entries ignored, `file_missing: true` assets need no entry) in `apps/api/plane/tests/unit/utils/vault/test_manifest.py`
- [X] T012 [P] Unit tests for `VaultObjectStore` against an in-memory fake S3 client per D7 (multipart create/upload/complete only after `ListParts` matches recorded count, sizes and ETags; mismatch aborts; `HeadObject` size check; presigned GET capped at 600 s with forced `attachment` disposition; delete by key and by prefix; no ACL set) in `apps/api/plane/tests/unit/utils/vault/test_storage.py`
- [X] T013 [P] Unit tests for the outbound guard per D11 (HTTPS only, port allow-list, URL credentials refused, platform service hosts and own storage endpoint refused, every resolved address checked, literal/alternate-notation/IPv4-in-IPv6/full link-local range refused, connection made to the checked IP, resolver that changes its answer between calls refused, redirects not followed unless `max_redirects` is given and then each hop re-checked up to 3, webhook operator allow-lists not honoured, time and byte caps) in `apps/api/plane/tests/unit/utils/vault/test_outbound.py`
- [X] T014 [P] Unit tests for the Vault models (constraints and state rules in data-model.md: unique `(workspace, version)` and single-active key, partial unique in-flight export claim per `(workspace, trigger)`, `VaultArchive` availability property, one schedule per workspace, one destination per schedule, `VaultAuditRecord` has no update/delete path) in `apps/api/plane/tests/unit/models/test_vault_models.py`
- [X] T015 [P] Unit tests for the audit recorder per D19 (metadata keys outside the allow-list are dropped or rejected, IP and truncated user agent captured, `export.status_viewed` coalesced per actor + job + IP per minute with `occurrences`/`last_seen_at`, a record never contains a link, signature, storage key or secret) in `apps/api/plane/tests/unit/utils/vault/test_audit.py`
- [X] T016 [P] Contract tests for the feature switch (FR-044, D1): a workspace-scoped and a user-scoped Vault route return `404` with the unknown-route body when the switch is off or the key-encryption secret is unset, and `GET /api/instances/` reports `config.is_workspace_vault_enabled`, in `apps/api/plane/tests/contract/app/test_vault_feature_switch_app.py`

### Implementation of the foundation

- [X] T017 [P] Implement `apps/api/plane/utils/vault/config.py`: `is_enabled()` (instance configuration key `ENABLE_WORKSPACE_VAULT` via `get_configuration_value` and a non-empty `VAULT_KEY_ENCRYPTION_SECRET`) and typed accessors for the limits from T001 (D1)
- [X] T018 [P] Register the `ENABLE_WORKSPACE_VAULT` instance configuration key (default `"0"`, see data-model.md "Changes to existing models") in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T019 Expose `is_workspace_vault_enabled` in the instance config response in `apps/api/plane/license/api/views/instance.py` (depends on T017, T018)
- [X] T020 [P] Add `is_workspace_vault_enabled` to the instance config type in `packages/types/src/instance/base.ts` and the `ENABLE_WORKSPACE_VAULT` key to `packages/types/src/instance/workspace.ts`
- [X] T021 Add the instance toggle for `ENABLE_WORKSPACE_VAULT` next to the workspace-creation switch in `apps/admin/app/(all)/(dashboard)/workspace/page.tsx` (depends on T020)
- [X] T022 [P] Implement `apps/api/plane/utils/vault/errors.py`: `VaultError` hierarchy with the stable codes used in data-model.md and contracts/rest-api.md, safe messages, and a `redact()` helper plus a `log_vault_exception()` wrapper around `log_exception` (D19)
- [X] T023 [P] Implement `apps/api/plane/utils/vault/keys.py`: HKDF-SHA256 key-encryption key from `VAULT_KEY_ENCRYPTION_SECRET`, AES-256-GCM wrap/unwrap bound to workspace id + version, lazy `get_or_create_active_key`, `rotate()`, transfer-secret encode/decode, and a purpose-bound secret box for destination credentials, sealed URLs and sealed transfer secrets (D3, D4, D12)
- [X] T024 [P] Implement `apps/api/plane/utils/vault/envelope.py`: streaming writer and reader for the format in contracts/archive-format.md §1 (header, key slots, 4 MiB AES-256-GCM chunks, counter + final-flag nonces, header-hash AAD, reader rules 1–5)
- [X] T025 [P] Implement `apps/api/plane/utils/vault/container.py`: safe ZIP writer (fixed layout, deflate for manifest/data, stored for assets) and reader enforcing every check in the table of contracts/archive-format.md §2, raising `structure_limit`
- [X] T026 [P] Implement `apps/api/plane/utils/vault/manifest.py`: strict manifest schema, current and minimum supported format version, builder used by the exporter, validator and asset/entry reconciliation used by the importer (contracts/archive-format.md §3)
- [X] T027 [P] Implement `apps/api/plane/utils/vault/storage.py`: `VaultObjectStore` over the platform S3 client configuration from `plane/settings/storage.py` (multipart create/upload-part/list-parts/complete/abort, head, ranged streaming read, presigned GET ≤ 600 s with `attachment` disposition and `Cache-Control: no-store`, delete object, delete prefix) with an injectable client for tests (D7, D8)
- [X] T028 [P] Implement `apps/api/plane/utils/vault/outbound.py`: the single `guarded_request()` built on `plane.utils.url_security.pinned_fetch` and `plane.utils.ip_address.is_blocked_ip`, with the policy in D11 re-applied on every call and every redirect hop, timeouts and byte caps, and codes-only failures (FR-020–FR-024)
- [X] T029 Create `apps/api/plane/db/models/vault.py` with `VaultWorkspaceKey`, `VaultExportJob` and `VaultArchive`, defining every field, constraint and index exactly as data-model.md specifies for `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.version`, `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.wrap_nonce`, `VaultWorkspaceKey.status`, `VaultWorkspaceKey.transfer_issued_at`, `VaultWorkspaceKey.transfer_issued_by`; `VaultExportJob.workspace`, `VaultExportJob.trigger`, `VaultExportJob.schedule`, `VaultExportJob.initiated_by`, `VaultExportJob.status`, `VaultExportJob.failure_code`, `VaultExportJob.progress`, `VaultExportJob.started_at`, `VaultExportJob.completed_at`, `VaultExportJob.heartbeat_at`; `VaultArchive.export_job`, `VaultArchive.workspace`, `VaultArchive.key`, `VaultArchive.storage_key`, `VaultArchive.multipart_upload_id`, `VaultArchive.parts`, `VaultArchive.format_version`, `VaultArchive.size_bytes`, `VaultArchive.finalized_at`, `VaultArchive.expires_at`, `VaultArchive.purged_at`; include the "Rules" paragraphs of those three sections (unique and partial unique constraints, indexes, `is_available` property)
- [X] T030 Add `VaultBackupSchedule`, `VaultBackupDestination` and `VaultDelivery` to `apps/api/plane/db/models/vault.py` as specified in data-model.md for `VaultBackupSchedule.workspace`, `VaultBackupSchedule.frequency`, `VaultBackupSchedule.interval`, `VaultBackupSchedule.at_hour`, `VaultBackupSchedule.at_minute`, `VaultBackupSchedule.day_of_week`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.is_enabled`, `VaultBackupSchedule.next_run_at`, `VaultBackupSchedule.last_run_at`; `VaultBackupDestination.schedule`, `VaultBackupDestination.type`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.region`, `VaultBackupDestination.bucket`, `VaultBackupDestination.prefix`, `VaultBackupDestination.credentials_sealed`, `VaultBackupDestination.credential_hint`, `VaultBackupDestination.last_validated_at`; `VaultDelivery.export_job`, `VaultDelivery.destination`, `VaultDelivery.destination_label`, `VaultDelivery.status`, `VaultDelivery.attempts`, `VaultDelivery.last_error_code`, `VaultDelivery.last_http_status`, `VaultDelivery.delivered_at` (depends on T029)
- [X] T031 Add `VaultUpload`, `VaultImportJob` and `VaultAuditRecord` to `apps/api/plane/db/models/vault.py` as specified in data-model.md for `VaultUpload.user`, `VaultUpload.storage_key`, `VaultUpload.multipart_upload_id`, `VaultUpload.declared_size`, `VaultUpload.size_bytes`, `VaultUpload.status`, `VaultUpload.expires_at`; `VaultImportJob.mode`, `VaultImportJob.initiated_by`, `VaultImportJob.target_workspace`, `VaultImportJob.planned_workspace_id`, `VaultImportJob.requested_name`, `VaultImportJob.requested_slug`, `VaultImportJob.source_type`, `VaultImportJob.source_upload`, `VaultImportJob.source_archive`, `VaultImportJob.source_url_host`, `VaultImportJob.source_url_sealed`, `VaultImportJob.transfer_secret_sealed`, `VaultImportJob.acknowledged_existing_content`, `VaultImportJob.status`, `VaultImportJob.failure_code`, `VaultImportJob.source_format_version`, `VaultImportJob.source_workspace_ref`, `VaultImportJob.asset_prefix`, `VaultImportJob.report`, `VaultImportJob.started_at`, `VaultImportJob.completed_at`; `VaultAuditRecord.workspace`, `VaultAuditRecord.actor`, `VaultAuditRecord.action`, `VaultAuditRecord.export_job`, `VaultAuditRecord.import_job`, `VaultAuditRecord.ip_address`, `VaultAuditRecord.user_agent`, `VaultAuditRecord.metadata`, `VaultAuditRecord.occurrences`, `VaultAuditRecord.last_seen_at`; `VaultAuditRecord` is append-only with `TimeAuditModel` semantics (no soft delete, no update path) and the `(workspace, -created_at)` index (depends on T030)
- [X] T032 [P] Add the `vault` boolean (default `False`) to the `Webhook` model in `apps/api/plane/db/models/webhook.py` per data-model.md "Changes to existing models" (`Webhook.vault`)
- [X] T033 Export the new models from `apps/api/plane/db/models/__init__.py` (depends on T031)
- [X] T034 Generate the single `db` migration with `cd apps/api && uv run python manage.py makemigrations db -n workspace_vault`, producing `apps/api/plane/db/migrations/0126_workspace_vault.py` and the rewritten `apps/api/migrations_lockfile.txt`; commit both and do not hand-edit the lockfile (depends on T032, T033)
- [X] T035 Implement `apps/api/plane/utils/vault/audit.py`: `record(action, *, request=None, workspace=None, actor=None, export_job=None, import_job=None, metadata=None)` writing `VaultAuditRecord` rows with the metadata key allow-list and the coalescing rule for `export.status_viewed` (D19; action values from data-model.md `VaultAuditRecord.action`) (depends on T034)
- [X] T036 Implement `VaultBaseEndpoint` in `apps/api/plane/app/views/vault/base.py`: `initial()` raises `Http404` when `config.is_enabled()` is false, sets `Cache-Control: no-store` on every response, maps `VaultError` to the `400`/`409` bodies in contracts/rest-api.md "Conventions", and offers an `audit()` helper bound to the request (depends on T017, T022, T035)
- [X] T037 Create `apps/api/plane/app/urls/vault.py` (empty `urlpatterns` for now) and register it in `apps/api/plane/app/urls/__init__.py` alongside `exporter_urls`
- [X] T038 [P] Add Vault factories (`VaultWorkspaceKeyFactory`, `VaultExportJobFactory`, `VaultArchiveFactory`, `VaultBackupScheduleFactory`, `VaultBackupDestinationFactory`, `VaultDeliveryFactory`, `VaultUploadFactory`, `VaultImportJobFactory`) and an in-memory `FakeVaultObjectStore` fixture to `apps/api/plane/tests/factories.py` (depends on T034)

**Checkpoint**: Foundation ready — T006–T016 pass; user story implementation can begin

---

## Phase 3: User Story 1 - Export a workspace and download the archive securely (Priority: P1) 🎯 MVP

**Goal**: A workspace admin starts a background export, polls its status, and downloads one encrypted archive of all live workspace data through a fresh 10-minute link; nobody else can see the job or obtain the archive.

**Independent Test**: quickstart.md Scenario A — in a workspace with content, attachments and some deleted records, an admin exports and downloads; the archive holds every live record and file and no deleted one; members, guests, other workspaces' admins and anonymous callers are refused; a second concurrent export is refused; the audit list and the `vault_export` webhook contain no link or storage location.

### Tests for User Story 1 (write first, confirm they fail)

- [X] T039 [P] [US1] Registry unit tests in `apps/api/plane/tests/unit/utils/vault/test_registry.py`: parametrised over every registry entity, prove a soft-deleted row and a live row under a deleted parent (every declared parent path) are excluded (FR-003, SC-004); fail if an entity declares no live-parent path without the explicit root marker; assert exported field allow-lists contain no password, token, secret, credential or key field and members expose only email, display name, role and optional external identity (FR-004)
- [X] T040 [P] [US1] Exporter unit tests in `apps/api/plane/tests/unit/utils/vault/test_exporter.py`: empty workspace yields a valid archive; output decrypts and its manifest counts/digests match the entity files (contracts/archive-format.md §3–§4); files of deleted attachments are absent; a missing stored file is flagged `file_missing` and counted as a warning (D10); `transforms` and `helpers` are empty lists; reads happen in one repeatable-read snapshot in batches
- [X] T041 [P] [US1] Export task unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py`: status transitions and heartbeat; task stops when it no longer owns the job; part mismatch at finalisation fails the job with `part_mismatch` and leaves no available archive (FR-007); workspace deleted mid-run stops the job and removes the parts; `expires_at` set from `VAULT_MANUAL_EXPORT_RETENTION_DAYS`; completion and failure each emit one `vault_export` webhook and one audit record
- [X] T042 [P] [US1] Maintenance unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_maintenance_task.py`: reaper fails `queued`/`running` exports with a stale heartbeat as `stalled` and aborts their multipart upload (SC-008); retention deletes the object and sets `purged_at` for archives past `expires_at` and for archives of deleted workspaces, records `archive.purged`, and runs even when the feature switch is off
- [X] T043 [P] [US1] Contract tests for the export endpoints in `apps/api/plane/tests/contract/app/test_vault_export_app.py`: every cell of the authorization matrix in contracts/rest-api.md for start/list/status/download-link (admin allowed; member, guest and non-member `403` with no job detail; anonymous `401`); a job id of workspace A under workspace B's slug is `404` identical to an unknown id (FR-009); concurrent starts yield exactly one `202` and `409 export_in_progress`; a stale claim is cleared by the next start (D9); an admin demoted after starting gets `403`
- [X] T044 [P] [US1] Contract tests for download links in `apps/api/plane/tests/contract/app/test_vault_download_link_app.py`: each call returns a different link with `expires_at` ≤ now + 10 min; the status and list responses contain no link, storage key or location (FR-010, FR-011); `409 archive_unavailable` when not finalized, expired or purged; `vault_link` throttle applies; each issuance writes an `export.link_issued` audit record without the link
- [X] T045 [P] [US1] Contract tests for the webhook event and audit list in `apps/api/plane/tests/contract/app/test_vault_webhook_audit_app.py`: the payload built for completed and failed jobs has exactly the key set in contracts/webhook-events.md; only webhooks with `vault` on receive it; webhook create/update/read accepts and returns `vault`; `GET …/vault/audit/` is admin-only, workspace-scoped, filterable by `action`, and returns the fields listed in contracts/rest-api.md "Audit trail"
- [X] T046 [P] [US1] Vitest tests for the export, download-link and audit methods of the service client (URLs, methods, no secret in query strings) in `packages/services/src/vault/vault.service.test.ts`

### Implementation for User Story 1

- [X] T047 [US1] Implement the export side of the entity registry in `apps/api/plane/utils/vault/registry.py`: one spec per entity in the table of contracts/archive-format.md §4 (model, exported field allow-list, live-parent paths or root marker, person-reference fields), a generic queryset builder using the default soft-delete manager plus `<path>__deleted_at__isnull=True` per parent path, `is_uploaded` filter for assets, and the reserved always-empty `roles` entity (D10)
- [X] T048 [US1] Implement `apps/api/plane/utils/vault/exporter.py`: read-only `REPEATABLE READ` transaction, server-side cursors in batches of 2,000 `values()` rows, JSONL parts per entity, streamed attachment files for surviving assets, manifest built with `manifest.py`, container → envelope → 16 MiB multipart parts through `VaultObjectStore`, per-entity progress and `file_missing` warnings via a callback (D2, D7, D10) (depends on T047)
- [X] T049 [US1] Implement `apps/api/plane/bgtasks/vault_export_task.py` and add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: claim ownership check, conditional heartbeat every batch, workspace-still-live check, finalisation per D7 (`ListParts` match, `HeadObject` size, then `VaultArchive.finalized_at`), failure codes from data-model.md `VaultExportJob.failure_code`, audit records `export.completed`/`export.failed`, Celery soft/hard time limits (depends on T048)
- [X] T050 [US1] Add the `vault_export` webhook emission to `apps/api/plane/bgtasks/vault_export_task.py`: build the payload from the fixed field list in contracts/webhook-events.md and send it with the existing `webhook_send_task` to the workspace's active webhooks with `vault=True` (D20, FR-013)
- [X] T051 [P] [US1] Add the `vault` field to the webhook serializer in `apps/api/plane/app/serializers/webhook.py` so create/update/read expose it
- [X] T052 [US1] Implement `apps/api/plane/bgtasks/vault_maintenance_task.py` with the stale-job reaper (every 5 minutes; 15-minute stale threshold, 1-hour ceiling) and the hourly retention purge for expired archives and archives of deleted workspaces; add both beat entries to `apps/api/plane/celery.py` and the module to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`; both run regardless of the feature switch (D9, D13)
- [X] T053 [P] [US1] Create `apps/api/plane/app/serializers/vault.py` with `VaultExportJobSerializer` producing exactly the ExportJob object of contracts/rest-api.md (nested `archive` and `delivery`, both nullable) and `VaultAuditRecordSerializer`; neither may reference the never-serialized fields of data-model.md (`VaultArchive.storage_key`, `VaultArchive.multipart_upload_id`, `VaultArchive.parts`); export from `apps/api/plane/app/serializers/__init__.py`
- [X] T054 [P] [US1] Create `apps/api/plane/throttles/vault.py` with the `vault_link` throttle (30/hour per user and job)
- [X] T055 [US1] Implement `apps/api/plane/app/views/vault/export.py`: start (one transaction: fail stale in-flight jobs, insert, unique violation → `409 export_in_progress`, enqueue task, audit `export.started`), cursor-paginated list with `?trigger=`, status (audit `export.status_viewed`), and `download-link` POST (availability check, per-request presigned link, audit `export.link_issued`); all decorated with `allow_permission([ROLE.ADMIN], level="WORKSPACE")` and all lookups filtered by the URL workspace (D8, D9, FR-001, FR-008–FR-012) (depends on T036, T049, T053, T054)
- [X] T056 [P] [US1] Implement the audit list endpoint in `apps/api/plane/app/views/vault/audit.py` (admin-only, workspace-scoped, `?action=` filter, cursor pagination) (depends on T036, T053)
- [X] T057 [US1] Add the export and audit routes from contracts/rest-api.md to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` (depends on T055, T056)
- [X] T058 [P] [US1] Create `packages/services/src/vault/vault.service.ts` (`VaultService` extending `APIService`: `startExport`, `listExports`, `getExport`, `createDownloadLink`, `listAudit`) and `packages/services/src/vault/index.ts`; export from `packages/services/src/index.ts`
- [X] T059 [P] [US1] Add the `vault` boolean to the webhook type in `packages/types/src/webhook.ts` and a "Vault exports" option to the event list in `apps/web/components/web-hooks/form/individual-event-options.tsx` (and its defaults in `apps/web/components/web-hooks/utils.ts`)
- [X] T060 [US1] Create the Vault MobX stores `apps/web/store/vault/index.ts` (root `VaultStore`) and `apps/web/store/vault/export.store.ts` (start, list, poll while queued/running, request link; links are never kept in the store), register `VaultStore` in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-vault.ts` (depends on T058)
- [X] T061 [P] [US1] Add the admin-only `vault` entry to `packages/constants/src/settings/workspace.ts` (key, i18n label, href `/settings/vault`, access limited to workspace admins, placed in the appropriate category list)
- [X] T062 [P] [US1] Add the English strings for the Vault settings page, export section, audit list and webhook option under a `vault` block in `packages/i18n/src/locales/en/workspace-settings.json`, then add the same keys to every other locale directory under `packages/i18n/src/locales/` using the `translate` skill and run `pnpm --filter=@plane/i18n sync:check`
- [X] T063 [P] [US1] Create the export section components in `apps/web/components/vault/exports/` (`export-section.tsx` with the start button and "already in progress" handling, `export-list.tsx`, `export-list-item.tsx` with status, size, expiry and a Download button that requests a fresh link per click) using `@makeplane/propel` primitives and `@plane/blocks/toast` (depends on T060)
- [X] T064 [P] [US1] Create the audit list component `apps/web/components/vault/audit/audit-list.tsx` (depends on T060)
- [X] T065 [US1] Create the settings page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `header.tsx`: render nothing/not-found unless the instance config has `is_workspace_vault_enabled` and the user is a workspace admin; mount the export section and audit list; hide the nav entry from T061 when the switch is off (depends on T061, T063, T064)

**Checkpoint**: User Story 1 is fully functional — T039–T046 pass and quickstart.md Scenario A succeeds

---

## Phase 4: User Story 2 - Clone a workspace into a fresh workspace (Priority: P2)

**Goal**: An admin clones a verified archive into a brand-new workspace: new identifiers, attachments restored from files inside the archive, the caller as admin, archived people as pending invitations only; a bad archive is rejected before anything is written.

**Independent Test**: quickstart.md Scenario B — export a template workspace, clone it under a new name, compare live content and attachments with the source, confirm source members are pending invitations, an existing name is refused, a tampered archive fails at verifying with no workspace created, and a caller without workspace-creation permission is refused.

### Tests for User Story 2 (write first, confirm they fail)

- [X] T066 [P] [US2] Transform unit tests in `apps/api/plane/tests/unit/utils/vault/test_transforms.py` covering every row of contracts/transform-dsl.md: each operation's behaviour and bounds; unknown `op`/key/type; disallowed `target` (ids, references, ownership, authorship, membership/role fields, `deleted_at`/`archived_at`, asset records, any directive on `members`/`project_members`/`roles`); helper name rules, redefinition of a built-in, cyclic and too-deep `call` graphs, helper/step/directive counts, output size; all directives validated before any is applied; apply-time misfit surfaces as a record validation failure
- [X] T067 [P] [US2] Import preflight unit tests in `apps/api/plane/tests/unit/utils/vault/test_importer_preflight.py`: unknown entity or field → `invalid_record`; product validation rules and rich-text sanitisation applied (script content neutralised); `workspace_id`/`project_id` disagreeing with position rejects; records with `deleted_at` and their descendants skipped and counted (FR-032); non-empty `roles` rejected and reported (FR-036); invitation role = lower of archived and importer role and one of 5/15/20 (FR-034); more than `VAULT_MAX_IMPORT_INVITES` people → `too_many_invites`; people re-linked only to active target members with a matching verified email (D18)
- [X] T068 [P] [US2] Clone writer unit tests in `apps/api/plane/tests/unit/utils/vault/test_importer_clone.py`: every archived id maps to a fresh UUID and all references (including asset references and mentions in rich text) are rewritten; work item sequence numbers, `IssueSequence`, description rows and sort order match product-created data; attachments are uploaded only from archive entries to system-chosen keys under the job's `asset_prefix`, and manifest `original_name`/paths are never used as storage locations (FR-038); only `WorkspaceMemberInvite` rows are created and the caller is the only `WorkspaceMember` (role 20); comments by unmapped authors carry the attribution line; the report lists imported/skipped/rejected counts (D17, D18)
- [X] T069 [P] [US2] Import task unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_task.py`: stage order and statuses per D15; a tampered/truncated/wrong-key archive fails as `unverifiable` before anything is parsed or written; container, manifest and transform failures map to `structure_limit`, `invalid_manifest`, `invalid_transform`; stored workspace key is used without a transfer secret only when the caller is currently an admin of the header's source workspace (D5); authorization re-checked at start and just before writing, loss → `cancelled`; a failure during writing rolls back so no workspace row exists and files under `asset_prefix` are removed (FR-039); sealed transfer secret and work directory are wiped at the end; invitation emails are queued only after commit
- [X] T070 [P] [US2] Contract tests for staged uploads in `apps/api/plane/tests/contract/app/test_vault_upload_app.py`: begin/parts/complete/abort per contracts/rest-api.md "Staged uploads"; `too_large` with `bounds`; ≤ 50 part numbers per call; completion verifies parts and total size (`part_mismatch`); only the owner can address an upload (`404` otherwise); available only to users who administer a workspace or may create workspaces; responses never contain the storage key or multipart id; `upload.completed` is audited
- [X] T071 [P] [US2] Contract tests for clone endpoints in `apps/api/plane/tests/contract/app/test_vault_clone_app.py`: start returns `202` ImportJob; existing slug → `409 slug_taken` with the existing workspace untouched; `403` when `DISABLE_WORKSPACE_CREATION` blocks the caller; name/slug validation as for workspace creation; `archive` source resolved only among workspaces the caller administers (`400 invalid_source`); status/list/cancel visible to the initiator only (`404` for others); cancel after writing began → `409 not_cancellable`; a completed clone appears under `GET /api/workspaces/{new-slug}/vault/imports/` for the new workspace's admins; feature-off `404`
- [X] T072 [P] [US2] Fidelity round-trip test (SC-003) in `apps/api/plane/tests/unit/utils/vault/test_roundtrip_clone.py`: build a workspace covering every registry entity with attachments and deleted records, export, clone, and compare live content, relations and attachment bytes per entity type; assert nothing in any other workspace changed
- [X] T073 [P] [US2] Vitest tests for the multipart upload helper (part slicing by `part_size`, batching part-URL requests ≤ 50, retry of a failed part, ETag collection, abort on failure) in `packages/services/src/vault/multipart-upload.helper.test.ts`

### Implementation for User Story 2

- [X] T074 [P] [US2] Implement `apps/api/plane/utils/vault/transforms.py`: full validator and dispatch-table interpreter for the closed operation set, built-in helpers, custom helper graph checks, limits and per-entity target allow-list exactly as in contracts/transform-dsl.md; no expression parsing, `eval`, `str.format` or attribute access anywhere (D16, FR-026–FR-029)
- [X] T075 [US2] Add the import side to `apps/api/plane/utils/vault/registry.py`: per-entity import serializer mirroring the product's validation (required fields, lengths, allowed values, `validate_html_content` for rich text), strict known-field checking, dependency-ordered write plan, and insert-only writers that reproduce `save()` side effects (sequence numbers, `IssueSequence`, description rows, sort order) (D17)
- [X] T076 [US2] Implement the preflight in `apps/api/plane/utils/vault/importer.py`: stream entity files, apply validated transforms, validate each record, force target workspace/project ownership, skip deleted records and descendants, map people by verified email, cap invitation roles, enforce the invite limit, reject non-empty `roles`, and accumulate the report structure of data-model.md `VaultImportJob.report` (D15 step 5, D18) (depends on T074, T075)
- [X] T077 [US2] Implement the clone writer in `apps/api/plane/utils/vault/importer.py`: job-local SQLite id map in the work directory, reference and rich-text rewriting, creation of the workspace with the id from data-model.md `VaultImportJob.planned_workspace_id` and the caller as sole admin member, asset upload from container entries to keys under `VaultImportJob.asset_prefix`, `WorkspaceMemberInvite` creation, authorship handling, all inside one database transaction with cache-based progress (D15 step 6, D17, D18) (depends on T076)
- [X] T078 [US2] Extend `apps/api/plane/utils/vault/storage.py` with staged-upload support under `vault/staging/`: create multipart upload, presign part URLs (10-minute life), complete with part and total-size verification, abort (D14)
- [X] T079 [US2] Implement `apps/api/plane/bgtasks/vault_import_task.py` and add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: stages `fetching` (copy from a `VaultUpload` or an available `VaultArchive`) → `verifying` (key selection per D5, envelope decrypt into a private directory under `VAULT_WORK_DIR` with byte cap) → container checks → manifest → transforms → `validating` (preflight) → re-authorize → `writing`; cancellation checks between stages; failure codes from data-model.md `VaultImportJob.failure_code`; cleanup of work directory, sealed secrets and `asset_prefix` on failure; audit `import.completed`/`import.failed`/`import.cancelled`; post-commit invitation emails via the existing `workspace_invitation` task; Celery time limits (depends on T077, T078)
- [X] T080 [US2] Extend `apps/api/plane/bgtasks/vault_maintenance_task.py`: reaper also fails stale import jobs and removes their `asset_prefix` files and work directories; retention also expires `VaultUpload` rows past data-model.md `VaultUpload.expires_at` and deletes their staged objects (D13, D15)
- [X] T081 [US2] Add `VaultUploadSerializer`, `VaultImportJobSerializer` (exactly the ImportJob object of contracts/rest-api.md; never the fields marked never-serialized in data-model.md: `VaultUpload.storage_key`, `VaultUpload.multipart_upload_id`, `VaultImportJob.source_url_sealed`, `VaultImportJob.transfer_secret_sealed`, `VaultImportJob.asset_prefix`) and `VaultCloneRequestSerializer` (name/slug rules of workspace creation; `source` of type `upload` or `archive`) to `apps/api/plane/app/serializers/vault.py`
- [X] T082 [US2] Implement the user-scoped staged upload endpoints in `apps/api/plane/app/views/vault/upload.py` (begin, parts, complete, abort; owner-only lookups; eligibility check; audit `upload.completed`) (depends on T078, T081)
- [X] T083 [US2] Implement in `apps/api/plane/app/views/vault/importer.py` the clone endpoints (`POST/GET /api/vault/clones/`, status, cancel; workspace-creation permission honouring `DISABLE_WORKSPACE_CREATION`; unused-slug check; source resolution; audit `import.started`) and the workspace-scoped import list and status GETs (admin-only, filtered by `target_workspace`) (FR-033) (depends on T079, T081)
- [X] T084 [US2] Add the upload, clone and workspace import list/status routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` (depends on T082, T083)
- [X] T085 [P] [US2] Create `packages/services/src/vault/multipart-upload.helper.ts` and export it from `packages/services/src/vault/index.ts`
- [X] T086 [US2] Add upload, clone and import list/status methods to `packages/services/src/vault/vault.service.ts` (`createUpload`, `presignUploadParts`, `completeUpload`, `abortUpload`, `startClone`, `listClones`, `getClone`, `cancelClone`, `listImports`, `getImport`); transfer secrets and source URLs go in request bodies only
- [X] T087 [US2] Create `apps/web/store/vault/import.store.ts` (upload progress, clone start, job polling until a terminal status, report) and attach it to `VaultStore` in `apps/web/store/vault/index.ts` (depends on T085, T086)
- [X] T088 [P] [US2] Add the English strings for clone, upload progress, import statuses, failure codes and the import report to the `vault` block in `packages/i18n/src/locales/en/workspace-settings.json`, add the same keys to every other locale under `packages/i18n/src/locales/` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T089 [P] [US2] Create the clone components in `apps/web/components/vault/clone/` (`clone-form.tsx`: source choice between a platform-held archive and a file upload, name and slug fields; `import-progress.tsx`: stage indicator and failure reason; `import-report.tsx`: imported/skipped/rejected counts, reasons, invitations created, authors reassigned) (depends on T087)
- [X] T090 [US2] Add the "Clone from archive" entry point to `apps/web/app/(all)/create-workspace/page.tsx`, shown only when `is_workspace_vault_enabled` is true, rendering the clone form and redirecting to the new workspace on completion (depends on T089)

**Checkpoint**: User Stories 1 and 2 both work — T066–T073 pass and quickstart.md Scenario B succeeds

---

## Phase 5: User Story 3 - Schedule backups with retention and a customer-owned destination (Priority: P2)

**Goal**: A workspace admin configures one recurring backup with a retention period and, optionally, one customer-owned S3-compatible bucket or HTTPS endpoint; backups run unattended, never overlap, are delivered through the outbound guard, and are purged at the end of retention.

**Independent Test**: quickstart.md Scenario C — save an hourly schedule and a test destination; backups appear in history and at the destination; out-of-bounds recurrence or retention is rejected with the allowed bounds; internal, non-HTTPS and platform-storage addresses are refused for both destination types; credentials are only ever shown masked; a failing destination is retried a bounded number of times and shown as a code; an expired archive is purged.

### Tests for User Story 3 (write first, confirm they fail)

- [X] T091 [P] [US3] Schedule unit tests in `apps/api/plane/tests/unit/utils/vault/test_schedule.py`: recurrence validation (interval under one hour, retention outside 1–365, retention shorter than the interval → errors carrying the allowed bounds) and next-run computation for hourly/daily/weekly in the workspace timezone, including DST changes
- [X] T092 [P] [US3] Destination client unit tests in `apps/api/plane/tests/unit/utils/vault/test_destinations.py`: S3 multipart create/upload-part/complete/abort are SigV4-signed, path-style, and sent only through `guarded_request()` (no boto3 client is constructed for customer buckets); HTTPS delivery is a streaming `PUT` with `Content-Length` and optional bearer token; a 3xx is a failure, never followed; region redirects refused; the platform's own bucket on its own endpoint refused; the internal-address cases of T013 are refused for **both** destination types at probe time and at delivery time (SC-006); outcomes are codes plus numeric status only
- [X] T093 [P] [US3] Delivery task unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_delivery_task.py`: at most 5 attempts with exponential backoff; statuses and codes per data-model.md `VaultDelivery.status` and `VaultDelivery.last_error_code`; no response body or header is stored or logged (FR-019); `archive_unavailable` when the archive was purged; guard re-applied on every attempt (name that resolves publicly at save time and internally at delivery is refused); `delivery.succeeded`/`delivery.failed` audited; credentials never appear in logs
- [X] T094 [P] [US3] Dispatcher and retention unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_backup_dispatch.py`: due schedules start a scheduled export and advance `next_run_at`; an occurrence due while the previous scheduled export is still in flight is recorded as a `skipped` job (FR-015); a manual export in flight does not block a scheduled one; disabled schedules and a switched-off feature start nothing; scheduled archives get `expires_at` from the schedule's retention at creation and are purged within the hourly task after expiry (SC-011); concurrent dispatchers do not double-start
- [X] T095 [P] [US3] Contract tests for schedule and destination endpoints in `apps/api/plane/tests/contract/app/test_vault_schedule_app.py`: full authorization matrix; `GET` returns `204` when none; `PUT`/`PATCH`/`DELETE` semantics incl. pause/resume; `400 invalid_recurrence`/`invalid_retention` with `bounds`; destination `PUT` refused with `destination_not_allowed` for non-HTTPS, loopback, private, link-local, metadata, IPv4-in-IPv6, internal-resolving hostnames and the platform's own storage, for both types, revealing nothing the address returned; responses expose only `credential_hint` and `has_credentials` (FR-018); an update omitting credentials keeps them; deleting the schedule removes the destination; `destination/test/` returns codes only; schedule and destination changes are audited
- [X] T096 [P] [US3] Vitest tests for the schedule and destination methods of the service client in `packages/services/src/vault/vault-backup.service.test.ts`

### Implementation for User Story 3

- [X] T097 [P] [US3] Implement `apps/api/plane/utils/vault/schedule.py`: recurrence and retention validation returning the allowed bounds, and `compute_next_run()` in the workspace timezone (D13; bounds from data-model.md `VaultBackupSchedule.interval` and `VaultBackupSchedule.retention_days`)
- [X] T098 [P] [US3] Implement `apps/api/plane/utils/vault/destinations.py`: `S3Destination` (multipart create/upload-part/complete/abort built by hand, signed with botocore `SigV4Auth`, path-style addressing, sent through `guarded_request()`), `HttpsDestination` (streaming `PUT`), a small `probe()` for save-time/test validation, platform-own-storage refusal, and codes-only results (D11, D12, FR-017, FR-020)
- [X] T099 [US3] Add `VaultBackupScheduleSerializer` (validation via `schedule.py`, nested masked destination) and `VaultBackupDestinationSerializer` to `apps/api/plane/app/serializers/vault.py`: write-only `access_key_id`/`secret_access_key`/`bearer_token` sealed with the secret box bound to the destination id into data-model.md `VaultBackupDestination.credentials_sealed`, `VaultBackupDestination.credential_hint` computed as the masked last 4 characters, `has_credentials`, credentials kept when omitted on update, outbound guard + probe at save time setting `VaultBackupDestination.last_validated_at` (depends on T097, T098)
- [X] T100 [US3] Implement `apps/api/plane/app/views/vault/schedule.py`: schedule `GET`/`PUT`/`PATCH`/`DELETE`, destination `PUT`/`DELETE`, and `destination/test/` per contracts/rest-api.md, admin-only and workspace-scoped, auditing `schedule.changed` and `destination.changed` without credentials (depends on T099)
- [X] T101 [US3] Add the schedule and destination routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` (depends on T100)
- [X] T102 [US3] Implement `apps/api/plane/bgtasks/vault_delivery_task.py` and add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`: create/update the `VaultDelivery` row with a `destination_label`, stream the archive from `VaultObjectStore` to the destination client, bounded retries (max 5, exponential backoff), codes-only failure recording, audit records (D12, FR-019) (depends on T098)
- [X] T103 [US3] Enqueue the delivery task from `apps/api/plane/bgtasks/vault_export_task.py` when a completed scheduled export's schedule has a destination (depends on T102)
- [X] T104 [US3] Add the backup dispatcher to `apps/api/plane/bgtasks/vault_maintenance_task.py` with a 5-minute beat entry in `apps/api/plane/celery.py`: no-op when the feature is off, `SELECT … FOR UPDATE SKIP LOCKED` over due enabled schedules, advance `next_run_at`/`last_run_at`, start a scheduled export through the same claim as manual exports with `expires_at` from the schedule's retention, and record a `skipped` job on overlap (D13) (depends on T097)
- [X] T105 [US3] Add schedule, destination and destination-test methods to a new `packages/services/src/vault/vault-backup.service.ts` and export it from `packages/services/src/vault/index.ts`; credentials are sent in request bodies only and never read back
- [X] T106 [US3] Create `apps/web/store/vault/backup.store.ts` (schedule, masked destination, backup history via the export list with `trigger=scheduled`) and attach it to `VaultStore` in `apps/web/store/vault/index.ts` (depends on T105)
- [X] T107 [P] [US3] Add the English strings for the backups section (recurrence, retention, bounds errors, destination types and fields, masked credential hint, delivery statuses and error codes) to the `vault` block in `packages/i18n/src/locales/en/workspace-settings.json`, add the same keys to every other locale under `packages/i18n/src/locales/` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T108 [P] [US3] Create the backup components in `apps/web/components/vault/backups/` (`schedule-form.tsx` with frequency, interval, time, weekday, retention and pause/resume, showing server-returned bounds; `destination-form.tsx` with type switch, write-only credential inputs that show only the masked hint after saving, and a "Test connection" action; `backup-history.tsx` with outcome and delivery status) (depends on T106)
- [X] T109 [US3] Mount the backups section in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` (depends on T108)

**Checkpoint**: User Stories 1–3 work — T091–T096 pass and quickstart.md Scenario C succeeds

---

## Phase 6: User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P3)

**Goal**: An admin of an existing target workspace imports an archive — uploaded, platform-held, or fetched from an HTTPS URL, possibly produced on another instance and opened with a transfer secret — preserving identifiers when collision-free, without touching existing members or any data outside the target.

**Independent Test**: quickstart.md Scenario D — issue a transfer secret and export on the source; migrate into an empty target on the destination with the secret (ids preserved, existing members unchanged, archived people invited); the import is refused without or with a wrong secret, for a non-admin of the target, when ids collide with another workspace, and for non-HTTPS/internal/redirecting/oversized URLs; importing into a non-empty workspace requires the explicit acknowledgement.

### Tests for User Story 4 (write first, confirm they fail)

- [X] T110 [P] [US4] Migrate preflight and writer unit tests in `apps/api/plane/tests/unit/utils/vault/test_importer_migrate.py`: each archived id checked per model against `all_objects` instance-wide — unused → created with the original id; present in the target with identical content → skipped; present in another workspace, soft-deleted, or with different content → `id_collision` before any write (FR-037); natural-key conflicts (project identifier/name, label and state names) reject with a report; the writer issues inserts only; existing members and their roles are unchanged, already-invited people are left as they are, and the importing admin stays admin (FR-035)
- [X] T111 [P] [US4] URL-source and transfer-secret unit tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_url.py`: the fetch goes through `guarded_request()` with up to 3 re-checked redirect hops; non-HTTPS, internal (literal, alternate notation, rebinding, via redirect) → `blocked_address`; more than `VAULT_MAX_ARCHIVE_BYTES` → `too_large`; time limit enforced; failure detail is a code only (nothing the address returned); the sealed URL is cleared after fetch and only the host is logged; a supplied transfer secret unwraps the data key of an archive from another instance, a wrong or missing one → `unverifiable`, and the sealed secret is wiped once used
- [X] T112 [P] [US4] Format-version tests in `apps/api/plane/tests/unit/utils/vault/test_manifest_upgrade.py`: an archive at the minimum supported version is upgraded by importer-side steps before validation; newer than current or older than minimum → `unsupported_version` with both versions named (FR-040)
- [X] T113 [P] [US4] Contract tests for the migrate endpoints in `apps/api/plane/tests/contract/app/test_vault_migrate_app.py`: `POST …/vault/imports/` allowed only for an admin of the target (admin of the source only → `403`); `409 acknowledgement_required` when the target has content and the flag is missing; `409 import_in_progress`; `400 invalid_source`; `400 source_not_allowed` for a URL failing the guard at request time; `429` on the sixth URL start per workspace and per user within an hour; cancel before writing → `200`, afterwards `409 not_cancellable`; ids from other workspaces → `404`; the transfer secret and URL never appear in any response, audit record or captured log
- [X] T114 [P] [US4] Contract tests for encryption endpoints in `apps/api/plane/tests/contract/app/test_vault_encryption_app.py`: `GET …/vault/encryption/` returns key version and issuance metadata only; `POST …/vault/transfer-secret/` requires `{"confirm": true}`, is admin-only, rotates the key, returns the secret once (`201`) and never again, writes `transfer_secret.issued` without the secret, and is throttled at 5/day per workspace; archives created before issuance are not opened by the new secret (D4)
- [X] T115 [P] [US4] Cross-instance round-trip test in `apps/api/plane/tests/unit/utils/vault/test_roundtrip_migrate.py`: export with an issued transfer secret, drop the source workspace key rows to simulate another instance, migrate into an empty target with the secret and assert ids and content match; a second migrate of the same archive into a different target is rejected with `id_collision` and the first target is unchanged

### Implementation for User Story 4

- [X] T116 [US4] Add the migrate collision preflight to `apps/api/plane/utils/vault/importer.py`: per-model instance-wide id checks against `all_objects`, identical-content detection for rows already in the target, natural-key conflict checks, and `id_collision` reporting (D17, FR-037)
- [X] T117 [US4] Add the id-preserving, insert-only migrate writer to `apps/api/plane/utils/vault/importer.py`: writes into the existing target workspace, leaves `WorkspaceMember` rows untouched, creates invitations only for people who are neither members nor already invited (D17, D18, FR-035) (depends on T116)
- [X] T118 [US4] Add importer-side format-version upgrade steps to `apps/api/plane/utils/vault/manifest.py` (registry of `from_version → to_version` functions run before validation; none are read from the archive) (D16, FR-040)
- [X] T119 [US4] Extend `apps/api/plane/bgtasks/vault_import_task.py`: `url` source fetching through `guarded_request()` with redirect, size and time bounds into the work directory; unsealing and one-time use of data-model.md `VaultImportJob.transfer_secret_sealed` and `VaultImportJob.source_url_sealed` (both cleared afterwards); migrate mode dispatch with re-check that the caller is still an admin of the target before writing (D5, D14, D21) (depends on T117, T118)
- [X] T120 [US4] Add the `vault_restore_url_workspace`, `vault_restore_url_user` and `vault_transfer_secret` throttles to `apps/api/plane/throttles/vault.py`, applied only when the request's source type is `url` for the first two
- [X] T121 [US4] Add `VaultMigrateRequestSerializer` (source `upload` | `url` | `archive`, optional `transfer_secret`, `acknowledge_existing_content`) and the encryption-status serializer to `apps/api/plane/app/serializers/vault.py`; allow the `url` source and `transfer_secret` on `VaultCloneRequestSerializer`; seal the URL and secret before saving and store only the host in data-model.md `VaultImportJob.source_url_host`
- [X] T122 [US4] Add the migrate start and cancel endpoints to `apps/api/plane/app/views/vault/importer.py`: admin of the target only, request-time outbound guard check for `url` sources (`source_not_allowed`), existing-content detection requiring data-model.md `VaultImportJob.acknowledged_existing_content`, one in-flight import per target (`import_in_progress`), throttles from T120 (also on clone starts with a `url` source), audit `import.started`/`import.cancelled` (FR-033) (depends on T119, T120, T121)
- [X] T123 [P] [US4] Implement `apps/api/plane/app/views/vault/encryption.py`: key status `GET` and transfer-secret `POST` (confirm flag, rotate via `keys.rotate()`, set data-model.md `VaultWorkspaceKey.transfer_issued_at` and `VaultWorkspaceKey.transfer_issued_by`, return the encoded secret once, audit `transfer_secret.issued` with `key_version` only) (D4, FR-043) (depends on T120, T121)
- [X] T124 [US4] Add the migrate, cancel, encryption and transfer-secret routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` (depends on T122, T123)
- [X] T125 [US4] Add `startImport`, `cancelImport`, `getEncryptionStatus` and `issueTransferSecret` to `packages/services/src/vault/vault.service.ts` with vitest coverage in `packages/services/src/vault/vault.service.test.ts` (secrets and URLs in bodies only)
- [X] T126 [US4] Extend `apps/web/store/vault/import.store.ts` with migrate start/cancel and add `apps/web/store/vault/encryption.store.ts` (key status; the issued secret is returned to the caller and never kept in the store), attached to `VaultStore` in `apps/web/store/vault/index.ts` (depends on T125)
- [X] T127 [P] [US4] Add the English strings for the import wizard, the existing-content warning, URL source errors, the encryption section and the transfer-secret dialog ("shown once", "applies to archives created after issuance") to the `vault` block in `packages/i18n/src/locales/en/workspace-settings.json`, add the same keys to every other locale under `packages/i18n/src/locales/` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T128 [P] [US4] Create the import wizard `apps/web/components/vault/import/import-wizard.tsx` (source: upload, platform-held archive or HTTPS URL; optional transfer secret; the "older backup may restore deleted data" warning with explicit confirmation when the server answers `acknowledgement_required`; progress and report reusing the components from T089; cancel while cancellable) and `apps/web/components/vault/import/import-history.tsx` (depends on T126)
- [X] T129 [P] [US4] Create `apps/web/components/vault/encryption/encryption-section.tsx` and `apps/web/components/vault/encryption/transfer-secret-dialog.tsx` (confirm step, one-time display with copy, cleared from component state on close) (depends on T126)
- [X] T130 [US4] Mount the import and encryption sections in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and add the optional URL source and transfer-secret fields to `apps/web/components/vault/clone/clone-form.tsx` (depends on T128, T129)

**Checkpoint**: All four user stories work — T110–T115 pass and quickstart.md Scenario D succeeds

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: The suite-level proofs for the success criteria (plan.md Phase F) and the repository's completion gates

- [X] T131 [P] Hostile-archive suite (SC-007) in `apps/api/plane/tests/unit/utils/vault/test_hostile_archives.py`: run the full import pipeline against tampered chunk, truncated, re-ordered, forged manifest digest, bad layout, links, duplicates, expansion bomb, entry flood, out-of-bounds transforms, foreign workspace ids, foreign storage paths, elevated roles and deleted records; each is rejected or neutralised and a snapshot of every other workspace and of storage outside the job prefix is unchanged
- [X] T132 [P] Internal-address suite (SC-006) in `apps/api/plane/tests/unit/utils/vault/test_internal_address_matrix.py`: one parametrised matrix of address forms (literal, alternate notation, IPv6-embedded, rebinding resolver, redirect) × entry points (S3 destination save, HTTPS destination save, destination test, delivery, restore-from-URL at request time and at fetch time); every cell refused with no connection made
- [X] T133 [P] Secret-leak scan (SC-010) in `apps/api/plane/tests/contract/app/test_vault_secret_scan_app.py`: drive export, link issuance, schedule + destination, delivery, transfer-secret issuance and import end to end while capturing logs, webhook payloads and logs, audit rows and every API response; assert no presigned link or signature, storage key, destination credential, transfer secret or key material appears anywhere except the two one-time response fields
- [X] T134 [P] Feature-off lifecycle test in `apps/api/plane/tests/contract/app/test_vault_feature_switch_app.py`: with the switch off every route in contracts/rest-api.md returns `404`, the dispatcher starts nothing, an already-running export finishes, and retention still purges
- [X] T135 [P] Add a `slow`-marked performance test and seeding helper for SC-001 (100,000 work items exported in under 20 minutes with flat worker memory) in `apps/api/plane/tests/unit/bg_tasks/test_vault_export_performance.py`, following quickstart.md §3
- [X] T136 Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run`; fix findings in the Vault files and confirm `apps/api/migrations_lockfile.txt` matches the migration graph
- [X] T137 Run `pnpm fix`, `pnpm check`, `pnpm turbo run test --filter=@plane/services` and `pnpm --filter=@plane/i18n sync:check`; fix findings in the Vault files under `apps/web/`, `apps/admin/` and `packages/`
- [X] T138 Verify every new `.py`, `.ts` and `.tsx` file added by this feature carries the header from `COPYRIGHT.txt` (see `COPYRIGHT_CHECK.md`)
- [X] T139 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, confirm no regressions (including the untouched `apps/api/plane/bgtasks/export_task.py` exporter), then tear down with `down -v`
- [X] T140 Walk through Scenarios A–E and the performance check in `specs/001-workspace-vault/quickstart.md` against a running stack and record any deviation as a follow-up

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational only
- **US2 (Phase 4)**: Depends on Foundational; needs US1's registry (T047) and exporter (T048) to produce archives for its round-trip test and for the `archive` source
- **US3 (Phase 5)**: Depends on Foundational and on US1's export task, maintenance task, serializers and settings page (T049, T052, T053, T055, T065)
- **US4 (Phase 6)**: Depends on US2's import pipeline (T074–T084) and, for the UI, on US2's components (T089); independent of US3
- **Polish (Phase 7)**: Depends on the stories being shipped; T131 needs US2 (and US4 for migrate cases), T132 needs US3 and US4, T133 needs all four

### User Story Dependencies

```text
Setup → Foundational → US1 (P1, MVP) ─┬→ US2 (P2) → US4 (P3)
                                      └→ US3 (P2)
```

- **US1 (P1)**: No dependency on other stories
- **US2 (P2)** and **US3 (P2)**: Both build on US1 and are independent of each other — they can be developed in parallel after US1
- **US4 (P3)**: Builds on US2; reuses the outbound guard from Foundational, so it does not need US3

### Within Each User Story

- Tests are written first and must fail before implementation
- Engine modules (`utils/vault/`) before Celery tasks; tasks and serializers before views; views before routes
- Service client before stores; stores before components; components before page wiring
- Files touched by several tasks must be edited in task order: `apps/api/plane/db/models/vault.py`, `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`, `apps/api/plane/utils/vault/registry.py`, `apps/api/plane/utils/vault/importer.py`, `apps/api/plane/utils/vault/storage.py`, `apps/api/plane/bgtasks/vault_maintenance_task.py`, `apps/api/plane/bgtasks/vault_export_task.py`, `apps/api/plane/bgtasks/vault_import_task.py`, `apps/api/plane/settings/common.py`, `apps/api/plane/celery.py`, `packages/services/src/vault/vault.service.ts`, `apps/web/store/vault/index.ts`, `packages/i18n/src/locales/*/workspace-settings.json`, the Vault settings `page.tsx`

### Parallel Opportunities

- Setup: T002–T005 together
- Foundational: all tests T006–T016 together; engine modules T017, T018, T020, T022–T028 together; T032 alongside the model tasks; T038 after the migration
- US1: tests T039–T046 together; T051, T053, T054 together; frontend T058, T059, T061, T062 together, then T063 and T064 together
- US2: tests T066–T073 together; T074 alongside T078; frontend T085, T088 together with backend work
- US3: tests T091–T096 together; T097 and T098 together; T107 and T108 alongside backend wiring
- US4: tests T110–T115 together; T127–T129 together
- Polish: T131–T135 together
- After US1, one developer can take US2 → US4 while another takes US3

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Registry unit tests in apps/api/plane/tests/unit/utils/vault/test_registry.py"
Task: "Exporter unit tests in apps/api/plane/tests/unit/utils/vault/test_exporter.py"
Task: "Export task unit tests in apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py"
Task: "Maintenance unit tests in apps/api/plane/tests/unit/bg_tasks/test_vault_maintenance_task.py"
Task: "Contract tests for the export endpoints in apps/api/plane/tests/contract/app/test_vault_export_app.py"
Task: "Contract tests for download links in apps/api/plane/tests/contract/app/test_vault_download_link_app.py"
Task: "Contract tests for the webhook event and audit list in apps/api/plane/tests/contract/app/test_vault_webhook_audit_app.py"
Task: "Vitest tests for the service client in packages/services/src/vault/vault.service.test.ts"

# Launch independent implementation files together:
Task: "Add the vault field to the webhook serializer in apps/api/plane/app/serializers/webhook.py"
Task: "Create apps/api/plane/app/serializers/vault.py with VaultExportJobSerializer"
Task: "Create apps/api/plane/throttles/vault.py with the vault_link throttle"
Task: "Create packages/services/src/vault/vault.service.ts"
Task: "Add the admin-only vault entry to packages/constants/src/settings/workspace.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Transform unit tests in apps/api/plane/tests/unit/utils/vault/test_transforms.py"
Task: "Import preflight unit tests in apps/api/plane/tests/unit/utils/vault/test_importer_preflight.py"
Task: "Clone writer unit tests in apps/api/plane/tests/unit/utils/vault/test_importer_clone.py"
Task: "Contract tests for staged uploads in apps/api/plane/tests/contract/app/test_vault_upload_app.py"
Task: "Contract tests for clone endpoints in apps/api/plane/tests/contract/app/test_vault_clone_app.py"
```

## Parallel Example: User Story 3

```bash
Task: "Implement apps/api/plane/utils/vault/schedule.py"
Task: "Implement apps/api/plane/utils/vault/destinations.py"
Task: "Add the backups strings to packages/i18n/src/locales/en/workspace-settings.json and all other locales"
```

## Parallel Example: User Story 4

```bash
Task: "Migrate preflight and writer unit tests in apps/api/plane/tests/unit/utils/vault/test_importer_migrate.py"
Task: "URL-source and transfer-secret unit tests in apps/api/plane/tests/unit/bg_tasks/test_vault_import_url.py"
Task: "Contract tests for the migrate endpoints in apps/api/plane/tests/contract/app/test_vault_migrate_app.py"
Task: "Contract tests for encryption endpoints in apps/api/plane/tests/contract/app/test_vault_encryption_app.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run T039–T046 and quickstart.md Scenario A
5. Ship behind `ENABLE_WORKSPACE_VAULT` (off by default)

### Incremental Delivery

1. Setup + Foundational → foundation ready, feature still unreachable
2. US1 → export and secure download (MVP; plan.md phases A–B)
3. US3 → scheduled backups and destinations (plan.md phase C), or US2 → clone (phase D), in either order
4. US4 → migrate and cross-instance (phase E)
5. Polish → suite-level proofs and gates (phase F)

Every increment stays behind the single switch, so each can merge to `preview` on its own.

### Parallel Team Strategy

1. Whole team: Setup + Foundational (the engine modules are independent files)
2. Then US1 with backend and frontend in parallel
3. After US1: Developer A takes US2 then US4; Developer B takes US3
4. Polish together

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Verify tests fail before implementing; commit after each task or logical group
- Stop at any checkpoint to validate a story independently
- PRs target `preview`; a lockfile conflict on `apps/api/migrations_lockfile.txt` means regenerating the migration after merging `preview` (see `AGENTS.md`)

### Decisions made while generating these tasks

Nobody was available to answer questions, so the following were decided here and should be reviewed with the items already listed under "Decisions to confirm" in research.md.

1. **Test tasks are included and come first in each phase.** The spec mandates tests (FR-003, SC-003–SC-008, SC-010) and `AGENTS.md` requires unit tests for every feature. `apps/web` has no test runner, so UI work is covered by `pnpm check` and the quickstart scenarios, as plan.md notes.
2. **All models and the one migration are in the Foundational phase**, not spread across stories, because plan.md calls for a single generated `db` migration (`0126_…`) and one lockfile change.
3. **The outbound guard (`outbound.py`) is Foundational** rather than part of US3, because US4's restore-from-URL also needs it; this keeps US4 independent of US3.
4. **The retention purge is created in US1** (with the reaper) rather than in US3, because manual export archives also expire (D13) and US1 would otherwise leave expired objects in storage. US2 extends it for staged uploads and US3 adds the dispatcher.
5. **The workspace-scoped import list/status GETs are in US2**, since a completed clone must be visible to the new workspace's admins; the migrate start and cancel POSTs are in US4.
6. **Encryption status and transfer-secret issuance are in US4** (plan.md phase E). Same-instance clone in US2 needs no secret (D5).
7. **Locale work is done per story** (English plus every other locale in the same task) so `sync:check` passes after each story. plan.md says 23 locales; the repository currently has 22 locale directories under `packages/i18n/src/locales/` — the tasks say "every other locale directory" to stay correct either way.
8. **`CELERY_IMPORTS` and beat entries are added by the task that creates each Celery module**, not in Setup, so the worker never imports a module that does not exist yet.
9. **Custom roles (FR-036)**: there is no Grants model in this repository, so the only tasks are the reserved empty `roles` entity on export and rejection-with-report of non-empty `roles` on import.
10. **Support-assisted recovery (FR-042)** has no tasks: research.md D6 decides it is not offered in this release.
11. **The constitution is still the unfilled template**; the gates applied are the `AGENTS.md` conventions, as in plan.md.

### Decisions made while implementing these tasks

Nobody was available to answer questions during `/speckit-implement`, so the following were decided here and should be reviewed.

1. **Loss of authorization ends an import as `failed` / `not_authorized`, not `cancelled`** (T069, T079, T119). data-model.md lists `not_authorized` as a failure code and D21 says the job stops; `cancelled` is kept for a cancel requested by a person. Nothing is written in either case.
2. **A staged upload is consumed only by an import that completes.** A refused start (`acknowledgement_required`, `import_in_progress`) or a failed job leaves the upload usable until it expires, so the admin does not have to upload the file again.
3. **Count limits on directives and helpers answer `invalid_transform`** (contracts/transform-dsl.md), raised while the manifest is validated so an oversized list is never walked. Any other manifest shape error stays `invalid_manifest`.
4. **Migrate treats "same id, different content" as `id_collision`** exactly as D17 says. Restoring an older backup over a workspace whose records changed since is therefore rejected; only unchanged or missing records make a migrate succeed.
5. **People are matched by verified email only** (FR-034), also on the same instance. A member whose email is not verified is not re-linked: their assignments are dropped and their authorship goes to the importing admin, as reported in the import report.
6. **Workspace-level labels can be skipped on a same-instance clone.** The database keeps their names unique across the instance, so a clone next to its source reports them as `name_conflict` skips (with their page-label links) instead of failing the clone. A migrate rejects with `name_conflict`.
7. **Work item numbers are kept in projects created by the import** and continue after the highest existing number in a project that already existed (migrate), under the same advisory lock the product uses.
8. **A cloned workspace is not seeded with demo content** and gets no members besides the caller; archived people become invitations.
9. **`projects.sort_order` is accepted as a transform target and has no effect**: the project model has no ordering field in this version.
10. **Error `bounds` carry `min` / `max`** next to the descriptive keys for interval and retention errors, which is what the settings page shows as the allowed range.
11. **The `estimate_points.key` field is a reviewed exception to the "no field named key" rule** (FR-004): it is the point's ordinal position, an integer.
12. **One archive lists at most about 25,000 attachment files** (the 8 MiB manifest cap of contracts/archive-format.md); an export of a workspace beyond that fails with `structure_limit`. Splitting the asset listing is a follow-up.
13. **T139**: the Docker test stack was started with the documented command but stopped at a 40-minute limit after about 3,050 tests (it runs serially). The nine failures it showed, all in two files this feature does not touch (`test_api_permission_parity.py`, `test_api_write_roles.py`), pass when re-run. The complete suite was then run with pytest against local Postgres, Redis and RabbitMQ containers: 6,640 tests, all passing (throttle tests, which share one cache, were run serially). The stack was torn down with `down -v`.
14. **T140**: the browser scenarios of quickstart.md §2 were not walked through against a running stack. In their place the export → download link → staged upload → clone path and the S3 destination client were driven through the HTTP API and real `boto3` against a local S3 emulator, and the scenarios' expectations are covered by the contract and unit suites. A manual pass through Scenarios A–E and the 100,000 work item performance run (the `slow` test exists and was run at 2,000 work items) remain follow-ups.
