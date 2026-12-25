# Contract: Channel feeds REST API and events

Management API for channel feeds, the feed-link API used by the web app, and the events that keep open clients in
sync. Implemented in `zerver/views/channel_feeds.py` with `@typed_endpoint` handlers and documented in
`zerver/openapi/zulip.yaml` (changelog entries per `.claude/rules/api-changelog.md`). The web app calls the same
handlers under the `/json/` prefix, as other Zulip features do.

Paths use `channel_feeds` rather than `streams` (see plan.md, REVIEW-3). Requires the feature switch
`CHANNEL_FEEDS_ENABLED` (FR-045); when off, every endpoint returns a "feature not available" error.

## Permissions summary

| Action | Who (FR) |
|---|---|
| Preview, create | Members in `can_add_feeds_group`, default all members except guests (FR-007) |
| List feeds in a channel | Anyone who can access the channel (FR-021) |
| Edit, pause, resume, delete | Creator, owners and administrators, and any user subscribed to the channel (FR-018) |
| Set `company_network` | Owners and administrators only; other callers get an error (FR-023) |
| Export OPML, import OPML | Owners and administrators (FR-042, FR-043) |
| Reset feed-link secret | The user, for their own secret only (FR-036) |

Every write produces a `RealmAuditLog` event (FR-047).

## Endpoints

### Preview a feed

`POST /api/v1/channel_feeds/preview`

Parameters: `url` (string, required), `auth_type` (`none`, `basic`, `header_token`; default `none`), `username`,
`secret`, `header_name`, `company_network` (boolean, owners and administrators only; default false).

Behaviour: fetches once with the same fetch path as scheduled fetches (FR-025), without writing to the database.
Credentials in the request are used for this fetch only and are never echoed.

Response (success):

```json
{
  "result": "success",
  "feed_title": "Example build log",
  "items": [
    {"title": "...", "author": "...", "published": "...", "message_markdown": "..."}
  ],
  "item_count": 5
}
```

`items` contains the three newest items rendered as they would appear as messages (FR-003). `message_markdown` is the
exact body that would be posted (FR-010).

Response (failure, FR-004):

```json
{
  "result": "error",
  "msg": "The address did not return a feed.",
  "http_status": 200,
  "body_excerpt": "<first 2000 characters of the response body>"
}
```

`http_status` is null for connection errors, and `msg` then states the connection error. `body_excerpt` is omitted
when there is no body. The error response never contains a secret or a credential header.

When `company_network` is false and the address is unreachable from the public path, the response includes
`"can_mark_company_network": true` for owners and administrators so the UI can offer the option (spec US3, scenario
1). Members never receive that flag set to true.

### Create a feed

`POST /api/v1/channel_feeds`

Parameters: `name`, `url`, `stream_id` (channel), `topic` (default: feed title; may contain `{feed}` and
`{author}`), `interval_minutes` (5, 15, 30, 60; default 15), `auth_type`, `username`, `secret`, `header_name`,
`company_network` (owners and administrators only).

Behaviour (FR-006): saves the feed, posts the three newest items to the topic as Feed Bot, and records every other
existing item without posting it. If the channel is private, the Feed Bot is subscribed to it first (FR-005).

Errors: missing credentials key when `auth_type` is not `none` (FR-029), channel not visible to the caller,
invalid interval, `company_network` set by a non-admin.

Response: `{"result": "success", "feed_id": <int>}`.

### List feeds in a channel

`GET /api/v1/channel_feeds?stream_id=<channel id>`

Response: `{"result": "success", "feeds": [...]}`. Each feed has `feed_id`, `name`, `url_host` (host only, per
FR-021), `topic`, `interval_minutes`, `auth_type`, `username` (when set), `header_name` (when set), `company_network`,
`paused`, `pause_reason`, `last_fetch_at`, `last_status`, `failure_count`, `creator` (user id, name, and
`is_active` so the UI can show the creator after deactivation, FR-016), `can_edit` for the requesting user.

The response never includes `secret` or a full URL with query credentials (FR-028). `url_host` is used instead of
`url` in lists; the full `url` is included only in the single-feed response to editors.

### Get one feed (editors only)

`GET /api/v1/channel_feeds/<feed_id>`

Adds the full `url`. Never includes a secret.

### Edit a feed

`PATCH /api/v1/channel_feeds/<feed_id>`

Any subset of `name`, `url`, `stream_id`, `topic`, `interval_minutes`, `auth_type`, `username`, `secret`,
`header_name`, `paused`, `company_network` (owners and administrators only).

Behaviour:

- Omitting `secret` keeps the stored secret (edge case; FR-022). Sending an empty `secret` for a feed whose auth type
  requires one is refused.
- Changing `url` or `stream_id` never reposts items (FR-020). Items remain recorded per feed.
- `paused: true` sets `pause_reason = user`; `paused: false` clears a user pause and is refused while the channel is
  archived.
- The audit event lists changed fields by name only, never values of `secret` (FR-047).

### Pause, resume, delete

Pause and resume are `PATCH` with `paused`. Delete is:

`DELETE /api/v1/channel_feeds/<feed_id>`

Delete removes the feed, its credential, and its item records. Posted messages remain in the channel. Failure notices
for the feed remain as ordinary messages.

### Export and import OPML

`GET /api/v1/channel_feeds/opml` returns `application/xml` with the OPML 2.0 document described in
[opml-format.md](opml-format.md).

`POST /api/v1/channel_feeds/opml` (multipart upload `file`, plus `fallback_stream_id` and `fallback_topic`).

Response: `{"result": "success", "created": [...], "paused_awaiting_secret": [...], "skipped": [...],
"fallback_used": <int>}`. Each entry gives the feed name and reason (FR-044 summary).

### Reset feed-link secret

`POST /api/v1/users/me/feed_links/reset`

Replaces the requesting user's `feed_link_secret` (FR-036). Feed links copied before the reset return 404 afterwards.
Returns `{"result": "success"}`.

### Create a feed link

Used by the web app's "Copy feed link" action, not a public API.

`POST /json/feed_links`

Parameters: `narrow` (list of narrow operators, as the web app sends them for the current view).

Behaviour: validates the narrow as a feed-link view (FR-031, FR-034), and returns the link. If the narrow is web-public
(`is_web_public_narrow`), the link has no `u` or `sig` (FR-039). Otherwise the link is signed for the requesting user
with HMAC-SHA256 over `"<user id>:<narrow path>"`.

Response: `{"result": "success", "feed_link": "https://<org>/feed/<narrow path>.atom?u=...&sig=..."}`. The
JSON format is offered by the web app as `.json` in the same dialog.

## Events

Sent with `send_event_on_commit`. Audience: users who can access the channel (FR-049). For public channels this is
all realm users; for private channels it is the channel's subscribers.

Event type `channel_feed`, with `op` of `add`, `update` or `remove`:

```json
{"type": "channel_feed", "op": "update", "feed": {"feed_id": 7, "...": "..."}}
```

`remove` carries only `feed_id` and `stream_id`. The payload follows the list shape above, so no secret or full URL
is sent (FR-028). The schema is added to `zerver/lib/events.py` and checked by `verify_action` tests (see
`docs/subsystems/events-system.md`).

## Operator analytics (FR-050)

Counts are added as `CountStat` entries in `analytics/lib/counts.py`: feeds created, items posted per day, fetch
failures by cause, feed-link requests per day, and feed-link cache hits.
