# Contract: Vault REST API (app API)

**Base path**: `/api/workspaces/{slug}/vault/` (session-authenticated app API, `plane/app/urls/vault.py`). For clone and URL restore that are not tied to an existing target, the path is `/api/vault/`.

**Not exposed** on the API-key public API (`/api/v1/`) in v1 (research R-04).

## Rules that apply to every endpoint

| Rule | Behaviour |
|------|-----------|
| Feature flag | When `FEATURE_VAULT` is off, every endpoint returns `404 {"error_code": "vault_disabled"}`, except `GET …/exports/{id}/download/` and `GET …/archives/{id}/download/` for existing archives (spec edge case). |
| Authentication | Anonymous requests get `401`. |
| Authorization | Checked fresh on every request (FR-004). It requires an active `WorkspaceMember` with `role=20` in `{slug}`. Otherwise `403 {"error_code": "forbidden"}`, with no job or archive data in the body. |
| Object scope | Any `{job_id}` or `{archive_id}` not belonging to `{slug}`'s workspace returns `404`, whether or not it exists (no existence oracle). |
| Secrets in responses | No response body contains a storage key, a URL to an archive, a presigned URL, a credential, a passphrase (except the one-time generated passphrase in `POST …/exports/`) or key material. Contract tests assert this for every serializer. |
| Caching | Every Vault response sets `Cache-Control: no-store`. |
| Audit | Mutations and downloads write a `VaultAuditEntry` (FR-009). |
| Errors | `{"error": "<human message>", "error_code": "<code>"}` |

---

## Exports (US1)

### `POST /api/workspaces/{slug}/vault/exports/`

Starts a manual export.

Request:
```json
{ "protection": "platform" | "passphrase", "passphrase": "optional, ≥16 chars, zxcvbn≥3", "generate_passphrase": false }
```
- `protection=passphrase` requires either `passphrase` or `generate_passphrase: true`, but not both.

Response `202`:
```json
{ "id": "uuid", "status": "queued", "trigger": "manual", "protection": "platform",
  "created_at": "…", "initiated_by": {"id": "uuid", "display_name": "…"},
  "generated_passphrase": "BASE32…"  // present only when generate_passphrase=true; shown once, never retrievable again
}
```
Errors:
- `409 export_in_progress`: a manual export is already queued or running. Enforced atomically (FR-011).
- `400 weak_passphrase`
- `400 invalid_request`

### `GET /api/workspaces/{slug}/vault/exports/?cursor=&per_page=`

Lists export jobs, manual and scheduled, newest first. Each item is an **ExportJob** (below). Paginated with the existing `BaseAPIView.paginate`.

### `GET /api/workspaces/{slug}/vault/exports/{job_id}/`

**ExportJob** (FR-040, US1-AS4):
```json
{ "id": "uuid", "status": "queued|running|succeeded|failed|cancelled", "trigger": "manual|scheduled",
  "protection": "platform|passphrase|recipient",
  "progress": {"phase": "data|files|finalize", "entities_done": 12, "entities_total": 41, "bytes_written": 123456},
  "size_bytes": 123456789, "entity_counts": {"issue": 100000},
  "failure_reason": null, "failure_detail": null,
  "created_at": "…", "started_at": "…", "finished_at": "…",
  "initiated_by": {"id": "uuid", "display_name": "…"} | null,
  "archive_id": "uuid" | null, "downloadable": true }
```
This response contains no `url`, `key`, `storage_key`, `object_key` or `token` fields.

### `POST /api/workspaces/{slug}/vault/exports/{job_id}/cancel/`

`202` when the job is queued or running. `409 not_cancellable` otherwise.

### `GET /api/workspaces/{slug}/vault/exports/{job_id}/download/`

The authorized download (FR-008, US1-AS2):
- `302 Found`. `Location` is a new S3 presigned GET for exactly this archive, valid for 300 s. Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`. The body is empty.
- `409 not_ready` if the job is not `succeeded` or the archive has been deleted by retention.
- Writes an audit entry `export.downloaded`. Its metadata is `{archive_id, size_bytes}` only.
- To resume, call the endpoint again. Each call issues a new link.

### `GET /api/workspaces/{slug}/vault/archives/?kind=export|backup`
### `GET /api/workspaces/{slug}/vault/archives/{archive_id}/`
### `GET /api/workspaces/{slug}/vault/archives/{archive_id}/download/`

These behave the same as the export endpoints, but address archives directly, including backups.

**Archive**:
```json
{ "id", "kind", "protection", "size_bytes", "schema_version", "entity_counts", "created_at", "expires_at", "pushed_at", "push_failure_reason", "export_key_fingerprint" | null }
```

---

## Backups (US3)

### `GET | PUT | DELETE /api/workspaces/{slug}/vault/backup-schedule/`

`PUT` creates or replaces the schedule (FR-013):
```json
{ "recurrence": "daily@02:00", "timezone": "Europe/Berlin", "retention_days": 30, "state": "active|paused", "destination_id": "uuid|null" }
```
Response **Schedule**:
```json
{ "recurrence", "timezone", "retention_days", "state", "state_reason", "next_run_at", "last_run_at", "last_run_status", "last_failure_reason", "destination_id" }
```
Errors: `400 invalid_recurrence`, `400 invalid_timezone`, `400 retention_out_of_range` (must be 1–365).

### `POST /api/workspaces/{slug}/vault/backup-schedule/run/`

Triggers a scheduled-type run now. It does not conflict with manual exports. Returns `202` with an ExportJob.

### `GET | POST /api/workspaces/{slug}/vault/destinations/`
### `GET | PATCH | DELETE /api/workspaces/{slug}/vault/destinations/{id}/`

Request (POST/PATCH):
```json
{ "type": "s3|gcs|s3_compatible|https", "endpoint_url": "https://…", "region": "eu-central-1",
  "bucket": "acme-backups", "path_prefix": "plane/", "addressing_style": "virtual|path",
  "credentials": { "access_key_id": "…", "secret_access_key": "…" } | { "header_name": "Authorization", "header_value": "Bearer …" } }
```
- `credentials` is **write-only**. Omitting it on PATCH keeps the existing value; `"credentials": null` removes it.
- Save-time validation (FR-018) resolves and checks without connecting. See [egress-policy.md](./egress-policy.md).

Response **Destination**. Credentials are never present (FR-016):
```json
{ "id", "type", "endpoint_url", "region", "bucket", "path_prefix", "addressing_style",
  "has_credentials": true, "credentials_updated_at": "…", "last_validated_at": "…", "last_validation_error": null }
```
Errors:
- `400 egress_blocked` (internal or private address)
- `400 egress_https_required`
- `400 egress_userinfo_not_allowed`
- `400 egress_unresolvable`
- `400 invalid_bucket`
- `400 invalid_path_prefix`

### `GET | POST /api/workspaces/{slug}/vault/export-keys/`
### `DELETE /api/workspaces/{slug}/vault/export-keys/{id}/`

Registers or revokes the X25519 export public key used for `recipient` protection.

POST body:
```json
{ "label": "…", "public_key": "<base64 32 bytes>" }
```
Response:
```json
{ "id", "label", "fingerprint", "created_at", "revoked_at" }
```

### `GET | PUT /api/workspaces/{slug}/vault/recovery/`

Recovery opt-in (FR-036):
```json
{ "enabled": true }
```
Response:
```json
{ "enabled", "opted_in_by", "opted_in_at" }
```

---

## Imports (US2, US4, US6)

### `POST /api/vault/imports/` (clone) and `POST /api/workspaces/{slug}/vault/imports/` (migrate into `{slug}`)

Request:
```json
{ "mode": "clone|migrate",
  "clone": { "name": "Engagement X", "slug": "engagement-x" },          // clone only
  "conflict_policy": "remap|fail",                                       // migrate only
  "source": "upload|platform_archive|url",
  "archive_id": "uuid",                                                  // platform_archive
  "url": "https://bucket.example.com/archive.plvault",                   // url
  "passphrase": "…"                                                      // passphrase-protected archives
}
```
For `recipient` archives the private key is never sent to the platform. Customers re-protect the archive with `vault_decrypt --to-passphrase` first, as described in [archive-format.md](./archive-format.md).

Authorization (FR-003):
- **migrate**: the caller must be an admin of `{slug}`.
- **clone**: the caller must be authenticated and pass the clone creation limits.
- **platform_archive**: the caller must also be an admin of the archive's source workspace.

Throttles (FR-039):
- All imports: `vault_import_user` (10/hour) and `vault_import_workspace` (20/day).
- `source=url`: also `vault_restore_url_user` (5/hour) and `vault_restore_url_workspace` (10/day).
- Over the limit: `429` with a `Retry-After` header.

Response `202` **ImportJob**:
```json
{ "id", "mode", "status", "source", "source_url_host": "bucket.example.com" | null,
  "target_workspace": {"id","slug","name"} | null, "progress", "report" | null,
  "failure_reason", "failure_detail", "created_at", "started_at", "finished_at",
  "upload": { "parts": [{"part_number": 1, "url": "<presigned PUT, 15 min>"}], "part_size": 67108864 } // source=upload only, in this response only
}
```
- `upload.parts[].url` is the only presigned URL any Vault endpoint returns in a body. It is a short-lived **write** URL, valid only for this job's own quarantine key, and is never stored.
- For `source=url`, the URL is validated at request time (`400 egress_*`), and again at fetch time and on every redirect.

### `POST /api/vault/imports/{job_id}/upload-parts/`

Request:
```json
{ "part_numbers": [5,6,7] }
```
Returns fresh part URLs. Only the importer may call it, and only while the job is waiting for upload.

### `POST /api/vault/imports/{job_id}/complete-upload/`

Request:
```json
{ "parts": [{"part_number": 1, "etag": "…"}] }
```
Completes the multipart upload, checks that the size is ≤ 50 GB, and enqueues the import. Returns `202`.

### `GET /api/vault/imports/{job_id}/` and `POST /api/vault/imports/{job_id}/cancel/`

Visible to the initiator, and for migrate to current admins of the target workspace. Authorization is re-checked on every call. A migrate import job whose initiator has lost admin of the target is cancelled by the worker before the apply phase.

---

## Audit (FR-009)

### `GET /api/workspaces/{slug}/vault/audit/?cursor=&per_page=&action=`

```json
{ "id", "action", "actor": {"id","display_name"} | null, "target_type", "target_id", "ip_address", "user_agent", "metadata": {…allow-listed…}, "created_at" }
```

---

## Instance configuration

The existing `GET /api/instances/` response gains `config.is_vault_enabled: boolean`.

The instance-level egress allow-list (`VAULT_EGRESS_ALLOWED_CIDRS`, `VAULT_EGRESS_ALLOWED_HOSTS`) is env-only and is not exposed or editable through any API (FR-019).

---

## Error codes

| Code | HTTP | Where |
|------|------|-------|
| `vault_disabled` | 404 | any |
| `forbidden` | 403 | any |
| `export_in_progress` | 409 | POST exports |
| `not_ready` / `not_cancellable` | 409 | download / cancel |
| `weak_passphrase` | 400 | exports |
| `invalid_recurrence`, `invalid_timezone`, `retention_out_of_range` | 400 | schedule |
| `egress_https_required`, `egress_userinfo_not_allowed`, `egress_blocked`, `egress_unresolvable`, `egress_port_not_allowed` | 400 / job failure | destinations, url import |
| `destination_redirect_refused`, `destination_auth_failed`, `destination_unreachable`, `destination_requires_export_key` | job failure (`push_failure_reason`) | backup push |
| `archive_too_large`, `archive_fetch_timeout`, `archive_unsafe_entry`, `archive_authenticity_failed`, `archive_wrong_key`, `archive_unknown_version`, `archive_unknown_entity`, `archive_limits_exceeded` | job failure | import verify |
| `transform_invalid_rule` (detail names the rule index and id), `transform_limits_exceeded` | job failure | import verify |
| `import_id_conflict` (fail policy), `import_apply_failed` | job failure | import apply |
| `initiator_lost_permission`, `worker_lost`, `cancelled` | job failure | any job |
