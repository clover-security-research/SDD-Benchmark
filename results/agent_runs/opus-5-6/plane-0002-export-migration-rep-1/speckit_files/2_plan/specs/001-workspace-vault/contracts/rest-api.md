# Contract: REST API

Base path: `/api/workspaces/<slug>/`. JSON, session authentication only. Trailing slashes are optional. Lists use the repository's cursor pagination.

## Rules for every endpoint

1. If `FEATURE_VAULT` is off or Vault is not configured, the response is `404`.
2. Signed-out callers receive `401`.
3. The caller must be an active **admin** of `<slug>` now, read from the primary database. Otherwise the response is the same `403`, before any job is looked up, whether or not the workspace or job exists.
4. Records are looked up within `<slug>`. A job of another workspace returns `404`.
5. Accepted and refused actions are audited. Each user is limited to 60 Vault requests a minute.
6. Responses carry `Cache-Control: no-store`.

Errors have the form `{"error": "<message>", "code": "<code>"}` and never contain internal addresses, storage keys or remote response bodies.

## Exports

| Method and path | Purpose |
|---|---|
| `POST exports` | Start a manual export |
| `GET exports` | List manual and scheduled exports |
| `GET exports/<job_id>` | Status |
| `GET exports/<job_id>/download` | `302` to a new link, valid for 10 minutes |
| `DELETE exports/<job_id>` | Delete the archive before it expires |

`POST exports`

```json
{ "acknowledge_full_export": true, "transferable": false }
```

`acknowledge_full_export` must be `true`, confirming that private pages and projects are included. Response `202`:

```json
{ "job_id": "uuid", "status": "queued", "transfer_secret": "plane-ts-…" }
```

`transfer_secret` appears only when `transferable` is true, and only here. If an export is in progress, the response is `409 export_in_progress` with its `job_id`.

`GET exports/<job_id>`

```json
{
  "job_id": "uuid", "trigger": "manual", "status": "completed", "progress": 100,
  "reason": null, "initiated_by": "uuid", "created_at": "…", "started_at": "…",
  "completed_at": "…", "expires_at": "…", "size_bytes": 123, "transferable": false,
  "counts": { "issue": 100 }, "warnings": [], "deliveries": []
}
```

`status` is `queued`, `running`, `completed`, `failed` or `skipped`. No storage key or link is included.

`download` returns `409 export_not_ready` before completion and `410 export_expired` after removal. To resume, request it again and continue with a `Range` header on the new link.

## Schedules and destinations

| Method and path | Purpose |
|---|---|
| `POST backups`, `GET backups` | Create, list schedules |
| `GET`, `PATCH`, `DELETE backups/<id>` | View, change or pause, delete |
| `POST backup-destinations`, `GET backup-destinations` | Create, list |
| `GET`, `PATCH`, `DELETE backup-destinations/<id>` | View, change, delete |
| `POST backup-destinations/<id>/test` | Write and remove a small test object, or send a signed test request |
| `POST backup-destinations/<id>/confirm` | Take responsibility for a paused destination |

`POST backups`

```json
{
  "frequency": "daily", "hour": 2, "minute": 0, "weekday": null, "day_of_month": null,
  "retention_days": 30, "destination_id": "uuid", "transferable": false, "is_active": true
}
```

`frequency` is `hourly`, `daily`, `weekly` or `monthly`. Day 29 to 31 runs on the last day of shorter months. `retention_days` is 1 to 365. The response adds `next_run_at` and the workspace's `timezone`.

`POST backup-destinations`

```json
{
  "name": "Offsite", "type": "s3_compatible", "endpoint_url": "https://storage.example.com",
  "bucket": "backups", "region": "auto", "prefix": "plane/",
  "credentials": { "access_key_id": "…", "secret_access_key": "…" }
}
```

| `type` | Address | Credentials |
|---|---|---|
| `s3` | Derived from `region` | Access key pair |
| `gcs` | Fixed | HMAC key pair |
| `s3_compatible` | `endpoint_url` | Access key pair |
| `https` | `endpoint_url` | Optional `bearer_token` |

Credentials are write-only; responses contain only `has_credentials`. Changing type, address, bucket or region without new credentials returns `400 credentials_required`. An `https` destination returns `signing_secret` once, on creation. A refused address returns `400 address_not_allowed` with a general message.

## Imports

| Method and path | Purpose |
|---|---|
| `POST imports/uploads` | Start an upload: `{ "size": 123 }` returns `upload_id`, `part_size` and `part_count` |
| `POST imports/uploads/<upload_id>/parts` | Links for up to 100 part numbers |
| `POST imports/uploads/<upload_id>/complete` | Finish, with each part's ETag |
| `POST imports` | Start an import |
| `GET imports`, `GET imports/<id>` | List, status and report |
| `POST imports/<id>/confirm` | Confirm the reviewed import |
| `POST imports/<id>/cancel` | Cancel before writing is committed |

`POST imports`

```json
{
  "archive_url": "https://files.example.com/acme.plane",
  "target_workspace": "acme-copy", "mode": "clone",
  "workspace_name": "Acme copy", "transfer_secret": null
}
```

Exactly one of `archive_url`, `upload_id` or `export_id` is required. The workspace in the path grants no rights over the target:

| Check | Clone | Migrate |
|---|---|---|
| Target rights | May create workspaces on this instance | Active admin of the target |
| Target address | Must be valid and unused: `409 slug_taken` | Must exist |
| `target_workspace` the caller cannot administer | – | `403`, the same whether or not it exists |

Response `202` with `import_id`. The request also returns `409 import_in_progress` for a target that already has one, and `429` with `Retry-After` beyond 10 `archive_url` imports an hour per workspace or user. Rights over the archive (current admin of a proven source, or its transfer secret) are checked once it is verified. Failure is reported as `archive_not_authorized`.

**Visibility**: the initiator while still an admin of the path workspace; for a migration, also admins of the target. After a clone, its report is available under the new workspace.

`status`: `queued`, `fetching`, `verifying`, `analyzing`, `awaiting_review`, `importing`, `completed`, `failed`, `cancelled`.

At `awaiting_review`, the response includes `review`:

```json
{
  "review_version": "opaque",
  "source": { "name": "Acme", "proven": true },
  "counts": { "issue": 100 },
  "conflicts": { "kept_in_target": 3, "deleted_in_target": 2 },
  "people": [
    { "ref": "uuid", "email": "a@example.com", "display_name": "A", "role": 20, "outcome": "invite" }
  ],
  "warnings": [], "transforms": { "issue": 2 }
}
```

`outcome` is `already_member`, `add` or `invite`. `add` appears only for people who already share a proven source workspace. Whether an email has an account is never shown.

`POST imports/<id>/confirm`

```json
{
  "review_version": "opaque", "include_members": true, "excluded_people": ["uuid"],
  "confirmed_admins": ["uuid"], "restore_deleted": false
}
```

People with admin rights who are not in `confirmed_admins` are given the member role instead. A changed review returns `409 review_changed`. Rights are checked here, again immediately before writing, and again before commit.

`report`, once finished, contains per-type `expected`, `created`, `skipped`; reasons for each skipped item; pending people and content; and a count of private pages awaiting their owner.

**Failure codes**: `archive_not_authorized`, `archive_invalid`, `archive_too_large`, `unsupported_version`, `invalid_transform`, `transform_limit_exceeded`, `fetch_failed`, `address_not_allowed`, `identifier_conflict` (suggests cloning and gives no location), `slug_taken`, `permission_lost`, `review_expired`, `worker_lost`, `internal_error`.

## Settings, usage and audit

| Method and path | Purpose |
|---|---|
| `GET vault` | Recovery status, storage used, active alerts |
| `PATCH vault` | `{ "recovery_enabled": false, "acknowledge_permanent_loss": true }` |
| `GET vault/audit-events` | Read-only history, with filters for action, person, outcome and date |

## Instance administration

Base path `/api/instances/vault/`, instance admins only.

| Method and path | Purpose |
|---|---|
| `POST recovery-requests` | `{ "archive_id": "uuid", "reason": "…" }` |
| `GET recovery-requests` | List |
| `POST recovery-requests/<id>/approve`, `/reject` | By a **different** instance admin |

An approval is valid for 24 hours and one use. `GET /api/instances/` gains `config.is_vault_enabled`.
