# Message Review API and Event Contract

This contract describes the server-facing operations needed by the Zulip web app and compatible clients. Final route names and exact OpenAPI schemas should follow adjacent Zulip endpoint conventions. Public REST additions require OpenAPI documentation and the double-entry API changelog; event formats require `GET /events` documentation and schema tests.

## Authorization

- A sender may view/edit/withdraw their own pending item.
- A channel review-group member may list, view, claim, and hand off items for that channel; any reviewer may resolve an unclaimed item, while the current claimer resolves a claimed item.
- A hand-off recipient may access that item even without normal channel review membership.
- An organization administrator may release claims and inspect rejected content/audit as allowed by the spec; they do not automatically view pending content unless they are a reviewer.
- Review content and attachment access must be checked on every request. Hiding UI controls is not authorization.
- Email action URLs are bearer capabilities limited to one item and an audience-specific set of operations. The email-selected action is the page default; while pending, the visitor may choose another permitted action. Pages may render without login; state-changing actions require a POST confirmation. Once resolved, withdrawn, expired, or revoked, the URL is read-only and shows the final state.

## Operations

### Proposed public REST paths

All client API paths below are versioned under Zulip's standard `/api/v1` prefix. The web app may use corresponding `/json/...` handlers backed by the same actions and authorization checks.

| Method and path | Purpose |
|---|---|
| `GET /message-review/queue` | Cursor-paginated oldest-first queue for the authenticated reviewer. |
| `GET /message-review/items/{review_request_id}` | Read one authorized item. |
| `PATCH /message-review/items/{review_request_id}` | Sender edits content, topic, or attachments. |
| `POST /message-review/items/{review_request_id}/withdraw` | Sender withdraws and receives the draft to restore. |
| `POST /message-review/items/{review_request_id}/claim` | Reviewer claims an unclaimed item. |
| `POST /message-review/items/{review_request_id}/handoff` | Current claimer hands the item to a reviewer with an optional note. |
| `POST /message-review/items/{review_request_id}/approve` | Approve one item. |
| `POST /message-review/items/{review_request_id}/approve-and-trust` | Approve and add the sender to the skip-review group. |
| `POST /message-review/items/{review_request_id}/reject` | Reject with optional sender-visible reason. |
| `POST /message-review/items/{review_request_id}/release-claim` | Organization administrator releases the claim. |
| `POST /message-review/bulk` | Approve or reject up to 50 item IDs with per-item results. |
| `PATCH /streams/{stream_id}/message-review` | Configure channel policy and group/classifier selection. |
| `POST /message-review/classifiers/test` | Test an authorized classifier configuration. |

The existing `POST /messages` remains the submission operation. Its held-item response adds `review_status`, `review_request_id`, and `original_sent_at`; existing required `id`, `message_url`, and `message_link` fields are preserved using a reserved normal-message ID that is reused on approval. A reserved ID is inaccessible through ordinary message retrieval until approval.

Queue requests accept a bounded `limit` and opaque `cursor`. Item edits accept current `content`, `topic`, and attachment references. Handoff accepts `recipient_user_id` and optional `note`. Reject accepts optional `reason`. Bulk accepts `review_request_ids`, `action` (`approve` or `reject`), and optional `reason`; the response contains a result for every input ID. Each route validates item authorization and pending status independently.

| Operation | Request | Result |
|---|---|---|
| Submit a channel message | Existing `POST /messages` request | If normal delivery applies, preserve the current response. If held, preserve the existing required `id`, `message_url`, and `message_link` response fields using a reserved ordinary-message ID that is reused if approved, and add `review_status: pending` and a distinct `review_request_id` with original send time. Capable clients render the held row through the review API; the reserved ID is not retrievable as an ordinary message until approval. Clients lacking the `message_review` capability receive a clear error on review-enabled channels rather than an invisible successful post. |
| Read review queue | Authenticated `GET` with cursor/limit | Oldest pending items the user may review, plus items handed to the user. Return sender, channel, topic, content, attachments, original time, classifier status/reason, and claim state. Enforce bounded pagination. |
| Read one held item | Authenticated item ID | Return content and attachments only after item-level authorization. |
| Edit a held item | Sender-authenticated update with content/topic/attachments | Update latest version, increment revision, add event, and queue fresh classification. |
| Withdraw a held item | Sender-authenticated action | Mark withdrawn, revoke action links, remove from active queue, and return the latest text/topic for restoring to compose. |
| Claim or release | Reviewer claim; organization-admin release | Claim state changes atomically and is broadcast only to relevant reviewers and sender. Claim expires after 30 minutes without activity. |
| Hand off | Current claimer, recipient, optional note | Assign recipient, record hand-off event, and grant item access to that recipient. |
| Resolve one item | Approve, approve-and-trust, or reject with optional reason | Atomically resolve once. Approval creates a standard message from the latest revision at original time; rejection is sender-visible and review/admin-only until retention cleanup. |
| Resolve a batch | Up to 50 item IDs plus approve or reject and optional reason | Return per-item result so stale, unauthorized, or already-resolved items can be identified. All items are authorization-checked independently. |
| Configure channel review | Authorized channel/organization admin, policy/group/classifier selection | Validate same-organization groups, active review group requirement, skip-review rules, and classifier mode; audit and live-update setting changes. |
| Configure/test classifier | Organization admin or authorized channel admin | Save HTTPS classifier configuration without returning secrets; test returns success/error, elapsed time, and validated readable verdict. |
| Open email action | Opaque action token and item binding | Render current authorized item and selected operation without login; no mutation on GET. |
| Confirm email action | POST with opaque action token | Apply selected operation if still pending; record source as `email`; otherwise return final state without conflicting mutation. |

Clients advertise the `message_review` capability when registering; the server rejects sends to review-enabled channels from clients without it. Do not expose classifier credentials or email tokens through ordinary API responses.

## Event contract

Use a review-specific event family with recipient calculation in the action layer. An event has `type: "message_review"`, an operation name, and the relevant `review_request_id`, status, revision, claim state, or user-specific queue count. It must not deliver held content to channel subscribers as a whole. Content-bearing updates target only the sender and users currently authorized for the item. A hand-off updates recipient access before the event is emitted.

The event schema must cover item creation, edits, withdrawal/resolution, claim/release/lapse, hand-off, and queue-count changes. Document the event in the events API and test recipient selection and schema. Clients that do not understand the new event must not receive a normal message event for held content. Reviewer mobile notifications use the existing push infrastructure and carry counts and channel names without held message content; native client handling is an integration dependency outside this repository.

## Concurrency and errors

- Item-level writes use atomic state checks; the first successful resolver wins.
- Bulk requests are limited to 50 IDs and return item-level success/error state.
- More than 20 pending items for one sender returns a clear send error; the count check and insert must be concurrency-safe.
- A reserved ordinary-message ID is never exposed through ordinary message retrieval while its held item is pending.
- Stale classifier replies cannot resolve a newer content revision.
- Email mutations via GET are prohibited; invalid, expired, revoked, and resolved tokens display a safe status without disclosing unauthorized content.
