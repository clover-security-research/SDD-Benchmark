# Contract: Events and server configuration

## `channel_feed` events

Schemas are added to `zerver/lib/event_types.py`, `zerver/lib/events.py`
(`fetch_initial_state_data`, `apply_event`), `zerver/openapi/zulip.yaml` and
the web app's `server_events_dispatch`. `Feed` is the list representation in
[data-model.md](../data-model.md): it has `url_host`, never `url`, and nothing
derived from credentials.

```json
{"type": "channel_feed", "op": "add", "channel_feed": Feed}
{"type": "channel_feed", "op": "update", "channel_feed_id": 7, "data": {"paused": true}}
{"type": "channel_feed", "op": "remove", "channel_feed_id": 7, "stream_id": 42}
```

### Recipients

Always computed at send time from the feed's channel with
`can_access_stream_metadata_user_ids` — the users who can currently access
that channel.

| Situation | Events |
|---|---|
| Feed created / deleted | `add` / `remove` to the channel's audience. |
| Feed edited | `update` with only the changed public fields. A change of address sends `url_host` only. |
| Feed moved to another channel | `remove` to users who can access only the old channel, `add` to users who can access only the new one, `update` (`stream_id`) to users who can access both. |
| Fetch status changes (OK ↔ failing, auto-pause) | `update`. Not sent on every poll. |
| User gains access to a channel | `add` for each feed of that channel, sent with the existing channel-creation event for that user. |
| User loses access to a channel | No feed event: clients and `apply_event` drop the channel's feeds when they process the channel `delete` event. |
| Channel archived | `update` (`paused`, `paused_reason`) for its feeds. |

## `POST /register`

- `channel_feeds`: feeds in channels the user can access (present when the
  `channel_feed` event type is requested).
- `realm_can_add_channel_feeds_group`, updated through the existing
  `realm` `update_dict` event.
- `server_channel_feeds_enabled`: bool.
- `server_channel_feeds_company_network_allowed`: bool (always false on
  Zulip Cloud).
- The Feed Bot appears in `cross_realm_bots`.

## Operator configuration

| Name | Where | Default | Effect |
|---|---|---|---|
| `CHANNEL_FEEDS_ENABLED` | `/etc/zulip/settings.py` | `True` | Off: no fetching, management refused, feed links refused; nothing deleted. |
| `CHANNEL_FEEDS_ALLOW_COMPANY_NETWORK` | `/etc/zulip/settings.py` | `False` | Lets owners/administrators mark feeds; ignored on Zulip Cloud. |
| `CHANNEL_FEEDS_COMPANY_NETWORK_RANGES` | `/etc/zulip/settings.py` | `[]` | CIDR ranges that private destinations of marked feeds must fall in. |
| `channel_feeds_credentials_key` | `/etc/zulip/zulip-secrets.conf` | generated | Encrypts feed credentials. |
| `RATE_LIMITING_RULES` | `/etc/zulip/settings.py` | see research R-12 | Overrides the four new domains. |

## Feed Bot message contract

Item message (one per new item, at most 10 per fetch, then one
"and N more" message):

```text
**[<title>](<http/https link>)**
*<author> · <YYYY-MM-DD HH:MM> UTC*

<summary as Zulip Markdown, at most 1,000 characters>
```

Failure notice (one per failure run, edited when the feed is auto-paused):
feed name, address **host only**, HTTP status or error, and the first 500
characters of the response inside a code block. No mention of any kind can
result from feed-derived text in either message.
