# Contract: Real-time events

Events are sent with `send_event_on_commit`, declared in
`zerver/lib/event_types.py` / `zerver/lib/event_schema.py`, applied to
register state in `zerver/lib/events.py` (`apply_event`), documented in
`zerver/openapi/zulip.yaml`, and covered in
`zerver/tests/test_events.py`. Objects are defined in
[rest-api.md](./rest-api.md).

**Recipient rule (FR-057)**: the recipient list of every event below is
computed at send time by one helper,
`get_user_ids_who_can_review_held_message(held_message)` (active recursive
members of the channel's review group, minus the sender, plus the current
hand-off claim holder), or is exactly `[sender.id]`. No event about a held
message is ever sent to a channel's subscribers.

## `held_message` — to the sender only

| `op` | Payload | When |
|---|---|---|
| `add` | `held_message: HeldMessageForSender`, `local_id?`, `queue_id?` | A message was held. `local_id` lets the sending client replace its local echo. |
| `update` | `held_message: HeldMessageForSender` | Own edit applied (other devices); `review_state` changed because of claim, release, lapse or hand-off. |
| `remove` | `held_message_id`, `outcome`, `rejection_reason?`, `message_id?`, `stream_id`, `topic` | Approved (`message_id` set; the ordinary `message` event is sent separately), rejected, expired or withdrawn. |

The payload never contains who claimed, approved or rejected.

## `review_queue_item` — to people allowed to review the item

| `op` | Payload | When |
|---|---|---|
| `add` | `item: HeldMessageForReviewer` | Held; or the user became able to review it by hand-off. |
| `update` | `item: HeldMessageForReviewer` | Sender edit (new `version`), claim/release/lapse/hand-off, classifier result or failure. |
| `remove` | `held_message_id`, `reason` (`"approved" | "rejected" | "withdrawn" | "expired" | "access_lost"`) | Resolved; or a hand-off recipient's claim ended. |

`permitted_actions` inside `item` is per recipient, so the event is built
once per distinct capability set (review-group members who may trust,
those who may not, the hand-off holder).

Clients maintain `review_queue.pending_count` from `add`/`remove`. A user
who becomes or stops being a reviewer through a group or channel-setting
change learns it from the existing `user_group` / `stream` events and
re-fetches `GET /held_messages/review_queue`; the server does not replay
items.

## Changed events

- `stream` `op: update`: new properties `review_policy`,
  `can_review_messages_group`, `can_skip_message_review_group`,
  `trusted_senders_group_id`, `message_review_classifier_mode`,
  `message_review_effective_classifier`. `message_review_classifier_url` is
  sent only to users who can administer the channel.
- `realm` `op: update`: `message_review_default_classifier_url` (to
  administrators only), `enable_message_review`.
- `user_settings` / `realm_user_settings_defaults`: the two new booleans.
- `onboarding_steps`: `intro_message_review_banner`.

## What is deliberately not sent

- No `message`, `update_message_flags`, typing, unread or notification
  event exists for a held message before approval.
- No event tells a mentioned user about a held message.
- Classifier fields and history never appear in `held_message` events.
