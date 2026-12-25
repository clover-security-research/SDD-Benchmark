# Contract: Events and state

- Event `{"type":"channel_feed","op":"add"|"update"|"remove","feed":<public feed>}` (for `remove`: `feed_id`). Sent to users who can access the feed's channel; never contains secrets or URL query/userinfo. A move between channels sends `remove` to users who lost access and `add` to those who gained it.
- `/register` with `fetch_event_types` containing `channel_feed` returns `channel_feeds: [<public feed>]` restricted to accessible channels; also `realm_can_add_feeds_group`, `realm_channel_feeds_enabled` (false ⇒ UI hidden).
- Realm `update_dict` event for `can_add_feeds_group` follows the existing group-setting event shape.
- Schema registered in `zerver/lib/event_schema.py` and checked by `EventsRegisterTest`; documented in `zerver/openapi/zulip.yaml` events section.
