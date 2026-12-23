# Message Review API Contract (Proposed)

All authenticated endpoints use Zulip's typed JSON endpoint conventions. Exact public endpoint names and schemas must also be added to `zerver/openapi/zulip.yaml` and documented in endpoint docs when implementation begins. `held_message_id` is an opaque review-item identifier and is not an ordinary message ID.

## Authenticated operations

| Operation | Authorization | Request | Result |
| --- | --- | --- | --- |
| `POST /messages` (existing, extended) | Existing send authorization | Existing send fields | For an ordinary send, current response. For a held send, return the held item identifier, `status` (`waiting` or `in_review`), current version, and original timestamp; do not return a normal message ID or emit a normal `message` event. |
| `GET /message-review/queue` | Reviewer for at least one channel or recipient of a handoff | Optional pagination cursor and filters | Oldest-first authorized pending items across reviewed channels plus items handed to the caller. Each item includes channel/topic/sender/time/current content/authorized attachments/classifier status/claim state/history summary. |
| `GET /message-review/senders` | Authenticated sender | Pagination cursor | Sender's pending items and status, scoped to the caller. The web client uses these items to render pending entries at their original timestamp in the sender's feed. |
| `GET /message-review/{held_message_id}` | Sender, channel reviewer, current handoff recipient, or valid email capability | Item ID | Current version, allowed actions, attachments, and history. No access based only on channel subscription. |
| `POST /message-review/{held_message_id}/claim` | Channel reviewer; item must be pending and unclaimed | Empty body | Claimant and claim expiry; update sender status to `in_review`. |
| `POST /message-review/{held_message_id}/release` | Claimant or organization administrator | Empty body | Pending unclaimed item; update sender status to waiting. |
| `POST /message-review/{held_message_id}/handoff` | Current claimant | `recipient_id`, optional `note` | Pending item claimed by recipient, with item-scoped access even if they do not review the channel. |
| `POST /message-review/{held_message_id}/edit` | Original sender; item must be pending | Updated content, topic, and attachment references | New version and edit event; re-run classifier against the new version. |
| `POST /message-review/{held_message_id}/withdraw` | Original sender; item must be pending | Empty body | Withdrawn outcome; clear pending payload from sender and reviewer views. |
| `POST /message-review/{held_message_id}/resolve` | Current claimant, channel reviewer if unclaimed, or organization administrator | `decision` (`approve`, `approve_and_trust`, `reject`), optional rejection reason | Terminal outcome and item history. Approval delivers the latest version as an ordinary channel message; rejection does not deliver it. |
| `POST /message-review/bulk-resolve` | Reviewer for each selected item | Up to 50 unique item IDs, decision (`approve` or `reject`), optional reason | Per-item outcome; unauthorized, claimed, or resolved items return an individual failure/current outcome without hiding other results. |
| `PUT /streams/{stream_id}/message-review` | Channel administrator or organization administrator | Policy, review group, skip-review group, classifier mode/reference | Validated settings. Enabled review cannot use an empty reviewer group. |
| `PUT /realm/message-review/classifier` | Organization administrator | Endpoint, optional credential, classifier display name | Organization default classifier configuration; secrets are never returned in response data. |
| `POST /realm/message-review/classifier/test` | Organization administrator | Classifier configuration or saved classifier ID | Understood/invalid status, HTTP status, elapsed time, and bounded sanitized response preview. |

## Email action capability

The email URL opens a minimal unauthenticated action page scoped to one persisted token. A GET only displays the action page; it never claims, approves, rejects, withdraws, or otherwise changes the item, so email security scanners cannot trigger actions by following links. The capability allows only the operations listed in that specific email. On every visit and explicit POST action, the server checks token expiry, token scope, held-item state, and whether another actor already resolved the item. The first valid terminal action wins under a database row lock. Later visits show the stored result and do not repeat the action. Set a no-referrer policy and redact action tokens from application/access logs.

Reviewer email actions are attributed in history to the channel review team and tagged as an email action. Sender email links can view or withdraw only the sender's item. Raw tokens must not appear in application logs or event payloads.

## Event behavior

- A review event contains an item identifier, state/version/claim metadata, and only the fields appropriate to its recipient. Content is sent only to the sender, authorized channel reviewers, or the assigned handoff recipient.
- Reviewer events and queue-count updates are scoped to current reviewers and handed-off recipients; sender status events are scoped to the sender.
- Review state changes are generated transactionally and delivered on commit.
- Pending items never use the ordinary `message` event or ordinary channel recipient list. On approval, normal Zulip message events are emitted to ordinary recipients through the established delivery flow.
- Event types and payloads require event schema/OpenAPI updates and `test_events` coverage.

## Error and concurrency behavior

- Every mutation rechecks server-side authorization and item state. A non-pending item cannot be edited, withdrawn, claimed, or resolved again.
- A claim held by another reviewer blocks resolution except for an organization administrator after releasing it.
- Concurrent browser/email resolutions return the actual stored outcome to the losing request.
- Invalid or over-limit bulk requests fail validation; valid batches return one result per selected item.
- A sender-held count at the limit of 20 rejects a new send that would be held with a clear error, without creating a partial item or notifying channel recipients.

