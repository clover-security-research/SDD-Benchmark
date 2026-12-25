# Contract: Real-time events

**Feature**: [../spec.md](../spec.md) | **Research**: D19

Events are sent with `send_event_on_commit` (`zerver/tornado/django_api.py`) so they fire only after the database transaction commits. Types are defined in `zerver/lib/event_types.py` and checked in `zerver/lib/event_schema.py`; the web client types are in `web/src/server_event_types.ts`, and dispatch is in `web/src/server_events_dispatch.js`.

## Recipients

| Event | Recipients | Why |
|---|---|---|
| `held_message` add | The sender, and reviewers of the channel | Sender label and reviewer queue (FR-009, FR-015) |
| `held_message` update | Same as add | Edits, claims, releases, hand-offs, resolution, withdrawal (FR-010, FR-012, SC-003) |
| `held_message_count` | Each reviewer, and the handed-off recipient | Live count on the Review queue entry (FR-030) |

No other user receives any held message event. This is what keeps FR-008 true for the real-time path, and it is tested in `zerver/tests/test_message_review.py` by checking the recipient list of every event.

## Payload rules

- The sender's copy includes content and the label.
- Reviewers' copies include content, claim state, classifier verdict and reason, `has_mention`, and history.
- Events never include content for resolved, withdrawn, or expired items.
- Event payloads are the same across reviewers, except for the caller-relative `claim.state` field, which is computed by the client from `claimer_id` and the user's ID. The server sends `claimer_id` only.

## Example

```json
{
  "type": "held_message",
  "op": "update",
  "held_message_id": 123,
  "state": "PENDING",
  "version": 3,
  "claimer_id": 7,
  "claim_state": "claimed",
  "label": "In review"
}
```

## Ordering and freshness

- Updates carry `version`, so clients ignore out-of-order events for the same `held_message_id`.
- SC-003 requires visibility within 5 seconds of an edit. Events are sent on commit, so this depends on queue latency only.
