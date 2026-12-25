# Contract: Vault HTTP API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

Vault adds endpoints to the existing Plane API (`apps/api`, Django REST Framework). They follow the repository's conventions: a `BaseAPIView` subclass per resource, the `allow_permission(allowed_roles=[...], level="WORKSPACE")` decorator, and `ROLE.ADMIN` (20) as the only permitted role for Vault actions (spec Other defaults).

**Route roots** (`apps/api/plane/app/urls/vault.py`, registered in `plane/app/urls/__init__.py`):

- Workspace-scoped: `/api/workspaces/<str:slug>/vault/…`
- Import target and restore are also workspace-scoped; clone is at `/api/vault/imports/clone/` because the target workspace does not exist yet.

**Feature flag**: every endpoint returns `404 {"error": "Not found"}` when `VAULT_ENABLED` is off (FR-044). This is identical to an unknown route, so the feature is not discoverable with the flag off.

**Authentication**: session or API token, as for other app endpoints. Anonymous requests return `401`.

**Common error body**: `{"error": "<message>", "code": "<machine_code>"}`. Codes listed per endpoint.

---

## 1. Exports

### 1.1 Start a manual export

`POST /api/workspaces/<slug>/vault/exports/`

- Auth: admin of `<slug>` (FR-009 applies to download; starting an export is also admin-only, spec Other defaults).
- Body: `{}` (no options in this version; the spec defines a full export).
- `201 Created`:
  ```json
  { "id": "<uuid>", "status": "queued", "trigger": "manual", "created_at": "<ISO-8601>" }
  ```
- `409 Conflict` when an export is already queued or running (FR-004, spec US1 scenario 2):
  ```json
  { "error": "An export is already in progress for this workspace.", "code": "export_in_progress" }
  ```
  The request that loses a concurrent race receives the same `409` (SC-005). The database index, not the view, makes this decision (research R-01).
- `403` for non-admin members; `404` for non-members and unknown workspace slugs.

### 1.2 List exports

`GET /api/workspaces/<slug>/vault/exports/?per_page=<n>&cursor=<c>`

- Admin only. Cursor pagination through the existing `paginate` helper.
- Items use the status shape in 1.3. No link and no storage field appears in any item (FR-011).

### 1.3 Export status

`GET /api/workspaces/<slug>/vault/exports/<job_id>/`

- Admin only. Non-admin and non-member callers, and unknown ids, receive `404 {"error": "Export not found", "code": "not_found"}` (FR-009, spec US1 scenario 7).
- `200 OK`:
  ```json
  {
    "id": "<uuid>",
    "workspace_id": "<uuid>",
    "trigger": "manual",
    "status": "running",
    "started_at": "<ISO-8601 or null>",
    "snapshot_at": "<ISO-8601 or null>",
    "finished_at": "<ISO-8601 or null>",
    "size_bytes": null,
    "checksum_sha256": null,
    "failure_reason": ""
  }
  ```
  `size_bytes` and `checksum_sha256` are populated only when `status = completed` (FR-011).
- **Must not** contain `download_url`, `url`, `storage_key`, `bucket`, `expires_at`, or any presigned value (FR-011, SC-009). A contract test asserts the exact key set.

### 1.4 Download

`POST /api/workspaces/<slug>/vault/exports/<job_id>/download/`

- Admin only, re-checked on every call (FR-009, spec edge case "membership removed"). Method is `POST` so that the request is not cached and the link is not a GET-able side effect.
- Refusals (non-member, non-admin member, unknown job, job not completed): `404 {"error": "Export not found", "code": "not_found"}`. A refusal is audited as `download_refused` (FR-012, SC-004). A job that exists but is not completed also returns the `404` above, so status is not revealed to non-admins.
- `200 OK` on success:
  ```json
  { "url": "<presigned GET>", "expires_at": "<ISO-8601, at most 600 s after now>" }
  ```
  - `expires_at` is at most `now + 600 seconds` (FR-010).
  - The link is generated for this request and not stored (research R-05). Re-requesting after expiry returns a new link after re-authorization (spec edge case).
  - Audited as `download_granted` with `path = /api/workspaces/<slug>/vault/exports/<id>/download/` (no URL).

---

## 2. Backup schedule and destinations

### 2.1 Get and set the schedule

`GET /api/workspaces/<slug>/vault/backup/schedule/` → `200` with the schedule (or `404 not_configured` if none).

`PUT /api/workspaces/<slug>/vault/backup/schedule/`

Request:
```json
{
  "enabled": true,
  "recurrence": "daily",
  "run_at_utc": "02:00",
  "retention_days": 30,
  "destination_id": null
}
```

- Admin only (spec Other defaults).
- `retention_days` must be inside `VAULT_RETENTION_DAYS_MIN..MAX` (default 1..365); default 30 (FR-014).
- `destination_id` null means platform-managed storage (FR-015).
- `200` on success; `400 {"code": "retention_out_of_range"}` on an invalid value.
- Audited as `backup_config_changed` with the changed field names only.

### 2.2 Destinations

`POST /api/workspaces/<slug>/vault/backup/destinations/`

Request:
```json
{
  "type": "s3_bucket | s3_compatible | https_post",
  "endpoint_url": "https://…",
  "container_name": "my-bucket",
  "credentials": { "access_key_id": "…", "secret_access_key": "…" }
}
```

- Admin only.
- `201 Created` with the destination without credentials:
  ```json
  { "id": "<uuid>", "type": "s3_compatible", "endpoint_url": "https://…", "container_name": "my-bucket",
    "credential_hint": "…ABCD", "validation_status": "valid", "validation_reason": "" }
  ```
- `400 {"code": "destination_invalid", "error": "<reason>"}` when validation fails. Nothing is stored (FR-017, spec US2 scenario 5). Reasons include: `scheme_not_https`, `host_resolves_to_private_address`, `host_resolves_to_metadata_address`, `redirect_to_private_address`, `unreachable`, `credentials_rejected`.
- `credentials` is write-only: never echoed, not in any log (FR-016, spec US2 scenario 6, SC-009).

`GET /api/workspaces/<slug>/vault/backup/destinations/` and `GET …/<id>/` return `credential_hint` and `validation_status` only.

`PUT /api/workspaces/<slug>/vault/backup/destinations/<id>/` may replace `credentials` (FR-016, "replaceable but not readable"); it re-runs validation.

`DELETE /api/workspaces/<slug>/vault/backup/destinations/<id>/` is refused with `409 {"code": "destination_in_use"}` while a schedule references it.

### 2.3 Backup runs and on-demand deletion

`GET /api/workspaces/<slug>/vault/backup/runs/?per_page=&cursor=` → backup history (FR-018). Each item: `id`, `scheduled_for`, `attempts`, `status`, `failure_reason`, `archive_id`, `delivered_to_destination`, timestamps. No storage key.

`DELETE /api/workspaces/<slug>/vault/archives/<archive_id>/` → `204` (FR-020). Admin only. Removes the platform object and the destination object when the platform controls it, and audits `backup_deleted`. Returns `404` for archives of other workspaces.

`GET /api/workspaces/<slug>/vault/archives/` → list (FR-020). Items contain `id`, `created_at`, `size_bytes`, `checksum_sha256`, `retention_expires_at`. No storage key.

---

## 3. Imports

### 3.1 Clone a template into a new workspace

`POST /api/vault/imports/clone/`

- Auth: user allowed to create workspaces (not disabled by `DISABLE_WORKSPACE_CREATION`, the existing gate in `plane/app/views/workspace/base.py`). The caller becomes admin of the new workspace (FR-034(a); spec US3 scenario 1).
- Body (multipart file upload of the archive, or a reference to a stored archive):
  ```json
  { "archive_id": "<uuid, optional>", "name": "New workspace name", "slug": "new-slug" }
  ```
  or a multipart `file` field with the archive.
- `202 Accepted`: `{"id": "<import job id>", "status": "queued", "mode": "clone"}`.
- Failure modes (reported through the job, see 3.4): `archive_integrity_failed` (no workspace created, no content written, spec US3 scenario 2), `directive_invalid` (names the directive, FR-027), `helper_invalid`, `asset_path_outside_target` (FR-039).

### 3.2 Migrate into an existing workspace

`POST /api/workspaces/<slug>/vault/imports/migrate/`

- Auth: admin of the target `<slug>` (FR-034b). Checked against the target only.
- Body: archive reference or file, plus `"key_supplied": false` (see 3.3 for the key).
- `403 {"code": "not_target_admin"}` for non-admins, before any content is read (spec US4 scenario 2).
- `409 {"code": "target_not_empty", "conflicting_entity_types": ["issue", "page"]}` when the target has records of any archive entity type (FR-036, spec US4 scenario 3). Refused before any write.
- `202 Accepted` on success.

### 3.3 Restore from URL

`POST /api/workspaces/<slug>/vault/imports/restore-url/`

```json
{
  "url": "https://…",
  "key": "<base64 DEK, optional, only for cross-instance archives; never stored>"
}
```

- Auth: admin of the target `<slug>` (FR-034b).
- `400 {"code": "url_not_https"}` before any network request (FR-024, spec US5 scenario 2).
- `400 {"code": "url_blocked_address"}` when the host resolves to a private, loopback, link-local or metadata address, or a redirect points there (FR-021, FR-022, spec US5 scenario 3).
- `429 {"code": "restore_rate_limited", "resets_at": "<ISO-8601>"}` after five restores from URLs in the last 24 hours for this workspace, with the time the limit resets (FR-042, spec US5 scenario 5).
- `key` is accepted only for this request, is held in memory and in a short-lived buffer for the task (research R-04), and is never returned, logged or stored. `VaultImportJob.key_supplied` records only whether a key was supplied (FR-043).
- `202 Accepted` on success.

### 3.4 Import status and report

`GET /api/workspaces/<slug>/vault/imports/<job_id>/` (for migrate and restore) and `GET /api/vault/imports/<job_id>/` (for clone, initiated_by only).

- `200`: `{ "id", "mode", "status", "failure_reason", "report", "created_at", "finished_at" }`.
- `report` contains (FR-040): `counts` per entity type, `skipped` with reasons (including soft-deleted records, FR-038), `reduced_grants` (FR-031), `renamed_roles` (FR-033), `invitations` (FR-032), and `unavailable` items such as `grants_model_unavailable` (research R-10).
- Non-initiators and non-target-admins receive `404`.

---

## 4. Audit

`GET /api/workspaces/<slug>/vault/audit/?per_page=&cursor=` (admin only) lists `VaultAuditEntry` rows for the workspace. Each item: `id`, `actor`, `action`, `outcome`, `path`, `created_at`, `details` (already redacted). Recovery-key use is not exposed here; it is operator-only (FR-007).

---

## Status codes summary

| Code | Meaning in Vault |
|------|------------------|
| 200 | Read or successful action |
| 201 | Created (export start, destination) |
| 202 | Accepted for background processing (imports) |
| 204 | Deleted |
| 400 | Validation failed (directive, URL scheme, destination reason, retention range) |
| 401 | Unauthenticated |
| 403 | Authenticated but not permitted for this action (migrate by non-target-admin) |
| 404 | Not visible to the caller, unknown, or feature flag off (see R-05 for the uniform refusal rule) |
| 409 | Export already in progress, target not empty, destination in use |
| 429 | Restore-from-URL rate limit |
