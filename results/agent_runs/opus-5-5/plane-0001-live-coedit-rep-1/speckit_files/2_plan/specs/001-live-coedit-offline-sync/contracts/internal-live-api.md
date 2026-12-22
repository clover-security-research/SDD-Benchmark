# Contract: Internal live ↔ Django interfaces

All HTTP calls below are **server-to-server only**. They are authenticated with the header `live-server-secret-key: {LIVE_SERVER_SECRET_KEY}`, compared in constant time (Django: new `IsLiveServer` permission; live: existing `requireSecretKey`). Requests without the secret get **401** and are logged. The reverse proxy (`apps/proxy`) must **not** route `/api/internal/` publicly, and the quickstart includes a check for this.

## Django endpoints called by live (`/api/internal/live/…`)

### `POST /api/internal/live/pages/{page_id}/store/`
Durable store and update-log append (R4).

```json
{
  "workspace_slug": "acme",
  "base_seq": 41,
  "description_binary": "base64",
  "description_html": "<p>…</p>",
  "description_json": {},
  "update": "base64 incremental Yjs update",
  "actor_ids": ["uuid"],
  "node": "live-7f9c"
}
```

- `200 {"seq": 42, "version": "signed-token", "version_captured": true}`
- `404` if the page has been deleted or does not belong to the workspace. Live then closes all connections with `4010`, reason `deleted`.
- `409 {"code":"SEQ_CONFLICT","seq":43}` is informational. Django still appends the row (Yjs updates commute) and returns the new seq.
- `413` when the content is too large (same handling as today).
- In a single transaction: `select_for_update(PageLiveState)`, update the page description fields, append `PageUpdate`, and apply the auto-version rule.

### `POST /api/internal/live/export/fetch-image/`
`{"workspace_slug", "url"}` returns `200` with the image bytes and `Content-Type`, or `422 {"code":"IMAGE_DISALLOWED"|"IMAGE_TOO_LARGE"|"IMAGE_TIMEOUT"}`. Behaviour:
- The host must be on `COEDIT_EXPORT_IMAGE_HOSTS`.
- The fetch uses `pinned_fetch_following_redirects`, so every hop is validated by `resolve_and_validate` and private, loopback and link-local addresses are blocked.
- `read_capped_body(20 MiB, 10 s)` caps the body.
- The content type must be `image/*`.

### `POST /api/internal/live/audit/`
`{"events": [{"workspace_slug", "actor_id"|null, "event_type", "page_id", "metadata"}]}`, at most 500 events per batch. Returns `202`. `actor_id` always comes from the live connection context.

## Live endpoints called by Django

### `POST {LIVE_URL}internal/documents/{page_id}/restore`
`{"workspace_slug", "project_id", "version_id", "description_binary": "base64", "actor": {"user_id", "display_name"}}`
- Live takes a Redlock on `coedit:restore:{page_id}` and opens the doc with `openDirectConnection`. In one transaction with origin `restore`, it replaces the `default` fragment with the version content, stores immediately, and broadcasts `restored`.
- `200 {"seq": 57, "applied_at": "iso8601"}`
- `423 {"code":"RESTORE_IN_PROGRESS"}`. Django retries up to 3 times with backoff.
- `503` on failure. Nothing is applied and Django returns 503 to the user.

## Redis channels

### `hocuspocus:admin` (existing channel, new command)

```json
{
  "command": "access_changed",
  "scope": {"user_id": "uuid?", "page_id": "uuid?", "project_id": "uuid?", "workspace_slug": "string?"},
  "reason": "permission|locked|archived|session|deleted|moved|deactivated",
  "originServer": "api",
  "timestamp": "iso8601"
}
```

Django publishes from `transaction.on_commit`. Every live node re-validates **matching** local connections immediately (a connection matches when every provided scope field matches). Publishers:

| Trigger (Django) | Scope |
|---|---|
| ProjectMember role change, deactivation or delete | `{user_id, project_id}` |
| WorkspaceMember role change, deactivation or delete | `{user_id, workspace_slug}` |
| `User.is_active → False` | `{user_id}` |
| `Session` delete (logout or revocation) | `{user_id}` (re-validation uses each connection's own cookie, so only the revoked session fails) |
| Page access change, lock, unlock, archive, unarchive, delete, move | `{page_id}` |
| Project archive or delete | `{project_id}` |

### `coedit:entity-changed` (new channel)
`{"entity_type": "page"|"work_item", "entity_id", "workspace_slug"}`. Live publishes it after each page store, and Django publishes it on work-item update or delete through `on_commit`. Live nodes forward it as `embed_invalidate` only to documents whose embed index contains the entity. **The message carries no content.**

### Export rate-limit keys
`coedit:export-rate:{user_id}` or `coedit:export-rate:ip:{ip}`, using `INCR` with `EXPIRE 60`.
