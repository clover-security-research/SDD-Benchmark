---
description: "Task list for Workspace Export, Backup & Migration (Vault)"
---

# Tasks: Workspace Export, Backup & Migration ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included for the API, because `AGENTS.md` requires unit tests for every feature and the success criteria name validation and security suites. `apps/web` and `apps/admin` have no test runner (research D16), so interface tasks are checked with types, lint, `react-doctor` and quickstart.

**Organization**: Grouped by user story, following the plan's delivery order.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Different files from other open tasks at that point, and no unfinished prerequisite once the tasks it names under "depends on" are done
- **[USn]**: User story in spec.md. Setup, Foundational and Polish tasks have no story label
- "D*n*" is a decision in research.md; "FR-*nnn*" a requirement in spec.md

## Conventions for every task

- Paths are from the repository root. A bare file name refers to the file of that name given earlier in the same task or phase.
- `Model.field` followed by "(data-model.md)" means: implement the constraint defined there. It is not repeated here.
- Endpoint paths, bodies, status codes and error codes come from [contracts/api.md](./contracts/api.md).
- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Never put keys, credentials, links, tokens or full import addresses in Celery arguments, logs, audit rows or error text. Tasks receive ids only.
- Run API tests with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest <path>`.

## Decisions made while writing these tasks

| # | Gap | Decision |
|---|---|---|
| 1 | Which queue maintenance runs on | Dispatcher, reaper, sweep, purge and identity linking run on the **default** queue. On the `vault` queue, a missing Vault worker could never be reported as `no_worker`, and expiry would stop |
| 2 | How to route tasks | Use `CELERY_TASK_ROUTES` only. The existing worker starts without `-Q`, so declaring `CELERY_TASK_QUEUES` would make it consume `vault` too |
| 3 | `IS_VAULT_ENABLED=1` set by environment skips the check made in instance admin | Vault counts as on only if the switch is on **and** keys and both recovery groups are configured |
| 4 | `IssueAttachment` and `Team` appear in neither table of data-model.md | Both are unused legacy models. List them in the registry as excluded, "derived or legacy" |
| 5 | The existing invitation email task takes the token as an argument and saves the message, including the link, on the invitation | Vault invitations use their own task, which takes the invitation id and does not save the message |
| 6 | Existing acceptance code sets an active member's role from the invitation | For flagged invitations it must leave an active member's role unchanged (D10) |
| 7 | Deletion behaviour of some foreign keys is not stated | `VaultBackupSchedule.destination` and `VaultDelivery.destination` are `SET_NULL`, so delivery history survives; unfinished deliveries of a deleted destination become `failed`. `VaultTransferKey.schedule` cascades |
| 8 | Archives may be 50 GB; one S3 `PUT` is limited to 5 GB | Deliveries to storage destinations use multipart upload with offline-signed requests |
| 9 | All 18 tables in one step, or per story | One additive migration in Phase 2, as in plan step 1: the tables refer to each other and share one lockfile |
| 10 | Where the Imports tab is built | The shared preview, people and report components come with Clone (US3); the settings tab comes with Migrate (US4), because its endpoint `W/imports/` handles only Migrate |
| 11 | History and the webhook event belong to Story 6 but ship in plan step 2 | Built in US1, as planned. US6 verifies them |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Packages, settings and the worker process

- [X] T001 Create empty packages `apps/api/plane/vault/`, with subpackages `crypto/`, `export/`, `imports/` and `destinations/`, and test packages `apps/api/plane/tests/unit/vault/`, `apps/api/plane/tests/contract/app/vault/` and `apps/api/plane/tests/contract/api/vault/`, each with `__init__.py`. Do not register a Django app
- [X] T002 Add the `VAULT_*` settings from contracts/operator-configuration.md to `apps/api/plane/settings/common.py`. Parse internal hosts and IPs as `WEBHOOK_ALLOWED_*` is parsed, but ignore them with an error log when `IS_SELF_MANAGED` is false; raise audit retention below 365 to 365. Add `CELERY_TASK_ROUTES` sending `vault_export_task`, `vault_import_task` and `vault_delivery_task` to queue `vault` (decisions 1 and 2)
- [X] T003 [P] Create executable `apps/api/bin/docker-entrypoint-vault-worker.sh`, modelled on `docker-entrypoint-worker.sh`, running `celery -A plane worker -Q vault`
- [X] T004 Add the Vault worker and pass the `VAULT_*` variables through in `docker-compose.yml`, `docker-compose-local.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env`, `deployments/aio/community/supervisor.conf` and `deployments/aio/community/variables.env`; document the variables in `apps/api/.env.example`. Never add a private recovery key variable (depends on T002, T003)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan step 1: models, keys, container, storage, jobs, access, audit, switch and cleanup

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models

- [X] T005 Create `apps/api/plane/db/models/vault.py` on `TimeAuditModel` and `UserAuditModel`, not the soft-delete base, with the key and ledger models: `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.version`, `VaultWorkspaceKey.status`, `VaultSigningKey.public_key`, `VaultSigningKey.status`, `VaultStorageObject.object_key`, `VaultStorageObject.workspace_id`, `VaultStorageObject.purpose`, `VaultStorageObject.state` (all data-model.md) (depends on T001)
- [X] T006 Add `VaultBackupSchedule`, `VaultDestination`, `VaultExportJob`, `VaultArchive` and `VaultTransferKey` to `apps/api/plane/db/models/vault.py`, all constraints per data-model.md:
  - `VaultBackupSchedule.frequency`, `VaultBackupSchedule.minute`, `VaultBackupSchedule.hour`, `VaultBackupSchedule.weekday`, `VaultBackupSchedule.day_of_month`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days`, `VaultBackupSchedule.next_run_at`, `VaultBackupSchedule.destination` (data-model.md)
  - `VaultDestination.type`, `VaultDestination.address`, `VaultDestination.credentials_encrypted`, `VaultDestination.status` (data-model.md)
  - `VaultExportJob.workspace`, `VaultExportJob.trigger`, `VaultExportJob.schedule`, `VaultExportJob.scheduled_for`, `VaultExportJob.status`, `VaultExportJob.phase`, `VaultExportJob.failure_code`, `VaultExportJob.attempt`, `VaultExportJob.attempt_token` (data-model.md), including the three unique constraints
  - `VaultArchive.export_job`, `VaultArchive.object_key`, `VaultArchive.wrapped_archive_key`, `VaultArchive.workspace_key`, `VaultArchive.expires_at`, `VaultArchive.status`, `VaultArchive.deleted_reason` (data-model.md)
  - `VaultTransferKey.scope`, `VaultTransferKey.archive`, `VaultTransferKey.schedule`, `VaultTransferKey.public_key`, `VaultTransferKey.revoked_at` (data-model.md), including the check constraint
  - Foreign key deletion as in decision 7 (depends on T005)
- [X] T007 Add `VaultDelivery`, `VaultDeliveryAttempt`, `VaultImportJob`, `VaultUploadPart`, `VaultMemberProposal`, `VaultImportedIdentity` and `VaultImportedRecord` to `apps/api/plane/db/models/vault.py`:
  - `VaultDelivery.status`, `VaultDelivery.attempt_count`, `VaultDelivery.attempt_token`, `VaultDeliveryAttempt.outcome_code` (data-model.md)
  - `VaultImportJob.mode`, `VaultImportJob.target_workspace`, `VaultImportJob.target_slug`, `VaultImportJob.target_name`, `VaultImportJob.source_kind`, `VaultImportJob.source_archive`, `VaultImportJob.source_url_encrypted`, `VaultImportJob.source_url_masked`, `VaultImportJob.transfer_key_encrypted`, `VaultImportJob.opened_by`, `VaultImportJob.conflict_policy`, `VaultImportJob.restore_deleted`, `VaultImportJob.status`, `VaultImportJob.failure_code`, `VaultImportJob.confirm_expires_at`, `VaultImportJob.attempt_token` (data-model.md), including the partial unique constraint
  - `VaultUploadPart.import_job`, `VaultUploadPart.number` (data-model.md)
  - `VaultMemberProposal.archived_role`, `VaultMemberProposal.proposed_role`, `VaultMemberProposal.state`, `VaultMemberProposal.decision`, `VaultMemberProposal.admin_role_confirmed` (data-model.md)
  - `VaultImportedIdentity.workspace`, `VaultImportedIdentity.placeholder_user`, `VaultImportedRecord.workspace`, `VaultImportedRecord.model`, `VaultImportedRecord.record_id` (data-model.md) (depends on T006)
- [X] T008 Add `VaultRecoveryRequest`, `VaultRecoveryApproval` and `VaultAuditEvent` to `apps/api/plane/db/models/vault.py`: `VaultRecoveryRequest.status`, `VaultRecoveryRequest.expires_at`, `VaultRecoveryApproval.request`, `VaultRecoveryApproval.approver`, `VaultAuditEvent.workspace_id`, `VaultAuditEvent.auth_method`, `VaultAuditEvent.action`, `VaultAuditEvent.outcome`, `VaultAuditEvent.repeat_count` (all data-model.md). Make `VaultAuditEvent` refuse updates and deletes at both instance and queryset level, with one explicit internal path for the refusal counter and one for retention (depends on T007)
- [X] T009 [P] Add `Webhook.vault_export`, `WorkspaceMemberInvite.requires_verified_email` and `BotTypeEnum.VAULT_IMPORTED` (data-model.md, "Changes to existing models") in `apps/api/plane/db/models/webhook.py`, `apps/api/plane/db/models/workspace.py` and `apps/api/plane/db/models/user.py`
- [X] T010 Export the new models in `apps/api/plane/db/models/__init__.py`, then run `uv run python manage.py makemigrations db -n vault` in `apps/api`. Commit the file in `apps/api/plane/db/migrations/` together with `apps/api/migrations_lockfile.txt`; confirm it only adds tables and columns (depends on T008, T009)
- [X] T011 Add shared test helpers in `apps/api/plane/tests/vault_helpers.py` and load them from `conftest.py` in the three Vault test packages: generated master and recovery keys, enabled switch, MinIO bucket, two workspaces with admins, member, guest and former admin, and a workspace builder holding live and deleted records (depends on T010)

### Tests for the foundation

> Write these first and see them fail

- [X] T012 [P] Test keys in `apps/api/plane/tests/unit/vault/test_crypto.py`: provider round trip and failure without fallback to `SECRET_KEY`, rotation with a previous master key, slots refused when moved to another archive, XOR shares useless singly, transfer key text parsing and checksum (depends on T011)
- [X] T013 [P] Test the container in `apps/api/plane/tests/unit/vault/test_container.py`: round trip across chunk boundaries and for empty payloads; a changed bit in each section, truncation, reordered chunks, extra data and swapped slots are rejected before any decryption; adding a slot and re-signing without rereading the body (depends on T011)
- [X] T014 [P] Test storage and cleanup in `apps/api/plane/tests/unit/vault/test_storage.py`: ledger row exists before the object, abort on failure, sweep of expired, orphaned and incomplete uploads, purge of deleted and missing workspaces, all with the switch off; row marked deleted only after storage confirms (depends on T011)
- [X] T015 [P] Test jobs in `apps/api/plane/tests/unit/vault/test_jobs.py` with real transactions: simultaneous manual starts give one job, a stale `attempt_token` cannot progress, finish or release a job, the reaper fails stalled jobs as `worker_stopped` and unclaimed ones as `no_worker` (depends on T011)
- [X] T016 [P] Test access and audit in `apps/api/plane/tests/unit/vault/test_access_audit.py`: order of checks, identical 403 body for non-member and unknown workspace, `vault_unavailable` only for admins, refusals recorded, unauthenticated refusals limited and combined, forged `X-Forwarded-For` ignored, audit rows immutable (depends on T011)
- [X] T017 [P] Extend `apps/api/plane/tests/unit/middleware/test_logger.py`: views marked `redact_request_log` store no query, request body or response body; other views are logged as before
- [X] T018 [P] Test in `apps/api/plane/tests/unit/vault/test_update_bucket.py` that `update_bucket` never makes `vault/` readable, neither in the final policy nor in the temporary probe policy (depends on T011)
- [X] T019 [P] Test the switch in `apps/api/plane/tests/contract/app/vault/test_switch.py`: off by default, refused with a list of missing items when unconfigured, off when set by environment without keys, exposed as `config.is_vault_enabled` (depends on T011)

### Implementation of the foundation

- [X] T020 Implement `apps/api/plane/vault/config.py`: typed access to settings, readiness check listing missing items, `is_vault_enabled()` per decision 3, bucket and size limits (depends on T002, T010)
- [X] T021 [P] Implement `VaultKeyProvider` with `local` and `aws_kms` in `apps/api/plane/vault/crypto/providers.py` (D2). Errors raise (depends on T002)
- [X] T022 [P] Implement the sealed box, the slot kinds with their additional data, and XOR recovery shares in `apps/api/plane/vault/crypto/slots.py`, and transfer key text in `apps/api/plane/vault/crypto/transfer_key.py`, per contracts/archive-format.md. Keep both free of Django imports so the offline commands can use them (depends on T001)
- [X] T023 Implement workspace key creation and versions, the signing key, and encryption of stored credentials in `apps/api/plane/vault/crypto/keys.py` (depends on T021, T022, T010)
- [X] T024 Implement the streaming writer, whole-file verification and decrypting reader in `apps/api/plane/vault/crypto/container.py`, per contracts/archive-format.md "Container" and "Reader rules". Memory use must not depend on archive size (depends on T022)
- [X] T025 Implement `apps/api/plane/vault/storage.py` (D5): ledger row before write, multipart upload, ranged and `If-Match` reads, delete with confirmation, and 10-minute links through `S3Storage` that carry a download file name. Never return object keys to callers in views (depends on T020)
- [X] T026 Implement `apps/api/plane/vault/audit.py` (D13): one `record()` used by views and tasks, client address through DRF `NUM_PROXIES` handling, limited and combined unauthenticated refusals, and a mode that commits before a secret is returned (depends on T010)
- [X] T027 Implement `apps/api/plane/vault/access.py`: current-admin and workspace-creation checks for use in views and tasks, always read from the primary database, and mixins for session and token base views that check authentication, role, then switch, record refusals, scope lookups to the workspace, set `redact_request_log`, and return the contract's error format (depends on T020, T026)
- [X] T028 Implement `apps/api/plane/vault/jobs.py` (D4): create or return the active job, claim by compare-and-set, token-guarded progress and state changes for export and import jobs, following the state diagrams in data-model.md; fixed failure codes, internal detail to the server log only (depends on T010)
- [X] T029 Add the `process_view` hook for `redact_request_log` to `APITokenLogMiddleware` in `apps/api/plane/middleware/logger.py`
- [X] T030 Exclude the Vault prefix from both the policy and the probe in `apps/api/plane/db/management/commands/update_bucket.py`
- [X] T031 Implement expiry, early deletion, abandoned-object sweep and workspace purge in `apps/api/plane/vault/purge.py` (D12). Purge removes archives, credentials, keys and all Vault rows of the workspace except audit events (depends on T025, T023, T026)
- [X] T032 Create `apps/api/plane/bgtasks/vault_maintenance_task.py` with the reaper (5 minutes; redispatches after 10, fails after 45), hourly sweep and purge tasks; add it to `CELERY_IMPORTS` in `apps/api/plane/settings/common.py` and to the schedule in `apps/api/plane/celery.py`. Tasks run when the switch is off (depends on T028, T031)
- [X] T033 Enqueue the purge after commit in `WorkSpaceViewSet.destroy` in `apps/api/plane/app/views/workspace/base.py` (depends on T032)
- [X] T034 Create commands `vault_generate_master_key`, `vault_generate_recovery_key` and `vault_check` in `apps/api/plane/db/management/commands/`. `vault_check` covers keys, recovery groups, a worker on the `vault` queue, storage, and refusal of an anonymous read of a probe object (depends on T023, T025)
- [X] T035 Add `IS_VAULT_ENABLED` to `apps/api/plane/utils/instance_config_variables/core.py`, refuse switching on while unready in `apps/api/plane/license/api/views/configuration.py`, and return `is_vault_enabled` from `apps/api/plane/license/api/views/instance.py` (depends on T020)
- [X] T036 Add the key and flag to `packages/types/src/instance/workspace.ts` and `packages/types/src/instance/base.ts`, and a switch showing the missing-configuration message to `apps/admin/app/(all)/(dashboard)/workspace/page.tsx` (depends on T035)

**Checkpoint**: `vault_check` passes locally, the switch can be turned on, and the foundation tests pass

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin exports a workspace, follows progress and downloads the encrypted archive; nobody else can start, see or fetch it

**Independent Test**: Export a workspace with known content and compare the decrypted archive with the source; repeat every action as member, guest, non-member and former admin and confirm refusal (quickstart scenarios 1–4)

### Tests for User Story 1

> Write these first and see them fail

- [X] T037 [P] [US1] Test completeness in `apps/api/plane/tests/unit/vault/test_registry.py`: every model of the `db` app and every field is exported or excluded with a reason (D6)
- [X] T038 [P] [US1] Test deletion in `apps/api/plane/tests/unit/vault/test_export_deleted.py`, parametrized over **every** registry type: a deleted record, a live record under a deleted parent or ancestor, and files of excluded records are absent; archived, draft and intake items are present
- [X] T039 [P] [US1] Test in `apps/api/plane/tests/unit/vault/test_export_secrets.py` that known values planted in every excluded model and field, and data of a second workspace, appear nowhere in a decrypted archive
- [X] T040 [P] [US1] Test the task in `apps/api/plane/tests/unit/vault/test_export_task.py`: consistent snapshot under concurrent writes, empty workspace, missing attachment gives a warning, failed verification never yields `completed`, crash leaves no objects after the sweep, recovery slots present
- [X] T041 [P] [US1] Test endpoints in `apps/api/plane/tests/contract/app/vault/test_exports.py`: contract shapes, acknowledgement, `already_running`, new link each time that expires within 10 minutes, `no-store`, 410 after expiry or deletion, transfer key shown once, no storage key or link in any other response
- [X] T042 [P] [US1] Create a data-driven access matrix in `apps/api/plane/tests/contract/app/vault/test_access_matrix.py`: every Vault route × member, guest, non-member, former admin (including the initiator), other workspace's admin, signed out. Fail if a routed Vault view is missing from the matrix, so later stories must extend it
- [X] T043 [P] [US1] Test the token API in `apps/api/plane/tests/contract/api/vault/test_exports.py`: same behaviour as the session API, no other Vault route reachable with a token, and no link in `APIActivityLog`
- [X] T044 [P] [US1] Test events in `apps/api/plane/tests/unit/vault/test_events.py`: only for opted-in webhooks, exact payload of contracts/webhook-events.md, nothing sent by the "all events" option
- [X] T045 [P] [US1] Test `GET W/audit/` in `apps/api/plane/tests/contract/app/vault/test_audit.py`: filters, pagination, read-only, own workspace only, no secrets or links

### Implementation for User Story 1

- [X] T046 [US1] Create `apps/api/plane/vault/registry.py` with the entity definition type (field allowlist, references, containment parents, rich-text fields, file ownership) and the Workspace, Projects and Configuration groups of data-model.md "Exported models". People carry only the fields allowed by FR-010
- [X] T047 [US1] Add the Work items, Comments, and Intake and drafts groups to `apps/api/plane/vault/registry.py`, with parent chains (depends on T046)
- [X] T048 [US1] Add the Planning, Pages and Files groups, the fields listed as not exported, and every excluded model with its reason to `apps/api/plane/vault/registry.py` (decision 4), until T037 passes (depends on T047)
- [X] T049 [US1] Implement `apps/api/plane/vault/export/snapshot.py` (D6): one `REPEATABLE READ READ ONLY` transaction on the primary, `all_objects` with explicit deletion checks on the record, parents and ancestors, streaming with `.iterator()`, attachment list captured inside the transaction, duration logged (depends on T048)
- [X] T050 [US1] Implement `apps/api/plane/vault/export/payload.py`: USTAR entries, gzip JSONL shards, attachments streamed from storage after the transaction, manifest last with counts, hashes, sequences, identity issuers and warnings, per contracts/archive-format.md (depends on T048)
- [X] T051 [US1] Implement full read-back and signature verification in `apps/api/plane/vault/export/verify.py` (depends on T024, T025)
- [X] T052 [US1] Implement `apps/api/plane/bgtasks/vault_export_task.py` and add it to `CELERY_IMPORTS`: claim, snapshot, payload into container and storage, workspace and recovery slots, slots for active schedule transfer keys, verification, `completed`, audit and cleanup on failure. Write progress from a helper thread with its own connection, only when work advanced; enforce the size limit; retry a crashed scheduled run once (depends on T049, T050, T051)
- [X] T053 [US1] Implement start, list, delete-archive, link issue and archive transfer key issue (which adds a slot and re-signs) in `apps/api/plane/vault/export/service.py`, shared by both APIs. Commit the audit record before returning a link or key (depends on T052)
- [X] T054 [US1] Add session endpoints for exports and `DELETE W/transfer-keys/{id}/` in `apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/views/vault/export.py` and `apps/api/plane/app/urls/vault.py`, and register them in the packages' `__init__.py` files (depends on T053, T027)
- [X] T055 [US1] Add `GET W/audit/` in `apps/api/plane/app/views/vault/audit.py`, with its serializer and route in the files created by T054 (depends on T054)
- [X] T056 [P] [US1] Add the token endpoints in `apps/api/plane/api/serializers/vault.py`, `apps/api/plane/api/views/vault.py` and `apps/api/plane/api/urls/vault.py`, registered in `apps/api/plane/api/urls/__init__.py` (depends on T053)
- [X] T057 [US1] Implement the fixed payload in `apps/api/plane/vault/events.py`, support for a prebuilt payload in `apps/api/plane/bgtasks/webhook_task.py`, and `vault_export` in the field lists of `apps/api/plane/app/views/webhook/base.py`; call it from the export task, and from the reaper on failure (depends on T052)
- [X] T058 [P] [US1] Create `packages/types/src/vault.ts` (exports, audit, error codes), export it from `packages/types/src/index.ts`, and add `vault` to `TWorkspaceSettingsTabs` in `packages/types/src/settings.ts` and `vault_export` to `IWebhook` in `packages/types/src/webhook.ts`
- [X] T059 [US1] Create `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts`, registered in `apps/web/store/workspace/index.ts`: polling only while a job is active; never keep a download link or transfer key in the store (depends on T058)
- [X] T060 [US1] Add the admin-only page in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `header.tsx`, its route in `apps/web/app/routes/core.ts`, the entry in `packages/constants/src/settings/workspace.ts`, the icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`, and hide it in `item-categories.tsx` when `is_vault_enabled` is false. Tabs are added story by story (depends on T059)
- [X] T061 [US1] Build the Exports tab in `apps/web/components/vault/exports/`: notice on private content, excluded personal items and retention (FR-011, FR-025), start, progress, warnings, download, delete, and a transfer key dialog that shows the key once (depends on T060)
- [X] T062 [US1] Build the History tab with filters in `apps/web/components/vault/history/` (depends on T060)
- [X] T063 [P] [US1] Add the `vault_export` option to `apps/web/components/web-hooks/form/individual-event-options.tsx` and its default in `form.tsx`, keeping it out of "all events" (depends on T058)
- [X] T064 [US1] Following the `translate` skill, add the strings of this story under `workspace_settings.settings.vault` in `packages/i18n/src/locales/*/workspace-settings.json` for all 22 locales (depends on T061, T062)

**Checkpoint**: An admin can export and download; all Story 1 tests pass. This is the MVP

---

## Phase 4: User Story 2 - Schedule backups and push them to our own storage (Priority: P2)

**Goal**: Recurring backups with retention, optionally delivered to customer storage, without giving anyone a way into internal networks

**Independent Test**: Run a schedule with a test destination, check delivery and expiry, then try destinations at internal addresses and confirm refusal (quickstart scenario 5)

### Tests for User Story 2

- [X] T065 [P] [US2] Test outbound safety in `apps/api/plane/tests/unit/vault/test_outbound.py`, for every destination type and for fetches: private, loopback, link-local, metadata (including `168.63.129.16`), shared and reserved ranges, IPv6 forms, changed DNS answers, redirects; one code for prohibited and unresolvable; operator approvals work only when self-managed
- [X] T066 [P] [US2] Extend `apps/api/plane/tests/unit/bg_tasks/test_url_security.py`: a body factory is called for each address tried, `require_https` applies to every hop, and defaults behave as before
- [X] T067 [P] [US2] Test destinations in `apps/api/plane/tests/unit/vault/test_destinations.py`: request signing without DNS or default credentials, multipart upload and abort, capped XML without entities, HTTPS headers, code mapping, no remote text kept
- [X] T068 [P] [US2] Test schedules in `apps/api/plane/tests/unit/vault/test_schedules.py`: next run per frequency and time zone, both daylight-saving changes, one catch-up run after an outage, overlap recorded as `skipped`, two dispatchers create one run, no effect on the manual limit, nothing runs with the switch off
- [X] T069 [P] [US2] Test deliveries in `apps/api/plane/tests/unit/vault/test_deliveries.py`: retry times, attempts recorded, final failure keeps the archive and notifies, delivery held when the confirming admin loses the role and released on confirmation
- [X] T070 [P] [US2] Test endpoints in `apps/api/plane/tests/contract/app/vault/test_schedules_destinations.py`: sixth schedule refused also under simultaneous requests, other workspace's destination refused, credentials never returned, `credentials_required`, test before save, schedule transfer key opens only later archives; extend `test_access_matrix.py` with the new routes

### Implementation for User Story 2

- [X] T071 [P] [US2] Block all addresses that are not globally routable, and `168.63.129.16`, in `apps/api/plane/utils/ip_address.py`, keeping the operator allowlists effective
- [X] T072 [P] [US2] Add the body factory and `require_https` to `apps/api/plane/utils/url_security.py` with unchanged defaults (D9)
- [X] T073 [US2] Implement `apps/api/plane/vault/outbound.py`: send without redirects, fetch with at most 5, HTTPS except for approved internal addresses, Vault allowlists only, time limits, mapping to the contract's codes. All Vault code must connect through it (depends on T071, T072)
- [X] T074 [US2] Implement validation and offline signing for S3-type storage with multipart upload in `apps/api/plane/vault/destinations/s3.py`, and `gcs.py` and `s3_compatible.py` in the same directory on top of it (decision 8; depends on T073)
- [X] T075 [P] [US2] Implement the HTTPS endpoint destination in `apps/api/plane/vault/destinations/https.py`, per "HTTPS delivery request" in contracts/api.md (depends on T073)
- [X] T076 [P] [US2] Implement in-product and email notices to all current workspace admins in `apps/api/plane/vault/notifications.py`, with templates `vault_failure.html` and `vault_destination_changed.html` in `apps/api/templates/emails/notifications/`. Pass ids to the email task
- [X] T077 [US2] Implement create, change, test, confirm and delete in `apps/api/plane/vault/destinations/service.py`, enforcing `VaultDestination.address` and `VaultDestination.credentials_encrypted` (data-model.md), with notices and audit (depends on T074, T075, T076)
- [X] T078 [US2] Implement validation, next-run calculation, the limit of 5 under a workspace row lock, pause and resume, and schedule transfer keys in `apps/api/plane/vault/schedules.py` (D11), enforcing `VaultBackupSchedule.frequency`, `VaultBackupSchedule.day_of_month`, `VaultBackupSchedule.timezone` and `VaultBackupSchedule.retention_days` (data-model.md)
- [X] T079 [US2] Add the one-minute dispatcher with `SKIP LOCKED` to `apps/api/plane/bgtasks/vault_maintenance_task.py` and `apps/api/plane/celery.py`: creates scheduled exports, records skips and enqueues due deliveries (depends on T078)
- [X] T080 [US2] Implement `apps/api/plane/bgtasks/vault_delivery_task.py` and add it to `CELERY_IMPORTS`: claim by token, check the confirming admin immediately before sending, stream only the encrypted archive, record the attempt, schedule retries, set `failing` and notify at the end. Create the delivery when a scheduled export completes in `vault_export_task.py`, and send the notice for a finally failed backup there and in the reaper (depends on T077, T079)
- [X] T081 [US2] Add schedule, destination and delivery endpoints in `apps/api/plane/app/views/vault/schedule.py` and `apps/api/plane/app/views/vault/destination.py`, with serializers in `apps/api/plane/app/serializers/vault.py` and routes in `apps/api/plane/app/urls/vault.py` (depends on T077, T078, T080)
- [X] T082 [P] [US2] Include `entity_name="vault"` in the list, unread and mark-all-read queries of `apps/api/plane/app/views/notification/base.py`, with a test in `apps/api/plane/tests/contract/app/vault/test_notifications.py`
- [X] T083 [P] [US2] Render Vault notifications, which have no work item, in `apps/web/components/workspace-notifications/sidebar/notification-card/item.tsx` and `content.tsx`, linking to the Vault page
- [X] T084 [US2] Extend `packages/types/src/vault.ts`, `apps/web/services/vault.service.ts` and `apps/web/store/workspace/vault.store.ts`, and build the Backups tab in `apps/web/components/vault/backups/` and `apps/web/components/vault/destinations/`: schedule form with time zone and retention notices (FR-011, FR-025), destination forms with write-only credentials, test, confirmation banner, delivery history (depends on T081)
- [X] T085 [US2] Following the `translate` skill, add this story's strings to `packages/i18n/src/locales/*/workspace-settings.json` and `notification.json` for all 22 locales (depends on T084, T083)

**Checkpoint**: Backups run, are delivered and expire on their own; internal addresses are refused

---

## Phase 5: User Story 3 - Clone a workspace into a new one (Priority: P2)

**Goal**: Turn an archive into a new, separate workspace, completely or not at all, granting nobody access they did not accept

**Independent Test**: Clone an archive with known content and compare; confirm the source is unchanged, nobody else was added and nothing was sent out (quickstart scenarios 6 and 7)

### Tests for User Story 3

- [X] T086 [P] [US3] Create a builder for correctly signed hostile archives in `apps/api/plane/tests/vault_hostile.py`: paths outside the archive, links, devices, extension headers, duplicates, trailing data, extreme expansion, false manifest claims, oversized records, unknown fields, deleted markers, foreign ids, invalid roles, stored queries, script in HTML
- [X] T087 [P] [US3] Test `apps/api/plane/tests/unit/vault/test_import_reader.py`: each structural attack is rejected within memory limits, and tampering, a wrong key and a missing key give the same `archive_not_openable` (depends on T086)
- [X] T088 [P] [US3] Test `apps/api/plane/tests/unit/vault/test_adjustments.py`: each operation and helper, the full set validated before the first is applied, position and name in errors, attribute access and underscore paths refused, protected fields refused, output and time limits
- [X] T089 [P] [US3] Test `apps/api/plane/tests/unit/vault/test_import_validate.py`: field limits, HTML sanitization, recomputed view queries, cleared references, attachment type and size limits, deleted records skipped and reported, archives with custom roles refused (depends on T086)
- [X] T090 [P] [US3] Test `apps/api/plane/tests/unit/vault/test_import_clone.py`: round trip of all types with dates and authors, new ids everywhere, mentions, embedded images and filter JSON rewritten, source unchanged, no webhook, notification or activity task dispatched, injected failure at each stage leaves no rows or files
- [X] T091 [P] [US3] Test `apps/api/plane/tests/unit/vault/test_import_people.py`: only the caller becomes a member, roles limited, admin invitations confirmed one by one, no hint of accounts elsewhere, private pages hidden until the owner joins, linking on joining, project roles capped
- [X] T092 [P] [US3] Test flagged invitations in `apps/api/plane/tests/contract/app/vault/test_invitations.py`: all three acceptance paths, no `token`, `invite_link` or `message` in session and token API lists, active members keep their role, ordinary invitations unchanged
- [X] T093 [P] [US3] Test `apps/api/plane/tests/contract/app/vault/test_clone.py`: `slug_taken`, `workspace_creation_disabled`, creator-only access, upload parts and size limits, replaced part detected, `summary_version`, cancel, 10 per hour also under simultaneous requests, removed source admin stops the job; extend `test_access_matrix.py`

### Implementation for User Story 3

- [X] T094 [US3] Extend `apps/api/plane/vault/registry.py` with import data: natural keys, adjustable fields (excluding all that FR-062 protects), identifiers inside JSON and HTML, write order and recomputed fields
- [X] T095 [P] [US3] Implement `apps/api/plane/vault/imports/reader.py`: opening rules 1–5 of contracts/archive-format.md with authorization by source admin or transfer key, then the structural pass one 512-byte header at a time (D1), running limits, manifest match, gzip expansion limits. Accept only format 1.0 for now; T126 adds the version window
- [X] T096 [P] [US3] Implement `apps/api/plane/vault/imports/adjustments.py`: strict validation, six operations, helpers and limits (D17). Never use `str.format` (depends on T094)
- [X] T097 [US3] Implement record validation and sanitization in `apps/api/plane/vault/imports/validate.py`, in the order of data-model.md "Import validation order", using `validate_html_content`, `sanitize_filename`, model field validation, attachment settings and `issue_filters` (depends on T095, T096)
- [X] T098 [US3] Implement `apps/api/plane/vault/imports/people.py` (D10): proposals enforcing `VaultMemberProposal.archived_role`, `VaultMemberProposal.proposed_role`, `VaultMemberProposal.state` and `VaultMemberProposal.admin_role_confirmed` (data-model.md), matching among target members only, placeholder users, invitations and claims (depends on T094)
- [X] T099 [US3] Implement the versioned summary in `apps/api/plane/vault/imports/plan.py`, in the shape given in contracts/api.md; compute it again when writing (depends on T097, T098)
- [X] T100 [US3] Implement `apps/api/plane/vault/imports/write.py` for Clone (D8): attachments to new keys recorded in the ledger, then one transaction with bulk writes, `uuid5` ids, reference rewriting, restored dates, sequences, `VaultImportedRecord` and `VaultImportedIdentity` rows, temporary slug renamed last, digest recomputed, rights rechecked before each group and before commit (depends on T099)
- [X] T101 [P] [US3] Implement part forms, completion with recorded size and ETag, and sequential reading in `apps/api/plane/vault/imports/upload.py` (D7), enforcing `VaultUploadPart.number` and the `uploading` rule (data-model.md)
- [X] T102 [US3] Implement submit, confirm, cancel and rate limits under an advisory lock in `apps/api/plane/vault/imports/service.py`, for source kinds `archive` and `upload`; encrypt `VaultImportJob.transfer_key_encrypted` and delete it when the job ends (data-model.md); audit both workspaces when the source is Vault-held (depends on T101, T099)
- [X] T103 [US3] Implement `apps/api/plane/bgtasks/vault_import_task.py` and add it to `CELERY_IMPORTS`: validation, writing, final report, failure cleanup, then invitation emails by invitation id without saving the message (decision 5). Add confirmation and upload expiry to the reaper in `vault_maintenance_task.py` (depends on T100, T102)
- [X] T104 [US3] Enforce `WorkspaceMemberInvite.requires_verified_email` (data-model.md) in `apps/api/plane/app/views/workspace/invite.py` (both acceptance views), `apps/api/plane/authentication/utils/workspace_project_join.py`, `apps/api/plane/app/serializers/workspace.py` and `apps/api/plane/api/serializers/invite.py`. Omit `token`, `invite_link` and `message`; leave an active member's role unchanged (decision 6)
- [X] T105 [US3] Add the identity-linking task to `apps/api/plane/bgtasks/vault_maintenance_task.py`, called after commit from all three acceptance paths: move placeholder references in that workspace only, create capped project memberships, set `linked_user` (depends on T104, T098)
- [X] T106 [P] [US3] Return `is_imported` from work item, comment and page detail in `apps/api/plane/app/serializers/issue.py` and `apps/api/plane/app/serializers/page.py` without a query per comment, and show an "Imported" label in `apps/web/components/issues/issue-detail/main-content.tsx`, `apps/web/components/comments/card/` and `apps/web/components/pages/header/`
- [X] T107 [US3] Add `/api/vault/imports/` and its job routes in `apps/api/plane/app/views/vault/import_job.py`, with serializers and routes in the existing Vault files. Share the per-job views with Migrate (depends on T103)
- [X] T108 [US3] Extend the Vault types, service and store with imports, and build shared components in `apps/web/components/vault/imports/`: source selection, part upload with progress and retry, summary, people selection with confirmation of each admin role, and report (depends on T107)
- [X] T109 [US3] Add "Create from archive" to `apps/web/app/(all)/create-workspace/page.tsx`, hidden when Vault or workspace creation is off, listing the caller's Clone jobs so that one can be resumed (depends on T108)
- [X] T110 [US3] Following the `translate` skill, add this story's strings to `workspace-settings.json`, `workspace.json` and `common.json` in `packages/i18n/src/locales/*/` for all 22 locales (depends on T109, T106)

**Checkpoint**: An archive can be cloned from a Vault copy or an upload; hostile archives change nothing

---

## Phase 6: User Story 4 - Restore or migrate into an existing workspace (Priority: P3)

**Goal**: Load an archive into an existing workspace with original identifiers, showing the effect first and never touching other workspaces

**Independent Test**: Back up, change and delete items, restore under each choice and compare; try as a non-admin and with identifiers of another workspace (quickstart scenario 8)

### Tests for User Story 4

- [X] T111 [P] [US4] Test `apps/api/plane/tests/unit/vault/test_import_migrate.py`: identifiers preserved, existing records kept by default, replacement and restore only when chosen, the three kinds of since-deleted item (D8), renamed natural keys and work-item numbers, failure at each stage restores the prior state including replaced records
- [X] T112 [P] [US4] Test `apps/api/plane/tests/unit/vault/test_import_isolation.py`, for every registry type: an identifier in use in another workspace, live or deleted, refuses the whole import with the fixed text; a race at write time rolls back; the other workspace is unchanged
- [X] T113 [P] [US4] Test `apps/api/plane/tests/contract/app/vault/test_migrate.py`: target admin required at submission, confirmation and writing, `import_in_progress`, a waiting preview does not block, `plan_changed`, roles and status of members unchanged; extend `test_access_matrix.py`

### Implementation for User Story 4

- [X] T114 [US4] Implement identifier ownership across all workspaces with `all_objects`, conflicts, since-deleted detection and natural-key renaming in `apps/api/plane/vault/imports/conflicts.py`, and add them to the summary in `plan.py`
- [X] T115 [US4] Extend `apps/api/plane/vault/imports/write.py` for Migrate: preserved ids, updates filtered on the target workspace, `VaultImportJob.conflict_policy` and `VaultImportJob.restore_deleted` (data-model.md), return to `awaiting_confirmation` when the plan has changed (depends on T114)
- [X] T116 [US4] Extend `apps/api/plane/vault/imports/service.py` and `vault_import_task.py` for Migrate, including the one-import-per-target rule of `VaultImportJob.target_workspace` (data-model.md) and claims by unmatched members (depends on T115)
- [X] T117 [US4] Add `POST` and `GET W/imports/` and the `W/imports/{id}` job routes to `apps/api/plane/app/views/vault/import_job.py` and `apps/api/plane/app/urls/vault.py` (depends on T116)
- [X] T118 [US4] Build the Imports tab in `apps/web/components/vault/imports/` from the shared components, adding "Restore" on an available archive, conflict and restore choices with their consequences, and handling of `plan_changed` (depends on T117)
- [X] T119 [US4] Following the `translate` skill, add this story's strings to `packages/i18n/src/locales/*/workspace-settings.json` for all 22 locales (depends on T118)

**Checkpoint**: A backup can be restored into its own workspace with predictable results

---

## Phase 7: User Story 5 - Move between self-managed and Cloud (Priority: P3)

**Goal**: Import on another instance with only the archive and its transfer key, by upload or from a web address

**Independent Test**: Export on one instance and import on a second without shared secrets; repeat with a wrong key, a changed archive and internal addresses (quickstart scenario 9)

### Tests for User Story 5

- [X] T120 [P] [US5] Test `apps/api/plane/tests/unit/vault/test_import_fetch.py`: HTTPS at every hop, 5 redirects, prohibited targets at each hop, size and time limits, no detail of the location in responses, address masked in status, audit and logs and deleted when the job ends
- [X] T121 [P] [US5] Test `apps/api/plane/tests/unit/vault/test_cross_instance.py` with two sets of instance keys: archive and schedule transfer keys, key of another archive or instance refused, file without a key refused even on its own instance, external sign-in matched only for the same issuer, matching by verified email
- [X] T122 [P] [US5] Test `apps/api/plane/tests/unit/vault/test_import_versions.py`: current and two previous minor versions accepted with their adjustments, others refused before decryption with both version numbers
- [X] T123 [P] [US5] Test in `apps/api/plane/tests/contract/app/vault/test_import_url.py` the limits of 5 per user and 5 per target per hour under simultaneous requests, and both user limits for a Clone from an address

### Implementation for User Story 5

- [X] T124 [US5] Implement streaming into Vault storage through `apps/api/plane/vault/outbound.py` in `apps/api/plane/vault/imports/fetch.py`, with progress, ledger rows and cleanup (D7)
- [X] T125 [US5] Accept source kind `url` in `apps/api/plane/vault/imports/service.py` and `vault_import_task.py`, enforcing `VaultImportJob.source_url_encrypted` and `VaultImportJob.source_url_masked` (data-model.md) and the hourly limits (depends on T124)
- [X] T126 [US5] Implement the version window in `apps/api/plane/vault/imports/versions.py` and use it in `reader.py` before decryption
- [X] T127 [US5] Match external sign-in references by provider and issuer, using the manifest's `identity_issuers`, in `apps/api/plane/vault/imports/people.py`
- [X] T128 [US5] Add the web address source with clear refusals to `apps/web/components/vault/imports/`, for both Clone and Migrate (depends on T125)
- [X] T129 [US5] Following the `translate` skill, add this story's strings to `packages/i18n/src/locales/*/workspace-settings.json` for all 22 locales (depends on T128)

**Checkpoint**: Archives move between instances with nothing shared but the transfer key

---

## Phase 8: User Story 6 - Demonstrate deletion, retention and access guarantees (Priority: P3)

**Goal**: A reviewer can confirm who accessed archives, that deleted data is gone, and that recovery needs two people and is never silent

**Independent Test**: Perform each audited action and check its record; expire an archive and delete a workspace and confirm neither can be retrieved (quickstart scenarios 11 and 12)

### Tests for User Story 6

- [X] T130 [P] [US6] Test `apps/api/plane/tests/unit/vault/test_audit_coverage.py`: every action listed for `VaultAuditEvent.action` (data-model.md) is produced by a real flow with actor, origin and outcome, without secrets or links; rows older than the retention period, and only those, are removed
- [X] T131 [P] [US6] Test `apps/api/plane/tests/unit/vault/test_retention_guarantees.py`: an expired archive gives 410 at once and its object is gone after the sweep; it cannot be imported; deleting a workspace leaves no object, credential, key or ledger row
- [X] T132 [P] [US6] Test `apps/api/plane/tests/unit/vault/test_recovery.py` end to end, with offline shares opened outside the service: workspace admin confirmation, two different approvers, 72-hour expiry, one custodian group is not enough, all workspace admins notified, wrong workspace refused
- [X] T133 [P] [US6] Test `apps/api/plane/tests/unit/vault/test_key_commands.py`: after rewrapping, workspace key rotation and new recovery slots, every unexpired archive still opens; `vault_open_recovery_share` runs without a database
- [X] T134 [P] [US6] Test `apps/api/plane/tests/contract/app/vault/test_recovery_api.py`: instance and workspace routes, roles, transfer key returned once, capsule only after approval; extend `test_access_matrix.py`

### Implementation for User Story 6

- [X] T135 [US6] Add daily removal of audit rows past `VAULT_AUDIT_RETENTION_DAYS` to `apps/api/plane/bgtasks/vault_maintenance_task.py` and `apps/api/plane/celery.py`
- [X] T136 [US6] Implement `apps/api/plane/vault/recovery.py` (D3): request, customer confirmation issuing a recovery transfer key, approvals per `VaultRecoveryApproval.approver` and expiry per `VaultRecoveryRequest.expires_at` (data-model.md), sealed capsule, checked shares added as `transfer_split` slots and re-signed. Add the template `vault_recovery.html` in `apps/api/templates/emails/notifications/` and notify all workspace admins at each step
- [X] T137 [US6] Open archives through a pair of `transfer_split` slots in `apps/api/plane/vault/imports/reader.py` (depends on T136)
- [X] T138 [US6] Add instance endpoints in `apps/api/plane/license/api/views/vault.py` with routes in `apps/api/plane/license/urls.py`, and workspace endpoints in `apps/api/plane/app/views/vault/recovery.py` with routes in `apps/api/plane/app/urls/vault.py` (depends on T136)
- [X] T139 [P] [US6] Create `apps/api/plane/db/management/commands/vault_open_recovery_share.py`: reads the private key from a file or prompt, never from an argument, and needs no database
- [X] T140 [P] [US6] Create commands `vault_rewrap_keys` (including stored credentials, import addresses and transfer keys), `vault_rotate_workspace_key` and `vault_add_recovery_slots` in `apps/api/plane/db/management/commands/`, safe to run again after an interruption
- [X] T141 [US6] Add recovery requests, approval, capsule download and share submission to `apps/admin/app/(all)/(dashboard)/workspace/page.tsx` with components in `apps/admin/components/workspace/`, and the calls in `packages/services/src/instance/instance.service.ts` (depends on T138)
- [X] T142 [US6] Show pending recovery requests, with confirmation and the one-time transfer key, in `apps/web/components/vault/history/` (depends on T138)
- [X] T143 [US6] Following the `translate` skill, add this story's strings to `packages/i18n/src/locales/*/workspace-settings.json` for all 22 locales (depends on T142)

**Checkpoint**: All stories work; guarantees can be checked from the product

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Release conditions across all stories

- [X] T144 [P] Write `docs/vault.md`, linked from `deployments/cli/community/README.md` and `deployments/aio/community/README.md`: setup, the added worker, key backup and rotation, recovery for custodians, approved internal addresses, and a self-managed to Cloud walkthrough for admins (SC-012)
- [X] T145 [P] Test in `apps/api/plane/tests/unit/vault/test_no_secret_leaks.py` that links, keys, credentials and full addresses are absent from logs, `APIActivityLog`, audit rows and Celery messages, across export, delivery, import and recovery
- [X] T146 [P] Test in `apps/api/plane/tests/unit/vault/test_outbound_only.py` that no module in `apps/api/plane/vault/` except `outbound.py` imports `requests` or opens connections to user-supplied addresses, and that no asset route can reach a Vault object (FR-020)
- [X] T147 Extend `apps/api/plane/db/management/commands/create_dummy_data.py` as needed and run quickstart scenario 10. Record export time, worker memory, snapshot and import transaction duration, and list response times in `docs/vault.md`; fix what misses the plan's performance goals (depends on T144)
- [X] T148 Check every Vault screen in `apps/web/components/vault/` with the keyboard and a screen reader, and run the `react-doctor` skill; fix findings
- [X] T149 Run a security review of the whole feature against the "Main Risks" table in `specs/001-workspace-vault/plan.md`; fix findings and add a regression test in `apps/api/plane/tests/unit/vault/` for each
- [X] T150 Run the full API suite, `uv run ruff check .` in `apps/api`, `pnpm check`, `pnpm --filter=@plane/i18n sync:check` and `makemigrations --check`; existing exporter, webhook, invitation and URL-security tests must pass, the exporter tests unmodified (FR-068) (depends on T149, T148)
- [X] T151 Run all scenarios of `specs/001-workspace-vault/quickstart.md` against `docker-compose-local.yml` and fix what fails (depends on T150)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ───────────┐
                              ├─► US3 ─► US4 ────┼─► US5 ─► Polish
                              └─► US6 (see below)┘
```

- **US1**: needs only the foundation.
- **US2**: needs US1's export task.
- **US3**: needs US1's registry and archives. It does not need US2.
- **US4**: needs US3's import pipeline.
- **US5**: needs T073 from US2 and the pipeline from US3; Migrate by address also needs US4.
- **US6**: retention, audit and key tasks need US1. T137 needs US3's reader; T130 covers actions of every story, so finish it last.
- **Polish**: after all stories. Vault is switched on for customers only then.

The stories build on one another because all of them use the archive from US1. Each can still be tested alone at its checkpoint.

### Within Each User Story

- Tests first, then domain code, tasks, endpoints, interface, translations.
- Tasks touching `registry.py`, `vault_maintenance_task.py`, `settings/common.py`, `app/serializers/vault.py`, `app/urls/vault.py`, `test_access_matrix.py`, the Vault store or the locale files must not run at the same time, even across stories.

### Parallel Opportunities

- Foundation: the eight test tasks together; then T021 with T022; T029 and T030 at any time.
- After US1: US2 and US3 by different people, apart from the shared files above.
- In every story: all test tasks marked [P].

---

## Parallel Examples

```text
US1: T037 T038 T039 T040 T041 T042 T043 T044 T045; later T056 with T054
US2: T065 T066 T067 T068 T069 T070; then T071 T072 T076
US3: T086 T088 T090 T091 T092 T093; then T087 T089; later T101 with T095
US4: T111 T112 T113
US5: T120 T121 T122 T123; then T124 with T126 and T127
US6: T130 T131 T132 T133 T134; then T139 T140
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phases 1 and 2.
2. Complete Phase 3.
3. **Stop and validate** with quickstart scenarios 1–4, and scenario 13 apart from schedules.

The MVP is a usable on-demand backup for internal testing. An archive can be read back only once US3 exists.

### Incremental Delivery

US2 adds scheduled backups, US3 Clone, US4 restore, US5 moves, US6 recovery and proof. Each step can be merged with the switch off.

### Release gates outside these tasks

People, not code, must settle these before customers get access: the spec decisions marked **Confirm** (1, 5, 7 and private content), and the points under "Open points" in research.md.

---

## Notes

- Custom roles (FR-057, and part of FR-008) wait for the Grants model. Until then, archives containing them are refused (T089, T097).
- Commit after each task or logical group. Open pull requests against `preview`.
