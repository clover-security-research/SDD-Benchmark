# Contract: Vault HTTP API

## Conventions

- Session API: `/api/…`. Token API: `/api/v1/…` with `X-Api-Key`, exports only (research D15).
- `W` = `/api/workspaces/{slug}/vault`. Every `W` route requires a **current admin** of that workspace.
- Lists use the existing `cursor` and `per_page` pagination.
- Errors: `{ "error": "<text>", "code": "<code>" }`.

| Status | When |
|---|---|
| 401 | Not signed in |
| 403 | Not an admin, or not a member, or no such workspace: same body for all |
| 404 `not_found` | Object missing or in another workspace |
| 404 `vault_unavailable` | Switch is off (told to admins only) |
| 409 | State conflict |
| 410 `archive_unavailable` | Expired or deleted |
| 429 `rate_limited` | With `Retry-After` |

Never present in any response: storage keys, stored links, credentials, full import addresses, exception text.

## Exports

| Method and path | Result |
|---|---|
| `POST W/exports/` | 202 with the job. If a manual export is in progress: 200 with that job and `"already_running": true` |
| `GET W/exports/` | Manual and scheduled jobs. Filter: `trigger` |
| `GET W/exports/{id}/` | One job |
| `POST W/exports/{id}/download/` | `{ "url", "expires_at", "file_name" }`, valid 10 minutes, `Cache-Control: no-store`. New link every time |
| `DELETE W/exports/{id}/archive/` | 202; no further links are issued from this moment |
| `POST W/exports/{id}/transfer-keys/` | 201 `{ "id", "transfer_key" }`, shown once, `no-store` |

`POST W/exports/` requires `{ "acknowledged_private_content": true }`, else 400 `acknowledgement_required`.

The link accepts `Range` requests. To resume after expiry, request a new link.

```json
{
  "id": "…", "trigger": "manual", "status": "completed", "phase": null, "progress": 100,
  "size_bytes": 104857600, "record_counts": { "issue": 1200 }, "warnings": [],
  "failure_code": null, "initiated_by": "…", "schedule": null,
  "created_at": "…", "started_at": "…", "finished_at": "…", "expires_at": "…",
  "can_download": true
}
```

`failure_code`: `storage_error`, `worker_stopped`, `no_worker`, `size_limit`, `verification_failed`, `internal`.

**Token API**: the same behaviour for `POST` and `GET /api/v1/workspaces/{slug}/vault/exports/`, `GET …/{id}/` and `POST …/{id}/download/`.

## Schedules

| Method and path | Notes |
|---|---|
| `GET`, `POST W/schedules/` | 409 `schedule_limit` for a sixth |
| `GET`, `PATCH`, `DELETE W/schedules/{id}/` | `is_active` pauses and resumes. Existing archives keep their expiry after deletion |
| `POST W/schedules/{id}/transfer-keys/` | Opens archives produced from now on |
| `DELETE W/transfer-keys/{id}/` | Stops use for future archives |

Body: `name`, `frequency`, `minute`, `hour`, `weekday`, `day_of_month`, `timezone`, `retention_days`, `destination`, `acknowledged_private_content`.

## Destinations

| Method and path | Notes |
|---|---|
| `GET`, `POST W/destinations/` | Tested before saving |
| `GET`, `PATCH`, `DELETE W/destinations/{id}/` | An address change without credentials: 400 `credentials_required` |
| `POST W/destinations/{id}/test/` | `{ "ok": false, "code": "…" }` |
| `POST W/destinations/{id}/confirm/` | Confirms and releases held deliveries |
| `GET W/deliveries/` | With attempts |

| Type | Address | Credentials |
|---|---|---|
| `s3` | `region`, `bucket`, `prefix` | `access_key_id`, `secret_access_key` |
| `gcs` | `bucket`, `prefix` | HMAC `access_key_id`, `secret_access_key` |
| `s3_compatible` | `endpoint`, `region`, `bucket`, `prefix` | as `s3` |
| `https` | `url` | `authorization` |

Test and delivery codes: `address_not_allowed` (also for unresolvable names), `connection_failed`, `tls_failed`, `access_denied`, `rejected`, `timeout`.

**HTTPS delivery request**: `PUT` with `Content-Type: application/octet-stream`, `Content-Length`, `Authorization`, `X-Plane-Vault-Archive`, `X-Plane-Vault-Digest` (SHA-256 of the file). A repeated `X-Plane-Vault-Archive` is a retry. Any 2xx is success; redirects are failures. A test sends an empty body with `X-Plane-Vault-Test: 1`.

## Imports

| Method and path | Notes |
|---|---|
| `POST /api/vault/imports/` | Clone. Needs permission to create workspaces |
| `GET /api/vault/imports/` | The caller's own Clone jobs |
| `POST`, `GET W/imports/` | Migrate into this workspace |

`B` = `/api/vault/imports/{id}` (creator only) or `W/imports/{id}`.

| Method and path | Notes |
|---|---|
| `GET B/` | Status, summary, report |
| `POST B/parts/` | `{ "numbers": [1, 2] }` → presigned POST forms, valid 1 hour, at most 100 per call |
| `POST B/uploaded/` | `{ "part_count": 12 }`. Starts validation |
| `GET B/people/` | Paginated member proposals |
| `POST B/confirm/` | See below. 409 `plan_changed` if the summary is out of date |
| `POST B/cancel/` | Allowed until writing begins |

Submit body:

```json
{
  "source": { "kind": "archive | upload | url", "archive_id": "…", "size_bytes": 1, "url": "https://…" },
  "transfer_key": "plane-tk1_…",
  "name": "Staging", "slug": "staging"
}
```

`name` and `slug` are for Clone only and follow the same rules as creating a workspace. 409 `slug_taken`; 403 `workspace_creation_disabled`; 409 `import_in_progress`.

Summary:

```json
{
  "version": 2,
  "source": { "workspace_name": "…", "created_at": "…", "format_version": "1.0" },
  "to_add": { "issue": 40 }, "conflicts": { "issue": 1160 },
  "since_deleted": { "issue": 3 }, "renamed": [{ "type": "label", "from": "Bug", "to": "Bug (imported)" }],
  "references_cleared": { "issue.state": 1 }, "skipped": [{ "type": "attachment", "name": "x.bin", "code": "type_not_allowed" }],
  "people": { "total": 200, "can_invite": 180, "roles_reduced": 2 }, "warnings": []
}
```

Confirm body:

```json
{
  "summary_version": 2,
  "conflict_policy": "keep",
  "restore_deleted": false,
  "people": [{ "id": "…", "decision": "invite", "role": 15, "admin_role_confirmed": false }]
}
```

`failure_code`: `archive_not_openable`, `archive_invalid`, `unsupported_version`, `limit_exceeded`, `adjustment_invalid` (with `item`), `identifiers_unavailable`, `fetch_failed`, `address_not_allowed`, `permission_lost`, `slug_taken`, `worker_stopped`, `internal`.

- `archive_not_openable` covers a missing key, a wrong key and an altered archive, so the response does not help someone guess which applies.
- `identifiers_unavailable` always carries the text "This archive can't be merged into this workspace. Import it as a new workspace instead."

## History

`GET W/audit/`: filters `action`, `outcome`, `actor`, `from`, `to`. Read-only.

## Recovery

| Method and path | Who |
|---|---|
| `GET`, `POST /api/instances/vault/recovery-requests/` | Instance admin |
| `POST …/{id}/approve/`, `POST …/{id}/reject/` | Instance admin; two different approvers |
| `GET …/{id}/capsule/` | Instance admin, after approval: sealed shares only |
| `POST …/{id}/shares/` | Instance admin: re-sealed shares from custodians |
| `GET W/recovery-requests/`, `POST W/recovery-requests/{id}/confirm/` | Workspace admin; returns the transfer key once |

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `GET /api/instances/` | `config.is_vault_enabled` |
| Webhook endpoints | `vault_export` readable and writable |
| Invitation lists (session and token API) | No `token` or `invite_link` for invitations created by an import |
| Accepting such an invitation | 403 `email_not_verified` without the emailed token or a verified email |
| Notification list and unread counts | Include `entity_name = "vault"` |
| Work item, comment and page detail | `is_imported` |
| `DELETE /api/workspaces/{slug}/` | Also enqueues the Vault purge |
