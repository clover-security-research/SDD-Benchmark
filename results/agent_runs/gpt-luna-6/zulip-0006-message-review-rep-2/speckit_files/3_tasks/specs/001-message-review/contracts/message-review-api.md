# Message Review API and Event Contract

This is the proposed interface boundary for web and mobile clients. It follows Zulip's JSON API and event conventions; exact route naming and generated API documentation are to be reconciled with the existing typed endpoint and OpenAPI conventions during implementation. All IDs below are organization-scoped unless stated otherwise.

## Authentication and privacy

- Authenticated endpoints require a normal Zulip session or API authentication.
- Sender endpoints expose only the caller's own held items. Reviewer endpoints expose items only when the caller is a reviewer for that channel or the item has been handed to them. Organization administrators may release claims and manage organization classifier defaults.
- Pending message content is returned only by these authorized endpoints and their dedicated events; it must not appear in normal message events, message fetches, search results, unread counts, recent conversations, ordinary digests, or exports visible to unrelated users.
- Email endpoints accept a high-entropy bearer token and only the actions encoded for it. GET renders a confirmation/result page; POST performs a state-changing action. Links are invalidated at terminal state.
- All state-changing endpoints use the same transactionally locked domain actions. Repeated resolution returns the final outcome without repeating delivery.

## Channel and organization configuration

Use existing channel settings mutation and organization settings endpoints, extending their property schemas with:

```json
{
  "message_review_policy": "off | guests | new_members | everyone",
  "message_review_group_id": 123,
  "message_review_skip_group_id": 456,
  "message_review_classifier_mode": "inherit | disabled | selected",
  "message_review_classifier_id": 789
}
```

Omitted fields retain their current values. IDs must belong to the same organization. Setting review to a non-off policy requires at least one reviewer in the effective group. Invalid updates return the existing JSON error shape and do not partially apply. Classifier credentials are write-only and never returned in configuration responses.

Organization administrator operations create/update/delete classifier endpoint configurations, select the default classifier, configure the pending-item cap, and run a classifier test. A test response is:

```json
{
  "reachable": true,
  "elapsed_ms": 184,
  "response_sample": {"verdict": "review", "reason": "Needs a person"}
}
```

## Send and sender lifecycle

The existing `POST /messages` contract remains the send entry point. A successful send that is held returns the existing success envelope with a review item reference and status instead of a normal message ID, for example:

```json
{
  "result": "success",
  "msg": "",
  "data": {"review_item_id": 9231, "review_status": "waiting"}
}
```

A normal unheld send retains the existing response. A held send omits the ordinary message `id` and returns a distinct `review_item_id`, so clients cannot mistake a pending item for a delivered message. The sender receives a dedicated `message_review` event containing item ID, status, channel/topic metadata, timestamp, and authorized content. Claim changes update that sender's status to `in_review` or `waiting`.

Sender operations:

- `GET /message-review/sent` lists the caller's pending and recent terminal items, with content only for items the sender owns.
- `GET /message-review/sent/{id}` returns status and authorized content/rejection reason.
- `PATCH /message-review/sent/{id}` edits text, topic, or attachments while pending; increments the version and queues reclassification.
- `POST /message-review/sent/{id}/withdraw` withdraws a pending item.

## Reviewer queue and actions

- `GET /message-review/queue?before={cursor}&limit={n}` returns authorized pending items oldest first. It includes channel, topic, sender, original send time, latest content and attachments, current claim, classifier verdict/reason/error, and a stable pagination cursor.
- `POST /message-review/items/{id}/claim` claims an unclaimed item or reports the current claimant. Claims lapse 30 minutes after the claimant's last action.
- `POST /message-review/items/{id}/release` releases a claim when authorized; org admins can release any claim.
- `POST /message-review/items/{id}/handoff` accepts `recipient_id` and optional `note`; recipient must be an active organization reviewer.
- `POST /message-review/items/{id}/resolve` accepts `action: approve | approve_and_trust | reject` and optional `reason`.
- `POST /message-review/bulk-resolve` accepts up to 50 item IDs, an action, and optional rejection reason. It returns a per-item outcome; one unauthorized or terminal item does not block other authorized items.
- Item detail includes relevant review history without duplicating raw content in history entries.

An authorized channel reviewer may resolve an unclaimed item directly; the claim and resolution are committed as one action. A claimed item can be resolved or handed off only by its claimant, except that an organization administrator may release its claim. A clear classifier verdict may resolve a claimed item if it matches the current content version; whichever authorized transition commits first determines the outcome.

Queue events contain the item ID and status plus full content only for authorized recipients. Events are emitted after commit. Handoff can grant item-specific visibility to a reviewer who is not a channel reviewer, but does not grant general channel history access.

## Classifier request and response

For each held version, send one bounded JSON request over HTTPS:

```json
{
  "item_id": 9231,
  "content_version": 2,
  "channel": {"id": 7, "name": "support"},
  "topic": "Question",
  "sender": {"id": 81},
  "content": "Latest submitted text"
}
```

Expected response:

```json
{"verdict": "approve | reject | review", "reason": "Optional bounded explanation"}
```

The bearer credential is sent in the authorization header. Do not include attachments or unnecessary user profile fields. Enforce the 10-second timeout, response-size limit, response schema, safe destination policy, and disabled redirects. Persist a verdict only when the item remains pending at the submitted `content_version`. A timeout or invalid/error response is represented as `error` for reviewers and leaves the item pending.

## Email action contract

Email links are item-scoped capabilities. The landing response identifies the item and requested action only after validating the link and does not expose content beyond the link's scope. The user confirms using a POST with a CSRF mechanism bound to the bearer token. Supported operations are sender view/withdraw and reviewer approve/approve-and-trust/reject/open. A successful action records `source=email` and attributes the actor as the channel review team. Later calls return the already-completed state.

## Error and idempotency behavior

Use Zulip's standard JSON error envelope for malformed requests, missing items, invalid permissions, invalid state, or expired/revoked tokens. For race outcomes, return the final item state and indicate whether this request performed the transition. Bulk calls return one success/error result per selected item. No endpoint may deliver the same held item more than once.
