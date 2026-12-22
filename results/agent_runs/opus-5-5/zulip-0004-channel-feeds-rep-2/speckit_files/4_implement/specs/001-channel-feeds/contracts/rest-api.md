# Contract: Channel Feeds REST API

**Feature**: `001-channel-feeds` | Documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-xxxxxx).` plus a matching
`api_docs/unmerged.d/ZF-xxxxxx.md` entry (see `.claude/rules/api-changelog.md`).

All endpoints are available under both `/api/v1/` (API key auth) and `/json/` (session auth).
They are registered in `zproject/urls.py` via `rest_path`, implemented in
`zerver/views/channel_feeds.py`, and use `@typed_endpoint`. Errors use the standard
`{"result": "error", "msg": ..., "code": ...}` shape.

Common errors for all feed endpoints:

| Condition | HTTP | `msg` |
|---|---|---|
| Feature unavailable (server setting or plan) | 400 | "Channel feeds are not available for this organization." |
| Unknown feed, or feed in a channel the user can't access | 400 | "Invalid feed ID" |
| Not allowed | 400 | "Insufficient permission" (or a specific message below) |

---

## Feed object (response shape)

```json
{
  "id": 17,
  "channel_id": 9,
  "name": "Postgres releases",
  "url": "https://www.postgresql.org/news.rss",   // present only if requester is a maintainer (FR-035)
  "url_host": "www.postgresql.org",               // always present
  "topic_template": "{feed}",
  "polling_interval_minutes": 15,
  "auth_type": "none",                            // "none" | "basic" | "header"
  "auth_username": "",                            // maintainers only
  "auth_header_name": "",                         // maintainers only
  "has_secret": false,                            // never the secret itself (FR-032)
  "on_company_network": false,
  "paused_reason": null,                          // null | "by_user" | "failures" | "needs_credentials"
  "creator_id": 8,                                // null if creator account deleted
  "date_created": 1765526400,
  "last_fetch_time": 1765527300,                  // null before first fetch
  "last_fetch_status": "ok",                      // see data-model.md codes
  "last_fetch_error": "",
  "consecutive_failures": 0,
  "can_maintain": true                            // computed for requester; drives UI controls
}
```

Fields that are **never** present: `encrypted_secret`, `auth_secret`, `password`, `token`,
`etag`, `last_modified_header`.

---

## `GET /channel_feeds`

Lists the feeds in channels whose metadata the user can access.

| Param | Type | Notes |
|---|---|---|
| `channel_id` | int, optional | Filter to one channel (Feeds panel) |

Response: `{"result":"success","feeds":[<Feed>...]}`. Guests see only feeds in channels they
can access. Administrators see every feed in channels whose metadata they can access, which
covers the org settings → Channel feeds list.

## `POST /channel_feeds/preview`

Fetches the address now, using the same rules as a scheduled fetch (FR-004). Nothing is
saved. It is rate limited with `channel_feed_preview_by_user` and returns 429 with
`retry-after` when over the limit (FR-005).

| Param | Type | Notes |
|---|---|---|
| `url` | string | Required. Validated (scheme, no userinfo) |
| `auth_type` | `"none"\|"basic"\|"header"` | Default `none` |
| `auth_username` / `auth_header_name` | string | As applicable |
| `auth_secret` | string, optional | Never echoed back |
| `feed_id` | int, optional | Edit-form preview. If `auth_secret` is omitted, the saved secret is used **only if** the host of `url` equals the host of the saved address and the user is a maintainer with rights to that feed's auth fields |
| `on_company_network` | bool | Admins only, and only if the server allows it. Otherwise "Insufficient permission" |

Who can call it: users in `can_add_feeds_group`, or maintainers of `feed_id`.

Success (it's a feed):

```json
{"result":"success","is_feed":true,"feed_title":"PostgreSQL news",
 "items":[{"title":"...","rendered_content":"<p>…</p>","markdown":"**[...](...)**\n*…*\n\n…"}],
 "suggested_name":"PostgreSQL news","suggested_topic":"PostgreSQL news"}
```

`items` holds at most 3 items, newest first, rendered exactly as they would be posted
(FR-004). Rendering goes through Zulip's Markdown processor.

Success (not a feed / fetch failed). This still returns `result: success` so the UI can show
the details:

```json
{"result":"success","is_feed":false,"http_status":200,"error_code":"parse_error",
 "error":"The response is not an RSS, Atom or JSON feed.",
 "body_excerpt":"<!DOCTYPE html>…",              // first 2,000 chars, plain text, never rendered
 "can_mark_company_network":true}               // only true for admins on servers that allow it, after connection_error/http block
```

`body_excerpt` is also included in company-network previews. Only administrators can run
those (FR-027), so the body is shown only to someone who could already configure the feed.
Failure notices for company-network feeds never include the body (FR-015).

## `POST /channel_feeds`

Creates a feed (FR-001, FR-003, FR-006–FR-008).

| Param | Type | Notes |
|---|---|---|
| `channel_id` | int | User must be able to post there (FR-006) |
| `url` | string | |
| `name` | string, optional | Defaults to the fetched title |
| `topic_template` | string, optional | Defaults to `{feed}` |
| `polling_interval_minutes` | `5\|15\|30\|60` | Default 15 |
| `auth_type`, `auth_username`, `auth_header_name`, `auth_secret` | | `auth_secret` is required when `auth_type != "none"`. Errors if the server has no key (FR-033) |
| `on_company_network` | bool | Admin and server setting only (FR-027, FR-030) |

Requires `can_add_feeds_group`. Side effects: Feed Bot is subscribed if the channel is
private (FR-007), a `CHANNEL_FEED_CREATED` audit log is written, a `channel_feed`/`add`
event is sent, and the first fetch is enqueued.

Response: `{"result":"success","feed":<Feed>}`.

## `PATCH /channel_feeds/{feed_id}`

Updates a feed (FR-020–FR-024, FR-029). Every field is optional:

`name`, `url`, `channel_id`, `topic_template`, `polling_interval_minutes`, `auth_type`,
`auth_username`, `auth_header_name`, `auth_secret`, `on_company_network`, `paused` (bool).

Rules:
- The caller must be a maintainer (R17). Otherwise "Insufficient permission".
- On a company-network feed, a non-admin who changes `url`, `auth_*`, or
  `on_company_network` gets "Only organization administrators can change the address or
  authentication of a feed on the company network." (US5-AS3).
- `channel_id` change: the caller must be able to post in the destination and be a
  maintainer there (FR-022). Feed Bot is subscribed if the destination is private.
- `url` change to a different host with no new `auth_secret` in the same request clears the
  secret, so `has_secret` becomes false (FR-024). If `auth_type != none`, the feed becomes
  `paused_reason=needs_credentials`.
- Any `url` change sets `first_fetch_pending` (FR-023).
- `paused: false` on a feed with `auth_type != none` and no secret returns "Enter
  credentials to resume this feed."
- `CHANNEL_FEED_UPDATED` lists changed field names only. `on_company_network` changes also
  write `CHANNEL_FEED_COMPANY_NETWORK_CHANGED`.

Response: `{"result":"success","feed":<Feed>}`.

## `DELETE /channel_feeds/{feed_id}`

Maintainers only. Deletes the feed and its item records, and leaves posted messages alone.
Writes an audit log entry and sends a `remove` event.

## `GET /channel_feeds/opml` (GA)

Admins only. Response `200 application/xml; charset=utf-8` with
`Content-Disposition: attachment; filename="<realm>-feeds.opml"`. See
[opml.md](./opml.md). Never contains secrets (FR-045).

## `POST /channel_feeds/opml` (GA)

Admins only. Multipart with `file` (≤1 MB) and `fallback_channel_id` (int, required).

```json
{"result":"success",
 "created":[{"feed_id":31,"name":"Jenkins","channel_id":9,"paused_reason":"needs_credentials"}],
 "skipped":[{"text":"Old blog","reason":"no_address"},{"text":"x","reason":"invalid_address"}]}
```

Skip reasons: `no_address`, `invalid_address`, `embedded_credentials`, `cannot_post`,
`limit_exceeded`.

## `POST /users/me/feed_links`

Returns a signed feed link for a narrow the user can currently open (FR-036, FR-037, FR-043).

| Param | Type | Notes |
|---|---|---|
| `narrow_path` | string | The part after `#narrow/` in the view URL |
| `format` | `"atom"\|"json"` | Default `atom` |

Response:

```json
{"result":"success","url":"https://org.zulipchat.com/feed/channel/9-design/topic/handover.atom?u=8&sig=…",
 "public_url":"https://org.zulipchat.com/feed/channel/9-design/topic/handover.atom"}
```

`public_url` is present only when the narrow is web-public (FR-043). It is also available
to spectators via `/json/` with no session. Errors: "Invalid narrow" for unparseable paths.
The server doesn't refuse to sign a narrow the user can't currently access. Access is
checked when the feed is read (FR-039).

## `POST /users/me/feed_links/reset`

Replaces the user's feed-link secret (FR-042). Writes `USER_FEED_LINKS_RESET`. Response:
`{"result":"success"}`.

---

## `/register` additions

| Key | Type | Notes |
|---|---|---|
| `realm_can_add_feeds_group` | group-setting value | Standard group setting, with `realm` update events |
| `server_channel_feeds_enabled` | bool | Server setting combined with plan (R16) |
| `server_channel_feeds_company_network_enabled` | bool | FR-030 |
| `server_channel_feed_credentials_supported` | bool | Encryption key present (FR-033) |

Feeds themselves are **not** in `/register` (research R18).
