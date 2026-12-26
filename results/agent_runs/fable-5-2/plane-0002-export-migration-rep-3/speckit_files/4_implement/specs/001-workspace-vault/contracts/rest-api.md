# Contract: Vault REST API

Internal web-app API, served by `plane.app` under the `/api/` prefix with session authentication, like the rest of the web app's endpoints. Not part of the public `/api/v1/` API in this release.

## Conventions for every endpoint

| Condition | Response |
|---|---|
| Feature switch off (or key-encryption secret not configured) | `404`, same body as an unknown route |
| Not signed in | `401` |
| Workspace-scoped route, caller is not an active **admin** (role 20) of `{slug}` | `403` `{"error": "You don't have the required permissions."}` — identical for members, guests and non-members; no job detail |
| Resource id not found **in the URL workspace** (including ids that exist in another workspace) | `404` `{"error": "Not found"}` — indistinguishable from a non-existent id |
| Validation failure | `400` `{"error": <message>, "code": <stable code>, "bounds": {…}?}` |
| Throttled | `429` |

- Responses carry `Cache-Control: no-store`.
- No response contains a storage key, storage location, multipart id, credential, key material or transfer secret, except the two explicitly marked **one-time** fields below.
- Secrets are accepted only in JSON request bodies — never in a path or query string.
- List endpoints use the repository's cursor pagination (`per_page`, `cursor`).

## Shared objects

**ExportJob**

```json
{
  "id": "uuid",
  "trigger": "manual | scheduled",
  "status": "queued | running | completed | failed | skipped",
  "failure_code": "",
  "initiated_by": "uuid | null",
  "created_at": "datetime", "started_at": "datetime | null", "completed_at": "datetime | null",
  "progress": {"entities": {"work_items": 1200}, "warnings": {"file_missing": 0}},
  "archive": {"available": true, "size_bytes": 123, "format_version": 1, "expires_at": "datetime"},
  "delivery": {"status": "pending | delivering | delivered | failed", "attempts": 1,
               "error_code": "", "http_status": null, "delivered_at": null}
}
```

`archive` is `null` until finalized; `delivery` is `null` when no destination applies.

**ImportJob**

```json
{
  "id": "uuid",
  "mode": "clone | migrate",
  "status": "queued | fetching | verifying | validating | writing | completed | failed | cancelled",
  "failure_code": "",
  "initiated_by": "uuid",
  "target_workspace": {"id": "uuid", "slug": "string"},
  "source": {"type": "upload | url | archive", "host": "example.com"},
  "source_format_version": 1,
  "created_at": "datetime", "started_at": "datetime | null", "completed_at": "datetime | null",
  "report": {
    "entities": {"work_items": {"imported": 10, "skipped": 1, "rejected": 0}},
    "reasons": [{"entity": "roles", "code": "unsupported", "count": 2}],
    "invitations_created": 4,
    "authors_reassigned": [{"display_name": "Ada", "records": 12}]
  }
}
```

`target_workspace` is `null` for a clone that has not completed. `source.host` is present for `url` sources only; the full URL is never returned.

## Export

| Method & path | Purpose | Success | Notable errors |
|---|---|---|---|
| `POST /api/workspaces/{slug}/vault/exports/` | Start a manual export | `202` ExportJob | `409` `{"code": "export_in_progress"}` when one is queued or running |
| `GET /api/workspaces/{slug}/vault/exports/?trigger=` | Export and backup history | `200` page of ExportJob | |
| `GET /api/workspaces/{slug}/vault/exports/{job_id}/` | Status | `200` ExportJob | `404` |
| `POST /api/workspaces/{slug}/vault/exports/{job_id}/download-link/` | Issue a download link | `200` `{"url": "...", "expires_at": "datetime"}` (**one-time field**; `expires_at` ≤ now + 10 min) | `404`; `409` `{"code": "archive_unavailable"}` if not finalized, expired or purged |

Each call to `download-link` returns a newly generated link; links are not stored and are not returned by any other endpoint. The link supports HTTP range requests.

## Backup schedule and destination

| Method & path | Purpose | Success | Notable errors |
|---|---|---|---|
| `GET /api/workspaces/{slug}/vault/schedule/` | Read schedule (with masked destination) | `200` Schedule, or `204` when none | |
| `PUT /api/workspaces/{slug}/vault/schedule/` | Create or replace | `200` Schedule | `400` `invalid_recurrence` / `invalid_retention` with `bounds` |
| `PATCH /api/workspaces/{slug}/vault/schedule/` | Change fields, pause/resume (`is_enabled`) | `200` Schedule | as above |
| `DELETE /api/workspaces/{slug}/vault/schedule/` | Remove schedule and destination | `204` | |
| `PUT /api/workspaces/{slug}/vault/schedule/destination/` | Attach or replace the destination | `200` Destination | `400` `destination_not_allowed` (guard refusal; no detail about what the address returned), `invalid_destination` |
| `DELETE /api/workspaces/{slug}/vault/schedule/destination/` | Detach | `204` | |
| `POST /api/workspaces/{slug}/vault/schedule/destination/test/` | Re-run the guard and a small probe | `200` `{"ok": true}` or `{"ok": false, "error_code": "...", "http_status": 403}` | |

**Schedule**

```json
{
  "frequency": "hourly | daily | weekly", "interval": 1,
  "at_hour": 2, "at_minute": 0, "day_of_week": null,
  "retention_days": 30, "is_enabled": true,
  "next_run_at": "datetime", "last_run_at": "datetime | null",
  "destination": { }
}
```

**Destination** (response)

```json
{"type": "s3", "endpoint_url": "https://s3.example.com", "region": "", "bucket": "backups", "prefix": "plane/",
 "credential_hint": "••••ABCD", "has_credentials": true, "last_validated_at": "datetime"}
```

**Destination** (request) — `type` plus, for `s3`: `endpoint_url` or `region`, `bucket`, `prefix?`, `access_key_id`, `secret_access_key`; for `https`: `endpoint_url`, `bearer_token?`. Credential fields are write-only; omitting them on an update keeps the stored ones.

## Encryption and transfer secret

| Method & path | Purpose | Success |
|---|---|---|
| `GET /api/workspaces/{slug}/vault/encryption/` | Key status | `200` `{"key_version": 3, "transfer_secret_issued_at": "datetime | null", "transfer_secret_issued_by": "uuid | null"}` |
| `POST /api/workspaces/{slug}/vault/transfer-secret/` | Rotate the workspace key and issue its transfer secret | `201` `{"transfer_secret": "plvts1_…", "key_version": 4, "applies_to_archives_created_after": "datetime"}` (**one-time field**) |

The transfer secret cannot be retrieved again. The request body must include `{"confirm": true}`.

## Staged uploads (user-scoped)

Available to a signed-in user who is an admin of at least one workspace or is permitted to create workspaces. Only the owner can address an upload; anyone else gets `404`.

| Method & path | Purpose | Success | Notable errors |
|---|---|---|---|
| `POST /api/vault/uploads/` | Begin; body `{"size": bytes}` | `201` `{"id": "uuid", "part_size": 16777216, "part_count": 12, "expires_at": "datetime"}` | `400` `too_large` with `bounds` |
| `POST /api/vault/uploads/{id}/parts/` | Presign part URLs; body `{"part_numbers": [1,2,3]}` (≤ 50 per call) | `200` `{"parts": [{"part_number": 1, "url": "...", "expires_at": "datetime"}]}` | |
| `POST /api/vault/uploads/{id}/complete/` | Finish; body `{"parts": [{"part_number": 1, "etag": "..."}]}` | `200` `{"id": "uuid", "status": "completed", "size_bytes": 123}` | `400` `part_mismatch`, `too_large` |
| `DELETE /api/vault/uploads/{id}/` | Abort | `204` | |

## Import: migrate (workspace-scoped)

| Method & path | Purpose | Success | Notable errors |
|---|---|---|---|
| `POST /api/workspaces/{slug}/vault/imports/` | Start a migrate import into `{slug}` | `202` ImportJob | `400` `invalid_source`; `409` `import_in_progress`; `409` `acknowledgement_required` (target has content and the flag is missing); `429` for `url` sources over the limit |
| `GET /api/workspaces/{slug}/vault/imports/` | History | `200` page of ImportJob | |
| `GET /api/workspaces/{slug}/vault/imports/{job_id}/` | Status and report | `200` ImportJob | `404` |
| `POST /api/workspaces/{slug}/vault/imports/{job_id}/cancel/` | Cancel before writing begins | `200` ImportJob | `409` `not_cancellable` |

Request body:

```json
{
  "source": {"type": "upload", "upload_id": "uuid"},
  "transfer_secret": "plvts1_… (optional)",
  "acknowledge_existing_content": false
}
```

`source` alternatives: `{"type": "url", "url": "https://…"}` or `{"type": "archive", "export_job_id": "uuid"}`. An `archive` source is resolved only among workspaces where the caller is currently an admin; otherwise `400 invalid_source`. A `url` that fails the outbound guard at request time is refused with `400 source_not_allowed`; failures found later appear as the job's `failure_code`.

## Import: clone (user-scoped)

| Method & path | Purpose | Success | Notable errors |
|---|---|---|---|
| `POST /api/vault/clones/` | Clone an archive into a new workspace | `202` ImportJob | `403` when workspace creation is disabled for the caller; `409` `slug_taken`; `400` name/slug validation as for workspace creation; `429` |
| `GET /api/vault/clones/` | The caller's clone jobs | `200` page of ImportJob | |
| `GET /api/vault/clones/{job_id}/` | Status and report | `200` ImportJob | `404` for anyone but the initiator |
| `POST /api/vault/clones/{job_id}/cancel/` | Cancel before writing begins | `200` ImportJob | `409` `not_cancellable` |

Request body: `{"name": "…", "slug": "…", "source": {…}, "transfer_secret": "… (optional)"}`.

A completed clone's job is also visible to the new workspace's admins under `/api/workspaces/{new-slug}/vault/imports/`.

## Audit trail

| Method & path | Purpose | Success |
|---|---|---|
| `GET /api/workspaces/{slug}/vault/audit/?action=` | Vault audit records for the workspace | `200` page of `{"id", "action", "actor", "export_job", "import_job", "ip_address", "created_at", "occurrences", "last_seen_at", "metadata"}` |

## Existing endpoints that change

| Endpoint | Change |
|---|---|
| `GET /api/instances/` (instance config) | `config.is_workspace_vault_enabled: boolean` |
| Workspace webhook create/update/read | new boolean field `vault` |

## Throttles

| Scope | Limit | Applies to |
|---|---|---|
| `vault_restore_url_workspace` | 5 / hour per target workspace | `POST …/vault/imports/` with a `url` source |
| `vault_restore_url_user` | 5 / hour per user | `POST …/vault/imports/` and `POST /api/vault/clones/` with a `url` source |
| `vault_link` | 30 / hour per user and job | `download-link` |
| `vault_transfer_secret` | 5 / day per workspace | `transfer-secret` |

## Authorization matrix (contract tests assert every cell)

| Caller | Workspace-scoped Vault endpoints | Own uploads / clones | Other users' uploads / clones |
|---|---|---|---|
| Admin of `{slug}` | allowed; ids from other workspaces → `404` | allowed | `404` |
| Member or guest of `{slug}` | `403` | allowed if permitted to create workspaces | `404` |
| Signed-in, not a member of `{slug}` | `403` | as above | `404` |
| Not signed in | `401` | `401` | `401` |
| Anyone, feature off | `404` | `404` | `404` |
