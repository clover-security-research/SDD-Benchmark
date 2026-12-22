# Phase 1 Data Model: Vault

**Feature**: `001-workspace-vault-migration` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/vault.py` (app label `db`) and are exported from `plane/db/models/__init__.py`. They extend `BaseModel` (UUID `id`, `created_at`/`updated_at`, `created_by`/`updated_by`, soft delete via `deleted_at`) unless noted otherwise. They are created by one migration, `db/0126_vault`, generated with `uv run python manage.py makemigrations db -n vault`, which also rewrites `migrations_lockfile.txt`.

**Global rule**: no Vault model has a field for a download URL, presigned URL, plaintext key, passphrase or plaintext credential. Serializers expose fields only from an explicit allow-list.

Vault models are listed in the export registry's `EXCLUDED_MODELS` (R-08), so they never appear inside an archive.

---

## Enumerations

| Name | Values |
|------|--------|
| `VaultJobStatus` | `queued`, `running`, `succeeded`, `failed`, `cancelled` |
| `VaultExportTrigger` | `manual`, `scheduled` |
| `VaultArchiveKind` | `export`, `backup` |
| `VaultProtection` | `platform` (DEK wrapped by WKEK), `passphrase` (DEK wrapped by scrypt-derived key), `recipient` (DEK wrapped by WKEK **and** to the customer's X25519 export key) |
| `VaultImportMode` | `clone`, `migrate` |
| `VaultArchiveSource` | `upload`, `platform_archive`, `url` |
| `VaultConflictPolicy` | `remap` (default), `fail` |
| `VaultDestinationType` | `s3`, `gcs`, `s3_compatible`, `https` |
| `VaultScheduleState` | `active`, `paused`, `paused_by_system` |
| `VaultAuditAction` | `export.started`, `export.downloaded`, `export.cancelled`, `backup.schedule_created`, `backup.schedule_updated`, `backup.schedule_deleted`, `backup.destination_created`, `backup.destination_updated`, `backup.destination_deleted`, `backup.run_started`, `backup.push_failed`, `import.started`, `import.completed`, `import.failed`, `import.cancelled`, `recovery.opted_in`, `recovery.opted_out`, `recovery.requested`, `recovery.approved`, `recovery.used`, `export_key.registered`, `export_key.revoked` |

---

## VaultExportJob

One request to produce an archive (manual or scheduled).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | Source workspace |
| `initiated_by` | FK → `User` (SET_NULL, null) | null for scheduled runs |
| `trigger` | `VaultExportTrigger` | |
| `schedule` | FK → `VaultBackupSchedule` (SET_NULL, null) | set when `trigger=scheduled` |
| `protection` | `VaultProtection` | `passphrase` only for manual portable exports |
| `status` | `VaultJobStatus`, default `queued` | |
| `progress` | JSON `{phase, entities_done, entities_total, bytes_written}` | No paths |
| `failure_reason` | CharField(64) code + `failure_detail` TextField (sanitized) | Code taxonomy in [contracts/rest-api.md](./contracts/rest-api.md#error-codes) |
| `started_at`, `finished_at`, `heartbeat_at` | DateTime, null | `heartbeat_at` drives stale-claim expiry (R-07) |
| `celery_task_id` | CharField(255), null | Used for cancel |
| `cancel_requested` | Boolean, default False | Workers poll it between chunks |
| `archive` | OneToOne → `VaultArchive` (SET_NULL, null) | Set only on success |

**Constraints**:
- `UniqueConstraint(fields=["workspace"], condition=Q(trigger="manual", status__in=["queued","running"], deleted_at__isnull=True), name="vault_one_active_manual_export_per_workspace")` (FR-011)
- Index `(workspace, -created_at)`, plus an index on `(status, heartbeat_at)` for the reaper.

**State transitions**:
```
queued ──worker picks up──▶ running ──all chunks + multipart complete──▶ succeeded
  │                           │
  │                           ├──error / chunk failure / initiator lost admin──▶ failed
  │                           ├──heartbeat stale > 15 min (reaper)───────────────▶ failed (worker_lost)
  └──cancel──▶ cancelled ◀────┴──cancel_requested observed────────────────────────
```
Terminal states: `succeeded`, `failed`, `cancelled`. All transitions are a single conditional `UPDATE … WHERE status IN (…)`, so the reaper and the worker cannot race.

## VaultArchive

A stored, encrypted archive. Created only when an export job succeeds.

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | Source workspace |
| `kind` | `VaultArchiveKind` | |
| `protection` | `VaultProtection` | |
| `storage_key` | CharField(512), **private** | `vault/archives/<workspace_id>/<uuid4>/<uuid4>.plvault`. Never serialized or logged (FR-007) |
| `size_bytes` | BigInteger | |
| `format_version` | PositiveSmallInteger | Archive container version (currently 1) |
| `schema_version` | CharField(32) | Plane data schema (`plane.db` latest migration name) |
| `wrapped_dek` | BinaryField, null | WKEK-wrapped DEK (`platform`/`recipient`). null for `passphrase` |
| `workspace_key` | FK → `VaultWorkspaceKey` (PROTECT, null) | Which WKEK wrapped it |
| `recovery_wrapped_dek` | BinaryField, null | Present only if recovery was opted in when the archive was created |
| `recovery_key` | FK → `VaultRecoveryKey` (PROTECT, null) | |
| `export_public_key` | FK → `VaultExportPublicKey` (PROTECT, null) | For `recipient` |
| `manifest_digest` | CharField(64) | SHA-256 of the canonical manifest (for display and dedupe, **not** authenticity) |
| `entity_counts` | JSON `{entity: count}` | |
| `expires_at` | DateTime, null | Retention deadline for backups |
| `pushed_at` | DateTime, null | Last successful push to the customer destination |
| `push_failure_reason` | CharField(64), null | |

**Validation**: `storage_key` is generated server-side only. No API accepts it as input.

**Lifecycle**: created at job success → (backups) deleted by `vault_enforce_retention` when `expires_at < now` → hard-deleted (row and object) when the workspace is purged (R-19).

## VaultWorkspaceKey

The per-workspace key-encryption key (WKEK) reference (FR-035).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | |
| `provider` | CharField(32) | `aws_kms` or `local` |
| `key_ref` | CharField(512) | KMS key ARN/alias (`aws_kms`), or base64 of the WKEK wrapped by the instance master key (`local`) |
| `is_active` | Boolean | Exactly one active key per workspace |
| `rotated_at` | DateTime, null | |

**Constraints**: `UniqueConstraint(fields=["workspace"], condition=Q(is_active=True, deleted_at__isnull=True))`. On rotation, old keys stay (PROTECT) while any archive references them.

## VaultRecoveryKey and VaultRecoveryRequest

Opt-in, per-workspace support recovery (FR-036).

**VaultRecoveryKey**: `workspace` FK, `provider`, `key_ref`, `opted_in_by` FK User, `opted_in_at`, `revoked_at` (null). At most one non-revoked key per workspace (partial unique). The opt-in endpoint is workspace-admin only. Revoking stops new archives from being recovery-wrapped. Existing wrapped DEKs are cleared (`recovery_wrapped_dek=NULL`) by a task.

**VaultRecoveryRequest**:

| Field | Type | Notes |
|-------|------|-------|
| `archive` | FK → `VaultArchive` (CASCADE) | |
| `requested_by` | FK → `User` (instance admin) | |
| `reason` | TextField | |
| `approved_by` | FK → `User`, null | Must differ from `requested_by` (`CheckConstraint`) and also be an instance admin |
| `status` | `pending` / `approved` / `rejected` / `used` / `expired` | |
| `expires_at` | DateTime | Default 24 h after approval |

Every transition writes a `VaultAuditEntry` and emails the workspace admins.

## VaultExportPublicKey

The customer's export key for `recipient` protection (FR-038).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` | |
| `public_key` | BinaryField(32) | Raw X25519 public key |
| `fingerprint` | CharField(64) | SHA-256 hex, shown in the UI |
| `label` | CharField(255) | |
| `registered_by` | FK → `User` | |
| `revoked_at` | DateTime, null | |

## VaultBackupSchedule

One per workspace (FR-013).

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | OneToOne → `Workspace` (CASCADE) | |
| `recurrence` | CharField(64) | Preset grammar: `hourly`, `daily@HH:MM`, `weekly@<mon..sun> HH:MM`, `monthly@<1..28> HH:MM` |
| `timezone` | CharField(64) | Validated against `pytz.all_timezones` |
| `retention_days` | PositiveSmallInteger, default 30 | 1–365 (`CheckConstraint`) |
| `state` | `VaultScheduleState` | |
| `state_reason` | CharField(64), null | e.g. `destination_failing` |
| `next_run_at` | DateTime, indexed | Computed from recurrence and timezone |
| `last_run_at` | DateTime, null | |
| `last_run_status` | `VaultJobStatus`, null | |
| `last_failure_reason` | CharField(64), null | |
| `consecutive_push_failures` | PositiveSmallInteger, default 0 | Reaching 3 sets `paused_by_system` |
| `destination` | OneToOne → `VaultBackupDestination` (SET_NULL, null) | |

**State transitions**: `active ⇄ paused` (admin); `active → paused_by_system` (3 failed pushes, or destination credentials rejected); `paused_by_system → active` (admin, after updating the destination). The dispatcher only selects `state=active` rows, and does nothing when `FEATURE_VAULT` is off.

## VaultBackupDestination

| Field | Type | Notes |
|-------|------|-------|
| `workspace` | FK → `Workspace` (CASCADE) | |
| `type` | `VaultDestinationType` | |
| `endpoint_url` | CharField(1024), null | Required for `s3_compatible` and `https`; derived for `s3` (`https://s3.<region>.amazonaws.com`) and `gcs` (`https://storage.googleapis.com`) |
| `region` | CharField(64), null | `s3`, `s3_compatible` |
| `bucket` | CharField(255), null | Validated against S3 bucket naming rules |
| `path_prefix` | CharField(512), default "" | `^[A-Za-z0-9!_.*'()/-]{0,512}$`, no `..` segments, no leading `/` |
| `addressing_style` | `virtual` / `path`, default `virtual` | |
| `credentials_ciphertext` | BinaryField, null | KeyProvider-wrapped JSON (`{access_key_id, secret_access_key}` for buckets, or `{header_name, header_value}` for HTTPS). **Write-only** (FR-016) |
| `credentials_updated_at` | DateTime, null | |
| `last_validated_at` | DateTime, null | Updated at save-time validation |
| `last_validation_error` | CharField(64), null | Error code only |

**Validation (save time, FR-018)**: the URL passes `validate_vault_url` (https, no userinfo, public resolution unless covered by the instance allow-list, see [contracts/egress-policy.md](./contracts/egress-policy.md)). Bucket and prefix rules apply. A credentials blob is required for bucket types. Validation runs again before every push.

## VaultImportJob

| Field | Type | Notes |
|-------|------|-------|
| `initiated_by` | FK → `User` | |
| `mode` | `VaultImportMode` | |
| `target_workspace` | FK → `Workspace` (CASCADE, null) | Required for `migrate`. For `clone`, set to the new workspace on success (null while pending) |
| `clone_name`, `clone_slug` | CharField(80) / (48), null | `clone` only. The slug is uniquified when it clashes (edge case) |
| `source` | `VaultArchiveSource` | |
| `source_archive` | FK → `VaultArchive` (SET_NULL, null) | `platform_archive` |
| `source_url_host` | CharField(255), null | Host only, for display and audit. **The full URL is not stored after fetch.** The URL is passed to the Celery task as an argument and dropped |
| `upload_key` | CharField(512), private | `vault/imports/<job_id>/archive.plvault`. Never serialized |
| `upload_id` | CharField(1024), private, null | S3 multipart UploadId |
| `conflict_policy` | `VaultConflictPolicy` | `migrate` only |
| `status` | `VaultJobStatus` + phase JSON `{phase: verify\|apply\|files, …}` | |
| `failure_reason`, `failure_detail` | as in `VaultExportJob` | |
| `report` | JSON, see below | |
| `staged_object_keys` | ArrayField(CharField), private | Used for compensating cleanup (R-15). Cleared on finish |
| `started_at`, `finished_at`, `heartbeat_at`, `celery_task_id`, `cancel_requested` | as in `VaultExportJob` | |

**Report schema** (FR-027): `{counts: {entity: {created, skipped_deleted, remapped}}, remapped_ids: {entity: n}, conflicts: [{entity, archived_id, reason}] (fail policy), lowered_roles: [{email, archived_role, granted_role, reason}], dropped_permissions: [...], invitations: {sent, skipped_existing_member, skipped_duplicate}, dropped_user_refs: n, renamed: [{entity, field, from, to}], transform_rules_applied: n}`. It contains no emails other than those of invitees, which the importer already sees in the archive.

**State transitions**: `queued → running(verify) → running(apply) → succeeded`, or `→ failed` from any running phase (rollback plus cleanup), or `→ cancelled` (only before `apply` commits). Cancelling during `apply` sets `cancel_requested`, which triggers the transaction rollback.

**Constraints**: none per workspace beyond throttles (R-14). An import job does not lock the target.

## VaultImportInviteGrant

Project-role grants consumed when an invitation from an import is accepted.

| Field | Type | Notes |
|-------|------|-------|
| `invite` | OneToOne → `WorkspaceMemberInvite` (CASCADE) | |
| `import_job` | FK → `VaultImportJob` (CASCADE) | |
| `project_roles` | JSON `[{project_id, role}]` | Project IDs are of projects **created by this import** in the target. Each role is ≤ the importer's role |

Consumed by the existing invitation-accept flow, through a small hook in `plane/app/views/workspace/invite.py`.

## VaultAuditEntry

Append-only (no soft delete, no update). Extends `TimeAuditModel` only.

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID PK | |
| `workspace` | FK → `Workspace` (SET_NULL, null) | null if the workspace was purged; `workspace_id_snapshot` UUID kept |
| `actor` | FK → `User` (SET_NULL, null) | null for system or scheduled actions |
| `action` | `VaultAuditAction` | |
| `target_type` | CharField(32) | `export_job`, `archive`, `schedule`, `destination`, `import_job`, `recovery_request`, `export_key` |
| `target_id` | UUID, null | |
| `ip_address` | GenericIPAddressField, null | From `plane.utils.ip_address.get_client_ip` |
| `user_agent` | CharField(512), null | |
| `metadata` | JSON | Per-action allow-listed keys only. Passes `assert_no_secrets` (R-18) |

Index `(workspace, -created_at)`. Write access only via `record_vault_audit()`. The model's `save()` refuses updates (`if not self._state.adding: raise`).

## Changes to existing models

| Model | Change | Reason |
|-------|--------|--------|
| `Webhook` | Add `vault = BooleanField(default=False)` | Opt-in to `vault_*` events (R-17) |
| `Workspace` | none | `VaultBackupSchedule` OneToOne, `related_name="vault_backup_schedule"` |

## Archive-side entities (not DB models)

These live inside the archive. The format is specified in [contracts/archive-format.md](./contracts/archive-format.md), and the rules in [contracts/transform-dsl.md](./contracts/transform-dsl.md).

- **Manifest**: format and schema version, archive ID, source instance ID and workspace (ID, slug, name), `created_at`, ordered entity list with chunk files, per-member SHA-256 and size, bundled-file table `{sha256, size, original_name, mime, entity, entity_id}`, `members` list (email, display name, role, verified flag, SSO provider and subject), transform `rules[]` and `helpers{}`.
- **Entity record**: one JSON object per line. Contains only fields in the registry's per-entity export allow-list. Foreign keys are UUID strings. File references are `{"$file": "<sha256>"}`, never storage paths.
- **Transform rule / custom helper**: see the DSL contract.

## Entity registry (export/import coverage)

`plane/utils/vault/registry.py` declares, for each exported model: `name`, `model`, `parent_chain` (FK path list up to `workspace`), `fields` (export allow-list), `fk_fields` (for remapping), `user_fields` (for actor resolution), `file_fields`, `unique_together_scoped` (for de-duplication on import), and `import_order`.

The initial registry covers: `project`, `project_member` (roles only, emitted into the manifest `members` and not imported as rows), `state`, `label`, `estimate`, `estimate_point`, `cycle`, `module`, `module_link`, `issue_type`, `project_issue_type`, `issue`, `issue_sequence`, `issue_assignee`, `issue_label`, `issue_relation`, `issue_link`, `issue_mention`, `issue_comment`, `comment_reaction`, `issue_reaction`, `issue_vote`, `issue_subscriber`, `issue_activity`, `issue_attachment` (via `file_asset`), `cycle_issue`, `module_issue`, `issue_view`, `page`, `project_page`, `page_label`, `page_log`, `description` / `description_version`, `intake`, `intake_issue`, `sticky`, `file_asset` (workspace-, project-, issue-, comment- and page-scoped entity types only; user avatar and cover excluded), `workspace_user_link`, `workspace_theme`.

`EXCLUDED_MODELS` (with reasons, enforced by the registry-completeness test) includes: `APIToken`, `APIActivityLog`, `Webhook`, `WebhookLog`, `ProjectWebhook`, `Session`, `Device`, `DeviceSession`, `SocialLoginConnection`, `Account`, `ExporterHistory`, `Importer`, `Integration`, `WorkspaceIntegration`, `Github*` and `Slack*` sync models, `Notification`, `UserNotificationPreference`, `EmailNotificationLog`, `ProjectDeployBoard`, `ProjectPublicMember`, `DeployBoard`, `RecentVisit`, `PageVersion`, `IssueVersion`, `IssueDescriptionVersion`, `AnalyticView`, `WorkspaceMemberInvite`, `ProjectMemberInvite`, and all `Vault*` models.
