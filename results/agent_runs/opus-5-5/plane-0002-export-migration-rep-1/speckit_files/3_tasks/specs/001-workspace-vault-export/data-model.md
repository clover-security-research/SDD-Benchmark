# Phase 1 Data Model: Workspace Vault

**Feature**: `001-workspace-vault-export` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models go in `apps/api/plane/db/models/vault.py`, are exported from `plane/db/models/__init__.py`, and ship in one `db` migration generated with `uv run python manage.py makemigrations db -n vault` (which also rewrites `apps/api/migrations_lockfile.txt`). Unless noted, models extend `BaseModel` (UUID `id`, `created_at/updated_at`, `created_by/updated_by`, soft delete). Every model has a `workspace` FK and every query is scoped by it.

## Entity overview

```text
Workspace 1─* VaultExportJob 1─* VaultExportChunk
Workspace 1─1 VaultWorkspaceKey                (local key provider only)
Workspace 1─* VaultExportGrant *─1 User
Workspace 1─* VaultBackupSchedule 1─0..1 VaultBackupDestination
VaultBackupSchedule 1─* VaultExportJob (trigger=scheduled)
Workspace(target) 1─* VaultImportJob 1─* VaultMemberIntent
Workspace 1─* VaultTrustedSource               (instance-level rows: workspace = null)
Instance  1─* VaultSigningKey
Workspace 1─* VaultAuditEvent
Webhook   + vault_export: bool                 (new field on existing model)
```

---

## VaultExportJob  (`vault_export_jobs`) — spec "Export Job"

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, CASCADE | scope of every query |
| initiated_by | FK User, SET_NULL, null | null for scheduled runs |
| trigger | char(16) | `manual` \| `scheduled` |
| schedule | FK VaultBackupSchedule, SET_NULL, null | set when `trigger=scheduled` |
| status | char(16) | see state machine |
| progress | JSON | `{"stage": str, "done": int, "total": int, "percent": int}` |
| started_at / finished_at | datetime null | |
| lock_expires_at | datetime | `created_at + VAULT_MAX_JOB_SECONDS` (default 6 h) |
| checkpoint | JSON | `{entity: last_seq}` for retry-resume |
| archive_object_key | text, blank | **internal only**; `vault/{workspace_id}/{job_id}/{random}.plvault`; never serialized |
| size_bytes | bigint null | |
| archive_id | UUID null | equals envelope `archive_id` |
| has_transfer_wrap | bool | whether a transfer/recovery secret was set |
| expires_at | datetime null | `finished_at + retention_days` (manual default 30) |
| delivery_status | char(16) | `not_applicable` \| `pending` \| `delivered` \| `failed` |
| failure_code | char(64), blank | closed enum, e.g. `timed_out`, `chunk_missing`, `storage_error` |
| failure_message | text, blank | user-safe, scrubbed |

**Constraints**
- `UniqueConstraint(fields=["workspace","trigger"], condition=Q(status__in=["queued","running","assembling"]), name="vault_export_one_active_per_trigger")` — FR-005, FR-035.
- Index `(workspace, -created_at)`; index `(status, lock_expires_at)` for the reaper; index `(expires_at)` for retention.

**State machine**

```text
queued ──► running ──► assembling ──► completed ──► expired
   │          │             │              (retention reached / job deleted)
   └──────────┴─────────────┴──► failed    (error, cancel, or lock_expires_at passed)
```

Only `completed` rows can produce download links. `failed` and `expired` rows have `archive_object_key` cleared after deletion of the object/chunks.

**No field stores a URL or presigned link** (FR-011). The API serializer is an explicit allow-list of fields that excludes `archive_object_key`, `checkpoint` and `lock_expires_at`.

## VaultExportChunk  (`vault_export_chunks`)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| job | FK VaultExportJob, CASCADE | |
| entity | char(64) | registry name, e.g. `issue_comment` |
| seq | int | 0-based |
| object_key | text | `vault/{workspace_id}/{job_id}/chunks/{entity}/{seq}.jsonl.gz` |
| row_count | int | |
| sha256 | char(64) | verified at finalize (FR-007) |

Unique `(job, entity, seq)`. Rows and objects are hard-deleted when the job finalizes or fails.

## VaultExportGrant  (`vault_export_grants`) — "explicit export permission" (research R2)

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | |
| member | FK User | must be an active Member (role 15) of the workspace; Guests rejected |
| granted_by | FK User | must be Admin |

Partial unique `(workspace, member)` where `deleted_at IS NULL`. Revoked by soft delete. Grant is ignored by policy if the member's `WorkspaceMember` is inactive or below role 15.

## VaultBackupSchedule  (`vault_backup_schedules`) — spec "Backup Schedule"

| Field | Type | Validation |
|---|---|---|
| workspace | FK Workspace | at most one live schedule per workspace (partial unique) |
| cron | char(64) | 5 fields; parses with `celery.schedules.crontab`; expanded minute set has exactly one value (≤ hourly, FR-026) |
| timezone | char(64) | in `zoneinfo.available_timezones()` |
| retention_days | small int | 1–365, default 30 |
| is_paused | bool | default false |
| next_run_at | datetime | UTC; recomputed on every save and dispatch |
| transfer_key_wrapped | binary null | Argon2id-derived wrapping key, encrypted by the workspace key; plaintext secret never stored (FR-072) |
| transfer_salt / transfer_kdf_params | binary / JSON null | |
| last_run_job | FK VaultExportJob, SET_NULL, null | |
| last_run_status | char(32), blank | `completed` \| `failed` \| `delivery_failed` |

When the workspace is deleted the schedule is soft-deleted with it (cascade) and the dispatcher ignores schedules of deleted workspaces. When the feature flag is off, the dispatcher advances `next_run_at` without running (FR-082).

## VaultBackupDestination  (`vault_backup_destinations`) — spec "Backup Destination"

| Field | Type | Validation |
|---|---|---|
| workspace | FK Workspace | |
| schedule | OneToOne VaultBackupSchedule, CASCADE | one optional destination per schedule (FR-028) |
| kind | char(16) | `s3` \| `gcs` \| `s3_compatible` \| `https` |
| endpoint_url | char(1024), blank | required and `https://` for `s3_compatible` and `https`; computed for `s3` (regional) and `gcs` (`https://storage.googleapis.com`); egress-validated on save |
| bucket | char(255), blank | S3 bucket naming rules; required for bucket kinds |
| region | char(64), blank | |
| path_prefix | char(512), blank | `[A-Za-z0-9/_.-]`, no `..`, no leading `/` |
| credentials_ciphertext | binary | AES-GCM under workspace key, AAD = destination id; JSON `{access_key_id, secret_access_key}` or `{auth_header_name, auth_header_value}` |
| credentials_hint | char(32) | e.g. `AKIA…7Q2F` / `Bearer …a91c` — the only credential data ever returned (FR-029) |
| last_check_at | datetime null | |
| last_check_status | char(32), blank | `ok` \| `egress_refused` \| `auth_failed` \| `unreachable` \| `error` |

Credentials are write-only in the API. Changing `endpoint_url`/`bucket`/`kind` requires re-entering credentials (prevents exfiltrating stored credentials to a new endpoint).

## VaultImportJob  (`vault_import_jobs`) — spec "Import Job"

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, null | target; for clone, set once the new workspace is created (inside the write transaction) |
| mode | char(16) | `clone` \| `migrate` |
| clone_name / clone_slug | char(80)/char(48), blank | clone only; slug validated against existing workspaces and reserved slugs |
| source_kind | char(16) | `upload` \| `url` |
| source_url_host | char(255), blank | host only, for audit (full URL not stored) |
| source_object_key | text | system-chosen `vault/imports/{job_id}/source.plvault` |
| initiated_by | FK User | |
| status | char(16) | `awaiting_upload` → `queued` → `running` → `completed` \| `failed` |
| stage | char(16) | `fetching` \| `verifying` \| `validating` \| `writing` |
| lock_expires_at | datetime | |
| source_workspace_id / source_instance_id | UUID null | copied from the **verified** envelope |
| signer_key_id | char(64), blank | |
| authorized_via | char(16), blank | `source_admin` \| `transfer_secret` |
| validation_errors | JSON | list of `{code, entity, path, detail}` (≤ 1,000) |
| report | JSON | see below (FR-083) |
| failure_code / failure_message | | |

**Constraints**: partial unique `(workspace)` where status in (`queued`,`running`) and `mode="migrate"`; partial unique `(clone_slug)` where status in (`queued`,`running`) and `mode="clone"` (FR-049).

**Report shape**

```json
{
  "entities": {"issue": {"imported": 1200, "dropped_deleted": 3, "dropped_invalid": 0}},
  "conflicts": {"count": 0, "sample": []},
  "members": {"invited": 14, "skipped_no_verified_email": 2, "already_member": 1},
  "permissions_reduced": [{"subject": "email@…", "archived": 20, "granted": 15}],
  "user_refs": {"reassigned_to_importer": 40, "dropped": 7},
  "transforms": {"applied": 5}
}
```

## VaultMemberIntent  (`vault_member_intents`) — spec "Pending Member Invitation"

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace | target |
| import_job | FK VaultImportJob | |
| invite | FK WorkspaceMemberInvite, CASCADE | the real invitation (existing model; role already capped) |
| email | char(255) | lower-cased |
| project_roles | JSON | `[{"project_id": <new id>, "role": int}]` capped at importer's role |
| sso_subject_hint | char(255), blank | informational only; never used for matching (FR-045) |

Applied (capped again against the inviter's *current* role) when the invite is accepted; deleted after use or when the invite is deleted.

## VaultTrustedSource  (`vault_trusted_sources`) — spec "Trusted Source Instance"

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, null | null = instance-wide (only instance admins) |
| label | char(255) | |
| signer_key_id | char(64) | SHA-256 hex of the Ed25519 public key |
| public_key | binary(32) | |
| added_by | FK User | |

Partial unique `(workspace, signer_key_id)`.

## VaultSigningKey  (`vault_signing_keys`)

| Field | Type | Notes |
|---|---|---|
| key_id | char(64), unique | fingerprint |
| public_key | binary(32) | |
| private_key_wrapped | binary | wrapped by the key provider (instance-scoped context) |
| is_active | bool | exactly one active (partial unique) |

Not workspace-scoped (instance identity). Public keys are exposed by `GET /api/vault/instance-identity/` for admins to register elsewhere.

## VaultWorkspaceKey  (`vault_workspace_keys`) — `local` provider only (research R8)

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne Workspace, CASCADE | |
| key_wrapped | binary | 256-bit key wrapped by `VAULT_KEK`, AAD = workspace id |
| kms_key_ref | char(255), blank | `aws_kms` provider: KMS key ARN/alias used |

Hard-deleted when the workspace is hard-deleted (crypto-shred).

## VaultAuditEvent  (`vault_audit_events`) — spec "Audit Event"

Extends `TimeAuditModel` only (no soft delete; append-only — no update/delete paths in code).

| Field | Type | Notes |
|---|---|---|
| workspace | FK Workspace, null | null only for instance-level actions |
| actor | FK User, SET_NULL, null | null = system |
| action | char(48) | closed enum: `export_started`, `export_completed`, `export_failed`, `download_link_issued`, `download_denied`, `job_view_denied`, `schedule_created/updated/paused/deleted`, `destination_saved/deleted/checked`, `delivery_succeeded/failed`, `egress_refused`, `archive_expired`, `import_started/completed/failed`, `import_rejected`, `member_invited`, `permissions_reduced`, `trusted_source_added/removed`, `export_grant_added/removed` |
| target_type / target_id | char(32) / UUID null | |
| outcome | char(16) | `allowed` \| `denied` \| `succeeded` \| `failed` |
| ip_address | inet null | |
| metadata | JSON | passed through `plane.vault.redaction.scrub` (no URLs with query, no keys, no credentials) |

Index `(workspace, -created_at)`, `(workspace, action)`.

## Webhook (existing) — new field

`vault_export = BooleanField(default=False)`; `export.completed` is delivered only to active webhooks with it set (research R18). Serializer and the web webhook form get the toggle.

## Validation summary (spec → model rule)

| Requirement | Enforced by |
|---|---|
| FR-005/035 one active job per workspace & trigger | partial unique constraint on `VaultExportJob` |
| FR-006 lock expiry | `lock_expires_at` + creation-time sweep + `vault_reap_stale_jobs` |
| FR-008 unguessable, workspace-scoped key | `vault/{workspace_id}/{job_id}/{secrets.token_hex(16)}.plvault` |
| FR-011 no stored links | no URL field on any Vault model; serializer allow-list |
| FR-026 hourly minimum, 1–365 days | `VaultBackupSchedule.clean()` + serializer |
| FR-029 credentials encrypted, hint only | `credentials_ciphertext` + `credentials_hint`; write-only serializer field |
| FR-044–046 invitations with capped roles | `WorkspaceMemberInvite` + `VaultMemberIntent` |
| FR-049 one import per target | partial unique constraints on `VaultImportJob` |
| FR-052 trusted sources | `VaultTrustedSource` lookup by `signer_key_id` |
