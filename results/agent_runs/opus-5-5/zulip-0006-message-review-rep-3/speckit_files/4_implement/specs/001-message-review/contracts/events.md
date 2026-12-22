# Contract: Real-time events (Message Review)

Each event is defined as a Pydantic model in `zerver/lib/event_types.py`, documented in
`zerver/openapi/zulip.yaml` (`GET /events`), handled in `zerver/lib/events.py`
(`fetch_initial_state_data` / `apply_event`) and covered by `zerver/tests/test_events.py`.
Events are sent with `send_event_on_commit`, so a rolled-back transaction never leaks an
event (FR-041).

## Audience rules

| Event | Recipients |
|---|---|
| `held_messages` | The sender only. |
| `review_queue` | The current reviewers of the item's channel (recursive members of `can_review_messages_group`, excluding the sender), plus the hand-off claimer if there is one. On a hand-off or a release of a hand-off, the users who lose visibility get `remove`. |

Neither event is ever sent to other channel subscribers. Held items produce **no**
`message`, `update_message`, `typing` or notification events (FR-010, FR-036).

## Register

`POST /register` with `fetch_event_types` including these types:

- `held_messages`: `{"held_messages": HeldMessageForSender[]}`
- `review_queue`: `{"review_queue": {"can_review_any_channel": bool, "unclaimed_count": int, "items": ReviewQueueItem[] (≤200, oldest first), "has_more": bool}}`

The object definitions are in [rest-api.md](./rest-api.md).

## `held_messages` (sent to the sender)

```json
{"type": "held_messages", "op": "add", "held_message": HeldMessageForSender}
{"type": "held_messages", "op": "update", "held_message": HeldMessageForSender}
{"type": "held_messages", "op": "remove", "held_message_id": 123,
 "reason": "approved" | "rejected" | "withdrawn" | "expired" | "auto_rejected",
 "message_id": 456,            // approved only
 "rejection_reason": "string"  // rejected / auto_rejected; may be null
}
```

- `update` is sent on edits and when `status` flips between `waiting` and `in_review`
  (claim, release, lapse, hand-off) (FR-011, US3 AS4).
- The claimer's identity and classifier details are **never** included.

## `review_queue` (sent to reviewers)

```json
{"type": "review_queue", "op": "add", "item": ReviewQueueItem}
{"type": "review_queue", "op": "update", "item": ReviewQueueItem}
{"type": "review_queue", "op": "remove", "held_message_id": 123,
 "state": "approved" | "rejected" | "withdrawn" | "expired",
 "resolved_by_user_id": 7 | null, "resolved_by_kind": "user" | "classifier" | "system" | null,
 "resolved_via": "queue" | "email" | "classifier" | "automatic" | null,
 "resolved_at": 1765500000}
{"type": "review_queue", "op": "update_permissions", "can_review_any_channel": bool}
```

- `update` is sent for edits, claim, release, lapse, hand-off (to the remaining audience) and
  classifier results.
- `can_approve_and_trust` is computed per recipient, so one `update` may be sent with different
  payloads to different users.
- `update_permissions` is sent when a user's review rights change (role, groups, channel
  settings), so the client can show or hide the Review queue entry. The client then refetches
  `GET /review_queue`.

## Existing events extended

- `stream` `op: "update"`: new `property` values `message_review_policy`,
  `can_review_messages_group`, `can_skip_message_review_group`,
  `message_review_classifier_mode`, and `message_review_classifier_url` (sent to realm admins only).
- `realm` `op: "update_dict"`: `message_review_classifier_url` (admins only).
- `user_settings` `op: "update"`: the two new notification settings.
