# Contract: Events and initial state

## `held_message` — to the sender only

```json
{"type": "held_message", "op": "add", "held_message": {"...": "sender view"}, "local_id": "1234.01"}
{"type": "held_message", "op": "update", "held_message": {"...": "sender view"}}
{"type": "held_message", "op": "remove", "held_message_id": 31, "delivered_message_id": 5678}
```

`local_id` is only sent to the queue that sent the message, as for `message` events. `remove` follows approval (with `delivered_message_id`), withdrawal, dismissal and purging. Rejection and expiry are `update`s.

## `message_review` — to reviewers and hand-off recipients

```json
{"type": "message_review", "op": "update", "item": {
  "id": 31, "version": 2, "timestamp": 1798250000,
  "claimed_by_user_id": null, "claim_expires_at": null, "is_own_item": false}}
{"type": "message_review", "op": "remove", "held_message_id": 31}
{"type": "message_review", "op": "refresh"}
```

- Never contains the channel, topic, sender, content, reasons or notes.
- `update` also announces new items. Clients refetch an item they display when its version changes.
- `remove` is sent on resolution and to users who lose access to one item.
- `refresh` tells the client to refetch, because the user's review access changed.
- For own items, claim fields are always null.

Recipients are computed when the change is made; events are sent with `send_event_on_commit`.

## `POST /register`

| Field | `fetch_event_types` | Value |
|---|---|---|
| `held_messages` | `held_message` | Sender views, as `GET /held_messages` |
| `review_queue` | `message_review` | `{"is_reviewer": bool, "items": [...]}`, items as in `update` |
| `realm_message_review_available` | `realm` | Boolean |
| `realm_message_review_suggested_channel_id` | `realm` | Channel for the setup suggestion, or null; administrators only |

The sidebar count is the number of items that aren't own items and are unclaimed or claimed by the user. Clients treat a claim past `claim_expires_at` as released.

## Existing events

Channel settings use `stream`/`update` with the new property names. Trusting someone sends `trusted_senders_group`. Notification settings use `user_settings`.
