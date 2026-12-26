# Phase 1 Data Model: Workspace Vault

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new models live in `apps/api/plane/db/models/vault.py`, extend the repository's `BaseModel` (UUID primary key, `created_at`/`updated_at`, `created_by`/`updated_by`, `deleted_at`) unless noted, and are created by one generated migration in the `db` app. Table names are prefixed `vault_`. "Never serialized" means the field must not appear in any API response, webhook, log line or archive.

## Relationships at a glance

```text
Workspace 1 ── * VaultWorkspaceKey
Workspace 1 ── * VaultExportJob 1 ── 0..1 VaultArchive * ── 1 VaultWorkspaceKey
Workspace 1 ── 0..1 VaultBackupSchedule 1 ── 0..1 VaultBackupDestination
VaultBackupSchedule 1 ── * VaultExportJob (trigger = scheduled)
VaultExportJob 1 ── * VaultDelivery * ── 0..1 VaultBackupDestination
User 1 ── * VaultUpload
VaultImportJob * ── 0..1 Workspace (target)      VaultImportJob * ── 0..1 VaultUpload | VaultArchive (source)
Workspace 1 ── * VaultAuditRecord
```

## VaultWorkspaceKey

Per-workspace archive key, versioned (spec entity: *Workspace Encryption Key / Transfer Secret*).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → Workspace, cascade | |
| `version` | positive integer | Starts at 1, increases by 1 per rotation |
| `wrapped_key` | binary | Workspace key sealed under the key-encryption key, bound to workspace id + version. **Never serialized** |
| `wrap_nonce` | binary(12) | **Never serialized** |
| `status` | `active` \| `retired` | |
| `transfer_issued_at` | datetime, null | Set when this version was handed out as a transfer secret |
| `transfer_issued_by` | FK → User, null, set null | |

Rules: unique `(workspace, version)`; at most one `active` row per workspace (partial unique constraint). Rows are never deleted while any un-purged archive references them. The plaintext key and the transfer secret are never stored.

State: `active` → `retired` (on rotation / transfer-secret issuance).

## VaultExportJob

One export run (spec entity: *Export Job*). Also the single-export claim.

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → Workspace, cascade | Every lookup filters on this (FR-009) |
| `trigger` | `manual` \| `scheduled` | |
| `schedule` | FK → VaultBackupSchedule, null, set null | For scheduled runs |
| `initiated_by` | FK → User, null, set null | Null for scheduled runs |
| `status` | `queued` \| `running` \| `completed` \| `failed` \| `skipped` | `skipped` only for scheduled occurrences that would overlap |
| `failure_code` | short string, blank | Stable code (e.g. `stalled`, `part_mismatch`, `workspace_deleted`, `internal`) |
| `progress` | JSON | Per-entity counts and warnings (e.g. `file_missing` count). No paths or keys |
| `started_at`, `completed_at`, `heartbeat_at` | datetime, null | |

Rules: partial unique constraint on `(workspace, trigger)` where `status in (queued, running)` — the atomic claim (FR-006). Index on `(workspace, -created_at)` and on `(status, heartbeat_at)` for the reaper.

State: `queued` → `running` → `completed` | `failed`. `queued`/`running` → `failed` (`stalled`) by the reaper or by the next start request when the heartbeat is stale. `skipped` is terminal at creation.

## VaultArchive

The stored encrypted archive of a completed export (spec entity: *Archive*).

| Field | Type | Notes |
|---|---|---|
| `export_job` | one-to-one → VaultExportJob, cascade | |
| `workspace` | FK → Workspace, cascade | Denormalised for scoped lookups |
| `key` | FK → VaultWorkspaceKey, protect | Key version that sealed the data key |
| `storage_key` | text | Opaque object key. **Never serialized** |
| `multipart_upload_id` | text, blank | Cleared on completion/abort. **Never serialized** |
| `parts` | JSON list | `{number, size, sha256, etag}` per part, used for finalisation (FR-007). **Never serialized** |
| `format_version` | positive integer | |
| `size_bytes` | big integer, null | Set at finalisation |
| `finalized_at` | datetime, null | Null means "not downloadable, not importable" |
| `expires_at` | datetime | Manual: created + manual retention. Scheduled: created + schedule's retention at creation time |
| `purged_at` | datetime, null | Set by retention; object is gone |

Rules: an archive is *available* only when `finalized_at` is set, `purged_at` is null and `expires_at` is in the future. Download-link issuance and `archive`-type import sources require *available*.

State: assembling → finalized → purged; assembling → aborted (row removed with its parts).

## VaultBackupSchedule

(spec entity: *Backup Schedule*)

| Field | Type | Notes |
|---|---|---|
| `workspace` | one-to-one → Workspace, cascade | One schedule per workspace |
| `frequency` | `hourly` \| `daily` \| `weekly` | |
| `interval` | positive small integer | Every N units; minimum effective interval 1 hour |
| `at_hour`, `at_minute` | small integers, null | Time of day in the workspace timezone (daily/weekly) |
| `day_of_week` | small integer 0–6, null | Weekly only |
| `retention_days` | positive small integer | 1–365, default 30; must not be shorter than the interval |
| `is_enabled` | boolean | Pause/resume |
| `next_run_at`, `last_run_at` | datetime, null | Maintained by the dispatcher |

Validation errors return the allowed bounds. Removing a schedule removes its destination and stops future runs; existing archives live out their own `expires_at`.

## VaultBackupDestination

(spec entity: *Backup Destination*)

| Field | Type | Notes |
|---|---|---|
| `schedule` | one-to-one → VaultBackupSchedule, cascade | One destination per schedule |
| `type` | `s3` \| `https` | |
| `endpoint_url` | URL, blank | `https` type: the receiving URL. `s3` type: optional custom endpoint (S3-compatible services) |
| `region` | short string, blank | `s3` type |
| `bucket`, `prefix` | strings, blank | `s3` type |
| `credentials_sealed` | binary | Access key id + secret, or bearer token; sealed, bound to this row's id. **Never serialized** |
| `credential_hint` | short string | Masked form shown to admins (e.g. `••••ABCD`) |
| `last_validated_at` | datetime, null | Last successful guard + probe |

Validation: address must pass the outbound guard at save time (HTTPS, allowed port, no internal address, not the platform's own storage or services); credentials are write-only — a read returns `credential_hint` and `has_credentials` only; an update that omits credentials keeps the stored ones.

## VaultDelivery

Delivery of one archive to the destination (part of *Backup Destination* delivery history).

| Field | Type | Notes |
|---|---|---|
| `export_job` | FK → VaultExportJob, cascade | |
| `destination` | FK → VaultBackupDestination, null, set null | |
| `destination_label` | string | Type + host + bucket at delivery time, for history after the destination changes |
| `status` | `pending` \| `delivering` \| `delivered` \| `failed` | |
| `attempts` | small integer | Bounded (max 5) |
| `last_error_code` | short string, blank | `blocked_address`, `connect_failed`, `tls_failed`, `timeout`, `http_status`, `archive_unavailable` |
| `last_http_status` | small integer, null | Number only; no response content is stored |
| `delivered_at` | datetime, null | |

## VaultUpload

A staged archive upload awaiting import.

| Field | Type | Notes |
|---|---|---|
| `user` | FK → User, cascade | Only the owner can see or use it |
| `storage_key` | text | Under `vault/staging/`. **Never serialized** |
| `multipart_upload_id` | text. **Never serialized** | |
| `declared_size` | big integer | ≤ `VAULT_MAX_ARCHIVE_BYTES` |
| `size_bytes` | big integer, null | Verified at completion |
| `status` | `initiated` \| `completed` \| `consumed` \| `aborted` \| `expired` | |
| `expires_at` | datetime | 24 hours after creation; the retention task removes the object |

## VaultImportJob

One import run (spec entity: *Import Job*).

| Field | Type | Notes |
|---|---|---|
| `mode` | `clone` \| `migrate` | |
| `initiated_by` | FK → User, set null | |
| `target_workspace` | FK → Workspace, null, set null | Migrate: set at creation. Clone: set when the write commits |
| `planned_workspace_id` | UUID, null | Clone: id reserved for the new workspace (also the asset prefix owner) |
| `requested_name`, `requested_slug` | strings, blank | Clone only |
| `source_type` | `upload` \| `url` \| `archive` | |
| `source_upload` | FK → VaultUpload, null, set null | |
| `source_archive` | FK → VaultArchive, null, set null | |
| `source_url_host` | string, blank | Display only |
| `source_url_sealed` | binary, null | Full URL, sealed; cleared after fetch. **Never serialized** |
| `transfer_secret_sealed` | binary, null | Cleared once the data key is unwrapped or the job ends. **Never serialized** |
| `acknowledged_existing_content` | boolean | Required for migrate into a non-empty workspace |
| `status` | `queued` \| `fetching` \| `verifying` \| `validating` \| `writing` \| `completed` \| `failed` \| `cancelled` | |
| `failure_code` | short string, blank | e.g. `unverifiable`, `unsupported_version`, `structure_limit`, `invalid_manifest`, `invalid_transform`, `invalid_record`, `id_collision`, `name_conflict`, `too_many_invites`, `not_authorized`, `blocked_address`, `too_large`, `internal` |
| `source_format_version`, `source_workspace_ref` | integer / string, null | From the verified header; descriptive |
| `asset_prefix` | text | Per-job storage prefix under the target workspace. **Never serialized** |
| `report` | JSON | Per-entity `imported` / `skipped` / `rejected` counts, capped lists of reasons, invitations created, authorship summary (FR-039) |
| `started_at`, `completed_at` | datetime, null | |

Visibility: the initiator (always) and admins of `target_workspace`.

State: `queued` → `fetching` → `verifying` → `validating` → `writing` → `completed`. Any pre-`writing` state → `cancelled` (user action, or authorization lost). Any state → `failed`. A failed or cancelled job has written nothing: the database transaction rolled back and files under `asset_prefix` were removed.

## VaultAuditRecord

(spec entity: *Audit Record*) Append-only; extends `TimeAuditModel` semantics only (no soft delete, no update path).

| Field | Type | Notes |
|---|---|---|
| `workspace` | FK → Workspace, null, set null | Null for user-scoped actions before a clone exists |
| `actor` | FK → User, null, set null | Null for system actions (scheduler, retention) |
| `action` | enum | `export.started`, `export.status_viewed`, `export.link_issued`, `export.completed`, `export.failed`, `schedule.changed`, `destination.changed`, `delivery.succeeded`, `delivery.failed`, `transfer_secret.issued`, `upload.completed`, `import.started`, `import.cancelled`, `import.completed`, `import.failed`, `archive.purged` |
| `export_job` / `import_job` | UUID, null | Plain ids so records outlive jobs |
| `ip_address` | generic IP, null | |
| `user_agent` | string, truncated | |
| `metadata` | JSON | Allow-listed keys only (e.g. `trigger`, `mode`, `size_bytes`, `failure_code`, `key_version`, `destination_type`) |
| `occurrences`, `last_seen_at` | integer / datetime | For coalesced `export.status_viewed` records |

Index on `(workspace, -created_at)`. Must never contain links, signatures, storage keys, credentials or secrets (FR-012).

## Changes to existing models

| Model | Change | Why |
|---|---|---|
| `Webhook` | + `vault` boolean, default `False` | Opt-in for Vault audit events (FR-013) |
| `InstanceConfiguration` (data, not schema) | + key `ENABLE_WORKSPACE_VAULT`, default `"0"` | Feature switch (FR-044) |

`ExporterHistory`, `Importer`, `FileAsset`, `WorkspaceMemberInvite` and the content models are used as they are; no schema change.

## Archive-side entities (not database tables)

Defined in [contracts/archive-format.md](./contracts/archive-format.md) and [contracts/transform-dsl.md](./contracts/transform-dsl.md):

- **Manifest** — format version, source workspace reference, entity list with counts and digests, asset listing, transform directives, helper definitions.
- **Entity record** — one JSON object per line in an entity file; fields are the registry's allow-list for that entity.
- **Archived member** — `ref`, `email`, `display_name`, `role`, optional `external_identity`.
- **Archived role** — reserved; always empty in format version 1.
- **Transform directive / helper** — declarative instructions from the fixed operation set.

## Validation rules traced to requirements

| Rule | Where enforced | Requirement |
|---|---|---|
| Only role 20, active members may call any workspace Vault endpoint | View decorator, per request | FR-001, FR-008 |
| Job and archive lookups filter by URL workspace | Querysets in views | FR-009 |
| One in-flight export per `(workspace, trigger)` | Partial unique constraint | FR-006, FR-015 |
| Archive available only when finalized, unexpired, unpurged | Model property used by link issuance and import | FR-007, FR-016 |
| Interval ≥ 1 hour; 1 ≤ retention ≤ 365 days; retention ≥ interval | Schedule serializer | FR-014 |
| Destination address passes the outbound guard | Destination serializer (save) and delivery (use) | FR-020–FR-023 |
| Credentials write-only and masked | Destination serializer | FR-018 |
| Imported record: known entity and fields, product validation, sanitised rich text, target workspace forced, not marked deleted | Import serializers and preflight | FR-031, FR-032 |
| Invited role ≤ importer's role and one of 5/15/20 | Preflight | FR-034 |
| Migrate ids unused instance-wide or identical in target | Preflight | FR-037 |
| Transform targets in per-entity allow-list | Transform validator | FR-029 |
