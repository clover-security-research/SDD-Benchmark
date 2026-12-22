# Contract: Incoming feeds REST API (feeds in)

Documented in `zerver/openapi/zulip.yaml` with a new feature level
(placeholder `ZF-xxxxxx` changelog entry per
`.claude/rules/api-changelog.md`; `API_FEATURE_LEVEL` is bumped only by
`tools/merge-api-changelogs`). Paths are relative to `/api/v1` (and
`/json` for the web app). All endpoints use `typed_endpoint` and are
authenticated as usual. Field semantics: [data-model.md](../data-model.md).

Common errors (all `400 BAD_REQUEST` `JsonableError` unless noted):

- Feature disabled on server (`INCOMING_FEEDS_ENABLED=False`) or plan
  lacks it → `"Channel feeds are not available in this organization."`
- Not in `can_add_incoming_feeds_group` (where required) →
  `"Insufficient permission"` (`code: UNAUTHORIZED_PRINCIPAL`-style
  `JsonableError`, consistent with other group-permission failures).
- Feed not visible to user (FR-023) → `"Invalid feed ID"` — the same
  error as a non-existent ID.
- Visible but not maintainable → `"Insufficient permission"`.

## Feed object (`IncomingFeed` in responses and events)

```json
{
  "id": 17,
  "name": "IT news",
  "url": "https://news.example.com/feed?token=•••",
  "url_host": "news.example.com",
  "url_has_hidden_values": true,
  "channel_id": 5,
  "topic_template": "{feed}",
  "interval_minutes": 15,
  "auth_type": "none" | "basic" | "header",
  "auth_username": null,
  "auth_header_name": null,
  "has_secret": false,
  "is_company_network": false,
  "creator_id": 9,
  "date_created": 1765520000,
  "paused": false,
  "paused_reason": null | "user" | "failing" | "channel_archived" | "plan" | "needs_secret",
  "last_fetch_time": 1765521000,
  "last_fetch_status": null | "ok" | "not_modified" | "http_error" | "connection_error" | "timeout" | "too_large" | "too_many_redirects" | "parse_error" | "blocked_address" | "cannot_post" | "needs_secret",
  "last_fetch_http_status": 200,
  "last_fetch_error": null,
  "consecutive_failures": 0,
  "can_maintain": true
}
```

Never present: password, token, unredacted query values, `etag`,
`last_modified`, `secret_origin` (FR-024, FR-026). `can_maintain` is
computed for the requesting user (FR-017) so the UI can show/hide
actions; the server re-checks on every write.

## `GET /incoming_feeds`

Query: `channel_id` (optional int) — filter to one channel.

Response: `{"result": "success", "incoming_feeds": [Feed, …]}` — only
feeds visible to the user (FR-023). Used by Channel settings → Feeds
and Organization settings → Channel feeds (FR-022).

## `POST /incoming_feeds/preview`

Requires `can_add_incoming_feeds_group` (FR-004). Rate-limited by
`incoming_feed_preview_by_user` (→ `429 RATE_LIMIT_HIT`).

Body (form-encoded, JSON-typed values):

| Param | Type | Notes |
|---|---|---|
| `url` | string | required |
| `auth_type` | string | default `"none"` |
| `auth_username`, `auth_header_name`, `auth_secret` | string | as needed |
| `is_company_network` | bool | default false; admin + server setting required (FR-029) |
| `incoming_feed_id` | int | optional: preview an existing feed's edits; if `auth_secret` is omitted, the stored secret is used **only if** the origin is unchanged (FR-021) |
| `channel_id`, `topic_template` | int, string | optional: used to render the topic in the preview |

Success response:

```json
{
  "result": "success",
  "feed_title": "IT news",
  "suggested_topic": "IT news",
  "items": [
    {"topic": "IT news", "content": "<rendered markdown source>", "rendered_content": "<p>…</p>"}
  ],
  "fetch": {"http_status": 200, "status": "ok"}
}
```

`items` has at most 3 entries, rendered exactly as Feed Bot will post
them (FR-006). When the response isn't a parseable feed:

```json
{
  "result": "success",
  "feed_title": null,
  "items": [],
  "fetch": {"http_status": 200, "status": "parse_error",
            "error": "Not a valid RSS, Atom or JSON feed",
            "body_excerpt": "<first 2,000 chars as plain text>"}
}
```

`body_excerpt` is plain text; clients must insert it as text, never as
HTML (FR-006). When the fetch is refused because the host isn't public
and the server allows company-network feeds and the user is an
admin, `fetch.company_network_option_available: true` (US5).

Nothing is saved or posted (US1-3).

## `POST /incoming_feeds`

Requires FR-004 and FR-005 for `channel_id`. Body:

| Param | Type | Required | Notes |
|---|---|---|---|
| `url` | string | yes | FR-001 |
| `channel_id` | int | yes | FR-005 |
| `name` | string | no | default: feed title from an initial fetch |
| `topic_template` | string | no | default `"{feed}"` |
| `interval_minutes` | int | no | 5/15/30/60, default 15 |
| `auth_type` | string | no | default `"none"` |
| `auth_username`, `auth_header_name`, `auth_secret` | string | per type | FR-027 header-name rules; `auth_secret` requires the credentials key (FR-025) |
| `is_company_network` | bool | no | FR-028/029 |

Response: `{"result": "success", "id": 17}`. Side effects: Feed Bot
subscribed to private channel (FR-007); audit log
`INCOMING_FEED_CREATED` (+ `…COMPANY_NETWORK_CHANGED` if marked);
`incoming_feed` `add` event; feed enqueued for an immediate first
fetch which posts the 3 newest items (FR-008).

## `PATCH /incoming_feeds/{incoming_feed_id}`

Any subset of the create params, plus `paused` (bool). Permission
rules (FR-017, FR-018, FR-029, US5-3):

| Change | Who |
|---|---|
| `name`, `topic_template`, `interval_minutes`, `paused` | any maintainer |
| `url`, `auth_*` | maintainer **and** in `can_add_incoming_feeds_group`; admin/owner if the feed is (or becomes) company-network |
| `channel_id` | maintainer **and** in `can_add_incoming_feeds_group` **and** FR-005 on the destination |
| `is_company_network` | admin/owner, server setting on |

Rules:

- Changing `url` to a different origin clears the stored secret
  unless a new `auth_secret` is supplied in the same request; a feed
  with `auth_type != none` and no usable secret becomes
  `paused_reason=needs_secret` (FR-021).
- `url` change clears `etag`/`last_modified`; item history is kept
  (FR-020).
- `paused=false` follows the resume rules in data-model §1.
- Response: `{"result": "success"}`; audit `INCOMING_FEED_UPDATED`
  with changed field names; `incoming_feed` `update` event (or
  `remove`/`add` to users losing/gaining visibility on a channel move).

## `DELETE /incoming_feeds/{incoming_feed_id}`

Any maintainer. Deletes feed and item history; posted messages remain.
Audit `INCOMING_FEED_DELETED`; `incoming_feed` `remove` event.

## `GET /incoming_feeds/opml` (GA)

Owners/admins. Returns `text/x-opml` attachment
(`Content-Disposition: attachment; filename="<realm>-feeds.opml"`).
Format: [opml.md](./opml.md).

## `POST /incoming_feeds/opml` (GA)

Owners/admins. Multipart: `file` (≤1 MB, ≤500 outlines),
`fallback_channel_id` (int, must pass FR-005 for the importer).

Response:

```json
{
  "result": "success",
  "results": [
    {"name": "IT news", "status": "created", "id": 21, "paused_reason": null},
    {"name": "Jira", "status": "created", "id": 22, "paused_reason": "needs_secret"},
    {"name": "Bad", "status": "error", "error": "Invalid URL"}
  ]
}
```

## Realm setting

`can_add_incoming_feeds_group` is a standard realm group-permission
setting: in `register` as `realm_can_add_incoming_feeds_group`,
editable via `PATCH /realm`, delivered via `realm` `update_dict`
events — no bespoke endpoint.

## `register` additions

| Key | When |
|---|---|
| `incoming_feeds` | `event_types` includes `incoming_feed`: list of visible Feed objects |
| `server_incoming_feeds_enabled` | always (`realm` section) |
| `server_incoming_feeds_company_network_enabled` | always |
| `realm_incoming_feeds_available` | always (plan + server switch) |
| `realm_can_add_incoming_feeds_group` | with other realm settings |
| `max_incoming_feed_name_length` | always |
