# Data Model: Workspace Vault — Export, Backup & Migration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All Vault models live in `apps/api/plane/db/models/vault.py` and are created by one migration, `apps/api/plane/db/migrations/0126_vault_models.py`, generated with `uv run python manage.py makemigrations db -n vault_models` (which also updates `apps/api/migrations_lockfile.txt`).

Conventions followed from the repository:

- Primary keys are UUIDs from `BaseModel` (`plane/db/models/base.py`). Rows carry `created_at`, `updated_at`, `created_by`, `updated_by` from `AuditModel`.
- Workspace-scoped rows reference `db.Workspace` with `on_delete=CASCADE`, as `ExporterHistory` does.
- Models that can be soft-deleted use `SoftDeleteModel` only where the spec requires deletion semantics (backups); Vault jobs and audit rows are append-only and are never soft-deleted.
- Secrets are never stored in plaintext. Wrapped keys and encrypted credentials are `BinaryField` values produced by `plane/utils/vault/crypto.py`.

Entity names follow the spec's *Key Entities* section. Where the spec names an entity without a table of its own (for example Member Record and Role / Grant), this plan does not create a table: members come from the existing `WorkspaceMember` model and custom roles are deferred to the Grants model (research R-10).

---

## Entity summary

| Model (table) | Spec entity | Purpose |
|---------------|-------------|---------|
| `VaultDataKey` (`vault_data_keys`) | Archive data-key reference (FR-006, FR-007) | One wrapped data key per workspace, plus its recovery wrap |
| `VaultExportJob` (`vault_export_jobs`) | Export Job | One export run, manual or scheduled |
| `VaultArchive` (`vault_archives`) | Archive | The stored, encrypted bundle produced by an export or backup run |
| `VaultBackupSchedule` (`vault_backup_schedules`) | Backup Schedule | Recurrence, retention and destination choice for a workspace |
| `VaultBackupDestination` (`vault_backup_destinations`) | Backup Destination | Customer-owned or platform-managed target with write-only credentials |
| `VaultBackupRun` (`vault_backup_runs`) | Backup Run | One execution of a schedule, with attempts and result |
| `VaultImportJob` (`vault_import_jobs`) | Import Job | One clone, migrate or restore-from-URL run |
| `VaultAuditEntry` (`vault_audit_entries`) | Audit Entry | Append-only record of Vault actions (FR-045) |

Transform Directive, Custom Helper, Manifest and Member Record (archived) are **archive contents**, not tables. They are defined in [contracts/archive-format.md](./contracts/archive-format.md).

---

## VaultDataKey

One row per workspace. Created on the first export or backup for that workspace.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `workspace` | FK `db.Workspace` | `CASCADE`, **unique** | One active key per workspace |
| `key_version` | int | ≥ 1 | Incremented on rotation (rotation itself is out of scope) |
| `wrapped_dek` | bytes | not null | AES-KW of the 32-byte DEK under `VAULT_KEK` |
| `recovery_wrapped_dek` | bytes | not null | AES-KW of the same DEK under `VAULT_RECOVERY_KEK` (FR-007) |
| `created_at` | datetime | | |

- Plain DEKs are never stored (FR-006).
- Archives reference this row via `VaultArchive.data_key` (FK), not by copying key bytes.

---

## VaultExportJob

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | Job identifier used in API paths and the webhook |
| `workspace` | FK `db.Workspace` | `CASCADE`, indexed | |
| `trigger` | char | `manual` \| `scheduled` | Only `manual` is covered by the concurrency index |
| `requested_by` | FK `db.User`, null | `SET_NULL` | Null for scheduled runs |
| `backup_run` | FK `VaultBackupRun`, null | `SET_NULL` | Set when `trigger = scheduled` |
| `status` | char | `queued` \| `running` \| `completed` \| `failed` | State machine below |
| `started_at` | datetime, null | | Set when the worker opens the snapshot transaction |
| `snapshot_at` | datetime, null | | `transaction_timestamp()` of the snapshot (FR-003) |
| `finished_at` | datetime, null | | |
| `failure_reason` | text | blank allowed | Human-readable, never contains credentials (audit guard applies) |
| `archive` | OneToOne `VaultArchive`, null | `SET_NULL` | Exists only when `status = completed` |

**Constraints**

- `UniqueConstraint(fields=["workspace"], condition=Q(trigger="manual", status__in=["queued", "running"]), name="vault_one_manual_export_in_progress")` — enforces FR-004 and SC-005 at the database level.
- Index on `(workspace, -created_at)` for listing.

**State machine**

```text
queued ──worker starts snapshot──▶ running ──multipart complete + verify ok──▶ completed
   │                                  │
   └──────────── error ───────────────┴──────────── error ──▶ failed
```

- `failed` is terminal. A retry creates a new job (spec edge case).
- A `completed` job is immutable.

---

## VaultArchive

The stored bundle. Exists only after verification, so nothing is downloadable before completion (FR-005).

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | Archive identifier |
| `workspace` | FK `db.Workspace` | `CASCADE`, indexed | Source workspace |
| `source_instance` | char(255) | not null | Instance identifier (from instance config) for cross-instance restores |
| `schema_version` | char(16) | not null | Archive format version, e.g. `1` |
| `storage_key` | text | not null, **never serialized** | S3 object key (FR-013 excludes it from webhooks; status and download responses never expose it) |
| `size_bytes` | bigint | ≥ 0 | |
| `checksum_sha256` | char(64) | hex | Over the stored ciphertext and recorded in the manifest (FR-008) |
| `data_key` | FK `VaultDataKey` | `PROTECT` | Reference only (FR-006) |
| `created_at` | datetime | | Creation time |
| `retention_expires_at` | datetime, null | indexed | Set for scheduled backups only; null means keep until deleted (FR-019) |
| `deleted_at` | datetime, null | | Set when removed by retention or on demand (FR-019, FR-020); the row is kept for the audit trail with `storage_key` cleared |

**Invariants**

- `storage_key` is cleared when `deleted_at` is set. The object no longer exists after that point (checked by the retention contract test).
- Downloads require `deleted_at is null` and `retention_expires_at` null or in the future.

---

## VaultBackupSchedule

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `workspace` | FK `db.Workspace` | **unique** | One schedule per workspace |
| `enabled` | bool | default `true` | |
| `recurrence` | char | `daily` (default) | Nightly at `run_at_utc` (FR-014); weekly is a follow-up |
| `run_at_utc` | time | default `02:00` | |
| `retention_days` | int | default `30`; within `VAULT_RETENTION_DAYS_MIN`..`MAX` (FR-014) | |
| `destination` | FK `VaultBackupDestination`, null | `SET_NULL` | Null means platform-managed storage (FR-015) |
| `last_run_at` | datetime, null | | |
| `next_run_at` | datetime | indexed | Used by the dispatcher (R-07) |

---

## VaultBackupDestination

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `workspace` | FK `db.Workspace` | `CASCADE` | |
| `type` | char | `platform_managed` \| `s3_bucket` \| `s3_compatible` \| `https_post` | Platform-managed is implicit when `schedule.destination` is null; the enum keeps the spec's four types explicit |
| `endpoint_url` | URL (max 1024) | https only (FR-024), validated (FR-017) | Empty for `platform_managed` |
| `container_name` | char(255), blank | bucket name or prefix | |
| `credentials_encrypted` | bytes, blank | encrypted with the workspace DEK (FR-016) | Write-only; never returned |
| `credential_hint` | char(8), blank | last 4 characters of the access-key id (or empty) | The only credential-derived value ever returned |
| `validation_status` | char | `pending` \| `valid` \| `invalid` | |
| `validation_reason` | text, blank | shown to the admin on rejection (FR-017) | |
| `last_validated_at` | datetime, null | | |
| `created_at`, `updated_at` | datetime | | |

**Validation rules**

- Scheme must be `https` (FR-024); host must pass `validate_destination_url` (R-06, FR-021) at save time and before every run.
- A private host is accepted only if it is in the operator allowlist `VAULT_PRIVATE_DESTINATION_ALLOWLIST` (FR-025). The allowlist is not a model field and cannot be set through any tenant API.
- Save is rejected (nothing stored) if validation fails (spec US2 scenario 5).

---

## VaultBackupRun

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `schedule` | FK `VaultBackupSchedule` | `CASCADE`, indexed | |
| `scheduled_for` | datetime | indexed | The planned time |
| `attempts` | int | default 0 | Bounded to 3 (FR-018) |
| `status` | char | `queued` \| `running` \| `succeeded` \| `failed` | |
| `failure_reason` | text, blank | | Shown in backup history (FR-018); never contains credentials |
| `export_job` | OneToOne `VaultExportJob`, null | `SET_NULL` | The export that produced the archive |
| `archive` | FK `VaultArchive`, null | `SET_NULL` | Set on success |
| `delivered_to_destination` | bool | default `false` | True when pushed to a customer destination |
| `started_at`, `finished_at` | datetime, null | | |

**Constraint**: `UniqueConstraint(fields=["schedule", "scheduled_for"])` prevents a double run for the same slot.

---

## VaultImportJob

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `mode` | char | `clone` \| `migrate` \| `restore_url` | Spec US3–US5 |
| `target_workspace` | FK `db.Workspace`, null | `SET_NULL` | Clone creates the workspace during the job; the FK is set then |
| `source_archive` | FK `VaultArchive`, null | `SET_NULL` | Set when the source is an archive stored on this instance |
| `source_url` | URL (max 1024), blank | restore only; https; validated | Stored for audit with query string stripped (research R-12) |
| `initiated_by` | FK `db.User` | `CASCADE` | Authorization is checked against the target (FR-034) |
| `status` | char | `queued` \| `running` \| `completed` \| `failed` | |
| `failure_reason` | text, blank | | Names the rejecting directive or check (FR-027) |
| `report` | JSON | default `{}` | FR-040: counts per entity type, skipped records with reasons, reduced grants (FR-031), renamed roles (FR-033), invitations issued (FR-032), skipped soft-deleted counts (FR-038) |
| `key_supplied` | bool | default `false` | True when a cross-instance key was supplied for this import; the key itself is never stored (FR-043) |
| `created_at`, `started_at`, `finished_at` | datetime | | |

**Constraint**: rate limit FR-042 is enforced by counting `mode='restore_url'` rows for `target_workspace` with `created_at >= now - 24h` inside a `select_for_update` on the workspace row.

**State machine**: `queued → running → completed | failed`. Failure is all-or-nothing (FR-037): a failed import has no rows written in the target.

---

## VaultAuditEntry

Append-only. No update or delete paths exist in the code.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | UUID | PK | |
| `workspace` | FK `db.Workspace`, null | `SET_NULL` | Null only for operator-level recovery events without a workspace context |
| `actor` | FK `db.User`, null | `SET_NULL` | Null for scheduled system actions (FR-045 requires actor identification for user actions) |
| `action` | char | one of: `export_started`, `export_completed`, `export_failed`, `download_granted`, `download_refused`, `backup_config_changed`, `destination_saved`, `destination_rejected`, `backup_run_failed`, `backup_expired`, `backup_deleted`, `import_started`, `import_completed`, `import_failed`, `recovery_key_used` | FR-045 list plus refusals and expiry |
| `outcome` | char | `success` \| `refused` \| `failed` | |
| `path` | char(512), blank | path template, never a signed URL | FR-012 |
| `details` | JSON | redacted by `audit.py` (research R-12) | No keys named token/secret/signature/key; no URL with a query string |
| `created_at` | datetime | indexed | |

**Constraint**: a `CHECK`-style guard is enforced in code (`audit.write`), with a unit test that feeds credential-shaped values and asserts rejection (SC-009).

---

## Relationships (summary)

```text
Workspace 1─1 VaultDataKey
Workspace 1─1 VaultBackupSchedule ─0..1─▶ VaultBackupDestination
VaultBackupSchedule 1─n VaultBackupRun ─0..1─▶ VaultExportJob ─0..1─▶ VaultArchive
VaultExportJob (manual|scheduled) ─0..1─▶ VaultArchive (1:1)
VaultArchive ─n─▶ VaultDataKey
VaultImportJob ─0..1─▶ VaultArchive (source) ; ─0..1─▶ Workspace (target)
VaultAuditEntry ─▶ Workspace, User (nullable)
```

---

## Validation rules mapped to spec requirements

| Rule | Where enforced | Requirement |
|------|----------------|-------------|
| One manual export in progress per workspace | Partial unique index on `VaultExportJob` | FR-004, SC-005 |
| Scheduled runs don't count against the manual limit | Index condition `trigger='manual'` | Spec Other defaults |
| Archive not downloadable before completion | `VaultArchive` row created only after verification | FR-005 |
| Download link never stored or returned by status | No link field on any model; serializer whitelist | FR-010, FR-011, SC-009 |
| Credentials write-only | `credentials_encrypted` never serialized; `credential_hint` only | FR-016 |
| HTTPS-only, SSRF-validated destinations | `validate_destination_url` on save and per run | FR-017, FR-021, FR-024 |
| Retention removes objects and records it | `VaultArchive.deleted_at` plus `backup_expired` audit entry | FR-019 |
| Restore-from-URL rate limit | Count on `VaultImportJob`, locked on workspace row | FR-042 |
| All-or-nothing import | Single `transaction.atomic()` plus compensation log | FR-037 |
| Import report complete | `VaultImportJob.report` JSON schema | FR-040 |
