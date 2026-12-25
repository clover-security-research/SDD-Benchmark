# Contract: REST API for channel feeds

All endpoints are under `/api/v1` (and `/json` for the web app), use the
repository's standard authentication and `typed_endpoint` validation, and are
documented in `zerver/openapi/zulip.yaml` with a feature-level changelog
entry. Field shapes are in [data-model.md](../data-model.md) ("API
representation of a feed").

Rules that hold for **every** endpoint here:

- If `CHANNEL_FEEDS_ENABLED` is false: error, nothing changes.
- A feed in a channel the requester cannot access is treated as not existing
  (same error as an unknown ID).
- No response, error message or event contains a username, password or
  header-token value. `url` appears only where stated.
- Guests can read (subject to channel access) and never write.

## `GET /channel_feeds`

Feeds in channels the requester can currently access. Optional `stream_id`
filter (requester must be able to access that channel).

Response: `{"channel_feeds": [Feed, …]}` — no `url`.

## `GET /channel_feeds/{feed_id}`

Response: `{"channel_feed": Feed + last_fetch_time [+ url]}`.
`url` is present only for the feed's creator (while active) and for
owners/administrators.

## `POST /channel_feeds/preview`

Fetches immediately, exactly as a scheduled fetch would, and stores nothing.

| Parameter | Notes |
|---|---|
| `url` | Required unless `feed_id` is given without changing the address. |
| `feed_id` | Optional: preview an existing feed. Saved credentials are used only if `url` is omitted or has the same origin; requester must be allowed to edit the feed's address. |
| `auth_type`, `auth_username`, `auth_password`, `auth_header_name`, `auth_header_value` | Optional. |
| `is_company_network` | Owners/administrators only, and only where the server allows it; otherwise refused. |

Rate limit: `channel_feed_preview_by_user`. Requires membership in
`can_add_channel_feeds_group` (owners/administrators always qualify).

Success: `{"feed_title": str, "items": [{"rendered_content": html, "topic": str}] (≤ 3)}`.

Failure to read a feed: an error response with
`code: "CHANNEL_FEED_FETCH_FAILED"`, `error_code` (research R-17),
`http_status` (nullable), `response_excerpt` (≤ 2,000 characters, plain
string, credentials redacted) and `company_network_available: bool` (true
only if the requester could set the mark and the failure was
`unreachable_from_internet`). Clients must insert `response_excerpt` as text.

## `POST /channel_feeds`

Parameters: `url`, `stream_id`, `name`?, `topic_template`?,
`interval_minutes`? (5/15/30/60, default 15), `auth_*`?,
`is_company_network`?.

Checks, in order: feature enabled → not guest and in
`can_add_channel_feeds_group` → plan allows → rate limit
`channel_feed_create_by_user` → requester can access **and post in**
`stream_id` → validation ([data-model.md](../data-model.md)) → company-network
rule → live fetch succeeds.

Effect: feed created; three newest items posted by the Feed Bot; all other
current items remembered; audit entry; `channel_feed` `add` event.
Response: `{"channel_feed_id": int}`.

## `PATCH /channel_feeds/{feed_id}`

Any subset of: `name`, `topic_template`, `interval_minutes`, `paused`, `url`,
`stream_id`, `auth_type`, `auth_username`, `auth_password`,
`auth_header_name`, `auth_header_value`, `is_company_network`.

| Changed field | Who |
|---|---|
| `name`, `topic_template`, `interval_minutes`, `paused` | Any maintainer: active creator, owner/administrator, or non-guest subscribed to the feed's channel. |
| `url`, `stream_id`, `auth_*` | Maintainer who is also in `can_add_channel_feeds_group`. For `stream_id`, must be able to post in the destination. |
| `is_company_network` | Owner/administrator, where the server allows it. |

A request is evaluated as a whole: if any changed field is not permitted,
nothing is applied. Side effects (credential removal on origin/auth change,
mark removal on address change by a non-administrator, validator reset) are
listed in [data-model.md](../data-model.md) and are reported in the response
as `{"credentials_removed": bool, "company_network_removed": bool}`.
Resuming a feed with `needs_credentials` requires credentials or
`auth_type=none` in the same or an earlier request.
Audit entry with changed field names; `channel_feed` `update` event (or
`remove`/`add` to the affected audiences when the channel changes).

## `DELETE /channel_feeds/{feed_id}`

Any maintainer. Audit entry; `remove` event. Posted messages stay.

## `GET /channel_feeds/opml`

Owners/administrators. Returns `application/xml` OPML 2.0 with, per feed:
name, address, channel name, topic, interval, authentication type and header
name. Never credentials.

## `POST /channel_feeds/opml`

Owners/administrators. Multipart upload `file`, plus `default_stream_id`.
Rejected as a whole (no feeds created) if: larger than 1 MB, not well-formed,
contains a DTD/entity/external reference, has more than 500 feed entries, or
any entry fails validation. The importer must be able to post in every
destination channel. Imported feeds: creator = importer; never
company-network; authentication type ≠ none → paused with
`needs_credentials`.
Response: `{"created": int, "needing_credentials": int}`.

## `POST /feed_links`

Any user including guests. Parameter `narrow` (same format as
`GET /messages`). Refused if the requester cannot currently open that view
or the narrow uses an operator that feed links do not support.

Response: `{"url": str, "json_url": str, "public_url": str | null}`.
`public_url` is non-null only for a web-public channel or topic in an
organization that allows anonymous access. The secret is never returned.

## `POST /users/me/feed_links/reset`

Replaces the requester's feed-link secret. Audit entry
`USER_FEED_LINKS_RESET`. Response: success only.

## Changes to existing endpoints

- `PATCH /realm`: `can_add_channel_feeds_group` (standard group-setting
  semantics; values including guests are rejected).
- `POST /register`: `channel_feeds` (when `channel_feed` events are
  requested), `realm_can_add_channel_feeds_group`,
  `server_channel_feeds_enabled`,
  `server_channel_feeds_company_network_allowed`; Feed Bot in
  `cross_realm_bots`.
