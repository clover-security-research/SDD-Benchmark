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

- [ ] T001 Document the Vault variables `VAULT_ENABLED`, `VAULT_MASTER_KEY`, `VAULT_RECOVERY_KEY` and `VAULT_EGRESS_ALLOWLIST` in `apps/api/.env.example` and in the test stack environment of `docker-compose-test.yml` (test values per quickstart.md; the flag defaults off)
- [ ] T002 [P] Add the Vault settings to `apps/api/plane/settings/common.py`: the feature flag (default off, research R-06), the 6-hour export maximum duration, the 8 MiB chunk size, the 30-day default retention, the 10-per-hour URL import limit, the redirect cap, and `VAULT_EGRESS_ALLOWLIST` parsed from the environment (operator-only, FR-027)
- [ ] T003 [P] Create the package skeletons `apps/api/plane/utils/vault/__init__.py` and `apps/api/plane/app/views/vault/__init__.py` (with the copyright header, and only where sibling packages use `__init__.py`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, the flag gate, crypto, archive format, activity log and transform validation. These are required by every user story. No story work starts until this phase is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests for the foundation

- [ ] T004 [P] Unit test the flag in `apps/api/plane/tests/unit/vault/test_flags.py`: `vault_enabled()` is false when unset and true only when the setting is on
- [ ] T005 [P] Unit test the envelope encryption in `apps/api/plane/tests/unit/vault/test_crypto.py`: round trip; a chunk moved or reordered fails authentication (associated data binds archive, entry and chunk index); wrong key fails; the recovery wrapping decrypts; the recovery path fails closed when `VAULT_RECOVERY_KEY` is unset
- [ ] T006 [P] Unit test the archive format in `apps/api/plane/tests/unit/vault/test_archive_format.py`: manifest fields; the content hash follows the order and length-prefix rule in `contracts/archive-format.md`; an altered entity file, `processing` section or `helpers` section changes the hash; an unknown `schema_version` is refused
- [ ] T007 [P] Unit test the transform validator in `apps/api/plane/tests/unit/vault/test_transform_validation.py`: only the six directive names are accepted; schema checks (no extra keys, types, `table` at most 1,000 entries, `format` placeholders only, `path` at most 8 segments); `set_order` accepts only the AST node allowlist in `contracts/transform-directives.md`; declared helpers may not nest, may not do I/O, and are capped at 50 directives
- [ ] T008 [P] Unit test the activity writer in `apps/api/plane/tests/unit/vault/test_activity.py`: only the allowed `detail` keys are stored; no link, key, credential or archive content is ever written

### Models and migration

- [ ] T009 Create the models `VaultWorkspaceKey`, `VaultExportJob` and `VaultArchive` in `apps/api/plane/db/models/vault.py`, extending `BaseModel`, with the partial unique constraint for one running manual job per workspace (`data-model.md` `VaultExportJob`, Constraints). Constrained fields to implement: `data-model.md` `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.wrapped_kek`, `VaultWorkspaceKey.key_version`, `VaultExportJob.kind`, `VaultExportJob.status`, `VaultExportJob.requested_by`, `VaultExportJob.lease_expires_at`, `VaultExportJob.archive`, `VaultExportJob.failure_reason`, `VaultExportJob.backup_run`, `VaultArchive.content_hash`, `VaultArchive.storage_key`, `VaultArchive.wrapped_dek_workspace`, `VaultArchive.wrapped_dek_recovery`, `VaultArchive.retention_until`, `VaultArchive.deleted_at`. Also add `workspace_key_handed_over_at` (nullable datetime) to `VaultExportJob` for the one-time key handover (see Notes, decision 2).
- [ ] T010 Create the models `VaultBackupSchedule`, `VaultBackupRun` and `VaultDestination` in `apps/api/plane/db/models/vault.py`, after T009 in the same file. Constrained fields to implement: `data-model.md` `VaultBackupSchedule.workspace`, `VaultBackupSchedule.cron_expression`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.destination`, `VaultBackupSchedule.periodic_task`, `VaultBackupSchedule.last_run`, `VaultBackupSchedule.is_active`, `VaultBackupRun.status`, `VaultBackupRun.attempts`, `VaultBackupRun.next_attempt_at`, `VaultBackupRun.size_bytes`, `VaultBackupRun.failure_reason`, `VaultDestination.type`, `VaultDestination.endpoint`, `VaultDestination.bucket`, `VaultDestination.credential_encrypted`, `VaultDestination.verified_at`, `VaultDestination.last_error_code`.
- [ ] T011 Create the models `VaultImportJob`, `VaultMemberReference` and `VaultActivityLog` in `apps/api/plane/db/models/vault.py`, after T010 in the same file. Constrained fields to implement: `data-model.md` `VaultImportJob.mode`, `VaultImportJob.source_kind`, `VaultImportJob.source_url`, `VaultImportJob.status`, `VaultImportJob.failure_reason`, `VaultImportJob.member_summary`, `VaultImportJob.conflict_summary`, `VaultMemberReference.identifier_type`, `VaultMemberReference.identifier`, `VaultMemberReference.applied_role`, `VaultMemberReference.outcome`, `VaultActivityLog.actor`, `VaultActivityLog.action`, `VaultActivityLog.outcome`, `VaultActivityLog.job_reference`, `VaultActivityLog.detail`.
- [ ] T012 Add the `export` boolean (default false) to `Webhook` in `apps/api/plane/db/models/webhook.py`, register the Vault models in `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n vault_initial` in `apps/api` and commit the migration in `apps/api/plane/db/migrations/` together with `apps/api/migrations_lockfile.txt`

### Shared domain modules

- [ ] T013 [P] Implement the flag in `apps/api/plane/utils/vault/flags.py`: `vault_enabled()` reads the setting from T002
- [ ] T014 [P] Implement the envelope encryption in `apps/api/plane/utils/vault/crypto.py`: AES-256-GCM per-chunk encryption with random nonces and the associated data from `contracts/archive-format.md`; per-archive DEK; wrapping with the workspace KEK and with `VAULT_RECOVERY_KEY`; `VAULT_MASTER_KEY` wraps the stored KEK and destination credentials; fail closed when a key is unset
- [ ] T015 [P] Implement the archive format in `apps/api/plane/utils/vault/archive_format.py`: header, manifest, the `content_hash` computation in `contracts/archive-format.md`, bundle read and write, and the `schema_version` check
- [ ] T016 [P] Implement the transform validator in `apps/api/plane/utils/vault/transforms.py`: validation only, with the schema, AST allowlist for `set_order` and helper rules from `contracts/transform-directives.md`. The evaluator is added in US4 (T076).
- [ ] T017 [P] Implement the activity writer in `apps/api/plane/utils/vault/activity.py`, the only writer of `VaultActivityLog` (`data-model.md` `VaultActivityLog`), with a `detail` allowlist that rejects links, keys and credentials

### Access gate

- [ ] T018 Implement the access gate in `apps/api/plane/app/permissions/vault.py`: return 404 for every Vault endpoint when the flag is off; resolve the workspace from the URL; check admin role against the URL workspace, never the archive (FR-037)

**Checkpoint**: Foundation ready. Models, migration, flag, crypto, archive format, transform validation, activity log and access gate are in place. User story work can now begin.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a background export of the live workspace data. When it completes, an admin or the requester downloads an encrypted archive through a 10-minute link that is never stored. Each download attempt is logged, and an `export.completed` webhook is sent.

**Independent Test**: An admin starts an export on a workspace with known content and waits for completion. The archive decrypts with the workspace key and holds every live record and attachment, and no soft-deleted record. A non-admin member and an anonymous caller are refused, and each attempt appears in the activity log.

### Tests for User Story 1

- [ ] T019 [P] [US1] Unit test the live-only export queries in `apps/api/plane/tests/unit/vault/test_entity_writer.py`: soft-deleted records are excluded for every entity type, including comments and attachments; a live comment on a deleted issue is exported with that reference cleared
- [ ] T020 [P] [US1] Unit test the manual export limit in `apps/api/plane/tests/unit/vault/test_export_limit.py`: a second running manual job for the same workspace violates the partial unique constraint; an expired lease is marked failed before a new insert; scheduled jobs do not count against the limit (FR-039, FR-040)
- [ ] T021 [P] [US1] Unit test the export task in `apps/api/plane/tests/unit/bg_tasks/test_vault_export.py`: chunks are assembled into one archive only after all are written; a failed chunk write removes partial chunks, marks the job failed and issues no link; cancellation when the workspace is deleted or archived; `export_started`, `export_completed` and `export_failed` activity is written
- [ ] T022 [P] [US1] Unit test the webhook payload in `apps/api/plane/tests/unit/bg_tasks/test_vault_webhook.py`: the `export.completed` payload matches `contracts/webhook-events.md`; a deny-list check finds no download link, key, wrapped key, credential or endpoint; webhooks without the `export` flag receive nothing
- [ ] T023 [P] [US1] Contract test the export API in `apps/api/plane/tests/contract/app/test_vault_exports.py`: start returns 202, and a second start returns 409 `export_already_running`; status and list never include a link, storage key or workspace key; download links return 200 for an admin and for the requester, 403 with a generic body for a member and a guest, 401 for anonymous, and 409 `not_ready` before completion; each attempt is logged with no link; all endpoints return 404 when the flag is off

### Implementation for User Story 1

- [ ] T024 [P] [US1] Implement get-or-create of the workspace KEK in `apps/api/plane/utils/vault/keys.py`, stored on `VaultWorkspaceKey` and wrapped with `VAULT_MASTER_KEY` (never returned by any API)
- [ ] T025 [P] [US1] Implement the chunked live-only entity writer in `apps/api/plane/utils/vault/entity_writer.py` for issues, pages, comments, members, roles and attachments: soft-delete filter on every query (FR-002), chunks of at most 8 MiB sorted by primary key, and the reference clearing for live records that point to deleted ones
- [ ] T026 [US1] Implement the export task in `apps/api/plane/bgtasks/vault_export_task.py`: write chunk objects to the Vault bucket prefix, encrypt each chunk with `crypto.py`, finalize the archive with `archive_format.py` only after every chunk is assembled (FR-010), create the `VaultArchive`, set the job to `completed`, remove chunks on failure, and cancel when the workspace is deleted or archived. Depends on T024 and T025.
- [ ] T027 [US1] Create the export serializers in `apps/api/plane/app/serializers/vault.py`: job list and status items with the fields in `contracts/vault-api.md` (no link, storage key or workspace key), and the download-link response
- [ ] T028 [US1] Implement the start-export view in `apps/api/plane/app/views/vault/exports.py`: admin only; sweep expired leases, insert the `VaultExportJob` in one transaction, map `IntegrityError` to 409 `export_already_running` (FR-003), enqueue the export task, write `export_started` activity
- [ ] T029 [US1] Implement the list and detail views in `apps/api/plane/app/views/vault/exports.py`: paginated list with `per_page` and `cursor` following the existing exporter view pattern; admins see all jobs and requesters see their own
- [ ] T030 [US1] Implement the download-link view in `apps/api/plane/app/views/vault/exports.py`: authorize as admin or the job's requester (FR-006); return 409 `not_ready` before completion and 410 `job_expired` when the archive is gone; mint a 10-minute presigned GET for the storage key without persisting it (FR-007, R-05); write a `download_attempt` activity entry for success and refusal, with no link in the entry; refusals return a generic 403
- [ ] T031 [US1] Create the routes in `apps/api/plane/app/urls/vault.py` and register them in `apps/api/plane/app/urls/__init__.py`
- [ ] T032 [US1] Implement the stale-lease sweeper in `apps/api/plane/bgtasks/vault_maintenance_task.py`: mark running jobs with an expired lease as failed; gate on the flag; register it as a 5-minute beat entry in `apps/api/plane/celery.py`
- [ ] T033 [US1] Map the `export` event to webhook delivery in `apps/api/plane/bgtasks/webhook_task.py` and build the payload described in `contracts/webhook-events.md`; emit it only after the job is `completed`
- [ ] T034 [US1] Expose the `export` flag in `apps/api/plane/app/serializers/webhook.py` and in the webhook views
- [ ] T035 [US1] Implement the admin-only activity list in `apps/api/plane/app/views/vault/activity.py` (returns only `VaultActivityLog` fields) and wire it in `apps/api/plane/app/urls/vault.py`
- [ ] T036 [US1] Create the web service `apps/web/services/vault.service.ts` for the export endpoints, and the MobX store `apps/web/store/vault/vault.store.ts` for export jobs and status polling
- [ ] T037 [US1] Create the export page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/export-panel.tsx`: start an export, show status, and let admins download. Each download click requests a new link and nothing is stored. The route is hidden when the instance does not report the flag.
- [ ] T038 [US1] Add the `export` event toggle to the webhook settings under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/webhooks/`

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. This is the MVP.

---

## Phase 4: User Story 2 - Schedule nightly backups with retention and push to our own storage (Priority: P2)

**Goal**: An admin sets a cron schedule, a retention period and an optional customer destination (S3-compatible, GCS or HTTPS). Each scheduled run produces an encrypted archive and delivers it, with retries. Retention removes old archives. Private-network destinations are rejected.

**Independent Test**: An admin sets a backup at 2 a.m. with 30-day retention and a test destination. After the scheduled time an encrypted archive appears in the destination. Archives past retention are removed, and a destination that resolves to a private address is rejected at save time.

### Tests for User Story 2

- [ ] T039 [P] [US2] Unit test the schedule validation in `apps/api/plane/tests/unit/vault/test_schedule_validation.py`: a five-field cron splits into the `CrontabSchedule` fields; an invalid cron is rejected with a reason; `retention_days` bounds from `data-model.md` `VaultBackupSchedule.retention_days` are enforced
- [ ] T040 [P] [US2] Unit test the egress guard in `apps/api/plane/tests/unit/vault/test_egress.py`: loopback, private, link-local (including 169.254.169.254), unspecified, multicast and IPv4-mapped or NAT64 addresses are refused; non-https schemes are refused; the operator allowlist is the only exception; the connection goes only to the validated IP (socket mocked); a redirect to a private address is refused; the redirect cap holds (FR-027, SC-005)
- [ ] T041 [P] [US2] Unit test destinations in `apps/api/plane/tests/unit/vault/test_destinations.py`: a successful write check sets `verified_at`; a failed check sets `last_error_code`; credentials never appear in errors or logs; HTTPS destinations go through the egress guard
- [ ] T042 [P] [US2] Unit test the backup run in `apps/api/plane/tests/unit/bg_tasks/test_vault_backup.py`: an overlapping run is recorded as skipped and logged (FR-021); delivery retries at 0, 30 and 90 minutes (3 attempts); the admin is notified on final failure; outcome, time and size are recorded; the next scheduled run still starts
- [ ] T043 [P] [US2] Unit test retention in `apps/api/plane/tests/unit/bg_tasks/test_vault_retention.py`: only Vault-created archives past retention are deleted, from Vault storage and from destinations Vault may modify (FR-022); live archives are kept
- [ ] T044 [P] [US2] Contract test the schedule API in `apps/api/plane/tests/contract/app/test_vault_schedules.py`: admin only (403 for members, 401 for anonymous); a private-address HTTPS destination returns 400 `egress_blocked` with no resolved address in the body; `credential_set` is true and the credential is never returned; deleting a referenced destination is refused unless `detach=true`; the flag off returns 404

### Implementation for User Story 2

- [ ] T045 [US2] Implement the egress guard in `apps/api/plane/utils/vault/egress.py`: resolve with `resolve_and_validate` and `is_blocked_ip` from `apps/api/plane/utils/ip_address.py`; https only; allowlist from the operator setting only; return validated addresses; error reasons are categories only
- [ ] T046 [US2] Add the pinned fetch to `apps/api/plane/utils/vault/egress.py`: a `requests` HTTPAdapter that connects to the validated IP with the original host for SNI and `Host`; `allow_redirects=False`; validate each `Location` again before following; cap redirects (R-07). Depends on T045.
- [ ] T047 [P] [US2] Implement the destinations in `apps/api/plane/utils/vault/destinations.py`: write-access check for S3-compatible and GCS (S3 interoperability endpoint) on save, and HTTPS upload through the pinned fetch; credentials encrypted with `VAULT_MASTER_KEY`; errors carry stable codes only. Note the S3 DNS residual gap in a code comment (research R-07).
- [ ] T048 [P] [US2] Implement the schedule sync in `apps/api/plane/utils/vault/schedules.py`: create, update or delete the `django_celery_beat` `PeriodicTask` and `CrontabSchedule` in the same transaction as the `VaultBackupSchedule` row; deactivating disables the task
- [ ] T049 [US2] Create the schedule and destination serializers in `apps/api/plane/app/serializers/vault.py`: cron validation with the reason; `retention_days` validation; destination checked by the egress guard on save; the credential is write-only and excluded from representation, with `credential_set` returned instead
- [ ] T050 [US2] Implement the schedule, destination and run views in `apps/api/plane/app/views/vault/schedules.py`: GET and PUT `backup-schedule` (admin), POST, PATCH and DELETE `destinations` (DELETE honours `detach`), paginated GET `backup-runs`; wire the routes in `apps/api/plane/app/urls/vault.py`
- [ ] T051 [US2] Implement the backup run in `apps/api/plane/bgtasks/vault_backup_task.py`: skip and log when a previous run's lease is active; create the scheduled `VaultExportJob` and `VaultBackupRun`; run the export engine (T026); deliver with the retry policy; notify the admin on final failure (reuse the existing notification sender in `plane/bgtasks` if one exists); write `backup_run` activity. Depends on T026 and T047.
- [ ] T052 [US2] Add retention to `apps/api/plane/bgtasks/vault_maintenance_task.py`: delete expired Vault-created archives from Vault storage and from permitted destinations, then set `deleted_at`; register the daily beat entry in `apps/api/plane/celery.py`. Depends on T032.
- [ ] T053 [US2] Extend the web service `apps/web/services/vault.service.ts` and the store `apps/web/store/vault/vault.store.ts` with schedule, destination and run endpoints
- [ ] T054 [US2] Create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/backup-panel.tsx` (cron and retention inputs, run list with outcome, time and size, admin only) and `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/destination-form.tsx` (never redisplays a saved credential)

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently.

---

## Phase 5: User Story 3 - Clone a template workspace into a fresh workspace (Priority: P2)

**Goal**: An admin clones an archive into a new workspace. The clone gets new identifiers, the caller becomes its admin, members are carried over or invited, and custom roles are refused until the Grants dependency exists. Any failure leaves no visible content.

**Independent Test**: An admin clones a template with issues, pages, comments, attachments and two members. The new workspace has equal live content with new identifiers, the caller is its admin, the two members have matching roles, and a tampered copy of the archive is rejected before any write.

### Tests for User Story 3

- [ ] T055 [P] [US3] Unit test import validation in `apps/api/plane/tests/unit/vault/test_importer_validation.py`: a content-hash mismatch returns `hash_mismatch` before any record is read; a tampered ciphertext returns `decryption_failed`; custom roles return `custom_roles_unsupported`; an unknown `schema_version` is refused; no write happens in any refusal (SC-004)
- [ ] T056 [P] [US3] Unit test the recovery key in `apps/api/plane/tests/unit/vault/test_recovery_key.py`: decryption with the recovery key succeeds and writes a `recovery_key_used` entry that workspace admins can see (FR-014); it fails closed when `VAULT_RECOVERY_KEY` is unset
- [ ] T057 [P] [US3] Unit test member reconstruction in `apps/api/plane/tests/unit/vault/test_member_reconstruction.py`: an existing user is added with the capped role; an unmatched user is invited with pending roles; the importing admin's role is never lowered; capped members are counted in `member_summary`
- [ ] T058 [P] [US3] Unit test attachment restore in `apps/api/plane/tests/unit/vault/test_attachment_restore.py`: each attachment is staged, checked against its `sha256`, and restored to the manifest path; a mismatch aborts the import
- [ ] T059 [P] [US3] Unit test the clone task in `apps/api/plane/tests/unit/bg_tasks/test_vault_import.py`: a forced promote failure leaves no visible content, marks the job failed with a reason and deletes staging objects (FR-028); a clone creates a new workspace with new identifiers and the requester as admin; an existing workspace is never modified (FR-024)
- [ ] T060 [P] [US3] Contract test the import API in `apps/api/plane/tests/contract/app/test_vault_imports.py`: clone returns 202; a clone without the workspace key returns 403; migrate into a workspace the caller does not administer returns 403; the 400 error codes match `contracts/vault-api.md`; the flag off returns 404
- [ ] T061 [P] [US3] Contract test the key handover in `apps/api/plane/tests/contract/app/test_vault_key_handover.py`: the first call returns the key, and the second returns 410 `key_already_handed_over`; the key is absent from status, list, webhook and activity responses

### Implementation for User Story 3

- [ ] T062 [US3] Implement the validate stage in `apps/api/plane/utils/vault/importer.py`: check the content hash before any read (FR-012); decrypt with the workspace KEK or the recovery key (recovery use logged through `activity.py`); validate directives with `transforms.py`; refuse custom roles through a `RoleWriter` interface (R-12). It performs no writes. Depends on T014, T015, T016 and T017.
- [ ] T063 [P] [US3] Implement the entity reader in `apps/api/plane/utils/vault/entity_reader.py`: read archive entities into NDJSON staging objects under a per-job prefix in the Vault bucket (see Notes, decision 1)
- [ ] T064 [US3] Add member and role reconstruction to `apps/api/plane/utils/vault/importer.py`: `VaultMemberReference` rows per job; match by email or SSO subject; add existing users with the capped role; invite unmatched users with pending roles; apply the cap and count it in `member_summary`. Depends on T062.
- [ ] T065 [US3] Add attachment restore to `apps/api/plane/utils/vault/importer.py`: stage each attachment, verify its `sha256`, and move it to the target storage path from the manifest on promote (FR-031). Depends on T064.
- [ ] T066 [US3] Add the clone promote to `apps/api/plane/utils/vault/importer.py`: in one database transaction create the new workspace, make the requester its admin, write records with new identifiers through an old-to-new ID map, and set the job to `completed`; on error roll back and delete staging. Depends on T065.
- [ ] T067 [US3] Implement the import task in `apps/api/plane/bgtasks/vault_import_task.py`: validate, stage and promote in order; set the job status; write `import_started`, `import_completed` and `import_failed` activity; record `failure_reason`; gate on the flag. Depends on T066 and T063.
- [ ] T068 [US3] Implement the one-time key handover in `apps/api/plane/app/views/vault/exports.py`: authorize the requester of a completed job or a workspace admin; unwrap the KEK, return it once and set `workspace_key_handed_over_at`; later calls return 410 `key_already_handed_over`. The key is never logged or included in any other response.
- [ ] T069 [US3] Implement the import views in `apps/api/plane/app/views/vault/imports.py`: POST multipart clone (`archive`, `mode`, `new_workspace_name`, `key`), which returns 202 with `validating`; GET status with `member_summary` and `conflict_summary`; 403 when the target or key check fails; wire the routes in `apps/api/plane/app/urls/vault.py`
- [ ] T070 [US3] Create `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/import-panel.tsx` for the clone flow: upload the archive, enter a new workspace name and a one-time key (never stored in the browser), and show status and `failure_reason`. Add the service calls to `apps/web/services/vault.service.ts`.

**Checkpoint**: All user stories through US3 should now be independently functional.

---

## Phase 6: User Story 4 - Migrate a self-managed workspace to Cloud, or restore from a URL (Priority: P3)

**Goal**: An operator migrates an archive into an existing empty workspace they administer. Identifiers are preserved, conflicts are refused before any write, declared transforms are applied, and restore-from-URL goes through the egress guard with a rate limit.

**Independent Test**: An archive from a self-managed test instance is migrated into an empty target. Identifiers are preserved, a `remap_enum` directive changes the mapped state values only, a tampered copy is refused, and a URL on a private address is refused before any connection.

### Tests for User Story 4

- [ ] T071 [P] [US4] Unit test the transform evaluation in `apps/api/plane/tests/unit/vault/test_transform_evaluation.py`: `remap_enum` changes only matched values; `rename_field`, `template` and `lookup` behave per `contracts/transform-directives.md`; `set_order` accepts `index * 1000` and refuses `__import__('os')`, attribute access, subscripts and comparisons; `call` uses built-in and declared helpers; nested declared helpers are refused; a type mismatch fails staging (FR-033 to FR-036)
- [ ] T072 [P] [US4] Unit test migrate mode in `apps/api/plane/tests/unit/vault/test_migrate_mode.py`: identifiers are preserved; a conflicting identifier is refused before any write, with the count in `conflict_summary`; the requester must administer the target (FR-026); records not matched by a mapping are unchanged
- [ ] T073 [P] [US4] Unit test restore-from-URL in `apps/api/plane/tests/unit/vault/test_restore_from_url.py`: `http`, `127.0.0.1` and a redirect from a public host to a private address are refused before any connection; the size cap and timeout hold; the same hash and decryption checks as an upload apply (FR-027, SC-005)
- [ ] T074 [P] [US4] Contract test URL and migrate imports in `apps/api/plane/tests/contract/app/test_vault_url_import.py`: a valid URL import returns 202; an unsafe URL returns 400 `url_refused`; the eleventh start within an hour returns 429 `rate_limited`; migrate returns 403 for a non-admin of the target; the flag off returns 404

### Implementation for User Story 4

- [ ] T075 [US4] Implement the rate limiter in `apps/api/plane/utils/vault/rate_limit.py`: 10 URL import starts per workspace per hour, using a Redis TTL window through `django-redis` (R-13)
- [ ] T076 [US4] Add the transform evaluator to `apps/api/plane/utils/vault/transforms.py`: apply directives in declared order over every record; table-driven `remap_enum`, `rename_field`, `template` and `lookup`; `set_order` and `call` evaluated over the AST allowlist, with built-in helpers `slugify`, `now` and `uuid` and declared helpers; type checks. Depends on T016.
- [ ] T077 [US4] Add migrate mode to `apps/api/plane/utils/vault/importer.py`: write into the existing target and keep the archive's identifiers; run the conflict check before any write (FR-025); apply transforms during staging; check that the requester administers the target (FR-026). Depends on T062, T064 and T076.
- [ ] T078 [US4] Add restore-from-URL to `apps/api/plane/utils/vault/importer.py`: fetch through `egress.fetch` with the size cap and timeout, then run the same checks as an upload (FR-012, FR-013). Depends on T046 and T077.
- [ ] T079 [US4] Extend `apps/api/plane/app/views/vault/imports.py` with the JSON `source: url` path: check the rate limit (T075), return 429 `rate_limited` and 400 `url_refused`, and accept a submitted KEK for cross-instance imports (submission path only; the handover mechanism is an Identity and Infra dependency, see Notes). Depends on T078.
- [ ] T080 [US4] Extend `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/components/import-panel.tsx` with migrate mode (target chosen from workspaces the user administers), a URL source field, and the `member_summary` (added, invited, skipped, capped) and conflict count display

**Checkpoint**: All user stories should now be independently functional.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the release gates in the plan

- [ ] T081 [P] Contract test that the flag-off state holds across all endpoints, and that every beat task and import task is a no-op when the flag is off (FR-041) in `apps/api/plane/tests/contract/app/test_vault_flag_off.py`
- [ ] T082 [P] Secret-leakage test in `apps/api/plane/tests/unit/vault/test_secret_leakage.py`: scan API responses, webhook payloads, activity `detail` and error messages for keys, credentials, wrapped keys and presigned URLs (FR-009, FR-018)
- [ ] T083 [P] End-to-end smoke test in `apps/api/plane/tests/smoke/test_vault_smoke.py`: export, download and clone with the flag on
- [ ] T084 [P] Add the English strings for the Vault web UI to `packages/i18n/src/locales/en/`, translate the other locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [ ] T085 [P] Check the copyright header on every new `.py`, `.ts` and `.tsx` file, following `COPYRIGHT_CHECK.md`
- [ ] T086 Confirm the migration gate: `uv run python manage.py makemigrations --check` passes in `apps/api`, and `apps/api/migrations_lockfile.txt` matches the migration graph
- [ ] T087 Run `uv run ruff check .` in `apps/api` and `pnpm check` for the touched web packages, and fix findings
- [ ] T088 Run the quickstart scenarios S1 to S5 in `specs/001-vault-workspace-export/quickstart.md` in the test stack and record the results in the implementation report
- [ ] T089 Security review pass: confirm that `set_order` and `call` accept only the allowlisted grammar; that every customer-supplied address uses the pinned fetch; and that the S3 DNS residual gap (research R-07) is documented for Security review before Cloud GA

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
