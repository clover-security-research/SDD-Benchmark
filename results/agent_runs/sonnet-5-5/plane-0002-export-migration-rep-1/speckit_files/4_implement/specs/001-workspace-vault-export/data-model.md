# Data Model: Workspace Vault

All models subclass the project `BaseModel` (UUID pk, audit fields, soft delete) unless noted, live in `apps/api/plane/db/models/vault.py`, and are exported from `plane/db/models/__init__.py`. Table prefix: `vault_`.

## VaultWorkspaceKey
Public key material only. The platform holds no private key.
| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | CASCADE |
| label | char | e.g. "primary", "escrow-recovery" |
| role | enum `primary` / `recovery` | at most one active `primary` per workspace (partial unique) |
| public_key | binary(32) | X25519 |
| fingerprint | char(64) | SHA-256 of the public key, shown to admins |
| is_active | bool | retired keys stay so old archives remain identifiable |
| created_by | FK User | |

Rule: export is refused when no active `primary` key exists. Adding or removing a `recovery` key writes an audit record.

## VaultExportJob
| Field | Type | Notes |
|---|---|---|
| workspace | FK | CASCADE |
| requested_by | FK User, null | null for scheduled |
| kind | enum `manual` / `scheduled` | |
| schedule | FK VaultBackupSchedule, null | |
| status | enum `queued` / `running` / `completed` / `failed` | |
| progress | smallint 0–100 | |
| started_at / finished_at | datetime null | |
| lease_expires_at | datetime null | heartbeat; expiry means recoverable |
| size_bytes | bigint null | |
| failure_reason | char(200) | redacted, no secrets |
| report | JSON | missing-asset policy results |

**Constraint**: unique(workspace) where kind='manual' and status in (queued, running). This is the atomic FR-002 claim.
**Transitions**: queued → running → completed | failed. A `running` job with `lease_expires_at < now` → failed (maintenance task).
**API exposure**: id, kind, status, progress, timestamps, size, failure_reason. Never the archive.

## VaultArchive
| Field | Type | Notes |
|---|---|---|
| job | OneToOne VaultExportJob | |
| workspace | FK | |
| storage_key | char | random, **never serialized, logged or audited** |
| schema_version | int | |
| parts | int | |
| content_digest | char(64) | |
| signature | binary | Ed25519 |
| signer_fingerprint | char(64) | |
| recipient_fingerprints | JSON list | keys the DEK is sealed to |
| published_at | datetime null | null until all parts verified (FR-011) |
| expires_at | datetime | from retention |
| destination_status | enum `none` / `delivered` / `failed` | |

## VaultDestination
| Field | Type | Notes |
|---|---|---|
| workspace | FK | |
| type | enum `s3` / `gcs` / `s3_compatible` / `https` | |
| endpoint | char | https only (validated) |
| bucket / prefix | char | |
| credentials_encrypted | text | Fernet, write-only, masked on read |
| validation_status | enum `unverified` / `valid` / `rejected` | |
| validation_error | char | redacted |

Constraint: at most one destination per schedule (1:1 from the schedule). Validation: FR-014/015 at save and at each use.

## VaultBackupSchedule
workspace FK · `cron` char (validated, minimum interval 1 h) · `timezone` · `retention_days` int (default 30, 1–3650) · `is_paused` bool · `destination` OneToOne VaultDestination null · `last_run_at` · `next_run_at` · `last_status` / `last_failure_reason`.

## VaultImportJob
| Field | Type | Notes |
|---|---|---|
| requested_by | FK User | |
| mode | enum `migrate` / `clone` | |
| target_workspace | FK null | null until clone creates it |
| clone_slug / clone_name | char | |
| source_type | enum `upload` / `url` / `platform_archive` | |
| source_ref | char | URL with credentials/query stripped, or upload asset id |
| status | enum `queued` / `validating` / `running` / `completed` / `failed` / `incomplete` | |
| report | JSON | restored counts, skipped, dropped permissions, missing assets |
| id_map_ref | internal | source→new ids, kept only for rollback and report |
| failure_reason | char | |

**Transitions**: queued → validating (authz, integrity, authenticity, limits, directives) → running → completed | failed | incomplete. All checks in `validating` precede any write.

## VaultAuditRecord (append-only; no update/delete in the API)
`workspace_id` (UUID, no FK so records outlive the workspace) · `actor` FK User null (SET_NULL) · `action` enum (`export.start`, `export.download`, `export.denied`, `backup.run`, `destination.*`, `schedule.*`, `import.*`, `integrity.reject`, `key.*`) · `job_id` UUID null · `outcome` (`success` / `denied` / `failure`) · `metadata` JSON (filtered by `write_audit`) · `created_at`.
Validation: metadata keys and values are scanned for URL/query/credential/storage-key patterns, which are dropped and flagged.

## Transient (in-archive, not DB)
Manifest, Directive, Helper, Member/Role record. See `contracts/archive-format.md`.

## Relationships
Workspace 1—* VaultWorkspaceKey, ExportJob, Archive, Destination, BackupSchedule, ImportJob. Schedule 1—0..1 Destination. ExportJob 1—0..1 Archive.
