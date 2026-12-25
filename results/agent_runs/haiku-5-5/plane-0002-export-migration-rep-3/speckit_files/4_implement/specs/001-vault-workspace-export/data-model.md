# Data Model: Vault — Workspace Export, Backup & Migration

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models live in `apps/api/plane/db/models/vault.py`, extend the project's `BaseModel` (UUID primary key, `created_at`, `updated_at`), and are written by the services in `apps/api/plane/utils/vault/`. Table names use the `vault_` prefix. Every workspace-scoped row has a foreign key to `db.Workspace`.

## Entities

### VaultWorkspaceKey
One per workspace. Holds the workspace key-encryption key (KEK).

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, unique | |
| wrapped_kek | text | KEK encrypted with `VAULT_MASTER_KEY` (AES-GCM, versioned format). Never returned by any API. |
| key_version | int | Increments on rotation (rotation itself is out of scope for v1). |

### VaultExportJob
One export request: manual, or created by a scheduled run.

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| requested_by | FK User, nullable | Null for scheduled jobs. |
| kind | enum `manual` \| `scheduled` | Drives the concurrency rule (R-03). |
| status | enum `running` \| `completed` \| `failed` \| `cancelled` | |
| started_at / finished_at | datetime | |
| lease_expires_at | datetime | Start plus 6 hours while running. |
| archive | FK VaultArchive, nullable | Set on completion. |
| failure_reason | text | Plain text. Never contains keys, links or credentials. |
| backup_run | FK VaultBackupRun, nullable | Set for scheduled jobs. |
| workspace_key_handed_over_at | datetime, nullable | Set when the workspace key is handed over once (R-14, `contracts/vault-api.md`). Later handover calls return 410. Added by T009. |

Constraints: partial unique index on `(workspace)` where `kind = 'manual' AND status = 'running'`.

State transitions:
```
running ──► completed
running ──► failed        (chunk write error, lease expired, sweeper)
running ──► cancelled     (workspace deleted or archived, edge case)
```
Terminal states do not change.

### VaultArchive
The encrypted bundle. Relates to exactly one export job or backup run.

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | Source workspace. |
| schema_version | string | Archive format version (`contracts/archive-format.md`). |
| content_hash | string | SHA-256 over entity data files, manifest processing and helper sections (FR-012). |
| entity_counts | JSON | Per entity type. |
| storage_key | string | Object key in the Vault-managed bucket. Not a URL. |
| size_bytes | bigint | |
| wrapped_dek_workspace | bytes | DEK wrapped by the workspace KEK. |
| wrapped_dek_recovery | bytes | DEK wrapped by the recovery key. |
| retention_until | datetime, nullable | Set for scheduled backups (retention days from the schedule). |
| deleted_at | datetime, nullable | Set when retention removes the object. Inherited from `BaseModel` (soft-delete), not redeclared. |
| delivered_destination | FK VaultDestination, nullable | The destination that a scheduled backup delivered this archive to. Set on successful delivery. Added by T052 (migration 0127). |
| delivered_object_key | string, nullable | The object key of that delivered copy. Retention removes it before marking the archive deleted (FR-022). |

### VaultBackupSchedule
A workspace's recurring backup configuration. One per workspace in v1.

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, unique | |
| cron_expression | string | Five fields. Validated on save (R-04). |
| retention_days | int | 1 to 365, default 30 (FR-015). |
| destination | FK VaultDestination, nullable | Null means Vault-managed storage only. |
| is_active | bool | |
| periodic_task | FK django_celery_beat PeriodicTask, nullable | One-to-one link maintained in the same transaction. |
| last_run | FK VaultBackupRun, nullable | Denormalized for the status view. |

### VaultBackupRun
One scheduled execution.

| Field | Type | Notes |
|---|---|---|
| schedule | FK VaultBackupSchedule | |
| export_job | FK VaultExportJob | The export that produced the archive. |
| status | enum `running` \| `delivering` \| `succeeded` \| `failed` \| `skipped` | `skipped` when a previous run is still active (FR-021). |
| attempts | int | Delivery attempts (max 3, FR-020). |
| next_attempt_at | datetime, nullable | |
| started_at / finished_at | datetime | |
| size_bytes | bigint, nullable | |
| failure_reason | text | No credentials, no endpoint secrets. |

Transitions: `running → delivering → succeeded`; `delivering → (retry) → delivering`; `delivering → failed` after the third attempt. `running → skipped` is terminal and written at the moment the overlap is detected.

### VaultDestination
A customer-owned storage target. The credential is write-only.

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| type | enum `s3_compatible` \| `gcs` \| `https` | |
| endpoint | URL | Validated by the egress guard on save and on each run (FR-019, FR-027). |
| bucket | string, nullable | S3-compatible and GCS only. |
| credential_encrypted | text | Encrypted with `VAULT_MASTER_KEY`. Never returned. |
| verified_at | datetime, nullable | Set after the write-access check on save (FR-017). |
| last_error_code | string, nullable | Stable code, for example `egress_blocked` or `write_denied`. |

### VaultImportJob
One import: clone, migrate, or restore-from-URL.

| Field | Type | Notes |
|---|---|---|
| target_workspace | FK Workspace | The workspace the import is run from (the URL workspace for clone), or the existing target for migrate. Import activity is recorded here. |
| requested_by | FK User | Must be admin of the target for migrate (FR-026). |
| mode | enum `clone` \| `migrate` | |
| source_kind | enum `upload` \| `url` | |
| source_url | URL, nullable | `url` source only. Validated by the egress guard. |
| archive_storage_key | string | Staging location of the uploaded or fetched archive. |
| status | enum `validating` \| `staging` \| `promoting` \| `completed` \| `failed` | |
| failure_reason | text | Plain text. |
| member_summary | JSON | Counts by outcome: `added`, `invited`, `skipped`, `capped`. |
| conflict_summary | JSON | Count of conflicting identifiers (migrate). |
| result_workspace | FK Workspace, nullable | The workspace a clone created. Set in the promote transaction, so it stays null until the job completes. Added by the US3 import (migration 0128). |

Transitions: `validating → staging → promoting → completed`; any state → `failed`. Rows in `failed` have no visible content (FR-028).

### VaultMemberReference
An archived member record, scoped to one import job.

| Field | Type | Notes |
|---|---|---|
| import_job | FK VaultImportJob | |
| identifier_type | enum `email` \| `sso_subject` | |
| identifier | string | Email or SSO subject. |
| archived_roles | JSON | Role names as archived. |
| applied_role | string, nullable | Role after the cap (Assumptions). |
| outcome | enum `added` \| `invited` \| `skipped` | |

### VaultActivityLog
Workspace activity record (R-08). Written only by `utils/vault/activity.py`.

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| actor | FK User, nullable | Null for system actions (scheduler, sweeper). |
| action | enum `export_started` \| `export_completed` \| `export_failed` \| `download_attempt` \| `schedule_changed` \| `destination_changed` \| `backup_run` \| `import_started` \| `import_completed` \| `import_failed` \| `recovery_key_used` \| `restore_from_url` | |
| outcome | enum `success` \| `refused` \| `failed` | |
| job_reference | UUID, nullable | Export or import job ID. |
| detail | JSON | Allowed keys only: reason code, counts, size. No links, keys, credentials, or archive content. |
| created_at | datetime | |

## Relationships

```
Workspace 1─1 VaultWorkspaceKey
Workspace 1─* VaultExportJob ─0..1─ VaultArchive
VaultBackupSchedule 1─* VaultBackupRun ─1─ VaultExportJob(kind=scheduled) ─1─ VaultArchive
VaultBackupSchedule *─0..1 VaultDestination
Workspace 1─* VaultDestination
VaultImportJob 1─* VaultMemberReference
Workspace 1─* VaultActivityLog
```

## Validation rules (from the spec)

- Cron: five fields; minute 0–59, hour 0–23, day-of-month 1–31, month 1–12, day-of-week 0–6. Rejected on save with a reason.
- `retention_days`: integer, 1 ≤ n ≤ 365.
- `endpoint`: `https` only; must pass the egress guard (FR-027). Stored value is the URL as entered, the validated IP list is not stored.
- `credential_encrypted`: write-only in every serializer; excluded from `to_representation`.
- Manual-export concurrency: the partial unique index is the authority; the `IntegrityError` maps to HTTP 409.
- Import `migrate` mode: refused before any write when any identifier in the archive already exists in the target (FR-025).
- Member cap: an archived role above the importer's own role on the target is reduced to the importer's role and marked `capped` in `member_summary` (spec Assumptions).

## Soft-delete rule for exports

Every export query filters `deleted_at IS NULL` on every soft-deletable entity, including comments and attachments (FR-002). A live record that references a deleted record has that reference cleared in the export, not the deleted record exported (spec edge case).
