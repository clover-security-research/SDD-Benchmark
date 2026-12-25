# Contract: Events and Initial State

## `held_message` events

| `op` | Payload |
|------|---------|
| `add` | `role`, `held_message` |
| `update` | `role`, `held_message` (complete object) |
| `remove` | `role`, `held_message_id`; for role `sender` also `status`, `reason`, `delivered_message_id` |

`role` is `sender` or `reviewer` and selects the object in [rest-api.md](rest-api.md). The two are always sent as separate events to disjoint sets of users. If the sender is also a reviewer, they receive only the sender event.

| Change | Sender | Reviewers |
|--------|--------|-----------|
| Held | `add` | `add` |
| Edited | `update` | `update` |
| Claimed, released, lapsed | `update` with new `status` only | `update` |
| Handed off | `update` only if `status` changes | `update`; `add` to a recipient outside the review group |
| Hand-off ended | as above | `remove` to a recipient outside the review group |
| Classifier result | none | `update` |
| Resolved | `remove` | `remove` |

- A sender must not be able to infer hand-offs or classifier activity, so no sender event is sent unless a field of the sender view changed.
- Events are sent with `send_event_on_commit`. Recipients are computed when sending.
- After approval, the ordinary `message` event is sent in the same commit.
- An event may arrive before the send response. Clients match by `held_message_id` and remove the local echo when both are known.

## Initial state

With `held_messages` in `fetch_event_types`:

```json
{"held_messages": {
  "sent": ["<sender view of each pending item>"],
  "review_queue": [{"stream_id": 9, "held_message_ids": [71, 74]}]
}}
```

`review_queue` lists items waiting for this user: unclaimed ones they may act on and those claimed by them. The per-channel count is the length of each list; IDs are sent so that events can be applied without double counting. Every reviewer has an entry for each channel they review, possibly empty, which tells clients to show the queue.

## Settings

- `stream` `update` events carry `review_policy`, `can_review_messages_group` and `skip_review_group`; these are also in channel objects.
- `review_classifier_url` and `trusted_senders_group` appear in neither. Administrators' clients refetch `GET /streams/{id}/review`.
- `realm_default_review_classifier_url` is included in the initial state and `realm` events for organization administrators only.
- `realm_message_review_available` (boolean) tells clients whether to show settings.
- Trusted senders groups are omitted from `realm_user_groups` and all `user_group` events.
