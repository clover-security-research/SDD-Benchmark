# Contract: REST API

Endpoints use `rest_path`, so each exists under `/api/v1/` and `/json/`. All are documented in `zerver/openapi/zulip.yaml`. Permissions are in [permissions.md](./permissions.md).

## ChannelFeed object

```json
{
    "id": 17,
    "stream_id": 12,
    "creator_id": 9,
    "name": "Status page",
    "topic": "{feed}",
    "address": null,
    "address_host": "status.example.com",
    "is_address_private": true,
    "auth_type": "header",
    "auth_header_name": "X-Token",
    "has_saved_credentials": true,
    "is_company_network": false,
    "interval_minutes": 15,
    "paused_reason": null,
    "last_fetch_status": "http_error",
    "last_http_status": 503,
    "last_fetch_at": 1798300000,
    "last_success_at": 1798290000,
    "failing_since": 1798291000,
    "site_moved": false,
    "date_created": 1798200000
}
```

`address` is null when private. Usernames and secrets are never present, in any response, for anyone.

## Channel feeds

### `GET /channel_feeds`

Optional `stream_id`. Returns `{"channel_feeds": [ChannelFeed]}` for channels the user can see.

### `POST /channel_feeds`

| Parameter                                             | Required | Notes                                                           |
| ----------------------------------------------------- | -------- | --------------------------------------------------------------- |
| `address`                                             | Yes      |                                                                 |
| `stream_id`                                           | Yes      |                                                                 |
| `name`, `topic`, `interval_minutes`                   | No       | Defaults: feed title, `{feed}`, 15                              |
| `is_address_private`                                  | No       | Can only add protection; automatic classification still applies |
| `auth_type`, `username`, `secret`, `auth_header_name` | No       |                                                                 |
| `is_company_network`                                  | No       |                                                                 |

Returns `{"channel_feed": ChannelFeed}`. The first fetch is queued on commit; its result arrives as an event.

### `PATCH /channel_feeds/{channel_feed_id}`

Same parameters, all optional, plus `paused` (boolean). The saved secret is never carried over to a new address, authentication type, username or header name:

- A new `address` with no authentication parameters discards the saved credentials and sets `auth_type` to `none`.
- Authentication parameters that need a secret, sent without `secret`, are refused with `CHANNEL_FEED_SECRET_REQUIRED` and nothing changes.
  Returns the updated object, including `company_network_cleared: true` when FR-032 applied.

### `DELETE /channel_feeds/{channel_feed_id}`

Deletes the feed and its item history. Messages already posted remain.

### `POST /channel_feeds/preview`

Takes the parameters of `POST`, with `stream_id` optional. With `channel_feed_id`, omitted values come from the saved feed; a changed address never uses saved credentials.

Success:

```json
{
    "status": "ok",
    "feed_title": "Example status",
    "resolved_address_is_private": false,
    "items": [{"topic": "Example status", "rendered_content": "<p>…</p>"}]
}
```

A fetch that fails is a _successful request_ with a different status:

```json
{
    "status": "not_a_feed",
    "http_status": 200,
    "body_excerpt": "<html>…",
    "can_mark_company_network": false
}
```

- `body_excerpt` is at most 2,000 characters, with submitted credentials removed in raw, URL-encoded and Base64 forms. It is null when saved credentials or a saved private address were used.
- Clients must insert `body_excerpt` as text, never as HTML.
- `can_mark_company_network` is true only if this user could set the mark and the destination was refused or unreachable.

## OPML

### `GET /channel_feeds/opml`

Returns `text/x-opml` as an attachment.

```xml
<opml version="2.0" xmlns:zulip="https://zulip.com/ns/channel-feeds">
  <head><title>Channel feeds</title></head>
  <body>
    <outline type="rss" text="Status page" xmlUrl="https://status.example.com/feed"
             zulip:channel="infra" zulip:topic="{feed}" zulip:interval="15"
             zulip:authType="none" zulip:companyNetwork="false" zulip:needsReentry=""/>
  </body>
</opml>
```

A private address becomes `xmlUrl=""` with `zulip:host`. `zulip:needsReentry` lists `address`, `credentials` or both. Header names are omitted with the secrets. No username ever appears.

### `POST /channel_feeds/opml`

Multipart `file`, `fallback_stream_id`, and `confirm_company_network` (default false). Limits: 1 MB, 500 entries.

```json
{
    "created": [{"name": "Status page", "channel_feed_id": 31}],
    "redirected_to_fallback": [{"name": "Blog", "channel_feed_id": 32}],
    "needs_attention": [{"name": "Internal CI", "channel_feed_id": 33, "reasons": ["credentials"]}],
    "skipped": [{"name": "News", "reason": "duplicate"}],
    "company_network_unconfirmed": 2
}
```

- A feed can appear in more than one of the lists that describe created feeds.
- An unsafe or malformed file is refused whole. An invalid entry is skipped with its reason.
- A duplicate has the same plain address, channel and topic. Private addresses cannot be compared and are not treated as duplicates.
- An entry marked company-network without confirmation is created paused, without the mark.

## Replacing `zulip_rss`

### `GET /channel_feeds/rss_bots`

Returns `{"rss_bots": [{"bot_user_id", "stream_id", "topic", "can_deactivate"}]}`.

## Feed links

### `POST /feed_links`

`narrow`: the array format used by `GET /messages`. A POST, because it can create the user's secret.

```json
{
    "atom_url": "https://org.example.com/feed/channel/12-infra.atom?u=9&sig=…",
    "json_url": "https://org.example.com/feed/channel/12-infra.json?u=9&sig=…",
    "public_atom_url": null,
    "public_json_url": null
}
```

The public addresses are set only when the channel is web-public now. The narrow must be one the user can open.

### `POST /feed_links/reset`

Replaces the secret. All existing links stop working immediately.

## Organization setting

`PATCH /realm` accepts `can_add_feeds_group` in the usual group-setting format.

## Changes to `POST /register`

- `realm_can_add_feeds_group`
- `server_channel_feeds_enabled`
- `realm_channel_feeds_available`: whether the plan includes the feature
- `realm_channel_feeds_company_network_allowed`
- Feed Bot in `cross_realm_bots`

Feeds themselves are not included; request `GET /channel_feeds`.

## Events

```json
{"type": "channel_feed", "op": "add", "channel_feed": {}}
{"type": "channel_feed", "op": "update", "channel_feed": {}}
{"type": "channel_feed", "op": "remove", "channel_feed_id": 17}
```

- Sent only to users who can see the feed's channel.
- `update` carries the whole object, so there is no partial state to combine.
- After a move, users who can see only the old channel get `remove`, and users who can see only the new one get `add`.
- To limit traffic, a fetch sends an event only when the status, pause or outage state changes, not for each success. `last_fetch_at` in an open panel is as of the last request or event.

## Errors

New errors use existing `JsonableError` codes unless a client must tell them apart: `CHANNEL_FEEDS_DISABLED`, `CHANNEL_FEED_LIMIT_REACHED`, `CHANNEL_FEED_SECRET_REQUIRED`, `CHANNEL_FEED_KEY_MISSING`. Messages never repeat a submitted address or credential, because 400 responses are logged.
