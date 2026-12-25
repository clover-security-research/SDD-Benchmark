# Contract: Internal API between `apps/live` and `apps/api`

Not reachable through the bundled proxies, and refused without a valid signature.

## Signature

```text
X-Live-Timestamp: <unix seconds>
X-Live-Signature: hex(HMAC-SHA256(LIVE_SERVER_SECRET_KEY, METHOD \n PATH?QUERY \n TIMESTAMP \n hex(SHA256(body))))
```

Refused with 401 when missing, wrong, more than 60 s off, or when the key is not configured. Comparison is
constant-time. Bodies, cookies and session keys are never logged.

## Live → API (`/api/internal/live/…`)

| Request | Purpose |
|---|---|
| `POST access/` | `{"checks": [{"key", "session_key", "user_id", "workspace_slug", "page_id"}]}` (max 500) → per key `{"mode", "reason", "project_id", "workspace_role", "user": {…}, "stage"}` or `{"mode": "none", "reason": "page_unavailable" \| "unauthenticated"}` |
| `POST sources/access/` | `{"checks": [{"key", "user_id", "workspace_slug", "refs": [...]}]}` → readable refs per key; for embed watches |
| `GET pages/<id>/state/` | Snapshot, log tail, position and recent restore markers. Consistent read of one position |
| `POST pages/<id>/updates/` | `{"epoch", "batches": [{"batch_id", "actor_id", "kind", "update"}]}` → `{"head": "e:43", "seqs": {…}}`. Idempotent by `batch_id`. 404 page gone, 409 epoch changed (live reloads the document) |
| `GET pages/<id>/updates/?after=<seq>` | Log tail for the snapshotter |
| `PUT pages/<id>/snapshot/` | `{"epoch", "seq", "description_binary", "description_html", "description_json", "name", "idle"}`. 200 stored or already newer, 409 epoch changed, 413 too large. Sanitizes HTML and creates versions as needed. Publishes `coedit:source-changed` |
| `POST pages/<id>/versions/` | `{"idempotency_key", "reason", "actor_id", "at_seq", "description_*"}` → `{"id"}` |
| `GET pages/<id>/versions/<vid>/` | Content for restore and edit recovery |
| `POST embeds/resolve/` | As the public endpoint, plus an explicit `audience`; for export |
| `POST images/fetch/` | `{"url"}` → image bytes. Public addresses only, checked on the address used and on each redirect; no credentials; 10 MB; 10 s. 422 when refused or failed, with no reason that would describe the network |
| `POST audit/` | Batch of audit events |

`access/` always reads the primary database. A 5xx or timeout means "unknown", never "denied".

## API → Live (`/live/internal/…`)

| Request | Purpose |
|---|---|
| `POST pages/<id>/restore/` | `{"restore_id", "version_id", "actor_id"}` → `{"before_version_id", "position"}`. Idempotent by `restore_id` |
| `POST pages/<id>/flush/` | Write the snapshot now; used before a workspace stage is lowered |
| `POST pdf-export/` | See [rest-api.md](rest-api.md) |

The API authorizes the person before calling. The live server does not repeat that check, but it refuses a restore
when its own lease data shows the page locked, archived or deleted.

## Redis notifications (hints only)

- `coedit:access-changed`: `{"page_id"?, "user_id"?, "project_id"?}`. Receivers renew matching leases at once.
  Published on page lock, access, archive and delete, on project or workspace membership change, on user deactivation and at sign-out.
- `coedit:source-changed`: `{"type", "id"}`. Published after a snapshot and after a work item change.

Correctness never depends on delivery.

## Payload shapes

Added during implementation, where the table above names a route without its full body. Binary values are base64.
A position is the string `<epoch>:<seq>`. Errors carry `{"error_code", "error"}`.

**Stage discovery.** `GET /api/workspaces/<slug>/pages/<id>/live-access/` (session cookie) adds `"stage"` to its answer
when the effective stage is at least 1. The live server calls `access/` only then, so a deployment that never
enables the flag never depends on the signature key. The effective stage is 0 while `LIVE_SERVER_SECRET_KEY` is unset.

| Request | Body / answer |
|---|---|
| `POST access/` | → `{"results": {"<key>": {"mode", "reason", "project_id", "workspace_id", "workspace_role", "user": {"id", "display_name", "avatar_url", "email"}, "stage"}}}`. Always 200 for a signed request with at most 500 checks |
| `POST sources/access/` | → `{"results": {"<key>": [{"type", "id"}]}}`, readable refs only |
| `GET pages/<id>/state/` | → `{"epoch", "head_seq", "snapshot_seq", "position", "name", "workspace_id", "workspace_slug", "is_locked", "is_archived", "description_binary": b64 or null, "description_html", "updates": [{"seq", "update", "kind", "actor_id", "batch_id", "created_at"}], "restores": [{"version_id", "at_seq"}]}`. `updates` is everything after `snapshot_seq`; `actor_id` is null for changes made by the system; `restores` are the newest 20 `before_restore` versions |
| `POST pages/<id>/updates/` | → `{"head", "seqs": {"<batch_id>": seq}, "duplicates": ["<batch_id>"]}`. 409 `EPOCH_CHANGED`; 413 `UPDATE_TOO_LARGE` when an `edit` exceeds 2 MiB (`system` and `restore` are limited by the request body only); the whole request is one transaction |
| `GET pages/<id>/updates/?after=<seq>&epoch=<uuid>` | → `{"epoch", "head_seq", "updates": [...]}`, entries as in `state/`, without paging. 409 `EPOCH_CHANGED`, also when `after` has been pruned |
| `PUT pages/<id>/snapshot/` | → `{"stored": bool, "snapshot_seq", "version_id": uuid or null}`. With `"idle": true` and a `seq` that is already stored, `description_*` may be omitted and only the idle version is considered. 413 `PAGE_TOO_LARGE`, or `REQUEST_BODY_TOO_LARGE` from the body size middleware: check the status, not the code |
| `POST pages/<id>/versions/` | → `{"id"}`; the same `idempotency_key` returns the same id |
| `GET pages/<id>/versions/<vid>/` | → `{"id", "reason", "at_seq", "last_saved_at", "description_binary", "description_html", "description_json"}` |
| `POST embeds/resolve/` | `{"workspace_slug", "audience", "container", "refs", "mention_ids"?}`; `audience` is `{"kind": "user", "user_id"}` or `{"kind": "published", "anchor"}`, 400 when missing → `{"results", "mentions"}`: `results` as the public endpoint, `mentions` maps each of up to 1000 `mention_ids` that is a member of the workspace to a display name |
| `POST export-templates/resolve/` | `{"workspace_slug", "page_id", "user_id", "template_id"?, "layout"?}` → `{"layout": {...} or null, "fields": {"page_title", "date", "author", "workspace_name"}}`. 404 for an unavailable page or template, 403 when a non-admin sends `layout`, 400 `{"layout": [{"path", "message"}]}` |
| `POST assets/fetch/` | `{"workspace_slug", "user_id", "asset_id", "page_id"?}` → image bytes with `Content-Type`, when that user could load the asset; 404 otherwise, 422 above 10 MB. With `"template": true` the asset must be an upload of the workspace and `user_id` a member |
| `POST audit/` | `{"events": [{"event", "actor_id", "workspace_slug", "page_id", "detail"}]}` → 204 |

API → Live:

| Request | Answer |
|---|---|
| `POST pages/<id>/restore/` | The body also has `actor_name`, for the notice other people see. 200 as above; 404; 409 `PAGE_LOCKED` or `PAGE_ARCHIVED`; 503 when nothing was changed |
| `POST pages/<id>/flush/` | `{"position"}`; covers edits received before the call, without waiting for later ones; works for pages that are not open. 503 on failure |

`coedit:access-changed` may also carry `"workspace_id"`, published by the stage command. The live server then rechecks
every connection of that workspace, and closes documents whose stage crossed between 0 and 1 so that they reopen in the right mode.

**Test vector** for the signature, used by both test suites: key `test-live-secret`, method `POST`, path
`/api/internal/live/access/?a=1`, timestamp `1700000000`, body `{"checks":[]}`.
Expected signature: `d47713affef62feecc34f2d0064f9a535515b8a07c53610da27295af361b9fbb`.
