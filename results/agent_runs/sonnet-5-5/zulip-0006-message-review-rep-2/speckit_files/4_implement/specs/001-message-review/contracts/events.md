# Contract: Events

| Event | Recipients | Payload |
|---|---|---|
| `held_message` op `add` | sender, eligible reviewers of the channel | full item (reviewer shape for reviewers; sender shape with `label` waiting/in_review for sender) |
| `held_message` op `update` | same ∪ current claimer | changed fields (content, topic, claim, classifier result) |
| `held_message` op `remove` | same ∪ claimer | `held_message_id`, `reason` (approved/rejected/withdrawn/expired); for sender on rejection also `reject_reason`, on approval `delivered_message_id` |
| `message_review_counts` | reviewers and claimers | per-channel pending/unclaimed counts and total badge |
| `stream` op `update` | existing | new review settings properties |

Never sent to non-reviewers, never include message content in push or logs. Client capability `held_messages` gated in `/register`. Schemas added to `zerver/lib/event_schema.py`.
