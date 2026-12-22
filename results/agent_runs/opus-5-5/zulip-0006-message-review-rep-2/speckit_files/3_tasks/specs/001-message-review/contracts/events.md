# Contract: Real-time events (Message Review)

**Feature**: `001-message-review` | Documented in `zerver/openapi/zulip.yaml` under `get-events`, typed in
`zerver/lib/event_types.py`, verified by `zerver/tests/test_events.py` (`check_held_messages_*`), and
applied in `zerver/lib/events.py:apply_event` so `/register` state stays consistent.

## Delivery rule

Every event below is sent with `send_event_on_commit(realm, event, user_ids)`. `user_ids` is computed
by `get_held_message_viewer_ids(held_message)` (R-04) **at the moment of the change**. For a `remove`,
it is computed before the transition. No held-message event is ever sent to users outside that set
(FR-010, FR-044, SC-002). Senders get the sender-shaped object, and reviewers get the reviewer-shaped
object, so two `send_event_on_commit` calls are made with disjoint user lists.

## `held_messages` / `add`

```json
{"type": "held_messages", "op": "add", "held_messages": [HeldMessage]}
```

Sent when a message is held (to the sender and to reviewers). It is also sent to a user who **becomes**
entitled, for example through a hand-off recipient or a review-group addition. For group changes, the
event is not sent per item; clients get a `held_message_counts` update instead and fetch the queue lazily.

## `held_messages` / `update`

```json
{"type": "held_messages", "op": "update", "held_message": {"held_message_id": 17, "...changed fields": "..."}}
```

Sent on sender edit (content, topic, version), claim, release, lapse, hand-off, and classifier result.

## `held_messages` / `remove`

```json
{"type": "held_messages", "op": "remove", "held_message_ids": [17],
 "final_state": "rejected", "reason": "Please contact the clinic directly"}
```

Sent on approve, reject, withdraw and expire. It is also sent to users who **lose** entitlement (they
get it without `final_state`). The sender's copy includes `final_state` and `reason`, which drive the
"was not approved" notice (US2-1). For approval, the sender's client is also told
`"message_id": 1234`, so the web app can scroll to the delivered message. The delivered message itself
arrives through the normal `message` event from `do_send_messages`.

## `held_message_counts` / `update`

```json
{"type": "held_message_counts", "op": "update",
 "counts": [{"stream_id": 9, "unclaimed": 3, "pending": 4}]}
```

Full replacement of the per-channel counts for the receiving user. It drives the left-sidebar badge
(FR-034). It is sent to the reviewers of a channel whenever that channel's counts change, and to a user
whose set of reviewed channels changes (review-group membership, content access, or setting change).

## Changed existing events

- `stream` / `update` with `property` ∈ {`message_review_policy`, `can_review_messages_group`,
  `can_skip_message_review_group`, `message_review_trusted_senders_group_id`,
  `message_review_classifier_mode`, `message_review_classifier_url`}. For `message_review_classifier_url`,
  non-admins receive `value: null`.
- `realm` / `update_dict` with `message_review_classifier_url` (admins) or
  `message_review_classifier_configured` (everyone).
- `user_settings` / `update` for the two new notification settings.
