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
