# Contract: Vault REST API (session-authenticated web API)

**Feature**: `001-workspace-vault-export` | Data shapes: [../data-model.md](../data-model.md)

All endpoints live in `plane.app` (`apps/api/plane/app/urls/vault.py`, prefix `/api/`), use session auth + CSRF like every other web endpoint, and are **not** exposed through the API-key `plane.api` surface in v1 (research R6). JSON in/out.

## Common rules

| Rule | Behaviour |
|---|---|
| Feature flag off (or workspace not in allow-list) | `404 {"error": "not_found"}` for every endpoint below |
| Anonymous | `401` |
| Authorized = `can_manage_exports(user, workspace)` | active workspace Admin **or** active Member with a `VaultExportGrant` |
| Not authorized, but member of the workspace | `403 {"error": "forbidden"}` + audit `download_denied` / `job_view_denied` |
| Not a member of `{slug}`, or object belongs to another workspace | `404` (FR-015: lookups are always `filter(workspace__slug=slug, id=…)`) |
| Responses with a link | header `Cache-Control: no-store` |
| Error body | `{"error": <code>, "detail": <user-safe text>, "fields"?: {...}}` — never echoes credentials, URLs with query, or storage keys |

"Admin-only" below means role 20; grant holders can export/download but not manage schedules, destinations, grants, trusted sources or imports.

---

## Status

### `GET /api/workspaces/{slug}/vault/status/`
Any active workspace member. `200 {"enabled": true, "can_manage_exports": bool, "is_admin": bool, "key_provider": "aws_kms"|"local"}`. When disabled: `200 {"enabled": false}` (this one endpoint returns 200 so the UI can hide the nav item).

## Export jobs

### `POST /api/workspaces/{slug}/vault/exports/` — authorized
Request: `{"transfer_secret"?: string(16..1024)}`
- `201` → `ExportJob`
- `409 {"error": "export_in_progress", "job_id": uuid}` when an active manual job exists (atomic, FR-005)
- `400` secret too short
Audit `export_started`.

### `GET /api/workspaces/{slug}/vault/exports/?cursor=&per_page=` — authorized
Paginated `ExportJob[]`, newest first, manual and scheduled.

### `GET /api/workspaces/{slug}/vault/exports/{job_id}/` — authorized
`200 ExportJob`.

### `POST /api/workspaces/{slug}/vault/exports/{job_id}/cancel/` — authorized
Only `queued|running|assembling`. `202`. Releases the lock and cleans chunks.

### `DELETE /api/workspaces/{slug}/vault/exports/{job_id}/` — admin-only
Deletes stored archive; job → `expired`. `204`.

### `POST /api/workspaces/{slug}/vault/exports/{job_id}/download-link/` — authorized
Re-checks permission on every call (FR-012).
- `200 {"url": "<presigned GET, attachment>", "expires_at": iso8601, "size_bytes": int, "filename": "plane-<slug>-<date>.plvault"}` — new link per call, `ExpiresIn ≤ 600`, not stored anywhere.
- `410 {"error": "archive_expired"}` for `expired` jobs; `409 {"error": "not_ready"}` for non-completed jobs.
Audit `download_link_issued` (no URL in metadata). Clients resume a broken download by calling again and sending `Range: bytes=<n>-` to the new URL.

**`ExportJob`** (complete field list — nothing else is ever returned):

```json
{
  "id": "uuid", "trigger": "manual|scheduled", "status": "queued|running|assembling|completed|failed|expired",
  "progress": {"stage": "issues", "done": 4000, "total": 100000, "percent": 4},
  "initiated_by": {"id": "uuid", "display_name": "…"} | null,
  "created_at": "…", "started_at": "…", "finished_at": "…", "expires_at": "…",
  "size_bytes": 123, "has_transfer_wrap": true,
  "delivery_status": "not_applicable|pending|delivered|failed",
  "failure_code": "", "failure_message": ""
}
```

## Export grants — admin-only

- `GET /api/workspaces/{slug}/vault/grants/` → `[{"id", "member": {id, display_name, email}, "granted_by", "created_at"}]`
- `POST /api/workspaces/{slug}/vault/grants/` `{"member_id": uuid}` → `201`; `400 {"error": "member_not_eligible"}` for guests/inactive.
- `DELETE /api/workspaces/{slug}/vault/grants/{id}/` → `204`.

## Backup schedule — admin-only

### `GET /api/workspaces/{slug}/vault/schedule/` → `200 Schedule` | `404` if none
### `PUT /api/workspaces/{slug}/vault/schedule/` (create or replace)
Request:
```json
{"cron": "0 2 * * *", "timezone": "Europe/Berlin", "retention_days": 30, "is_paused": false,
 "transfer_secret"?: "…", "clear_transfer_secret"?: false}
```
- `400 {"error": "schedule_too_frequent", "detail": "Backups can run at most once per hour.", "min_interval_minutes": 60}` (FR-026, US2-AS6)
- `400 invalid_cron | invalid_timezone | invalid_retention`
### `DELETE /api/workspaces/{slug}/vault/schedule/` → `204` (also deletes the destination)

**`Schedule`**: `{"id","cron","timezone","retention_days","is_paused","next_run_at","has_transfer_secret","last_run": {"job_id","status","finished_at"} | null, "destination": Destination | null}`

## Destination — admin-only

### `PUT /api/workspaces/{slug}/vault/schedule/destination/`
Request:
```json
{"kind": "s3|gcs|s3_compatible|https",
 "endpoint_url"?: "https://minio.example.com", "bucket"?: "…", "region"?: "…", "path_prefix"?: "plane/",
 "credentials": {"access_key_id": "…", "secret_access_key": "…"} | {"auth_header_name": "Authorization", "auth_header_value": "Bearer …"}}
```
Runs the egress guard and a connectivity check before saving (FR-032).
- `200 Destination`
- `422 {"error": "egress_refused", "detail": "The destination resolves to a non-public network address."}` (audited `egress_refused`)
- `422 {"error": "destination_unreachable" | "destination_auth_failed"}`
- `400 credentials_required` when kind/endpoint/bucket changes without new credentials

### `POST /api/workspaces/{slug}/vault/schedule/destination/check/` → `200 {"status": "ok|egress_refused|auth_failed|unreachable|error", "checked_at"}`
### `DELETE /api/workspaces/{slug}/vault/schedule/destination/` → `204`

**`Destination`**: `{"kind","endpoint_url","bucket","region","path_prefix","credentials_hint","last_check_at","last_check_status"}` — credentials are write-only (FR-029).

## Imports

### `POST /api/workspaces/{slug}/vault/imports/` — admin-only of `{slug}` (migrate, FR-041)
### `POST /api/vault/imports/` — any user allowed to create workspaces (clone; `DISABLE_WORKSPACE_CREATION` honoured)

Request:
```json
{"mode": "migrate|clone",
 "clone_name"?: "Acme Q4", "clone_slug"?: "acme-q4",
 "source": {"kind": "upload", "size_bytes": 123} | {"kind": "url", "url": "https://bucket.example.com/a.plvault"},
 "transfer_secret"?: "…"}
```
Responses:
- `upload`: `201 {"import": ImportJob, "upload": {"url": "<presigned POST>", "fields": {...}, "expires_at": "…"}}`; client uploads, then calls `…/imports/{id}/start/`.
- `url`: `202 {"import": ImportJob}`; `400 {"error": "egress_refused" | "https_required"}`; `429 {"error": "rate_limited", "retry_after": s}` (5/hour per workspace, or per user for clone; FR-080).
- `409 {"error": "import_in_progress"}`; `409 {"error": "slug_taken"}` (clone; nothing overwritten).

### `POST …/imports/{import_id}/start/` → `202` (upload sources; verifies object exists and size ≤ cap)
### `GET …/imports/{import_id}/` → `ImportJob`
### `GET …/imports/?cursor=` → paginated `ImportJob[]` (initiator sees own clones; admins see migrates into their workspace)

**`ImportJob`**:
```json
{"id","mode","status":"awaiting_upload|queued|running|completed|failed","stage":"fetching|verifying|validating|writing",
 "target_workspace": {"id","slug","name"} | null,
 "source_kind":"upload|url","source_url_host":"bucket.example.com",
 "source_instance_id","authorized_via":"source_admin|transfer_secret",
 "validation_errors":[{"code":"transform_invalid","entity":"issue","path":"directives[3].args.template","detail":"…"}],
 "report": { … see data-model … }, "failure_code","failure_message","created_at","finished_at"}
```
Rejection codes (all before any write): `signature_invalid`, `untrusted_source`, `tampered_entry`, `missing_entry`, `unexpected_entry`, `unsafe_entry`, `archive_too_large`, `too_many_entries`, `compression_ratio_exceeded`, `upgrade_required` (FR-054), `decrypt_not_authorized` (FR-042), `transform_invalid`, `reference_outside_archive`, `id_conflict` (FR-043), `budget_exceeded` (FR-066).

## Trusted sources

- Workspace: `GET|POST /api/workspaces/{slug}/vault/trusted-sources/`, `DELETE …/{id}/` — admin-only. `POST {"label", "public_key": base64}` → stores fingerprint.
- Instance: `GET|POST|DELETE /api/instances/vault/trusted-sources/` — instance admins (`plane.license`).
- `GET /api/workspaces/{slug}/vault/instance-identity/` — admin-only → `{"instance_id","signer_key_id","public_key": base64}`.

## Audit

### `GET /api/workspaces/{slug}/vault/audit-events/?action=&cursor=` — authorized
`[{"id","action","outcome","actor": {...}|null,"target_type","target_id","metadata","created_at"}]` (metadata pre-scrubbed).

## Instance configuration (admin app, existing `InstanceConfiguration` endpoints)

Keys: `VAULT_ENABLED`, `VAULT_WORKSPACE_ALLOWLIST`, `VAULT_EGRESS_ALLOWED_HOSTS`, `VAULT_MAX_ARCHIVE_BYTES`. Workspace endpoints never read or write them (FR-033).
