---

description: "Task list for Workspace Export, Backup & Migration (Vault)"
---

# Tasks: Workspace Export, Backup & Migration ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The success criteria (SC-004 to SC-009, SC-012) require validation and security suites, and `AGENTS.md` requires unit tests for every feature. Write each test first and confirm that it fails.

**Organization**: Tasks are grouped by user story. Story 6 comes first among the P2 stories because the spec requires it before partner rollout.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no unfinished dependency)
- **[Story]**: The user story the task belongs to

## Conventions for every task

- Paths are relative to the repository root.
- "R1" to "R25" and "F1" to "F29" refer to [research.md](./research.md). Field rules are defined in [data-model.md](./data-model.md) and are cited, not repeated.
- New `.py`, `.ts` and `.tsx` files need the `COPYRIGHT.txt` header.
- Generate migrations with `uv run python manage.py makemigrations db -n <name>` from `apps/api`, and commit `migrations_lockfile.txt` with them. Never edit the lockfile by hand.
- Celery tasks receive job IDs only. Links, credentials, transfer secrets and storage keys never reach logs, task arguments, audit details or error text.
- Run API tests with `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest <path>`, using paths relative to `apps/api`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton, settings, queue and bucket

- [X] T001 Create empty packages `apps/api/plane/vault/` with subpackages `archive/`, `exporting/`, `importing/`, `transforms/` and `destinations/`, plus `apps/api/plane/app/views/vault/__init__.py` and `apps/api/plane/tests/unit/vault/__init__.py`. Create `apps/api/plane/app/urls/vault.py` with an empty `urlpatterns` and include it in `apps/api/plane/app/urls/__init__.py`
- [X] T002 Add every setting in `contracts/operator-configuration.md` except `CELERY_QUEUES` to `apps/api/plane/settings/common.py` and `apps/api/.env.example`, and route tasks named `plane.bgtasks.vault_*` to a `vault` queue with `CELERY_TASK_ROUTES`. Let `IS_SELF_MANAGED` be overridden by the environment, with default true (F18). Do not define a Django setting called `CELERY_QUEUES`: the `CELERY` namespace would pass it to Celery as configuration
- [X] T003 [P] Register `FEATURE_VAULT` with default `0` in `apps/api/plane/utils/instance_config_variables/core.py` (R21)
- [X] T004 [P] Make `apps/api/bin/docker-entrypoint-worker.sh` start the worker with `-Q "${CELERY_QUEUES:-celery,vault}"` (R22)
- [X] T005 [P] Provide the private Vault bucket: create it at startup in `docker-compose-local.yml` and `docker-compose-test.yml`, and extend `apps/api/plane/db/management/commands/create_bucket.py` to create `VAULT_S3_BUCKET_NAME` when it is set and MinIO is in use. Never give this bucket a public policy, and do not touch it from `update_bucket.py` (F6)
- [X] T006 [P] Pass the new variables through `docker-compose.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env`, `deployments/aio/community/variables.env` and `deployments/aio/community/start.sh`. Check that `deployments/swarm/community/swarm.sh` needs no change
- [X] T007 [P] Add a route for the Vault bucket to `plane-minio:9000` in `apps/proxy/Caddyfile.ce`. Give that route its own body limit, large enough for the upload part sizes in `contracts/operator-configuration.md`, and leave `FILE_SIZE_LIMIT` in force on every other route. `apps/proxy/Caddyfile.aio.ce` has no bucket route because that image uses external storage; add a comment there saying so instead of a route
- [X] T008 Set test values for the Vault bucket, a master key and a recovery public key in `apps/api/plane/settings/test.py`, with `FEATURE_VAULT` off by default so tests turn it on explicitly

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Keys, container, tables, ledger, job control, audit, access checks and the settings page shell

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T009 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_config.py`: Vault is unavailable when a required value is missing or malformed, when the bucket equals `AWS_S3_BUCKET_NAME`, or when `VAULT_RECOVERY_KEY` is present in a normal service; internal allowlists are ignored when `IS_SELF_MANAGED` is false; the rest of the app still starts
- [X] T010 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_keys.py`: wrap and unwrap with both providers (KMS mocked), rotation keeps old versions readable, credentials bound to one row ID fail for another, recovery copy present only when enabled and decryptable only with the private key, and errors contain no key material
- [X] T011 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_container.py`: round trips at 0 bytes, one segment and several segments, plus rejection of a changed byte in every section, reordered, missing and trailing segments, oversized core or slots, and unsupported versions. Cover all five rows of the origin table in `contracts/archive-format.md`, including an archive re-encrypted by a transfer secret holder with the workspace slot left in place
- [X] T012 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_jobs.py` using real concurrent connections: one of two simultaneous manual requests wins, manual and scheduled jobs do not block each other, a worker with an old `run_token` cannot change a job, and a silent job is failed and replaced within 30 minutes
- [X] T013 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_storage.py`: the ledger row exists before the object, all object versions and unfinished uploads are deleted, keys reveal no workspace details, and the uploads bucket is refused
- [X] T014 [P] Unit tests in `apps/api/plane/tests/unit/vault/test_audit.py`: unlisted detail keys are refused, `save()` refuses updates, and the trigger rejects updates and early deletes (install the trigger in the test, since the suite runs without migrations). Also check that a failed audit write rolls back the action, and that `NUM_PROXIES` selects the client address
- [X] T015 [P] Contract tests in `apps/api/plane/tests/contract/app/test_vault_access_app.py` against a minimal view using the base class: `404` when switched off, `401` signed out, an identical `403` for members, guests, removed admins, admins of other workspaces and unknown workspaces, throttling at 60 a minute, `Cache-Control: no-store`, refusal of API keys, and an audit entry for each refusal

### Implementation

- [X] T016 Implement `apps/api/plane/vault/config.py`: typed settings, the R25 and spec limits, `is_enabled()` read from instance configuration on every call, and `is_configured()` with a safe log message
- [X] T017 Create the foundation models in `apps/api/plane/db/models/vault.py` and export them from `apps/api/plane/db/models/__init__.py`. Follow these definitions in `data-model.md`, including the export job constraints for one manual and one scheduled job in flight:
  - `data-model.md` `VaultWorkspaceSettings.workspace`, `VaultWorkspaceSettings.recovery_enabled`, `VaultWorkspaceSettings.recovery_changed_by`, `VaultWorkspaceSettings.recovery_changed_at`
  - `data-model.md` `VaultWorkspaceKey.id`, `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.version`, `VaultWorkspaceKey.is_active`, `VaultWorkspaceKey.provider_key_id`, `VaultWorkspaceKey.wrapped_key`, `VaultWorkspaceKey.recovery_wrapped_key`, `VaultWorkspaceKey.recovery_key_id`
  - `data-model.md` `VaultExportJob.workspace`, `VaultExportJob.trigger`, `VaultExportJob.status`, `VaultExportJob.initiated_by`, `VaultExportJob.run_token`, `VaultExportJob.heartbeat_at`, `VaultExportJob.progress`, `VaultExportJob.started_at`, `VaultExportJob.completed_at`, `VaultExportJob.reason`, `VaultExportJob.counts`, `VaultExportJob.warnings`, `VaultExportJob.transfer_key` (`schedule` and `scheduled_for` are added in T072)
  - `data-model.md` `VaultArchive.job`, `VaultArchive.workspace`, `VaultArchive.workspace_key`, `VaultArchive.stored_object`, `VaultArchive.format_version`, `VaultArchive.size_bytes`, `VaultArchive.content_sha256`, `VaultArchive.is_transferable`, `VaultArchive.expires_at`, `VaultArchive.purged_at`
  - `data-model.md` `VaultStoredObject.key`, `VaultStoredObject.purpose`, `VaultStoredObject.bucket`, `VaultStoredObject.multipart_upload_id`, `VaultStoredObject.workspace_id`, `VaultStoredObject.owner_id`, `VaultStoredObject.state`, `VaultStoredObject.delete_after`
  - `data-model.md` `VaultAuditEvent.id`, `VaultAuditEvent.created_at`, `VaultAuditEvent.workspace_id`, `VaultAuditEvent.workspace_slug`, `VaultAuditEvent.actor_id`, `VaultAuditEvent.actor_email`, `VaultAuditEvent.actor_type`, `VaultAuditEvent.action`, `VaultAuditEvent.outcome`, `VaultAuditEvent.job_id`, `VaultAuditEvent.ip_address`, `VaultAuditEvent.forwarded_for`, `VaultAuditEvent.user_agent`, `VaultAuditEvent.details`
- [X] T018 Generate the first migration, `vault_foundation`, in `apps/api/plane/db/migrations/` and add the reversible audit trigger to it. Keep the trigger SQL in `apps/api/plane/vault/audit_trigger.py` so the test can install the same statement (depends on T017)
- [X] T019 Implement `apps/api/plane/vault/keys.py` per R3 and R4: `local` and `aws_kms` providers, creation and versioning of workspace keys, HKDF derivation by purpose, encryption bound to a row ID, and the RSA-OAEP recovery copy. Never use `encrypt_data` (F8) (depends on T016, T017)
- [X] T020 Implement `apps/api/plane/vault/container.py` to `contracts/archive-format.md`: streaming writer, streaming verifier, ranged reader, workspace and transfer slots, and origin MAC. The reader reports whether the source is proven and which key record identifies it (depends on T019)
- [X] T021 Implement `apps/api/plane/vault/storage.py` per R9: bucket client, ledger, streaming multipart upload with checksums and four parallel parts, size check on completion, 10-minute presigned download links, and deletion of all versions and unfinished uploads (depends on T016, T017)
- [X] T022 Implement `apps/api/plane/vault/audit.py` per R20: action names, listed detail keys per action, writing within the caller's transaction, and a client address helper that honours `NUM_PROXIES`. Do not change `get_client_ip`, which other features use (depends on T017)
- [X] T023 Implement `apps/api/plane/vault/jobs.py` per R8: conditional claim, token-checked state changes, and a heartbeat thread with its own database connection. Progress is written through that connection too, because the export's own snapshot transaction would hide it until commit. Put reaping and re-queueing helpers here (depends on T017, T022)
- [X] T024 Implement `VaultBaseView` in `apps/api/plane/app/views/vault/base.py`, applying the six rules in `contracts/rest-api.md` in order. Check the switch before authentication, use session authentication only (F16), read the role from the primary database, and require the admin role directly rather than through `WorkSpaceAdminPermission` (F7). Add an error helper that produces the contract's error form (depends on T016, T022)
- [X] T025 [P] Add the commands `vault_generate_keys` and `vault_check` in `apps/api/plane/db/management/commands/`, including the check that the bucket refuses anonymous reads (depends on T019, T021)
- [X] T026 Create `apps/api/plane/bgtasks/vault_maintenance_task.py` with the 5-minute reaper for export jobs, register it in `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`, and add its beat entry in `apps/api/plane/celery.py`. Maintenance keeps running when the feature is off (depends on T023)
- [X] T027 [P] Expose `config.is_vault_enabled` in `apps/api/plane/license/api/views/instance.py` and add it to `packages/types/src/instance/base.ts`
- [X] T028 [P] Create `packages/types/src/vault.ts` with types for all payloads in `contracts/rest-api.md`, export it from `packages/types/src/index.ts`, and add the `vault` tab to `packages/types/src/settings.ts`
- [X] T029 Create `packages/services/src/vault/vault.service.ts` and `index.ts`, export them from `packages/services/src/index.ts`, and add shared helpers for error codes and polling, with vitest tests in `packages/services/src/vault/vault.service.test.ts` (depends on T028)
- [X] T030 Add the empty settings page in `apps/web/components/vault/` and the plumbing it needs (depends on T027, T029):
  - `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/` with `page.tsx` and `header.tsx`, and a route in `apps/web/app/routes/core.ts`
  - an admin-only tab in `packages/constants/src/settings/workspace.ts`, with its icon in `apps/web/components/settings/workspace/sidebar/item-icon.tsx`, hidden when `is_vault_enabled` is false
  - `apps/web/store/vault.store.ts`, registered in `apps/web/store/root.store.ts`

**Checkpoint**: `pytest plane/tests/unit/vault` passes and `vault_check` succeeds in the local stack

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a full export, watches it, and downloads one encrypted archive. Nobody else can.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 1. Export a workspace holding every content type and deleted items, compare the archive with the workspace, and confirm that every other kind of user is refused.

### Tests for User Story 1

- [X] T031 [US1] Create `apps/api/plane/tests/vault_fixtures.py`: a workspace builder covering every included model in `data-model.md` "Archive contents", deleted items of every type, deleted parents whose children are not yet marked, files with only `is_deleted` set, private pages, and planted secrets. Add an archive reader for tests that works without the import code
- [X] T032 [P] [US1] Unit test in `apps/api/plane/tests/unit/vault/test_registry.py` that fails if any model or field in `plane.db` is neither exported nor explicitly excluded, or if a foreign key has no parent rule
- [X] T033 [P] [US1] Unit tests in `apps/api/plane/tests/unit/vault/test_liveness.py`: for every exported model, no deleted row, row under a deleted ancestor, or deleted file appears; `SET_NULL` links to deleted rows are empty; archived, draft and triage content is included (FR-003, FR-004, SC-005)
- [X] T034 [P] [US1] Unit tests in `apps/api/plane/tests/unit/vault/test_export.py`: every reference resolves, planted secrets and platform storage URLs are absent, edits made during the export leave references intact, a missing attachment gives a named warning, a failed part or worker fails the job with no archive offered, and memory use stays bounded
- [X] T035 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_vault_exports_app.py` for each export endpoint except `DELETE`: with and without a trailing slash; missing acknowledgement; `409 export_in_progress`, `409 export_not_ready` and `410 export_expired`; `404` for another workspace's job; and refusal after demotion. Check that each download request creates a new link of at most 10 minutes and that no link or storage key appears in status, logs or audit entries

### Implementation for User Story 1

- [X] T036 [US1] Implement `apps/api/plane/vault/registry.py`: every model, field and parent link listed under "Archive contents" in `data-model.md`, allowed keys for JSON fields, write order, and the `transformable` list defined by `contracts/transforms.md`
- [X] T037 [US1] Implement `apps/api/plane/vault/exporting/liveness.py` and `apps/api/plane/vault/exporting/snapshot.py` per R6: `_base_manager` reads with server-side cursors in one `REPEATABLE READ` transaction, checks through all `CASCADE` parents, and recursive queries for the self-referencing trees (depends on T036)
- [X] T038 [US1] Implement `apps/api/plane/vault/exporting/people.py`: archive-specific person references, active members with the fields allowed by FR-005, other authors by display name only, and user mentions rewritten to references. Treat bot accounts as authors only, never as members (depends on T037)
- [X] T039 [US1] Implement `apps/api/plane/vault/archive/manifest.py` and `apps/api/plane/vault/archive/writer.py`: NDJSON records, random attachment names, and the manifest written last with counts, hashes, exclusions and warnings (depends on T020, T036)
- [X] T040 [US1] Implement `apps/api/plane/vault/exporting/attachments.py`: stream live, uploaded files with size and SHA-256, and warn about missing ones (depends on T037, T039)
- [X] T041 [US1] Implement `apps/api/plane/vault/exporting/publish.py` and `apps/api/plane/bgtasks/vault_export_task.py` per R7, and register the task in `CELERY_IMPORTS`. Stream records, attachments and manifest into one multipart upload, verify the parts and size, then create `VaultArchive` and complete the job in one token-checked transaction. Stop at the size, record and file limits with a readable reason, and stop if the workspace is deleted or the feature is switched off (depends on T038, T040, T021, T023)
- [X] T042 [US1] Extend `apps/api/plane/bgtasks/vault_maintenance_task.py` to send exports queued for more than 10 minutes to the queue again (depends on T041)
- [X] T043 [US1] Add the hand-run command `apps/api/plane/db/management/commands/vault_benchmark.py` for the 100,000 item timing (SC-001) and the 1,000 simultaneous trials (SC-009). Run it and record time and peak memory under "Measurements" in `specs/001-workspace-vault/quickstart.md`. If the export exceeds 20 minutes, add parallel readers sharing one snapshot to `apps/api/plane/vault/exporting/snapshot.py` before starting the interface tasks (depends on T041)
- [X] T044 [US1] Implement the start, list, status and download endpoints in `apps/api/plane/app/views/vault/exports.py`, with serializers in `apps/api/plane/app/serializers/vault.py` and routes in `apps/api/plane/app/urls/vault.py` that accept an optional trailing slash (R10, R24). Queue the task after commit. Refuse `transferable: true` with `400` until T112 (depends on T024, T041)
- [X] T045 [US1] Build `apps/web/components/vault/exports/`: a start dialog with the FR-006 notice and acknowledgement, a list with live status, warnings and expiry, and a download button that asks for a new link each time. State what is not included, and keep the page separate from the existing work item export (depends on T030, T044)
- [X] T046 [US1] Add the Story 1 strings to `packages/i18n/src/locales/en/workspace-settings.json` and every other locale with the `translate` skill, then run `pnpm --filter=@plane/i18n sync:check` (depends on T045)

**Checkpoint**: Story 1 works by itself. Do not enable the feature for customers before the retention tasks in Phase 4 are done, because nothing removes expired archives until then.

---

## Phase 4: User Story 6 - Prove who accessed workspace data and that deletion is honored (Priority: P2)

**Goal**: Admins can see every Vault action, archives are removed on time, webhooks can report exports, and platform recovery is controlled.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 6. Perform each available action, successful and refused, and match it to an entry. Move an archive past its expiry and confirm that it is gone.

### Tests for User Story 6

- [X] T047 [P] [US6] Unit tests in `apps/api/plane/tests/unit/vault/test_sweep.py`: expired, deleted, orphaned and half-written objects are removed with all versions; a failed removal is retried; permanent workspace deletion removes archives and keys; a soft-deleted workspace makes archives unavailable at once; the sweep runs with the feature off
- [X] T048 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_vault_governance_app.py`: usage, recovery setting with its acknowledgement, audit filters and read-only access, early archive deletion, and that no link, secret or credential appears
- [X] T049 [P] [US6] Unit tests in `apps/api/plane/tests/unit/vault/test_webhook_event.py`: the payload equals the one in `contracts/events-and-deliveries.md`, existing webhooks default to off and receive nothing, and failed exports send nothing
- [X] T050 [P] [US6] Unit tests in `apps/api/plane/tests/unit/vault/test_recovery.py` and contract tests in `apps/api/plane/tests/contract/app/test_vault_recovery_app.py`: non-instance admins are refused, the requester cannot approve, an approval lasts 24 hours and works once, only the named archive is affected, admins are notified, and recovery fails for archives made after it was turned off

### Implementation: retention, audit and usage

- [X] T051 [US6] Add the hourly sweep to `apps/api/plane/bgtasks/vault_maintenance_task.py` and `apps/api/plane/celery.py`: remove objects past their time or without an owner, set `purged_at` only after confirmed removal, and audit expiry (R9, FR-057)
- [X] T052 [US6] Add `DELETE exports/<job_id>` to `apps/api/plane/app/views/vault/exports.py`: the archive becomes unavailable immediately and the sweep removes it (depends on T051)
- [X] T053 [US6] Implement `GET vault`, `PATCH vault` and `GET vault/audit-events` in `apps/api/plane/app/views/vault/settings.py` and `apps/api/plane/app/views/vault/audit.py`, with serializers and routes. Turning recovery off creates a new key version without a recovery copy (R4)
- [X] T054 [US6] Build `apps/web/components/vault/overview/` and `apps/web/components/vault/audit/`: storage used, the notice that platform recovery exists, the setting with its warning, and a filterable audit list. Add early deletion to `apps/web/components/vault/exports/` (depends on T053, T052)

### Implementation: webhook event

- [X] T055 [US6] Add `data-model.md` `Webhook.export` to `apps/api/plane/db/models/webhook.py` and generate the migration `vault_webhook_export`
- [X] T056 [US6] Send `export.completed` after an export commits, from `apps/api/plane/bgtasks/vault_export_task.py` through `webhook_send_task` in `apps/api/plane/bgtasks/webhook_task.py`, to webhooks with the option on. Accept the option in `apps/api/plane/app/serializers/webhook.py` and `apps/api/plane/app/views/webhook/base.py`. Do not call `webhook_activity`: it does not filter unknown events and would send to every webhook (depends on T055)
- [X] T057 [US6] Add the export option to `packages/types/src/webhook.ts`, `apps/web/components/web-hooks/form/individual-event-options.tsx` and `apps/web/components/web-hooks/form/form.tsx`. Choosing "all" in `apps/web/components/web-hooks/create-webhook-modal.tsx` must leave exports off, and the form must say so (depends on T056)

### Implementation: platform recovery

- [X] T058 [P] [US6] Create `apps/api/plane/vault/notifications.py` with email to the workspace's current admins, and the template `apps/api/templates/emails/notifications/vault-recovery.html`
- [X] T059 [US6] Add the recovery model to `apps/api/plane/db/models/vault.py` and generate the migration `vault_recovery`. Follow `data-model.md` `VaultRecoveryRequest.archive_id`, `VaultRecoveryRequest.workspace_id`, `VaultRecoveryRequest.reason`, `VaultRecoveryRequest.requested_by`, `VaultRecoveryRequest.decided_by`, `VaultRecoveryRequest.status`, `VaultRecoveryRequest.approved_until`, `VaultRecoveryRequest.completed_at`
- [X] T060 [US6] Implement the recovery endpoints of `contracts/rest-api.md` in `apps/api/plane/license/api/views/vault.py`, with routes in `apps/api/plane/license/urls.py`, for instance admins only, with auditing (depends on T059)
- [X] T061 [US6] Implement `apps/api/plane/db/management/commands/vault_recover.py`: claim one approved request once, re-wrap that archive with the workspace's current key so its admins can download it normally, audit as `operator`, and notify them. Only this command reads `VAULT_RECOVERY_KEY`, and it never prints or stores plaintext (depends on T059, T058)
- [X] T062 [P] [US6] Add the commands `vault_rotate_keys` and `vault_rewrap_keys` in `apps/api/plane/db/management/commands/`, with tests in `apps/api/plane/tests/unit/vault/test_key_commands.py` showing that retained archives stay readable
- [X] T063 [US6] Build the recovery request page and the feature switch in `apps/admin/app/(all)/(dashboard)/vault/`, add its route in `apps/admin/app/routes.ts`, and link it from `apps/admin/hooks/use-sidebar-menu/core.ts` (depends on T060)
- [X] T064 [US6] Add the Story 6 strings, including the webhook option, to `packages/i18n/src/locales/*/workspace-settings.json` with the `translate` skill (depends on T054, T057)

**Checkpoint**: Stories 1 and 6 can go to design partners

---

## Phase 5: User Story 2 - Schedule backups and push them to our own storage (Priority: P2)

**Goal**: Recurring backups with chosen retention, optional delivery to customer storage, and prompt notice of failures.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 2. Run a schedule against a test destination, then break the destination and check delivery status, notification and the retained platform copy.

### Tests for User Story 2

- [X] T065 [P] [US2] Extend `apps/api/plane/tests/unit/bg_tasks/test_url_security.py` and `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py`: HTTPS-only mode, a request body that restarts for each address tried, `192.88.99.0/24` and `192.0.0.0/24` blocked, and existing callers unchanged
- [X] T066 [P] [US2] Unit tests in `apps/api/plane/tests/unit/vault/test_outbound.py`: refusal of internal, mixed, rebound and redirecting addresses over IPv4 and IPv6 for every destination type, connection tests and fetches; URLs with embedded credentials refused; size and time limits; general error messages; and a check that no socket is opened outside `apps/api/plane/vault/outbound.py` (SC-008)
- [X] T067 [P] [US2] Unit tests in `apps/api/plane/tests/unit/vault/test_schedules.py`: all four frequencies, short months, skipped and repeated hours at clock changes, a timezone change, one backup after downtime, and a skipped run recorded while the previous one is running
- [X] T068 [P] [US2] Unit tests in `apps/api/plane/tests/unit/vault/test_deliveries.py`: S3-protocol and signed HTTPS delivery to the contract, retries at about 1, 5 and 30 minutes, no retry for refused addresses or credentials, the platform copy kept, aborted uploads cleaned up, lost workers recovered, blank credentials refused, and a pause when the confirming admin loses rights
- [X] T069 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_vault_backups_app.py` for all schedule and destination endpoints: every role, write-only credentials, `credentials_required` on an address change, `address_not_allowed`, limits of 10, `signing_secret` shown once, and destinations of other workspaces refused in schedules

### Implementation for User Story 2

- [X] T070 [US2] Extend `apps/api/plane/utils/url_security.py` with `require_https` and a body factory, and `apps/api/plane/utils/ip_address.py` with the two blocked ranges (R13, F10, F11)
- [X] T071 [US2] Implement `apps/api/plane/vault/outbound.py` as the only route to customer addresses: Vault's own allowlists, HTTPS only, refusal of embedded credentials, size and total-time limits, and general errors. Deliveries never follow redirects; fetches recheck each one (depends on T070)
- [X] T072 [US2] Add the backup models and `VaultExportJob.schedule` and `VaultExportJob.scheduled_for` to `apps/api/plane/db/models/vault.py`, and generate the migration `vault_backups`. Follow these definitions:
  - `data-model.md` `VaultExportJob.schedule`, `VaultExportJob.scheduled_for`
  - `data-model.md` `VaultDestination.workspace`, `VaultDestination.name`, `VaultDestination.type`, `VaultDestination.endpoint_url`, `VaultDestination.bucket`, `VaultDestination.region`, `VaultDestination.prefix`, `VaultDestination.credentials`, `VaultDestination.signing_secret`, `VaultDestination.confirmed_by`, `VaultDestination.confirmed_at`, `VaultDestination.paused_at`, `VaultDestination.pause_reason`
  - `data-model.md` `VaultSchedule.workspace`, `VaultSchedule.destination`, `VaultSchedule.frequency`, `VaultSchedule.minute`, `VaultSchedule.hour`, `VaultSchedule.weekday`, `VaultSchedule.day_of_month`, `VaultSchedule.retention_days`, `VaultSchedule.is_active`, `VaultSchedule.next_run_at`, `VaultSchedule.last_run_at`, `VaultSchedule.transfer_key`
  - `data-model.md` `VaultDelivery.job`, `VaultDelivery.destination`, `VaultDelivery.destination_name`, `VaultDelivery.status`, `VaultDelivery.attempts`, `VaultDelivery.next_attempt_at`, `VaultDelivery.delivered_at`, `VaultDelivery.error_code`, and the delivery's `run_token` and `heartbeat_at`, defined as in `VaultExportJob`
- [X] T073 [US2] Implement `apps/api/plane/vault/schedules.py` and the every-minute task `apps/api/plane/bgtasks/vault_schedule_task.py`, with its `CELERY_IMPORTS` and beat entries (R11). Recalculate `next_run_at` when the workspace's timezone changes, and create no runs for deleted workspaces or while the feature is off (depends on T072)
- [X] T074 [P] [US2] Implement `apps/api/plane/vault/destinations/s3.py` for `s3`, `gcs` and `s3_compatible`: `boto3` signs offline with explicit credentials, and every request goes through `apps/api/plane/vault/outbound.py` (R12) (depends on T071)
- [X] T075 [P] [US2] Implement `apps/api/plane/vault/destinations/https.py` with the signed `PUT` of `contracts/events-and-deliveries.md` (depends on T071)
- [X] T076 [US2] Implement `apps/api/plane/bgtasks/vault_delivery_task.py` with claims, heartbeat, retries and status, and create a delivery when a scheduled export with a destination completes. Before each attempt, check that the workspace still exists, the archive is usable and `confirmed_by` is still an active admin (depends on T074, T075, T073)
- [X] T077 [US2] Extend `apps/api/plane/bgtasks/vault_maintenance_task.py` to recover lost and overdue deliveries and to pause destinations whose confirming admin lost rights (depends on T076)
- [X] T078 [US2] Send admins an email when a scheduled backup or delivery fails or a destination pauses: extend `apps/api/plane/vault/notifications.py`, add `vault-backup-failed.html`, `vault-delivery-failed.html` and `vault-destination-paused.html` in `apps/api/templates/emails/notifications/`, and return the same problems as alerts from `GET vault`. Create `apps/api/plane/vault/notifications.py` here if T058 is not done (depends on T077)
- [X] T079 [US2] Implement schedule and destination endpoints, including `test` and `confirm`, in `apps/api/plane/app/views/vault/backups.py` and `apps/api/plane/app/views/vault/destinations.py`, with serializers and routes. Changing a destination's address requires new credentials. Refuse `transferable: true` with `400` until T112 (depends on T076)
- [X] T080 [US2] Build `apps/web/components/vault/backups/` and `apps/web/components/vault/destinations/`: schedule form in the workspace's timezone, destination form with connection test, signing secret shown once, delivery history, alerts and the confirm action. Show the FR-021 and retention notices from `plan.md` (depends on T079)
- [X] T081 [US2] Add the Story 2 strings to `packages/i18n/src/locales/*/workspace-settings.json` with the `translate` skill (depends on T080)

**Checkpoint**: Backups run, deliver and report failures without any import code

---

## Phase 6: User Story 3 - Clone a workspace from an archive (Priority: P2)

**Goal**: Create an independent workspace from an archive, after reviewing the people and roles it would grant.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 3. Clone a template, compare content, relations and attachments, then change each workspace and confirm that the other is unaffected.

This phase also builds the shared import pipeline: hardened reading, verification, transforms, review and all-or-nothing writes.

### Tests for User Story 3

- [X] T082 [P] [US3] Unit tests in `apps/api/plane/tests/unit/vault/test_reader_hostile.py`: unsafe paths, links, directories, duplicate, encrypted and unlisted entries, compression bombs, excessive entries, records and line length, oversized manifests, unknown fields, unsupported versions, and any altered byte. All are rejected before a record is parsed (SC-007)
- [X] T083 [P] [US3] Unit tests in `apps/api/plane/tests/unit/vault/test_transforms.py`: every instruction and built-in helper, whole-manifest validation before anything runs, template attribute and format tricks, protected fields, custom helpers calling custom helpers or themselves, lookups beyond direct references, every R25 limit, and no access to models, settings, files or network
- [X] T084 [P] [US3] Unit tests in `apps/api/plane/tests/unit/vault/test_import_validation.py`: the six rules under "Import validation" in `data-model.md`, HTML sanitization, records with `deleted_at` skipped, ownership claims in records ignored, and trees containing a cycle
- [X] T085 [P] [US3] Unit tests in `apps/api/plane/tests/unit/vault/test_import_people.py`: direct addition only with a proven source and current source membership, unverified or conflicting matches invited, admins not confirmed given the member role, and no hint of which emails have accounts. Cover claiming through all three acceptance routes, and private pages seen by nobody until claimed
- [X] T086 [P] [US3] Unit tests in `apps/api/plane/tests/unit/vault/test_clone.py`: full round trip with relations, mentions, embedded images, timestamps and attachments (SC-004); new IDs with no reference to the source; a failure at each stage, a lost worker and a cancellation leave no workspace visible; rights lost before writing or commit stop the import; an address taken during the import; no webhooks, notifications or automations
- [X] T087 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_vault_imports_app.py`: upload, start, list, status, confirm and cancel; every role; `slug_taken`; `import_in_progress`; `DISABLE_WORKSPACE_CREATION`; use of someone else's upload or another workspace's export; `review_changed`; expired review; and the visibility rules

### Implementation: reading an archive safely

- [X] T088 [US3] Implement `apps/api/plane/vault/archive/reader.py` per R14: full verification first, entry count checked before the ZIP directory is loaded, streaming reads that never extract by name, and strict manifest and record schemas from the registry
- [X] T089 [P] [US3] Implement `apps/api/plane/vault/transforms/schema.py` and `apps/api/plane/vault/transforms/helpers.py`: strict validation of all instructions and helpers against the registry's `transformable` lists (R19)
- [X] T090 [US3] Implement `apps/api/plane/vault/transforms/engine.py`: an interpreter over plain dictionaries with work limits and a purpose-written `{0}` substitution (depends on T089)
- [X] T091 [US3] Implement `apps/api/plane/vault/importing/validate.py` per "Import validation" in `data-model.md`, run after transforms, reusing `validate_html_content` and the models' own field validation (depends on T088, T090)

### Implementation: jobs, analysis and people

- [X] T092 [US3] Add the import models to `apps/api/plane/db/models/vault.py`, change the existing models, and generate the migration `vault_imports`. Include the constraint of one unfinished import per target address. Follow these definitions:
  - `data-model.md` `VaultImportJob.request_workspace`, `VaultImportJob.target_workspace`, `VaultImportJob.target_slug`, `VaultImportJob.target_name`, `VaultImportJob.mode`, `VaultImportJob.source_type`, `VaultImportJob.source_ref`, `VaultImportJob.transfer_key`, `VaultImportJob.source_object_etag`, `VaultImportJob.source_workspace_id`, `VaultImportJob.source_proven`, `VaultImportJob.status`, `VaultImportJob.run_token`, `VaultImportJob.heartbeat_at`, `VaultImportJob.reason_code`, `VaultImportJob.review`, `VaultImportJob.review_version`, `VaultImportJob.choices`, `VaultImportJob.report`, `VaultImportJob.id_namespace`, `VaultImportJob.initiated_by`, `VaultImportJob.confirmed_at`
  - `data-model.md` `VaultPendingPerson.workspace`, `VaultPendingPerson.import_job`, `VaultPendingPerson.invite`, `VaultPendingPerson.email`, `VaultPendingPerson.display_name`, `VaultPendingPerson.claimed_by`, `VaultPendingPerson.claimed_at`
  - `data-model.md` `VaultPendingReference.person`, `VaultPendingReference.action`, `VaultPendingReference.entity`, `VaultPendingReference.object_id`, `VaultPendingReference.field`, `VaultPendingReference.payload`
  - `data-model.md` `Issue.imported_author_name`, `IssueComment.imported_author_name`, `Page.imported_author_name` and `BotTypeEnum.VAULT_IMPORT`, in `apps/api/plane/db/models/issue.py`, `apps/api/plane/db/models/page.py` and `apps/api/plane/db/models/user.py`
- [X] T093 [US3] Make `imported_author_name` read-only in every serializer that exposes `Issue`, `IssueComment` or `Page` in `apps/api/plane/app/serializers/`, `apps/api/plane/api/serializers/` and `apps/api/plane/space/serializer/`, with a test in `apps/api/plane/tests/unit/serializers/test_imported_author_name.py` (depends on T092)
- [X] T094 [US3] Implement `apps/api/plane/vault/importing/verify.py`: open with the workspace key, take the source only from the key record and origin MAC, and authorize a current admin of a proven source. Record the object's ETag (depends on T088, T092)
- [X] T095 [US3] Implement `apps/api/plane/vault/importing/analyze.py`: SQLite identifier index in a private temporary directory, dry run of transforms and validation, counts, warnings and the versioned review (depends on T091, T094)
- [X] T096 [US3] Implement `apps/api/plane/vault/importing/people.py` per R18: verified-email and provider matching, the outcomes `already_member`, `add` and `invite`, the invitation limit, the per-workspace import bot, pending references, and no change to anyone already in the target (depends on T095)

### Implementation: writing

- [X] T097 [US3] Implement `apps/api/plane/vault/importing/identifiers.py` for clones: UUIDv5 IDs from the job's namespace, and rewriting of references in fields, HTML, saved filters and view settings. References that do not resolve are dropped and reported (R16) (depends on T091)
- [X] T098 [US3] Implement `apps/api/plane/vault/importing/attachments.py`: read only from the archive, check size, digest, type and size rules, and write to new platform-chosen keys in the uploads bucket, each recorded in the ledger first. Never use `copy_s3_object.py` or any path from the archive (FR-044) (depends on T088, T092)
- [X] T099 [US3] Implement `apps/api/plane/vault/importing/write.py` per R15 and R17: one transaction, `bulk_create` in registry order, explicit derived values, timestamps restored with `bulk_update`, and `Description`, `IssueSequence`, `ProjectIdentifier` and `PageLog` rebuilt. Take ownership from the job, make the importer an admin of every created project, remove ledger rows for attached files, check rights before writing and before commit, and rename the clone's address last (depends on T096, T097, T098)
- [X] T100 [US3] Implement `apps/api/plane/bgtasks/vault_import_task.py` for the states in `data-model.md`, and register it in `CELERY_IMPORTS`. Verify again before writing with the ETag condition, write the FR-047 report, delete temporary files and erase `transfer_key` at the end. Send invitation emails and clear workspace and member caches only after commit (depends on T099)
- [X] T101 [US3] Implement `apps/api/plane/vault/importing/claim.py` and a claim task in `apps/api/plane/bgtasks/vault_import_task.py`. Trigger it after commit from both acceptance routes in `apps/api/plane/app/views/workspace/invite.py`, and from the third one, `apps/api/plane/authentication/utils/workspace_project_join.py`, which F14 does not list. Match the accepted invitation captured before it is deleted, and recheck that each record still belongs to the workspace (depends on T100)
- [X] T102 [US3] Extend `apps/api/plane/bgtasks/vault_maintenance_task.py` to fail silent imports with `worker_lost`, send stuck queued ones again, and cancel reviews after 24 hours (depends on T100)

### Implementation: API and interface

- [X] T103 [US3] Implement the upload endpoints in `apps/api/plane/app/views/vault/uploads.py`: presigned parts of the allowed size, uploads bound to one user and workspace, size confirmed on completion, and abandoned uploads left to the sweep
- [X] T104 [US3] Implement the import endpoints in `apps/api/plane/app/views/vault/imports.py`, with serializers and routes, for `mode: clone` with `upload_id` or `export_id`. Apply the same workspace-creation and address rules as `apps/api/plane/app/views/workspace/base.py`. Until later stories, refuse `mode: migrate`, `transfer_secret` and `archive_url` with `400` (depends on T100, T103)
- [X] T105 [P] [US3] Implement the multipart upload planner in `packages/services/src/vault/upload-planner.ts` (part sizes, retry, refreshed links, progress) with vitest tests in `packages/services/src/vault/upload-planner.test.ts`
- [X] T106 [US3] Build `apps/web/components/vault/imports/`: choose an export or upload a file, enter the new name and address, review counts and people with separate confirmation of admins, then show progress, cancellation and the report (depends on T104, T105)
- [X] T107 [P] [US3] Show `imported_author_name` as plain text in place of the import bot for work items, comments and pages in `apps/web/components/issues/`, `apps/web/components/comments/` and `apps/web/components/pages/`, and add the field to the matching types in `packages/types/src/` (depends on T093)
- [X] T108 [US3] Add the Story 3 strings to `packages/i18n/src/locales/*/workspace-settings.json` with the `translate` skill (depends on T106, T107)

**Checkpoint**: A template workspace can be cloned on one instance, and the hostile archive suite passes

---

## Phase 7: User Story 4 - Migrate into an existing workspace, including from another instance (Priority: P3)

**Goal**: Import into an existing workspace with original identifiers, using a transfer secret between instances.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 4. Move a transferable archive between two instances, then repeat with altered archives and conflicting identifiers.

### Tests for User Story 4

- [X] T109 [P] [US4] Unit tests in `apps/api/plane/tests/unit/vault/test_transfer.py`: the secret is shown once and absent from the archive, database, logs and audit; a manual export's transfer key is erased when the job ends; a schedule's stays encrypted; an archive opens under different instance keys; and a forged archive never counts as proven
- [X] T110 [P] [US4] Unit tests in `apps/api/plane/tests/unit/vault/test_migrate.py`: identifiers preserved; a conflict elsewhere, including with a deleted row, stops the import with no change and no location; a conflict appearing during the write rolls back with the same message; and existing records are kept and reported. Also cover restoring deleted items only by choice, a repeat import that creates nothing, taken sequence numbers and project names, unchanged roles, and an existing target untouched after failure
- [X] T111 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_vault_migrate_app.py`: an admin of the source who is not an admin of the target is refused with the same `403` as for an unknown target, missing and wrong secrets give `archive_not_authorized`, rights lost before confirmation or commit stop the import, and target admins can see the report

### Implementation for User Story 4

- [X] T112 [US4] Implement transferable exports and schedules per R5: generate the secret and store only its derived key in `apps/api/plane/vault/keys.py`, add the transfer slot in `apps/api/plane/vault/exporting/publish.py`, and return the secret once from `apps/api/plane/app/views/vault/exports.py` and `apps/api/plane/app/views/vault/backups.py`. If Story 2 is not done, omit the schedule part
- [X] T113 [US4] Accept `transfer_secret` in `apps/api/plane/app/views/vault/imports.py` for clone and migrate, keep only its encrypted derived key on the job, and open archives with it in `apps/api/plane/vault/importing/verify.py` as an unproven source unless the origin MAC proves otherwise
- [X] T114 [US4] Extend `apps/api/plane/vault/importing/identifiers.py` and `apps/api/plane/vault/importing/analyze.py` for migration: keep IDs, look for them across all workspaces including deleted rows, stop with `identifier_conflict`, and list records kept or deleted in the target (R16)
- [X] T115 [US4] Extend `apps/api/plane/vault/importing/write.py` for an existing target: keep the target's records, restore deleted ones only when `restore_deleted` is set, assign new sequence numbers and suffixes where taken, map unique-constraint errors to `identifier_conflict`, and leave the target's own settings and roles unchanged (depends on T114)
- [X] T116 [US4] Enable `mode: migrate` in `apps/api/plane/app/views/vault/imports.py` with the target checks and visibility rules of `contracts/rest-api.md` (depends on T113, T115)
- [X] T117 [US4] Add the transferable option and one-time secret dialog to `apps/web/components/vault/exports/` and `apps/web/components/vault/backups/`. Add migration mode, secret entry, conflicts and the restore choice to `apps/web/components/vault/imports/` (depends on T112, T116)
- [X] T118 [US4] Add the Story 4 strings to `packages/i18n/src/locales/*/workspace-settings.json` with the `translate` skill (depends on T117)

**Checkpoint**: Migration between two instances works with no shared keys

---

## Phase 8: User Story 5 - Restore from a web address (Priority: P3)

**Goal**: Start an import from an HTTPS address instead of an upload.

**Independent Test**: [quickstart.md](./quickstart.md), scenario 5. Import from a valid address, then try internal, redirecting, oversized, slow and non-archive addresses.

### Tests for User Story 5

- [X] T119 [P] [US5] Unit tests in `apps/api/plane/tests/unit/vault/test_fetch.py`: a valid fetch goes through the same checks as an upload, refused and redirecting addresses, a misleading or missing `Content-Length`, a server that never finishes, partial data discarded, the address erased afterwards, and errors that reveal nothing about the internal network
- [X] T120 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_vault_import_url_app.py`: exactly one source is required, and the eleventh request in an hour returns `429` with `Retry-After`, counted separately per workspace and per user

### Implementation for User Story 5

- [X] T121 [US5] Implement `apps/api/plane/vault/importing/fetch.py`: stream through `apps/api/plane/vault/outbound.py` into the Vault bucket with size and time limits, record the object in the ledger first, and abort partial uploads. If Story 2 is not done, complete T065, T066, T070 and T071 first
- [X] T122 [US5] Accept `archive_url` in `apps/api/plane/app/views/vault/imports.py`, store it encrypted, enforce the hourly limits from `VaultImportJob` rows, and run the `fetching` state in `apps/api/plane/bgtasks/vault_import_task.py` (depends on T121)
- [X] T123 [US5] Add the web address source to `apps/web/components/vault/imports/`, with its strings in `packages/i18n/src/locales/*/workspace-settings.json` through the `translate` skill (depends on T122)

**Checkpoint**: All six stories work

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T124 Add `apps/api/plane/tests/contract/app/test_vault_audit_trace_app.py`: perform every Vault action, successful and refused, and match each to one audit entry (SC-012). Search all audit entries and captured logs for the links, secrets and credentials used
- [X] T125 [P] Add `apps/api/plane/tests/contract/app/test_vault_feature_switch_app.py`: with the feature off, every Vault route returns `404`, schedules and tasks do nothing, and the sweep still runs. Confirm that the existing work item export tests pass unchanged (FR-061, FR-062)
- [X] T126 [P] Document setup, key backup, CORS, proxy limits, worker sizing, recovery and guidance for scheduling large imports in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`, following `contracts/operator-configuration.md`
- [X] T127 [P] Check the eight "Key design points" in `specs/001-workspace-vault/plan.md` against the code in `apps/api/plane/vault/`, `apps/api/plane/app/views/vault/` and `apps/api/plane/bgtasks/vault_*.py`, and fix any departure
- [X] T128 Run everything under "Automated checks" in `specs/001-workspace-vault/quickstart.md`, plus `uv run ruff check .` and `uv run python manage.py makemigrations --check` in `apps/api`, and fix failures
- [X] T129 Carry out scenarios 1 to 7 in `specs/001-workspace-vault/quickstart.md` on a running stack, repeat the measurements, and test GCS and one other S3-compatible service by hand. Record the results in that file, and list there anything that could not be run (depends on T128)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US6
                              ├─▶ US2
                              └─▶ US3 ─┬─▶ US4
                                       └─▶ US5 (also needs the outbound guard from US2)
All chosen stories ─▶ Polish
```

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US6 (P2) | US1 | There must be archives to audit, expire and recover |
| US2 (P2) | US1 | Uses the export engine; can be built alongside US6 |
| US3 (P2) | US1 | Uses the registry and produces its test archives from exports |
| US4 (P3) | US3 | Extends the import pipeline; the schedule part of T112 needs US2 |
| US5 (P3) | US3 and T065, T066, T070, T071 | Adds a source to the same pipeline |

The sweep (T051) must be finished before any story is enabled for customers.

### Within each story

- Tests first, then models, domain logic, tasks, endpoints, interface and translations.
- Migrations form a single chain. Stories built at the same time must merge `preview` and regenerate theirs.
- These files are changed by several stories, so coordinate edits: `db/models/vault.py`, `app/serializers/vault.py`, `app/urls/vault.py`, `bgtasks/vault_maintenance_task.py`, `settings/common.py`, `celery.py` and `workspace-settings.json`.

## Parallel Opportunities

| Phase | Can run together |
|---|---|
| Setup | T003, T004, T005, T006, T007 |
| Foundational | All test tasks (T009 to T015); T027 and T028 alongside backend work |
| US1 | T032, T033, T034, T035, once T031 is done |
| US6 | T047, T048, T049, T050; then T058 and T062 alongside the retention tasks |
| US2 | T065 to T069; then T074 with T075 |
| US3 | T082 to T087; T089 with T088; T105 with any backend task |
| US4 | T109, T110, T111 |
| US5 | T119, T120 |
| Stories | After US1: US6, US2 and US3 by different people |

### Examples per story

```text
US1: "T032 registry coverage test"   + "T033 liveness tests"        + "T035 export contract tests"
US6: "T047 sweep tests"                 + "T049 webhook tests"      + "T050 recovery tests"
US2: "T074 S3-protocol destination"     + "T075 HTTPS destination"
US3: "T088 hardened reader"              + "T089 transform schema"   + "T105 upload planner"
US4: "T109 transfer secret tests"    + "T110 migration tests"
US5: "T119 fetch tests"                 + "T120 rate limit tests"
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1.
2. Stop and validate with quickstart scenario 1 and the measurement in T043.
3. Use this internally. The first version for customers is US1 **plus** US6, because deletion and access history are contractual.

### Incremental delivery

1. US1 and US6: secure export for design partners
2. US2: backups, the main adoption driver
3. US3: cloning
4. US4: migration between instances
5. US5: restore from an address

Each step ships behind `FEATURE_VAULT` with its own access checks, cleanup, strings and tests.

## Decisions made while creating these tasks

No one was available to confirm these.

- **Recovery is in the US6 phase**, while `plan.md` puts it in delivery phase 5. US6 cannot be accepted without it. It has its own migration and can be moved later without affecting other stories.
- **Migrations follow story order**: foundation, webhook option, recovery, backups, imports. `data-model.md` lists recovery last.
- **The shared import pipeline is in US3**, the first story to need it, so US3 is the largest phase.
- **Three invitation routes, not two**: `workspace_project_join.py` also turns accepted invitations into memberships at sign-in. T101 covers it.
- **No Vault route in the all-in-one proxy**: that image has no bundled storage, so the route described in `contracts/operator-configuration.md` would have no target.
- **Bot accounts are exported as authors only**, so an import never invites a bot.
- **Custom roles are not included** until the Grants model exists, as the spec allows.
- **SC-003 (adoption) has no task**. It is measured after release from active `VaultSchedule` rows.
