# Contract: Real-time events (Message Review)

Defined in `zerver/lib/event_types.py`, applied in `zerver/lib/events.py`
(`apply_event` and `fetch_initial_state_data`), and documented under
`/get-events` in `zerver/openapi/zulip.yaml`. Every event and op is
covered in `zerver/tests/test_events.py` (`BaseAction` verify pattern)
(FR-042, SC-009).

The recipient rules are the security contract. Content-bearing events
go **only** to the users listed.

## `held_messages` (sender only)

| op | Payload | Sent when |
|---|---|---|
| `add` | `held_messages: [HeldMessage (sender view)]` | Message held. |
| `update` | `held_message: HeldMessage (sender view)` | Sender edit; claim, release, lapse or hand-off (the status label changes). Classifier results are never sent to the sender. |
| `remove` | `held_message_id`, `state` (`approved` \| `rejected` \| `withdrawn` \| `expired`), `message_id?`, `reason?` | Terminal transition. |

Recipients: `[held.sender_id]`.

## `review_queue`

| op | Payload | Sent when |
|---|---|---|
| `add` | `held_messages: [HeldMessage (reviewer view)]` | New pending item; hand-off to a user who is not a channel reviewer. |
| `update` | `held_message: HeldMessage (reviewer view)` | Edit, claim, release, lapse, hand-off, classifier verdict or error. |
| `remove` | `held_message_ids: [int]` | Terminal transition; the recipient lost access (removed from the review group, hand-off claim released). |

Recipients: active members of the channel's `can_review_messages_group`
(recursive), **excluding the sender** (FR-034), plus the active
hand-off claimer. Computed at event time inside the same transaction
(`send_event_on_commit`).

Every `review_queue` event also carries `count: int`, the recipient's
new `review_queue_count`. Because counts are per user, events are sent
per user, or grouped by users with equal counts. This drives the live
badge (US5 AS8).

## Changed events

- `stream` / `op: update`: new properties `review_policy`,
  `can_review_messages_group`, `can_skip_review_group`,
  `review_trusted_senders_group_id`, `review_classifier_mode`. The
  classifier URL is sent only to channel administrators, through the
  same split as other admin-only stream fields.
- `realm` / `op: update_dict`: `message_review_classifier_url` (admins
  only).
- `user_settings` / `op: update`: the two new notification settings.

## Non-events (must not happen; asserted in tests for SC-003)

- No `message` event, `update_message` event, `typing` event,
  `update_message_flags` event, or unread-count change for anyone while
  an item is pending.
- No `held_messages`/`review_queue` event to users who are not listed
  above.
