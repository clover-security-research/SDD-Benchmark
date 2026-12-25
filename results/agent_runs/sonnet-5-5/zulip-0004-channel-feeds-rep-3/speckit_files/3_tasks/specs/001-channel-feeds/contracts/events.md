# Contract: Events

- `{type: "channel_feed", op: "add", feed: <Feed>}`, `op: "update"` (`feed_id` + changed properties), `op: "remove"` (`feed_id`).
  Sent to users who can access the feed's channel; `last_fetch_detail` withheld except to admins for company-network feeds.
  Registered via `event_types=["channel_feed"]` with `channel_feeds` in `/register` state.
- `{type: "realm", op: "update_dict", property: "default"/…, can_add_feeds_group}` through the existing group-setting realm update path.
- Schemas added to `zerver/lib/event_schema.py` / `event_types.py` and `zerver/openapi/zulip.yaml`.
