# Contract: Message Review Real-Time Events

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R11

Events use the existing Zulip event system (`zerver/lib/events.py`, `zerver/lib/event_types.py`, `send_event_on_commit`). Every event is sent only to users who may see the held item (FR-042), never broadcast to a channel.

## Recipients

| Event | Recipients |
|---|---|
| `held_message_added` | Sender, channel reviewers |
| `held_message_updated` (edit, claim, release, hand-off, classifier verdict) | Sender, channel reviewers, previous and current claimer, hand-off recipient |
| `held_message_resolved` (approve, reject, withdraw, expire) | Sender, channel reviewers, previous claimer, hand-off recipient |
| `review_queue_count` | The reviewer whose waiting count changed (FR-037) |

The sender receives `held_message_updated` for "In review" changes (FR-015). Reviewers never receive the sender's identity beyond what the queue already shows.

## Payloads

Each event carries the held item ID and the fields needed to update the client without a reload. `held_message_resolved` carries the resulting state and, when approved, the delivered message ID so the sender's view can swap the held item for the message.

`review_queue_count` carries `{waiting_count}` for the requester only. This is the live badge count (FR-037).

## Initial state

On event queue registration, the initial state includes:

- `review_queue_count` for the user (FR-037, badge without reload).
- `review_enabled`: a boolean, so clients show the Review queue entry only to users who review at least one channel (FR-018).

## Push and email are separate

Push and email are not events. They are defined in research R8 and in the reviewer notification flow. This contract covers only in-app real-time updates.

## Privacy checks

- No event includes content for users outside the recipient list above.
- The payload for the count event carries no channel content, only a number.
- Add a test per event that asserts the recipient set, and an assertion that a non-recipient user receives no event (SC-002).
