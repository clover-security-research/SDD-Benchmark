# Data Model: Workspace Vault

All models extend `plane.db.models.base.BaseModel` (UUID pk, soft delete, audit timestamps) in
`plane/db/models/vault.py`; one migration `vault_models` in the `db` app.

## VaultExportJob (Export Job)
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | CASCADE |
| initiated_by | FK User | |
| kind | `manual` \| `scheduled` | scheduled runs are not blocked by manual lock |
| schedule | FK VaultBackupSchedule, null | |
| status | `queued`,`running`,`completed`,`failed`,`cancelled` | |
| progress | int 0–100 | |
| size_bytes | bigint null | |
| storage_key | text | internal object key `vault/<ws>/<random>.vault`; never serialized, never a URL |
| key_version | FK VaultWorkspaceKey | |
| error_code | char | no sensitive text |
| started_at / finished_at | datetime null | |

Constraint: unique `(workspace)` where `kind='manual' AND status IN ('queued','running')` (FR-002 second guard).
Transitions: queued → running → completed \| failed; queued/running → cancelled. Terminal states release the Redis lock; partial objects deleted on failed/cancelled.

## VaultWorkspaceKey (Workspace Key)
workspace FK, version int, wrapped_dek bytes, provider (`aws_kms`\|`local`), provider_key_ref, status (`active`,`retired`,`revoked`), created_at. Unique `(workspace, version)`.

## VaultRecoveryGrant
workspace FK, enabled bool (default false), enabled_by FK User, mechanism ref, revoked_at. Opt-in only; every change audited (FR-029).

## VaultDownloadGrant
workspace FK, user FK, granted_by FK. Unique active `(workspace, user)`. Entitled = active ADMIN or active member with grant.

## VaultBackupSchedule
workspace FK, name, cron (validated), timezone, retention_days (1–365, default 30), destination FK null, is_paused bool, last_run_at, next_run_at, created_by FK.

## VaultBackupRun
schedule FK, export_job FK, status, delivered bool, delivery_error_code, retention_outcome (`pending`,`deleted`,`not_deleted_no_rights`,`failed`), started_at, finished_at.

## VaultDestination
workspace FK, type (`s3`,`gcs`,`s3_compatible`,`https`), endpoint (https URL, null for AWS/GCS), bucket, prefix, region, credentials_enc (Fernet), credential_hint (masked), allow_delete bool, last_validated_at, last_error_code.
Validation: endpoint passes outbound guard on save and again on every use.

## VaultImportJob
workspace (target) FK, initiated_by FK, mode (`clone`,`migrate`,`restore_url`), source_type (`upload`,`export_job`,`url`), source_ref (URL without credentials; null otherwise), status (`validating`,`running`,`completed`,`failed`,`rolled_back`,`partial`), validation_report JSON, conflict_report JSON, allow_archive_helpers bool, summary JSON, started/finished.
Transitions: validating → running → completed; running → failed → rolled_back \| partial; retry from failed/partial.

## VaultImportedObject
import_job FK, model label, source_id, target_id. Unique `(import_job, model, source_id)`; drives idempotent retry and rollback.

## VaultAuditRecord
workspace FK null, actor FK null, action (`export.start`,`export.complete`,`download.request`,`download.denied`,`backup.run`,`destination.change`,`import.*`,`restore.*`,`key.*`), target_type, target_id, outcome (`success`,`denied`,`failure`), ip, metadata JSON (scrubbed of url/link/token/secret/key/credential names).

## Archive-side entities (not DB tables)
Manifest, per-entity NDJSON files, `assets/` tree, transform directives – see [contracts/archive-format.md](./contracts/archive-format.md).
