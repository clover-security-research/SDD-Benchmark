# Workspace Vault API Contract

All routes are authenticated Plane API routes under `/api`. JSON responses use existing DRF response conventions. IDs are UUIDs. Error responses use a stable `code` and safe human-readable `detail`; internal URLs, exception text, object keys, encryption keys, and destination credentials are never returned.

## Authorization

| Operation | Required authority |
|---|---|
| Create manual export | Active workspace admin |
| List/view export status | Active member of that workspace |
| Request an export download link | Active member of that workspace |
| Create/update/delete schedules and destinations | Active workspace admin |
| Initiate/import status/download import report | Active target workspace admin for create; active target member for status |
| Remote archive fetch/destination delivery | Worker only, after URL/provider validation |

Import permission is checked against the target workspace and never inherited from a source workspace. Unauthenticated requests receive the platform authentication response; authenticated but unauthorized requests receive `403` (or the existing non-disclosing `404` behavior where resource scoping requires it).

## Exports

### `POST /api/workspaces/{workspace_slug}/vault/exports/`

Creates an asynchronous manual full-workspace export. Admin only.

Request:

```json
{}
```

Response `202 Accepted`:

```json
{
  "id": "<uuid>",
  "status": "queued",
  "source": "manual",
  "created_at": "<iso-8601>",
  "status_url": "/api/workspaces/<slug>/vault/exports/<uuid>/"
}
```

If another manual export is `queued` or `processing`, return `409 export_in_progress` with the active job reference. Scheduled runs are not blocked by this constraint.

### `GET /api/workspaces/{workspace_slug}/vault/exports/`

Lists exports visible to active workspace members, newest first, using the existing cursor pagination conventions. Each record contains ID, source, status, progress, timestamps, safe error code/detail, archive size/expiry when complete, and status/download route references. No object key or persistent URL is exposed.

### `GET /api/workspaces/{workspace_slug}/vault/exports/{job_id}/`

Returns one authorized job status. On completion, the response includes the download-link route, not a pre-generated signed URL. A status read records a `status_viewed` audit event.

### `POST /api/workspaces/{workspace_slug}/vault/exports/{job_id}/download-link/`

Checks job/workspace match, completed status, and active membership; records `download_link_issued`; returns a fresh reusable object-storage link.

Response `200 OK`:

```json
{
  "url": "<signed-object-url>",
  "expires_at": "<iso-8601-no-more-than-600-seconds-away>"
}
```

Each request may mint a new link. A link may be reused and range-requested until expiry, supporting download resumption. The archive is private in platform storage; the URL is not persisted in job records or audit metadata.

## Backup destinations and schedules

### `GET|POST /api/workspaces/{workspace_slug}/vault/destinations/`

Admin only. `GET` returns destination ID, name, provider, non-secret configuration summary, active state, and last validation result. `POST` accepts one of:

```json
{"name":"Nightly bucket","provider":"s3","configuration":{"bucket":"<name>","region":"<region>","endpoint_url":"<optional-https-endpoint>","prefix":"<optional-prefix>"},"credentials":{"access_key_id":"<write-only>","secret_access_key":"<write-only>"}}
```

```json
{"name":"Continuity bucket","provider":"gcs","configuration":{"bucket":"<name>","prefix":"<optional-prefix>"},"credentials":{"service_account_json":"<write-only>"}}
```

```json
{"name":"Archive receiver","provider":"https","configuration":{"url":"https://<public-host>/<path>"},"credentials":{"authorization":"<write-only-optional>"}}
```

Credentials are encrypted before storage and are never returned, including from create/update responses. HTTPS URLs must use HTTPS and pass the Vault outbound-address policy. A custom S3-compatible endpoint is subject to the same safe-host policy. Cloud provider configuration is validated before accepting a destination.

### `GET|PATCH|DELETE /api/workspaces/{workspace_slug}/vault/destinations/{destination_id}/`

Admin only. `PATCH` uses an explicit field allowlist; omitted credentials remain unchanged and supplied credentials replace the secret. `DELETE` disables or soft-deletes the destination; schedules referring to it must be updated or disabled before delivery can proceed.

### `GET|POST /api/workspaces/{workspace_slug}/vault/schedules/`

Admin only. `GET` returns this workspace's schedules. `POST` accepts:

```json
{
  "enabled": true,
  "cron_expression": "0 2 * * *",
  "timezone": "UTC",
  "retention_days": 30,
  "destination_id": "<uuid-or-null>"
}
```

Retention defaults to 30 days. The API validates recurrence/timezone, retention bounds, and that the destination belongs to the same workspace. Successful create returns `201 Created` and the next run time.

### `GET|PATCH|DELETE /api/workspaces/{workspace_slug}/vault/schedules/{schedule_id}/`

Admin only. Updates are scoped to the path workspace. `DELETE` disables the schedule; prior archive jobs remain governed by their recorded retention dates.

## Imports

### `POST /api/workspaces/{target_workspace_slug}/vault/imports/` (migration)

Initiates an asynchronous import. Target admin only. Exactly one source form is accepted.

This route restores to the existing target workspace in migration mode. The caller must be an admin of this target. Remote source:

```json
{"mode":"migration","source":{"kind":"https_url","url":"https://<public-host>/<archive>"}}
```

### `POST /api/vault/imports/` (clone)

Creates a new workspace from an archive. The authenticated caller must be allowed to create a workspace under the platform's workspace-creation policy; the caller becomes the new workspace admin. The request uses `mode: "clone"` and the same remote or upload source forms, for example:

```json
{"mode":"clone","source":{"kind":"https_url","url":"https://<public-host>/<archive>"}}
```

The route may also initialize an upload source using `{"mode":"clone","source":{"kind":"upload","filename":"workspace.vault"}}`.

Upload source initialization:

```json
{"mode":"migration","source":{"kind":"upload","filename":"workspace.vault"}}
```

Returns `202 Accepted` with import ID and a short-lived private-storage upload URL/required upload fields. The caller uploads the encrypted archive bytes and then calls the completion route. Uploaded files are size-limited and stored privately with platform at-rest encryption.

Remote requests require HTTPS, reject URL user-info, and are fetched with pinned IP validation and manual redirect validation. Unsafe scheme/address/redirect returns `400 unsafe_source_url` before archive bytes are processed.

### `POST /api/workspaces/{target_workspace_slug}/vault/imports/{job_id}/complete/` (migration)

Checks target admin permission and that staged upload belongs to this pending job; queues asynchronous integrity validation and restore. Returns `202 Accepted`. A completion call is idempotent; repeated calls return the existing job state.

### `POST /api/vault/imports/{job_id}/complete/` (clone)

Checks that the caller initiated the pending clone job and remains allowed to create a workspace, verifies staged upload ownership, then queues validation and restore. The new workspace is created only after archive validation; the caller becomes its admin. The call is idempotent.

### `GET /api/workspaces/{workspace_slug}/vault/imports/{job_id}/`

Returns target-scoped status, progress, and a safe compatibility/integrity/failure result. Failed results may identify missing asset references and affected record references but do not include content or secrets.

### `GET /api/vault/imports/{job_id}/`

For clone jobs that have not yet created a target workspace, only the initiating user may read status. After creation, target workspace membership/admin policy applies.

## Common job response fields

`id`, `status`, `progress`, `created_at`, `started_at`, `finished_at`, `error_code`, and safe `error_detail`. Supported states are `queued`, `processing`, `completed`, and `failed`. A completed export additionally has `archive_size`, `expires_at`, and a download-link route. A completed import has `target_workspace` and restored entity counts.

## Webhook event

Workspace webhooks with the export-completed subscription enabled receive the existing signed delivery format with event name `workspace.export.completed`, workspace ID, export job ID, archive schema version, completion timestamp, and archive size. It contains no download URL, archive key, member list, or credentials. Delivery follows the existing Celery retry/logging behavior.

## Error codes

| HTTP | Code | Meaning |
|---|---|---|
| 400 | `invalid_request` | Invalid schedule, destination, mode, or upload metadata |
| 400 | `unsafe_source_url` | Source/endpoint violates HTTPS or safe-address policy |
| 400 | `invalid_archive` | Malformed, incomplete, undecryptable, or digest-mismatched archive |
| 400 | `unsupported_schema` | Schema or declarative transform version is unsupported |
| 403 | `forbidden` | Caller lacks required membership/admin role |
| 404 | `not_found` | Job/configuration absent or not in the requested workspace |
| 409 | `export_in_progress` | A manual export is already queued or processing |
| 409 | `import_conflict` | Preserved migration ID conflicts with a different workspace record |
| 413 | `archive_too_large` | Upload or remote archive exceeds configured limits |
| 502 | `destination_delivery_failed` | Customer destination rejected or could not accept the archive |
