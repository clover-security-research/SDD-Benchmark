# Contract: Vault HTTP API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Base path: `/api/workspaces/{slug}/vault/`. This is mounted under the same app API prefix as the existing exporter (`plane/urls.py`: `api/` → `plane.app.urls`), and is defined in `plane/app/urls/vault.py`.

All endpoints return 404 when `VAULT_ENABLED` is off (R-06). All endpoints require an authenticated session or API token. Anonymous callers receive 401 with a sign-in redirect hint in the body (spec US1 scenario 4).

## Authorization matrix

| Action | Workspace admin | Requester (non-admin) | Member / Guest | Anonymous |
|---|---|---|---|---|
| Start manual export | ✔ | — | ✘ 403 | ✘ 401 |
| Read export status (own jobs, admin: all) | ✔ | own only | ✘ 403 | ✘ 401 |
| Download archive (new link) | ✔ | ✔ (the requester of that job) | ✘ 403 | ✘ 401 |
| Manage schedule and destinations | ✔ | — | ✘ 403 | ✘ 401 |
| Read backup status (admin) | ✔ | — | ✘ 403 | ✘ 401 |
| Start clone or migrate import | ✔ (migrate: target admin, FR-026) | — | ✘ 403 | ✘ 401 |
| Read activity log | ✔ | — | ✘ 403 | ✘ 401 |

Authorization is always checked against the workspace in the URL, never against a workspace named in an archive (FR-037). Refusals of download attempts are logged (FR-008).

Refusals do not reveal the archive: a non-admin's download request returns 403 with a generic body, and the response does not include the job's size, status or key identifiers.

## Endpoints

### Exports

**POST `/api/workspaces/{slug}/vault/exports/`** — start a manual export.
- Request: `{}`
- `202 Accepted`: `{ "id": "<uuid>", "status": "running", "kind": "manual" }`
- `409 Conflict`: `{ "error": "export_already_running", "message": "An export is already running for this workspace." }` (FR-003)
- The request does not block the workspace (US1 scenario 1). The job runs in the Celery queue.

**GET `/api/workspaces/{slug}/vault/exports/?per_page=<n>&cursor=<c>`** — list export jobs (paginated, same pattern as the existing exporter view).
- Each item: `id`, `kind`, `status`, `started_at`, `finished_at`, `size_bytes`, `entity_counts`, `failure_reason`, `requested_by`.
- **Never** includes a download link, a storage key, or the workspace key (FR-007).

**GET `/api/workspaces/{slug}/vault/exports/{job_id}/`** — job status. Same fields as the list item.

**POST `/api/workspaces/{slug}/vault/exports/{job_id}/download-links/`** — mint a new download link for a completed job (FR-006, FR-007).
- Authorized as in the matrix above. Requires `status = completed`.
- `200 OK`: `{ "url": "<presigned https URL>", "expires_at": "<ISO-8601, now + 10 minutes>" }`
- `403`: `{ "error": "forbidden" }` — generic, no job detail.
- `409`: `{ "error": "not_ready" }` when the job is not completed.
- `410 Gone`: `{ "error": "job_expired" }` when the job is no longer valid for resume (its archive was removed by retention or the workspace was archived).
- Every attempt (success or refusal) writes a `download_attempt` activity entry (FR-008). The link is not written to the activity entry.
- Each call mints a new link. Nothing is stored (R-05).

**POST `/api/workspaces/{slug}/vault/exports/{job_id}/workspace-key/`** — one-time handover of the workspace key (R-14).
- Authorized to the requester of a completed job, or to an admin of the workspace.
- `200 OK`: `{ "workspace_key": "<encoded KEK>" }`. The key is returned once; the server then clears its handover slot, and later calls return `410 Gone` with `{ "error": "key_already_handed_over" }`.
- The key is never included in any status, list, webhook, or activity response.

### Schedules and destinations

**GET `/api/workspaces/{slug}/vault/backup-schedule/`** — current schedule, last-run summary (admin).

**PUT `/api/workspaces/{slug}/vault/backup-schedule/`** — create or replace the schedule (admin).
- Request: `{ "cron_expression": "0 2 * * *", "retention_days": 30, "destination_id": "<uuid or null>", "is_active": true }`
- Validation: cron format (data-model.md); `retention_days` 1–365.
- `200 OK` with the saved schedule. The destination is verified on save when one is set (FR-017).
- `400`: `{ "error": "invalid_cron" | "invalid_retention" | "destination_unreachable" | "destination_refused" | "egress_blocked", "message": "<reason>" }`. `egress_blocked` gives the reason category only, not the resolved address (FR-027).

**GET `/api/workspaces/{slug}/vault/backup-runs/?per_page=&cursor=`** — run history (admin). Each item: `status`, `attempts`, `started_at`, `finished_at`, `size_bytes`, `failure_reason`. SC-008 requires these to determine outcome within one minute.

**POST `/api/workspaces/{slug}/vault/destinations/`** — create a destination (admin).
- Request: `{ "type": "s3_compatible" | "gcs" | "https", "endpoint": "<https URL>", "bucket": "<name or null>", "credential": { ... } }`
- `201 Created`: `{ "id", "type", "endpoint", "bucket", "verified_at", "credential_set": true }`. The credential is never returned.
- `400` with the same error codes as the schedule.

**PATCH `/api/workspaces/{slug}/vault/destinations/{id}/`** — update (admin). A `credential` in the body replaces the stored one; the response shows only `credential_set: true`.

**DELETE `/api/workspaces/{slug}/vault/destinations/{id}/`** — delete (admin). Refused while a schedule references it unless `?detach=true`.

### Imports

**POST `/api/workspaces/{slug}/vault/imports/`** — start an import (admin of target; FR-023, FR-026).
- Multipart upload: `archive` (file), `mode` (`clone` | `migrate`), `new_workspace_name` (clone only), `key` (clone only, the one-time KEK; may be omitted when the platform support path is used).
- Or JSON: `{ "source": "url", "url": "<https URL>", "mode": "clone" | "migrate", ... }` (restore-from-URL, R-13).
- `202 Accepted`: `{ "id", "status": "validating" }`
- `400`: `{ "error": "invalid_archive" | "hash_mismatch" | "decryption_failed" | "invalid_directive" | "custom_roles_unsupported" | "identifier_conflict" | "url_refused", "message": "<reason>", "conflicts": <n optional> }`. Each refusal happens before any write (FR-025, FR-034, SC-004).
- `403`: not an admin of the target (migrate) or not allowed the key (clone).
- `429`: `{ "error": "rate_limited" }` for URL imports over 10 per workspace per hour.

**GET `/api/workspaces/{slug}/vault/imports/{id}/`** — status, `failure_reason`, `member_summary`, `conflict_summary`.

### Activity

**GET `/api/workspaces/{slug}/vault/activity/?per_page=&cursor=`** — list activity entries (admin). Only the fields in `VaultActivityLog` are returned.

## Error format

All errors use `{ "error": "<stable_code>", "message": "<human-readable reason>" }`. Messages never include keys, credentials, resolved IP addresses, or links.

## Compatibility

- New endpoints only; no existing endpoint changes.
- The webhook change (`contracts/webhook-events.md`) is additive.
