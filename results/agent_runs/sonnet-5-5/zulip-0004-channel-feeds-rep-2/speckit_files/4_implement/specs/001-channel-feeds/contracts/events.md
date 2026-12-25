# Contract: Events

New event type `channel_feed` with `op` in `add | update | remove`, payload = feed object from [api.md](api.md) (`remove` carries `channel_feed_id` instead). Sent via `send_event_on_commit` to users who can access the feed's channel. Added to `zerver/lib/event_schema.py`, `zerver/tornado/event_queue.py` filtering, `/register` (`fetch_initial_state_data` supplies `channel_feeds` list when requested via `fetch_event_types`) and `docs`/OpenAPI event docs. Credentials never included; `has_credentials` only.
Realm property update events for `can_add_feeds_group` use the existing `realm op=update` mechanism.
