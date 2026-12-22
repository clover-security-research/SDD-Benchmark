# Contract: REST API for Channel Feeds

These endpoints are documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).`. There's an `api_docs/unmerged.d/ZF-XXXXXX.md`
entry created by `tools/create-api-changelog`. Views live in `zerver/views/channel_feeds.py`
and use `@typed_endpoint`. They're registered in `zproject/urls.py` with `rest_path`. Every
endpoint returns `BAD_REQUEST` with "Channel feeds are not enabled." when
`channel_feeds_enabled_for_realm(realm)` is false.

## Feed object (`ChannelFeed`)

```jsonc
{
  "id": 17,
  "channel_id": 9,
  "name": "Jenkins builds",
  "url": "https://ci.example.com/rssLatest",   // ONLY present if the requester can maintain the feed (FR-019)
  "host": "ci.example.com",                    // always present
  "topic": "{feed}",
  "interval_minutes": 15,                      // 5 | 15 | 30 | 60
  "auth_type": "none",                         // "none" | "basic" | "header_token"
  "auth_header_name": null,                    // string for header_token, else null
  "needs_credentials": false,
  "is_company_network": false,
  "paused": false,
  "pause_reason": null,                        // null | "user" | "failing" | "channel_archived" | "channel_inaccessible" | "needs_credentials"
  "creator_id": 11,                            // may be null
  "date_created": 1765526400,
  "last_fetch_at": 1765530000,                 // may be null
  "last_fetch_status": "ok",                   // null | "ok" | "not_modified" | "http_error" | "connection_error" | "timeout" | "too_large" | "too_many_redirects" | "not_a_feed" | "blocked_address" | "credentials_unreadable"
  "last_http_status": 200,                     // may be null
  "last_error_excerpt": "",                    // ONLY present if the requester can maintain the feed
  "can_maintain": true                         // whether the requester may edit/pause/delete (FR-021)
}
```

Credentials (`username`, `password`, `header_value`) are **never** present in any response.

## Shared write parameters

These are used by preview, create and update (FR-020: identical fields).

| Param | Type | Notes |
|---|---|---|
| `url` | string | Required for preview and create. `http`/`https` only, max 2048 characters, no userinfo. |
| `channel_id` | int | Required for create. The requester must be able to post (FR-005). |
| `name` | string | Max 60 characters. Default: the feed title. |
| `topic` | string | Max topic length. Placeholders `{feed}`, `{author}`. Default: the feed title. |
| `interval_minutes` | int | `5`/`15`/`30`/`60`. Default `15`. |
| `auth_type` | string | `none`/`basic`/`header_token`. Default `none`. |
| `auth_username`, `auth_password` | string | For `basic`. Write-only. |
| `auth_header_name`, `auth_header_value` | string | For `header_token`. Write-only value. The name is validated (FR-016). |
| `is_company_network` | bool | Admins only, and only when the server allows it (FR-027). Otherwise the request fails with "Insufficient permission" or "Company-network feeds are not enabled on this server." |

## `POST /channel_feeds/preview`

Permission: requester in `can_add_channel_feeds_group`. Rate limit:
`channel_feed_preview_by_user` (FR-017). Performs a real fetch using the same code as scheduled
fetches (FR-004). Nothing is stored. For an existing feed whose credentials are unchanged, pass
`feed_id` and the stored credentials are used server-side; they're never echoed.

Success:
```jsonc
{
  "result": "success",
  "ok": true,
  "feed_title": "Jenkins: all builds",
  "items": [                       // three newest
    {"topic": "Jenkins: all builds", "content": "**[…](…)**\n*…*\n\n…", "rendered_content": "<p>…</p>"}
  ],
  "company_network_available": false   // true only if requester is admin, server allows it,
                                       // and the failure was BLOCKED_ADDRESS/CONNECTION_ERROR (US5-AS1)
}
```
Fetch or parse failure (still HTTP 200, `result: success`, because the preview itself worked):
```jsonc
{"result": "success", "ok": false, "status": "not_a_feed", "http_status": 200,
 "body_excerpt": "<first 2,000 chars, plain text>", "company_network_available": false}
```

## `POST /channel_feeds`

Creates a feed. Permission: `can_add_channel_feeds_group`, plus FR-005 on `channel_id`, plus
`is_company_network` rules. Fetches immediately. Posts the 3 newest items and marks the rest as
seen (FR-007). Subscribes the Feed Bot to private channels (FR-006). Writes a
`CHANNEL_FEED_CREATED` audit entry. If the initial fetch fails, the feed is not created, and
the response is the preview failure body with `result: error`, `code: "CHANNEL_FEED_FETCH_FAILED"`.

Response: `{"result": "success", "feed": <Feed object>}`.

## `GET /channel_feeds?channel_id=<id>`

Lists feeds in a channel (FR-018). Requires metadata access to the channel
(`access_stream_by_id(..., require_content_access=False)`). If `channel_id` is omitted, the
requester must be an admin and gets all of the organization's feeds (for **Organization settings
→ Channel feeds**). Response: `{"result": "success", "feeds": [<Feed object>, …]}`.

## `PATCH /channel_feeds/{feed_id}`

Accepts any subset of the shared write parameters, plus `paused` (bool) and `channel_id`.
Permission: `access_channel_feed_for_maintenance` (FR-021). A different `channel_id` also
requires FR-005 on the target. The rules in data-model §1 "Edit rules" apply. Resuming a feed
with `needs_credentials=true` without supplying credentials fails with "This feed needs
credentials before it can be resumed." Resuming in an archived channel fails as well. Writes
`CHANNEL_FEED_UPDATED` (and `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` when relevant).
Response: `{"result": "success", "feed": <Feed object>}`.

## `DELETE /channel_feeds/{feed_id}`

Permission: FR-021. Cascades to seen items. Writes `CHANNEL_FEED_DELETED`.

Errors common to `PATCH` and `DELETE`: a feed that doesn't exist and a feed the requester can't
see both return `"Invalid feed ID"`, so existence doesn't leak. A visible feed the requester
can't maintain returns `"Insufficient permission"`.

## `POST /feed_links`

Returns the feed link for a narrow (FR-030, FR-031, FR-037). Parameters:
`narrow` (the standard narrow JSON, as for `GET /messages`) and `format` (`atom` | `json`,
default `atom`). The server checks that the requester can currently open the narrow
(`access_narrow`). Topic narrows are canonicalized to include `with/<newest message id>`. The
server lazily creates `feed_link_secret` and signs the link.
```jsonc
{"result": "success",
 "url": "https://example.zulipchat.com/feed/is/mentioned.atom?u=11&sig=…",
 "unsigned_url": null}   // or "https://…/feed/channel/9-design.atom" for web-public channel/topic narrows
```
This fails with "Feed links are disabled in this organization." when `realm.enable_feed_links`
is false.

## `POST /users/me/feed_links/reset`

Regenerates `feed_link_secret` (FR-035) and writes `USER_FEED_LINKS_RESET`.
Response: `{"result": "success"}`.

## Organization settings (existing endpoints)

- `PATCH /realm`: new `can_add_channel_feeds_group` (group-setting value, which can't be
  `role:everyone`) and `enable_feed_links` (bool). Both are admin-only. Both appear in
  `/register` `realm_*` state and in `realm/update_dict` events.

## GA: OPML (`US8`)

- `GET /channel_feeds/opml`: admins only. Returns `text/x-opml; charset=utf-8`, a `Content-Disposition`
  attachment containing OPML 2.0. Each `<outline type="rss" text="name" xmlUrl="url"
  zulip:channel="…" zulip:topic="…" zulip:interval="15" zulip:auth="basic"/>` has no secrets
  (FR-040). It uses the namespace `xmlns:zulip="https://zulip.com/ns/channel-feeds/1"`.
- `POST /channel_feeds/opml`: admins only. Multipart `file` (≤ 1 MB, ≤ 500 outlines), plus
  `fallback_channel_id`. The whole import happens in one transaction. Imported feeds never have
  `is_company_network`. Feeds with `zulip:auth` other than `none` are created
  `paused=true, needs_credentials=true` (FR-041). Feeds are created without posting a backlog;
  their first fetch marks all current items as seen and posts the 3 newest, as on create.
  Response:
  ```jsonc
  {"result": "success", "created": [{"name": "…", "channel_id": 9, "matched": true}, …]}
  ```
  Malformed or unsafe XML gives the error "Invalid OPML file.", and nothing is created.
