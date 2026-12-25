# Contract: Vault REST API

Web-app API (`plane/app`), mounted under `/api/`. Session authentication with CSRF, as for every
other `/api/workspaces/...` route. Not available on the API-key API (`/api/v1`).

## Common rules

| Rule | Behaviour |
|---|---|
| Feature switch off (`ENABLE_VAULT != "1"`) | Every route below returns `404 {"error": "Not found"}` |
| Unauthenticated | `401` |
| Authenticated but not an **active admin (role 20)** of `<slug>` — including members, guests, deactivated members, and members of other workspaces | `403 {"error": "You don't have the required permissions."}` |
| Object id that exists in another workspace | `404` — every object is fetched with `workspace__slug=<slug>` **and** `pk` (FR-009) |
| Response headers on every Vault route | `Cache-Control: no-store` |
| Never present in any response | storage keys, bucket names, presigned URLs (except the one response in § 1.4), destination secrets, keys, remote response content |
| Error body | `{"error": <human text>, "code": <machine code>}` with codes from the closed lists below |

Pagination uses the repository's cursor paginator (`per_page`, `cursor`).

## 1. Exports — `/api/workspaces/<slug>/vault/exports/`

### 1.1 `POST /` — start a manual export

Request body: empty. Responses:

- `202` → Export Job (§ 1.6), `status: "queued"`.
- `409 {"code": "export_in_flight", "job_id": "<uuid>"}` when a manual export is queued or running
  (exactly one of any number of simultaneous requests gets `202`).

Audit: `export_started`.

### 1.2 `GET /` — history

Query: `trigger=manual|scheduled` (optional), pagination. Returns Export Jobs, newest first.

### 1.3 `GET /<job_id>/` — status

Returns one Export Job.

### 1.4 `POST /<job_id>/download-link/` — issue a download link

- `200 {"url": "<presigned https url>", "expires_at": "<now + 600 s>"}`. The URL supports HTTP `Range`.
  It is generated for this response only and stored nowhere.
- `409 {"code": "export_not_ready" | "export_failed" | "archive_expired"}` otherwise, with a
  human-readable reason; no link.

Authorisation is evaluated on every call. Audit: `download_link_issued` (job id only).

### 1.5 `POST /<job_id>/transfer-secret/` — reveal the transfer secret once

- `200 {"transfer_secret": "pvts_…"}` the first time for a completed export.
- `409 {"code": "transfer_secret_already_issued"}` afterwards.

Audit: `transfer_secret_issued`.

### 1.6 Export Job representation

```json
{
  "id": "uuid",
  "trigger": "manual",
  "status": "queued | running | completed | failed",
  "phase": "snapshot | attachments | finalising | ''",
  "failure_code": "",
  "initiated_by": "uuid | null",
  "created_at": "…", "started_at": "…", "completed_at": "…",
  "size_bytes": 0,
  "entity_counts": {"issues": 0},
  "expires_at": "…",
  "is_downloadable": false,
  "transfer_secret_issued": false,
  "delivery_status": "not_applicable | pending | delivered | failed",
  "delivery_failure_code": ""
}
```

## 2. Backup schedule — `/api/workspaces/<slug>/vault/backup-schedule/`

| Method | Body | Result |
|---|---|---|
| `GET` | — | `200` Schedule, or `404 {"code": "schedule_not_configured"}` |
| `PUT` | `{interval_hours, retention_days, is_enabled}` | `200` Schedule (create or replace) |
| `PATCH` | any subset | `200` Schedule (`is_enabled: false` pauses) |
| `DELETE` | — | `204`; future runs stop; existing backups keep their expiry |

Validation: `interval_hours` integer 1 – 720; `retention_days` integer 1 – 365 (default 30).
`400 {"code": "invalid_schedule"}` otherwise. Audit: `schedule_created|updated|deleted`.

```json
{
  "interval_hours": 24, "retention_days": 30, "is_enabled": true,
  "next_run_at": "…", "last_run_at": "…",
  "destination": { "…": "see § 3, or null" },
  "recovery": {"enabled": true, "key_id": "…"}
}
```

`recovery` carries the FR-056 disclosure data for the settings page.

## 3. Destination — `/api/workspaces/<slug>/vault/backup-schedule/destination/`

| Method | Body | Result |
|---|---|---|
| `PUT` | S3: `{kind: "s3", endpoint_url?, bucket, region, key_prefix?, access_key_id, secret_access_key}`; HTTPS: `{kind: "https", endpoint_url, auth_header_name?, auth_token?}` | `200` Destination |
| `DELETE` | — | `204` |
| `POST …/test/` | — | `202 {"check_id": "uuid"}`; result appears as `last_check_code` |

Representation (secrets are write-only and never echoed, FR-019):

```json
{
  "kind": "s3", "endpoint_url": "https://…", "bucket": "…", "region": "…", "key_prefix": "…",
  "auth_header_name": "", "has_credentials": true, "credentials_hint": "…AB12",
  "status": "active | suspended", "last_checked_at": "…", "last_check_code": "ok | …"
}
```

Errors: `400 {"code": "destination_invalid"}` for malformed fields;
`400 {"code": "destination_refused"}` when the address is not HTTPS, has URL credentials, or is,
resolves to, or is a platform-internal address. The same text is returned for every refusal reason;
no resolved address or remote content is included. Audit: `destination_saved|removed`.

## 4. Uploads

- `POST /api/workspaces/<slug>/vault/uploads/` (admin) and `POST /api/vault/uploads/` (any user
  allowed to create workspaces; 3 per hour per user) with `{size}` →
  `201 {"upload_id": "uuid", "upload": {"url": "…", "fields": {…}}, "expires_at": "…"}` — a presigned
  POST bound to a server-chosen key and a `content-length-range` capped by `VAULT_MAX_ARCHIVE_BYTES`.
- `413 {"code": "archive_too_large"}` when `size` exceeds the cap.

Clients refer to the upload by `upload_id` only; no request accepts a storage key or path.

## 5. Imports

### 5.1 `POST /api/workspaces/<slug>/vault/imports/` — migrate into `<slug>`

```json
{
  "source": {"kind": "export", "workspace_slug": "src", "job_id": "uuid"}
          | {"kind": "upload", "upload_id": "uuid"}
          | {"kind": "url", "url": "https://…"},
  "transfer_secret": "pvts_… (optional)",
  "acknowledge_deleted_data_warning": true
}
```

- Caller must be an admin of `<slug>` (checked here and again when the task starts, FR-029).
- `source.kind = "export"`: caller must also be an admin of `workspace_slug`; otherwise `404`.
- `source.kind = "url"`: checked by the outbound policy immediately
  (`400 destination_refused`) and limited to 5 per workspace per hour
  (`429 {"code": "restore_rate_limited"}` with `Retry-After`).
- `400 {"code": "acknowledgement_required"}` without the acknowledgement.
- `202` → Import Job.

### 5.2 `POST /api/vault/clones/` — clone into a new workspace

Same body plus `"target": {"name": "…", "slug": "…"}`.

- `403 {"code": "workspace_creation_disabled"}` when the instance forbids workspace creation for the caller.
- `409 {"code": "workspace_exists"}` when the slug is taken (the existing workspace is not touched).
- `202` → Import Job. The caller becomes the admin (role 20) and owner of the new workspace.

### 5.3 Status

- `GET /api/workspaces/<slug>/vault/imports/` and `/<id>/` — migrate jobs of `<slug>` (admins).
- `GET /api/vault/clones/` and `/<id>/` — clone jobs started by the caller.

```json
{
  "id": "uuid", "mode": "clone | migrate",
  "status": "queued | fetching | verifying | validating | writing | completed | failed | rejected",
  "failure_code": "", "source_kind": "export | upload | url",
  "target_workspace_slug": "… | null",
  "summary": {
    "records": {"issues": 0},
    "members_added": 0, "invitations_sent": 0, "members_already_present": 0,
    "roles_mapped": 0, "seat_shortfall": 0,
    "references_dropped": 0, "deleted_records_skipped": 0
  },
  "conflicts": [{"entity": "issues", "id": "uuid", "kind": "id_exists | natural_key"}],
  "created_at": "…", "completed_at": "…"
}
```

`failure_code` values: `not_entitled`, `transfer_secret_invalid`, `archive_incomplete`,
`integrity_mismatch`, `archive_structure_invalid`, `archive_too_large`, `schema_too_new`,
`unknown_entity`, `manifest_invalid`, `transform_invalid`, `transform_budget_exceeded`,
`out_of_archive_reference`, `id_conflict`, `role_permission_invalid`, `custom_roles_unsupported`,
`fetch_refused`, `fetch_failed`, `target_not_admin`, `workspace_exists`, `feature_disabled`,
`internal_error`. `not_entitled` and `transfer_secret_invalid` reveal nothing about the archive's
contents. Audit: `import_started`, then `import_completed` or `import_rejected`.

## 6. Audit trail — `GET /api/workspaces/<slug>/vault/audit-logs/`

Paginated, newest first: `{id, action, actor, actor_label, target_type, target_id, metadata, created_at}`.
Includes `recovery_key_used` entries written by the operator procedure (FR-055).

## 7. Other surfaces

- Instance configuration response gains `is_vault_enabled: boolean`.
- Webhook create/update accepts `vault: boolean`.
