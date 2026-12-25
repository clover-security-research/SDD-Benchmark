# Contract: Channel Feeds API

Endpoints are registered with `rest_path` in `zproject/urls.py`, so each is available under `/api/v1/` (API key) and `/json/` (session). Each is documented in `zerver/openapi/zulip.yaml` with an entry from `tools/create-api-changelog`, as `New in Zulip 14.0 (feature level ZF-XXXXXX)`.

Rules for all endpoints:

- If `CHANNEL_FEEDS_ENABLED` is off, they return 404. If the plan doesn't include the feature, they return the usual upgrade error (`ensure_not_on_limited_plan`).
- A feed the user can't see gives the same error as one that doesn't exist: `Invalid feed ID`.
- No response, error or event contains an address beyond its host, or any username, password or header value.

## Feed object

```json
{
    "id": 17,
    "name": "Jenkins",
    "channel_id": 9,
    "topic": "{feed}",
    "interval_minutes": 15,
    "address_host": "jenkins.corp.northwind.local",
    "address_is_private": true,
    "auth_type": "basic",
    "has_credentials": true,
    "on_company_network": true,
    "creator_id": 11,
    "date_created": 1798200000,
    "status": "failing",
    "needs_address": false,
    "needs_credentials": false,
    "last_fetch_at": 1798203600,
    "last_success_at": 1798200000,
    "consecutive_failures": 2,
    "last_failure": {"cause": "http_error", "http_status": 503}
}
```

`auth_type` is `none`, `basic` or `header`. `status` is one of the values in [data-model.md](../data-model.md#channelfeed). `creator_id`, `last_fetch_at`, `last_success_at` and `last_failure` may be null.

## Endpoints

### `GET /channel_feeds`

Optional `channel_id`. Returns `{"channel_feeds": [feed, …]}` with the feeds the user may see. Administrators see all.

### `GET /channel_feeds/{feed_id}`

Returns `{"channel_feed": feed, "last_failure_response": string | null, "last_failure_response_hidden": bool}`.

The text is included only for users who may maintain the feed, and for a company-network feed only for administrators. `last_failure_response_hidden` is true if text exists but isn't included.

### `POST /channel_feeds/preview`

Fetches once. Stores and posts nothing.

| Parameter | Notes |
|---|---|
| `address` | Required unless `feed_id` is given |
| `auth_type`, `username`, `password`, `header_name`, `header_value` | |
| `on_company_network` | Administrators only |
| `feed_id` | Editing an existing feed. Requires permission to maintain it, instead of **Who can add feeds** |

With `feed_id` and no `address`, the stored address is used, and stored credentials too if none are sent. If `address` is sent, stored credentials are **never** used, even if it equals the stored address: comparing them would let someone confirm a guessed address.

A fetch that fails is still a successful API request:

```json
{
    "outcome": "ok",
    "feed_title": "Jenkins",
    "address_host": "jenkins.corp.northwind.local",
    "address_looks_private": false,
    "items": [{"rendered_content": "<p>…</p>", "topic": "Jenkins"}]
}
```

```json
{
    "outcome": "failed",
    "cause": "not_a_feed",
    "http_status": 200,
    "address_host": "example.com",
    "address_looks_private": false,
    "response_text": "<html>…",
    "response_text_hidden": false,
    "company_network_option": "not_offered"
}
```

`response_text` is at most 2,000 characters of redacted text, and must be displayed as text. `company_network_option` is `offered` (administrator, available, and the failure is one the mark could fix), `ask_administrator` (the same, for others) or `not_offered`.

### `POST /channel_feeds`

`address`, `channel_id` required; `name`, `topic`, `interval_minutes`, `auth_type`, credentials, `address_is_private`, `on_company_network` optional. Returns `{"channel_feed": feed}`.

If `name` or `topic` is missing, the server fetches the feed once to get its title, under the preview rate limit. If that fails, the host is used.

### `PATCH /channel_feeds/{feed_id}`

Any of the `POST` parameters, plus `paused`. Only parameters that are sent change. Effects are in [data-model.md](../data-model.md#what-each-change-does). Returns `{"channel_feed": feed}`.

### `DELETE /channel_feeds/{feed_id}`

Deletes the feed and its item history. Messages already posted stay.

### `GET /channel_feeds/export`

Administrators only. Returns `text/x-opml` as an attachment, not JSON. The same query with `?summary=true` returns `{"needs_reentry": [{"feed_id": 17, "needs": ["address", "credentials"]}]}` for the export screen.

### `POST /channel_feeds/import`

Administrators only. Multipart upload with one file, and `fallback_channel_id`. All or nothing if the file is invalid. Returns:

```json
{
    "created": [{"name": "Zulip blog", "feed_id": 21}],
    "paused": [{"name": "Jenkins", "feed_id": 22, "needs": ["address", "credentials"]}],
    "skipped": [{"name": "Status", "reason": "duplicate"}],
    "rejected": [{"name": "Old", "reason": "invalid_address"}],
    "company_network_ignored": ["Jenkins"]
}
```

Reasons are `duplicate` for skipped feeds, and for rejected ones `invalid_address`, `invalid_topic`, `cannot_post_to_channel` or `limit_reached`.

### `GET /channel_feeds/rss_bots`

For users who may add feeds. Returns `{"bots": [{"user_id": 31, "channel_id": 9, "topic": "Jenkins"}]}` (R19). Channels the user can't read are left out.

### `POST /users/me/feed_links`

| Parameter | Notes |
|---|---|
| `narrow` | JSON, as for `GET /messages` |
| `open` | Default false. True asks for a link without user or signature |

Returns `{"atom_url": "…", "json_url": "…"}`. Fails if the user can't open the view now, or if `open` is true and the view isn't a web-public channel or topic.

### `POST /users/me/feed_links/reset`

Replaces the user's secret. Works even if the user has no links yet.

## Error codes

| Code | HTTP | When |
|---|---|---|
| `CHANNEL_FEEDS_KEY_MISSING` | 400 | No encryption key on the server |
| `CHANNEL_FEEDS_LIMIT_REACHED` | 400 | Too many feeds; includes `limit` |
| `CHANNEL_FEED_NEEDS_SETUP` | 400 | Resuming without an address or credentials |
| `COMPANY_NETWORK_NOT_AVAILABLE` | 400 | The mark was requested where it isn't available |
| `RATE_LIMIT_HIT` | 429 | Existing |

Permission failures use the existing `UNAUTHORIZED_PRINCIPAL` and `BAD_REQUEST` responses.

## Events

`{"type": "channel_feeds", "op": "add" | "update", "channel_feed": feed}` and `{"type": "channel_feeds", "op": "remove", "feed_id": 17, "channel_id": 9}`.

Recipients are the users who may see the feed (R15). `update` always has the whole object. Successful fetches that change nothing except `last_fetch_at` don't send an event.

## Additions to `POST /register`

| Field | Meaning |
|---|---|
| `realm_can_add_feeds_group` | Group setting, also in `PATCH /realm` and `server_supported_permission_settings` |
| `server_channel_feeds_enabled` | `CHANNEL_FEEDS_ENABLED` |
| `server_channel_feeds_key_configured` | Lets the UI explain why feeds can't be added |
| `realm_company_network_feeds_available` | R6 |

`cross_realm_bots` gains one entry, the Feed Bot.
