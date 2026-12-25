# Contract: Vault REST API (web-app API, session-authenticated)

**Base**: `/api/workspaces/<slug>/vault/` — routes in `apps/api/plane/app/urls/vault.py`, handlers in `apps/api/plane/app/views/vault/`.

Not exposed on the API-key API (`/api/v1/`) in v1 (research R2).

## Rules that apply to every endpoint

| Rule | Behaviour |
|---|---|
| Feature switch (FR-004) | If Vault is not enabled for the instance/workspace: **404**, identical to an unknown route. Evaluated before authentication details are revealed and before the role check. |
| Authentication | Session cookie + CSRF, as for the rest of `/api/`. Unauthenticated → 401. |
| Role (FR-001, FR-003) | Caller must *currently* be an active workspace **admin** (role 20) of `<slug>`. Members, guests, non-members → **403** `{"error": "You don't have the required permissions."}` with no other content. |
| Scoping (FR-002) | Any `<id>` that does not belong to `<slug>` → **404** `{"error": "Not found"}`; identical body and status whether the id exists elsewhere or not. |
| Secrets (FR-013, FR-015, FR-018, FR-023) | No response contains a storage key, bucket, signed URL, credential, passphrase or key material, with the single exception of `url` in the download response. |
| Errors from outbound operations (FR-028) | Only a `category` from the closed lists in [data-model.md](../data-model.md); never remote response content. |
| Caching | All responses: `Cache-Control: no-store`. |
| Rate limits | 429 with `Retry-After`. Defaults: export starts 6/h, import starts 5/h, unlock attempts 10/h, download-link issues 30/h — per workspace. |
| Audit | Mutating calls and download-link issues write a `VaultAuditEntry` (success, failure and refused outcomes). |

Timestamps are ISO-8601 UTC. Lists use the existing cursor pagination (`per_page`, `cursor`).

---

## Capability

### `GET /vault/`

Returns what the UI needs to render the section.

```json
{
  "enabled": true,
  "limits": {
    "max_running_jobs": 2,
    "manual_export_retention_days": 7,
    "min_schedule_interval_hours": 1,
    "retention_days": {"min": 1, "max": 365, "default": 30},
    "max_upload_bytes": 53687091200
  },
  "recovery": {"instance_enabled": false, "workspace_enabled": true},
  "internal_destinations_permitted": false
}
```

---

## Exports (US1)

### `POST /vault/exports/` — start a manual export

Request:

```json
{ "passphrase": "optional transfer passphrase" }
```

- `passphrase` (optional): must pass the strength rule (zxcvbn score ≥ 3, length ≥ 12) → else 400 `{"error": "passphrase_too_weak"}`. Used in-request to derive a public key; not stored, queued or logged.

Responses:

- **202** — job representation (below), `status: "queued"`.
- **409** `{"error": "export_in_progress"}` — a manual export is already queued/running (atomic; of N simultaneous requests exactly one gets 202).
- **429** `{"error": "job_limit_reached"}` — combined running-job limit or start rate limit.

### `GET /vault/exports/` — history (manual and scheduled)

Query: `trigger=manual|scheduled` (optional), pagination. Returns job representations.

### `GET /vault/exports/<id>/` — status

Job representation:

```json
{
  "id": "…",
  "trigger": "manual",
  "status": "completed",
  "progress": {"phase": "attachments", "records_done": 120394, "attachments_done": 812, "bytes_written": 734003200},
  "initiated_by": {"id": "…", "display_name": "…"},
  "started_at": "…",
  "finished_at": "…",
  "failure_category": "",
  "has_passphrase": false,
  "archive": {
    "status": "available",
    "size_bytes": 734003200,
    "format_version": 1,
    "expires_at": "…",
    "record_counts": {"project": 12, "issue": 100000}
  },
  "delivery": {"status": "failed", "attempts": 5, "last_category": "could_not_connect"}
}
```

`archive` is `null` until the archive is fully assembled and verified. There is no `url`, `key`, `token` or location field in this representation, ever.

### `POST /vault/exports/<id>/download/` — issue a download link

- Preconditions: job belongs to `<slug>`; archive `status == "available"`.
- **200**:

```json
{ "url": "https://…", "expires_at": "…(now + 600 s)", "file_name": "<slug>-<date>.vault", "size_bytes": 734003200 }
```

- The link is created for this request, is valid ≤ 10 minutes, supports HTTP `Range`, and is not stored. Calling again yields a new link (resume after expiry).
- **404** if the job is not in this workspace; **409** `{"error": "archive_not_available"}` if assembling, failed or expired.
- Audit: `download.link_issued` (the entry does not contain the link).

---

## Backup schedule and destination (US2)

### `GET /vault/schedule/` → schedule representation or **404** `{"error": "no_schedule"}`

### `PUT /vault/schedule/` — create or replace

```json
{
  "frequency": "daily",
  "interval": 1,
  "at_time": "02:00",
  "weekdays": [],
  "timezone": "UTC",
  "retention_days": 30,
  "is_paused": false,
  "passphrase": "optional; write-only"
}
```

- **400** `{"error": "interval_too_short", "minimum_hours": 1}` for anything more frequent than hourly; **400** for retention outside 1–365.
- Representation returned:

```json
{
  "frequency": "daily", "interval": 1, "at_time": "02:00", "weekdays": [], "timezone": "UTC",
  "retention_days": 30, "is_paused": false, "has_passphrase": true,
  "next_run_at": "…", "last_run_at": "…",
  "destination": { "…": "see below, or null" }
}
```

### `PATCH /vault/schedule/` — partial change (e.g. `{"is_paused": true}`)

### `DELETE /vault/schedule/` → 204 (also removes the destination and its credentials)

### `PUT /vault/schedule/destination/` — set or replace the destination

```json
{
  "type": "s3_compatible",
  "config": {"endpoint_url": "https://storage.example.com", "bucket": "backups", "prefix": "plane/"},
  "credential_label": "backup-writer key",
  "credentials": {"access_key_id": "…", "secret_access_key": "…"}
}
```

| type | config | credentials (write-only) |
|---|---|---|
| `s3` | `region`, `bucket`, `prefix?` | `access_key_id`, `secret_access_key` |
| `s3_compatible` | `endpoint_url`, `bucket`, `prefix?`, `region?` | `access_key_id`, `secret_access_key` |
| `https` | `url`, `credential_header_name?` | `header_value?` |

- Every address is checked by the outbound safeguard before saving → **400** `{"error": "destination_refused", "category": "address_not_allowed"}` (or another category). No connection is made to a refused address.
- Omitting `credentials` on replace keeps the stored ones only if `type` and the address fields are unchanged; otherwise credentials are required again (prevents re-pointing stored credentials at a new host).
- Representation (read):

```json
{
  "type": "s3_compatible",
  "config": {"endpoint_url": "https://storage.example.com", "bucket": "backups", "prefix": "plane/"},
  "credential_label": "backup-writer key",
  "has_credentials": true,
  "last_validated_at": "…",
  "last_validation_category": "ok"
}
```

  `credentials` never appears in any response, including the response to the request that set them.

### `POST /vault/schedule/destination/test/` → `{"category": "ok" | …}`

Performs a guarded write-and-delete of a small probe object. Rate-limited.

### `DELETE /vault/schedule/destination/` → 204

### `GET /vault/backups/`

Alias of `GET /vault/exports/?trigger=scheduled` including each job's `delivery` block and attempts:

```json
"delivery": {"status": "failed", "attempts": [
  {"attempt_number": 1, "outcome": "failed", "category": "timed_out", "started_at": "…", "finished_at": "…"}
]}
```

---

## Imports (US3, US4)

### `POST /vault/import-uploads/` — begin an upload

Request `{"size_bytes": 734003200}` → **201**

```json
{ "id": "…", "part_size": 16777216, "part_count": 44, "expires_at": "…" }
```

### `POST /vault/import-uploads/<id>/parts/` — presign part uploads

Request `{"part_numbers": [1,2,3]}` → `{"parts": [{"part_number": 1, "url": "https://…", "expires_at": "…"}]}`
(These URLs permit writing one part of this quarantined object only; they are not stored.)

### `POST /vault/import-uploads/<id>/complete/`

Request `{"parts": [{"part_number": 1, "etag": "…"}]}` → `{"id": "…", "status": "received", "size_bytes": …}`

### `POST /vault/imports/` — start an import

```json
{
  "mode": "clone",
  "source": {"type": "upload", "upload_id": "…"},
  "clone": {"name": "Acme Sandbox", "slug": "acme-sandbox"},
  "invitation_mode": "review"
}
```

```json
{
  "mode": "migrate",
  "source": {"type": "link", "url": "https://files.example.com/acme.vault"},
  "invitation_mode": "none"
}
```

Authorisation is completed here, before anything is fetched, decrypted or opened (FR-032):

| mode | checks in the handler |
|---|---|
| `migrate` | caller is admin of `<slug>` (the target). There is no parameter naming a different target. |
| `clone` | caller is admin of `<slug>` (initiating workspace) **and** workspace creation is permitted on the instance **and** `slug`/`name` pass normal workspace validation **and** no workspace with that slug exists. A `clone` request can never name an existing workspace as its target. |

- `source.type == "link"`: URL must be `https`, port 443, no credentials; pre-validated by the outbound safeguard → 400 `{"error": "fetch_refused", "category": "address_not_allowed"}`. The URL is not returned by any later read.
- Responses: **202** import representation; **403** `{"error": "workspace_creation_not_allowed"}`; **409** `{"error": "name_unavailable"}` (same response whether or not the caller is a member of the existing workspace); **409** `{"error": "import_in_progress"}`; **429**.

### `GET /vault/imports/`, `GET /vault/imports/<id>/`

```json
{
  "id": "…", "mode": "clone", "status": "awaiting_unlock",
  "source": {"type": "link", "host": "files.example.com"},
  "clone": {"name": "Acme Sandbox", "slug": "acme-sandbox"},
  "invitation_mode": "review",
  "progress": {"phase": "validating", "records_done": 5000},
  "requires_passphrase": true,
  "failure_category": "",
  "result_summary": {
    "records": {"project": {"imported": 12, "skipped": 0}, "issue": {"imported": 99980, "skipped": 20}},
    "skipped_reasons": {"deleted_in_archive": 20},
    "attachments": {"imported": 800, "skipped": 12, "skipped_reasons": {"missing_in_archive": 2, "too_large": 10}},
    "references_cleared": 3,
    "roles_omitted": [],
    "invitations_prepared": 41,
    "attributions_unlinked": 37
  },
  "target_workspace_slug": "acme-sandbox",
  "started_at": "…", "finished_at": "…"
}
```

- `target_workspace_slug` is set only after a successful clone commit.
- On `failed`, `failure_category` is one of the closed values; for `identifier_conflict` the summary contains only `{"conflicts": <count>}` — no ids, types or owners.

### `POST /vault/imports/<id>/unlock/`

Request `{"passphrase": "…"}`.

- **200** → job moves to `validating`.
- **400** `{"error": "cannot_open"}` — the same response for a wrong passphrase, an altered header, or an archive whose keys the caller may not use. After 5 failures the job fails; 10/h per workspace → 429.

### `GET /vault/imports/<id>/invites/` — prepared invitations

`[{"id": "…", "email": "…", "display_name": "…", "role": 15, "status": "prepared"}]`

### `POST /vault/imports/<id>/invites/confirm/`

Request `{"invites": [{"id": "…", "role": 15}]}` (role optional; may only be lowered or kept ≤ the caller's current role) → sends through the normal invitation flow; `{"sent": 12, "refused": 0}`.

Only valid when the caller is currently an admin of the **target** workspace (for clone, the new workspace).

### `POST /vault/imports/<id>/invites/discard/` → marks remaining prepared invites `discarded`.

---

## Audit (US5)

### `GET /vault/audit/`

Query: `action`, `actor`, `from`, `to`, pagination.

```json
{ "id": "…", "occurred_at": "…", "actor": {"id": "…", "display_name": "…"}, "actor_kind": "user",
  "action": "download.link_issued", "outcome": "success", "target_type": "export_job", "target_id": "…",
  "ip_address": "203.0.113.7", "details": {"size_bytes": 734003200} }
```

### `POST /vault/keys/rotate/` → 202; audit `key.rotated`. Existing unexpired archives stay readable.

### `PATCH /vault/settings/` — `{"recovery_enabled": false}` (requires `"acknowledge_unrecoverable": true`).

---

## Instance-operator endpoints (`/api/instances/vault/…`, instance admins only)

Handlers in `apps/api/plane/license/api/views/vault.py`, using the existing instance-admin permission.

| Endpoint | Purpose |
|---|---|
| `GET/PATCH /api/instances/vault/config/` | `FEATURE_VAULT` instance switch; on Cloud, per-workspace enablement |
| `POST /api/instances/vault/recovery-requests/` | file a request `{workspace_id, archive_id, reason}` |
| `POST /api/instances/vault/recovery-requests/<id>/approve/` | must be a **different** instance admin than the requester → else 403; notifies workspace admins |
| `GET /api/instances/vault/recovery-requests/<id>/bundle/` | recovery bundle for the offline tool (sealed wrap + recipient public key); available only when `approved` |
| `POST /api/instances/vault/recovery-requests/<id>/complete/` | upload the tool's output; audit `recovery.used`; notifies workspace admins |

None of these endpoints, and no code in the API or workers, can unseal a recovery wrap: the private keys are not present in the service (FR-064).

---

## Contract tests required (location: `apps/api/plane/tests/contract/app/test_vault_*.py`)

1. Role matrix × every endpoint: admin 2xx; member, guest, non-member, anonymous refused; refused bodies contain no Vault data (SC-005).
2. Cross-workspace: admin of B addressing A's ids under B's slug → 404, byte-identical to an unknown id.
3. Feature off → 404 everywhere; no scheduled job is dispatched.
4. Response allow-list: recursive scan of every response body for storage keys, bucket names, `X-Amz-`, credentials, passphrase canaries.
5. 50 concurrent `POST /exports/` → exactly one 202 (SC-009).
6. Demoted initiator: status and download refused immediately.
7. Destination credentials absent from every read, including the write's own response.
8. Clone to an existing slug → 409 and zero writes, for member and non-member callers alike.
9. `unlock` failure responses are indistinguishable across causes; lockout after 5.
