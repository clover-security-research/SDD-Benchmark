# Workspace Vault Data Model

## Persistence Entities

All Vault records are scoped to the workspace where the operation or policy belongs. Use the repository's shared `BaseModel` timestamps/soft-delete conventions where appropriate. UUIDs are public identifiers; object keys, credentials, passphrases, encryption keys, and download capabilities are never serialized in ordinary API responses.

### VaultExportJob

Represents one manual or scheduled archive creation and its current downloadable artifact.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Public job identifier |
| `workspace` | FK `Workspace`, indexed | Source workspace |
| `requested_by` | nullable FK `User` | Initiating user; null for system dispatch |
| `backup_policy` | nullable FK `VaultBackupPolicy` | Set only for scheduled exports |
| `status` | `queued`, `processing`, `completed`, `failed`, `expired` | Current lifecycle state |
| `progress` | nullable JSON object | Safe coarse progress counts/phase; no secrets |
| `archive_key` | nullable private storage key | Final encrypted artifact location |
| `archive_size` | nullable integer | Final bytes |
| `content_digest` | nullable SHA-256 hex | Digest of canonical plaintext content before encryption |
| `manifest_version` | integer | Archive schema version |
| `key_envelope` | encrypted text, nullable | Instance-wrapped archive data key needed by worker/recovery; never serialized |
| `requested_at`, `started_at`, `completed_at`, `expires_at` | timestamps | Job and artifact lifecycle |
| `failure_code` | nullable bounded string | Stable, safe error category |
| `failure_detail` | nullable sanitized text | User-visible non-secret detail |

**Relationships**: belongs to one workspace; optionally belongs to one backup policy; has zero or more related `VaultAuditEvent` records. A job's final artifact is private until status is `completed`.

**Validation**: enforce at most one active manual export per workspace with a conditional unique constraint or equivalent locked create path; do not count scheduled jobs against that manual-export limit unless the implementation confirms the spec's intended limit includes them. Only `completed` jobs can be downloaded. `expires_at` closes the content window and triggers artifact deletion according to retention policy.

**State transitions**:

```text
queued -> processing -> completed -> expired
                   \-> failed
queued ------------> failed
```

Retryable infrastructure failures may requeue before a published artifact exists. Never transition a failed or expired job to completed without creating and validating a new artifact.

### VaultBackupPolicy

Represents workspace schedule and retention configuration.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Policy identifier |
| `workspace` | one-to-one FK `Workspace` | One active policy per workspace |
| `enabled` | boolean | Whether scheduled exports run |
| `schedule` | validated structured cadence | Recurrence; disallow arbitrary Celery crontab text |
| `timezone` | IANA timezone string | Interprets configured local schedule |
| `retention_days` | positive bounded integer; default 30 | Expiry of scheduled archives |
| `destination` | nullable FK `VaultDestination` | Optional customer-controlled copy target |
| `encrypted_archive_credential` | nullable encrypted text | Protected portable archive passphrase/derived credential; never returned |
| `next_run_at` | nullable timestamp, indexed | Claim point for Celery beat scanner |
| `last_run_at` | nullable timestamp | Most recent dispatched run |
| `created_by`, `updated_by` | nullable FKs `User` | Administrative provenance |

**Validation**: only workspace admins can create/update; reject invalid recurrence, timezone, retention, destination type, credential, or destination safety state. Persist secrets encrypted with a stable instance-managed key. API returns a boolean indicating whether an archive credential is configured, never the encrypted value.

### VaultDestination

Represents S3, GCS, S3-compatible, or HTTPS delivery configuration.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Destination identifier |
| `workspace` | FK `Workspace`, indexed | Owning workspace |
| `name` | bounded string | Admin-facing label |
| `kind` | enum `s3`, `gcs`, `s3_compatible`, `https` | Delivery adapter |
| `endpoint`, `bucket`, `region`, `object_prefix` | nullable validated strings | Provider address and object location |
| `encrypted_credentials` | encrypted JSON/text | Access keys/tokens; never returned |
| `credential_present` | derived boolean | Safe response indicator |
| `validation_state` | enum `pending`, `valid`, `invalid` | Latest configuration check |
| `validation_code` | nullable safe error code | Non-secret validation result |
| `last_validated_at` | nullable timestamp | Validation freshness |
| `created_by`, timestamps | standard fields | Provenance |

**Validation**: HTTPS uses only `https`, no embedded userinfo, and public IP resolution. URL redirects and DNS results are revalidated at connection time. The validation state is advisory only; every actual send must repeat the safety check. Credential fields are encrypted before persistence and redacted from all serializers.

### VaultImportJob

Represents upload/URL acquisition, validation, and restoration into an existing or newly cloned workspace.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Public job identifier |
| `target_workspace` | nullable FK `Workspace` | Existing migration target; null until new clone target is committed |
| `source_workspace_id` | nullable UUID | Manifest source reference only; not a local FK |
| `requested_by` | FK `User` | Operator identity |
| `mode` | enum `migration`, `clone` | Restore semantics |
| `source_kind` | enum `upload`, `url` | Archive acquisition path |
| `source_url` | nullable validated URL | Safe URL source; redact credentials and query secrets |
| `staging_key` | private storage key | Uploaded/fetched encrypted source archive |
| `key_envelope` | nullable encrypted text | Instance-wrapped data key for the worker; no passphrase in a task message or plaintext column |
| `status` | `queued`, `fetching`, `validating`, `applying`, `completed`, `failed` | Lifecycle state |
| `progress` | nullable JSON object | Safe phase and counts |
| `conflicts`, `warnings` | JSON arrays with bounded safe details | Identity conflicts and fidelity limitations |
| `target_workspace_created` | nullable FK `Workspace` | New clone target if created by this job |
| `started_at`, `completed_at` | timestamps | Lifecycle times |
| `failure_code`, `failure_detail` | bounded safe fields | Stable user-facing failure information |

**Validation**: migration requires a current admin membership in `target_workspace`; clone creates a new workspace administered by `requested_by` only after archive preflight passes. Reject duplicate IDs/conflicts before database mutation unless the selected import strategy defines an explicit, safe mapping. User matching must use exact normalized platform email or archived external identity, never fuzzy matching.

**State transitions**:

```text
queued -> fetching -> validating -> applying -> completed
   \---------- any pre-completion state -----------> failed
```

`completed` means all required database rows and attachments are applied and the result has passed post-import consistency checks. A failure must not be presented as a successful restore.

### VaultAuditEvent

Append-only record of a Vault action or outcome.

| Field | Type / rule | Purpose |
|---|---|---|
| `id` | UUID primary key | Audit identifier |
| `workspace` | nullable FK `Workspace` | Affected workspace (source or target) |
| `actor` | nullable FK `User` | Human actor; null for system events |
| `operation` | enum export, download, backup, destination change, import, recovery, retention | Action category |
| `job_id` | nullable UUID | Related export/import/backup job ID without cross-table FK coupling |
| `outcome` | enum started, succeeded, failed, denied | Result |
| `occurred_at` | indexed timestamp | Event time |
| `details` | allowlisted JSON | IDs, mode, safe outcome code, counts; no secrets or raw exception text |

**Validation**: append only through Vault audit service; audit every download attempt, completed-export webhook, backup outcome, import, and recovery decrypt. Enforce payload allowlists in the service/serializer.

## Archive Manifest and Content

The manifest is canonical JSON inside the authenticated encrypted payload and includes:

- format identifier and manifest/schema version;
- source instance identifier and source workspace ID/slug/name for provenance;
- creation time and source application version;
- stable entity inventory with counts and deterministic content paths;
- attachment inventory with archive-relative path, original safe filename, MIME type, byte size, owning entity type/ID, and content digest;
- ordered transform directives with registry IDs and validated parameters;
- content digest and declared encryption/KDF parameters (also repeated in the envelope header as needed for decryption).

Record files use explicit stable DTO schemas, not Python pickle or automatic model deserialization. The writer excludes soft-deleted records by default and removes or maps source-only user identifiers according to the membership restore rules. Attachment paths are normalized workspace-relative archive paths; archive extraction must reject absolute paths, traversal, duplicate names, and symlinks.

## Core Relationships

```text
Workspace 1 ── 0..1 VaultBackupPolicy ── 0..1 VaultDestination
    │                    │
    ├── 0..* VaultExportJob <────────────┘
    ├── 0..* VaultImportJob (as target)
    └── 0..* VaultAuditEvent

VaultExportJob 1 ── 0..* VaultAuditEvent
VaultImportJob 1 ── 0..* VaultAuditEvent
```
