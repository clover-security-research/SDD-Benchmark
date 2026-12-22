# Contract: Real-time events

Defined in `zerver/lib/event_types.py`, documented in
`zerver/openapi/zulip.yaml` (`/events`), verified by
`zerver/tests/test_events.py`, applied in `zerver/lib/events.py`
(`apply_event`) and dispatched in `web/src/server_events_dispatch.js`.
Recipients are computed at send time by
`incoming_feed_visible_user_ids(feed)` = active users with content
access to `feed.channel` ∪ realm owners/admins (FR-023, FR-047). Sent
with `send_event_on_commit`.

## `incoming_feed` / `add`

```json
{"type": "incoming_feed", "op": "add", "incoming_feed": { <Feed object without can_maintain> }}
```

`can_maintain` depends on the recipient, so it is **not** in events;
clients compute it from the same rules (subscription, admin, group
membership) for display only. The server remains authoritative.

## `incoming_feed` / `update`

```json
{"type": "incoming_feed", "op": "update", "incoming_feed_id": 17,
 "data": {"name": "New name", "paused": true, "paused_reason": "user"}}
```

`data` contains only changed public fields (never secrets; `url` is
redacted; `has_secret` reflects secret changes). Fetch-state changes
(`last_fetch_*`, `consecutive_failures`) are sent too, but only when
the *status category* changes (ok ↔ failing, paused), not on every
successful fetch, to avoid one event per feed per interval to every
subscriber.

On a channel move, users who can see the old channel but not the new
one receive `remove`; users who can now see it but couldn't before
receive `add`; others receive `update` with `channel_id`.

## `incoming_feed` / `remove`

```json
{"type": "incoming_feed", "op": "remove", "incoming_feed_id": 17}
```

## Existing events reused

- `realm` / `update_dict` for `can_add_incoming_feeds_group`.
- Feed Bot messages are ordinary `message` events.
- No event is sent for feed-link resets (the secret is server-only;
  previously copied links simply stop working).
