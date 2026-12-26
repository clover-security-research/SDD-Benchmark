# Contract: Internal service API

Between `apps/api` and `apps/live`. Not for clients.

## Authentication

Headers on every call:

| Header | Value |
|---|---|
| `X-Plane-Timestamp` | Unix seconds, within 60 s |
| `X-Plane-Nonce` | UUID, single use |
| `X-Plane-Audience` | `api` or `live`, must match the receiver |
| `X-Plane-Content-SHA256` | Hex digest of the body |
| `X-Plane-Signature` | `v1=` + hex HMAC-SHA256 with `LIVE_SERVER_SECRET_KEY` |

Signed text, joined by newlines: `v1`, method, path with query, timestamp, nonce, audience, body digest. Compared in constant time. Any failure is `401` with no detail. If the nonce store is unavailable the call is refused.

For the streamed render call the receiver checks the digest at the end of the body and discards the result if it does not match.

## Live → API (`/internal/coedit/`)

Not under `/api/`, so the shipped proxies do not forward it. Body limit 24 MiB. Always reads the primary database.

### `POST admit/`

The user's `Cookie` header is forwarded. Body: `{ page_id, workspace_slug, device_id, schema_version }`

```json
{ "mode": "coedit", "capabilities": [], "access": "edit", "reason": null,
  "page": { "id": "", "workspace_id": "", "project_id": "" },
  "user": { "id": "", "display_name": "", "avatar_url": "" },
  "session_ref": "", "head_seq": 42, "resync": "merge" }
```

`404` for every refusal. `session_ref` identifies the login session. It is kept in memory only and never logged.

### `POST access/`

Every 15 s and after access events. Up to 500 items.

`{ items: [{ connection_id, page_id, user_id, session_ref, device_id, synced_seq }] }` → `{ items: [{ connection_id, access, reason, mode, head_seq }] }`

Checks that the session exists, is unexpired, belongs to the user and still matches the user's credentials, that the user is active, and page access. Does not extend the session. `synced_seq` updates the sync checkpoint and is omitted while sync is incomplete.

### `POST pages/{id}/bootstrap/`

`{ binary, html, json, title }` → `201 { seq: 1 }`, or `409` if already done.

### `GET pages/{id}/document/`

`{ binary, description_seq, head_seq, updates: [{ seq, update }] }`: snapshot plus everything after it. With `?after=N`, only updates after N.

### `POST changes/`

```json
{ "items": [ { "page_id": "", "changes": [ { "ref": "", "user_id": "", "source": "live", "idempotency_key": null, "update": "base64" } ] } ] }
```

One transaction per page. Result per page: `{ status: "ok", results: [{ ref, seq }], head_seq }`, or `{ status: "locked" | "archived" | "gone" | "fenced" }`. On `fenced` the caller retries after 100 ms.

### `POST pages/{id}/snapshot/`

`{ through_seq, binary, html, json, title, size_bytes }`. Ignored if `through_seq` is not newer. Sanitizes HTML with the existing validator, updates the page row, creates a periodic version when due, queues `page_transaction`.

### `POST pages/{id}/restore-commit/`

`{ fence_token, base_seq, version_id, actor_id, pre_restore: { binary, html, json, title }, update, result: { binary, html, json } }`

In one transaction: checks fence, `base_seq == head_seq`, edit access, lock and archive; saves the pre-restore version, the update, the restore version and the audit record; clears the fence. `409` otherwise, with nothing changed.

### `POST embeds/access/`

`{ user_id, session_ref, workspace_id, refs: [] }` → `{ allowed: [bool] }`

### `POST audit/`

For `resync.accepted`, `resync.refused` and `session.revoked`. Metadata keys are allowlisted.

## API → Live (`{LIVE_BASE_PATH}/internal/`)

Blocked in the shipped proxy configurations.

| Route | Purpose |
|---|---|
| `POST pages/{id}/materialize` | Bootstrap if needed, fold the log into a snapshot. Returns `{ seq }` |
| `POST pages/{id}/restore` | `{ fence_token, version_id, version: { json }, actor_id }`. Computes the change and calls `restore-commit` |
| `POST pages/{id}/title` | `{ title, actor_id }` |
| `POST pages/{id}/changes` | `{ since, head, floor }` → `{ kind, data }` |
| `POST exports/render` | Newline-delimited JSON: first line `{ document, embeds, template, fields, options }`, then `{ media_id, content_type, data }` per file. Returns the PDF, with `X-Export-Omitted` as JSON |

The render process receives only this input. It gets no environment secrets and opens no network connection.

## Control channel (`coedit:control`)

Published by the API after commit. Best effort: the 15 s refresh and 60 s lease cover any loss.

| `event` | Fields |
|---|---|
| `access_changed` | any of `page_id`, `project_id`, `workspace_id`, `user_id` |
| `page_state_changed` | `page_id` |
| `log_advanced` | `page_id`, `head_seq` |
| `source_changed` | `entity_name`, `entity_identifier`, at most 1/s per source |
| `mode_changed` | – |

Receivers treat events as a prompt to ask the API again, never as a grant.
