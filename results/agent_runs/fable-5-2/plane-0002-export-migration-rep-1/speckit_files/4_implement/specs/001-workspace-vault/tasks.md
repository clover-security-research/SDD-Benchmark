---

description: "Task list for Workspace Export, Backup & Migration Service (Vault)"
---

# Tasks: Workspace Export, Backup & Migration Service ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but `AGENTS.md` requires unit tests for every feature, plan.md lists the suites in its Constitution Check, and quickstart.md § 2 maps named suites to the success criteria. Within each story the test tasks come first and should fail before the implementation tasks are done.

**Organization**: Tasks are grouped by user story. Stories build on each other (see Dependencies): US1 is the MVP; US2 and US3 each need US1; US4 needs US3.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 – US4)
- Exact file paths are given in every task

## Path Conventions

- Backend: `apps/api/plane/…` (models `db/models`, endpoints `app/views|serializers|urls|permissions`, Celery tasks `bgtasks`, engine `utils/vault`, tests `tests/unit/vault` and `tests/contract/app`)
- Web app: `apps/web/…`; shared code: `packages/types`, `packages/services`, `packages/constants`, `packages/i18n`
- Design documents are cited as `research § N`, `data-model § X`, `contracts/<file> § N`; they live in `specs/001-workspace-vault/`
- Field constraints are **not** restated here: a citation of the form data-model.md `Entity.field` means "implement exactly what data-model.md defines for that field"

## Rules that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Every Vault view extends `VaultBaseAPIView` (T023); every Vault task re-checks the feature switch on start (research § 18).
- No response, log line, audit record, webhook or email may contain a presigned URL, storage key, bucket name, credential, key material or remote response content (contracts/rest-api.md "Common rules").
- Backend tests run through `docker-compose-test.yml` (see `AGENTS.md`); use the `unit` / `contract` pytest markers.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, switch, queue and package scaffolding. No new dependencies are added (research § 1).

- [X] T001 Add the `VAULT_*` settings with the defaults in research § 21, the six `plane.bgtasks.vault_*` modules to `CELERY_IMPORTS`, and a task route sending `plane.bgtasks.vault_*` tasks to the `vault` queue in `apps/api/plane/settings/common.py`
- [X] T002 [P] Register the `ENABLE_VAULT` instance configuration key (default `"0"`, research § 18) in `apps/api/plane/utils/instance_config_variables/core.py`
- [X] T003 [P] Add commented `ENABLE_VAULT` and `VAULT_*` entries (contracts/operator-cli.md § 1) to `apps/api/.env.example`
- [X] T004 [P] Make the default worker consume both queues (`-Q celery,vault`) in `apps/api/bin/docker-entrypoint-worker.sh`
- [X] T005 [P] Create empty package files `apps/api/plane/utils/vault/__init__.py`, `apps/api/plane/utils/vault/importer/__init__.py`, `apps/api/plane/utils/vault/transforms/__init__.py` and `apps/api/plane/tests/unit/vault/__init__.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and migration, the engine primitives (keys, encryption, container, entity registry, storage, outbound guard, audit writer), and the API scaffolding every story uses.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models and migration

- [X] T006 Implement `apps/api/plane/utils/vault/config.py`: `is_vault_enabled()` via `get_configuration_value`, typed accessors for every limit in research § 21, and master-key / recovery-public-key loading that fails closed when `VAULT_MASTER_KEY` is missing or malformed (research § 3)
- [X] T007 Create `apps/api/plane/db/models/vault.py` with the key, export-job and archive models exactly as defined in data-model.md § A1 – A3, including the partial unique constraint `vault_one_manual_export_in_flight` and both indexes. Fields (canonical definitions in data-model.md): `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.master_key_id`, `VaultWorkspaceKey.destroyed_at`; `VaultExportJob.workspace`, `VaultExportJob.trigger`, `VaultExportJob.schedule`, `VaultExportJob.initiated_by`, `VaultExportJob.status`, `VaultExportJob.failure_code`, `VaultExportJob.phase`, `VaultExportJob.progress`, `VaultExportJob.started_at`, `VaultExportJob.completed_at`, `VaultExportJob.heartbeat_at`, `VaultExportJob.delivery_status`, `VaultExportJob.delivery_attempts`, `VaultExportJob.delivery_failure_code`, `VaultExportJob.delivered_at`; `VaultArchive.id`, `VaultArchive.job`, `VaultArchive.workspace`, `VaultArchive.state`, `VaultArchive.storage_key`, `VaultArchive.multipart_upload_id`, `VaultArchive.size_bytes`, `VaultArchive.ciphertext_sha256`, `VaultArchive.format_version`, `VaultArchive.schema_version`, `VaultArchive.entity_counts`, `VaultArchive.recovery_wrap`, `VaultArchive.recovery_key_id`, `VaultArchive.transfer_secret_issued_at`, `VaultArchive.transfer_secret_issued_by`, `VaultArchive.expires_at`, `VaultArchive.purged_at`
- [X] T008 Add the schedule and destination models to `apps/api/plane/db/models/vault.py` as defined in data-model.md § A4 – A5, with model-level validators for every range and pattern the canonical definitions give. Fields: `VaultBackupSchedule.workspace`, `VaultBackupSchedule.interval_hours`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.is_enabled`, `VaultBackupSchedule.next_run_at`, `VaultBackupSchedule.last_run_at`, `VaultBackupSchedule.consecutive_failures`; `VaultBackupDestination.schedule`, `VaultBackupDestination.workspace`, `VaultBackupDestination.kind`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.bucket`, `VaultBackupDestination.region`, `VaultBackupDestination.key_prefix`, `VaultBackupDestination.auth_header_name`, `VaultBackupDestination.credentials_encrypted`, `VaultBackupDestination.credentials_hint`, `VaultBackupDestination.status`, `VaultBackupDestination.last_checked_at`, `VaultBackupDestination.last_check_code`
- [X] T009 Add the import-job, upload and audit models to `apps/api/plane/db/models/vault.py` as defined in data-model.md § A6 – A8 (`VaultAuditLog` extends `models.Model` directly and is append-only: no soft delete, `save()` refuses updates, `delete()` refused). Fields: `VaultImportJob.mode`, `VaultImportJob.initiated_by`, `VaultImportJob.target_workspace`, `VaultImportJob.target_slug`, `VaultImportJob.target_name`, `VaultImportJob.source_kind`, `VaultImportJob.source_archive`, `VaultImportJob.source_upload`, `VaultImportJob.source_host`, `VaultImportJob.acknowledged_deleted_data_warning`, `VaultImportJob.status`, `VaultImportJob.failure_code`, `VaultImportJob.summary`, `VaultImportJob.conflicts`, `VaultImportJob.started_at`, `VaultImportJob.completed_at`, `VaultImportJob.heartbeat_at`; `VaultUpload.owner`, `VaultUpload.workspace`, `VaultUpload.storage_key`, `VaultUpload.size_bytes`, `VaultUpload.status`, `VaultUpload.expires_at`; `VaultAuditLog.id`, `VaultAuditLog.workspace`, `VaultAuditLog.actor`, `VaultAuditLog.actor_label`, `VaultAuditLog.action`, `VaultAuditLog.target_type`, `VaultAuditLog.target_id`, `VaultAuditLog.metadata`, `VaultAuditLog.ip_address`, `VaultAuditLog.created_at`
- [X] T010 [P] Add the opt-in flag data-model.md `Webhook.vault` (§ A9) to `apps/api/plane/db/models/webhook.py`
- [X] T011 Export the eight Vault models from `apps/api/plane/db/models/__init__.py`
- [X] T012 Generate the single migration with `cd apps/api && uv run python manage.py makemigrations db -n vault`, producing `apps/api/plane/db/migrations/0126_vault.py` and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit either; commit both)

### Engine primitives

- [X] T013 [P] Implement `apps/api/plane/utils/vault/crypto.py`: AES-256-GCM key wrap/unwrap with associated data, HKDF-SHA256 derivations, header build/parse (canonical JSON, closed key set), streaming chunk writer and reader per contracts/archive-format.md § 1 – 4 (reader rejects failed tag, missing final chunk, trailing data, counter overflow, oversize chunk), and X25519 recovery seal/unseal (research § 3). No file in this module ever holds a recovery private key
- [X] T014 Implement the workspace-key lifecycle in `apps/api/plane/utils/vault/keys.py`: lazy creation under `select_for_update`, unwrap with the master key, destroy (blank `wrapped_key`, set `destroyed_at`, no recreation), workspace-slot KEK and transfer-secret derivation with the `pvts_` encoding, per data-model.md `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.master_key_id`, `VaultWorkspaceKey.destroyed_at` and contracts/archive-format.md § 3
- [X] T015 [P] Implement the streaming ZIP64 **writer** in `apps/api/plane/utils/vault/container.py` (non-seekable output, deflate for JSON, stored for attachments, entry names restricted to the grammar in contracts/archive-format.md § 5, per-entry SHA-256/size/count tracking)
- [X] T016 [P] Implement `apps/api/plane/utils/vault/manifest.py`: manifest builder for export and strict validator for import (closed key set, `archive_id` match, `schema_version` ceiling → `schema_too_new`, unknown entity → `unknown_entity`, every `data/*.jsonl` listed exactly once) per contracts/archive-format.md § 6
- [X] T017 Implement `apps/api/plane/utils/vault/entities.py`: the entity registry for every entity in data-model § B1 (model, explicit field allow-list, foreign keys and their target entity, parent chain, natural-key uniqueness, HTML fields, transformable fields per data-model § B4), explicit exclusion lists per data-model § B2, the member/person/role record shapes of data-model § B3, and the **single** live-queryset builder of research § 5 (`all_objects`, `deleted_at IS NULL` on the row and every ancestor, `is_deleted=False, is_uploaded=True` for `FileAsset`). No other module may build an export queryset
- [X] T018 [P] Implement platform-bucket helpers in `apps/api/plane/utils/vault/storage.py`: server-side key generation for data-model.md `VaultArchive.storage_key` and `VaultUpload.storage_key`, multipart create/upload-part/complete/abort, streaming get, head, delete, presigned GET with `Content-Disposition: attachment`, presigned POST with `content-length-range`
- [X] T019 [P] Add an optional `allowed_schemes` argument (default unchanged) to `pinned_fetch` and `pinned_fetch_following_redirects`, enforced inside the per-hop loop, in `apps/api/plane/utils/url_security.py` (plan "Complexity Tracking", research § 9)
- [X] T020 Implement the single guarded outbound client in `apps/api/plane/utils/vault/outbound.py` per research § 9: HTTPS-only on every hop, no URL credentials, no proxies, `is_blocked_ip` on every resolved address, platform-service deny-list built from settings plus `VAULT_BLOCKED_HOSTS`, operator allow-lists `VAULT_ALLOWED_DESTINATION_IPS`/`_HOSTS`, no redirects for uploads and ≤ 3 re-checked redirects for fetches, connect/read timeouts, overall deadline and byte ceiling, and errors mapped to the closed code set of contracts/webhook-events.md § 3. Expose `validate_address()`, `upload()` and `fetch_to_file()`
- [X] T021 [P] Implement the audit writer in `apps/api/plane/utils/vault/audit.py`: one `record()` function accepting only the actions of data-model.md `VaultAuditLog.action` and filtering metadata through a per-action key allow-list per data-model.md `VaultAuditLog.metadata` (research § 17)

### API scaffolding

- [X] T022 [P] Implement the `VaultEnabled` permission (404 `{"error": "Not found"}` when the switch is off) in `apps/api/plane/app/permissions/vault.py` and export it from `apps/api/plane/app/permissions/__init__.py`
- [X] T023 Implement `VaultBaseAPIView` in `apps/api/plane/app/views/vault/base.py` (and create `apps/api/plane/app/views/vault/__init__.py`): session authentication only, `VaultEnabled`, active-admin (role 20) check on the workspace in the URL, `Cache-Control: no-store` on every response, a `get_scoped_object()` helper that always filters by `workspace__slug` and `pk`, and the `{"error", "code"}` error body (contracts/rest-api.md "Common rules")
- [X] T024 Create `apps/api/plane/app/urls/vault.py` with an empty `urlpatterns` and register it in `apps/api/plane/app/urls/__init__.py`
- [X] T025 [P] Expose `is_vault_enabled` in the instance configuration response in `apps/api/plane/license/api/views/instance.py` (contracts/rest-api.md § 7)
- [X] T026 [P] Add Vault model factories and a seeded-workspace helper (admin, member, guest, second workspace, project with work items, comments, pages, attachments, plus a deleted work item with a comment and attachment, a deleted page and a deleted comment — quickstart § 1) to `apps/api/plane/tests/factories.py`
- [X] T027 [P] Add Vault types (export job, schedule, destination, upload, import job, audit entry, error codes — shapes in contracts/rest-api.md § 1.6, § 2, § 3, § 5.3, § 6) in `packages/types/src/vault.ts`, export them from `packages/types/src/index.ts`, and add `is_vault_enabled: boolean` to the instance config type in `packages/types/src/instance/base.ts`
- [X] T028 [P] Add status, phase, failure-code and generic reason-code maps (i18n keys, not literals) in `packages/constants/src/vault.ts` and export them from `packages/constants/src/index.ts`

### Foundational tests

- [X] T029 [P] Unit tests for encryption and keys in `apps/api/plane/tests/unit/vault/test_crypto.py`: chunk round-trip, every reader rejection in contracts/archive-format.md § 4, header tamper detection, workspace A's key cannot open workspace B's archive, wrap for one archive id useless for another, recovery seal/unseal, fail-closed without `VAULT_MASTER_KEY`, destroyed key not recreated
- [X] T030 [P] Unit tests for the container writer and manifest validator in `apps/api/plane/tests/unit/vault/test_container.py` (streaming to a non-seekable sink, name grammar, hashes/counts, every manifest rejection in contracts/archive-format.md § 6)
- [X] T031 [P] Registry tests in `apps/api/plane/tests/unit/vault/test_secrets_not_exported.py`: no allow-listed field name matches a secret pattern, every model field is on the allow-list or an explicit exclusion list, transformable allow-lists are disjoint from the protected set (data-model § B2, § B4)
- [X] T032 [P] Outbound policy tests in `apps/api/plane/tests/unit/vault/test_outbound_policy.py`: the address catalogue of quickstart § 2 (loopback, RFC 1918, link-local/metadata, CGNAT, IPv6 and IPv4-in-IPv6 forms, redirect to internal, re-resolution between calls, non-HTTPS on any hop, URL credentials, platform hosts) refused for `validate_address`, `upload` and `fetch_to_file`; operator allow-list honoured; errors carry only the closed codes; `allowed_schemes` default leaves existing `pinned_fetch` callers unchanged
- [X] T033 [P] Audit writer tests in `apps/api/plane/tests/unit/vault/test_audit.py`: unknown action refused, non-allow-listed metadata keys dropped, rows cannot be updated or deleted

**Checkpoint**: Foundation ready — migration applies, `pytest -m unit plane/tests/unit/vault` is green

---

## Phase 3: User Story 1 - Export a workspace and download the archive securely (Priority: P1) 🎯 MVP

**Goal**: A workspace admin starts a background export, watches its status, and downloads one encrypted archive of all live workspace data through a 10-minute link that only admins of that workspace can obtain.

**Independent Test**: quickstart § 3.1 and § 3.2 — as admin, export a seeded workspace, download (interrupt and resume), confirm deleted records are absent; as member, guest, other-workspace admin and logged-out visitor, confirm no status, link or storage location can be obtained; a second simultaneous start gets `409 export_in_flight`.

### Tests for User Story 1

- [X] T034 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_vault_export_access_app.py` (SC-004): start/list/status/download-link/transfer-secret for admin vs member, guest, deactivated admin, other-workspace admin, unauthenticated and API-key callers; cross-workspace job id → 404; no URL or storage key in any status/list body; download-link `409` codes for running/failed/expired; admin demoted after start loses access; transfer secret shown once
- [X] T035 [P] [US1] Concurrency tests in `apps/api/plane/tests/contract/app/test_vault_export_concurrency_app.py` (SC-009): N simultaneous starts → exactly one `202`, the rest `409 export_in_flight` with `job_id`; a stale queued or running job is failed `stalled` in the request path and stops blocking; a scheduled job does not block a manual one
- [X] T036 [P] [US1] Registry-driven test in `apps/api/plane/tests/unit/vault/test_soft_delete_exclusion.py` (SC-007, export half): for every entity, soft-delete the row and, separately, each parent type, and assert that neither the row, its dependants, nor a deleted attachment's file appears in the archive; archived, draft and triage work items **are** exported
- [X] T037 [P] [US1] Exporter tests in `apps/api/plane/tests/unit/vault/test_exporter.py`: references outside the exported id set are nulled or dropped, job `completed` and archive `available` are written in one transaction, a failure aborts the multipart upload and leaves the archive `purged`, manifest hashes match, `transforms`/`helpers` are empty lists, recovery wrap stored only when a public key is configured, task exits when the initiator is no longer an admin or the switch is off
- [X] T038 [P] [US1] Stale-job tests in `apps/api/plane/tests/unit/vault/test_locks.py` (thresholds from `VAULT_EXPORT_STALE_SECONDS`, heartbeat refresh, reaper idempotence)
- [X] T039 [P] [US1] Audit and webhook tests in `apps/api/plane/tests/contract/app/test_vault_audit_app.py` (SC-010): one audit record per export start, download-link issue and transfer-secret issue; the `vault_export` payload has exactly the key set of contracts/webhook-events.md § 1 and goes only to webhooks with `vault = true`; the serialized payload, the `WebhookLog` row and every audit row are scanned for `http`, `vault/`, `X-Amz-` and `pvts_`; audit-log endpoint is admin-only and workspace-scoped
- [X] T040 [P] [US1] Vitest tests for the export, download-link, transfer-secret and audit-log methods in `packages/services/src/vault/vault.service.test.ts`

### Implementation for User Story 1

- [X] T041 [P] [US1] Implement stale-job detection, heartbeat helper and `fail_if_stale()` in `apps/api/plane/utils/vault/locks.py` (research § 7; uses data-model.md `VaultExportJob.heartbeat_at`, `VaultExportJob.failure_code`)
- [X] T042 [US1] Implement `apps/api/plane/utils/vault/exporter.py` (research § 6): one `REPEATABLE READ` read-only transaction with server-side cursors over the registry's live querysets in data-model § B1 order, exported-id-set closure, liveness re-check before each attachment file is streamed, ZIP writer → chunk encryptor → 16 MiB multipart parts, manifest written last, size check after completion, then one transaction setting data-model.md `VaultExportJob.status` to `completed` and `VaultArchive.state` to `available` with `VaultArchive.ciphertext_sha256`, `VaultArchive.size_bytes`, `VaultArchive.entity_counts`, `VaultArchive.recovery_wrap`, `VaultArchive.recovery_key_id` and `VaultArchive.expires_at` (manual: completion + `VAULT_MANUAL_EXPORT_RETENTION_DAYS`)
- [X] T043 [US1] Implement the export task in `apps/api/plane/bgtasks/vault_export_task.py`: re-check the switch and that the initiator is still an active admin, move the job through data-model.md `VaultExportJob.status` / `VaultExportJob.phase` / `VaultExportJob.progress`, heartbeat at least every 60 s, hard time limit, closed `failure_code` on error with `log_exception`, abort the multipart upload on failure, then enqueue the notification task
- [X] T044 [P] [US1] Implement the "export completed" webhook fan-out in `apps/api/plane/bgtasks/vault_notification_task.py`: build `data` from the explicit field list in contracts/webhook-events.md § 1 and send through the existing `webhook_send_task` to active webhooks with `vault = true`, for `completed` and `failed`
- [X] T045 [P] [US1] Implement `fail_stalled_jobs` and `purge_expired` in `apps/api/plane/bgtasks/vault_maintenance_task.py`: reap stale jobs; delete objects of archives past data-model.md `VaultArchive.expires_at`, clear `VaultArchive.recovery_wrap`, set `VaultArchive.state` to `purged` and `VaultArchive.purged_at`; abort orphaned multipart uploads; for soft-deleted workspaces purge every archive and destroy the workspace key (data-model § A10)
- [X] T046 [P] [US1] Accept the `vault` boolean on webhook create/update in `apps/api/plane/app/serializers/webhook.py` and `apps/api/plane/app/views/webhook/base.py`
- [X] T047 [US1] Add `VaultExportJobSerializer` (exactly the fields of contracts/rest-api.md § 1.6, with `is_downloadable`, `transfer_secret_issued`, `size_bytes`, `entity_counts`, `expires_at` read from the archive) and `VaultAuditLogSerializer` (contracts/rest-api.md § 6) with explicit field lists in `apps/api/plane/app/serializers/vault.py`
- [X] T048 [US1] Implement start, history and status in `apps/api/plane/app/views/vault/export.py` (contracts/rest-api.md § 1.1 – 1.3): insert inside a savepoint, map the integrity error of `vault_one_manual_export_in_flight` to `409 export_in_flight`, reap a stale blocker and retry once, audit `export_started`, enqueue on the `vault` queue after commit
- [X] T049 [US1] Add the download-link endpoint to `apps/api/plane/app/views/vault/export.py` (contracts/rest-api.md § 1.4, research § 8): authorisation on every call, archive must be `available` and unexpired, presigned GET with `VAULT_DOWNLOAD_LINK_TTL_SECONDS`, link never stored or logged, audit `download_link_issued` with the job id only
- [X] T050 [US1] Add the transfer-secret endpoint to `apps/api/plane/app/views/vault/export.py` (contracts/rest-api.md § 1.5): derive on demand, enforce "shown once" atomically through data-model.md `VaultArchive.transfer_secret_issued_at` and `VaultArchive.transfer_secret_issued_by`, audit `transfer_secret_issued`
- [X] T051 [P] [US1] Implement the audit-log list endpoint in `apps/api/plane/app/views/vault/audit.py` (contracts/rest-api.md § 6, cursor paginated, newest first)
- [X] T052 [US1] Add the export and audit routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/app/views/__init__.py`
- [X] T053 [US1] Add the "fail stalled jobs" (every 5 minutes) and "purge expired" (hourly) beat entries of contracts/operator-cli.md § 5 to `apps/api/plane/celery.py`
- [X] T054 [P] [US1] Create `VaultService` with export start/list/status, download-link, transfer-secret and audit-log methods in `packages/services/src/vault/vault.service.ts`, with `packages/services/src/vault/index.ts` exported from `packages/services/src/index.ts`
- [X] T055 [US1] Create the MobX store (export jobs, polling while queued/running, audit entries; download links and transfer secrets are returned to the caller and never kept in the store) in `apps/web/store/vault.store.ts`, register it in `apps/web/store/root.store.ts`, and add the hook `apps/web/hooks/store/use-vault.ts`
- [X] T056 [P] [US1] Add the admin-only "Backups & migration" settings entry (`/settings/vault`) in `packages/constants/src/settings/workspace.ts` and its icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`; the entry is hidden when `is_vault_enabled` is false
- [X] T057 [P] [US1] Add the export, download, transfer-secret, audit, status and failure-code strings to `packages/i18n/src/locales/en/workspace-settings.json` and, using the `translate` skill, to every other locale's `workspace-settings.json` under `packages/i18n/src/locales/`
- [X] T058 [P] [US1] Build the export section (start button, history list and row with status/phase/size/expiry, `export_in_flight` handling) in `apps/web/components/vault/export-list.tsx` and `apps/web/components/vault/export-list-row.tsx`
- [X] T059 [P] [US1] Build the download dialog (requests a fresh link on each open, starts the download, never renders or stores the URL elsewhere) in `apps/web/components/vault/download-dialog.tsx` and the show-once transfer-secret dialog in `apps/web/components/vault/transfer-secret-dialog.tsx`
- [X] T060 [P] [US1] Build the audit table in `apps/web/components/vault/audit-table.tsx`
- [X] T061 [US1] Create the admin-only page and header at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/header.tsx`, mirroring the existing `exports` settings page and composing the export section and audit table
- [X] T062 [P] [US1] Add the `vault` event toggle to the webhook form in `apps/web/components/web-hooks/form/individual-event-options.tsx` and `apps/web/components/web-hooks/form/form.tsx`, and the `vault` field to `packages/types/src/webhook.ts`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP)

---

## Phase 4: User Story 2 - Schedule backups with retention, pushed to a customer-owned destination (Priority: P2)

**Goal**: An admin configures a recurring backup with a retention period and an optional S3-compatible or HTTPS destination; runs are produced on schedule, retained, delivered through the outbound guard, and purged on expiry.

**Independent Test**: quickstart § 3.3 — a short-interval schedule produces a run within five minutes; the archive arrives at a test destination and the run shows `delivered`; every internal-address destination returns the same `400 destination_refused`; secrets are never shown again; a broken destination ends `delivery_status: failed` after three attempts with the platform copy intact; expired backups are purged.

### Tests for User Story 2

- [X] T063 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_vault_schedule_app.py`: GET/PUT/PATCH/DELETE per contracts/rest-api.md § 2, boundary values for data-model.md `VaultBackupSchedule.interval_hours` and `VaultBackupSchedule.retention_days`, `next_run_at` not writable, non-admin refused, `recovery` disclosure block present, audit `schedule_created|updated|deleted`, retention change recomputes existing backups' expiry
- [X] T064 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_vault_destination_app.py`: PUT/DELETE/test per contracts/rest-api.md § 3; every refused address of quickstart § 3.3 step 3 returns `400 destination_refused` with identical text; malformed values for data-model.md `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.bucket`, `VaultBackupDestination.region`, `VaultBackupDestination.key_prefix` and `VaultBackupDestination.auth_header_name` return `destination_invalid`; secrets never echoed (only `has_credentials` and the hint); audit records contain no credential
- [X] T065 [P] [US2] Delivery tests in `apps/api/plane/tests/unit/vault/test_destinations.py`: S3 SigV4 multipart and HTTPS POST both go through `outbound.upload` (no boto3 client is built with an admin endpoint), a 3xx is a failure, a name that re-resolves to an internal address at delivery time is refused, ≤ `VAULT_DELIVERY_MAX_ATTEMPTS` attempts, final failure stores a generic code only, platform archive untouched, destination suspended after 5 consecutive failed runs, credentials decrypt only with the matching destination and workspace ids
- [X] T066 [P] [US2] Scheduling tests in `apps/api/plane/tests/unit/vault/test_schedule_dispatch.py`: due schedules claimed once under concurrency, `next_run_at` advanced past missed slots, run skipped while the previous scheduled run is in flight, manual exports unaffected, paused/removed schedules and soft-deleted workspaces not dispatched, nothing dispatched when the switch is off, scheduled archives expire at completion + retention
- [X] T067 [US2] Add Vitest tests for the schedule and destination methods to `packages/services/src/vault/vault.service.test.ts`

### Implementation for User Story 2

- [X] T068 [US2] Add destination-credential encryption/decryption (master-derived key, associated data = destination id + workspace id) to `apps/api/plane/utils/vault/keys.py`, per data-model.md `VaultBackupDestination.credentials_encrypted` and `VaultBackupDestination.credentials_hint`
- [X] T069 [US2] Add `VaultBackupScheduleSerializer` and `VaultBackupDestinationSerializer` to `apps/api/plane/app/serializers/vault.py`: validation delegates to the canonical definitions of data-model.md `VaultBackupSchedule.interval_hours`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.is_enabled`, `VaultBackupDestination.kind`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.bucket`, `VaultBackupDestination.region`, `VaultBackupDestination.key_prefix` and `VaultBackupDestination.auth_header_name`; `access_key_id`, `secret_access_key` and `auth_token` are write-only; output matches contracts/rest-api.md § 2 – 3 including `has_credentials` and the `recovery` block
- [X] T070 [P] [US2] Implement `apps/api/plane/utils/vault/destinations.py`: S3 delivery signed with `botocore.auth.S3SigV4Auth` on an `AWSRequest`, path-style, multipart, sent only through `outbound.upload`; HTTPS delivery as a streamed POST with the configured auth header; both stream the stored object without buffering it (research § 9, § 16)
- [X] T071 [US2] Implement the delivery task in `apps/api/plane/bgtasks/vault_delivery_task.py`: only for `available` archives of scheduled jobs with an `active` destination; bounded retries with exponential back-off tracked in data-model.md `VaultExportJob.delivery_attempts`; set `VaultExportJob.delivery_status`, `VaultExportJob.delivery_failure_code`, `VaultExportJob.delivered_at`; update `VaultBackupSchedule.consecutive_failures` and suspend via `VaultBackupDestination.status` after 5 failed runs; enqueue admin notification on final failure
- [X] T072 [P] [US2] Implement `dispatch_due_backups` in `apps/api/plane/bgtasks/vault_schedule_task.py` (research § 16): `select_for_update(skip_locked=True)`, create a `scheduled` export job, advance data-model.md `VaultBackupSchedule.next_run_at` and `VaultBackupSchedule.last_run_at`, skip and record when the previous run is in flight, live workspaces only, no-op when the switch is off
- [X] T073 [US2] Extend `apps/api/plane/bgtasks/vault_export_task.py` and `apps/api/plane/utils/vault/exporter.py` for scheduled runs: null initiator allowed, `VaultArchive.expires_at` = completion + the schedule's retention, `VaultExportJob.delivery_status` set to `pending` and the delivery task enqueued when a destination exists, scheduled-export failure notifies admins
- [X] T074 [US2] Add admin emails (delivery failed, destination suspended, scheduled export failed) and the background "test destination" check that writes only data-model.md `VaultBackupDestination.last_checked_at` and `VaultBackupDestination.last_check_code` to `apps/api/plane/bgtasks/vault_notification_task.py`, with templates `apps/api/templates/emails/vault/delivery_failed.html`, `apps/api/templates/emails/vault/destination_suspended.html` and `apps/api/templates/emails/vault/export_failed.html` (contracts/webhook-events.md § 2 – 3)
- [X] T075 [US2] Implement schedule GET/PUT/PATCH/DELETE in `apps/api/plane/app/views/vault/schedule.py` (contracts/rest-api.md § 2): server-set `next_run_at`, soft-delete of schedule and destination on DELETE, recompute `VaultArchive.expires_at` of retained backups when retention changes, audit each change
- [X] T076 [US2] Add destination PUT/DELETE and `POST …/test/` to `apps/api/plane/app/views/vault/schedule.py` (contracts/rest-api.md § 3): `outbound.validate_address` on save for both kinds, one refusal text for every reason, re-saving reactivates a suspended destination, audit `destination_saved|removed`
- [X] T077 [US2] Add the schedule and destination routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/app/views/__init__.py`
- [X] T078 [US2] Add the "dispatch due backups" beat entry (every 5 minutes) to `apps/api/plane/celery.py`
- [X] T079 [P] [US2] Add schedule and destination methods to `packages/services/src/vault/vault.service.ts`
- [X] T080 [US2] Add schedule/destination state and actions to `apps/web/store/vault.store.ts` (secret inputs are passed through and never stored)
- [X] T081 [P] [US2] Add schedule, destination, delivery-status, reason-code and recovery-disclosure strings to `packages/i18n/src/locales/en/workspace-settings.json` and, using the `translate` skill, to every other locale's `workspace-settings.json` under `packages/i18n/src/locales/`
- [X] T082 [P] [US2] Build the schedule form (interval, retention, pause, remove) in `apps/web/components/vault/schedule-form.tsx`
- [X] T083 [P] [US2] Build the destination form (S3 / HTTPS variants, write-only secret inputs, hint display, status, test button and result) in `apps/web/components/vault/destination-form.tsx`
- [X] T084 [P] [US2] Build the recovery-capability disclosure (FR-056; states whether recovery is enabled on this instance) in `apps/web/components/vault/recovery-disclosure.tsx`
- [X] T085 [US2] Compose the schedule section, disclosure and scheduled-run history (delivery status column) into `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `apps/web/components/vault/export-list-row.tsx`

**Checkpoint**: User Stories 1 and 2 both work

---

## Phase 5: User Story 3 - Clone a workspace into a fresh workspace (Priority: P3)

**Goal**: An admin clones an archive of a workspace they administer into a brand-new workspace: same content under new identifiers, caller as admin, source untouched, nothing left behind on failure.

**Independent Test**: quickstart § 3.4 — clone the US1 export into `acme-copy`; counts match, every id differs, attachments open, `acme` unchanged; an existing slug returns `409 workspace_exists`; workspace creation disabled returns `403`; another workspace's admin gets `404` by job id and `rejected / not_entitled` by upload; an altered archive is rejected before any write.

**Scope guard for this phase**: until US4 lands, the pipeline fails closed on what it does not yet support — a manifest with non-empty `transforms` or `helpers` is rejected `transform_invalid`, and an archive whose id is not a `VaultArchive` on this instance is rejected `not_entitled`.

### Tests for User Story 3

- [X] T086 [P] [US3] Hostile-archive catalogue in `apps/api/plane/tests/unit/vault/test_hostile_archives.py` (SC-006, structure and integrity): flipped bytes, truncation, data after the final chunk, edited header, traversal/absolute/backslash names, duplicate names, link/device/FIFO mode bits, encrypted entries, unknown compression, ratio > 100:1, forged size fields, oversized manifest/line/file/total, too many entries, attachment index without entry and entry without index, hash/size mismatch, attachment label that looks like a storage key, unknown field, wrong type, over-long value. Each ends `rejected` with zero rows written, zero objects uploaded and no workspace created
- [X] T087 [P] [US3] Id-map tests in `apps/api/plane/tests/unit/vault/test_idmap.py`: clone assigns a new UUID to every record, references resolve only inside the archive, a reference to an id that exists in another workspace is nulled or drops the row and is never linked, `workspace` is always the target
- [X] T088 [P] [US3] Member and role tests in `apps/api/plane/tests/unit/vault/test_members.py`: verified email → direct member; unverified email, inactive user, bot → invitation; global-issuer SSO subject match vs self-hosted provider fallback; role = min(archived, importer); no user flags written; seat allowance cap with reported shortfall; unresolved people nulled or dropped and counted; custom role → `custom_roles_unsupported`; unknown or broader-than-workspace permission → `role_permission_invalid`
- [X] T089 [P] [US3] Attachment tests in `apps/api/plane/tests/unit/vault/test_import_attachments.py`: only bytes from the archive are uploaded, keys are generated under the target workspace, the storage client receives no copy/get/delete for any archive-derived key, uploaded keys are deleted on failure
- [X] T090 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_vault_import_app.py`: uploads (admin and clone variants, size cap → `413`, 3 per hour per user, no storage key accepted or returned), clone start (`acknowledgement_required`, `workspace_creation_disabled`, `workspace_exists` with the existing workspace untouched, source export of a workspace the caller does not administer → 404), clone status visible to the initiator only, audit `import_started` / `import_completed` / `import_rejected`
- [X] T091 [P] [US3] Round-trip tests in `apps/api/plane/tests/contract/app/test_vault_roundtrip_app.py` (SC-003, clone): export the seeded workspace, clone it, compare every entity type by content and structure with all ids different, attachments readable, source unchanged, caller is admin and owner; a clone forced to fail mid-write leaves no workspace and no files
- [X] T092 [US3] Extend `apps/api/plane/tests/unit/vault/test_soft_delete_exclusion.py` with the import half of SC-007: a hand-built archive row with a non-null `deleted_at` is skipped together with its dependants and counted in `deleted_records_skipped`
- [X] T093 [US3] Add Vitest tests for the upload and clone methods to `packages/services/src/vault/vault.service.test.ts`

### Implementation for User Story 3

- [X] T094 [US3] Add the bounded, extraction-free **reader** to `apps/api/plane/utils/vault/container.py` (research § 10, contracts/archive-format.md § 5): closed name grammar, every rejection listed there, limits enforced by counting produced bytes, line-by-line JSONL iteration with per-file hash/size/count verification
- [X] T095 [US3] Add archive opening to `apps/api/plane/utils/vault/keys.py` and `apps/api/plane/utils/vault/crypto.py`: server-side key selection per research § 15 (archive id known on this instance → caller must be an active admin of the workspace recorded on `VaultArchive.workspace`, archive must be `available`, ciphertext SHA-256 must equal `VaultArchive.ciphertext_sha256`; otherwise `not_entitled` in this phase), then authenticate the whole stream into a temp file in a per-job `0700` directory before any parsing; the recovery wrap is never consulted
- [X] T096 [P] [US3] Implement the in-archive id map for clone mode in `apps/api/plane/utils/vault/importer/idmap.py` (research § 12): new UUID per record, resolution only through the map, null-or-drop for out-of-archive references with counts, no database lookups by archive id
- [X] T097 [P] [US3] Implement the `RoleBackend` interface, the built-in backend (three fixed roles mapped 1:1) and the workspace-scoped permission registry in `apps/api/plane/utils/vault/importer/roles.py` (research § 14, data-model § B3)
- [X] T098 [P] [US3] Implement member reconstruction in `apps/api/plane/utils/vault/importer/members.py` (research § 14, data-model § B3): verified-identity matching, role ceiling, creation of `WorkspaceMember` / `WorkspaceMemberInvite` / `ProjectMember` rows only, `get_seat_allowance(workspace)` hook, `person_ref` resolution for authors and assignees, summary counters
- [X] T099 [P] [US3] Implement attachment restore in `apps/api/plane/utils/vault/importer/attachments.py` (research § 13, contracts/archive-format.md § 7): labels matched to in-archive entries only, `PutObject` to importer-generated keys under the target workspace, new `FileAsset` rows, tracked list of uploaded keys for clean-up
- [X] T100 [US3] Implement the import pipeline in `apps/api/plane/utils/vault/importer/pipeline.py` (plan "Flows", research § 4, § 12): open and authenticate → container checks → manifest validation → row validation against data-model § B5 with HTML sanitising and embedded asset remapping → skip deleted rows and dependants → roles and members checks → attachment upload → one `transaction.atomic()` creating the workspace (caller as admin and owner) and `bulk_create`-ing every entity (never `save()` with a preset key, never `update_conflicts`/`ignore_conflicts`) → post-commit invitations and description regeneration; on any failure roll back, delete uploaded keys, remove the temp directory, and return `rejected` or `failed` with a closed `failure_code`
- [X] T101 [US3] Implement the import task in `apps/api/plane/bgtasks/vault_import_task.py`: re-check the switch, clone rights (workspace creation allowed, slug still unused) and source entitlement when the task starts; drive data-model.md `VaultImportJob.status`, `VaultImportJob.failure_code`, `VaultImportJob.summary`, `VaultImportJob.conflicts`, `VaultImportJob.target_workspace` and `VaultImportJob.heartbeat_at`; mark a consumed upload via `VaultUpload.status`; audit `import_completed` or `import_rejected`
- [X] T102 [US3] Add `VaultUploadSerializer`, `VaultImportJobSerializer` (contracts/rest-api.md § 5.3) and the clone request serializer to `apps/api/plane/app/serializers/vault.py`: `source` kinds `export` and `upload` only in this phase, slug validated per data-model.md `VaultImportJob.target_slug`, acknowledgement required per `VaultImportJob.acknowledged_deleted_data_warning`, no field accepts a storage key or path
- [X] T103 [P] [US3] Implement staged uploads in `apps/api/plane/app/views/vault/upload.py` (contracts/rest-api.md § 4): workspace and clone variants, server-chosen key, presigned POST capped by `VAULT_MAX_ARCHIVE_BYTES`, 24-hour expiry per data-model.md `VaultUpload.expires_at`, per-user rate limit on the clone variant
- [X] T104 [US3] Implement clone start and clone status in `apps/api/plane/app/views/vault/importer.py` (contracts/rest-api.md § 5.2 – 5.3): workspace-creation permission as the instance defines it, `409 workspace_exists`, source export resolved by `workspace_slug` + `job_id` with admin check (else 404), upload resolved by id and owner, status limited to `initiated_by`, audit `import_started`
- [X] T105 [US3] Add the upload and clone routes (including `/api/vault/uploads/` and `/api/vault/clones/`) to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/app/views/__init__.py`
- [X] T106 [US3] Extend `purge_expired` in `apps/api/plane/bgtasks/vault_maintenance_task.py` to sweep staged uploads past data-model.md `VaultUpload.expires_at` (delete the object, set `VaultUpload.status` to `expired`) and to fail stale import jobs
- [X] T107 [P] [US3] Add upload (presigned POST with progress) and clone start/status methods to `packages/services/src/vault/vault.service.ts`
- [X] T108 [US3] Add upload and clone-job state, polling and summary to `apps/web/store/vault.store.ts`
- [X] T109 [P] [US3] Add clone wizard, restore-warning, import status, summary and import failure-code strings to `packages/i18n/src/locales/en/workspace-settings.json` and, using the `translate` skill, to every other locale's `workspace-settings.json` under `packages/i18n/src/locales/`
- [X] T110 [P] [US3] Build the restore warning with explicit acknowledgement (a backup taken before a deletion re-creates that data) in `apps/web/components/vault/restore-warning.tsx`
- [X] T111 [US3] Build the clone wizard (pick an export or upload a file, new workspace name and slug, acknowledgement, progress, summary of records/members/invitations/roles) in `apps/web/components/vault/import-wizard.tsx` and `apps/web/components/vault/import-job-status.tsx`
- [X] T112 [US3] Add the clone section to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`

**Checkpoint**: User Stories 1 – 3 work; export → clone round-trip is green

---

## Phase 6: User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P4)

**Goal**: An admin imports an archive into an existing workspace they administer with identifiers preserved — from an upload or an HTTPS URL, opened with a transfer secret when it comes from another instance, with declarative transforms applied — and the operator recovery procedure exists.

**Independent Test**: quickstart § 3.5 — export on instance A, reveal the transfer secret once, migrate on instance B into an empty workspace: ids equal the source, verified users are members and others invited, nobody above the importer's role; a second run is `rejected / id_conflict` with nothing changed; wrong secret is `transfer_secret_invalid`; internal, redirecting and non-HTTPS URLs are refused and the sixth URL restore in an hour is `429`; every hostile archive is rejected without side effects.

### Tests for User Story 4

- [X] T113 [P] [US4] Transform tests in `apps/api/plane/tests/unit/vault/test_transforms.py`: each of the six operations on valid input, the full rejection catalogue of contracts/transform-directives.md § 6, every protected field of data-model § B4 refused as a target, limits of § 5 (`transform_invalid` at validation, `transform_budget_exceeded` at application), substituted values never re-scanned, transformed record re-validated, no `eval`/`ast`/`compile`/`str.format` imported by the transforms package
- [X] T114 [P] [US4] Collision tests in `apps/api/plane/tests/unit/vault/test_collisions.py`: an archive id that exists in the target, in another workspace, or soft-deleted anywhere rejects with `id_conflict`; natural-key collisions in the target reject; the conflict report is capped per data-model.md `VaultImportJob.conflicts`; no existing row is updated, deleted or re-parented
- [X] T115 [P] [US4] Rate-limit tests in `apps/api/plane/tests/unit/vault/test_ratelimit.py`: atomic counter allows exactly 5 per workspace per hour under concurrent calls, separate workspaces independent, `Retry-After` value correct
- [X] T116 [P] [US4] Operator command tests in `apps/api/plane/tests/unit/vault/test_recovery_commands.py`: key generation writes the private key with mode `0600` and stores nothing; recovery writes the audit record before decrypting and aborts if it cannot, exit codes 2/3/4; rotation re-seals every `available` archive without touching stored objects, is idempotent, and audits per workspace; no application module can import a recovery private key
- [X] T117 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_vault_migrate_app.py`: migrate start per contracts/rest-api.md § 5.1 (non-admin of the target refused whatever their role elsewhere; admin demoted between request and task start → `target_not_admin`; `source.kind=export` for a workspace the caller does not administer → 404; `url` source refused with `destination_refused` for internal, redirecting and `http://` URLs; sixth URL request → `429 restore_rate_limited`); correct, wrong and missing transfer secret; transfer secret absent from the job row, logs and audit; status visible to target admins only
- [X] T118 [US4] Extend `apps/api/plane/tests/unit/vault/test_hostile_archives.py` with the migrate-only cases of SC-006: identifier collisions, over-privileged members and roles, existing target members never lowered or removed, manifest with abusive transforms or helpers, schema newer than supported, unknown entity type
- [X] T119 [US4] Extend `apps/api/plane/tests/contract/app/test_vault_roundtrip_app.py` with export → migrate into an empty workspace (ids preserved, members and built-in roles match, deleted records absent) and a failing migrate that leaves the target exactly as it was
- [X] T120 [US4] Add Vitest tests for the migrate methods to `packages/services/src/vault/vault.service.test.ts`

### Implementation for User Story 4

- [X] T121 [P] [US4] Implement the hand-written tokenizer and recursive-descent parser for `order` in `apps/api/plane/utils/vault/transforms/expr.py` (grammar and limits in contracts/transform-directives.md § 3 "order")
- [X] T122 [P] [US4] Implement the hand-written `{name}` scanner for `format` in `apps/api/plane/utils/vault/transforms/template.py` (contracts/transform-directives.md § 3 "format"; no `str.format`, `%` or `Template`)
- [X] T123 [US4] Implement directive and helper validation in `apps/api/plane/utils/vault/transforms/schema.py` (contracts/transform-directives.md § 2 – 5): closed key sets and types per operation, known entity, targets on the registry's transformable allow-list only (data-model § B4), field-name pattern, count and size limits
- [X] T124 [US4] Implement built-in helpers (`slugify`, `now`, `uuid`) and custom-helper checks (no built-in name, unique names, acyclic call graph, depth ≤ 3, step/param/size limits, allowed step operations) in `apps/api/plane/utils/vault/transforms/helpers.py` (contracts/transform-directives.md § 3 "call", § 4)
- [X] T125 [US4] Implement directive application with the operation budget, wall-clock deadline and output caps in `apps/api/plane/utils/vault/transforms/engine.py` (contracts/transform-directives.md § 1, § 5); `lookup` walks dicts of the current record only
- [X] T126 [US4] Wire transforms into `apps/api/plane/utils/vault/importer/pipeline.py`, replacing the US3 fail-closed guard: validate all helpers and directives before anything else is processed, apply per record before schema validation, re-validate the result (data-model § B5), map failures to `transform_invalid` / `transform_budget_exceeded`
- [X] T127 [US4] Add migrate mode to `apps/api/plane/utils/vault/importer/idmap.py` and the collision pre-flight to `apps/api/plane/utils/vault/importer/pipeline.py` (research § 12): identifiers preserved, id checks against `all_objects` instance-wide, natural-key checks inside the target, bounded report written to data-model.md `VaultImportJob.conflicts`, rejection with `id_conflict` before any write
- [X] T128 [US4] Add migrate rules to `apps/api/plane/utils/vault/importer/members.py`: existing members of the target are left exactly as they are and counted as `members_already_present`; ceiling is the importer's role in the target (FR-038, FR-039)
- [X] T129 [US4] Add transfer-secret opening to `apps/api/plane/utils/vault/keys.py`, replacing the US3 guard (research § 15): archive id unknown on this instance → transfer slot required, wrong or missing secret → `transfer_secret_invalid`; hand the secret to the task wrapped under the master key with the job id as associated data in Redis with a short TTL, never on the job row (data-model § A6)
- [X] T130 [P] [US4] Implement the atomic per-workspace Redis counter for `VAULT_RESTORE_URL_RATE` in `apps/api/plane/utils/vault/ratelimit.py` (research § 21)
- [X] T131 [US4] Extend `apps/api/plane/bgtasks/vault_import_task.py` for migrate: re-check that the initiator is still an active admin of the target when the task starts (`target_not_admin`), `fetching` phase that downloads a `url` source through `outbound.fetch_to_file` into a staged `VaultUpload` within `VAULT_MAX_ARCHIVE_BYTES` and the fetch deadline (`fetch_refused` / `fetch_failed`), store only the hostname per data-model.md `VaultImportJob.source_host`
- [X] T132 [US4] Add the migrate request serializer to `apps/api/plane/app/serializers/vault.py`: `source` kinds `export`, `upload` and `url`, optional `transfer_secret` (write-only, never echoed), acknowledgement required
- [X] T133 [US4] Implement migrate start, list and status in `apps/api/plane/app/views/vault/importer.py` (contracts/rest-api.md § 5.1, § 5.3): target-admin check through `VaultBaseAPIView`, source entitlement, `outbound.validate_address` and the rate limit for `url` sources (`429` with `Retry-After`), audit `import_started` with the source host only
- [X] T134 [US4] Add the migrate routes to `apps/api/plane/app/urls/vault.py` and export the views from `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/app/views/__init__.py`
- [X] T135 [P] [US4] Implement `apps/api/plane/db/management/commands/vault_generate_recovery_key.py` (contracts/operator-cli.md § 2)
- [X] T136 [P] [US4] Implement `apps/api/plane/db/management/commands/vault_recover_archive.py` (contracts/operator-cli.md § 3): audit `recovery_key_used` with data-model.md `VaultAuditLog.actor_label` before decrypting, private key read only from `--private-key-file`, output mode `0600`, exit codes as specified
- [X] T137 [P] [US4] Implement `apps/api/plane/db/management/commands/vault_rotate_recovery_key.py` (contracts/operator-cli.md § 4): re-seal via the owning workspace's key, update data-model.md `VaultArchive.recovery_wrap` and `VaultArchive.recovery_key_id`, audit `recovery_key_rotated` per workspace, idempotent
- [X] T138 [P] [US4] Add migrate start/list/status methods to `packages/services/src/vault/vault.service.ts`
- [X] T139 [US4] Add migrate-job state, polling and conflict report to `apps/web/store/vault.store.ts`
- [X] T140 [P] [US4] Add migrate, URL-restore, transfer-secret-entry, conflict and remaining failure-code strings to `packages/i18n/src/locales/en/workspace-settings.json` and, using the `translate` skill, to every other locale's `workspace-settings.json` under `packages/i18n/src/locales/`
- [X] T141 [US4] Add migrate mode to `apps/web/components/vault/import-wizard.tsx` and `apps/web/components/vault/import-job-status.tsx`: source from export, upload or HTTPS URL, transfer-secret input (not persisted), acknowledgement, conflict list, members/invitations/roles summary, rate-limit message
- [X] T142 [US4] Add the migrate section and migrate-job history to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`

**Checkpoint**: All four user stories are functional

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature guarantees, operator documentation and final validation

- [X] T143 [P] Feature-switch contract tests in `apps/api/plane/tests/contract/app/test_vault_feature_switch_app.py` (FR-057): with `ENABLE_VAULT` off every route in `apps/api/plane/app/urls/vault.py` returns 404, queued tasks exit without work, the dispatcher creates no job, `is_vault_enabled` is false
- [X] T144 Extend `apps/api/plane/tests/contract/app/test_vault_audit_app.py` to cover every action of data-model.md `VaultAuditLog.action` (schedule, destination, import, recovery) and to scan all audit rows, webhook logs, email bodies and captured log output from a full export → deliver → clone → migrate run for links, credentials, storage keys and transfer secrets (SC-010)
- [X] T145 [P] Document the `VAULT_*` variables, the mandatory master key, the off-instance recovery key procedure and the `vault` queue for each deployment flavour in `deployments/aio/`, `deployments/cli/`, `deployments/kubernetes/` and `deployments/swarm/` (edit the existing env/values/compose files there; plan "Known gaps" 2 – 3)
- [X] T146 [P] Add a seeded large-workspace option (100 000 work items) to the test helpers in `apps/api/plane/tests/factories.py` and run the SC-001 check of quickstart § 4 (export under 20 minutes, flat worker memory)
- [X] T147 Run `uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run` in `apps/api/` and the full backend suite via `docker-compose-test.yml`; fix findings
- [X] T148 Run `pnpm check`, `pnpm --filter=@plane/services test` and `pnpm --filter=@plane/i18n sync:check` from the repository root and confirm every new `.py`/`.ts`/`.tsx` file carries the `COPYRIGHT.txt` header; fix findings
- [X] T149 Walk through every manual scenario in `specs/001-workspace-vault/quickstart.md` § 3.1 – 3.6 and record any deviation as a fix before the story's PR against `preview`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (a backup is a scheduled export; reuses the export task, purge task, serializers file and settings page)
- **US3 (Phase 5)**: depends on US1 (needs archives and the exporter for round-trip tests); independent of US2
- **US4 (Phase 6)**: depends on US3 (extends the import pipeline, id map, members, import task and wizard); uses the outbound guard from Foundational; independent of US2
- **Polish (Phase 7)**: depends on the stories being delivered (T143 can start after US1 and grow)

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (MVP) ─┬─▶ US2
                                    └─▶ US3 ─▶ US4
```

These match the delivery slices in plan.md; each slice is one PR against `preview` behind `ENABLE_VAULT`.

### Within Phase 2

- T007 → T008 → T009 → T011 → T012 (one file, then the migration); T010 before T012
- T006 before T013-dependent work that reads limits (T014, T020); T013 → T014; T019 → T020; T002 → T022 → T023 → T024
- T029 – T033 after the module each one tests

### Within Each User Story

- Tests first; they should fail before implementation
- Engine (`utils/vault`) → task (`bgtasks`) → serializers → views → urls → service → store → components → page
- Tasks that edit the same file are sequential even across stories: `serializers/vault.py`, `urls/vault.py`, `celery.py`, `vault.service.ts`, `vault.store.ts`, the locale files, `page.tsx`, `keys.py`, `pipeline.py`, `vault_export_task.py`, `vault_maintenance_task.py`

### Parallel Opportunities

- Phase 1: T002 – T005 together
- Phase 2: T010, T013, T015, T016, T018, T019, T021 together once T006 is done; T025 – T028 together; T029 – T033 together
- US1: all tests T034 – T040 together; T041, T044, T045, T046 alongside T042; frontend T054, T056, T057 alongside the backend; T058 – T060 together
- US2 and US3 can be staffed in parallel after US1, coordinating on the shared files listed above
- US4: T121, T122, T130, T135 – T137 together; transforms work (T121 – T125) in parallel with migrate/id-map work (T127 – T129)

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract tests in apps/api/plane/tests/contract/app/test_vault_export_access_app.py"
Task: "Concurrency tests in apps/api/plane/tests/contract/app/test_vault_export_concurrency_app.py"
Task: "Registry-driven test in apps/api/plane/tests/unit/vault/test_soft_delete_exclusion.py"
Task: "Exporter tests in apps/api/plane/tests/unit/vault/test_exporter.py"
Task: "Stale-job tests in apps/api/plane/tests/unit/vault/test_locks.py"
Task: "Audit and webhook tests in apps/api/plane/tests/contract/app/test_vault_audit_app.py"
Task: "Vitest tests in packages/services/src/vault/vault.service.test.ts"

# Launch independent backend modules together:
Task: "Stale-job detection in apps/api/plane/utils/vault/locks.py"
Task: "Webhook fan-out in apps/api/plane/bgtasks/vault_notification_task.py"
Task: "Stalled-job reaper and purge in apps/api/plane/bgtasks/vault_maintenance_task.py"
Task: "Accept the vault flag in apps/api/plane/app/serializers/webhook.py"

# Launch independent frontend pieces together:
Task: "VaultService in packages/services/src/vault/vault.service.ts"
Task: "Settings entry in packages/constants/src/settings/workspace.ts"
Task: "Export section in apps/web/components/vault/export-list.tsx"
Task: "Dialogs in apps/web/components/vault/download-dialog.tsx"
```

## Parallel Example: User Story 4

```bash
Task: "order parser in apps/api/plane/utils/vault/transforms/expr.py"
Task: "format scanner in apps/api/plane/utils/vault/transforms/template.py"
Task: "Rate limiter in apps/api/plane/utils/vault/ratelimit.py"
Task: "vault_generate_recovery_key / vault_recover_archive / vault_rotate_recovery_key commands"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational (blocks everything)
3. Phase 3: User Story 1
4. **Stop and validate**: quickstart § 3.1 – 3.2, SC-004, SC-007 (export half), SC-009
5. Ship behind `ENABLE_VAULT` to design partners

### Incremental Delivery

1. Setup + Foundational → PR 1 (no user-visible surface)
2. US1 → PR 2 → validate → MVP
3. US2 → PR 3 → validate quickstart § 3.3, SC-005, SC-008
4. US3 → PR 4 → validate quickstart § 3.4, SC-003 (clone), SC-006 (structure)
5. US4 → PR 5 → validate quickstart § 3.5, SC-003 (migrate), SC-006 (complete)
6. Polish → final checks, quickstart § 3.6 and § 4

### Parallel Team Strategy

1. Whole team on Setup + Foundational
2. After US1: one stream on US2 (scheduling, destinations), one on US3 (import pipeline); within US4, transforms and migrate/cross-instance can be split
3. Backend and frontend tasks of a story can proceed side by side once the types (T027) and the contract are fixed

---

## Notes

- [P] = different files and no dependency on an unfinished task
- Commit after each task or logical group; each story's PR targets `preview`
- Stop at any checkpoint to validate the story on its own

### Decisions made while generating these tasks (nobody was available to confirm)

1. **Tests are included** although the spec does not request TDD, because `AGENTS.md`, plan.md and quickstart.md § 2 require the named suites.
2. **All eight models and the single migration are Foundational**, as data-model.md specifies one migration (`0126_vault.py`), rather than being split per story.
3. **The outbound guard is Foundational** (plan slice 1) because both US2 and US4 depend on it and neither depends on the other.
4. **The transfer-secret endpoint and the audit-log endpoint are in US1** (plan slice 2); **the three operator commands are in US4** (plan slice 5) even though they are not migrate-specific. Quickstart § 3.2 uses `vault_recover_archive`, so that manual check is only possible once T136 is done; the automated SC-007 test (T036) does not need it.
5. **US3 fails closed on US4 capabilities** (non-empty transforms, archives from other instances) so that the clone slice can ship without a partially built interpreter or transfer path.
6. **Member reconstruction is built in US3** because a clone already has to add or invite archived members; the migrate-only rules (existing members untouched) are added in US4.
7. **Custom roles**: tasks implement plan.md "Known gaps" item 1 as written — validate, map built-in roles, reject custom roles with `custom_roles_unsupported`. FR-040's "recreate" clause and US4 scenario 5 stay unmet for custom roles until a Grants model exists; this needs the PRD owner's confirmation.
8. **Component file names under `apps/web/components/vault/`** are chosen here (plan.md lists the components, not the files).
9. **`.specify/memory/constitution.md` is the unfilled template**, so it adds no constraints; `AGENTS.md` rules are applied instead, as in plan.md.

### Decisions made while implementing these tasks (nobody was available to confirm)

1. **Skipped scheduled slots**: a scheduled slot skipped because the previous scheduled run was still in flight is recorded as a `failed` export job with `failure_code = "skipped"` (not in the contract's list) so that the history shows it; no failure email is sent for it.
2. **Extra machine codes** beyond the contract lists: `vault_unavailable` (503, master key missing or storage cannot presign), `upload_rate_limited` (429, clone uploads), `invalid_request` (400, malformed bodies), and import `failure_code = "stalled"` (job reaped by the maintenance task).
3. **Unauthenticated callers get 401** from every Vault route (the contract's common rules); the feature switch is evaluated first, so with the switch off they get 404 like everyone else.
4. **Clone accepts `export` and `upload` sources only** (no `url`): the restore-URL rate limit is per workspace and a clone has no workspace yet.
5. **Audit trail of a clone**: `VaultAuditLog.workspace` is mandatory, so `import_started` / `import_rejected` of a clone are written to the *source* workspace when the source is an export, and `import_completed` to the new workspace. A clone from an upload that is rejected leaves no audit row (it has no workspace); the job row itself is the record.
6. **Import writes with `bulk_create` only** and restores `created_at` / `updated_at` with one `UPDATE … FROM unnest(…)` per batch; `description_json` / `description_binary` are not regenerated on the server (the editor rebuilds them from `description_html` on first open), `description_stripped` / `comment_stripped` are.
7. **Authors that cannot be resolved** (`created_by`, `updated_by`, optional people) are left empty rather than attributed to the importer; ownership fields (`owned_by`) fall back to the importer.
8. **Workspace-level labels**: the existing constraint `unique_name_when_project_null_and_not_deleted` is instance-wide, so an archive whose workspace-level label name already exists anywhere on the instance is rejected with `id_conflict` / `natural_key` before any write (clone and migrate).
9. **Read replica not used** for the snapshot (research § 6 allows it): the snapshot runs in one `REPEATABLE READ, READ ONLY` transaction on the primary.
10. **The purge task exits while the switch is off**, like every other Vault task (FR-057); archives past their expiry are purged at the first run after it is turned on again.
11. **Destination address shape**: a well-formed URL that is not HTTPS or carries credentials answers `destination_refused` (as the contract says) rather than `destination_invalid`; single-label hostnames are passed to the outbound policy instead of being rejected as malformed.
12. **T146 / SC-001** was measured with the bulk option of `seed_vault_workspace(issues=100_000)` against local PostgreSQL: export in about 20 s with no growth in worker memory. A clone of the same archive took about 3 minutes; its memory grows by roughly 10 KB per sanitised rich-text field because `nh3==0.2.18` leaks on every `nh3.clean(..., tags=…, attributes=…)` call (reproduced outside Vault; fixed upstream by 0.2.22). The dependency was **not** bumped here because it changes sanitising for the whole product; the importer only memoises short repeated values.
13. **T147**: `ruff check .` and `makemigrations --check --dry-run` are clean; the backend suite was run with pytest against local PostgreSQL / Valkey / RabbitMQ containers equivalent to `docker-compose-test.yml`, not through the compose file itself. The real `VaultStorage` wrapper (multipart, ranged presigned download, capped presigned POST, streamed put, delete) was exercised once by hand against the repository's object-storage image; the automated tests use an in-memory fake.
14. **T149**: the quickstart scenarios § 3.1 – 3.6 were walked through as automated API-level tests (each step has a named test in `plane/tests/contract/app/test_vault_*` or `plane/tests/unit/vault/`), plus the manual storage check of item 13. **Not exercised by hand**: the settings page in a browser, an interrupted-and-resumed `curl -C -` download of a real archive, a delivery to a real second bucket, and a migrate between two separately running instances (simulated by deleting the source workspace and its archive record before importing with the transfer secret).

