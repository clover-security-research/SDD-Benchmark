# Contract: REST API for Channel Feeds

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-9, R-14) | **Data model**: [../data-model.md](../data-model.md)

All endpoints are under `/api/v1` (and `/json` for the web app), are declared
with `rest_path` in `zproject/urls.py`, use `@typed_endpoint`, return Zulip's
standard `{"result": "success" | "error", "msg": ...}` envelope, and must be
documented in `zerver/openapi/zulip.yaml` as "New in Zulip 14.0 (feature level
ZF-XXXXXX)" with a changelog file from `tools/create-api-changelog` (FR-065).
Paths and parameter names are proposals to settle in API review
(`docs/processes/api-design.md`).

When `CHANNEL_FEEDS_ENABLED` is false, every endpoint here returns an error
and makes no outbound request (FR-062).

## Feed object

Returned by list, create and update, and carried in `channel_feed` events
(see [events.md](./events.md)).

| Field | Type | Notes |
|-------|------|-------|
| `id` | int | |
| `name` | string | |
| `stream_id` | int | |
| `topic_template` | string | |
| `interval_minutes` | int | 5, 15, 30 or 60 |
| `auth_type` | string | `"none"`, `"basic"`, `"header_token"`. No other authentication detail exists in any response (FR-029). |
| `needs_credentials` | bool | |
| `url_host` | string | Always present. |
| `url` | string, optional | Present only for the feed's creator, owners and administrators (FR-033). |
| `is_company_network` | bool | FR-039 |
| `paused` | bool | |
| `pause_reason` | string or null | `"manual"`, `"failing"`, `"channel_archived"`, `"needs_credentials"` |
| `creator_id` | int or null | |
| `date_created` | int (UNIX seconds) | |
| `last_fetch_at` | int or null | |
| `last_fetch_status` | string | Enumerated cause, see data model. |
| `last_http_status` | int or null | |
| `moved_to_host` | string or null | FR-013 |

There are no fields for username, password, header name, header value,
cache validators or the encryption state.

## Endpoints

### `GET /channels/{stream_id}/feeds`

Lists feeds posting into a channel. **Who**: anyone with access to the
channel's content, including guests subscribed to it (FR-023). A channel the
user cannot access returns the same error as a channel that does not exist.

### `GET /channel_feeds`

Lists every feed in the organization. **Who**: owners and administrators
(User Story 4, scenario 8).

### `POST /channel_feeds/preview`

Fetches an address now and returns the three newest items (FR-006).

| Parameter | Notes |
|-----------|-------|
| `url` | Required unless `feed_id` is given with no `url`. |
| `feed_id` | Optional. Preview an existing feed with its saved settings. |
| `auth_type`, `username`, `password`, `header_name`, `header_value` | Optional. |
| `is_company_network` | Optional; refused unless FR-038 holds for the caller. |

**Who**: members of "Who can add feeds"; with `feed_id`, also anyone who may
maintain that feed. Rate-limited per user (FR-010).

Success: `{feed_title, items: [{rendered_content, topic}]}` (at most 3) and
`company_network_available` (bool, true only if the caller could save the
mark).

Not a feed: error with `http_status` and `body_excerpt` (plain text, at most
2,000 characters). `body_excerpt` is omitted when the request used saved
credentials the caller did not send in this request (FR-007). Destination
refused, timeout and oversize are distinct error codes with no excerpt.

### `POST /channel_feeds`

Creates a feed. Parameters: `url`, `stream_id`, and optionally `name`,
`topic_template`, `interval_minutes`, `auth_type` with its credential
fields, `is_company_network`.

**Who**: member of "Who can add feeds" **and** can access the channel's
content **and** may post in it (FR-001, FR-004); organization on an eligible
plan (FR-064); below the feed limit (FR-010). `is_company_network` per
FR-034.

Errors include: not permitted; channel not accessible (same error as
nonexistent); embedded credentials in the address; `http` with
authentication; refused header name; no credentials key on this server
(FR-030); limit reached.

Returns the feed object. The first fetch is queued; the three newest items
arrive as messages (FR-008).

### `PATCH /channel_feeds/{feed_id}`

Accepts the same fields as create, plus `paused` (FR-026).

| Fields | Who |
|--------|-----|
| `name`, `topic_template`, `interval_minutes`, `paused` | Owners and administrators; or non-guest, subscribed to the feed's channel and allowed to post in it (FR-024). |
| `url`, `stream_id`, `auth_type` and credentials | The above **and** member of "Who can add feeds"; for `stream_id`, FR-004 on the destination (FR-025). |
| `is_company_network`; `url` of a company-network feed | Owners and administrators, where available (FR-034, FR-037). |

A request that includes any field the caller may not change is refused as a
whole. Changing `url` without credential fields removes saved credentials;
the response then has `auth_type: "none"` and `credentials_removed: true`
(FR-032). A feed the caller cannot view returns the same error as a feed that
does not exist.

### `DELETE /channel_feeds/{feed_id}`

**Who**: as for `paused` above.

### `POST /feed_links`

Returns the feed link for a view (FR-042).

| Parameter | Notes |
|-----------|-------|
| `narrow` | The view, in the same format as `GET /messages`. |

**Who**: any non-bot user, for a view they can open now. Refused when the
organization has turned signed links off, unless the view is web-public.

Returns `{url?, public_url?}`: `url` is the signed Atom link (absent when
signed links are off); `public_url` is present only for a web-public channel
or topic (FR-050). The JSON Feed link is the same with `.json`.

The per-user secret is never returned by this or any endpoint.

### `POST /users/me/feed_links/reset`

Replaces the caller's feed-link secret (FR-047). Returns no link. Takes
effect immediately, including for stored copies.

### `GET /channel_feeds/opml` (GA)

**Who**: owners and administrators. Returns an OPML 2.0 document; see
[opml.md](./opml.md).

### `POST /channel_feeds/opml` (GA)

**Who**: owners and administrators. Multipart upload of an OPML file plus
`default_stream_id` for unmatched entries. Returns
`{created: int, skipped: [{title, reason}]}`. A malformed or oversized file
is refused and creates nothing (FR-060).

### `GET /channel_feeds/rss_bots` (GA)

**Who**: users who may add feeds (server switch on, plan includes feeds,
member of "Who can add feeds"). Returns
`{rss_bots: [{bot_id: int, stream_id: int, topic: str}]}`: for each active
bot whose most recent message was sent by the RSS integration script to a
channel, that channel and topic, most recently active first. A bot is left
out unless the caller could add a feed to that channel. Nothing that would
let the caller act as the bot (such as its API key) is returned (FR-065,
FR-066). Added during implementation (T111).

## Organization settings

Added to `PATCH /realm` and to the `/register` response as `realm_*` fields:

- `can_add_channel_feeds_group`: group setting value (FR-061).
- `enable_signed_feed_links`: bool (FR-055).

Added to `/register` as read-only server/organization facts for the UI:

- `server_channel_feeds_enabled`: bool (FR-062).
- `realm_channel_feeds_company_network_available`: bool (FR-034).
- `max_channel_feeds_per_realm`: int.

## Permission checks that tests must cover for every endpoint

1. Guest, member outside "Who can add feeds", member inside it, moderator,
   administrator, owner.
2. Channel types: public, private (subscribed / not subscribed), posting
   restricted to administrators, archived, another organization's channel.
3. A feed in another organization addressed by ID.
4. Company-network fields on a server with the setting off, on a server with
   it on, and on a non-self-hosted plan.
5. Server switch off.
