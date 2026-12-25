# Tasks: Workspace Vault — Export, Backup & Migration

**Input**: Design documents from `/specs/001-workspace-vault-export/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md names the test files and their markers (`unit`, `contract`). They are not written test-first unless a reviewer asks for TDD.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and delivered independently.

**Paths**: All paths are relative to the repository root. Backend code lives in `apps/api` (Django 5.2, DRF, Celery).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US5). Setup, Foundational and Polish tasks have no story label.
- Field citations use the form `data-model.md` `Entity.field`. Contract and research references use the file names in `specs/001-workspace-vault-export/`.

## Decisions Recorded (no stakeholder available)

- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template and sets no principles. The repository rules in `AGENTS.md` are used as the gate instead (see plan.md Constitution Check).
- **Tests**: Included because `AGENTS.md` requires them and plan.md lists them. They are not run test-first.
- **Import pipeline ownership**: The single import pipeline (research R-08) is built in US3 (clone) because US3 is the first story that needs it. US4 and US5 extend the same module and do not duplicate it.
- **Custom roles (FR-033)**: Blocked on the sibling Grants model (research R-10). Imported custom roles are reported as `skipped: grants_model_unavailable`. FR-033 is not claimed complete by any task below.
- **Export reaper (T030)**: Added from quickstart.md §3 step 5 so that an interrupted export is marked failed and its multipart upload is aborted. plan.md does not name this task.
- **Restore key transport (T075)**: The cross-instance key passes through a short-lived Redis entry (research R-04). Research flags this for reviewer confirmation. It is implemented as specified and the choice is listed in Polish review.
- **Paths**: The Celery queue name is `vault`. Migration number is `0126`, the next after the current latest `0125_reset_project_deploy_board_identity.py`.
- **Worker queue**: `bin/docker-entrypoint-worker.sh` consumes `-Q celery,vault`, so routed Vault tasks run. Concurrency 1 on the `vault` queue is not enforced by the default worker; a dedicated `-Q vault -c 1` worker is the way to cap it. The one-manual-export-per-workspace rule is enforced by the database index (FR-004).
- **Log scrubbing (SC-009)**: Vault failures are logged through `utils/vault/diagnostics.py`, which removes URLs, path query strings and signed-parameter values from messages and tracebacks. Transport errors quote presigned links, so raw `log_exception` is not used in Vault code.
- **Full suite (T081)**: one run of the full backend suite gave 1973 passed and 1 failure (`test_api_permission_parity.py::TestCycleDeleteAndOwner::test_update_without_owner_keeps_owner`, a Celery broker connection refusal). The file passes 13/13 when run alone. The failure is not in Vault code.
- **Manual scale check (T083)**: not performed. It needs a seeded 100,000-issue workspace and a timed export, which this environment does not provide. It stays open for the reviewer.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependency declaration, settings and package skeleton

- [X] T001 Declare `jsonschema==4.26.0` as a direct backend dependency by running `uv add jsonschema==4.26.0` in `apps/api`, then commit the updated `apps/api/pyproject.toml` and `apps/api/uv.lock` (research R-09, plan.md Technical Context)
- [X] T002 [P] Create the Vault domain package skeleton `apps/api/plane/utils/vault/__init__.py` and the `apps/api/plane/utils/vault/schemas/` directory, with the COPYRIGHT header required for new `.py` files (`COPYRIGHT_CHECK.md`) (plan.md Project Structure)
- [X] T003 [P] Add `VAULT_*` settings defaults to `apps/api/plane/settings/common.py`: `VAULT_RETENTION_DAYS_MIN=1`, `VAULT_RETENTION_DAYS_MAX=365`, `VAULT_RESTORE_MAX_BYTES` defaulting to `FILE_SIZE_LIMIT`, `VAULT_CHUNK_BYTES=8388608`, and `VAULT_PRIVATE_DESTINATION_ALLOWLIST` read from the environment only (quickstart.md "Instance settings used by Vault", plan.md Project Structure)
- [X] T004 [P] Document the Vault instance variables `VAULT_ENABLED` (default `0`), `VAULT_KEK`, `VAULT_RECOVERY_KEK`, `VAULT_PRIVATE_DESTINATION_ALLOWLIST`, `VAULT_RETENTION_DAYS_MIN` and `VAULT_RETENTION_DAYS_MAX` in `apps/api/.env.example` (the file `setup.sh` copies to `apps/api/.env`; quickstart.md §0)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, migration, crypto, audit, SSRF guard, flag gate and routing. These block every user story.

**CRITICAL**: No user story work can begin until this phase is complete.

### Data models (single file, so these run in sequence)

- [X] T005 Create `VaultDataKey` in `apps/api/plane/db/models/vault.py` (the model is defined there and nowhere else). Map `data-model.md` `VaultDataKey.workspace` (FK `db.Workspace`, CASCADE, unique), `VaultDataKey.key_version` (int, ≥ 1), `VaultDataKey.wrapped_dek` and `VaultDataKey.recovery_wrapped_dek` (bytes, not null), `VaultDataKey.created_at`. Plain DEKs are never stored (FR-006, FR-007)
- [X] T006 Add `VaultExportJob` and `VaultArchive` to `apps/api/plane/db/models/vault.py`. For `VaultExportJob`, map `data-model.md` `VaultExportJob.workspace` (CASCADE, indexed), `VaultExportJob.trigger` (`manual` | `scheduled`), `VaultExportJob.requested_by` (SET_NULL), `VaultExportJob.backup_run` (SET_NULL, string reference to `VaultBackupRun`), `VaultExportJob.status` (`queued` | `running` | `completed` | `failed`), `VaultExportJob.started_at`, `VaultExportJob.snapshot_at`, `VaultExportJob.finished_at`, `VaultExportJob.failure_reason` (blank allowed), `VaultExportJob.archive` (OneToOne, SET_NULL). Add the partial unique constraint `vault_one_manual_export_in_progress` and the `(workspace, -created_at)` index (data-model.md VaultExportJob Constraints; FR-004). For `VaultArchive`, map `data-model.md` `VaultArchive.workspace`, `VaultArchive.source_instance` (char 255), `VaultArchive.schema_version` (char 16), `VaultArchive.storage_key` (text, never serialized), `VaultArchive.size_bytes` (bigint ≥ 0), `VaultArchive.checksum_sha256` (char 64, hex), `VaultArchive.data_key` (FK `VaultDataKey`, PROTECT), `VaultArchive.created_at`, `VaultArchive.retention_expires_at` (indexed), `VaultArchive.deleted_at`
- [X] T007 Add `VaultBackupDestination`, `VaultBackupSchedule` and `VaultBackupRun` to `apps/api/plane/db/models/vault.py`. For destinations, map `data-model.md` `VaultBackupDestination.workspace` (CASCADE), `VaultBackupDestination.type` (`platform_managed` | `s3_bucket` | `s3_compatible` | `https_post`), `VaultBackupDestination.endpoint_url` (max 1024, https only), `VaultBackupDestination.container_name` (char 255, blank), `VaultBackupDestination.credentials_encrypted` (bytes, write-only), `VaultBackupDestination.credential_hint` (char 8), `VaultBackupDestination.validation_status` (`pending` | `valid` | `invalid`), `VaultBackupDestination.validation_reason`, `VaultBackupDestination.last_validated_at`, `VaultBackupDestination.created_at`, `VaultBackupDestination.updated_at`. For schedules, map `data-model.md` `VaultBackupSchedule.workspace` (unique), `VaultBackupSchedule.enabled` (default true), `VaultBackupSchedule.recurrence` (default `daily`), `VaultBackupSchedule.run_at_utc` (default 02:00), `VaultBackupSchedule.retention_days` (default 30, within `VAULT_RETENTION_DAYS_MIN`..`MAX`), `VaultBackupSchedule.destination` (SET_NULL), `VaultBackupSchedule.last_run_at`, `VaultBackupSchedule.next_run_at` (indexed). For runs, map `data-model.md` `VaultBackupRun.schedule` (CASCADE, indexed), `VaultBackupRun.scheduled_for` (indexed), `VaultBackupRun.attempts` (default 0, bounded to 3), `VaultBackupRun.status` (`queued` | `running` | `succeeded` | `failed`), `VaultBackupRun.failure_reason`, `VaultBackupRun.export_job` (OneToOne, SET_NULL), `VaultBackupRun.archive` (SET_NULL), `VaultBackupRun.delivered_to_destination` (default false), `VaultBackupRun.started_at`, `VaultBackupRun.finished_at`. Add `UniqueConstraint(schedule, scheduled_for)` (FR-014, FR-015, FR-016, FR-018)
- [X] T008 Add `VaultImportJob` and `VaultAuditEntry` to `apps/api/plane/db/models/vault.py`. For imports, map `data-model.md` `VaultImportJob.mode` (`clone` | `migrate` | `restore_url`), `VaultImportJob.target_workspace` (SET_NULL), `VaultImportJob.source_archive` (SET_NULL), `VaultImportJob.source_url` (max 1024, https, query string stripped before storage per research R-12), `VaultImportJob.initiated_by` (CASCADE), `VaultImportJob.status` (`queued` | `running` | `completed` | `failed`), `VaultImportJob.failure_reason`, `VaultImportJob.report` (JSON, default `{}`), `VaultImportJob.key_supplied` (default false; the key itself is never stored, FR-043), `VaultImportJob.created_at`, `VaultImportJob.started_at`, `VaultImportJob.finished_at`. For audit, map `data-model.md` `VaultAuditEntry.workspace` (SET_NULL), `VaultAuditEntry.actor` (SET_NULL), `VaultAuditEntry.action` (the 15 values listed there), `VaultAuditEntry.outcome` (`success` | `refused` | `failed`), `VaultAuditEntry.path` (char 512, path template only), `VaultAuditEntry.details` (JSON, redacted), `VaultAuditEntry.created_at` (indexed). The audit model has no update or delete method (FR-045)
- [X] T009 Register every Vault model in `apps/api/plane/db/models/__init__.py`, then generate `apps/api/plane/db/migrations/0126_vault_models.py` by running `uv run python manage.py makemigrations db -n vault_models` in `apps/api`. Commit the regenerated `apps/api/migrations_lockfile.txt` and do not edit it by hand (AGENTS.md Migrations; plan.md Constitution Check)

### Shared domain modules

- [X] T010 [P] Implement `apps/api/plane/utils/vault/flags.py` with `is_vault_enabled()`. It reads `VAULT_ENABLED` through `get_configuration_value` in `apps/api/plane/license/utils/instance_value.py`, defaults to `0`, and follows the `IS_GITHUB_ENABLED` pattern in `apps/api/plane/authentication/provider/oauth/github.py` (FR-044; research R-12)
- [X] T011 [P] Implement `apps/api/plane/utils/vault/errors.py` with a `VaultError` base class and typed subclasses for every machine code in `contracts/vault-api.md`: `export_in_progress`, `not_found`, `destination_invalid` (with the reason codes `scheme_not_https`, `host_resolves_to_private_address`, `host_resolves_to_metadata_address`, `redirect_to_private_address`, `unreachable`, `credentials_rejected`), `retention_out_of_range`, `destination_in_use`, `target_not_empty`, `not_target_admin`, `url_not_https`, `url_blocked_address`, `restore_rate_limited`, `archive_integrity_failed`, `directive_invalid`, `helper_invalid`, `asset_path_outside_target`
- [X] T012 [P] Implement `apps/api/plane/utils/vault/crypto.py`: AES-256-GCM chunk envelope with a 96-bit random nonce and associated data bound to archive id, chunk index and frame type (archive-format.md §1); 256-bit DEK generation per workspace; AES Key Wrap (RFC 3394) of the DEK under `VAULT_KEK` and under `VAULT_RECOVERY_KEK`, with unwrap for reading; and write-only encrypt and decrypt of destination credentials under the workspace DEK (research R-04; FR-006, FR-007, FR-016)
- [X] T013 [P] Implement `apps/api/plane/utils/vault/audit.py`: a single writer for `VaultAuditEntry` rows. It rejects any `details` key named like a credential (`token`, `secret`, `signature`, `key`), any URL value with a query string, and any value that looks like a presigned link (research R-12; FR-012, FR-045, SC-009)
- [X] T014 [P] Implement `apps/api/plane/utils/vault/outbound.py`, the single entry point for every outbound URL. It provides `validate_destination_url(url, instance_allowlist)`, which requires https (FR-024), resolves the host with `resolve_and_validate` in `apps/api/plane/utils/ip_address.py`, and blocks private, loopback, link-local and metadata addresses for IPv4 and IPv6 (FR-021). The allowlist comes only from `VAULT_PRIVATE_DESTINATION_ALLOWLIST` (FR-025). It also provides pinned send and fetch wrappers over `pinned_fetch` and `pinned_fetch_following_redirects` in `apps/api/plane/utils/url_security.py` (FR-022, FR-023), and presigned GET and PUT signing with expiry at most 600 seconds and no network I/O (research R-05, R-06)
- [X] T015 Create the unit test `apps/api/plane/tests/unit/vault/test_audit_redaction.py` (marker `unit`). It feeds credential-shaped keys, query-string URLs and presigned links to `audit.py` and asserts rejection, and asserts that the audit entry has no update or delete path (SC-009, FR-045)
- [X] T016 Create the unit test `apps/api/plane/tests/unit/vault/test_crypto.py` (marker `unit`). It covers AEAD tamper detection, wrong key, associated-data binding, key-wrap round trip, and the recovery wrap decrypting the same DEK (research R-04; SC-006)
- [X] T017 Create the unit test `apps/api/plane/tests/unit/vault/test_destinations_ssrf.py` (marker `unit`). It covers private, loopback, link-local and metadata IPv4 addresses; IPv6 mapped and NAT64 forms; redirect hops, each re-checked; a pinned address that does not change after validation; and the allowlist (SC-007; FR-021 to FR-025)

### Routing and flag gate

- [X] T018 Create the flag-gated view base in `apps/api/plane/app/views/vault/__init__.py`. It checks `is_vault_enabled()` in `initial()` and returns `404 {"error": "Not found"}` when the flag is off, which matches an unknown route (contracts/vault-api.md; FR-044). It also exposes the admin-only permission used by every Vault view, via `allow_permission(allowed_roles=[ROLE.ADMIN], level="WORKSPACE")` in `apps/api/plane/app/permissions/base.py`
- [X] T019 Create the route table `apps/api/plane/app/urls/vault.py` with the roots `/api/workspaces/<str:slug>/vault/` and `/api/vault/`, and register it in `apps/api/plane/app/urls/__init__.py` (contracts/vault-api.md "Route roots")

**Checkpoint**: Foundation ready. Models are migrated, crypto, audit and the SSRF guard are tested, and routing is gated by the flag. User story work can begin.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a full export, polls its status, and downloads an encrypted, checksummed archive through a short-lived link. Every download attempt is audited. The webhook fires on completion.

**Independent Test**: As a workspace admin, start an export of a seeded workspace, poll its status until it completes, download the archive, and confirm it contains the live issues, pages, comments, members, roles and attachments and none of the soft-deleted records. Repeat the download as a non-admin member and as a non-member and confirm both are refused with the same 404 body.

### Tests for User Story 1

- [X] T020 [P] [US1] Create `apps/api/plane/tests/unit/vault/test_snapshot_soft_delete.py` (marker `unit`). Soft-deleted issues, comments, attachments and pages are excluded from the snapshot. Issues are read through the issue manager, because `Issue` uses `issue_objects` rather than `objects` (research R-02; FR-002; SC-003)
- [X] T021 [P] [US1] Create `apps/api/plane/tests/unit/vault/test_archive_roundtrip.py` (marker `unit`). Export, then verify, then read. A single flipped bit, a truncated frame, a reordered frame and a missing trailer are each rejected (FR-008; SC-006)
- [X] T022 [P] [US1] Create `apps/api/plane/tests/contract/app/test_vault_export_api.py` (marker `contract`). It covers admin-only start (201), 409 `export_in_progress` on a second manual start, the exact status key set with no link or storage field (FR-011), uniform 404 for non-member, non-admin member and unknown job (FR-009), and `download_refused` audited with no `download_granted` for refused calls (SC-004)
- [X] T023 [P] [US1] Create `apps/api/plane/tests/contract/app/test_vault_export_concurrency.py` (marker `contract`). Two simultaneous manual starts for one workspace produce exactly one job (FR-004; SC-005)
- [X] T024 [P] [US1] Create `apps/api/plane/tests/unit/vault/test_webhook_payload.py` (marker `unit`). The `export.completed` body has exactly the keys in `contracts/webhook-export-completed.md`, and the serialized body has no `X-Amz-`, `http`, `key` or bucket name (FR-013; SC-009)

### Implementation for User Story 1

- [X] T025 [US1] Implement `apps/api/plane/utils/vault/snapshot.py`. It runs the whole snapshot read inside one `REPEATABLE READ, READ ONLY` transaction, uses server-side cursors via `.iterator()` ordered by `id`, and records `snapshot_at` as `transaction_timestamp()`. It provides soft-delete-safe readers for issues, pages, comments, members, roles and attachments (FR-002, FR-003; research R-02)
- [X] T026 [US1] Implement `apps/api/plane/utils/vault/manifest.py` as a manifest builder. It produces the manifest in `contracts/archive-format.md` §3 with per-entity counts and frames, `entity_checksum_sha256`, assets (path, sha256, size, owner), and empty `transforms` and `helpers` for an export (FR-001, FR-008)
- [X] T027 [US1] Implement the archive writer in `apps/api/plane/utils/vault/archive.py`. It writes the 64-byte plaintext header, the AEAD manifest frame, the entity-data frames of 8 MiB plaintext each, and the AEAD trailer frame, as one S3 multipart upload under the `vault/` prefix. It computes `entity_checksum` over the plaintext chunks (archive-format.md §1; research R-03, R-04; FR-005, FR-006, FR-008)
- [X] T028 [US1] Add the archive reader to `apps/api/plane/utils/vault/archive.py`. It verifies the header, authenticates every frame, checks the frame count and `entity_checksum` against the trailer, and compares the stored object's SHA-256 with `VaultArchive.checksum_sha256` before any entity data is returned (archive-format.md §7; SC-006)
- [X] T029 [US1] Implement `apps/api/plane/bgtasks/vault_export_task.py` with `run_vault_export(job_id)`. It moves the job `queued` → `running`, takes the snapshot, writes the archive, calls `CompleteMultipartUpload`, checks the size and re-reads the object to verify its hash. Only then does it create the `VaultArchive` row and set the job `completed`. On any error it calls `AbortMultipartUpload` and sets `failed` with a reason. It writes `export_started`, `export_completed` and `export_failed` audit entries (data-model.md `VaultExportJob.status` state machine; research R-03; FR-005)
- [X] T030 [US1] Add `reap_stale_vault_exports()` to `apps/api/plane/bgtasks/vault_export_task.py`. It marks exports that have been `running` past a timeout as `failed`, aborts their multipart uploads, and writes `export_failed` (quickstart.md §3 step 5; edge case "export is interrupted")
- [X] T031 [US1] Route `run_vault_export` and the reaper to a dedicated `vault` Celery queue with concurrency 1 in `apps/api/plane/celery.py` (research R-02, Mitigation)
- [X] T032 [US1] Add the export serializers to `apps/api/plane/app/serializers/vault.py`: a start response, a status serializer with an explicit field whitelist that has no link, URL, storage key, bucket or expiry field (FR-011, SC-009), a list item serializer, and a download response with `url` and `expires_at` (contracts/vault-api.md §1)
- [X] T033 [US1] Implement `apps/api/plane/app/views/vault/export.py` with the start view (`POST /api/workspaces/<slug>/vault/exports/`) and the list view (`GET .../exports/`). Start creates a `VaultExportJob` with `trigger=manual` inside the request, maps `IntegrityError` on `vault_one_manual_export_in_progress` to `409 export_in_progress`, and enqueues `run_vault_export` with `transaction.on_commit`. Start returns `201`. List uses the cursor `paginate` helper and is admin-only (FR-004; SC-005; contracts/vault-api.md §1.1, §1.2)
- [X] T034 [US1] Add the status view to `apps/api/plane/app/views/vault/export.py` (`GET .../exports/<job_id>/`). It is admin-only and returns `404 {"error": "Export not found", "code": "not_found"}` for non-admins, non-members and unknown ids. `size_bytes` and `checksum_sha256` are populated only when completed (FR-009, FR-011; contracts/vault-api.md §1.3)
- [X] T035 [US1] Add the download view to `apps/api/plane/app/views/vault/export.py` (`POST .../exports/<job_id>/download/`). It re-checks admin membership on every call and returns the same 404 for refusals, unknown jobs and jobs that are not completed. On success it generates a presigned GET with expiry at most 600 seconds from `apps/api/plane/utils/vault/outbound.py`, returns it with `expires_at`, and stores nothing. It audits `download_granted` or `download_refused` with the path template and no URL (FR-009, FR-010, FR-012; research R-05)
- [X] T036 [US1] Implement `apps/api/plane/utils/vault/webhook.py`. It sends `export.completed` to every active `Webhook` for the workspace (`apps/api/plane/db/models/webhook.py`, `is_active=true`). It uses the HMAC `X-Plane-Signature` scheme from `apps/api/plane/bgtasks/webhook_task.py`, the pinned fetcher, and the payload in `contracts/webhook-export-completed.md`. It is queued after the job commits and never includes a storage location (FR-013; research R-11). `run_vault_export` calls it once the job is `completed`
- [X] T037 [US1] Implement the audit list view `GET /api/workspaces/<slug>/vault/audit/` in `apps/api/plane/app/views/vault/audit.py`. It is admin-only, cursor-paginated, and returns `id`, `actor`, `action`, `outcome`, `path`, `created_at` and the redacted `details` (contracts/vault-api.md §4)

**Checkpoint**: User Story 1 is fully functional and testable on its own. An admin can export, poll, download through a short-lived link, and audit every attempt.

---

## Phase 4: User Story 2 - Schedule nightly backups with retention and push to our own storage (Priority: P2)

**Goal**: An admin sets a nightly schedule with a retention period and an optional validated customer destination. Backups run on schedule, failures retry and are reported, and expired backups are removed from platform storage and from any destination the platform controls.

**Independent Test**: Configure a daily schedule with 30-day retention and a test destination. Advance the schedule by one cycle and confirm a new archive is delivered to the destination. Advance time past retention and confirm the archive is removed and the removal is audited.

### Tests for User Story 2

- [X] T038 [P] [US2] Create `apps/api/plane/tests/unit/vault/test_retention.py` (marker `unit`). An expired archive is deleted from platform storage and from the destination it controls, `deleted_at` is set, `storage_key` is cleared, and `backup_expired` is audited. Repeating the sweep is idempotent (FR-019; data-model.md `VaultArchive` invariants)
- [X] T039 [P] [US2] Create `apps/api/plane/tests/contract/app/test_vault_backup_api.py` (marker `contract`). It covers the schedule GET and PUT, `400 retention_out_of_range` for values outside the bounds, the destination POST rejecting a private HTTPS host with nothing stored (FR-017), credentials never echoed on any read (FR-016), `409 destination_in_use` on delete, cross-workspace archive delete returning 404, and the destination allowlist not settable through any tenant API (FR-025)

### Implementation for User Story 2

- [X] T040 [US2] Implement `apps/api/plane/utils/vault/destinations.py`. It validates a destination at save time and again before every run: `type` and `endpoint_url` (https, FR-024), SSRF validation through `outbound.py` (FR-021), and reachability with credentials. It stores credentials only via `crypto.py` in `credentials_encrypted`, sets `credential_hint` to the last 4 characters of the access-key id, and never returns or logs the secret. A replacement re-runs validation. A save that fails stores nothing and returns the reason (FR-015 to FR-017; research R-06)
- [X] T041 [US2] Implement `dispatch_due_backup_runs()` in `apps/api/plane/bgtasks/vault_backup_task.py`. Every 5 minutes it selects enabled `VaultBackupSchedule` rows with `next_run_at <= now` under `select_for_update(skip_locked=True)`. For each due slot it creates a `VaultBackupRun` (unique on `schedule`, `scheduled_for`) and an export job with `trigger=scheduled`, which is outside the manual concurrency index. It then advances `next_run_at` and `last_run_at`, computed as a daily UTC time from `run_at_utc`. It returns at once when the flag is off (FR-014, FR-044; research R-07; data-model.md `VaultBackupSchedule.next_run_at`)
- [X] T042 [US2] Implement `run_backup(run_id)` in `apps/api/plane/bgtasks/vault_backup_task.py`. It runs the scheduled export, delivers the archive to the platform-managed store or to the destination through the pinned PUT in `outbound.py` (single-PUT size cap of 5 GiB, failing the run with a clear reason above it, research R-12-a), and sets `delivered_to_destination`. It retries with `autoretry_for=(TransientStorageError,)`, `max_retries=2` and exponential backoff, which gives three attempts in total (FR-018). After the last failure it creates an admin notification through the existing notification path, sets the run `failed` with `failure_reason`, and writes `backup_run_failed` (data-model.md `VaultBackupRun.attempts`, `.status`)
- [X] T043 [US2] Add the idempotent `delete_archive(archive)` routine to `apps/api/plane/utils/vault/archive.py`. It deletes the platform object, and the destination object when the platform controls it. A missing object counts as success. It then sets `deleted_at`, clears `storage_key`, and writes the audit entry (FR-019, FR-020; research R-07)
- [X] T044 [US2] Implement `sweep_expired_backups()` in `apps/api/plane/bgtasks/vault_retention_task.py`. It runs daily at 04:00 UTC and calls `delete_archive` for each archive with `retention_expires_at <= now` and `deleted_at` null. It writes `backup_expired` for each one and returns at once when the flag is off (FR-019, FR-044; research R-07)
- [X] T045 [US2] Register the two beat entries in `apps/api/plane/celery.py`: `dispatch_due_backup_runs` every 5 minutes and `sweep_expired_backups` daily at 04:00 UTC. Both are registered even when the flag is off, so enabling the flag needs no beat restart (research R-07)
- [X] T046 [US2] Add the backup serializers to `apps/api/plane/app/serializers/vault.py`. Schedule uses `enabled`, `recurrence`, `run_at_utc`, `retention_days`, `destination_id`. Destination returns `credential_hint` and `validation_status` but never `credentials_encrypted`. Run returns `id`, `scheduled_for`, `attempts`, `status`, `failure_reason`, `archive_id` and `delivered_to_destination` with no storage key. Archive returns `id`, `created_at`, `size_bytes`, `checksum_sha256` and `retention_expires_at` with no storage key (contracts/vault-api.md §2)
- [X] T047 [US2] Implement `apps/api/plane/app/views/vault/backup.py` with the schedule GET and PUT (`/backup/schedule/`), destination POST, list, get, PUT and DELETE (`/backup/destinations/`, including `409 destination_in_use`), and the runs list (`/backup/runs/`). Every view is admin-only. Changes are audited as `backup_config_changed` with changed field names only, and destination saves and rejections as `destination_saved` and `destination_rejected` (contracts/vault-api.md §2.1 to §2.3; FR-014, FR-016, FR-017)
- [X] T048 [US2] Add the archive list view (`GET /api/workspaces/<slug>/vault/archives/`) and the on-demand delete view (`DELETE /api/workspaces/<slug>/vault/archives/<archive_id>/`, 204) to `apps/api/plane/app/views/vault/backup.py`. Delete is admin-only and calls `delete_archive`. It returns 404 for archives in other workspaces and audits `backup_deleted` (FR-020; contracts/vault-api.md §2.3)

**Checkpoint**: User Story 2 works on its own. Schedules run, destinations are validated and never echo credentials, and retention removes expired backups.

---

## Phase 5: User Story 3 - Clone a template workspace into a fresh workspace (Priority: P2)

**Goal**: A user allowed to create workspaces clones an archive into a new workspace. The archive is verified, validated and written with new identifiers, and the caller becomes admin. Member and role grants are capped, and a report is produced. This story also builds the single import pipeline that US4 and US5 extend.

**Independent Test**: Export a template workspace, clone it into a new workspace, and confirm the new workspace has the same issues, pages, comments, roles and attachments with new identifiers, the caller is its admin, and the source workspace is unchanged. A corrupted archive creates no workspace and writes nothing.

### Tests for User Story 3

- [X] T049 [P] [US3] Create `apps/api/plane/tests/unit/vault/test_manifest_validation.py` (marker `unit`). It covers path traversal, absolute paths and drive letters in asset paths (FR-039), unknown directive op (rejected with its index and op, FR-027), helper cycles (FR-029), reserved built-in helper names (FR-029), call depth above 3 (FR-029), limits above the ceilings (FR-030), unsupported `schema_version`, and unknown entity types (archive-format.md §3.1)
- [X] T050 [P] [US3] Create `apps/api/plane/tests/unit/vault/test_directives.py` (marker `unit`). It covers each of the six operations, invalid parameter types, `set_order` arithmetic limits and rejection of any name, call or attribute, `lookup` path limits (≤ 4 segments, same workspace), `remap_enum` map bounds, `rename_field` target clash, and the `template` output bound (FR-026 to FR-028; archive-format.md §4)
- [X] T051 [P] [US3] Create `apps/api/plane/tests/unit/vault/test_grants_cap.py` (marker `unit`). Archived grants are capped at the importer's own grants and every reduction is reported (FR-031). Custom roles are reported as `grants_model_unavailable` (research R-10)
- [X] T052 [P] [US3] Create `apps/api/plane/tests/unit/vault/test_clone_fidelity.py` (marker `unit`). Clone assigns new identifiers, preserves relationships between records, copies every field value equal to the source except identifiers, skips soft-deleted records and counts them in the report (FR-035, FR-038; SC-002)
- [X] T053 [P] [US3] Create `apps/api/plane/tests/unit/vault/test_importer_rollback.py` (marker `unit`). A failure after writing begins rolls back every row and every copied asset, and the job is `failed` with a reason (FR-037). An integrity failure writes nothing and creates no workspace (SC-006; US3 scenario 2)
- [X] T054 [P] [US3] Create `apps/api/plane/tests/contract/app/test_vault_import_api.py` (marker `contract`). It covers clone authorization for users allowed to create workspaces (FR-034a), refusal when `DISABLE_WORKSPACE_CREATION` is set, `202` with `mode: clone`, and the clone status visible only to the initiator (contracts/vault-api.md §3.1, §3.4)

### Implementation for User Story 3

- [X] T055 [US3] Create the JSON Schema `apps/api/plane/utils/vault/schemas/manifest.v1.json` (Draft 2020-12) for the manifest in archive-format.md §3, with the closed operation set and the bounds in §4 and §5 (research R-09)
- [X] T056 [US3] Implement manifest validation in `apps/api/plane/utils/vault/manifest.py`. It validates the document against `manifest.v1.json` with `jsonschema`, checks `schema_version` against the supported set, checks entity types, and normalizes asset paths. It rejects any path that is absolute, contains `..`, has a drive letter, or resolves outside the target workspace prefix, before any asset is copied (FR-039; archive-format.md §3.1)
- [X] T057 [US3] Implement `apps/api/plane/utils/vault/directives.py` with the six operations (`remap_enum`, `rename_field`, `set_order`, `template`, `lookup`, `call`) and a parameter schema for each. `set_order` uses a small parser over `+ - * //`, parentheses, numeric literals and `pos`, with no `eval` and a result that is a finite integer within ±2^53. `lookup` uses dotted paths of at most 4 segments over related fields of the same archive. `template` substitutes `$name` only and caps output at 4096 bytes. Validation runs over the whole list before any write, and an invalid directive rejects the import and names it (FR-026 to FR-028; research R-09)
- [X] T058 [US3] Implement `apps/api/plane/utils/vault/helpers.py`. It provides the built-ins `slugify`, `now` and `uuid`, and validates custom helpers: names not reserved and not duplicated, an acyclic call graph checked by depth-first search, nesting depth at most 3, and `timeout_ms` ≤ 100 and `max_output_bytes` ≤ 8192, enforced by the evaluator (FR-029, FR-030; archive-format.md §5)
- [X] T059 [US3] Implement `apps/api/plane/utils/vault/grants.py` with the `GrantService` interface (`can_import_into`, `grants_of`, `cap`, `create_custom_role`). Version 1 is backed by `WorkspaceMember.role`. `cap` returns the capped grant and a reduction record for the report. Custom roles return `skipped: grants_model_unavailable` until the sibling Grants model exists (research R-10; FR-031, FR-033, FR-034)
- [X] T060 [US3] Implement the import pipeline core in `apps/api/plane/utils/vault/importer.py`: authorize against the target before reading any content (FR-034), fetch a file-based archive into a spooled temporary file, verify through the archive reader (`archive.py`), validate through `manifest.py`, `directives.py` and `helpers.py`, and build the report structure (FR-040). Nothing is written in this task (research R-08)
- [X] T061 [US3] Add the clone writer to `apps/api/plane/utils/vault/importer.py`. It runs inside one `transaction.atomic()`, assigns new identifiers, preserves relationships, skips soft-deleted records (FR-038), copies attachments into the new workspace prefix through the `copy_s3_object` pattern in `apps/api/plane/bgtasks/copy_s3_object.py` with a compensation log, and creates the new workspace with the caller as admin (FR-035, FR-037, FR-039, FR-040)
- [X] T062 [US3] Implement `run_vault_import(job_id)` in `apps/api/plane/bgtasks/vault_import_task.py`. It moves the job `queued` → `running` → `completed` or `failed`, sets `failure_reason` (which names the directive or check that failed, FR-027), stores the report, and writes `import_started`, `import_completed` or `import_failed` (data-model.md `VaultImportJob.status`)
- [X] T063 [US3] Implement the clone endpoint `POST /api/vault/imports/clone/` in `apps/api/plane/app/views/vault/import_.py`. It accepts a multipart `file` or an `archive_id`, plus `name` and `slug`. It checks that the caller may create workspaces and that `DISABLE_WORKSPACE_CREATION` is not set, creates a `VaultImportJob` with `mode=clone`, and returns `202` with `{"id", "status", "mode"}` (FR-034a; contracts/vault-api.md §3.1)
- [X] T064 [US3] Add the clone status view `GET /api/vault/imports/<job_id>/` to `apps/api/plane/app/views/vault/import_.py`. It returns `id`, `mode`, `status`, `failure_reason`, `report`, `created_at` and `finished_at`. It returns 404 to anyone other than the initiator (contracts/vault-api.md §3.4)

**Checkpoint**: User Story 3 works on its own. A verified archive clones into a new workspace with new identifiers. A corrupted or invalid archive writes nothing. The pipeline exists for US4 and US5 to extend.

---

## Phase 6: User Story 4 - Migrate an archive into an existing workspace (Priority: P3)

**Goal**: A target-workspace admin imports an archive into an empty target, keeping the original identifiers. Members are reconstructed (matched users added with capped grants, unknown addresses invited) and attachments land in the target.

**Independent Test**: Export a source workspace, import it into an empty target where the operator is admin, and confirm record identifiers are preserved, members with matching accounts are added with their archived grants (capped), unknown members receive invitations, and attachments sit in the target workspace.

### Tests for User Story 4

- [X] T065 [P] [US4] Create `apps/api/plane/tests/unit/vault/test_migrate_fidelity.py` (marker `unit`). Migration preserves record identifiers (SC-002), a matching email or SSO subject is added with capped grants, an existing higher role is kept (edge case), an unmatched address gets an invitation and no account (FR-032), and every attachment is under the target workspace prefix (FR-039)
- [X] T066 [US4] Extend `apps/api/plane/tests/contract/app/test_vault_import_api.py` with migrate cases: `403 not_target_admin` before any content is read (FR-034b), and `409 target_not_empty` listing the conflicting entity types before any write (FR-036). This task extends the file created in T054

### Implementation for User Story 4

- [X] T067 [US4] Add the migrate mode to `apps/api/plane/utils/vault/importer.py`. Authorization is checked against the named target before any content is read, and the caller must be an admin of that target (FR-034b). If the target already has records of any entity type in the archive, the import is refused and lists those types before any write (FR-036)
- [X] T068 [US4] Add the identifier-preserving writer to `apps/api/plane/utils/vault/importer.py`. Records are written with their original UUIDs inside one `transaction.atomic()`. Soft-deleted records are skipped and counted (FR-036, FR-037, FR-038; research R-08)
- [X] T069 [US4] Add member reconstruction to `apps/api/plane/utils/vault/importer.py`. An archived member matched by email or SSO subject to an existing user is added with grants capped by `grants.py`, and the report lists each reduction. An existing higher role is kept. An unmatched address gets a `WorkspaceMemberInvite` (defined in `apps/api/plane/db/models/workspace.py`) and no account is created (FR-031, FR-032)
- [X] T070 [US4] Add the migrate endpoint `POST /api/workspaces/<slug>/vault/imports/migrate/` and the workspace-scoped status view `GET /api/workspaces/<slug>/vault/imports/<job_id>/` to `apps/api/plane/app/views/vault/import_.py`. Migrate returns `202`, `403 not_target_admin` and `409 target_not_empty`. The status view returns 404 to anyone who is not a target admin or the initiator (contracts/vault-api.md §3.2, §3.4)

**Checkpoint**: User Story 4 works on its own. Migration keeps identifiers, reconstructs members within grant caps, and refuses non-empty targets.

---

## Phase 7: User Story 5 - Restore from a URL and migrate across instances (Priority: P3)

**Goal**: A target-workspace admin starts an import from an HTTPS URL. The platform fetches the archive through the SSRF guard, verifies it, and imports it. A cross-instance archive needs a per-import key that is never stored. Each workspace is limited to five URL restores per rolling 24 hours.

**Independent Test**: Host an archive at an HTTPS URL, start a restore into a target workspace, and confirm it is fetched, verified and imported with the same result as US4. Give a URL that resolves to a private address, a non-HTTPS URL, or a sixth restore within 24 hours, and confirm each is refused with its code.

### Tests for User Story 5

- [X] T071 [P] [US5] Create `apps/api/plane/tests/unit/vault/test_restore_key_handling.py` (marker `unit`). The supplied key is never written to the database, logs or audit rows. `key_supplied` is recorded as a boolean, and the transport entry is deleted on success and on failure (FR-043; research R-04)
- [X] T072 [US5] Extend `apps/api/plane/tests/contract/app/test_vault_import_api.py` with restore cases: `400 url_not_https` before any network call (FR-024), `400 url_blocked_address` for private, loopback, link-local and metadata hosts and for a redirect to one (FR-021, FR-022), and `429 restore_rate_limited` with `resets_at` on the sixth restore in 24 hours (FR-042). This task extends the file from T054 and T066

### Implementation for User Story 5

- [X] T073 [US5] Add the restore fetch to `apps/api/plane/utils/vault/importer.py`. Validate that the URL is https before any request (FR-024). Validate the host through `outbound.py` (FR-021). Fetch with `pinned_fetch_following_redirects`, re-validating each hop (FR-022, FR-023). Cap the body at `VAULT_RESTORE_MAX_BYTES` with `read_capped_body` into a spooled temporary file, deleted in a `finally` block (FR-041; research R-08). Then continue through the same pipeline as a file import
- [X] T074 [US5] Add the restore rate limit to `apps/api/plane/utils/vault/importer.py`. Count `VaultImportJob` rows with `mode=restore_url` for the target created in the last 24 hours, inside `select_for_update` on the target workspace row. When the count is 5 or more, raise `restore_rate_limited` with `resets_at` set to the oldest counted row plus 24 hours (FR-042; data-model.md `VaultImportJob` Constraint)
- [X] T075 [US5] Add the key transport and URL storage to `apps/api/plane/utils/vault/importer.py`. The optional `key` is accepted for this request only and passed to the task through a short-lived Redis entry keyed by job id, with a 15-minute TTL, deleted by the task on completion or failure. It is never persisted, logged or returned. `key_supplied` is set. The stored `source_url` has its query string removed (FR-043; research R-04, R-12; data-model.md `VaultImportJob.source_url`, `.key_supplied`)
- [X] T076 [US5] Add the restore endpoint `POST /api/workspaces/<slug>/vault/imports/restore-url/` to `apps/api/plane/app/views/vault/import_.py`. It is admin-only for the target. It returns `202` on success, `400 url_not_https`, `400 url_blocked_address` and `429 restore_rate_limited` (contracts/vault-api.md §3.3; FR-034b)

**Checkpoint**: User Story 5 works on its own. URLs are fetched only through the guard, the key is never stored, and the rate limit holds.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Feature-flag coverage, code quality, migration and lockfile checks, and validation against the quickstart

- [X] T077 [P] Create `apps/api/plane/tests/contract/app/test_vault_flag_off.py` (marker `contract`). With `VAULT_ENABLED` off, every Vault route returns 404, `dispatch_due_backup_runs` and `sweep_expired_backups` return without work, and no Vault row is created by any request (FR-044; quickstart.md §8)
- [X] T078 Review every new module in `apps/api/plane/utils/vault/`, `apps/api/plane/bgtasks/vault_*.py` and `apps/api/plane/app/views/vault/` for typed errors and `log_exception` at task boundaries. Confirm that no log line, response or audit entry carries a credential, signature, token or link (plan.md Constitution Check; SC-009)
- [X] T079 Confirm that every new `.py` file under `apps/api` has the COPYRIGHT header (`COPYRIGHT_CHECK.md`), and that `VAULT_PRIVATE_DESTINATION_ALLOWLIST` is not settable through any tenant API (FR-025)
- [X] T080 Run `uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run` in `apps/api`, and `pnpm check:lint`. Confirm that `apps/api/migrations_lockfile.txt` matches the migration graph (AGENTS.md; `migration-check.yml`)
- [X] T081 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests`, then `docker compose -f docker-compose-test.yml down -v`. Record the result in the pull request (quickstart.md §9)
- [X] T082 Run the automated checks in quickstart.md §2 and §8 (`pytest -m unit plane/tests/unit/vault` and `pytest -m contract plane/tests/contract/app -k vault`) and the SSRF checks in quickstart.md §7
- [ ] T083 Manual check (requires a seeded 100,000-issue workspace from `apps/api/plane/seeds`): record export duration against SC-001 (under 20 minutes), confirm the status endpoint responds while the job runs, and record dead-tuple growth and replica lag (quickstart.md §3). Document the result in the pull request. R-12-a (the 5 GiB destination cap) remains a documented limitation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. Can start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS every user story. T005 to T009 run in order because they share `vault.py`.
- **User Stories (Phase 3 to 7)**: All depend on Foundational. Stories US1 to US5 can proceed in parallel after Foundational, but US3 owns the import pipeline and US4 and US5 extend it, so they should follow US3 in the same worktree.
- **Polish (Phase 8)**: Depends on every story the team has chosen to ship.

### User Story Dependencies

- **US1 (P1)**: Needs Foundational only. The MVP.
- **US2 (P2)**: Needs US1 for the export engine (`run_vault_export`) and the archive writer. Otherwise independent.
- **US3 (P2)**: Needs US1 for the archive reader and the export that produces archives in tests. Otherwise independent of US2.
- **US4 (P3)**: Needs US3 (pipeline core, writer, grants). Adds migrate mode.
- **US5 (P3)**: Needs US4 (migrate path and member reconstruction). Adds the URL fetch, rate limit and key transport.

### Within Each User Story

- Tests are written alongside the code they cover. Test files are listed first.
- Models before services. Services before views. Views before URL registration (T019 is in Foundational).
- The story is complete before the next priority begins.

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel.
- Foundational: T010, T011, T012, T013 and T014 can run in parallel (separate files). T015 to T017 follow the modules they test.
- US1: T020 to T024 can run in parallel (separate test files).
- US2: T038 and T039 can run in parallel.
- US3: T049 to T054 can run in parallel.
- Polish: T077 can run in parallel with T078 and T079.

---

## Parallel Example: User Story 1

```bash
# Launch the US1 test files together:
Task: "Create apps/api/plane/tests/unit/vault/test_snapshot_soft_delete.py (T020)"
Task: "Create apps/api/plane/tests/unit/vault/test_archive_roundtrip.py (T021)"
Task: "Create apps/api/plane/tests/contract/app/test_vault_export_api.py (T022)"
Task: "Create apps/api/plane/tests/contract/app/test_vault_export_concurrency.py (T023)"
Task: "Create apps/api/plane/tests/unit/vault/test_webhook_payload.py (T024)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational. This blocks everything.
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: export a seeded workspace, check the 409 on a second start, check uniform 404s for non-admins, and check that the download is audited with no credential.
5. Ship the MVP to design partners behind `VAULT_ENABLED`.

### Incremental Delivery

1. Setup and Foundational → foundation ready.
2. US1 → test independently → MVP.
3. US2 → test independently → scheduled backups.
4. US3 → test independently → clone (builds the import pipeline).
5. US4 → test independently → migrate.
6. US5 → test independently → restore from URL and cross-instance.
7. Polish → full validation before review.

Each story is an increment. Stop at any checkpoint and validate that story alone.

---

## Notes

- [P] tasks touch different files and have no unfinished dependency.
- [Story] labels map each task to its user story for traceability.
- Every constrained field in `data-model.md` is cited with `Entity.field` in an implementing task in Phase 2 (T005 to T008). Task-specific bounds are stated only where a task adds to or narrows the canonical rule.
- FR-033 (custom roles) is not complete until the sibling Grants model exists. Do not mark it done (research R-10).
- Open a pull request against `preview` (AGENTS.md). Do not open it from a task in this file.
- Commit after each task or logical group.
- Avoid: vague tasks, the same file edited by two parallel tasks, and any task that writes a credential, signature or link to a log, response or audit row.
