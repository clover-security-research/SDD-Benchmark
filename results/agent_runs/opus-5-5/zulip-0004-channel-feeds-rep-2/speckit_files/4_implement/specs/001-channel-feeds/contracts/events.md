# Contract: Real-time events

**Feature**: `001-channel-feeds` | Documented in `zerver/openapi/zulip.yaml` under `/events`.
Schemas are added to `zerver/lib/event_types.py`, and `check_*` validation is wired up in
`zerver/tests/test_events.py`.

## `channel_feed` event

Sent with `send_event_on_commit` to `can_access_stream_metadata_user_ids(feed.channel)`. For a
move between channels, the recipients are the union of both channels' audiences: users who
lose access get `remove`, and the rest get `update`. The event is split into two sends:

- **maintainers** of the feed (R17) get the full feed object, including `url`,
  `auth_username` and `auth_header_name`;
- **everyone else** gets the feed object without those fields (FR-035, FR-051).

No variant ever contains a secret (FR-032).

### op: add

```json
{"type": "channel_feed", "op": "add", "feed": <Feed object, see rest-api.md>}
```

### op: update

```json
{"type": "channel_feed", "op": "update", "feed_id": 17,
 "data": {"paused_reason": "by_user", "last_fetch_status": "ok", "...": "..."}}
```

`data` holds only the changed keys, after redaction for the recipient group. Fetch-state
changes (`last_fetch_time`, `last_fetch_status`, `last_fetch_error`,
`consecutive_failures`, `paused_reason`) are sent **only when the status code or
`paused_reason` changes**, not on every successful fetch. A healthy feed sends no events.

### op: remove

```json
{"type": "channel_feed", "op": "remove", "feed_id": 17}
```

## Realm setting event (existing mechanism)

`{"type":"realm","op":"update_dict","property":"default","data":{"can_add_feeds_group": <group setting value>}}`.
This comes from the standard `do_change_realm_permission_group_setting` path.

## Client handling (`web/src/server_events_dispatch.js`)

`channel_feed` events are passed to `channel_feeds_ui.handle_event(event)`. That function
updates the Feeds panel and the org settings list if they are open, and does nothing
otherwise. `apply_event` in `zerver/lib/events.py` ignores `channel_feed`, because feeds are
not part of `/register` state.
