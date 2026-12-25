# Contract: REST API

Endpoints exist under `/api/v1` and `/json` through `rest_path`, are documented in `zerver/openapi/zulip.yaml`, and have changelog entries created by `tools/create-api-changelog`. Errors are standard Zulip JSON errors. All return an error if the feature is off for the server or plan.

## Feed object

```json
{
  "id": 7, "name": "Jenkins", "host": "ci.example.com", "is_private_url": true,
  "stream_id": 12, "topic": "{feed}", "interval_minutes": 15,
  "auth_type": "header", "auth_header_name": "X-Token",
  "on_company_network": false, "creator_id": 10, "date_created": 1798156800,
  "status": "failing", "pause_reason": null,
  "last_checked_at": 1798160400, "last_success_at": 1798150000,
  "last_error": "http_error", "last_http_status": 503, "can_maintain": true
}
```

`status`: `pending`, `healthy`, `failing`, `paused`. `pause_reason`: `manual`, `failures`, `needs_secrets` or null. The object **never** contains the address, username, password or header value. This applies to every caller, including the creator.

## Permissions

One module, `zerver/lib/channel_feeds/access.py`, holds these rules. A feed the caller cannot list gives the same "Invalid feed ID" error as one that does not exist.

| Action | Rule |
|---|---|
| List | Non-guest with content access to the channel, or administrator |
| Preview a new feed, add | In `can_add_channel_feeds_group` |
| Destination channel (add, move, import) | Caller passes `access_stream_by_id` (content access) **and** `access_stream_for_send_message`, and `check_for_can_create_topic_group_violation` for a new topic. A template with `{author}` always requires permission to start topics. The channel's topic policy (empty topic required or forbidden) is also checked. No administrator exception |
| Edit, pause, resume, delete, preview an edit | Administrator; or non-guest who can read and currently post in the feed's channel and is subscribed or is the creator |
| Set, or preview with, `on_company_network` | Administrator, and the option is available on this server |
| Export, import | Administrator |
| Feed links | Any user who can open the view, including guests; bots may not |

## Endpoints

| Method and path | Parameters | Returns |
|---|---|---|
| `GET /channel_feeds` | `stream_id?` | `feeds` |
| `POST /channel_feeds/preview` | feed parameters; `feed_id?` for an edit | See below |
| `POST /channel_feeds` | feed parameters | `feed` |
| `PATCH /channel_feeds/{feed_id}` | any feed parameters, `paused?` | `feed`, `credentials_discarded`, `company_network_removed` |
| `DELETE /channel_feeds/{feed_id}` | | |
| `GET /channel_feeds/export` | | `opml`, `omitted_count`, `needs_secrets` (feed names) |
| `POST /channel_feeds/import` | file; `fallback_stream_id` | `results` |
| `POST /feed_links` | `narrow` | `atom_url`, `json_url`; `public_atom_url`, `public_json_url` for web-public channels and topics |
| `POST /feed_links/reset` | | |

Feed parameters: `url`, `is_private_url?`, `name?`, `stream_id`, `topic?`, `interval_minutes?`, `auth_type?`, `username?`, `password?`, `auth_header_name?`, `auth_header_value?`, `on_company_network?`.

- `url` must be `http` or `https`. User information in it is moved into Basic authentication for the request, and the address is private.
- In `PATCH`, omitting `url` keeps the address. `is_private_url` is accepted only with `url`.
- Header names must be RFC 9110 tokens and not `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Upgrade`, `TE`, `Trailer`, `Expect`, `Proxy-*`, `X-Forwarded-*`, `Forwarded`, `Cookie`, `Accept-Encoding`, `X-Smokescreen-*` or `If-*`. Values may not contain control characters.
- Import entries report `created`, `created_needs_secrets`, or `error` with a message, plus `ignored` (mark, credentials) and whether the fallback channel was used. One bad entry does not stop others.

## Preview response

```json
{
  "status": "ok", "http_status": 200, "feed_title": "Jenkins",
  "suggested_topic": "Jenkins", "is_private_url": false,
  "sends_credentials_unencrypted": false,
  "items": [{"topic": "Jenkins", "rendered_content": "<p>…</p>"}]
}
```

On failure: `status: "error"`, `error`, `http_status?`, and `response_excerpt?` (at most 2,000 characters, plain text). The excerpt is present only when a site actually answered, **and** no saved credential or saved private address was used, **and** the refusal did not come from our own network rules or proxy.

## Limits

`RATE_LIMITING_RULES` domains: `channel_feed_fetch_by_user` (10/min), `channel_feed_fetch_by_realm` (30/min). At most 2 simultaneous previews per server. `MAX_CHANNEL_FEEDS_PER_REALM = 1000`, checked under a lock on the realm row.

## Register and events

- `/register` with `realm`: `realm_can_add_channel_feeds_group`, `realm_channel_feeds_available`, `server_channel_feeds_company_network_available`.
- Event `{"type": "channel_feeds", "stream_id": 12}`: refetch that channel's feeds. It has no other data.

## Server settings

| Setting | Default |
|---|---|
| `CHANNEL_FEEDS_ENABLED` | `True` |
| `CHANNEL_FEEDS_APPROVED_NETWORKS` | `[]` (CIDR strings) |
| `CHANNEL_FEEDS_DENIED_NETWORKS` | `[]` |
| `MAX_CHANNEL_FEEDS_PER_REALM` | `1000` |
| secret `channel_feeds_encryption_key` | generated |
