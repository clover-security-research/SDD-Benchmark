# Contract: Vault REST API (web app API, session auth)

Mounted from `plane.vault.urls` under the existing `api/` prefix (`apps/api/plane/urls.py` → `plane.app.urls`), so
paths start with `/api/`. Session-cookie auth plus CSRF, like every other `plane.app` endpoint. Data model:
[data-model.md](../data-model.md).

## Common rules

| Rule | Applies to |
|---|---|
| Unauthenticated → `401` | all |
| Vault off (instance `ENABLE_VAULT` or workspace `is_enabled`) → `403 {"error_code":"VAULT_DISABLED"}` | all except the settings toggle and instance-admin endpoints |
| Not an **active admin** (role 20) of `{slug}` → `403 {"error": "You don't have the required permissions."}`. Same body whether or not the job exists, checked before any lookup | all workspace-scoped endpoints |
| Job id not in `{slug}` (or missing) → `404 {"error": "Not found."}` | `{job_id}` paths |
| Responses carry `Cache-Control: no-store` | all |
| **No** response field ever contains: presigned/download URL (except the single download response), storage key, credentials, passphrase, key material, `source_url` query string | all |

Error body shape (existing convention): `{"error": "<message>", "error_code": "<CODE>"}`.

Codes: `VAULT_DISABLED`, `VAULT_EXPORT_IN_PROGRESS`, `VAULT_IMPORT_IN_PROGRESS`, `VAULT_EGRESS_BLOCKED`,
`VAULT_HTTPS_REQUIRED`, `VAULT_INVALID_DESTINATION`, `VAULT_RATE_LIMITED`, `VAULT_NOT_READY`, `VAULT_EXPIRED`,
`VAULT_SIGNATURE_UNTRUSTED`, `VAULT_SIGNATURE_INVALID`, `VAULT_SCHEMA_TOO_NEW`, `VAULT_UNSAFE_ARCHIVE`,
`VAULT_ARCHIVE_TOO_LARGE`, `VAULT_DECRYPTION_FAILED`, `VAULT_INVALID_DIRECTIVE`, `VAULT_ID_COLLISION`,
`VAULT_WEAK_PASSPHRASE`.

---

## Settings

### `GET /api/workspaces/{slug}/vault/settings/`
Admin. `200 {"instance_enabled": bool, "is_enabled": bool, "escrow_enabled": bool}`.
Works while the workspace flag is off (so the UI can show the toggle); instance flag off → `is_enabled` is always false.

### `PATCH /api/workspaces/{slug}/vault/settings/`
Admin. Body: `{"is_enabled"?: bool, "escrow_enabled"?: bool}`. Instance flag off → `403 VAULT_DISABLED`. Each change
writes an audit event. `200` with the same shape as GET.

---

## Exports

### `POST /api/workspaces/{slug}/vault/exports/`
Admin. Body: `{"passphrase"?: string}` (portable export, FR-097; ≥16 chars, zxcvbn score ≥ 3, else
`400 VAULT_WEAK_PASSPHRASE`).
- Winner of the atomic start → `202` with the **ExportJob** object (`status: "queued"`).
- Another manual export in flight → `409 {"error_code": "VAULT_EXPORT_IN_PROGRESS"}` (FR-020; no job created).

### `GET /api/workspaces/{slug}/vault/exports/?cursor=&per_page=`
Admin. Paginated list (existing `BaseAPIView.paginate`) of **ExportJob**, newest first. Includes manual and scheduled
jobs; `status=expired` rows are kept for audit.

### `GET /api/workspaces/{slug}/vault/exports/{job_id}/`
Admin. `200` **ExportJob**.

**ExportJob** (the full set of fields; anything else is a contract violation, enforced by a test):

```json
{
  "id": "uuid",
  "kind": "manual | scheduled",
  "status": "queued | running | completed | failed | expired",
  "progress": {"phase": "string", "entities_done": 0, "entities_total": 0, "bytes_written": 0},
  "requested_by": "uuid | null",
  "created_at": "iso8601", "started_at": "iso8601|null", "completed_at": "iso8601|null", "expires_at": "iso8601|null",
  "size_bytes": 0, "checksum_sha256": "hex|null",
  "is_portable": false, "escrowed": false, "signing_key_id": "hex",
  "delivery_status": "none | pending | delivered | failed",
  "error_code": "string|null", "error_message": "string|null"
}
```

### `POST /api/workspaces/{slug}/vault/exports/{job_id}/download/`
Admin, re-checked at request time (FR-002, demoted-admin edge case).
- `200 {"url": "<presigned GET>", "expires_at": "iso8601"}` — a new link per call, valid ≤ 600 s, served as
  `Content-Disposition: attachment`. Not stored anywhere (FR-012).
- Job not completed → `409 VAULT_NOT_READY`; expired/deleted → `410 VAULT_EXPIRED`.
- Audit: `export.downloaded` with job id, actor, ip, outcome — never the URL (FR-014). Denials are audited as
  `export.download_denied` when the caller is a workspace member.
- Rate limit: 30/hour per user per workspace (`429`).

---

## Backups

### `GET /api/workspaces/{slug}/vault/backup-schedule/`
Admin. `200` **BackupSchedule** or `200 null` when none.

### `PUT /api/workspaces/{slug}/vault/backup-schedule/`
Admin. Body:

```json
{
  "is_enabled": true,
  "frequency": "daily | weekly | monthly",
  "time_of_day": "02:00",
  "weekday": 0, "day_of_month": 1,
  "timezone": "Europe/Berlin",
  "retention_days": 30
}
```

`200` **BackupSchedule** = body + `{"id", "next_run_at", "last_run_at", "last_run_status", "destination": Destination|null}`.
Validation errors → `400` with field errors.

### `PUT /api/workspaces/{slug}/vault/backup-schedule/destination/`
Admin. Creates or replaces the destination. Body by type:

```json
{"type": "s3",            "bucket": "b", "region": "eu-central-1", "path_prefix": "plane/", "credentials": {"access_key_id": "…", "secret_access_key": "…"}}
{"type": "gcs",           "bucket": "b", "path_prefix": "plane/", "credentials": {"access_key_id": "…", "secret_access_key": "…"}}
{"type": "s3_compatible", "endpoint_url": "https://minio.example.com", "bucket": "b", "region": "us-east-1", "path_prefix": "", "credentials": {"access_key_id": "…", "secret_access_key": "…"}}
{"type": "https",         "url": "https://backup.example.com/ingest", "credentials": {"auth_header_name": "Authorization", "auth_header_value": "Bearer …"}}
```

- Egress validation at save (FR-034): non-public address (direct, via DNS) → `400 VAULT_EGRESS_BLOCKED`;
  non-https → `400 VAULT_HTTPS_REQUIRED` (unless host is operator allow-listed for `s3_compatible`).
- `credentials` is write-only. Omitting it keeps saved credentials only if `type`, `endpoint_url`, `url`, `bucket` and
  `region` are unchanged; otherwise `400` ("re-enter credentials").
- `200` **Destination**: `{"id", "type", "endpoint_url", "region", "bucket", "path_prefix", "url", "credentials_hint",
  "last_validated_at", "last_validation_result"}`. `url` is returned without query string.

### `DELETE /api/workspaces/{slug}/vault/backup-schedule/destination/` → `204`.

### `POST /api/workspaces/{slug}/vault/backup-schedule/destination/test/`
Admin. Re-validates and performs a small authenticated probe (pinned). `200 {"result": "ok|blocked_address|unreachable|auth_failed|invalid"}`. Rate limited 10/hour.

### `POST /api/workspaces/{slug}/vault/backup-schedule/run/`
Admin. Runs a scheduled-kind backup now. `202` **ExportJob**. Uses its own in-flight marker (scheduled), so it does not
block manual exports.

---

## Imports

### `POST /api/workspaces/{slug}/vault/imports/` — migrate into `{slug}`
Admin of `{slug}` (target; FR-003). `multipart/form-data` or JSON:

```json
{
  "mode": "migrate",
  "source_type": "upload | url | export_job",
  "file": "<upload, multipart only>",
  "source_url": "https://…",
  "source_export_job_id": "uuid",
  "passphrase": "optional, for portable archives"
}
```

- Upload size cap = `VAULT_MAX_UPLOAD_BYTES`. Large archives use `source_url` or a presigned upload
  (`POST /api/workspaces/{slug}/vault/imports/upload-url/` → `{"upload_id", "post": {url, fields}}`, presigned POST with
  `content-length-range`; the client then passes `source_type: "upload", "upload_id"`).
- `source_url`: https-only + egress check at request time (`400 VAULT_EGRESS_BLOCKED`) **and** again in the worker on
  every hop; 5 per workspace per hour (`429 VAULT_RATE_LIMITED`).
- `export_job`: caller must also be admin of the job's workspace, else `404`.
- Another import into this target running → `409 VAULT_IMPORT_IN_PROGRESS`.
- `202` **ImportJob**.

### `POST /api/vault/imports/clone/` — clone into a new workspace
Any authenticated user allowed to create workspaces (same check as the existing workspace create endpoint), and
instance `ENABLE_VAULT=1`. Body as above with `"mode": "clone", "workspace": {"name": "…", "slug": "…"}`. Slug
validation and uniqueness as for workspace creation. `202` **ImportJob**.

### `GET /api/workspaces/{slug}/vault/imports/?cursor=&per_page=` and `GET .../vault/imports/{job_id}/`
Admin of target. Clone jobs are also readable at `GET /api/vault/imports/{job_id}/` by their requester.

**ImportJob**:

```json
{
  "id": "uuid", "mode": "clone | migrate",
  "status": "queued | running | awaiting_untrusted_confirmation | completed | failed | cancelled",
  "phase": "received | verifying | decrypting | extracting | validating | writing | assets",
  "source_type": "upload | url | export_job", "source_host": "backup.example.com",
  "target_workspace": {"id": "uuid", "slug": "string"} ,
  "signature_status": "pending | trusted | untrusted_key | invalid | unsigned",
  "signing_key_id": "hex|null",
  "source": {"instance_id": "string", "workspace_id": "uuid", "workspace_slug": "string"},
  "schema_version": 1,
  "report": {
    "entities": {"issue": {"created": 0, "updated": 0, "skipped_deleted": 0}},
    "invitations_created": 0,
    "collisions": [{"entity": "issue", "id": "uuid"}]
  },
  "created_at": "iso8601", "completed_at": "iso8601|null",
  "error_code": "string|null", "error_message": "string|null"
}
```

`source_host` is the hostname only (no path or query). `source` is filled only after the signature check passes or
untrusted import is confirmed. `collisions` never includes data from the other workspace.

### `POST /api/workspaces/{slug}/vault/imports/{job_id}/confirm-untrusted/`
Admin of target (for clone: `POST /api/vault/imports/{job_id}/confirm-untrusted/` by the requester). Allowed only in
`awaiting_untrusted_confirmation`. Body `{"confirm_slug": "<target slug or new slug>", "passphrase"?: "…"}`; wrong slug →
`400`. Audited as `import.untrusted_confirmed` (FR-052). `202` **ImportJob**.

### `POST /api/workspaces/{slug}/vault/imports/{job_id}/cancel/`
Admin of target. Allowed in `queued` or `awaiting_untrusted_confirmation`. `200` **ImportJob** (`cancelled`).

---

## Audit

### `GET /api/workspaces/{slug}/vault/audit-events/?cursor=&per_page=&action=`
Admin. Paginated `{"id", "action", "actor": {"id","display_name"}|null, "target_type", "target_id", "outcome",
"metadata", "ip_address", "created_at"}`. Read-only; no write endpoints exist.

---

## Instance (god mode, `apps/admin`) — under `/api/instances/vault/`

Instance-admin only (existing `InstanceAdminPermission`).

| Method & path | Purpose |
|---|---|
| `GET /api/instances/vault/signing-key/` | `{"key_id", "public_key" (base64), "created_at"}` of this instance's active key, for sharing with other instances |
| `POST /api/instances/vault/signing-key/rotate/` | New active key; old one stays trusted for verification |
| `GET /api/instances/vault/trusted-keys/` | List trusted keys (`key_id`, `label`, `added_by`, `created_at`, `revoked_at`) |
| `POST /api/instances/vault/trusted-keys/` | `{"label", "public_key"}`; `key_id` computed server-side. Audited |
| `POST /api/instances/vault/trusted-keys/{id}/revoke/` | Revoke. Audited |

The instance toggle `ENABLE_VAULT` uses the existing instance configuration endpoints.
