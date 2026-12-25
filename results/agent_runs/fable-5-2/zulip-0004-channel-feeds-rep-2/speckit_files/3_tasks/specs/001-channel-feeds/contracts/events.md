# Contract: Real-time events

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-14)

Typed in `zerver/lib/event_types.py`, checked in `zerver/lib/event_schema.py`,
documented under `/get-events` in `zerver/openapi/zulip.yaml`, and handled in
`web/src/server_events_dispatch.js` (FR-028).

## `channel_feed`

```text
{type: "channel_feed", op: "add",    channel_feed: <feed object>}
{type: "channel_feed", op: "update", channel_feed: <feed object>}
{type: "channel_feed", op: "remove", channel_feed_id: int, stream_id: int}
```

- `<feed object>` is exactly the object in [rest-api.md](./rest-api.md):
  the same fields as the feeds panel and no others. It never contains
  credentials.
- **Recipients**: users who can access the content of the feed's channel.
- **Two variants per change**: the creator, owners and administrators get
  the object with `url`; everyone else gets it without (FR-033).
- **Moving a feed between channels**: users who can access only the old
  channel get `remove`; users who can access only the new one get `add`;
  users with both get `update`.
- **Fetch state**: an `update` is sent when `last_fetch_status`, `paused`
  or `moved_to_host` changes, not on every successful fetch.
- Feeds are not part of the `/register` response. A client loads them with
  `GET /channels/{stream_id}/feeds` when it shows the panel and applies
  events after that. This matches the existing `realm_export` event.

## `realm` update events

`can_add_channel_feeds_group` and `enable_signed_feed_links` are sent through
the existing `realm` / `update` and `update_dict` events, like other
organization settings.

## No event

Resetting feed links sends no event: there is nothing for a client to update,
and the secret must not travel.
