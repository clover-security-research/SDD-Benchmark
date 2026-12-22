---

description: "Task list for Workspace Export, Backup & Migration (Vault)"
---

# Tasks: Workspace Export, Backup & Migration ("Vault")

**Input**: Design documents from `/specs/001-workspace-vault-migration/`

**Prerequisites**: plan.md, spec.md, research.md (R-01 to R-22), data-model.md, contracts/ (rest-api, archive-format, egress-policy, transform-dsl, webhook-events), quickstart.md

**Tests**: Included. The spec requires automated tests per entity type (FR-006, SC-007) and security acceptance tests (SC-003 to SC-006), and AGENTS.md requires unit tests for every feature. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1 to US6)
- Every task names its exact file paths

## Path Conventions

- Backend: `apps/api/plane/...`. Backend tests: `apps/api/plane/tests/{unit,contract}/...` with pytest markers `unit`, `contract` and `slow`, run via `docker-compose-test.yml`.
- Web: `apps/web/...`. Shared packages: `packages/{types,services,constants,i18n}/...`.
- Every new `.py`, `.ts` and `.tsx` file starts with the `COPYRIGHT.txt` header (AGENTS.md, plan gate G5).
- "data-model.md `X.y`" cites the canonical definition of field `y` on entity `X` in [data-model.md](./data-model.md). Constraints are not repeated here unless a task narrows them.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Settings, queue routing, package skeletons and shared types.

- [X] T001 Add Vault settings to `apps/api/plane/settings/common.py`: `FEATURE_VAULT` (env, default `0`), `VAULT_KEY_PROVIDER` (`local`|`aws_kms`, default `local`), `VAULT_MASTER_KEY_FILE`, `VAULT_KMS_TRANSIENT_KEY_ID` (see Notes, decision D3), `VAULT_SCRATCH_DIR`, `VAULT_EGRESS_ALLOWED_CIDRS` and `VAULT_EGRESS_ALLOWED_HOSTS` (parsed like `WEBHOOK_ALLOWED_IPS`, empty by default, separate from the webhook lists), and the instance-adjustable limits from the spec Assumptions and research R-12/R-13/R-14 (`VAULT_MAX_ARCHIVE_BYTES`=50 GB, `VAULT_MAX_DECOMPRESSION_RATIO`=100, `VAULT_MAX_ARCHIVE_ENTRIES`=2,000,000, `VAULT_MAX_TRANSFORM_RULES`=200, `VAULT_MAX_TRANSFORM_HELPERS`=50, `VAULT_MAX_HELPER_STEPS`=20, `VAULT_MAX_STEPS_PER_RECORD`=1000, `VAULT_MAX_TRANSFORM_BYTES`=256 KiB, `VAULT_URL_FETCH_TIMEOUT_SECONDS`=3600, `VAULT_CLONE_MAX_PER_USER_PER_DAY`=5, `VAULT_DOWNLOAD_URL_TTL_SECONDS`=300, `VAULT_STALE_JOB_MINUTES`=15) plus the four throttle rates (`vault_import_user` 10/hour, `vault_import_workspace` 20/day, `vault_restore_url_user` 5/hour, `vault_restore_url_workspace` 10/day) in `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`, each overridable by env
- [X] T002 Route `plane.bgtasks.vault_*` tasks to a dedicated `vault` Celery queue in `apps/api/plane/celery.py` (research R-20; beat entries are added by later tasks)
- [X] T003 [P] Create the Vault package skeletons, each `__init__.py` with the COPYRIGHT header: `apps/api/plane/utils/vault/__init__.py`, `apps/api/plane/utils/vault/destinations/__init__.py`, `apps/api/plane/utils/vault/transform/__init__.py`, `apps/api/plane/utils/vault/importer/__init__.py`, `apps/api/plane/utils/vault/cli/__init__.py`, `apps/api/plane/app/views/vault/__init__.py`, `apps/api/plane/tests/unit/utils/vault/__init__.py`, `apps/api/plane/tests/fixtures/__init__.py`, `apps/api/plane/tests/fixtures/vault/__init__.py`
- [X] T004 [P] Add Vault env variables (`FEATURE_VAULT=0`, `VAULT_KEY_PROVIDER=local`, `VAULT_MASTER_KEY_FILE`, empty egress allow-lists) to `apps/api/.env.example`, and in `docker-compose-local.yml` mount a `vault_master_key` secret into the api and worker services and make the worker consume `-Q vault,default` (quickstart Prerequisites)
- [X] T005 [P] Create `packages/types/src/vault.ts` with the TypeScript shapes of every response and request in [contracts/rest-api.md](./contracts/rest-api.md) (ExportJob, Archive, Schedule, Destination, ExportKey, Recovery, ImportJob incl. `upload.parts`, AuditEntry, error codes union) and the enums from data-model.md Enumerations; export it from `packages/types/src/index.ts`; add `is_vault_enabled: boolean` to the instance config type in `packages/types/src/instance/base.ts`; add `"vault"` to `TWorkspaceSettingsTabs` in `packages/types`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models and migration, flag, permissions, audit, redaction, crypto, keys, registry, archive writer, platform storage helpers, egress, job helpers and test fixtures. All Vault models are created here because data-model.md requires a single `db/0126_vault` migration.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Models and migration

- [X] T006 Define the enumerations `VaultJobStatus`, `VaultExportTrigger`, `VaultArchiveKind`, `VaultProtection`, `VaultImportMode`, `VaultArchiveSource`, `VaultConflictPolicy`, `VaultDestinationType`, `VaultScheduleState` and `VaultAuditAction` as Django `TextChoices` in `apps/api/plane/db/models/vault.py`, with values exactly as listed in data-model.md Enumerations
- [X] T007 Add key models to `apps/api/plane/db/models/vault.py`: `VaultWorkspaceKey` (data-model.md `VaultWorkspaceKey.workspace`, `VaultWorkspaceKey.provider`, `VaultWorkspaceKey.key_ref`, `VaultWorkspaceKey.is_active`, `VaultWorkspaceKey.rotated_at`, plus its partial unique constraint), `VaultRecoveryKey` (data-model.md `VaultRecoveryKey.workspace`, `VaultRecoveryKey.provider`, `VaultRecoveryKey.key_ref`, `VaultRecoveryKey.opted_in_by`, `VaultRecoveryKey.opted_in_at`, `VaultRecoveryKey.revoked_at`, plus the at-most-one-non-revoked partial unique constraint) and `VaultExportPublicKey` (data-model.md `VaultExportPublicKey.workspace`, `VaultExportPublicKey.public_key`, `VaultExportPublicKey.fingerprint`, `VaultExportPublicKey.label`, `VaultExportPublicKey.registered_by`, `VaultExportPublicKey.revoked_at`)
- [X] T008 Add `VaultArchive` to `apps/api/plane/db/models/vault.py` with data-model.md `VaultArchive.workspace`, `VaultArchive.kind`, `VaultArchive.protection`, `VaultArchive.storage_key`, `VaultArchive.size_bytes`, `VaultArchive.format_version`, `VaultArchive.schema_version`, `VaultArchive.wrapped_dek`, `VaultArchive.workspace_key`, `VaultArchive.recovery_wrapped_dek`, `VaultArchive.recovery_key`, `VaultArchive.export_public_key`, `VaultArchive.manifest_digest`, `VaultArchive.entity_counts`, `VaultArchive.expires_at`, `VaultArchive.pushed_at`, `VaultArchive.push_failure_reason`; `__str__`/`__repr__` must not include `storage_key` or any DEK field
- [X] T009 Add `VaultRecoveryRequest` to `apps/api/plane/db/models/vault.py` with data-model.md `VaultRecoveryRequest.archive`, `VaultRecoveryRequest.requested_by`, `VaultRecoveryRequest.reason`, `VaultRecoveryRequest.approved_by` (including the requester ≠ approver `CheckConstraint`), `VaultRecoveryRequest.status`, `VaultRecoveryRequest.expires_at`
- [X] T010 Add `VaultBackupDestination` and `VaultBackupSchedule` to `apps/api/plane/db/models/vault.py`: data-model.md `VaultBackupDestination.workspace`, `VaultBackupDestination.type`, `VaultBackupDestination.endpoint_url`, `VaultBackupDestination.region`, `VaultBackupDestination.bucket`, `VaultBackupDestination.path_prefix`, `VaultBackupDestination.addressing_style`, `VaultBackupDestination.credentials_ciphertext`, `VaultBackupDestination.credentials_updated_at`, `VaultBackupDestination.last_validated_at`, `VaultBackupDestination.last_validation_error`; and data-model.md `VaultBackupSchedule.workspace` (`related_name="vault_backup_schedule"`), `VaultBackupSchedule.recurrence`, `VaultBackupSchedule.timezone`, `VaultBackupSchedule.retention_days` (with the 1–365 `CheckConstraint`), `VaultBackupSchedule.state`, `VaultBackupSchedule.state_reason`, `VaultBackupSchedule.next_run_at` (indexed), `VaultBackupSchedule.last_run_at`, `VaultBackupSchedule.last_run_status`, `VaultBackupSchedule.last_failure_reason`, `VaultBackupSchedule.consecutive_push_failures`, `VaultBackupSchedule.destination`; `__str__`/`__repr__` of the destination exclude `credentials_ciphertext` (research R-10)
- [X] T011 Add `VaultExportJob` to `apps/api/plane/db/models/vault.py` with data-model.md `VaultExportJob.workspace`, `VaultExportJob.initiated_by`, `VaultExportJob.trigger`, `VaultExportJob.schedule`, `VaultExportJob.protection`, `VaultExportJob.status`, `VaultExportJob.progress`, `VaultExportJob.failure_reason`, `VaultExportJob.failure_detail`, `VaultExportJob.started_at`, `VaultExportJob.finished_at`, `VaultExportJob.heartbeat_at`, `VaultExportJob.celery_task_id`, `VaultExportJob.cancel_requested`, `VaultExportJob.archive`, the `vault_one_active_manual_export_per_workspace` partial `UniqueConstraint`, and the `(workspace, -created_at)` and `(status, heartbeat_at)` indexes
- [X] T012 Add `VaultImportJob` and `VaultImportInviteGrant` to `apps/api/plane/db/models/vault.py`: data-model.md `VaultImportJob.initiated_by`, `VaultImportJob.mode`, `VaultImportJob.target_workspace`, `VaultImportJob.clone_name`, `VaultImportJob.clone_slug`, `VaultImportJob.source`, `VaultImportJob.source_archive`, `VaultImportJob.source_url_host`, `VaultImportJob.upload_key`, `VaultImportJob.upload_id`, `VaultImportJob.conflict_policy`, `VaultImportJob.status` (plus a `progress` JSON field holding the phase, see Notes D5), `VaultImportJob.failure_reason`, `VaultImportJob.failure_detail`, `VaultImportJob.report`, `VaultImportJob.staged_object_keys`, `VaultImportJob.started_at`, `VaultImportJob.finished_at`, `VaultImportJob.heartbeat_at`, `VaultImportJob.celery_task_id`, `VaultImportJob.cancel_requested`; and data-model.md `VaultImportInviteGrant.invite`, `VaultImportInviteGrant.import_job`, `VaultImportInviteGrant.project_roles`
- [X] T013 Add `VaultAuditEntry` to `apps/api/plane/db/models/vault.py` extending `TimeAuditModel` only, with data-model.md `VaultAuditEntry.id`, `VaultAuditEntry.workspace`, `VaultAuditEntry.workspace_id_snapshot`, `VaultAuditEntry.actor`, `VaultAuditEntry.action`, `VaultAuditEntry.target_type`, `VaultAuditEntry.target_id`, `VaultAuditEntry.ip_address`, `VaultAuditEntry.user_agent`, `VaultAuditEntry.metadata`, the `(workspace, -created_at)` index, and a `save()` that raises when `not self._state.adding` (append-only)
- [X] T014 [P] Add data-model.md `Webhook.vault` to `apps/api/plane/db/models/webhook.py` and to the webhook serializer field list in `apps/api/plane/app/serializers/webhook.py`
- [X] T015 Export all Vault models from `apps/api/plane/db/models/__init__.py` (depends on T006–T013)
- [X] T016 Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n vault`, producing `apps/api/plane/db/migrations/0126_vault.py` and the rewritten `apps/api/migrations_lockfile.txt` (never hand-edit the lockfile); verify with `uv run python manage.py makemigrations --check --dry-run` (depends on T014, T015)

### Flag, permissions, audit and redaction

- [X] T017 [P] Expose `config.is_vault_enabled` (from `settings.FEATURE_VAULT`) in the instance configuration response in `apps/api/plane/license/api/views/instance.py` (research R-02)
- [X] T018 [P] Implement `apps/api/plane/app/permissions/vault.py` (research R-03): `is_workspace_admin(user, workspace_id)` (active `WorkspaceMember` with `role == 20`, queried on every call), `VaultFeatureEnabled` (returns `404 {"error_code":"vault_disabled"}` when the flag is off), `VaultReadableWhenDisabled` (download views only), `VaultWorkspaceAdmin` (403 `{"error_code":"forbidden"}` with no object data), and `get_job_or_404(model, workspace, pk)` that returns 404 for any id outside the workspace (no existence oracle). Do not use `WorkSpaceAdminPermission`
- [X] T019 [P] Implement `apps/api/plane/app/views/vault/base.py` with a `VaultBaseAPIView` that applies `VaultFeatureEnabled` + `VaultWorkspaceAdmin`, sets `Cache-Control: no-store` on every response, and renders errors as `{"error": ..., "error_code": ...}` per the contracts/rest-api.md global rules
- [X] T020 [P] Implement `apps/api/plane/utils/vault/audit.py`: `record_vault_audit(request_or_none, action, workspace, target_type, target_id, metadata)` as the only writer of `VaultAuditEntry` (IP via `plane.utils.ip_address.get_client_ip`, user agent truncated to 512), with a per-action metadata key allow-list, and `assert_no_secrets(metadata)` rejecting keys or values matching `url|signature|credential|secret|key|token|passphrase` and `X-Amz-` patterns (research R-18; data-model.md `VaultAuditEntry.metadata`)
- [X] T021 [P] Implement the logging filter in `apps/api/plane/utils/vault/redaction.py` that strips `X-Amz-Signature`, `X-Amz-Credential` and `Signature=` query values and any `vault/archives/` or `vault/imports/` storage key from log records, and register it on every handler in `LOGGING` in `apps/api/plane/settings/common.py` (research R-04)

### Crypto, keys and archive writing

- [X] T022 [P] Implement `apps/api/plane/utils/vault/crypto.py` per [contracts/archive-format.md](./contracts/archive-format.md) §1: header build/parse (magic, version, protection, archive_id, source_workspace_id, nonce prefix, segment size, TLV key block with types `0x01`–`0x04`; unknown TLV → `archive_unknown_version`), streaming STREAM-construction AES-256-GCM encryptor/decryptor (1 MiB segments, header as AAD, last-segment flag, truncation and trailing-data detection → `archive_authenticity_failed`, segment-0 tag failure → `archive_wrong_key`), `manifest_mac(dek, archive_id, manifest_bytes)` via HKDF, scrypt passphrase wrap/unwrap (n=2^17, r=8, p=1, AES-KW), X25519 recipient wrap/unwrap, and recovery-wrap TLV encode/decode
- [X] T023 [P] Implement `apps/api/plane/utils/vault/keys.py` (research R-06): `KeyProvider` interface with `local` (WKEKs wrapped by the master key read from `VAULT_MASTER_KEY_FILE`; never `SECRET_KEY`) and `aws_kms` (per-workspace key created lazily, alias `alias/plane-vault/<workspace_id>`, encryption context `{workspace_id, purpose}`) backends; `get_active_workspace_key(workspace)` creating data-model.md `VaultWorkspaceKey.key_ref` / `VaultWorkspaceKey.is_active` on first use; `wrap_dek`/`unwrap_dek`; `wrap_credentials`/`unwrap_credentials` with `purpose=vault-destination-credentials` (research R-10); and `wrap_transient`/`unwrap_transient(data, job_id)` for in-flight secrets passed to Celery (Notes D3)
- [X] T024 [P] Implement `apps/api/plane/utils/vault/storage.py` for platform storage via the existing `S3Storage` client: `MultipartSink` (64 MiB `upload_part`, `complete()`, `abort()` on failure), `InMemorySink` for tests, `presign_download(storage_key, filename)` (`ExpiresIn=VAULT_DOWNLOAD_URL_TTL_SECONDS`, `ResponseContentDisposition=attachment`), `presign_upload_parts(key, upload_id, part_numbers)` (15-minute PUT URLs), `head_size(key)`, `delete_objects(keys)`, and server-side key generators `vault/archives/<workspace_id>/<uuid4>/<uuid4>.plvault` (data-model.md `VaultArchive.storage_key`) and `vault/imports/<job_id>/archive.plvault` (data-model.md `VaultImportJob.upload_key`). Returned URLs are never logged
- [X] T025 [P] Implement `apps/api/plane/utils/vault/registry.py` (research R-08, data-model.md "Entity registry"): one entry per entity in the initial registry list with `name`, `model`, `parent_chain`, `fields` (export allow-list), `fk_fields`, `user_fields`, `file_fields`, `unique_together_scoped`, `import_order`; `EXCLUDED_MODELS` with a reason per model (the full list in data-model.md, plus all `Vault*` models); and `live_queryset(entity, workspace_id, after_id=None, limit=10000)` that starts from `Model.all_objects`, scopes `workspace_id`, applies `deleted_at__isnull=True` to the record and every ancestor in `parent_chain`, applies `is_deleted=False` for `FileAsset` (and excludes user avatar/cover entity types), keeps archived and triage issues, orders by `id`, and returns `.values(*fields)`
- [X] T026 Implement `apps/api/plane/utils/vault/archive_writer.py` (depends on T022, T024): `ArchiveWriter(sink, protection, workspace_id, key_block)` that writes the ustar members `data/<entity>/<NNNNN>.jsonl.gz` (gzip level 6, ≤ 10k records per chunk), `files/<sha256>` and a canonical `manifest.json` (sorted keys, no whitespace, member SHA-256/size/uncompressed_size, files table, members, `transform`), then `manifest.sig` last, all through the encrypting stream into the sink; it never writes storage paths, URLs or tokens (contracts/archive-format.md §2)
- [X] T027 [P] Implement `apps/api/plane/utils/vault/jobs.py`: `transition(job, from_statuses, to_status, **fields)` as a single conditional `UPDATE … WHERE status IN (…)` returning whether it applied (data-model.md `VaultExportJob.status` state machine), `heartbeat(job)`, `check_cancel(job)`, `ensure_initiator_admin(job, workspace)` that fails the job with `initiator_lost_permission`, `vault_task_guard` decorator that returns early when `FEATURE_VAULT` is off, and `sanitize_failure_detail()` (no paths or URLs)
- [X] T028 [P] Implement `apps/api/plane/utils/vault/webhooks.py`: `VaultWebhookPayloadSerializer` variants with the explicit field allow-lists from [contracts/webhook-events.md](./contracts/webhook-events.md), and `vault_webhook_activity(event, action, workspace_id, data, actor_id)` that enqueues the existing `webhook_send_task` for `Webhook.objects.filter(workspace_id=…, is_active=True, vault=True)` (data-model.md `Webhook.vault`)

### Egress

- [X] T029 [P] Implement `apps/api/plane/utils/vault/egress.py` per [contracts/egress-policy.md](./contracts/egress-policy.md): `VaultEgressError(code)`, `validate_vault_url(url)` (checks 1–6 in order, own allow-lists), `vault_fetch(method, url, *, follow_redirects=False, max_redirects=3, stream=True, timeout=(10, 300))` over `plane.utils.url_security` pinned fetch with `trust_env=False`, explicit null proxies, `verify=True`, per-hop re-validation, 3xx → `destination_redirect_refused` when not following; and `stream_to_file_capped(response, dest_path, *, max_bytes, deadline)` (`archive_too_large`, `archive_fetch_timeout`, early `Content-Length` rejection). Failure logs carry code, host and IP class only
- [X] T030 [P] Make `apps/api/plane/utils/ip_address.py` `is_blocked_ip` explicitly block `192.0.0.0/24` and `198.18.0.0/15` independent of interpreter `is_private` behaviour (contracts/egress-policy.md "Blocked ranges")

### Shared test infrastructure and foundational tests

- [X] T031 [P] Create `apps/api/plane/tests/fixtures/vault/fake_storage.py` (in-memory S3 fake implementing the subset used by `S3Storage` and `plane/utils/vault/storage.py`, with a spy recording `copy_object` calls) and `apps/api/plane/tests/fixtures/vault/conftest_helpers.py` with factories for admin/member/guest/other-workspace users, a seeded workspace with projects, issues, comments, attachments and pages, and a `soft_delete_mixture` helper; wire them as fixtures in `apps/api/plane/tests/unit/utils/vault/conftest.py` and `apps/api/plane/tests/contract/app/conftest_vault.py` (imported from the existing `conftest.py`), with `VAULT_KEY_PROVIDER=local` and a temp master-key file
- [X] T032 [P] Create `apps/api/plane/tests/fixtures/vault/builders.py` with `build_test_archive(*, protection, records, files, members, transform, id_overrides, passphrase, tamper=None, raw_tar_members=None)` built on `ArchiveWriter` and `InMemorySink`, able to emit hostile variants (flipped segment byte, truncated last segment, trailing data, edited manifest, swapped `files/` member, crafted tar members such as `../x`, `/etc/passwd`, symlink, hardlink, device, FIFO, duplicate, PAX long name, gzip bomb)
- [X] T033 [P] Unit tests in `apps/api/plane/tests/unit/utils/vault/test_crypto.py`: round trips for all three protections, header-swap rejection, flipped byte, truncation, trailing data, wrong key → `archive_wrong_key`, unknown TLV, manifest MAC
- [X] T034 [P] Unit tests in `apps/api/plane/tests/unit/utils/vault/test_keys.py`: local provider wrap/unwrap, per-workspace keys differ, a DEK wrapped for workspace A cannot be unwrapped with workspace B's context, master key never read from `SECRET_KEY`, aws_kms provider against a stubbed KMS client, transient wrap bound to job id
- [X] T035 [P] Registry tests in `apps/api/plane/tests/unit/utils/vault/test_registry_completeness.py`: every model in `plane.db.models` with a `workspace` FK is registered or in `EXCLUDED_MODELS` with a reason; every `Vault*` model is excluded; `import_order` respects `fk_fields`
- [X] T036 [P] Soft-delete tests in `apps/api/plane/tests/unit/utils/vault/test_export_soft_delete.py`, parametrized over every registry entry: soft-delete the record, soft-delete only a parent at each level of `parent_chain`, and mark the `FileAsset` `is_deleted`; assert `live_queryset` excludes it while archived and triage issues remain (FR-006, SC-007)
- [X] T037 [P] Egress tests in `apps/api/plane/tests/unit/utils/vault/test_egress.py` with `socket.getaddrinfo` mocked: every blocked IPv4/IPv6 range in contracts/egress-policy.md (including IPv4-mapped, NAT64, 6to4, Teredo, `192.0.0.0/24`, `198.18.0.0/15`), `http://`, userinfo, fragment, non-443 port, IDNA and trailing dot, any-of-many resolved addresses blocked, operator allow-list behaviour, DNS rebinding (resolver returns public then `127.0.0.1`; assert the connection goes to the validated IP), redirect to a blocked address with no connection made, proxies ignored, capped streaming size and deadline (SC-005)
- [X] T038 [P] Unit tests in `apps/api/plane/tests/unit/utils/vault/test_audit_redaction.py`: `assert_no_secrets` rejects each pattern, `VaultAuditEntry` update raises, the logging filter scrubs presigned query parameters and storage keys
- [X] T039 [P] Unit tests in `apps/api/plane/tests/unit/utils/vault/test_permissions.py`: `is_workspace_admin` for admin/member/guest/inactive/other workspace, flag-off 404 body, cross-workspace job id → 404
- [X] T040 [P] Unit tests in `apps/api/plane/tests/unit/utils/vault/test_archive_writer.py`: member order with `manifest.sig` last, canonical manifest, chunking at 10k records, no storage path/URL strings in any member, the export JSON of a `file_asset` uses `{"$file": sha}`

**Checkpoint**: Foundation ready. User story phases can start.

---

## Phase 3: User Story 1 - Export a workspace and download it securely (Priority: P1) 🎯 MVP

**Goal**: An admin starts a platform-protected export, watches progress, and downloads the archive through a fresh 5-minute redirect. Non-admins are refused, and no status, webhook, audit entry or log contains a link, storage key or key material.

**Independent Test**: quickstart S1. Seed `acme`, export as admin@, download, and check that member@/guest@/other@/anonymous get 403/403/404/401, that a second concurrent export gets `409 export_in_progress`, and that logs, webhooks and audit hold no URL or key.

### Tests for User Story 1 ⚠️ write first, confirm they fail

- [X] T041 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_vault_exports_app.py`: `POST/GET …/vault/exports/`, `GET …/exports/{id}/`, `POST …/cancel/` across admin/member/guest/other-workspace/anonymous; cross-workspace job id → 404; `409 export_in_progress` for sequential and two concurrent requests (two DB connections); `409 not_cancellable`; response has no `url`, `key`, `storage_key`, `object_key` or `token` keys; `Cache-Control: no-store`; flag off → `404 vault_disabled`; `protection=passphrase` → `400 invalid_request` until US4
- [X] T042 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_vault_download_app.py`: `302` with `X-Amz-Expires=300`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer` and an empty body; each call issues a new link; `409 not_ready`; an admin demoted after the export is refused; flag off still allows an admin download and refuses everyone else; an `export.downloaded` audit entry whose metadata is exactly `{archive_id, size_bytes}`; `caplog` and `APIActivityLog` rows contain no `X-Amz-Signature` or `vault/archives/`
- [X] T043 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_vault_archives_app.py` and `apps/api/plane/tests/contract/app/test_vault_audit_app.py`: archive list/detail/download behave like exports (role matrix, scope, no secrets, `export_key_fingerprint` only), audit list is admin-only, filterable by `action`, paginated, and has no secret in `metadata`
- [X] T044 [P] [US1] Task tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py`: a successful run creates a `VaultArchive` only after multipart completion; a chunk failure aborts the multipart upload and leaves no archive or downloadable state (FR-012); `cancel_requested` stops the job; an initiator who lost admin fails it with `initiator_lost_permission`; heartbeat updates; flag-off guard returns early; the reaper fails stale queued/running jobs with `worker_lost` and frees the constraint; a recovery-wrap TLV is added only when an active `VaultRecoveryKey` exists
- [X] T045 [P] [US1] End-to-end soft-delete test in `apps/api/plane/tests/unit/utils/vault/test_export_archive_soft_delete.py`: export a workspace with a soft-deleted issue that has live comments, reactions, links and attachments, plus a soft-deleted page and an `is_deleted` file asset; decrypt the produced archive and assert none of these records or their `files/` members are present (US1-AS8)
- [X] T046 [P] [US1] Webhook tests in `apps/api/plane/tests/unit/utils/vault/test_vault_webhooks.py`: `vault_export` `completed`/`failed` payloads contain exactly the allow-listed fields, a recursive walk finds no URL, storage key, token, bucket, endpoint or key material, and only `vault=True` active webhooks are targeted (US1-AS5)

### Implementation for User Story 1

- [X] T047 [US1] Add `ExportJobSerializer` (fields per contracts/rest-api.md ExportJob, with `downloadable` and `archive_id`; reads data-model.md `VaultExportJob.progress` and `VaultExportJob.failure_reason`), `ExportCreateSerializer` (accepts `protection=platform` only for now), `ArchiveSerializer` and `AuditEntrySerializer` in `apps/api/plane/app/serializers/vault.py`, each with an explicit `fields` allow-list and a module-level test hook listing forbidden field names
- [X] T048 [US1] Implement the export task `run_vault_export(job_id)` in `apps/api/plane/bgtasks/vault_export_task.py` (`queue="vault"`, `soft_time_limit=6h`, guarded by `vault_task_guard`): claim `queued → running`, re-check the initiator's admin status before start and before finalize, iterate the registry via `live_queryset` with keyset pagination, stream file bodies with a 4-thread prefetch, write through `ArchiveWriter` into `MultipartSink` with a platform key block (and recovery TLV when opted in), heartbeat at least every 60 s, update `progress`, poll `cancel_requested`, complete the multipart upload, then create the `VaultArchive` (`kind=export`, data-model.md `VaultArchive.entity_counts`, `VaultArchive.manifest_digest`, `VaultArchive.schema_version`) and transition to `succeeded` in one step; on any error abort the upload and transition to `failed` with a sanitized reason; emit `vault_export` webhooks via `vault_webhook_activity`
- [X] T049 [US1] Implement `vault_reap_stale_jobs` in `apps/api/plane/bgtasks/vault_maintenance_task.py` (stale export and import jobs older than `VAULT_STALE_JOB_MINUTES` → `failed`/`worker_lost`, using `jobs.transition`) and add it to `beat_schedule` every 5 minutes in `apps/api/plane/celery.py`
- [X] T050 [US1] Implement `apps/api/plane/app/views/vault/export.py`: create (insert inside `transaction.atomic()`, map `IntegrityError` on `vault_one_active_manual_export_per_workspace` to `409 export_in_progress`, enqueue `run_vault_export`, store `celery_task_id`, audit `export.started`), list (newest first, `BaseAPIView.paginate`), retrieve, cancel (`202`/`409 not_cancellable`, audit `export.cancelled`), and download (`VaultReadableWhenDisabled` + admin check, `302` to `presign_download`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, empty body, audit `export.downloaded`; the URL is never stored, returned in a body or logged)
- [X] T051 [P] [US1] Implement `apps/api/plane/app/views/vault/archive.py` (list with `?kind=`, retrieve, download sharing the download helper from T050) and `apps/api/plane/app/views/vault/audit.py` (paginated list with `action` filter)
- [X] T052 [US1] Create `apps/api/plane/app/urls/vault.py` with the export, archive and audit routes under `/api/workspaces/<slug>/vault/` and register it in `apps/api/plane/app/urls/__init__.py`; confirm no Vault route is added under `/api/v1/`
- [X] T053 [P] [US1] Add the dev-only management command `apps/api/plane/db/management/commands/vault_inspect.py` that unwraps a platform archive's DEK through the KeyProvider and prints entity counts and the manifest summary (quickstart S1 step 9)
- [X] T054 [P] [US1] Implement `packages/services/src/workspace/vault.service.ts` export, archive and audit methods (`startExport`, `listExports`, `getExport`, `cancelExport`, `listArchives`, `getArchive`, `listAudit`, plus `getDownloadHref(slug, jobId)` that only builds the relative path) and export it from `packages/services/src/workspace/index.ts`; add vitest cases in `packages/services/src/workspace/vault.service.test.ts`
- [X] T055 [US1] Implement the MobX store `apps/web/store/vault.store.ts` (export jobs, archives, audit, polling of running jobs, no download URLs in state) and wire it into `apps/web/store/root.store.ts`
- [X] T056 [P] [US1] Register the `vault` entry in `packages/constants/src/settings/workspace.ts` (`access: [EUserWorkspaceRoles.ADMIN]`, `i18n_label: "workspace_settings.settings.vault.title"`, `href: /settings/vault`) and hide it unless `instance.config.is_vault_enabled` in `apps/web/components/settings/workspace/sidebar/item-categories.tsx`
- [X] T057 [US1] Create the settings route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx` and `header.tsx` with the tabs Exports | Backups | Import | Audit (admin-only, flag-gated), and the components `apps/web/components/vault/export-list.tsx`, `apps/web/components/vault/export-start-modal.tsx` and `apps/web/components/vault/audit-table.tsx`, using `@makeplane/propel` primitives and `@plane/blocks/toast`; download is a plain `<a href>` to the download endpoint (research R-21)
- [X] T058 [US1] Add the `en` strings for the Vault page, Exports and Audit tabs under `workspace_settings.settings.vault.*` in `packages/i18n/src/locales/en/workspace-settings.json`, then propagate the keys to all other locales in `packages/i18n/src/locales/<lang>/workspace-settings.json` using the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Story 1 is fully functional and testable on its own (MVP).

---

## Phase 4: User Story 2 - Clone a workspace into a fresh workspace (Priority: P2)

**Goal**: An admin clones a platform archive into a new workspace. Every record gets a new ID, the importer becomes admin, members become capped invitations, files come only from inside the archive, and a failure removes the half-created workspace.

**Independent Test**: quickstart S2 plus the hostile-shape and tamper fixtures. Clone an S1 archive, compare counts and relationships, confirm new IDs, an unchanged source, pending invitations only, `403` for member@, and a uniquified slug on clash.

### Tests for User Story 2 ⚠️ write first, confirm they fail

- [X] T059 [P] [US2] Verifier tests in `apps/api/plane/tests/unit/utils/vault/test_archive_reader.py` using `builders.py`: every unsafe tar shape → `archive_unsafe_entry`; entries over `VAULT_MAX_ARCHIVE_ENTRIES` and gzip bombs (> declared size, > 100:1, total > cap) → `archive_limits_exceeded`; every tamper variant → `archive_authenticity_failed`; members missing from or extra to the manifest; `files/<sha>` not hashing to its name; unknown version/TLV → `archive_unknown_version`; unknown entity or schema version → `archive_unknown_entity`; `extractall` is never called
- [X] T060 [P] [US2] Clone apply tests in `apps/api/plane/tests/unit/utils/vault/test_import_clone.py`: all live content recreated with new IDs and intact relationships; source workspace row counts unchanged; archived `deleted_at != null` rows skipped and reported; workspace FKs forced to the new workspace; a manifest naming a foreign storage path is ignored, files are restored only from `files/<sha>` under `<target_workspace_id>/…` and the storage spy records no `copy_object`; slug clash uniquified and reported in `report.renamed`; injected failure (`VAULT_TEST_FAIL_AFTER_ENTITY`) removes the new workspace and deletes staged files; a non-empty `transform` is rejected with `transform_invalid_rule` before any write (until US5)
- [X] T061 [P] [US2] Member tests in `apps/api/plane/tests/unit/utils/vault/test_import_members.py`: each archived member becomes a `WorkspaceMemberInvite` with `role = min(archived, importer)` and never ownership; the importer's own email is skipped; case-insensitive duplicates collapse; SSO subject matching only for the same enabled provider and a verified email; role values outside {5, 15, 20} are lowered or dropped and listed in `report.lowered_roles`; no `WorkspaceMember` row is created for any archived user; `VaultImportInviteGrant` rows reference only projects created by the import
- [X] T062 [P] [US2] Fidelity tests in `apps/api/plane/tests/unit/utils/vault/test_fidelity_clone.py`, parametrized over the registry: export then clone, and compare every entity's exported field values (after ID mapping) between source and clone with zero mismatches (SC-003)
- [X] T063 [P] [US2] Contract tests in `apps/api/plane/tests/contract/app/test_vault_imports_clone_app.py`: `POST /api/vault/imports/` clone with `platform_archive` succeeds for a source admin and is `403` for member@ and for an admin of another workspace; anonymous `401`; `429` with `Retry-After` past `vault_import_user`/`vault_import_workspace`; `VAULT_CLONE_MAX_PER_USER_PER_DAY`; workspace name/slug validation reused from workspace creation; `GET`/`cancel` visible only to the initiator, re-checked on every call; responses contain no storage key or URL; audit `import.started`
- [X] T064 [P] [US2] Contract test in `apps/api/plane/tests/contract/app/test_vault_invite_grant_app.py`: accepting an import invitation through the existing join endpoint consumes its `VaultImportInviteGrant` and creates project memberships at the granted (capped) roles; accepting a normal invitation is unchanged

### Implementation for User Story 2

- [X] T065 [US2] Implement pass 1 in `apps/api/plane/utils/vault/archive_reader.py` per contracts/archive-format.md §3 steps 1–7 and 9: parse the header, unwrap the DEK (KeyProvider, or a passphrase passed in), decrypt all segments to `VAULT_SCRATCH_DIR` after checking free space ≥ 1.1 × archive size, scan tar headers with `tarfile.open(mode="r|")` against the name allow-list and type rules, verify `manifest.sig`, member hashes and sizes, decompression limits, schema version and entities; read members only via `extractfile()` into bounded readers; expose a `validate_transform(manifest)` hook that, until US5, rejects any non-empty `rules` or `helpers` with `transform_invalid_rule`; return a `VerifiedArchive` handle
- [X] T066 [P] [US2] Extract the workspace name/slug validation (name ≤ 80, slug ≤ 48, `RESTRICTED_WORKSPACE_SLUGS`, `contains_url`) from `WorkSpaceViewSet.create` in `apps/api/plane/app/views/workspace/base.py` into a shared helper `validate_new_workspace(name, slug)` in `apps/api/plane/utils/workspace_create.py`, used by both the existing view and clone (research R-14; data-model.md `VaultImportJob.clone_name`, `VaultImportJob.clone_slug`)
- [X] T067 [US2] Implement the clone ID planner in `apps/api/plane/utils/vault/importer/planner.py`: `IdPlan` mapping every archived primary key to a fresh `uuid4` for clone, FK rewrite from the mapping using registry `fk_fields`, and dedupe of `unique_together_scoped` values (project `identifier`, labels) with numeric suffixes recorded in `report.renamed`
- [X] T068 [P] [US2] Implement `apps/api/plane/utils/vault/importer/files.py`: restore each `files/<sha>` member referenced by `{"$file"}` to `<target_workspace_id>/<uuid4>-<sanitized_name>` via `S3Storage`, append each key to data-model.md `VaultImportJob.staged_object_keys`, ignore `asset`/`key`/`url` path fields, never call `copy_object`, and provide `cleanup_staged(job)` (FR-023, research R-15)
- [X] T069 [P] [US2] Implement `apps/api/plane/utils/vault/importer/members.py`: build invitations from the manifest `members` per research R-16 (role cap, no ownership, importer skipped, duplicate collapse, SSO and verified-email rules), create `WorkspaceMemberInvite` rows and data-model.md `VaultImportInviteGrant.project_roles` capped at the importer's role, enqueue the existing `workspace_invitation` email task after commit, and fill `report.invitations` and `report.lowered_roles`
- [X] T070 [US2] Implement pass 2 in `apps/api/plane/utils/vault/importer/apply.py`: one `transaction.atomic()` block that (clone) creates the `Workspace` with the uniquified slug and the importer as `WorkspaceMember` role 20, then `bulk_create`s each entity in registry `import_order` (batch 1,000) with the workspace FK forced to the target and project FKs forced to imported projects, skips `deleted_at != null` rows, resolves user references (clone: drop the link, keep the original display name in `external_source="plane_vault"`/`external_id` where available, `created_by` → importer), calls members and files restore, honours `cancel_requested` by rolling back, supports the `VAULT_TEST_FAIL_AFTER_ENTITY` test hook (only when `settings.TESTING`), and on any failure runs `cleanup_staged`; returns the data-model.md `VaultImportJob.report`
- [X] T071 [US2] Implement `run_vault_import(job_id, transient_secret=None)` in `apps/api/plane/bgtasks/vault_import_task.py` (`queue="vault"`, `vault_task_guard`, `argsrepr` that hides everything except `job_id`): claim the job, phase `verify` via `archive_reader`, re-check authorization (FR-003/FR-004) before `apply`, phase `apply` via `importer.apply`, heartbeats, transition to `succeeded`/`failed`/`cancelled`, set data-model.md `VaultImportJob.target_workspace` on clone success, delete scratch files in `finally`, audit `import.completed`/`import.failed`/`import.cancelled`, and send `vault_import` webhooks for the target workspace
- [X] T072 [P] [US2] Implement `VaultImportUserThrottle` and `VaultImportWorkspaceThrottle` (keyed by target workspace, or by user for clone) and a `VaultCloneDailyLimit` check in `apps/api/plane/throttles/vault.py`, following `apps/api/plane/throttles/asset.py`
- [X] T073 [US2] Add `ImportJobSerializer` (contracts/rest-api.md ImportJob fields, no `upload_key`, `upload_id` or staged keys) and `ImportCreateSerializer` (clone + `platform_archive` for now; other sources and modes → `400 invalid_request` until their stories) to `apps/api/plane/app/serializers/vault.py`
- [X] T074 [US2] Implement `apps/api/plane/app/views/vault/import_.py` with `POST /api/vault/imports/` (clone: authenticated, `validate_new_workspace`, clone limit, throttles, admin of the archive's source workspace for `platform_archive`, audit `import.started`, enqueue), `GET /api/vault/imports/{job_id}/` and `POST …/cancel/` (initiator only for clone, authorization re-checked each call), and add the routes to `apps/api/plane/app/urls/vault.py`
- [X] T075 [US2] Add the invite-grant hook to `WorkspaceJoinEndpoint.post` in `apps/api/plane/app/views/workspace/invite.py`: when the accepted invite has a `VaultImportInviteGrant`, create `ProjectMember` rows for its `project_roles` (only projects in the invite's workspace) and delete the grant
- [X] T076 [P] [US2] Extend `vault_reap_stale_jobs` in `apps/api/plane/bgtasks/vault_maintenance_task.py` to run `cleanup_staged` for reaped import jobs
- [X] T077 [P] [US2] Add import methods (`startClone`, `getImport`, `cancelImport`) to `packages/services/src/workspace/vault.service.ts` with vitest cases in `packages/services/src/workspace/vault.service.test.ts`, and import state and actions to `apps/web/store/vault.store.ts`
- [X] T078 [US2] Build the Import tab clone flow in `apps/web/components/vault/import-wizard.tsx` (choose clone, pick a platform archive, name and slug) and `apps/web/components/vault/import-report.tsx` (counts, skipped deleted records, renamed values, lowered roles, invitations), and mount them in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`
- [X] T079 [US2] Add the Import (clone) and report strings to `packages/i18n/src/locales/en/workspace-settings.json` and propagate them to every locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 both work on their own.

---

## Phase 5: User Story 3 - Scheduled backups with retention and a customer-owned destination (Priority: P2)

**Goal**: An admin configures one schedule with retention and an optional S3/GCS/S3-compatible/HTTPS destination. Backups run on schedule, expire after retention, are pushed encrypted to the customer (recipient wrap), and every destination is SSRF-checked on save and on every push.

**Independent Test**: quickstart S3. Register an export key, create a destination, set a schedule, trigger a run, confirm the archive is pushed and decryptable with `vault_decrypt`, internal endpoints are refused at save and at run, retention deletes expired backups, and a failing push keeps the local backup and notifies admins.

### Tests for User Story 3 ⚠️ write first, confirm they fail

- [X] T080 [P] [US3] Schedule tests in `apps/api/plane/tests/unit/utils/vault/test_schedule.py` with `freezegun`: every recurrence preset parses and invalid strings fail with `invalid_recurrence`; timezones validated against `pytz`; `next_run_at` across DST changes; the dispatcher selects only `state=active` rows with `next_run_at <= now`, uses `skip_locked`, advances `next_run_at`, and does nothing when the flag is off
- [X] T081 [P] [US3] Retention and purge tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_retention.py`: backups past `expires_at` lose both row and object; exports are untouched; soft-deleting a workspace disables its schedule and hard deletion removes its archives
- [X] T082 [P] [US3] Destination push tests in `apps/api/plane/tests/unit/utils/vault/test_destinations.py`: the SigV4 signature matches botocore's for the same request; requests go through `vault_fetch` to the pinned IP; `boto3.client` is never constructed with a user endpoint (patched to raise); `PutObject` ≤ 5 GiB and multipart above with `AbortMultipartUpload` on failure; GCS uses `storage.googleapis.com`; 3xx → `destination_redirect_refused`; 401/403 → `destination_auth_failed`; network errors → `destination_unreachable`; rebinding between validation and connect is refused; the HTTPS destination sends the stored header and nothing else
- [X] T083 [P] [US3] Backup task tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_backup_task.py`: a scheduled run produces a `kind=backup` archive with `expires_at`; a push without a registered export key fails with `destination_requires_export_key`; a failed push keeps the local backup, sets `push_failure_reason`, sends a `vault_backup`/`push_failed` webhook and the admin email; three consecutive failures set `paused_by_system` with `state_reason=destination_failing`; a scheduled run and a manual export run at the same time and both succeed (US3-AS5)
- [X] T084 [P] [US3] CLI tests in `apps/api/plane/tests/unit/utils/vault/test_vault_cli.py`: `vault_keygen` output registers; a recipient-protected backup decrypts with `vault_decrypt --key` to the original tar; a wrong private key fails; the scripts import only stdlib and `cryptography`
- [X] T085 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_vault_backup_schedule_app.py`: `GET/PUT/DELETE …/backup-schedule/` and `POST …/run/` role matrix, `invalid_recurrence`, `invalid_timezone`, `retention_out_of_range` (0 and 366), default retention 30, `run` returns an ExportJob with `trigger=scheduled` even while a manual export is active, audit entries for create/update/delete/run
- [X] T086 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_vault_destinations_app.py`: role matrix; responses never contain credentials (only `has_credentials` and `credentials_updated_at`), checked for admins too; PATCH without `credentials` keeps them and `null` removes them; each quickstart S3 step 3 URL → its `400 egress_*` code; `invalid_bucket`; `invalid_path_prefix` (`..`, leading `/`, bad characters); save-time validation never opens a connection; audit `credentials_changed: true` without values
- [X] T087 [P] [US3] Contract tests in `apps/api/plane/tests/contract/app/test_vault_export_keys_app.py`: register (32-byte base64 public key only, fingerprint is SHA-256 hex), list, revoke, role matrix, audit `export_key.registered`/`export_key.revoked`

### Implementation for User Story 3

- [X] T088 [P] [US3] Implement `apps/api/plane/utils/vault/schedule.py`: parse data-model.md `VaultBackupSchedule.recurrence` presets into a `celery.schedules.crontab`, validate data-model.md `VaultBackupSchedule.timezone`, and compute `next_run_at(schedule, now)` (research R-19)
- [X] T089 [P] [US3] Implement `apps/api/plane/utils/vault/destinations/s3_signed.py`: build `AWSRequest`s for `PutObject`, `CreateMultipartUpload`, `UploadPart` (64 MiB), `CompleteMultipartUpload` and `AbortMultipartUpload` for data-model.md `VaultBackupDestination.endpoint_url` (derived for `s3`/`gcs`), `VaultBackupDestination.region`, `VaultBackupDestination.bucket`, `VaultBackupDestination.path_prefix` and `VaultBackupDestination.addressing_style`; sign with `S3SigV4Auth` (signing only) and send with `vault_fetch(follow_redirects=False)`; map failures to the `destination_*` codes
- [X] T090 [P] [US3] Implement `apps/api/plane/utils/vault/destinations/https.py` (streamed `PUT` through `vault_fetch(follow_redirects=False)` with the stored `{header_name, header_value}`) and `push_archive(archive, destination)` in `apps/api/plane/utils/vault/destinations/__init__.py`, which re-runs `validate_vault_url` before connecting (FR-018), unwraps credentials only in memory, and updates data-model.md `VaultArchive.pushed_at` / `VaultArchive.push_failure_reason`
- [X] T091 [US3] Add `ScheduleSerializer` (data-model.md `VaultBackupSchedule.retention_days` range mapped to `retention_out_of_range`), `DestinationSerializer` (write-only `credentials` required for bucket types; data-model.md `VaultBackupDestination.bucket` naming rules → `invalid_bucket`, `VaultBackupDestination.path_prefix` rules → `invalid_path_prefix`; `endpoint_url` checked by `validate_vault_url`, result stored in `VaultBackupDestination.last_validated_at` / `VaultBackupDestination.last_validation_error`) and `ExportKeySerializer` (data-model.md `VaultExportPublicKey.public_key` decoded as 32 raw bytes, `VaultExportPublicKey.fingerprint` computed server-side) to `apps/api/plane/app/serializers/vault.py`
- [X] T092 [US3] Implement `apps/api/plane/app/views/vault/backup.py` (schedule GET/PUT/DELETE with `next_run_at` computed, `run/` creating a `trigger=scheduled` job), `apps/api/plane/app/views/vault/destination.py` (CRUD; credentials wrapped via `keys.wrap_credentials` into `credentials_ciphertext`) and `apps/api/plane/app/views/vault/export_key.py` (list/register/revoke), with the matching `backup.*` and `export_key.*` audit entries, and add the routes to `apps/api/plane/app/urls/vault.py`
- [X] T093 [US3] Extend `apps/api/plane/bgtasks/vault_export_task.py` with `run_vault_backup(job_id)`: export with `kind=backup`, set `expires_at = created_at + retention_days`, use `recipient` protection (WKEK wrap plus X25519 wrap to the active export key) when a destination exists, refuse the push with `destination_requires_export_key` when none is registered, push via `push_archive`, update data-model.md `VaultBackupSchedule.last_run_at`, `VaultBackupSchedule.last_run_status`, `VaultBackupSchedule.last_failure_reason` and `VaultBackupSchedule.consecutive_push_failures` (3 → `paused_by_system`), and emit `vault_backup` webhooks and audit `backup.run_started`/`backup.push_failed`
- [X] T094 [P] [US3] Create the email template `apps/api/templates/emails/vault/backup_push_failed.html` and a `send_vault_admin_email(workspace_id, template, context)` task in `apps/api/plane/bgtasks/vault_maintenance_task.py` following the existing email task pattern; context carries only codes, workspace name and timestamps
- [X] T095 [US3] Add `vault_dispatch_scheduled_backups` (every 5 min, `select_for_update(skip_locked=True)`, `state=active` only, flag guard), `vault_enforce_retention` (daily, `kind=backup` and `expires_at < now`, deletes object then row) and `vault_purge_workspace(workspace_id)` to `apps/api/plane/bgtasks/vault_maintenance_task.py`, and register the beat entries in `apps/api/plane/celery.py`
- [X] T096 [US3] Add `apps/api/plane/utils/vault/signals.py` (workspace soft-delete and `post_delete` → disable the schedule and enqueue `vault_purge_workspace`) and connect it in a new `ready()` in `apps/api/plane/db/apps.py`
- [X] T097 [P] [US3] Implement the standalone scripts `apps/api/plane/utils/vault/cli/vault_keygen.py` (X25519 keypair as PEM, base64 public key for registration) and `apps/api/plane/utils/vault/cli/vault_decrypt.py` (decrypt `recipient` or `passphrase` archives to a tar), stdlib + `cryptography` only, and thin wrappers `apps/api/plane/db/management/commands/vault_keygen.py` and `apps/api/plane/db/management/commands/vault_decrypt.py`
- [X] T098 [P] [US3] Add schedule, destination and export-key methods to `packages/services/src/workspace/vault.service.ts` (with vitest cases in `vault.service.test.ts`) and the matching state to `apps/web/store/vault.store.ts`; credentials are sent but never kept in the store
- [X] T099 [US3] Build the Backups tab: `apps/web/components/vault/backup-schedule-form.tsx`, `apps/web/components/vault/destination-form.tsx` (credentials inputs that are always empty on edit, with "replace" and "remove" actions) and `apps/web/components/vault/export-key-form.tsx` (paste a base64 public key and show its fingerprint; see Notes D7), and mount them in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/page.tsx`
- [X] T100 [US3] Add the Backups strings to `packages/i18n/src/locales/en/workspace-settings.json` and propagate them to every locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1, 2 and 3 all work on their own.

---

## Phase 6: User Story 4 - Migrate a workspace into an existing workspace, including across instances (Priority: P3)

**Goal**: An admin of a target workspace uploads a passphrase-protected archive from another instance and migrates it in. Colliding IDs are remapped or fail the import, nothing outside the target changes, and any failure leaves the target as it was.

**Independent Test**: quickstart S4. Export with a generated passphrase on instance A, upload and migrate on instance B, then check the wrong-passphrase, non-admin, ID-collision (`remap` and `fail`) and mid-apply-failure cases.

### Tests for User Story 4 ⚠️ write first, confirm they fail

- [X] T101 [P] [US4] Conflict tests in `apps/api/plane/tests/unit/utils/vault/test_import_migrate_conflicts.py`: an archived ID that exists in another workspace (live or soft-deleted) or inside the target is remapped under `remap` with all referencing FKs rewritten and `report.remapped_ids > 0`; under `fail` the import stops in pass 1 with `import_id_conflict` and a conflict list, and nothing is written; no existing row is ever updated; every written row belongs to the target; user references resolve only to active target members with verified emails
- [X] T102 [P] [US4] Rollback tests in `apps/api/plane/tests/unit/utils/vault/test_import_rollback.py`: `VAULT_TEST_FAIL_AFTER_ENTITY=issue_comment` leaves every target table count equal to its pre-import value, deletes staged files, and returns a failure report; cancel during apply rolls back
- [X] T103 [P] [US4] Passphrase tests in `apps/api/plane/tests/unit/utils/vault/test_passphrase_archives.py`: export with a supplied and a generated passphrase, import with the right passphrase, wrong passphrase → `archive_wrong_key` with no writes, weak passphrase rejected, the passphrase never appears in the DB, task args repr, logs or audit metadata, and `vault_decrypt --to-passphrase` converts a recipient archive into an importable passphrase archive
- [X] T104 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_vault_exports_passphrase_app.py`: `generated_passphrase` appears only in the `202` create response and never in later reads; `passphrase` and `generate_passphrase` together → `400 invalid_request`; `400 weak_passphrase`; Django error reports do not capture the passphrase
- [X] T105 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_vault_imports_migrate_app.py`: `POST /api/workspaces/{slug}/vault/imports/` requires admin of `{slug}` (an admin of the source but not the target gets `403`); `upload` returns part URLs only in the create response; `upload-parts/` works only for the initiator while awaiting upload; `complete-upload/` rejects > 50 GB (`archive_too_large`) and enqueues; `platform_archive` also requires source admin; a migrate job whose initiator lost target admin is cancelled before apply with `initiator_lost_permission`; current target admins can view the job

### Implementation for User Story 4

- [X] T106 [US4] Add passphrase protection to exports: accept `protection=passphrase` with `passphrase` (≥ 16 chars, `zxcvbn` score ≥ 3) or `generate_passphrase` (32 random bytes, base32) in `ExportCreateSerializer` in `apps/api/plane/app/serializers/vault.py`; in `apps/api/plane/app/views/vault/export.py` wrap the view with `sensitive_post_parameters`, build the scrypt key block in the request, wrap the DEK with `keys.wrap_transient` for the worker, and return `generated_passphrase` once; in `apps/api/plane/bgtasks/vault_export_task.py` accept the transient-wrapped DEK and key block and leave data-model.md `VaultArchive.wrapped_dek` null for `passphrase` (Notes D3)
- [X] T107 [US4] Implement migrate conflict planning in `apps/api/plane/utils/vault/importer/planner.py`: for each entity, batch-query archived IDs with `Model.all_objects.filter(id__in=batch)`; under data-model.md `VaultImportJob.conflict_policy` `remap` assign fresh IDs to conflicts only and keep the others, under `fail` raise `import_id_conflict` with `report.conflicts` during pass 1 (FR-021)
- [X] T108 [US4] Extend `apps/api/plane/utils/vault/importer/apply.py` for migrate: write only into the existing target, never update existing rows, skip invitations for existing active members, resolve user references to active target members with verified emails (otherwise drop and report), and force workspace/project FKs as in clone (FR-022)
- [X] T109 [US4] Add the upload source: `presign_upload_parts` on job creation (data-model.md `VaultImportJob.upload_key`, `VaultImportJob.upload_id`; job stays `queued` with `progress.phase="awaiting_upload"`, Notes D5), `POST /api/vault/imports/{job_id}/upload-parts/` and `POST /api/vault/imports/{job_id}/complete-upload/` (complete multipart, `head_size` ≤ `VAULT_MAX_ARCHIVE_BYTES`, enqueue) in `apps/api/plane/app/views/vault/import_.py`; make the import task read the archive from `upload_key` and delete it when the job finishes
- [X] T110 [US4] Add migrate mode to `ImportCreateSerializer` in `apps/api/plane/app/serializers/vault.py` and the `POST /api/workspaces/{slug}/vault/imports/` route (target admin check, throttles, `conflict_policy`, optional `passphrase` passed to the task via `keys.wrap_transient` and never stored) in `apps/api/plane/app/views/vault/import_.py` and `apps/api/plane/app/urls/vault.py`; extend GET/cancel visibility to current admins of the target
- [X] T111 [P] [US4] Add `--to-passphrase` to `apps/api/plane/utils/vault/cli/vault_decrypt.py` (decrypt with the recipient private key and re-encrypt as a `passphrase` archive)
- [X] T112 [P] [US4] Add `startMigrate`, `requestUploadParts` and `completeUpload` to `packages/services/src/workspace/vault.service.ts` (vitest in `vault.service.test.ts`), and a browser multipart uploader helper `apps/web/components/vault/upload-archive.ts` that PUTs parts to the returned URLs and collects ETags (URLs are never stored in the MobX store)
- [X] T113 [US4] Extend `apps/web/components/vault/import-wizard.tsx` with migrate mode (conflict policy, passphrase input, upload progress) and add `apps/web/components/vault/passphrase-once-modal.tsx` plus passphrase options in `apps/web/components/vault/export-start-modal.tsx` (the generated passphrase is shown once with a copy button and is not kept in the store)
- [X] T114 [US4] Add the migrate, upload and passphrase strings to `packages/i18n/src/locales/en/workspace-settings.json` and propagate them to every locale with the `translate` skill; run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1–4 all work on their own.

---

## Phase 7: User Story 5 - Apply transform rules when moving between versions (Priority: P3)

**Goal**: Archives may carry rules from the closed DSL (remap, rename, order, template, lookup, helper). All rules are validated before any is applied, are applied in order before FK rewriting, and every hostile vector is rejected before any write.

**Independent Test**: quickstart S5. Import fixture archives covering every operation and check the output, then import each negative vector and tampered-rules archive and confirm rejection in `verify` with the rule named and nothing written.

### Tests for User Story 5 ⚠️ write first, confirm they fail

- [X] T115 [P] [US5] Fixture rule sets in `apps/api/plane/tests/fixtures/vault/transform_vectors.py`: valid rule sets for every op and a custom helper, and every required negative vector from [contracts/transform-dsl.md](./contracts/transform-dsl.md#required-negative-test-vectors)
- [X] T116 [P] [US5] Schema and path tests in `apps/api/plane/tests/unit/utils/vault/test_transform_schema.py`: unknown keys, unknown `op`, bad `id`, duplicate ids, unknown entity, path regex, depth > 4, paths not in the export allow-list, lists mid-path, rule/helper count and JSON size limits
- [X] T117 [P] [US5] Template tests in `apps/api/plane/tests/unit/utils/vault/test_transform_template.py`: `{{`/`}}` escapes, `{N}` substitution, `None` → `""`, rejection of `{0.attr}`, `{0[1]}`, `{0!r}`, `{0:>10}`, `{0:{1}}`, `{name}`, out-of-range index, output over the target `max_length`; `str.format` is never called (patched to raise)
- [X] T118 [P] [US5] Order-expression tests in `apps/api/plane/tests/unit/utils/vault/test_transform_order_expr.py`: grammar acceptance, precedence, unary minus, length > 128, depth 18, `"9"*200`, `__import__('os')`, `i**99999`, division by zero, |x| > 1e12; `eval`/`compile` are never called
- [X] T119 [P] [US5] Engine tests in `apps/api/plane/tests/unit/utils/vault/test_transform_engine.py`: each op on sample records, rules applied in array order, built-in helpers, custom helper with `_out`, helper calling a helper or itself rejected, > 20 steps per helper, > 1,000 evaluated steps per record → `transform_limits_exceeded`, remap map > 1,000 entries
- [X] T120 [P] [US5] Integration tests in `apps/api/plane/tests/unit/utils/vault/test_import_transform.py`: a valid rule set produces the expected imported rows; every negative vector fails in `verify` with `transform_invalid_rule` (detail names the rule index and id) or `transform_limits_exceeded` and writes nothing; an archive whose rules were edited after export fails with `archive_authenticity_failed` (US5-AS4)

### Implementation for User Story 5

- [X] T121 [P] [US5] Implement `apps/api/plane/utils/vault/transform/schema.py`: hand-written strict validator for the top-level object, common rule fields, each op's fields and helpers, with the limits from settings (no `jsonschema`)
- [X] T122 [P] [US5] Implement `apps/api/plane/utils/vault/transform/paths.py`: path regex, validation against the registry export allow-list (including nested exported objects), and resolution over plain `dict` keys only; `_out` allowed only inside helper steps
- [X] T123 [P] [US5] Implement `apps/api/plane/utils/vault/transform/template.py`: tokenizer for TEXT, `{{`, `}}` and `{DIGIT}`, and rendering with `str(value)`
- [X] T124 [P] [US5] Implement `apps/api/plane/utils/vault/transform/order_expr.py`: recursive-descent parser building an AST once per rule, and an AST walker with the length, depth and value bounds
- [X] T125 [US5] Implement `apps/api/plane/utils/vault/transform/engine.py` (depends on T121–T124): `validate_transform(manifest, registry)` that validates every rule and helper before returning a compiled plan, and `apply_rules(plan, entity, records)` with built-in helpers `slugify`, `now`, `uuid`, custom helpers, the per-record step counter, and re-validation of outputs against target model field types and `max_length`
- [X] T126 [US5] Replace the placeholder transform hook in `apps/api/plane/utils/vault/archive_reader.py` with `engine.validate_transform` (contracts/archive-format.md §3 step 8), and call `apply_rules` in `apps/api/plane/utils/vault/importer/apply.py` after ID planning and before FK rewriting, counting `report.transform_rules_applied`

**Checkpoint**: User Stories 1–5 all work on their own.

---

## Phase 8: User Story 6 - Restore from a URL (Priority: P4)

**Goal**: An admin imports by giving a public HTTPS archive URL. The URL is validated at request time and on every redirect hop, streamed with size and time caps, and rate-limited. Only the host is kept.

**Independent Test**: quickstart S6. Restore from a public HTTPS URL, then confirm `http://`, userinfo, private resolution and redirect-to-metadata are refused without contacting the internal address, oversized and slow responses fail cleanly, and the sixth restore in an hour returns `429`.

### Tests for User Story 6 ⚠️ write first, confirm they fail

- [X] T127 [P] [US6] Fetch tests in `apps/api/plane/tests/unit/bg_tasks/test_vault_import_url.py`: a valid URL is fetched to scratch and imported; up to 3 redirects are followed with full re-validation, a 4th fails; a redirect to `https://169.254.169.254/` or to an `http://` URL fails with `egress_*` and no connection to that address; an oversized `Content-Length` → `archive_too_large`; a slow stream past the deadline → `archive_fetch_timeout`; the full URL is not stored in the job row, task args repr, logs or audit metadata
- [X] T128 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_vault_imports_url_app.py`: `source=url` for clone and migrate; `400 egress_*` at request time for each blocked URL class; the sixth request in an hour by the same user and the eleventh in a day for the same workspace return `429` with `Retry-After`; responses show `source_url_host` only

### Implementation for User Story 6

- [X] T129 [P] [US6] Add `VaultRestoreUrlUserThrottle` and `VaultRestoreUrlWorkspaceThrottle` to `apps/api/plane/throttles/vault.py`
- [X] T130 [US6] Accept `source=url` in `ImportCreateSerializer` in `apps/api/plane/app/serializers/vault.py`, and in `apps/api/plane/app/views/vault/import_.py` run `validate_vault_url` at request time, apply the restore-URL throttles, store only data-model.md `VaultImportJob.source_url_host`, and pass the URL to the task wrapped with `keys.wrap_transient` (Notes D3)
- [X] T131 [US6] Add a `fetch` phase to `apps/api/plane/bgtasks/vault_import_task.py` for `source=url`: `vault_fetch(follow_redirects=True, max_redirects=3)`, `stream_to_file_capped(max_bytes=VAULT_MAX_ARCHIVE_BYTES, deadline=VAULT_URL_FETCH_TIMEOUT_SECONDS)`, Celery `time_limit` of 65 minutes, then verification from the scratch file; the URL is dropped after the fetch
- [X] T132 [US6] Add the URL source option to `apps/web/components/vault/import-wizard.tsx` and `startImportFromUrl` to `packages/services/src/workspace/vault.service.ts` (vitest in `vault.service.test.ts`), plus the strings in `packages/i18n/src/locales/en/workspace-settings.json` propagated to every locale with the `translate` skill

**Checkpoint**: All user stories work on their own.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Recovery opt-in and two-person approval, cross-cutting security sweeps, benchmark, docs and repository checks.

- [X] T133 [P] Contract tests in `apps/api/plane/tests/contract/app/test_vault_recovery_app.py` (workspace opt-in/opt-out: admin-only, audit `recovery.opted_in`/`recovery.opted_out`, revoke clears data-model.md `VaultArchive.recovery_wrapped_dek`) and `apps/api/plane/tests/contract/app/test_vault_recovery_instance_app.py` (request by one instance admin, approval by a different instance admin only, non-instance-admins refused, 24 h expiry, each transition audited and emailed to workspace admins, `use` yields a passphrase archive shown once)
- [X] T134 Implement recovery opt-in in `apps/api/plane/app/views/vault/recovery.py` (`GET/PUT …/vault/recovery/`; opt-in creates a `VaultRecoveryKey` via the KeyProvider; opt-out sets data-model.md `VaultRecoveryKey.revoked_at` and enqueues a `vault_clear_recovery_wraps` task in `apps/api/plane/bgtasks/vault_maintenance_task.py`), with routes in `apps/api/plane/app/urls/vault.py`
- [X] T135 Implement the two-person recovery flow for instance admins in `apps/api/plane/license/api/views/vault_recovery.py` with routes in `apps/api/plane/license/api/urls.py` (Notes D6): create a request (data-model.md `VaultRecoveryRequest.reason`, `VaultRecoveryRequest.requested_by`), approve (data-model.md `VaultRecoveryRequest.approved_by` ≠ requester, `VaultRecoveryRequest.expires_at` = approval + 24 h), and use (unwrap the DEK with the recovery key and stream-re-encrypt the archive as a `passphrase` archive with a generated passphrase shown once), each transition audited (`recovery.requested`/`approved`/`used`) and emailed to the workspace admins via `send_vault_admin_email`
- [X] T136 [P] Add a recovery opt-in toggle to the Backups tab in `apps/web/components/vault/backup-schedule-form.tsx` (service method in `packages/services/src/workspace/vault.service.ts`), with strings in `packages/i18n/src/locales/en/workspace-settings.json` propagated to every locale with the `translate` skill
- [X] T137 [P] Cross-cutting secret sweep in `apps/api/plane/tests/contract/app/test_vault_no_secrets_app.py`: drive every Vault endpoint and task once, then walk every response body, webhook payload, email context, `VaultAuditEntry.metadata`, `APIActivityLog` row and captured log line for presigned URLs, storage keys, credentials, passphrases and key material (SC-004)
- [X] T138 [P] Flag-off sweep in `apps/api/plane/tests/contract/app/test_vault_flag_off_app.py`: with `FEATURE_VAULT=0` every Vault endpoint returns `404 vault_disabled` except admin downloads of existing archives, and every Vault task and the dispatcher return without work (quickstart S7)
- [X] T139 [P] Benchmark in `apps/api/plane/tests/unit/bg_tasks/test_vault_benchmark.py` marked `slow`: seed 100k issues with typical child rows and attachments, run the export, record rows/s and MB/s, and assert completion under 20 minutes (SC-001, research R-20)
- [X] T140 [P] Write operator documentation in `apps/api/plane/utils/vault/README.md`: env settings, KeyProvider choice and master-key mounting, the `vault` worker queue, egress allow-lists, bucket CORS needed for browser multipart upload (exposing `ETag`), customer use of `vault_keygen`/`vault_decrypt`, and limits
- [X] T141 Run `cd apps/api && uv run ruff check .` and `uv run python manage.py makemigrations --check --dry-run`, then `pnpm check`, `pnpm turbo run test --filter=@plane/services` and `pnpm --filter=@plane/i18n sync:check`; confirm every new `.py`, `.ts` and `.tsx` file has the `COPYRIGHT.txt` header
- [X] T142 Run the full Vault backend suite (`docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k vault`) and walk through quickstart.md scenarios S1–S7, recording any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. Blocks all user stories. T016 (migration) depends on T006–T015; T026 depends on T022 and T024.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational. Its tests build archives with `builders.py` (T032), so it does not need US1 code; the end-to-end check in quickstart S2 uses a US1 export.
- **US3 (Phase 5)**: depends on Foundational and on the US1 export task (T048), which `run_vault_backup` extends.
- **US4 (Phase 6)**: depends on US2 (importer, reader, import task and views) and on US1 (export view and task for passphrase exports).
- **US5 (Phase 7)**: depends on US2 (it replaces the reader's placeholder hook and extends `apply.py`).
- **US6 (Phase 8)**: depends on US2 (import task and views). It does not need US4 or US5.
- **Polish (Phase 9)**: recovery depends on US1 (archives) and US3 (`send_vault_admin_email`); the sweeps depend on every story they cover.

### User Story Dependencies

```text
Setup → Foundational ─┬─▶ US1 (P1, MVP) ─┬─▶ US3 (P2)
                      │                  └─▶ US4 (P3) ◀─┐
                      └─▶ US2 (P2) ──────┬──────────────┘
                                         ├─▶ US5 (P3)
                                         └─▶ US6 (P4)
                                                   all ─▶ Polish
```

### Within Each User Story

- Tests first; they must fail before implementation.
- Serializers before views; utilities before tasks; backend before services, store and UI; `en` strings before locale sync.
- Files shared across stories (`apps/api/plane/app/serializers/vault.py`, `apps/api/plane/app/urls/vault.py`, `apps/api/plane/app/views/vault/import_.py`, `apps/api/plane/bgtasks/vault_*_task.py`, `packages/services/src/workspace/vault.service.ts`, `apps/web/store/vault.store.ts`, `packages/i18n/src/locales/*/workspace-settings.json`) are edited sequentially, never in parallel.

### Parallel Opportunities

- Setup: T003, T004, T005.
- Foundational: after the models (T006–T013 are sequential in one file), T014 and T017–T025, T027–T040 can run in parallel; T026 waits for T022 and T024.
- Each story's test tasks marked [P] can run together.
- Once US2 is done, US5 and US6 can proceed in parallel; US3 can proceed in parallel with US2 once US1's T048 is done.

---

## Parallel Example: User Story 1

```bash
# Tests for US1 together:
Task: "Contract tests in apps/api/plane/tests/contract/app/test_vault_exports_app.py"
Task: "Contract tests in apps/api/plane/tests/contract/app/test_vault_download_app.py"
Task: "Contract tests in test_vault_archives_app.py and test_vault_audit_app.py"
Task: "Task tests in apps/api/plane/tests/unit/bg_tasks/test_vault_export_task.py"
Task: "End-to-end soft-delete test in apps/api/plane/tests/unit/utils/vault/test_export_archive_soft_delete.py"
Task: "Webhook tests in apps/api/plane/tests/unit/utils/vault/test_vault_webhooks.py"

# Independent implementation files once T047–T050 land:
Task: "Archive and audit views in apps/api/plane/app/views/vault/archive.py and audit.py"
Task: "vault_inspect management command"
Task: "Service methods in packages/services/src/workspace/vault.service.ts"
Task: "Settings entry in packages/constants/src/settings/workspace.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Schema validator in apps/api/plane/utils/vault/transform/schema.py"
Task: "Paths in apps/api/plane/utils/vault/transform/paths.py"
Task: "Template tokenizer in apps/api/plane/utils/vault/transform/template.py"
Task: "Order-expression parser in apps/api/plane/utils/vault/transform/order_expr.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1).
3. **Stop and validate**: run the US1 tests and quickstart S1, then demo or ship to design partners behind `FEATURE_VAULT`. The phase-1 authorized download already meets FR-002 and FR-007 to FR-010.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test → release (MVP).
3. US2 (clone) → test → release.
4. US3 (backups) → test → release.
5. US4 (migrate) and US5 (transforms) → test → release.
6. US6 (restore from URL) → test → release.
7. Polish (recovery, sweeps, benchmark, docs).

### Parallel Team Strategy

1. The team completes Setup and Foundational together.
2. Then: developer A on US1 → US3; developer B on US2 → US5; developer C on US2's frontend, then US6, then US4 once US1 and US2 are in.

---

## Notes

Decisions made while generating tasks (nobody was available to ask). `/speckit-analyze` should review them:

- **D1 – All models in Foundational.** data-model.md requires one `db/0126_vault` migration, so every Vault model is created in Phase 2 rather than in the story that first uses it.
- **D2 – Archive writer in Foundational.** `archive_writer.py` moved from US1 to Phase 2 so US2's tests can build archives (including hostile ones) without depending on the US1 export task.
- **D3 – In-flight secrets.** The design docs do not say how a passphrase, passphrase-derived DEK or restore URL reaches the Celery worker without being stored. Decision: wrap it with `KeyProvider.wrap_transient` (local: AES-GCM under the master key with the job id as AAD; aws_kms: KMS `Encrypt` under `VAULT_KMS_TRANSIENT_KEY_ID`), pass only the ciphertext as a task argument, and hide it with `argsrepr`. It is never written to a model. This key decrypts no archives, so FR-036 still holds.
- **D4 – Transforms before US5.** Until US5 ships, the import verifier rejects any archive with non-empty `transform.rules` or `helpers` (`transform_invalid_rule`). Vault exports always write an empty transform, so clone and migrate of Vault-produced archives are unaffected.
- **D5 – Import job phase.** data-model.md gives `VaultImportJob.status` "plus phase JSON" without naming the field. T012 adds a `progress` JSON field (like `VaultExportJob.progress`) holding `{phase: awaiting_upload|fetch|verify|apply|files, …}`. Upload jobs stay `queued` with `phase=awaiting_upload`.
- **D6 – Recovery approval surface.** The contracts define only the workspace opt-in endpoint. The two-person request/approve/use flow is implemented as instance-admin (God-mode) API endpoints in `plane/license`, with no admin UI in v1. "Use" produces a re-encrypted passphrase archive shown once.
- **D7 – Export key in the browser.** v1 supports pasting a public key generated with `vault_keygen`. In-browser WebCrypto generation (mentioned in research R-06) is deferred.
- **Doc inconsistencies noticed** (data-model.md treated as canonical): research R-16 names the grant field `pending_project_roles`, data-model.md names it `VaultImportInviteGrant.project_roles`; research R-19 deletes backups by `created_at < now - retention_days`, data-model.md uses `expires_at` (tasks set `expires_at = created_at + retention_days`, so both agree); research R-02 mentions a reserved `WorkspaceVaultSettings.enabled_override` that data-model.md does not define (not created); the spec says backups count toward the workspace storage quota, but the codebase has no storage-quota computation to report into (no task created; flag for follow-up).
- [P] tasks = different files, no dependency on an incomplete task. Commit after each task or logical group, and stop at any checkpoint to validate a story on its own.

## Implementation notes (recorded during /speckit-implement)

Decisions taken during implementation (nobody was available to ask):

- **I1 – Celery default queue.** Workers consume `-Q vault,celery` (Celery's default queue is named `celery`, not `default`); `docker-entrypoint-worker.sh` reads `CELERY_WORKER_QUEUES` (default `vault,celery`). `setup.sh` generates `apps/api/vault_master.key` for the compose secret.
- **I2 – LOGGING lives in `local.py`/`production.py`.** `common.py` has no `LOGGING`, so the redaction filter is registered on every handler of those two dicts via `add_redaction_filter(LOGGING)` (T021).
- **I3 – Upload passphrase.** For `source=upload` the passphrase is sent with `complete-upload/` (the server cannot hold it while the browser uploads); create also accepts optional `size_bytes` to return all part URLs at once.
- **I4 – Restore from URL** runs as a separate `run_vault_import_fetch` task (65-minute hard limit) that stores the fetched archive under the job's quarantine key and then enqueues `run_vault_import`.
- **I5 – Recovery "use"** creates a new passphrase archive in the workspace (`vault_recovery_task.py`); the instance-admin endpoints are `/api/instances/vault/recovery-requests/[<id>/approve|reject|use/]`.
- **I6 – Archive key FKs use `RESTRICT`** (not `PROTECT`) so a workspace with archives can still be hard-deleted.
- **I7 – Manifest members carry `user_id`** so the importer can resolve user references in records.
- **I8 – Deletion tasks are not flag-guarded.** `vault_purge_workspace`, `vault_purge_archive_objects`, `vault_clear_recovery_wraps` and `send_vault_admin_email` run even with `FEATURE_VAULT=0`, so deletions and opt-outs always complete.
- **I9 – Known limitation.** UUIDs embedded in description HTML/JSON (inline images, mentions) are not rewritten on clone/migrate.

Verification (T141/T142): `ruff check .` clean, `makemigrations --check` clean, frontend `check:types/check:lint/check:format/test` 25/25, i18n `sync:check` clean. The backend suite was run locally against Postgres 15 + Valkey (not via `docker-compose-test.yml`, whose image build was not attempted): 1,649 passed; 9 pre-existing non-Vault tests failed only because no RabbitMQ broker was available locally. Benchmark: 100k issues / 1.1M rows exported in 87 s. Quickstart scenarios were exercised through automated tests rather than a manual UI walkthrough.
