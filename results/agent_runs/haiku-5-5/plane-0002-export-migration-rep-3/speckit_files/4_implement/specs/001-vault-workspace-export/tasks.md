# Tasks: Vault — Workspace Export, Backup & Migration

**Input**: Design documents from `/specs/001-vault-workspace-export/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. AGENTS.md requires unit tests for every feature, and plan.md and quickstart.md name the test suites. Each phase lists its tests before its implementation tasks.

**Organization**: Tasks are grouped by user story (spec priority order: US1 P1, US2 P2, US3 P2, US4 P3) so each story can be built, tested and delivered on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US4). Setup, Foundational and Polish tasks have no story label.
- Every description names the exact file path.

## Path Conventions

- API: `apps/api/plane/` (models, utils, bgtasks, app views/serializers/urls, settings); tests in `apps/api/plane/tests/` (`unit/`, `contract/`, `smoke/`, using the `unit`, `contract` and `smoke` markers)
- Web: `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/` (new route), with services in `apps/web/services/` and MobX stores in `apps/web/store/`
- Copyright header (`COPYRIGHT.txt`) on every new `.py`, `.ts` and `.tsx` file

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and package skeletons that every later task uses

- [X] T001 Document the Vault variables `VAULT_ENABLED`, `VAULT_MASTER_KEY`, `VAULT_RECOVERY_KEY` and `VAULT_EGRESS_ALLOWLIST` in `apps/api/.env.example` and in the test stack environment of `docker-compose-test.yml` (test values per quickstart.md; the flag defaults off)
- [X] T002 [P] Add the Vault settings to `apps/api/plane/settings/common.py`: the feature flag (default off, research R-06), the 6-hour export maximum duration, the 8 MiB chunk size, the 30-day default retention, the 10-per-hour URL import limit, the redirect cap, and `VAULT_EGRESS_ALLOWLIST` parsed from the environment (operator-only, FR-027)
- [X] T003 [P] Create the package skeletons `apps/api/plane/utils/vault/__init__.py` and `apps/api/plane/app/views/vault/__init__.py` (with the copyright header, and only where sibling packages use `__init__.py`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, the flag gate, crypto, archive format, activity log and transform validation. These are required by every user story. No story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [X] T004 [P] Unit test the flag in `apps/api/plane/tests/unit/vault/test_flags.py`: `vault_enabled()` is false when unset and true only when the setting is on
- [X] T005 [P] Unit test the envelope encryption in `apps/api/plane/tests/unit/vault/test_crypto.py`: round trip; a chunk moved or reordered fails authentication (associated data binds archive, entry and chunk index); wrong key fails; the recovery wrapping decrypts; the recovery path fails closed when `VAULT_RECOVERY_KEY` is unset
- [X] T006 [P] Unit test the archive format in `apps/api/plane/tests/unit/vault/test_archive_format.py`: manifest fields; the content hash follows the order and length-prefix rule in `contracts/archive-format.md`; an altered entity file, `processing` section or `helpers` section changes the hash; an unknown `schema_version` is refused
- [X] T007 [P] Unit test the transform validator in `apps/api/plane/tests/unit/vault/test_transform_validation.py`: only the six directive names are accepted; schema checks (no extra keys, types, `table` at most 1,000 entries, `format` placeholders only, `path` at most 8 segments); `set_order` accepts only the AST node allowlist in `contracts/transform-directives.md`; declared helpers may not nest, may not do I/O, and are capped at 50 directives
- [X] T008 [P] Unit test the activity writer in `apps/api/plane/tests/unit/vault/test_activity.py`: only the allowed `detail` keys are stored; no link, key, credential or archive content is ever written

### Models and migration

- [X] T009 Create the models `VaultWorkspaceKey`, `VaultExportJob` and `VaultArchive` in `apps/api/plane/db/models/vault.py`, extending `BaseModel`, with the partial unique constraint for one running manual job per workspace (`data-model.md` `VaultExportJob`, Constraints). Constrained fields to implement: `data-model.md` `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.wrapped_kek`, `VaultWorkspaceKey.key_version`, `VaultExportJob.kind`, `VaultExportJob.status`, `VaultExportJob.requested_by`, `VaultExportJob.lease_expires_at`, `VaultExportJob.archive`, `VaultExportJob.failure_reason`, `VaultExportJob.backup_run`, `VaultArchive.content_hash`, `VaultArchive.storage_key`, `VaultArchive.wrapped_dek_workspace`, `VaultArchive.wrapped_dek_recovery`, `VaultArchive.retention_until`, `VaultArchive.deleted_at`. Also add `workspace_key_handed_over_at` (nullable datetime) to `VaultExportJob` for the one-time key handover (see Notes, decision 2).
- [X] T010 Create the models `VaultBackupSchedule`, `VaultBackupRun` and `VaultDestination` in `apps/api/plane/db/models/vault.py`, after T009 in the same file. Constrained fields to implement: `data-model.md` `VaultBackupSchedule.workspace`, `VaultBackupSchedule.cron_expression`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.destination`, `VaultBackupSchedule.periodic_task`, `VaultBackupSchedule.last_run`, `VaultBackupSchedule.is_active`, `VaultBackupRun.status`, `VaultBackupRun.attempts`, `VaultBackupRun.next_attempt_at`, `VaultBackupRun.size_bytes`, `VaultBackupRun.failure_reason`, `VaultDestination.type`, `VaultDestination.endpoint`, `VaultDestination.bucket`, `VaultDestination.credential_encrypted`, `VaultDestination.verified_at`, `VaultDestination.last_error_code`.
- [X] T011 Create the models `VaultImportJob`, `VaultMemberReference` and `VaultActivityLog` in `apps/api/plane/db/models/vault.py`, after T010 in the same file. Constrained fields to implement: `data-model.md` `VaultImportJob.mode`, `VaultImportJob.source_kind`, `VaultImportJob.source_url`, `VaultImportJob.status`, `VaultImportJob.failure_reason`, `VaultImportJob.member_summary`, `VaultImportJob.conflict_summary`, `VaultMemberReference.identifier_type`, `VaultMemberReference.identifier`, `VaultMemberReference.applied_role`, `VaultMemberReference.outcome`, `VaultActivityLog.actor`, `VaultActivityLog.action`, `VaultActivityLog.outcome`, `VaultActivityLog.job_reference`, `VaultActivityLog.detail`.
- [X] T012 Add the `export` boolean (default false) to `Webhook` in `apps/api/plane/db/models/webhook.py`, register the Vault models in `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n vault_initial` in `apps/api` and commit the migration in `apps/api/plane/db/migrations/` together with `apps/api/migrations_lockfile.txt`

### Shared domain modules

- [X] T013 [P] Implement the flag in `apps/api/plane/utils/vault/flags.py`: `vault_enabled()` reads the setting from T002
- [X] T014 [P] Implement the envelope encryption in `apps/api/plane/utils/vault/crypto.py`: AES-256-GCM per-chunk encryption with random nonces and the associated data from `contracts/archive-format.md`; per-archive DEK; wrapping with the workspace KEK and with `VAULT_RECOVERY_KEY`; `VAULT_MASTER_KEY` wraps the stored KEK and destination credentials; fail closed when a key is unset
- [X] T015 [P] Implement the archive format in `apps/api/plane/utils/vault/archive_format.py`: header, manifest, the `content_hash` computation in `contracts/archive-format.md`, bundle read and write, and the `schema_version` check
- [X] T016 [P] Implement the transform validator in `apps/api/plane/utils/vault/transforms.py`: validation only, with the schema, AST allowlist for `set_order` and helper rules from `contracts/transform-directives.md`. The evaluator is added in US4 (T076).
- [X] T017 [P] Implement the activity writer in `apps/api/plane/utils/vault/activity.py`, the only writer of `VaultActivityLog` (`data-model.md` `VaultActivityLog`), with a `detail` allowlist that rejects links, keys and credentials

### Access gate

- [X] T018 Implement the access gate in `apps/api/plane/app/permissions/vault.py`: return 404 for every Vault endpoint when the flag is off; resolve the workspace from the URL; check admin role against the URL workspace, never the archive (FR-037)

**Checkpoint**: Foundation ready. Models, migration, flag, crypto, archive format, transform validation, activity log and access gate are in place. User story work can now begin.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a background export of the live workspace data. When it completes, an admin or the requester downloads an encrypted archive through a 10-minute link that is never stored. Each download attempt is logged, and an `export.completed` webhook is sent.

**Independent Test**: An admin starts an export on a workspace with known content and waits for completion. The archive decrypts with the workspace key and holds every live record and attachment, and no soft-deleted record. A non-admin member and an anonymous caller are refused, and each attempt appears in the activity log.

### Tests for User Story 1

- [X] T019 [P] [US1] Unit test the live-only export queries in `apps/api/plane/tests/unit/vault/test_entity_writer.py`: soft-deleted records are excluded for every entity type, including comments and attachments; a live comment on a deleted issue is exported with that reference cleared
- [X] T020 [P] [US1] Unit test the manual export limit in `apps/api/plane/tests/unit/vault/test_export_limit.py`: a second running manual job for the same workspace violates the partial unique constraint; an expired lease is marked failed before a new insert; scheduled jobs do not count against the limit (FR-039, FR-040)
- [X] T021 [P] [US1] Unit test the export task in `apps/api/plane/tests/unit/bg_tasks/test_vault_export.py`: chunks are assembled into one archive only after all are written; a failed chunk write removes partial chunks, marks the job failed and issues no link; cancellation when the workspace is deleted or archived; `export_started`, `export_completed` and `export_failed` activity is written
- [X] T022 [P] [US1] Unit test the webhook payload in `apps/api/plane/tests/unit/bg_tasks/test_vault_webhook.py`: the `export.completed` payload matches `contracts/webhook-events.md`; a deny-list check finds no download link, key, wrapped key, credential or endpoint; webhooks without the `export` flag receive nothing
- [X] T023 [P] [US1] Contract test the export API in `apps/api/plane/tests/contract/app/test_vault_exports.py`: start returns 202, and a second start returns 409 `export_already_running`; status and list never include a link, storage key or workspace key; download links return 200 for an admin and for the requester, 403 with a generic body for a member and a guest, 401 for anonymous, and 409 `not_ready` before completion; each attempt is logged with no link; all endpoints return 404 when the flag is off

### Implementation for User Story 1

- [X] T024 [P] [US1] Implement get-or-create of the workspace KEK in `apps/api/plane/utils/vault/keys.py`, stored on `VaultWorkspaceKey` and wrapped with `VAULT_MASTER_KEY` (never returned by any API)
- [X] T025 [P] [US1] Implement the chunked live-only entity writer in `apps/api/plane/utils/vault/entity_writer.py` for issues, pages, comments, members, roles and attachments: soft-delete filter on every query (FR-002), chunks of at most 8 MiB sorted by primary key, and the reference clearing for live records that point to deleted ones
- [X] T026 [US1] Implement the export task in `apps/api/plane/bgtasks/vault_export_task.py`: write chunk objects to the Vault bucket prefix, encrypt each chunk with `crypto.py`, finalize the archive with `archive_format.py` only after every chunk is assembled (FR-010), create the `VaultArchive`, set the job to `completed`, remove chunks on failure, and cancel when the workspace is deleted or archived. Depends on T024 and T025.
- [X] T027 [US1] Create the export serializers in `apps/api/plane/app/serializers/vault.py`: job list and status items with the fields in `contracts/vault-api.md` (no link, storage key or workspace key), and the download-link response
- [X] T028 [US1] Implement the start-export view in `apps/api/plane/app/views/vault/exports.py`: admin only; sweep expired leases, insert the `VaultExportJob` in one transaction, map `IntegrityError` to 409 `export_already_running` (FR-003), enqueue the export task, write `export_started` activity
- [X] T029 [US1] Implement the list and detail views in `apps/api/plane/app/views/vault/exports.py`: paginated list with `per_page` and `cursor` following the existing exporter view pattern; admins see all jobs and requesters see their own
- [X] T030 [US1] Implement the download-link view in `apps/api/plane/app/views/vault/exports.py`: authorize as admin or the job's requester (FR-006); return 409 `not_ready` before completion and 410 `job_expired` when the archive is gone; mint a 10-minute presigned GET for the storage key without persisting it (FR-007, R-05); write a `download_attempt` activity entry for success and refusal, with no link in the entry; refusals return a generic 403
- [X] T031 [US1] Create the routes in `apps/api/plane/app/urls/vault.py` and register them in `apps/api/plane/app/urls/__init__.py`
- [X] T032 [US1] Implement the stale-lease sweeper in `apps/api/plane/bgtasks/vault_maintenance_task.py`: mark running jobs with an expired lease as failed; gate on the flag; register it as a 5-minute beat entry in `apps/api/plane/celery.py`
- [X] T033 [US1] Map the `export` event to webhook delivery in `apps/api/plane/bgtasks/webhook_task.py` and build the payload described in `contracts/webhook-events.md`; emit it only after the job is `completed`
- [X] T034 [US1] Expose the `export` flag in `apps/api/plane/app/serializers/webhook.py` and in the webhook views
- [X] T035 [US1] Implement the admin-only activity list in `apps/api/plane/app/views/vault/activity.py` (returns only `VaultActivityLog` fields) and wire it in `apps/api/plane/app/urls/vault.py`
- [X] T036 [US1] Create the web service `apps/web/services/vault.service.ts` for the export endpoints, and the MobX store `apps/web/store/vault/vault.store.ts` for export jobs and status polling
- [X] T037 [US1] Create the export page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/export-panel.tsx`: start an export, show status, and let admins download. Each download click requests a new link and nothing is stored. The route is hidden when the instance does not report the flag.
- [X] T038 [US1] Add the `export` event toggle to the webhook settings under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/webhooks/`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Schedule nightly backups with retention and push to our own storage (Priority: P2)

**Goal**: An admin sets a cron schedule, a retention period and an optional customer destination (S3-compatible, GCS or HTTPS). Each scheduled run produces an encrypted archive and delivers it, with retries. Retention removes old archives. Private-network destinations are rejected.

**Independent Test**: An admin sets a backup at 2 a.m. with 30-day retention and a test destination. After the scheduled time an encrypted archive appears in the destination. Archives past retention are removed, and a destination that resolves to a private address is rejected at save time.

### Tests for User Story 2

- [X] T039 [P] [US2] Unit test the schedule validation in `apps/api/plane/tests/unit/vault/test_schedule_validation.py`: a five-field cron splits into the `CrontabSchedule` fields; an invalid cron is rejected with a reason; `retention_days` bounds from `data-model.md` `VaultBackupSchedule.retention_days` are enforced
- [X] T040 [P] [US2] Unit test the egress guard in `apps/api/plane/tests/unit/vault/test_egress.py`: loopback, private, link-local (including 169.254.169.254), unspecified, multicast and IPv4-mapped or NAT64 addresses are refused; non-https schemes are refused; the operator allowlist is the only exception; the connection goes only to the validated IP (socket mocked); a redirect to a private address is refused; the redirect cap holds (FR-027, SC-005)
- [X] T041 [P] [US2] Unit test destinations in `apps/api/plane/tests/unit/vault/test_destinations.py`: a successful write check sets `verified_at`; a failed check sets `last_error_code`; credentials never appear in errors or logs; HTTPS destinations go through the egress guard
- [X] T042 [P] [US2] Unit test the backup run in `apps/api/plane/tests/unit/bg_tasks/test_vault_backup.py`: an overlapping run is recorded as skipped and logged (FR-021); delivery retries at 0, 30 and 90 minutes (3 attempts); the admin is notified on final failure; outcome, time and size are recorded; the next scheduled run still starts
- [X] T043 [P] [US2] Unit test retention in `apps/api/plane/tests/unit/bg_tasks/test_vault_retention.py`: only Vault-created archives past retention are deleted, from Vault storage and from destinations Vault may modify (FR-022); live archives are kept
- [X] T044 [P] [US2] Contract test the schedule API in `apps/api/plane/tests/contract/app/test_vault_schedules.py`: admin only (403 for members, 401 for anonymous); a private-address HTTPS destination returns 400 `egress_blocked` with no resolved address in the body; `credential_set` is true and the credential is never returned; deleting a referenced destination is refused unless `detach=true`; the flag off returns 404

### Implementation for User Story 2

- [X] T045 [US2] Implement the egress guard in `apps/api/plane/utils/vault/egress.py`: resolve with `resolve_and_validate` and `is_blocked_ip` from `apps/api/plane/utils/ip_address.py`; https only; allowlist from the operator setting only; return validated addresses; error reasons are categories only
- [X] T046 [US2] Add the pinned fetch to `apps/api/plane/utils/vault/egress.py`: a `requests` HTTPAdapter that connects to the validated IP with the original host for SNI and `Host`; `allow_redirects=False`; validate each `Location` again before following; cap redirects (R-07). Depends on T045.
- [X] T047 [P] [US2] Implement the destinations in `apps/api/plane/utils/vault/destinations.py`: write-access check for S3-compatible and GCS (S3 interoperability endpoint) on save, and HTTPS upload through the pinned fetch; credentials encrypted with `VAULT_MASTER_KEY`; errors carry stable codes only. Note the S3 DNS residual gap in a code comment (research R-07).
- [X] T048 [P] [US2] Implement the schedule sync in `apps/api/plane/utils/vault/schedules.py`: create, update or delete the `django_celery_beat` `PeriodicTask` and `CrontabSchedule` in the same transaction as the `VaultBackupSchedule` row; deactivating disables the task
- [X] T049 [US2] Create the schedule and destination serializers in `apps/api/plane/app/serializers/vault.py`: cron validation with the reason; `retention_days` validation; destination checked by the egress guard on save; the credential is write-only and excluded from representation, with `credential_set` returned instead
- [X] T050 [US2] Implement the schedule, destination and run views in `apps/api/plane/app/views/vault/schedules.py`: GET and PUT `backup-schedule` (admin), POST, PATCH and DELETE `destinations` (DELETE honours `detach`), paginated GET `backup-runs`; wire the routes in `apps/api/plane/app/urls/vault.py`
- [X] T051 [US2] Implement the backup run in `apps/api/plane/bgtasks/vault_backup_task.py`: skip and log when a previous run's lease is active; create the scheduled `VaultExportJob` and `VaultBackupRun`; run the export engine (T026); deliver with the retry policy; notify the admin on final failure (reuse the existing notification sender in `plane/bgtasks` if one exists); write `backup_run` activity. Depends on T026 and T047.
- [X] T052 [US2] Add retention to `apps/api/plane/bgtasks/vault_maintenance_task.py`: delete expired Vault-created archives from Vault storage and from permitted destinations, then set `deleted_at`; register the daily beat entry in `apps/api/plane/celery.py`. Depends on T032.
- [X] T053 [US2] Extend the web service `apps/web/services/vault.service.ts` and the store `apps/web/store/vault/vault.store.ts` with schedule, destination and run endpoints
- [X] T054 [US2] Create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/backup-panel.tsx` (cron and retention inputs, run list with outcome, time and size, admin only) and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/destination-form.tsx` (never redisplays a saved credential)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently.

---

## Phase 5: User Story 3 - Clone a template workspace into a fresh workspace (Priority: P2)

**Goal**: An admin clones an archive into a new workspace. The clone gets new identifiers, the caller becomes its admin, members are carried over or invited, and custom roles are refused until the Grants dependency exists. Any failure leaves no visible content.

**Independent Test**: An admin clones a template with issues, pages, comments, attachments and two members. The new workspace has equal live content with new identifiers, the caller is its admin, the two members have matching roles, and a tampered copy of the archive is rejected before any write.

### Tests for User Story 3

- [X] T055 [P] [US3] Unit test import validation in `apps/api/plane/tests/unit/vault/test_importer_validation.py`: a content-hash mismatch returns `hash_mismatch` before any record is read; a tampered ciphertext returns `decryption_failed`; custom roles return `custom_roles_unsupported`; an unknown `schema_version` is refused; no write happens in any refusal (SC-004)
- [X] T056 [P] [US3] Unit test the recovery key in `apps/api/plane/tests/unit/vault/test_recovery_key.py`: decryption with the recovery key succeeds and writes a `recovery_key_used` entry that workspace admins can see (FR-014); it fails closed when `VAULT_RECOVERY_KEY` is unset
- [X] T057 [P] [US3] Unit test member reconstruction in `apps/api/plane/tests/unit/vault/test_member_reconstruction.py`: an existing user is added with the capped role; an unmatched user is invited with pending roles; the importing admin's role is never lowered; capped members are counted in `member_summary`
- [X] T058 [P] [US3] Unit test attachment restore in `apps/api/plane/tests/unit/vault/test_attachment_restore.py`: each attachment is staged, checked against its `sha256`, and restored to the manifest path; a mismatch aborts the import
- [X] T059 [P] [US3] Unit test the clone task in `apps/api/plane/tests/unit/bg_tasks/test_vault_import.py`: a forced promote failure leaves no visible content, marks the job failed with a reason and deletes staging objects (FR-028); a clone creates a new workspace with new identifiers and the requester as admin; an existing workspace is never modified (FR-024)
- [X] T060 [P] [US3] Contract test the import API in `apps/api/plane/tests/contract/app/test_vault_imports.py`: clone returns 202; a clone without the workspace key returns 403; migrate into a workspace the caller does not administer returns 403; the 400 error codes match `contracts/vault-api.md`; the flag off returns 404
- [X] T061 [P] [US3] Contract test the key handover in `apps/api/plane/tests/contract/app/test_vault_key_handover.py`: the first call returns the key, and the second returns 410 `key_already_handed_over`; the key is absent from status, list, webhook and activity responses

### Implementation for User Story 3

- [X] T062 [US3] Implement the validate stage in `apps/api/plane/utils/vault/importer.py`: check the content hash before any read (FR-012); decrypt with the workspace KEK or the recovery key (recovery use logged through `activity.py`); validate directives with `transforms.py`; refuse custom roles through a `RoleWriter` interface (R-12). It performs no writes. Depends on T014, T015, T016 and T017.
- [X] T063 [P] [US3] Implement the entity reader in `apps/api/plane/utils/vault/entity_reader.py`: read archive entities into NDJSON staging objects under a per-job prefix in the Vault bucket (see Notes, decision 1)
- [X] T064 [US3] Add member and role reconstruction to `apps/api/plane/utils/vault/importer.py`: `VaultMemberReference` rows per job; match by email or SSO subject; add existing users with the capped role; invite unmatched users with pending roles; apply the cap and count it in `member_summary`. Depends on T062.
- [X] T065 [US3] Add attachment restore to `apps/api/plane/utils/vault/importer.py`: stage each attachment, verify its `sha256`, and move it to the target storage path from the manifest on promote (FR-031). Depends on T064.
- [X] T066 [US3] Add the clone promote to `apps/api/plane/utils/vault/importer.py`: in one database transaction create the new workspace, make the requester its admin, write records with new identifiers through an old-to-new ID map, and set the job to `completed`; on error roll back and delete staging. Depends on T065.
- [X] T067 [US3] Implement the import task in `apps/api/plane/bgtasks/vault_import_task.py`: validate, stage and promote in order; set the job status; write `import_started`, `import_completed` and `import_failed` activity; record `failure_reason`; gate on the flag. Depends on T066 and T063.
- [X] T068 [US3] Implement the one-time key handover in `apps/api/plane/app/views/vault/exports.py`: authorize the requester of a completed job or a workspace admin; unwrap the KEK, return it once and set `workspace_key_handed_over_at`; later calls return 410 `key_already_handed_over`. The key is never logged or included in any other response.
- [X] T069 [US3] Implement the import views in `apps/api/plane/app/views/vault/imports.py`: POST multipart clone (`archive`, `mode`, `new_workspace_name`, `key`), which returns 202 with `validating`; GET status with `member_summary` and `conflict_summary`; 403 when the target or key check fails; wire the routes in `apps/api/plane/app/urls/vault.py`
- [X] T070 [US3] Create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/import-panel.tsx` for the clone flow: upload the archive, enter a new workspace name and a one-time key (never stored in the browser), and show status and `failure_reason`. Add the service calls to `apps/web/services/vault.service.ts`.

**Checkpoint**: All user stories through US3 should now be independently functional.

---

## Phase 6: User Story 4 - Migrate a self-managed workspace to Cloud, or restore from a URL (Priority: P3)

**Goal**: An operator migrates an archive into an existing empty workspace they administer. Identifiers are preserved, conflicts are refused before any write, declared transforms are applied, and restore-from-URL goes through the egress guard with a rate limit.

**Independent Test**: An archive from a self-managed test instance is migrated into an empty target. Identifiers are preserved, a `remap_enum` directive changes the mapped state values only, a tampered copy is refused, and a URL on a private address is refused before any connection.

### Tests for User Story 4

- [X] T071 [P] [US4] Unit test the transform evaluation in `apps/api/plane/tests/unit/vault/test_transform_evaluation.py`: `remap_enum` changes only matched values; `rename_field`, `template` and `lookup` behave per `contracts/transform-directives.md`; `set_order` accepts `index * 1000` and refuses `__import__('os')`, attribute access, subscripts and comparisons; `call` uses built-in and declared helpers; nested declared helpers are refused; a type mismatch fails staging (FR-033 to FR-036)
- [X] T072 [P] [US4] Unit test migrate mode in `apps/api/plane/tests/unit/vault/test_migrate_mode.py`: identifiers are preserved; a conflicting identifier is refused before any write, with the count in `conflict_summary`; the requester must administer the target (FR-026); records not matched by a mapping are unchanged
- [X] T073 [P] [US4] Unit test restore-from-URL in `apps/api/plane/tests/unit/vault/test_restore_from_url.py`: `http`, `127.0.0.1` and a redirect from a public host to a private address are refused before any connection; the size cap and timeout hold; the same hash and decryption checks as an upload apply (FR-027, SC-005)
- [X] T074 [P] [US4] Contract test URL and migrate imports in `apps/api/plane/tests/contract/app/test_vault_url_import.py`: a valid URL import returns 202; an unsafe URL returns 400 `url_refused`; the eleventh start within an hour returns 429 `rate_limited`; migrate returns 403 for a non-admin of the target; the flag off returns 404

### Implementation for User Story 4

- [X] T075 [US4] Implement the rate limiter in `apps/api/plane/utils/vault/rate_limit.py`: 10 URL import starts per workspace per hour, using a Redis TTL window through `django-redis` (R-13)
- [X] T076 [US4] Add the transform evaluator to `apps/api/plane/utils/vault/transforms.py`: apply directives in declared order over every record; table-driven `remap_enum`, `rename_field`, `template` and `lookup`; `set_order` and `call` evaluated over the AST allowlist, with built-in helpers `slugify`, `now` and `uuid` and declared helpers; type checks. Depends on T016.
- [X] T077 [US4] Add migrate mode to `apps/api/plane/utils/vault/importer.py`: write into the existing target and keep the archive's identifiers; run the conflict check before any write (FR-025); apply transforms during staging; check that the requester administers the target (FR-026). Depends on T062, T064 and T076.
- [X] T078 [US4] Add restore-from-URL to `apps/api/plane/utils/vault/importer.py`: fetch through `egress.fetch` with the size cap and timeout, then run the same checks as an upload (FR-012, FR-013). Depends on T046 and T077.
- [X] T079 [US4] Extend `apps/api/plane/app/views/vault/imports.py` with the JSON `source: url` path: check the rate limit (T075), return 429 `rate_limited` and 400 `url_refused`, and accept a submitted KEK for cross-instance imports (submission path only; the handover mechanism is an Identity and Infra dependency, see Notes). Depends on T078.
- [X] T080 [US4] Extend `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/import-panel.tsx` with migrate mode (target chosen from workspaces the user administers), a URL source field, and the `member_summary` (added, invited, skipped, capped) and conflict count display

**Checkpoint**: All user stories should now be independently functional.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the release gates in the plan

- [X] T081 [P] Contract test that the flag-off state holds across all endpoints, and that every beat task and import task is a no-op when the flag is off (FR-041) in `apps/api/plane/tests/contract/app/test_vault_flag_off.py`
- [X] T082 [P] Secret-leakage test in `apps/api/plane/tests/unit/vault/test_secret_leakage.py`: scan API responses, webhook payloads, activity `detail` and error messages for keys, credentials, wrapped keys and presigned URLs (FR-009, FR-018)
- [X] T083 [P] End-to-end smoke test in `apps/api/plane/tests/smoke/test_vault_smoke.py`: export, download and clone with the flag on
- [X] T084 [P] Add the English strings for the Vault web UI to `packages/i18n/src/locales/en/`, translate the other locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T085 [P] Check the copyright header on every new `.py`, `.ts` and `.tsx` file, following `COPYRIGHT_CHECK.md`
- [X] T086 Confirm the migration gate: `uv run python manage.py makemigrations --check` passes in `apps/api`, and `apps/api/migrations_lockfile.txt` matches the migration graph
- [X] T087 Run `uv run ruff check .` in `apps/api` and `pnpm check` for the touched web packages, and fix findings
- [X] T088 Run the quickstart scenarios S1 to S5 in `specs/001-vault-workspace-export/quickstart.md` in the test stack and record the results in the implementation report
- [X] T089 Security review pass: confirm that `set_order` and `call` accept only the allowlisted grammar; that every customer-supplied address uses the pinned fetch; and that the S3 DNS residual gap (research R-07) is documented for Security review before Cloud GA

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3+)**: Depend on Foundational. US1 is the MVP. US2 reuses the export engine (T026). US3 reuses the export engine and the crypto. US4 extends the import pipeline from US3.
- **Polish (Phase 7)**: Depends on the stories that it covers.

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No dependency on other stories.
- **US2 (P2)**: Starts after Foundational and T026 (export engine). Its backup run uses that export task.
- **US3 (P2)**: Starts after Foundational. Clone uses the same export archive format, and does not depend on US2.
- **US4 (P3)**: Starts after US3, because migrate and URL import extend the import pipeline (T062, T064, T077).

### Within Each User Story

- Tests come first, and they must fail before their implementation.
- Models before services, services before views, views before the web UI.
- The story is complete before the next priority starts.

### Parallel Opportunities

- Setup: T002 and T003 run in parallel.
- Foundational: the tests T004 to T008 run in parallel, and so do the modules T013 to T017. The models (T009 to T012) run in order because they share one file.
- Each story: all test tasks marked [P] run in parallel, and so do the marked implementation tasks in different files.
- Across stories: once Foundational is done, US1, US2 and US3 can be staffed in parallel. US2 waits for T026, and US4 waits for US3.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "T019 Unit test live-only export queries in apps/api/plane/tests/unit/vault/test_entity_writer.py"
Task: "T020 Unit test manual export limit in apps/api/plane/tests/unit/vault/test_export_limit.py"
Task: "T021 Unit test export task in apps/api/plane/tests/unit/bg_tasks/test_vault_export.py"
Task: "T022 Unit test webhook payload in apps/api/plane/tests/unit/bg_tasks/test_vault_webhook.py"
Task: "T023 Contract test export API in apps/api/plane/tests/contract/app/test_vault_exports.py"

# Independent modules for User Story 1 together:
Task: "T024 Workspace KEK in apps/api/plane/utils/vault/keys.py"
Task: "T025 Chunked live-only writer in apps/api/plane/utils/vault/entity_writer.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: run the S1 scenario in quickstart.md.
5. Keep the flag off by default and enable it per deployment.

### Incremental Delivery

1. Setup and Foundational give the foundation.
2. US1 gives secure export and download (MVP, matching Appendix D Phases 0 and 1).
3. US2 adds scheduled backups and the egress guard (Phase 2).
4. US3 adds clone (Phases 3 and 4, clone part).
5. US4 adds migrate, transforms and restore-from-URL (Phases 3 and 4, migrate part; Phase 5).

---

## Notes

### Decisions taken while generating these tasks

1. **Tests are included.** AGENTS.md requires unit tests for every feature, and plan.md and quickstart.md name the suites. Tests come before implementation in each phase.
2. **One new field for the key handover.** research R-14 needs a one-time handover slot, but `data-model.md` has no field for it. T009 adds the nullable `workspace_key_handed_over_at` to `VaultExportJob`. `data-model.md` must be updated to match when T009 is implemented.
3. **Staging is in object storage, not staging tables.** research R-11 says "staging tables keyed by job", but `data-model.md` has no staging entity. T063 stages NDJSON under a per-job prefix in the Vault bucket. The job status still controls visibility, so FR-028 holds. The planning owner should confirm this change to R-11.
4. **The transform validator is in Foundational; the evaluator is in US4.** The validator (T016) refuses invalid directives before any write. Putting it in the foundation means US3 clone is safe to ship without depending on US4. The evaluator (T076) comes with US4.
5. **The egress guard is built in US2.** US2 is the first consumer (plan delivery step 3). US4 reuses it through `egress.fetch` (T046, T078).
6. **Custom roles are refused until the Grants model exists** (research R-12). US3 tests cover the refusal and the `RoleWriter` interface, not writes.
7. **New helper modules not listed in plan.md:** `utils/vault/keys.py` (T024), `utils/vault/schedules.py` (T048), `utils/vault/rate_limit.py` (T075) and `views/vault/imports.py`. They follow the plan's layout.

### Open items that are not tasks

- Identity review of the download-link change (FR-007). This is a review gate, not an implementation task.
- Compliance decision on deletion versus archive retention (spec Assumptions). It must be decided before Cloud GA.
- Mechanism for cross-instance key handover. This is an Identity and Infra dependency. T079 only builds the submission path.
- The S3 DNS residual gap in the egress guard. T089 flags it for Security review.
- Customer-managed keys are out of scope for v1.

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Commit after each task or logical group. Commit migrations together with `apps/api/migrations_lockfile.txt`.
- Stop at any checkpoint to validate the story independently.

### Decisions taken while implementing

- T036/T037 (web): the route is gated on `vault_enabled` in the instance config, which `apps/api/plane/license/api/views/instance.py` reads from `VAULT_ENABLED` (`"1"` means on). When the flag is off the page redirects to general settings and the nav and Power-K entries are hidden. Non-admin members can open the page and see and download only their own jobs (the server enforces this). Only admins can start an export.
- T037 (web): the list is polled every 3 seconds only while a job is running. Download links are requested per click, opened once, and never stored in the store, the browser, or the job record.
- T038 (web): the `export` flag is a separate toggle, shown only when `vault_enabled` is on. It is sent on create and update regardless of the all or individual event choice, so existing webhooks keep `export = false`.
- T036 (web): `apps/web` had no test runner. `vitest` (catalog version) is added as a devDependency with a `test` script and `vitest.config.ts`, matching `packages/services`.

### Decisions taken while implementing

- **T003, views package:** `apps/api/plane/app/views/vault/__init__.py` is not created. The sibling view packages (`plane/app/views/*`) have no `__init__.py`, so the rule "only where siblings use it" excludes it. `plane/utils/vault/__init__.py` is created because the utils siblings have one.
- **T009, archive deletion field:** `VaultArchive.deleted_at` is inherited from `BaseModel` (soft delete) and is not redeclared. `data-model.md` is updated to say so, together with the handover field from decision 2.
- **T002, redirect cap:** the spec gives no value, so `VAULT_MAX_REDIRECTS = 3`. `VAULT_EGRESS_ALLOWLIST` is parsed into network objects at startup, and a malformed entry stops startup rather than being ignored.
- **T015, content hash input:** each entity digest enters the hash as its raw 32-byte SHA-256 (decoded from the manifest hex), not as hex text. The header carries `archive_id` in plaintext because it is the associated data of every chunk. Records are framed one per chunk.
- **T017, activity detail:** keys outside the allowlist, and values that fail their rule, are dropped before the row is written. They are never echoed in logs. Only short lowercase reason codes, counts and sizes pass.
- **T016, directive details:** `call` arguments must be strings or numbers. Built-in helpers are checked for arity. A declared helper may not reuse a built-in name. Literal text such as `%s` is allowed in `format`, because only `{n}` placeholders are interpreted.
- **T013 to T018, shared error type:** the domain modules raise `VaultError(code, reason)` from `plane/utils/vault/errors.py`, so the API layer can map stable codes. The flag gate raises `NotFound` before any authentication check.
- **T012, test-stack keys:** `docker-compose-test.yml` uses fixed test-only values for `VAULT_MASTER_KEY` and `VAULT_RECOVERY_KEY`, with the flag defaulting to `0`. These values are not secrets. Operators must set real keys elsewhere.
- **T009, nullability:** `VaultExportJob.lease_expires_at` and `failure_reason` are nullable. `VaultImportJob.requested_by` is non-null and cascades on user deletion, as `data-model.md` requires.
- **US1 backend, chunk unit:** a chunk is one encrypted frame of whole NDJSON lines of at most `VAULT_CHUNK_SIZE_BYTES`. A single record larger than the limit is alone in its frame. Each frame is one archive record. This refines "records are framed one per chunk" in the entry above.
- **US1 backend, attachments:** only live, uploaded assets are exported. Their bytes go to `attachments/<id>`, and their metadata (path, size, sha256, entity reference) goes to the encrypted entry `attachments/index.ndjson`. The manifest's `attachments.manifest_file` names that entry. The index is not part of `content_hash`, because the AES-GCM tags protect it. Entity references to deleted records are cleared, as the spec says.
- **US1 backend, empty entries:** an empty entity or an empty attachment is written as one empty encrypted chunk, so every manifest entry exists in the archive.
- **US1 backend, manifest instance:** `source.instance` is `self-managed` or `cloud`, taken from `IS_SELF_MANAGED`. No instance id setting exists.
- **US1 backend, export.completed payload (T033):** the contract's `job` and `archive` fields are added to the existing webhook envelope. The envelope keeps `webhook_id` and `workspace_slug`, and `data` and `activity` are omitted for this event only.
- **US1 backend, T034:** `WebhookSerializer` already uses `fields = "__all__"`, so `export` is writable on create and update. Only the explicit field tuples of the webhook views needed `export` added.
- **US1 backend, list visibility:** the export list is paginated like the exporter. Admins see every job. Non-admins see only jobs they requested, so a member with no requests gets an empty 200 rather than the 403 in the authorization matrix. Detail and download stay 403 for anyone who is neither admin nor requester.
- **US1 backend, anonymous and refused downloads:** each refused download attempt is logged, with the actor empty when the caller is anonymous and reason `unauthenticated`. Attempts are logged only when the job exists in the workspace.
- **US1 backend, codes beyond the contract:** `not_found` (admin asks for an unknown job), `unauthorized` (401 body), `link_unavailable` (503 when signing fails) and `enqueue_failed` (503, the job is marked failed at once so it does not hold the limit until its lease expires). Failure reasons are `lease_expired`, `workspace_deleted`, `key_unavailable`, `storage_unavailable` and `export_failed`.
- **US1 backend, cancellation log:** `VaultActivityLog` has no cancelled action, so a job cancelled because its workspace was deleted writes `export_failed` with reason `workspace_deleted`.
- **US1 backend, crash leftovers:** a worker that dies mid-run does not run the failure cleanup, so its chunk objects under `vault/<workspace>/<job>/chunks/` stay in the bucket. The sweeper does not remove them yet. Remove them with the US2 retention work (T052) or add a prefix sweep there. Follow-up for the planning owner.
- **US1 backend, helper modules:** `utils/vault/storage.py` wraps the existing `S3Storage` on the same bucket under the `vault/` prefix, with no ACL, and raises errors instead of returning False. `utils/vault/export_jobs.py` holds the start, lease and sweep logic. `views/vault/common.py` holds the shared error and refusal helpers. None of these is listed in plan.md, but they follow its layout.
- T053/T054 (web): `GET /backup-schedule/` and the `PUT` response are assumed to return the schedule with an embedded `destination` (or null) and `last_run`, and GET returns `null` when no schedule exists. The contract has no destination list endpoint, so this is the only way the form learns the saved destination. The API agent must match this shape.
- T053/T054 (web): the credential shape is assumed to be `{ access_key_id, secret_access_key }` for `s3_compatible` and `gcs`, and `{ token }` for `https`. The API serializer must accept these keys.
- T054 (web): a destination is saved first (POST or PATCH) and linked to the schedule when the schedule is saved. Removing a destination that the saved schedule references sends `detach=true`. No confirmation dialog is shown. Only admins see the backup panel, and it is mounted under the export panel.
- T054 (web): the API error message is never shown. Only the stable codes (`invalid_cron`, `invalid_retention`, `destination_unreachable`, `destination_refused`, `egress_blocked`) map to i18n keys, and anything else falls back to a generic message.

- **T039, cron rules:** A five-field cron accepts `*`, numbers, ranges, lists and steps. Names (`MON`) are refused. Day of week is 0 to 6. The schedule runs in UTC. `CrontabSchedule` receives the five field values as text.
- **T045 and T046, egress reuse:** The pinned connection is `plane/utils/url_security.pinned_fetch` (its `PinnedIPAdapter`), not a second adapter. `plane/utils/vault/egress.py` adds the Vault rules: https on every hop, no credentials in the URL, the operator allowlist as the only exception, and a manual redirect loop capped by `VAULT_MAX_REDIRECTS` (3). Resolver refusals become `egress_blocked` with category text only.
- **T047, stable codes beyond the contract:** `invalid_destination` and `invalid_credential` (400), `invalid_request` (400, shape errors on the schedule), `destination_in_use` (409, a referenced destination without `detach=true`), `not_found` (404). `write_denied` means the credential refused a write (401, 403, AccessDenied). `destination_refused` covers other remote refusals, and `destination_unreachable` covers network failures.
- **T047, HTTPS destinations:** `endpoint` is a base URL. Archives go to `<endpoint>/plane-vault/<workspace id>/<archive id>.vault` with the token as a bearer token. The write check PUTs a probe under `plane-vault/_write-check/` and then deletes it best-effort. S3 and GCS checks use the same probe. GCS uses region `auto` and path-style addressing.
- **T047, failed checks:** A failed check on create or PATCH saves nothing, and the row is untouched. A failed re-check of a saved destination (on every schedule save) sets `last_error_code` and clears `verified_at`. A failed delivery also sets `last_error_code` on the destination.
- **T047, destination delete:** DELETE is a hard delete, so the stored credential is removed. Retention cannot reach remote copies delivered to a deleted or detached destination. The admin must remove those copies in their own storage. The schedule's destination is set to null on detach.
- **T049, validation split:** Serializers check shape only. `utils/vault/schedules.py` and `utils/vault/destinations.py` check the rules and raise the stable codes. A shape error on `cron_expression` maps to `invalid_cron`, and one on `retention_days` maps to `invalid_retention`.
- **T048, beat entry:** One `PeriodicTask` per workspace, named `vault-backup-<workspace id>`. It runs `run_scheduled_backup` with the schedule id as its only kwarg. Deactivating sets `enabled` to false. `delete_schedule` removes the row and its entry. The contract has no schedule delete endpoint, so none is exposed.
- **T052, migration 0127:** `VaultArchive` gains `delivered_destination` (FK, nullable) and `delivered_object_key`. Retention needs both to delete the remote copy (FR-022). `data-model.md` is updated to match. The lockfile is regenerated by `makemigrations`.
- **T051, overlap:** A run overlaps when an earlier run is `running` or `delivering` and started within the 6-hour lease. The skipped run gets a row and a `backup_run` entry with reason `overlap`. The 5-minute sweeper fails stuck runs with reason `lease_expired`, so a dead run cannot block its schedule for longer than the lease.
- **T051, delivery timing:** Attempt n starts at offset 0, 30 and 90 minutes after the run started. Attempt 1 is dispatched at once. Later attempts use the Celery `eta`. The third failure is final.
- **T051, failure notice:** No generic notification sender exists in `plane/bgtasks`. `send_failure_notice` uses the instance email configuration in the same way as `send_webhook_deactivation_email`. It sends plain text to active workspace admins, with a reason code and no link. It runs on export failures and on delivery failures.
- **T051, webhook side effect:** A scheduled export also emits `export.completed`, because `run_export_job` emits it for every completed job. The spec does not say either way.
- **T052, retention order:** Remote copy first, then the Vault copy, then `deleted_at`. A failure at either step keeps the archive live for the next daily run. Archives with no `retention_until` (manual exports) are never touched.
- **T052, US1 crash leftovers (closed):** The daily retention run removes the `vault/<workspace>/<job>/` prefix of each job that its lease failed in the last two days. Jobs that failed earlier than that are not swept.
- **T050, schedule PUT:** The destination write check runs on every schedule save (FR-017). When `retention_days` is omitted, `VAULT_DEFAULT_RETENTION_DAYS` applies.

- **US3 backend, validate before records (T055, T062):** `validate_archive` reads the header and the manifest only. It checks the manifest schema and hash (FR-012) and the directives, and refuses custom roles, all before any entity record is read. Entity digests and record counts are verified in the stage step, which writes only encrypted staging objects. A mismatch there is `hash_mismatch`, and it always happens before promote.
- **US3 backend, key codes (T062):** a missing key is `key_required` (403). A key that does not open the archive is `key_mismatch` (403). This includes a tampered wrapped DEK, which cannot be told apart from a wrong key. `decryption_failed` (400) means the DEK opened but the manifest or a chunk failed to authenticate. Recovery is allowed only for instance admins (`InstanceAdmin`, role 15 or higher), decided by the view. It is not a workspace-admin right.
- **US3 backend, recovery audit (T056, T062):** the recovery use is logged once, in the URL workspace, by the view's validate call (`audit=True`). The task validates again with `audit=False`. The source workspace is not logged, because the manifest cannot be read until the DEK is unwrapped.
- **US3 backend, submitted key (T067, T069):** the key is sealed under `VAULT_MASTER_KEY` with the job id as associated data. Only that ciphertext is passed to the task message, with the workspace name and the recovery flag. The plaintext key is never queued or stored.
- **US3 backend, job target and result (T069, migration 0128):** `target_workspace` is the URL workspace for clone, because the clone workspace does not exist until promote. The clone's workspace is recorded in the new nullable `result_workspace`, set in the promote transaction. Import activity is written to the URL workspace. `data-model.md` is updated.
- **US3 backend, refusals (T069):** every refused POST writes `import_failed` with outcome `refused` and a reason code. New codes beyond the contract: `mode_not_supported` (400, migrate is US4), `workspace_creation_disabled` (403), `invalid_request` (400), `enqueue_failed` (503), `key_unavailable` and `storage_unavailable` (503). GET returns a generic 403 unless the caller requested the job or administers its target.
- **US3 backend, handover (T068):** the slot is claimed with a conditional update, so two concurrent calls cannot both receive the key. The key is unwrapped before the claim, so a failed unwrap does not use up the slot. Handover writes no activity entry, because it is not in the action list.
- **US3 backend, staging (T063):** staged chunks are re-encrypted under the archive DEK with `staged/<entry>` as associated data, under `vault/<context workspace>/imports/<job>/staging/`. The DEK exists only inside the task, so staging needs no stored key. The uploaded archive is deleted in the task's `finally` block.
- **US3 backend, clone gap, projects and states (T066):** the archive format has no project, state or label records, but issues reference projects and states. The clone creates one stub project per source project id (`Imported project N`, identifier `IMPn`), leaves issue `state` null, and creates no ProjectMember rows or default seed data. SC-003 fidelity for projects, states and labels is therefore not met. This needs an archive schema change, which is a planning decision.
- **US3 backend, comments and pages (T066):** a comment whose issue is not in the archive is not written, because the exporter already cleared that reference and an issue is required. An actor or owner who is not a platform user is replaced by the importer. Pages are not linked to a project.
- **US3 backend, members (T064):** members are matched by email only, because the archive has no SSO subject. The cap is the importer's role. For clone that is ADMIN, so `capped` is always 0 for a clone. The importer's own record is `skipped` and keeps the importer's role. Each archived member with a valid, non-repeated email gets a `VaultMemberReference` row. Invalid or repeated emails are only counted as skipped.
- **US3 backend, attachments (T065):** a clone writes each attachment under the new workspace id by replacing the source prefix, so the source's objects are never overwritten (FR-024). A path outside the source workspace is refused as `invalid_archive`. The size and sha256 are checked against the index before any write. `FileAsset.entity_type` is not set.
- **US3 backend, invitations (T066):** sent after commit with `workspace_invitation.delay`, using `WEB_URL` as the site. A send failure is logged and does not undo the import.
- **US3 backend, crash leftovers for imports (T067):** no lease or sweeper covers import jobs, so a worker that dies leaves the job in `validating`, `staging` or `promoting`, and its archive stays in the bucket. Follow-up for the planning owner, the same as the export follow-up.
- **US3 backend, not built:** migrate mode and restore-from-URL (US4). Validate, stage and promote are separate functions with the same inputs, so a migrate promote can be added without changing them.
- **US3 backend, migration gate:** `makemigrations db -n vault_import_result` produced `0128_vault_import_result.py`, which has no copyright header, like its sibling `0127`. The lockfile changed only by the new entry. Migrations are excluded from ruff.
- **T070 (web), clone panel scope:** the panel covers clone only. `mode` is sent as `clone`, and migrate and URL fields are left to T080. The panel is mounted inside the existing admin-only block on the vault page, below the backup panel.
- **T070 (web), key handling:** the key is a password input with `autoComplete="off"`. It is cleared from the form before the request is sent, so a refused import needs the key entered again. The key is not kept in the store, the browser storage or the status view.
- **T070 (web), status polling:** the status is polled every 3 seconds only while the job is `validating`, `staging` or `promoting`. The panel shows only the job it started, so an older job in the store is never shown as the current one.
- **T070 (web), conflict count:** `conflict_summary` is a JSON dict, and the panel shows the sum of its values as the count of conflicting identifiers. The API's dict shape is not fixed by the spec, so this should be confirmed when T080 adds migrate.
- **T070 (web), shared types:** the import types (`TVaultImportJob`, `TVaultImportStartResponse`, and the mode and status unions) are added to `packages/types/src/vault.ts`. `@plane/types` reads from its built `dist`, so `pnpm build` in `packages/types` was needed before `check:types` could see them.
- **T070 (web), error messages:** import error codes map to keys through `import-error-message.ts`, with a generic fallback. The panel does not show the API message, which matches the backup panel.
- **T070 (web), no result link:** a completed clone shows its status only. The new workspace slug (`result_workspace_slug`) is returned but not linked yet.

- **US4 backend, rate limit (T075):** the counter is `django.core.cache` (django-redis in every deployment): `add` sets the one-hour TTL on the first start, and `incr` is atomic. Every URL start request counts, including one refused later, so the limit also protects the DNS lookups. Tests use a local memory cache, so they need no Redis.
- **US4 backend, URL checks in the request, download in the task (T079):** the view checks the shape, the rate limit and the address (`egress.validate_https_url`) before any job is created. The download, the hash and decryption checks and the promote run in the task, through `fetch_archive_from_url` and the same stages as an upload. A URL import's key, conflict and archive refusals are therefore recorded on the job (`failed`), not returned in the 202 path. A refused address returns 400 `url_refused` at once.
- **US4 backend, restore activity and limits (T078):** `restore_from_url` is written once per fetch, with `size_bytes` on success or `reason` on failure. The URL is never written. The size cap (`VAULT_URL_IMPORT_MAX_BYTES`, default 1 GiB) is checked against `Content-Length` and while streaming. The timeout is `VAULT_URL_IMPORT_TIMEOUT_SECONDS` (default 60). Both are new settings in `plane/settings/common.py`. Any transport failure, non-200 status or oversize download is `url_refused`.
- **US4 backend, migrate authority (T077, FR-026):** the POST gate already requires an admin of the URL workspace, which is the target, so a non-admin gets 403 before any body is read. The task checks it again with `ensure_target_admin`, because the admin can change between the request and the task. A migrate still needs the workspace key or the recovery right to decrypt, the same rule as a clone.
- **US4 backend, identifier conflicts (T077, FR-025):** a conflict is any existing row with the archive's identifier, in any workspace, because primary keys are global. The check covers projects (every project id an issue or comment refers to), issues, pages, comments and attachments. It runs in staging, before any workspace write and before the member rows are written. The count is stored on the job in `conflict_summary` as `{conflicts, by_entity}`. For an upload, the view repeats the check before the archive is stored and returns 400 `identifier_conflict` with `conflicts`. That view check reads the encrypted entity entries but does not check their digests. The task checks the digests and the clashes again.
- **US4 backend, migrate writes (T077):** the archive's ids are used for every row, including attachment file assets. Attachments go under the target workspace id, using the same path mapping as a clone. Projects are not archived, so each source project id becomes a stub project with that id, and its `IMPn` code skips codes the target already uses. A member who already has a membership or an invite in the target is skipped. The importer's own record is skipped, as in a clone. Records not matched by a mapping are unchanged.
- **US4 backend, comment conflicts (T077):** the upload pre-check counts a comment id even when its issue is not archived, so it can refuse one clash more than the write would have hit. This is conservative and is not corrected.
- **US4 backend, transforms (T076, T077):** the declared directives run during staging for clones and migrates alike, because they are part of the archive's processing. A clone behaves as before when the archive declares none. Each directive runs on every record of every entity, in declared order. Digests and counts are checked against the original bytes, not the transformed ones. A missing field leaves the record unchanged. A type mismatch, a division by zero or a non-finite result fails the import as `invalid_directive`, with the directive index and no value. A `rename_field` into an existing field is left unchanged.
- **US4 backend, call and helpers (T076):** arguments to `call` are literals, as the validator enforces, so a record field cannot feed `slugify`. A declared helper runs its directives over a scratch record whose inputs are `arg0`, `arg1` and so on, and its result is read from `result`. The contract does not define this, so the planning owner should confirm it.
- **US4 backend, lookup gap (T076):** `lookup` reads a dotted path in the same record only. The contract also allows "a referenced entity by ID", which needs an index across entities. It is not built, so it is an open item.
- **US4 backend, expression evaluation (T076, FR-035):** `set_order` expressions are re-checked against the allowlist before evaluation, parsed once with `ast.parse(mode="eval")`, and walked node by node. `eval` and `exec` are not used. The security boundary is noted in the module docstring, and the Security review (T089) should cover it.
- **US4 backend, error plumbing:** `VaultError` has an optional `conflicts` count. `VaultAPIError` takes extra fields, which are set after DRF builds `detail`, because DRF would turn a count into a string. Two stable codes are new: `rate_limited` (429) and `url_refused` (400).
- **US4 backend, US3 test change (T079):** `test_migrate_by_an_admin_is_not_available_in_this_release` asserted the US3 placeholder refusal. It is now `test_migrate_by_an_admin_into_a_clean_target_is_accepted`, which expects 202.
- **US4 backend, not done:** the key handover mechanism stays out of scope (T079 builds the submission path only). The S3 residual gap is left to T089.
- **T080 (web), conflict summary shape:** the API returns `conflict_summary` as `{conflicts, by_entity}`, not a flat count map. The T070 panel summed every value, which was wrong. `TVaultImportConflictSummary` is added to `packages/types`, and the panel shows `conflicts`. This corrects the open question in the T070 entry above.
- **T080 (web), migrate target:** the POST and status poll go to the chosen target's slug. The target list is the workspaces whose store role is admin (`IWorkspace.role`, from `/users/me/workspaces/`). Migrate is offered only when that list is non-empty. Clone still uses the workspace the panel is opened in.
- **T080 (web), key on URL imports:** the key field is shown for every import, because the server requires a key for every non-operator import and says so with `key_required`. The client cannot tell whether a key is needed, so it does not hide the field.
- **T080 (web), URL and key submission:** the URL path sends JSON through `startUrlImport` (service and store). The key is read into a local variable, cleared from the form, and not kept in the store.
- **T080 (web), failure reason and conflict count:** a failed job's `failure_reason` is an error code, so it is shown through the same message map as refusals, not raw. The `identifier_conflict` message takes a `count` variable, which is the refusal's `conflicts` or the job's conflict count.
- **T080 (web), error codes:** the map covers every code the import endpoints can return. Codes not listed fall back to the generic message.
- **T081, route enumeration:** the flag-off test reads `plane.app.urls.vault.urlpatterns` and tries every method each view declares, so a new route is covered without editing the test. Found a flag-off leak: `VaultExportDetailEndpoint` had no `get_permissions`, so an anonymous GET returned 401 instead of 404. Fixed by adding `[VaultFlagGate(), IsAuthenticated()]` in `plane/app/views/vault/exports.py`.
- **T081, beat and import tasks:** "every beat task" means the two Vault entries in `plane/celery.py`, plus the per-schedule task `run_scheduled_backup` and `deliver_backup_attempt`, which django-celery-beat fires. The test also covers the export and import tasks.
- **T082, sentinel forms:** each planted sentinel is searched for in literal, base64 and hex form. The download link and the one-time workspace key are the two intended exceptions. Each must appear in its own response, and the test asserts that, so the sweep is shown to see the value.
- **T083, storage:** the test stack has `test-minio` (`AWS_S3_ENDPOINT_URL`), so the smoke test uses the real `VaultStorage`, the presigned link and an HTTP GET of it. Only the Celery hand-off is run inline. Nothing is mocked. It uses the in-process Django client, not `plane_server`, because the link is fetched with `requests` against MinIO.
- **T085, copyright:** all 80 new Vault `.py`, `.ts` and `.tsx` files outside migrations carry the full `COPYRIGHT.txt` header. Checked with grep, because `addlicense` is not installed here. No file was changed for this task.
- **T084 (i18n), key set and placement:** 132 leaf keys sit under `workspace_settings.settings.vault` in `packages/i18n/src/locales/<lang>/workspace-settings.json`. The web code uses 100 distinct paths, including prefixes, and every one exists in `en`. The `backup.errors.*`, `import.errors.*` and status or kind enums are covered too. The earlier web agents' "New i18n keys" notes are not in this file, so the code was the only source.
- **T084 (i18n), English copy:** no UI copy spec exists, so the English values were written from the key paths and their call sites. They need a product review before release.
- **T084 (i18n), review status:** the 21 non-English locales are AI-drafted under the translate skill and have no native review. Per the skill's update workflow they should be treated as `machine_translated` until native review, and a follow-up should cover that review.
- **T084 (i18n), Latin terms:** "Vault" stays Latin in every locale, like other Plane feature names (Intake, Sticky). "cron" and "UTC" stay Latin as code tokens. "Bucket" is "Корзина" in ru and "Кошик" in ua per the skill, and stays Latin in bg.
- **T084 (i18n), plurals:** the three plural keys (`backup.runs.attempts`, `import.conflicts.count`, `import.errors.identifier_conflict`) emit every CLDR form for the locale. Single-form locales (ja, ko, zh-CN, zh-TW, id, vi-VN, tr-TR, ka-ge) emit `one` and `other` with the same text, per the project convention. The Slavic forms use the case rules in the skill.
- **T084 (i18n), register:** formal "you" per locale: Sie (de), vous (fr), usted (es), Lei (it), você (pt-BR), u (nl), Anda (id), impersonal forms (pl, cs, sk, ro), formal Вы-form imperatives (ru), ви (ua), plural verbs (bg), です・ます (ja), 합니다체 (ko), 您 (zh), siz (tr-TR), bạn (vi-VN). Georgian uses the plural form.
- **T084 (checks):** `pnpm --filter=@plane/i18n sync:check` and `check:sync` (the `--ci` script) both exit 0 with 4,071 keys at 100%. `check:types` (regenerates the key union) and `pnpm exec oxfmt --check` on the locale files also pass. `check:lint` passes with 3 warnings in files this task does not touch.

## Implementation report

Phase 7 gates (T086 to T089), run in the Docker test stack unless noted.

### Gates

- **T086 PASS.** `docker compose -f docker-compose-test.yml run --rm --build api-tests uv run python manage.py makemigrations --check --dry-run` printed "No changes detected", exit 0. Strict mode (no `--lockfile-warn-only`) also compares `migrations_lockfile.txt` with the graph, so the lockfile matches. Nothing was regenerated or hand-edited.
- **T087 PASS.** `docker compose -f docker-compose-test.yml run --rm api-tests uv run ruff check .`: "All checks passed!". `pnpm turbo run check --filter=web --filter=@plane/i18n --filter=@plane/types --filter=@plane/constants`: 21 of 21 tasks successful (format, lint, types). `oxlint` reports 3 warnings in touched web files (`settings/helper.ts:44`, `power-k/.../workspace-settings-menu.tsx:39`, `web-hooks/create-webhook-modal.tsx:73`). All three sit on lines this branch did not add, so they were left alone; they are inside the package's `--max-warnings` budget.
- **T088 PASS (automated coverage; no live run).** Vault unit `pytest -m unit -k vault --create-db`: 353 passed, 0 failed. Contract `pytest -m contract -k vault --create-db`: 72 passed, 0 failed. Smoke `pytest -m smoke -k vault --create-db`: 1 passed, 0 failed. Counts are after the T089 fix below. Results per scenario:
  - S1 PASS (automated): export start 202 and 409, download-link 200/403/401, activity log, `export.completed` webhook, and re-minting a link for a completed job, covered by `contract/app/test_vault_exports.py`, `smoke/test_vault_smoke.py` and `unit/bg_tasks/test_vault_webhook.py`.
  - S2 PASS (automated): private-address destination refused, credential never returned, PeriodicTask crontab, overlapping run skipped, retries at 0/30/90 minutes, retention removal. Covered by `unit/vault/test_destinations.py`, `contract/app/test_vault_schedules.py`, `unit/bg_tasks/test_vault_backup.py` and `unit/bg_tasks/test_vault_retention.py`.
  - S3 PASS (automated): clone round trip in the smoke test; `custom_roles_unsupported`, decryption and hash failures before writes; forced promote failure leaves no content (`unit/bg_tasks/test_vault_import.py`).
  - S4 PASS (automated): identifier conflict, `remap_enum`, `__import__` refusal, non-admin 403, http, loopback and redirect refusals, valid URL import, 429 on the 11th start (`unit/vault/test_restore_from_url.py`, `unit/vault/test_rate_limit.py`, `contract/app/test_vault_url_import.py`, `contract/app/test_vault_imports.py`).
  - S5 PASS (automated): flag off returns 404 and beat tasks are no-ops (`contract/app/test_vault_flag_off.py`); `recovery_key_used` logged (`unit/vault/test_recovery_key.py`); a soft-deleted workspace before the run cancels the job, which is the archived-workspace case and assumes archived maps to soft-deleted (`unit/bg_tasks/test_vault_export.py`); the second concurrent export gets 409; the expired lease is swept (`unit/vault/test_export_limit.py`).
  - NOT RUN: the quickstart "Web check" (browser UI: admin download, member and guest visibility, credential not redisplayed, status list). No browser or full dev stack was run here.
  - NOT RUN: a live dev-stack manual run with real Celery beat and workers. The test stack mocks Celery `delay` and runs tasks in-process.
- **T089 PASS, with one fix and one open residual gap.** See the verdicts below.

### Security review (T089)

- **(a) Expression and helper grammar: PASS.** `validate_set_order_expr` (`apps/api/plane/utils/vault/transforms.py`) uses `ast.parse(mode="eval")` and walks the tree. It accepts only `BinOp` with Add, Sub, Mult, FloorDiv or Mod; `UnaryOp` with USub; `Constant` of type int or float (bool and complex are rejected); and `Name` matching an identifier, which at evaluation resolves only to `index` or a numeric record field. Everything else is refused. `_evaluate` handles the same node types and nothing else. There is no `eval`, `exec`, `__import__`, `getattr` or dynamic import on this path. `call` accepts the three built-ins with arity checks, plus declared helpers. Declared helpers are capped at 50 directives, may use only the six directives, and may not call other declared helpers.
  - **Defect found and fixed:** an expression that parsed but was deeper than the recursion limit (for example 3000 chained `+`) raised an uncaught `RecursionError` inside `_check_expression_node`. Only the parse was wrapped, so the refusal path was bypassed. The expression length was also unbounded. **Fix** in `transforms.py`: `MAX_EXPRESSION_LENGTH = 256`, a length refusal, and the `RecursionError` catch now covers the tree check as well as the parse. The new cases are in `apps/api/plane/tests/unit/vault/test_transform_validation.py`, `test_set_order_refuses_deep_or_long_expressions_with_invalid_directive`, which failed before the fix and passes after. `contracts/transform-directives.md` does not yet mention the 256-character cap, which is an open doc item.
- **(b) Customer-supplied addresses: PASS, except S3 and GCS (documented residual gap).** The network call sites are:
  - HTTPS destination writes and reads: `destinations._https_request` → `egress.fetch` → `url_security.pinned_fetch`, which pins the IP and uses `allow_redirects=False`. PASS.
  - Restore from URL: `importer.fetch_archive_from_url` → `egress.fetch`. PASS.
  - Export webhook (`export.completed`): `bgtasks/webhook_task.py` → `pinned_fetch`. PASS.
  - Destination endpoint validation for every type: `egress.validate_https_url` in `check_candidate`. PASS.
  - S3 and GCS destinations: boto3 (`destinations._s3_client`) connects with its own DNS and is not pinned. Residual gap R-07, documented below. Verdict: OPEN (documented gap), to be closed before Cloud GA.
  - Vault's own archive storage (`utils/vault/storage.py`) uses the repository S3 SDK against the operator-configured bucket. It is not customer-supplied, so it is out of scope.
  - No `requests`, `urllib`, `httpx` or socket call exists in the `bgtasks/vault_*` modules.
- **(c) S3 DNS residual gap (R-07): documented.** It is in the `destinations.py` module docstring, which now states it "must happen before Cloud GA". It is in `research.md` R-07 "Open risk", in the open items list in this file, and in this report. Mitigation for now is a proxy or network policy that pins S3 and GCS egress. Closing it needs a botocore connection pin, or routing those requests through the pinned path. Security review must sign off before Cloud GA.

### Fixes made in this gate

- `apps/api/plane/utils/vault/transforms.py`: expression length cap and `RecursionError` refusal in `validate_set_order_expr`, plus `MAX_EXPRESSION_LENGTH`. Reason: the T089 review found an uncaught exception on untrusted input.
- `apps/api/plane/tests/unit/vault/test_transform_validation.py`: regression cases for the above.
- `apps/api/plane/utils/vault/destinations.py`: docstring only, naming the Cloud GA deadline for the S3 gap.

Nothing was committed, pushed or branched.
