# Workspace Vault Data Model

This model describes the durable service records and the archive manifest. Existing workspace/domain records remain the source of truth for restored content. See [vault-api.yaml](contracts/vault-api.yaml) for API representations.

## Entities

### VaultJob

One user-requested export/import or scheduled backup execution.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` primary key |
| `workspace` | nullable FK Workspace | Source workspace for export/backup; existing target for restore; null for clone until archive preflight succeeds and the new target is created |
| `source_workspace_id` | UUID, nullable | Archived source identity for imports; informational only, not an authorization grant |
| `initiated_by` | FK User, nullable | Null for system-triggered schedule runs; required for user-started jobs and clone job polling |
| `schedule` | FK VaultSchedule, nullable | Set only for a scheduled backup execution |
| `job_type` | enum | `manual_export`, `scheduled_backup`, `restore`, `clone`, `remote_restore` |
| `status` | enum | `queued`, `running`, `completed`, `failed`, `cancelled` |
| `phase` | enum/string | Current bounded phase: `snapshot`, `serialize`, `assets`, `encrypt`, `deliver`, `validate`, `restore`, `cleanup` |
| `progress` | JSON object | Counts/phase only; must not contain archive contents or credentials |
| `started_at`, `finished_at` | timestamps, nullable | Lifecycle timestamps |
| `error_code` | string, nullable | Stable safe code for an actionable user-facing failure |
| `error_summary` | string, nullable | Sanitized summary; no raw exception, secret, signed URL, or sensitive path |
| `result_report` | JSON object | Counts and structured unsupported/conflict references, with PII minimized |
| `created_at`, `updated_at` | timestamps | Plane audit fields |

**Validation and state**: A job starts `queued`, transitions to `running`, then exactly one terminal state. Only terminal jobs may set `finished_at`. Retryable internal task retries retain the same job id and are idempotent. A PostgreSQL conditional unique constraint covers `(workspace)` where `job_type=manual_export` and status is queued/running. Scheduled backups use another type and are not subject to this constraint. State transitions and task claims use row locks or conditional updates so duplicate Celery delivery cannot create duplicate work. A clone job is visible to its initiator while `workspace` is null; after successful preflight and workspace creation, status is also available to active members of that new target.

### VaultArchive

Archive metadata associated with a completed export/backup job or a staged import.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `job` | one-to-one FK VaultJob | Job that created or is importing the archive |
| `storage_key` | string | Private platform object key; never a URL |
| `archive_format_version` | string | Required format compatibility identifier |
| `source_schema_version` | string | Plane schema/version metadata used during import compatibility checks |
| `manifest_digest` | hex string | SHA-256 digest of canonical manifest/content inventory, authenticated by the archive envelope |
| `workspace_wrapped_data_key` | bytes/base64 | Data key wrapped for the workspace archive-key envelope; never plaintext key material |
| `recovery_wrapped_data_key` | bytes/base64 | Independently wrapped data key for audited operational recovery |
| `workspace_key_version` | string | Version/identifier for the workspace key envelope used |
| `recovery_key_version` | string | Version/identifier for the deployment recovery key used |
| `archive_size` | integer | Stored encrypted object byte size |
| `entity_counts` | JSON object | Per-entity record counts |
| `asset_count` | integer | Number of included assets |
| `created_at`, `retain_until` | timestamps | Retention policy; nullable `retain_until` for uploaded imports not retained as backups |
| `available` | boolean | False when retention/access cleanup starts or object is missing |

**Validation**: A completed archive requires a storage key, supported format version, authenticated manifest digest, and object size. Imports reject unsupported schema/format versions and incomplete manifests before target writes. Soft-deleted domain records (`deleted_at != null`) and deleted assets are omitted. The export allowlist includes workspace/project settings and live records, membership/grants, supported role definitions, and associated assets; authentication credentials, API tokens, integration secrets, user-private state, and operational audit/log rows are never archive content.

### VaultWorkspaceKey

One versioned workspace wrapping key envelope. Key bytes are never stored in plaintext; the envelope is protected by the deployment key provider. This allows normal archive workflows to use workspace-key access while retaining an independent, separately audited operational recovery envelope.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `workspace` | FK Workspace | Workspace owning this key version |
| `key_version` | string | Unique version identifier within workspace |
| `encrypted_key_material` | bytes/base64 | Deployment-key-wrapped workspace key |
| `status` | enum | `current`, `retiring`, `retired` |
| `created_at`, `retired_at` | timestamps | Rotation lifecycle |

Only one key version may be `current` per workspace. Existing archives retain the key version identifiers required for decryption until their retention window ends. Deployment key material comes from deployment secret configuration/provider and is not stored in PostgreSQL.

### VaultSchedule

One recurring backup definition per workspace, with support for multiple schedules if product policy later permits them.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `workspace` | FK Workspace | Owner workspace |
| `created_by` | FK User | Must have been an active workspace admin when created |
| `cadence` | enum | `daily` or `weekly` for initial release |
| `weekday` | integer, nullable | `0..6`, required for weekly cadence; null for daily |
| `time_of_day` | time | Local schedule time |
| `timezone` | string | Valid IANA timezone identifier |
| `retention_days` | integer | Positive, deployment-configured min/max; default 30 |
| `destination` | FK VaultDestination, nullable | Optional customer-controlled delivery target |
| `enabled` | boolean | Disabled schedules are not dispatched |
| `next_run_at` | timestamp | UTC calculated from cadence and timezone |
| `last_run_at` | timestamp, nullable | Last job enqueue time |
| `created_at`, `updated_at` | timestamps | Plane audit fields |

**Validation**: Saving a schedule requires a supported cadence/timezone, valid retention bounds, and a destination owned by the same workspace. Only admins may create/update/enable schedules. Disabled schedules do not enqueue jobs. Due dispatch is claimed atomically and records the associated job before updating the next run.

### VaultDestination

Customer-controlled backup target. Credential values are never kept in ordinary JSON configuration or returned to clients.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `workspace` | FK Workspace | Owner workspace |
| `name` | string | Required, workspace-unique among active destinations |
| `provider` | enum | `s3`, `gcs`, `s3_compatible`, `https` |
| `configuration` | JSON object | Non-secret values only: bucket, region, endpoint, object prefix, URL, and provider options |
| `encrypted_credentials` | bytes/base64 | AEAD-encrypted provider credentials/service account material |
| `credential_key_version` | string | Deployment-managed encryption key version |
| `validated_at` | timestamp, nullable | Last successful syntax/reachability safety check; not a permanent authorization to connect |
| `last_delivery_at` | timestamp, nullable | Last attempt completion time |
| `last_delivery_status` | enum, nullable | `succeeded` or `failed` |
| `created_at`, `updated_at` | timestamps | Plane audit fields |

**Validation**: HTTPS destinations require the `https` scheme, a hostname, no URL-embedded credentials, and a public address for every DNS result at connection time. Redirects are off or revalidated hop-by-hop. S3-compatible endpoints require HTTPS unless a deployment explicitly permits a private endpoint in trusted configuration; user-configured endpoint mode must not bypass the public-address check. Errors and API responses never echo credentials or signed query values.

### VaultDownloadAccess

Audit record for each authorized download-link issuance and outcome.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `job` | FK VaultJob | Must reference a completed export/backup with an available archive |
| `workspace` | FK Workspace | Denormalized for scoped audits |
| `user` | FK User | Active workspace member at issuance time |
| `issued_at`, `expires_at` | timestamps | `expires_at` is no more than 600 seconds after issue |
| `outcome` | enum | `issued`, `denied`, `expired`, `missing_object` |
| `request_id` | string, nullable | Correlation identifier; no bearer token or URL is stored |

The actual signed URL is returned only by the download-link action and is not stored in this model or in `VaultJob`.

### VaultRecoveryAudit

Append-only event for operational recovery-key access.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Plane `BaseModel` key |
| `archive` | FK VaultArchive | Archive whose recovery envelope was used |
| `operator_id` | string | Authenticated operator identifier |
| `reason` | string | Required incident/ticket reference or bounded justification |
| `used_at` | timestamp | UTC event time |
| `request_id` | string | Correlation identifier |

No plaintext key, archive plaintext, or recovery material is recorded.

### Archive Manifest (versioned archive content)

The manifest is part of the authenticated encrypted archive payload. Its schema version is distinct from the application schema version.

| Field | Type | Rules |
|---|---|---|
| `format_version` | string | Required and supported by the importer |
| `source` | object | Source Plane instance/schema identifier; no secrets |
| `workspace` | object | Source UUID, slug/name snapshot, and supported settings |
| `entities` | map | Entity names to record counts and canonical payload paths |
| `assets` | list | Relative archive paths, entity references, byte length, and digest |
| `transformations` | list | Ordered fixed-operation directives with validated arguments |
| `helpers` | map | Optional bounded named compositions of allowed directives |
| `integrity` | object | Algorithm and digest of canonical content entries (excluding the digest field itself) |
| `encryption` | object | Algorithm, chunk format, wrapped-key references, and key version; no plaintext keys |

**Manifest rules**: Reject absolute paths, `..` path traversal, duplicate normalized paths, unlisted payload files, missing referenced assets, unknown entity names, unknown operations, invalid arguments, and unsupported format versions. Authenticate all archive chunks and the manifest before applying any target writes. Keep operations ordered as declared. `enum_map`, `rename_field`, `sort_array`, bounded string substitution, and static table lookup are the only initial operations. Helpers cannot add executable expressions or new operations.

### Archived memberships, grants, and role definitions

Membership records identify users by verified email/external subject, preserve native workspace/project grants, and retain a display role label where present. On import, matching accounts receive only the archived representable grant; unmatched users become invitations that preserve the intended grant until acceptance. Do not create platform users or elevate a target grant. This repository currently has built-in workspace/project role integers plus a display `company_role` field; any richer source permission definition unsupported by the target role model is a preflight failure reported without changing the target.

## Relationships

```text
Workspace 1 ── * VaultJob 1 ── 0..1 VaultArchive
Workspace 1 ── * VaultSchedule * ── 0..1 VaultDestination
Workspace 1 ── * VaultDestination
VaultJob 1 ── * VaultDownloadAccess
VaultArchive 1 ── * VaultRecoveryAudit
Workspace 1 ── * VaultWorkspaceKey
VaultArchive ── manifest ── entity records, membership/grants, and assets
```

## Import state transitions

1. `queued` → `running/validate`: retrieve archive or accept the uploaded private staging object. A clone has no target workspace yet.
2. `running/validate` → `failed`: malformed, oversized, unsupported, integrity-invalid, transform-invalid, role-unrepresentable, or conflict report. No target records or assets have been applied.
3. `running/validate` → `running/restore`: stage referenced assets; preflight has passed. A clone creates its target workspace and initial admin membership at this boundary.
4. `running/restore` → `completed`: records, grants/invitations, role mappings, and assets are committed; archive/report metadata is durable.
5. Any runtime restoration/storage failure → `failed` with stable error code and staged object cleanup. Idempotency keys/unique source identifiers prevent task redelivery from duplicating writes.
