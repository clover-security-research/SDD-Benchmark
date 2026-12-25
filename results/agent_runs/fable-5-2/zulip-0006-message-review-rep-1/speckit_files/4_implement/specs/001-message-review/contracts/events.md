# Contract: Real-time events and push

**Feature**: [../spec.md](../spec.md) | **REST objects**: [rest-api.md](./rest-api.md)

Events are delivered through the existing events system (`GET /events`,
`docs/subsystems/events-system.md`). Each event type is a pydantic model in
`zerver/lib/event_types.py`, is applied to `/register` state in `zerver/lib/events.py`, is
documented in `zerver/openapi/zulip.yaml`, and is verified in `zerver/tests/test_events.py`.

**Rule for every event in this file**: the recipient list is computed by the entitlement
functions in `zerver/lib/message_review.py` (research R-5) at the time the event is sent. Held
content is never placed in any other event type.

## 1. `held_message` — to the sender only

| `op` | Payload | Sent when |
|------|---------|-----------|
| `add` | `held_message: SenderHeldMessage`, `local_id: string \| null` | A message is held. `local_id` is included only in the event for the sending client's queue, so local echo can be reconciled. |
| `update` | `held_message: SenderHeldMessage` | The sender edits it on any device; a claim starts, ends or lapses (`status` changes, FR-018). |
| `remove` | `held_message_id`, `reason: "approved" \| "rejected" \| "withdrawn" \| "expired"`, `message_id: int \| null` | The item leaves the waiting state. `message_id` is set for `approved`. |

Never included: who claimed or resolved, hand-off notes, classifier output. The human-readable
"not approved" notice with the reviewer's reason arrives separately as a direct message from
Notification Bot (FR-037).

## 2. `review_queue` — to people entitled to review the item

| `op` | Payload | Sent when |
|------|---------|-----------|
| `add` | `item: ReviewQueueItem` | A message is held in a channel the user reviews; an item is handed to the user; the user becomes entitled (added to the review group, policy or group changed). |
| `update` | `item: ReviewQueueItem` | Sender edit (new `version`), claim, release, lapse, hand-off, classifier verdict or error. `can_trust` is computed per recipient. |
| `remove` | `held_message_id`, `reason: "approved" \| "rejected" \| "withdrawn" \| "expired" \| "access_removed"` | The item is resolved, withdrawn or expires; or this user stops being entitled (removed from the group, claim ended, hand-off to someone else for a non-reviewer). |

The count on the Review queue entry is the length of the client's `review_queue` state
(SC-008); there is no separate counter event.

## 3. Existing events that carry new fields

- `stream` `update` and `subscription` `update`: `review_policy`,
  `can_review_messages_group`, `can_skip_review_group`, with the existing recipients. The
  classifier mode and address are **not** sent in any event (FR-008).
- `user_settings` `update`: the two reviewer notification settings.
- `realm` `update`: nothing new; the default classifier address is not an event.
- `message`: on approval, the ordinary event for the delivered message, to the ordinary
  recipients, with mentions and notifications handled as for any new message (FR-033, FR-034).
- `user_group` `add` / `add_members`: when Approve & trust creates the trusted-senders group
  or adds a member, the existing events are sent.

## 4. Mobile push to reviewers

A new notification type sent through the existing push pipeline
(`zerver/lib/push_notifications.py`), outside the message-notification path.

Encrypted payload (and legacy payload) data:

```json
{
  "type": "review_queue",
  "realm_url": "https://example.zulipchat.com",
  "user_id": 12,
  "total": 3,
  "channels": [
    {"stream_id": 7, "name": "help", "count": 2},
    {"stream_id": 9, "name": "cs201-section-4", "count": 1}
  ]
}
```

- Visible text: for example "2 messages waiting in #help".
- Contains only counts and channel names: no sender, topic or content (FR-047).
- Sent to reviewers with `enable_review_queue_push_notifications`, for unclaimed items, no more
  often than the reviewer email (once per 10 minutes).

## 5. Compatibility

- Clients that do not request `held_messages` / `review_queue` in `fetch_event_types` receive
  neither state nor events.
- The delivered message event after approval is indistinguishable from a normal send, so
  existing clients and integrations need no change to read approved messages.
