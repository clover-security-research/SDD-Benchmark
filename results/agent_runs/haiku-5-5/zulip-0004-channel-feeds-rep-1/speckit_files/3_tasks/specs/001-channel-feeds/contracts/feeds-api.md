# Contract: Channel feeds management API ("feeds in")

**Feature**: `001-channel-feeds` | **Covers**: FR-3 to FR-9, FR-19 to FR-30, FR-39 to FR-41, FR-42, FR-43; US1, US3 to US9

All endpoints are under `/json/` and use the standard Zulip API conventions (`typed_endpoint` validators, `json_success`/`JsonableError`, API documentation in `zerver/openapi/zulip.yaml`). Each endpoint is added to the API docs in the same commit as its implementation (AGENTS.md; `.claude/rules/api-changelog.md`).

When `CHANNEL_FEEDS_ENABLED` is false, every endpoint returns 404 (FR-42).

## Endpoints

| Method and path | Purpose | Allowed for |
|-----------------|---------|-------------|
| `POST /json/channel_feeds/preview` | Fetch the address with the given settings and return the three newest items as they will appear as messages. Posts nothing. | Members of `can_add_feeds_group` (FR-9) |
| `POST /json/channel_feeds` | Create a feed. Posts the three newest items and records the rest as seen (FR-8). | Members of `can_add_feeds_group` |
| `GET /json/channel_feeds?stream_id=<id>` | List feeds in a channel (US8). Without `stream_id`, administrators get all feeds in the realm. | Users who can access the channel; administrators for all |
| `PATCH /json/channel_feeds/<feed_id>` | Change name, url, stream, topic template, interval, auth, company-network mark (admin only), paused state. | Creator, owners/administrators, channel subscribers (FR-19) |
| `DELETE /json/channel_feeds/<feed_id>` | Delete the feed. Already-posted messages remain (US3-6). | Same as PATCH |
| `POST /json/users/me/feed_links/reset` | Reset the caller's feed-link secret (FR-35). | Any active user |
| `GET /json/channel_feeds/export` | OPML 2.0 export without secrets (FR-39). Deferred to GA. | Owners and administrators |
| `POST /json/channel_feeds/import` | OPML import with a fallback channel (FR-40, FR-41). Deferred to GA. | Owners and administrators |

## Request and response shapes

### Preview (`POST /json/channel_feeds/preview`)

Request (form or JSON): `url`, `auth_type` (`none`, `basic`, `header_token`), `username`, `password`, `header_name`, `header_value`, `on_company_network` (ignored unless the caller is an owner or administrator, FR-23).

Success:

```json
{
  "result": "success",
  "title": "Build status",
  "format": "rss",
  "items": [
    {"title": "...", "author": "...", "link": "...", "content_markdown": "..."}
  ]
}
```

Failure (FR-6). The response is HTTP 200 with `result: "error"` so the UI can show the body:

```json
{
  "result": "error",
  "msg": "The address did not return a feed.",
  "http_status": 200,
  "body_excerpt": "<first 2000 characters>"
}
```

Connection errors set `http_status` to `null` and `msg` to the connection error text.

The `items` list holds at most 3 entries.

### Create (`POST /json/channel_feeds`)

Request fields: `name`, `url`, `stream_id`, `topic_template`, `interval_minutes` (5, 15, 30, 60), `auth_type`, `username`, `password`, `header_name`, `header_value`, `on_company_network` (owners and administrators only).

Errors:

- `auth_type` other than `none` when the credential key is unset: refused with the reason (FR-30).
- `stream_id` not visible to the caller: refused.
- `on_company_network` by a non-administrator: refused (FR-23).

Response: `{"result": "success", "feed_id": <id>}`.

### Feed representation (all reads)

```json
{
  "id": 17,
  "name": "Build status",
  "url_host": "ci.example.com",
  "stream_id": 7,
  "topic_template": "{feed}",
  "interval_minutes": 15,
  "is_paused": false,
  "auth_type": "basic",
  "has_secret": true,
  "needs_secret": false,
  "on_company_network": false,
  "creator_user_id": 42,
  "last_fetch_at": "2026-12-24T10:00:00Z",
  "last_fetch_result": "success",
  "last_fetch_error": ""
}
```

Never present: `url` in full on the list (the panel shows host only, FR-21), any credential value, `encrypted_credentials`, validators, or the secret value (FR-28). `has_secret` is the only credential signal. The full `url` is returned to the edit form for callers who can manage the feed.

## Audit

Every create, update, pause, resume and delete writes a `RealmAuditLog` entry with the feed id and the changed field names. Company-network changes are logged separately (FR-22, FR-26). Secret values are never written (FR-22).

## Errors

Use `JsonableError` with translated messages (`_()`), following existing endpoints. Authorization failures return the same error for "not allowed" and "not found" where the feed's existence would otherwise leak (not visible channel), consistent with `access_stream_by_id` behavior.
