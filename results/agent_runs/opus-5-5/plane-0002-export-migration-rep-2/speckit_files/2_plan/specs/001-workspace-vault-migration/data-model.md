# Phase 1 Data Model: Workspace Vault

**Feature**: `001-workspace-vault-migration` | **Research**: [research.md](./research.md)

All models live in the new Django app `plane.vault` (`apps/api/plane/vault/models/`) unless noted. They extend
`plane.db.models.BaseModel` (UUID pk, `created_at/updated_at`, `created_by/updated_by`, soft delete), following the
repo convention. `db_table` names use the `vault_` prefix. Migrations are generated with
`uv run python manage.py makemigrations vault -n <name>` (and `db` for the one `Webhook` change), which updates
`apps/api/migrations_lockfile.txt`.

Conventions used below: **W** = write-only (accepted on input, never serialized), **I** = internal (never in any API
response, log or webhook).

---

## 1. VaultWorkspaceSettings

Per-workspace switches. One row per workspace (created on first access).

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne → `db.Workspace` (CASCADE) | unique |
| is_enabled | bool, default False | workspace-level flag (FR-001); effective only when instance `ENABLE_VAULT=1` |
| escrow_enabled | bool, default False | recovery escrow opt-in (FR-096); changes audited |
| escrow_enabled_by / escrow_enabled_at | FK User (SET_NULL) / datetime | |

## 2. VaultWorkspaceKey (I)

Per-workspace key-encryption key (KEK). See research R9.

| Field | Type | Notes |
|---|---|---|
| workspace | FK → Workspace (CASCADE) | |
| version | int | increments on rotation; unique (workspace, version) |
| provider | char: `instance` (v1) | room for future CMK/KMS (`kms_aws`, …) |
| wrapped_key | binary | KEK wrapped with `VAULT_KEY_PROTECTION_KEY` (AES-GCM, AAD = workspace_id ‖ version) |
| is_active | bool | exactly one active per workspace (partial unique constraint) |
| retired_at | datetime null | old versions kept to decrypt existing archives until they expire |

Workspace deletion cascades and so crypto-shreds its archives.

## 3. VaultSigningKey (I) — instance-level

| Field | Type | Notes |
|---|---|---|
| key_id | char(32), unique | hex of first 16 bytes of SHA-256(public key) |
| public_key | binary (32 B, Ed25519) | exportable for trust exchange |
| wrapped_private_key | binary | wrapped with `VAULT_KEY_PROTECTION_KEY` |
| is_active | bool | one active key; partial unique constraint |

## 4. VaultTrustedKey — instance-level

Public keys this instance accepts for archive signatures (FR-051). The instance's own active/retired signing keys are
trusted implicitly.

| Field | Type | Notes |
|---|---|---|
| key_id | char(32), unique | must equal fingerprint of `public_key` (validated) |
| public_key | binary (32 B) | |
| label | char(255) | e.g. "Self-managed prod (Atlas)" |
| added_by | FK User (SET_NULL) | instance admin |
| revoked_at | datetime null | revoked keys are not trusted |

Only instance admins (god mode, `InstanceAdmin`) can create/revoke. Changes audited (workspace = null).

## 5. VaultExportJob

| Field | Type | Notes |
|---|---|---|
| workspace | FK → Workspace (CASCADE) | |
| kind | char: `manual` \| `scheduled` | |
| schedule | FK → VaultBackupSchedule (SET_NULL) null | for scheduled runs |
| requested_by | FK User (SET_NULL) null | null for scheduled |
| status | char (see states) | |
| progress | JSON `{phase, entities_done, entities_total, bytes_written}` | counts only |
| started_at / completed_at / last_heartbeat_at | datetime | heartbeat drives stale-job reaping (R6) |
| size_bytes | bigint null | |
| checksum_sha256 | char(64) null | SHA-256 of the whole `.plvault` file (corruption check, not authenticity) |
| schema_version | int | archive schema version written |
| is_portable | bool | DEK additionally wrapped by passphrase (FR-097) |
| escrowed | bool | DEK wrapped under escrow key (FR-096) |
| workspace_key_version | int | which KEK wrapped the DEK |
| signing_key_id | char(32) | |
| storage_key (I) | text | `vault/{workspace_id}/{uuid4().hex}.plvault` — unguessable, under the workspace prefix (FR-016) |
| delivery_status | char: `none` \| `pending` \| `delivered` \| `failed` | backups only |
| delivery_error | text | sanitized message (no URLs with query strings, no credentials) |
| expires_at | datetime null | retention (scheduled) / 30 days default (manual) |
| error_code / error_message | char / text | sanitized |

**Never stored**: presigned URLs, passphrases, DEKs in plaintext, destination credentials.

**Constraints**:
- Partial unique: `(workspace)` where `kind='manual' AND status IN ('queued','running') AND deleted_at IS NULL`
  (FR-020 DB backstop).
- Index `(workspace, -created_at)`; index `(status, last_heartbeat_at)` for the reaper; index `(expires_at)`.

**State transitions**:

```text
queued ──▶ running ──▶ completed ──▶ expired (retention/prune; storage object deleted)
   │          │
   └──────────┴──▶ failed   (error, crash reaped after 6 h without heartbeat, or Vault disabled mid-run;
                             partial chunks deleted, in-flight marker released)
```

`delivery_status` (scheduled with destination): `pending → delivered | failed` after `completed`.

## 6. VaultBackupSchedule

| Field | Type | Notes |
|---|---|---|
| workspace | OneToOne → Workspace (CASCADE) | one schedule per workspace (v1) |
| is_enabled | bool | |
| frequency | char: `daily` \| `weekly` \| `monthly` | |
| time_of_day | time | local time in `timezone` |
| weekday | smallint 0–6 null | required when weekly |
| day_of_month | smallint 1–28 null | required when monthly (≤28 avoids short months) |
| timezone | char(64) | IANA name, validated with `zoneinfo` |
| retention_days | int, default 30 | 1–3650 (FR-025) |
| destination | OneToOne → VaultBackupDestination (SET_NULL) null | |
| last_run_at / next_run_at | datetime | `next_run_at` indexed; dispatcher uses `select_for_update(skip_locked=True)` |
| last_run_status | char | mirrors last job status / delivery status |

Validation: frequency-specific fields required/forbidden; `next_run_at` recomputed on every save.

## 7. VaultBackupDestination

| Field | Type | Notes |
|---|---|---|
| workspace | FK → Workspace (CASCADE) | |
| type | char: `s3` \| `gcs` \| `s3_compatible` \| `https` | |
| endpoint_url | char(1024) null | required for `s3_compatible`; must be `https` (FR-033) unless host is in `VAULT_EGRESS_ALLOWED_HOSTS` |
| region | char(64) null | s3/s3_compatible |
| bucket | char(255) null | s3/gcs/s3_compatible; validated against S3 bucket naming rules |
| path_prefix | char(512) | no `..`, no leading `/` |
| url | char(2048) null | `https` type only; `https` scheme, no userinfo, no fragment |
| credentials_ciphertext (W/I) | binary | AES-GCM under workspace KEK, AAD = destination id (FR-027) |
| credentials_hint | char(32) | masked hint, e.g. `AKIA…7Q2X` |
| last_validated_at | datetime null | |
| last_validation_result | char: `ok` \| `blocked_address` \| `unreachable` \| `auth_failed` \| `invalid` | |

Validation rules:
- On save **and** on every use: `plane.vault.egress.validate_destination` (FR-034). Blocked → 400 `VAULT_EGRESS_BLOCKED`.
- Changing `type`, `endpoint_url`, `bucket`, `url` or `region` without sending new credentials clears the stored
  credentials (research R13).
- Credentials shape per type: s3/s3_compatible/gcs `{access_key_id, secret_access_key}`; https
  `{auth_header_name?, auth_header_value}` (header name allow-list: `Authorization`, `X-Api-Key`).

## 8. VaultImportJob

| Field | Type | Notes |
|---|---|---|
| mode | char: `clone` \| `migrate` | |
| target_workspace | FK → Workspace (CASCADE) null | set for migrate; set to the new workspace once clone creates it |
| new_workspace_name / new_workspace_slug | char null | clone only; validated like the workspace create endpoint |
| requested_by | FK User (SET_NULL) | |
| source_type | char: `upload` \| `url` \| `export_job` | |
| source_url (I) | char(2048) null | restore-from-URL; https only; query string **not** returned by API |
| source_export_job | FK → VaultExportJob (SET_NULL) null | caller must be admin of its workspace (research R3) |
| upload_storage_key (I) | text null | `vault-imports/{uuid4}.plvault` |
| status | char (see states) | |
| phase | char | `received`, `verifying`, `decrypting`, `extracting`, `validating`, `writing`, `assets` |
| signature_status | char: `pending` \| `trusted` \| `untrusted_key` \| `invalid` \| `unsigned` | |
| signing_key_id | char(32) null | |
| untrusted_confirmed_by / untrusted_confirmed_at | FK User / datetime null | FR-052 |
| source_instance_id / source_workspace_id / source_workspace_slug | char/uuid/char null | from verified header/manifest, for audit (FR-077) |
| schema_version | int null | |
| report | JSON | counts per entity: created/updated/skipped_deleted; invitations created; collisions (ids + entity type only) |
| written_asset_keys (I) | JSON list | for compensating cleanup (FR-076) |
| error_code / error_message | char / text | sanitized |

**Constraints**: partial unique `(target_workspace)` where `status IN ('queued','running')` (FR-022), plus Redis marker.
Clone jobs have no target until created, so they lock on the new slug (unique slug already prevents duplicates).

**State transitions**:

```text
queued ──▶ running(verifying) ──┬─▶ running(decrypting → extracting → validating → writing → assets) ──▶ completed
                                │
                                └─▶ awaiting_untrusted_confirmation ──(admin confirm)──▶ running(decrypting …)
                                                                     └─(cancel / 24 h timeout)──▶ cancelled
any running phase ──▶ failed (all DB writes rolled back; written assets deleted)
```

Passphrase for portable archives is collected on start / confirm and handed to the worker through an encrypted,
single-read Redis entry (TTL 15 min); it is never a model field.

## 9. VaultPendingGrant

Project-level access that applies when an archived member accepts their invitation (research R19).

| Field | Type | Notes |
|---|---|---|
| import_job | FK → VaultImportJob (CASCADE) | |
| invite | FK → `db.WorkspaceMemberInvite` (CASCADE) | |
| project | FK → `db.Project` (CASCADE) | must belong to the invite's workspace (validated) |
| role | smallint in {5, 15, 20} | ≤ importer's role on that project at import time (FR-087/FR-089) |
| applied_at | datetime null | |

Consumed by the workspace invite accept/join paths in `plane/app/views/workspace/invite.py` (small hook).

## 10. VaultAuditEvent (append-only)

| Field | Type | Notes |
|---|---|---|
| workspace | FK → Workspace (SET_NULL) null | null for instance-level events (trusted keys) |
| actor | FK User (SET_NULL) null | null = system (scheduler) |
| action | char enum | `export.started`, `export.completed`, `export.failed`, `export.downloaded`, `export.download_denied`, `backup.run`, `backup.delivered`, `backup.delivery_failed`, `backup.pruned`, `backup.settings_changed`, `destination.changed`, `import.started`, `import.untrusted_confirmed`, `import.completed`, `import.failed`, `escrow.enabled`, `escrow.disabled`, `escrow.used`, `trusted_key.added`, `trusted_key.revoked`, `vault.enabled`, `vault.disabled` |
| target_type / target_id | char / uuid | job, schedule, destination, key |
| outcome | char: `success` \| `denied` \| `failed` | |
| metadata | JSON | **allow-listed keys per action** (e.g. `size_bytes`, `checksum_sha256`, `mode`, `signature_status`, `source_workspace_id`, `ip`); unknown keys rejected at write time |
| ip_address / user_agent | char | from request when present |

No update or delete endpoints; model `save()` refuses updates of existing rows; excluded from soft-delete cascades.

## 11. Change to existing model: `db.Webhook`

| Field | Type | Notes |
|---|---|---|
| vault_export | bool, default False | subscribe to `export.completed` (FR-015). Migration in the `db` app. |

## 12. Archive (file format, not a DB table)

```text
<name>.plvault  (uncompressed tar, exactly 3 members, this order)
├── vault-header.json      format_version, schema_version, created_at, source{instance_id, workspace_id, slug},
│                          cipher{alg:"AES-256-GCM-STREAM", segment_size:1048576, nonce_prefix},
│                          key_wraps[{type:"workspace", key_version, wrapped_dek},
│                                    {type:"passphrase", kdf:"scrypt", n,r,p, salt, wrapped_dek}?,
│                                    {type:"escrow", wrapped_dek}?],
│                          payload_sha256, payload_size, signing_key_id
├── payload.bin            AEAD segments of the inner tar.gz (below)
└── vault-signature.json   {alg:"Ed25519", key_id, signature: sig(SHA256(canonical header) ‖ payload_sha256)}

inner tar.gz (after decryption)
├── manifest.json          schema_version, exported_at, source, entities[{name, files[], count}],
│                          files{<path>: sha256}, processing[ directives ], helpers{ name: [ops] }
├── entities/<entity>/<n>.jsonl   one JSON object per line; ≤ 2,000 lines per file
└── assets/<asset_uuid>           raw bytes; metadata (name, type, size, entity binding) lives in entities/file_asset
```

Validation rules on import: see research R10/R11 (signature first, strict member grammar, size/count/ratio limits,
`schema_version ≤ VAULT_SCHEMA_VERSION`, every file hash in `manifest.files` checked, no file outside `manifest.files`).

## 13. Transform directives (archive content, validated, not stored)

| op | Parameters | Rules |
|---|---|---|
| `rename_field` | entity, from, to | identifiers `^[a-z_][a-z0-9_]{0,63}$`; target field must be in the entity's import schema |
| `remap_enum` | entity, field, mapping{str→str}, default? | ≤ 256 entries; output must be a valid choice for the field |
| `set_order` | entity, field, multiplier (number), offset (number) | finite; result ≤ 1e12 in magnitude |
| `template` | entity, field, format, args[field] | format grammar: literal text, `{{`, `}}`, `{N}` only; args scalar fields of the same record |
| `lookup` | entity, field, path | record-local dict path, depth ≤ 3, deny-listed segments (secrets/tokens/keys/credentials) |
| `call_helper` | entity, field, helper, args[] | built-ins `slugify`, `now`, `uuid`; custom helpers: ≤ 20, depth ≤ 3, acyclic, output ≤ 10 KB |

Directives apply in array order; any validation error rejects the whole import before writing (FR-061).

## 14. Entity registry (code, `plane/vault/entities.py`)

Each registered entity declares: `name`, `model`, `fields` (explicit list; secrets never listed), `parent_chain`
(relations that must be live, research R8), `workspace_path` (how the row reaches the workspace), `id_refs` (FK fields
and rich-text UUID references to remap on clone), `user_refs` (for R19 handling), and `import_order`. Scope per
research R20.

## Relationships (overview)

```text
Workspace 1─1 VaultWorkspaceSettings
Workspace 1─* VaultWorkspaceKey
Workspace 1─* VaultExportJob *─1 VaultBackupSchedule 1─1 VaultBackupDestination *─1 Workspace
Workspace 1─* VaultImportJob (target) ── 0..1 VaultExportJob (source_export_job)
VaultImportJob 1─* VaultPendingGrant *─1 WorkspaceMemberInvite, *─1 Project
Workspace 1─* VaultAuditEvent
Instance-level: VaultSigningKey, VaultTrustedKey
```
