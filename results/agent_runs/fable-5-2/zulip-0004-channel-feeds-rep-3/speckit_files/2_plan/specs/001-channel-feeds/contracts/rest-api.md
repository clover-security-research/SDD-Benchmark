# Contract: Feed management REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All endpoints are under `/api/v1` (and `/json` for the web app), use the
existing authentication, return the standard
`{"result": "success" | "error", "msg": ...}` envelope, and are documented
in `zerver/openapi/zulip.yaml` with a changelog entry created by
`tools/create-api-changelog`. Names and shapes below are the contract for
implementation; the OpenAPI file is the final source of truth.

## Rules that apply to every endpoint

- If the feature is off for the server, or the organization's plan does
  not include it, every endpoint returns an error and performs no
  outbound request.
- "Not found" and "not visible to you" return the same error
  (`Invalid feed ID`, HTTP 400), as other Zulip object lookups do.
- Permissions are evaluated against the caller's access at the time of
  the request (FR-023). The feed's creator has no special rights.
- No response, error message or event ever contains a username,
  password, token, header value, or feed-link secret.
- Guests can list and read feeds in channels they can access; they
  cannot change anything.

## Feed object (public shape)

Returned by list endpoints, create, update, and events.

```json
{
  "id": 17,
  "stream_id": 12,
  "name": "Ward 7 status",
  "url_host": "status.example.org",
  "topic_template": "{feed}",
  "interval_minutes": 15,
  "auth_type": "none",
  "has_credentials": false,
  "needs_credentials": false,
  "is_company_network": false,
  "creator_id": 9,
  "date_created": 1798243200,
  "paused": false,
  "pause_reason": null,
  "last_fetch_at": 1798246800,
  "last_status": "ok",
  "consecutive_failures": 0
}
```

- `auth_type`: `"none" | "basic" | "header_token"`.
- `pause_reason`: `null | "manual" | "failing" | "channel_archived" | "needs_credentials"`.
- `last_status`: a category from a closed list (`ok`, `not_modified`,
  `http_<code>`, `timeout`, `dns`, `connection`, `tls`, `too_large`,
  `too_many_redirects`, `not_a_feed`, `blocked_address`, `cannot_post`,
  `needs_credentials`); never response text.
- `creator_id` may be `null`.

The **detail shape** adds `"url": "<full address>"` and is returned only
by `GET /channel_feeds/{feed_id}` to administrators and maintainers.

## `GET /channel_feeds`

List feeds.

| Parameter | Type | Notes |
|---|---|---|
| `stream_id` | int, optional | limit to one channel |

- With `stream_id`: caller must have content access to the channel (or
  be an administrator).
- Without: administrators get every feed in the organization; other
  users get feeds in channels whose content they can access.
- Response: `{"channel_feeds": [<feed object>, ...]}`.

## `GET /channel_feeds/{feed_id}`

- Caller must be able to view the feed.
- Response: `{"channel_feed": <feed object>}`; includes `url` only if the
  caller is an administrator or may maintain the feed. Administrators
  who cannot access a private channel's content receive the public shape
  plus `url`.

## `POST /channel_feeds/preview`

Fetch an address now and show what would be posted. Nothing is stored.

| Parameter | Type | Notes |
|---|---|---|
| `url` | string | required |
| `auth_type` | string | default `none` |
| `username`, `password` | string | for `basic` |
| `header_name`, `header_value` | string | for `header_token` |
| `is_company_network` | bool | default false |
| `feed_id` | int, optional | preview an edit of an existing feed |
| `topic_template` | string, optional | to show resolved topics |

- Requires membership in "Who can add feeds"; with `feed_id`, also the
  right to maintain that feed. `is_company_network: true` requires an
  administrator and the server capability; otherwise the request is
  refused before any outbound request.
- Saved credentials of `feed_id` are used only if no new credentials
  are supplied **and** the previewed address has the same scheme, host
  and port they were entered for.
- Uses the same reachability rules, limits and redirect handling as
  scheduled fetches. Rate limited per user.
- Success response:

```json
{
  "is_feed": true,
  "feed_title": "Ward 7 status",
  "items": [
    {"topic": "Ward 7 status", "content": "**[Title](https://…)**\n…", "rendered_content": "<p>…</p>"}
  ]
}
```

  At most three items, newest first, rendered exactly as they will be
  posted.
- Not-a-feed response (still `result: success`):

```json
{
  "is_feed": false,
  "failure": "not_a_feed",
  "status_code": 200,
  "body_excerpt": "<first 2,000 characters, as plain text>",
  "company_network_available": false
}
```

  `body_excerpt` is present only for responses actually received, is
  plain text for inert display, and is returned only to the caller.
  For blocked addresses (`failure: "blocked_address"`) there is no
  `status_code` and no `body_excerpt`. `company_network_available` is
  true only for an administrator on a server with the capability on.

## `POST /channel_feeds`

Create a feed.

| Parameter | Type | Notes |
|---|---|---|
| `url` | string | required |
| `stream_id` | int | required |
| `name` | string | optional; default feed title |
| `topic_template` | string | optional; default feed title |
| `interval_minutes` | int | 5, 15, 30 or 60; default 15 |
| `auth_type` and credential fields | | as in preview |
| `is_company_network` | bool | default false |

- Requires: "Who can add feeds"; content access to the channel **and**
  the caller's own permission to post in it; administrator plus server
  capability for the company-network mark; a configured credentials key
  when `auth_type` is not `none`; organization below its feed limit.
- The server performs its own fetch; the request fails if the address
  does not yield a feed. The three newest items are posted by the Feed
  Bot and all others are recorded as seen.
- Response: `{"channel_feed": <feed object>}`.
- Errors include: `url` with embedded username or password (message
  directs to the authentication fields), disallowed header name, line
  breaks in header name or value, no credentials key configured, feed
  limit reached, not permitted to post in channel.

## `PATCH /channel_feeds/{feed_id}`

Update a feed. All parameters optional.

| Parameter | Who may change it |
|---|---|
| `name`, `topic_template`, `interval_minutes`, `paused` | administrators; non-guest subscribers of the channel who may post in it |
| `url`, `stream_id`, `auth_type` and credential fields | the above **and** member of "Who can add feeds"; for `stream_id`, the caller must also satisfy the create rules for the destination |
| `url`, authentication of a company-network feed; `is_company_network` | administrators only (and server capability to set the mark) |

- Administrators without content access to a private channel may only
  send `paused`.
- Changing `url` to a different scheme, host or port discards saved
  credentials and sets `needs_credentials`, unless new credentials are
  supplied in the same request.
- Changing `url` or `stream_id` keeps the feed's seen-item record;
  nothing is reposted.
- Setting `paused: false` on a feed whose channel is archived, or that
  needs credentials, is refused with the reason.
- Response: `{"channel_feed": <feed object>}`.

## `DELETE /channel_feeds/{feed_id}`

- Administrators and maintainers. Messages already posted are kept.

## `GET /channel_feeds/export`

- Administrators only. Returns `text/x-opml` (OPML 2.0) as an
  attachment. Each outline: `text`, `type="rss"`, `xmlUrl`,
  `zulip:channel`, `zulip:topic`, `zulip:interval`, `zulip:authType`.
  No username, password or token.

## `POST /channel_feeds/import`

- Administrators only; `multipart/form-data` with one file (≤ 1 MB,
  ≤ 1,000 entries) and `default_stream_id`. Rate limited per user.
- Each entry is created under the same rules as `POST /channel_feeds`
  with the caller as the acting user. The company-network mark is never
  set. Entries with an authentication type are created paused with
  `needs_credentials`.
- Response:

```json
{
  "created": [{"name": "…", "channel_feed_id": 31}],
  "needs_attention": [{"name": "…", "channel_feed_id": 32, "reason": "needs_credentials"}],
  "skipped": [{"name": "…", "reason": "cannot_post_in_channel"}]
}
```

- Malformed, oversized or hostile files are rejected with a generic
  error that reveals no server-side detail.

## `GET /channel_feeds/rss_bot_suggestion`

- Requires "Who can add feeds".
- Response: `{"suggestion": {"stream_id": 12, "topic": "news", "bot_user_id": 44, "can_deactivate_bot": true}}`
  or `{"suggestion": null}`. Only channels the caller can access are
  considered.

## `POST /users/me/feed_links`

Issue feed links for a view.

| Parameter | Type | Notes |
|---|---|---|
| `narrow` | JSON list of narrow terms | same format as `GET /messages` |

- The server checks that the caller can open the view now. Narrows that
  cannot be expressed as a feed link (for example containing `near`,
  `with` or `id`) are refused.
- Response:

```json
{
  "atom_url": "https://example.zulipchat.com/feed/channel/12-design/topic/release.atom?u=9&sig=…",
  "json_url": "https://example.zulipchat.com/feed/channel/12-design/topic/release.json?u=9&sig=…",
  "public_atom_url": null,
  "public_json_url": null
}
```

  The `public_*` fields are non-null only for a web-public channel or
  topic in an organization that allows web-public access.

## `POST /users/me/feed_links/reset`

- Replaces the caller's feed-link secret; all previously issued links
  stop working. Recorded in the audit log.

## Realm setting

`PATCH /realm` accepts `can_add_channel_feeds_group` (group-setting
value; the everyone-including-guests group is not allowed).

## `POST /register` additions

| Field | Meaning |
|---|---|
| `realm_can_add_channel_feeds_group` | the setting above |
| `server_channel_feeds_enabled` | feature on for this server and organization plan |
| `server_channel_feeds_credentials_available` | a credentials key is configured |
| `server_channel_feeds_company_network_enabled` | operator has enabled and scoped company-network feeds |
| `max_channel_feeds_per_realm` | feed limit |

Feeds themselves are not part of the register response.
