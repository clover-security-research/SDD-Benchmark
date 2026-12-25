# Contracts: Message Review

These are the interfaces the feature exposes. Version 1 has **no public API** (`zerver/openapi/zulip.yaml`) changes: the web app and one-click pages use internal endpoints, and the mobile queue will need a public API later (spec FR-042, A-11). Adding public endpoints needs the process in `docs/processes/api-design.md` and the double-entry changelog in `.claude/rules/api-changelog.md`; that is a separate decision, recorded in research.md.

All endpoints are behind `MESSAGE_REVIEW_ENABLED`. When off, they return the same response as an unknown route.

## 1. Web app endpoints (authenticated, JSON)

Scoped to the caller's realm. Each returns the same error shape as other Zulip endpoints.

| Method and path | Purpose | Key request fields | Key response fields | Spec |
|---|---|---|---|---|
| `GET /json/held_messages` | Review queue for the caller: pending items in channels the caller reviews, plus items handed to the caller, oldest first | optional `stream_id` (single channel filter), `limit` | `held_messages[]` with id, stream_id, topic, sender, sent_at, content, rendered_content, attachments (including unavailable ones), classifier_verdict, classifier_reason, classifier_error, claimed_by, claim_expires_at, has_mentions | FR-014 |
| `GET /json/held_messages/{id}` | One item with history | none | item plus `history[]` | FR-037 |
| `GET /json/held_messages/sent` | Sender's own held items for the feed | none | `held_messages[]` with label: waiting_for_review or in_review | FR-008, FR-011 |
| `PATCH /json/held_messages/{id}` | Sender edits content, topic or attachments | `content`, `topic`, `attachment_ids` (any subset) | updated item | FR-009 |
| `POST /json/held_messages/{id}/withdraw` | Sender withdraws | none | `{"restore_available": true}` | FR-010 |
| `POST /json/held_messages/{id}/restore` | Sender restores withdrawn content to compose | none | `{"content", "topic", "attachment_ids"}` | FR-010, A-3 |
| `POST /json/held_messages/{id}/claim` | Reviewer claims | none | item with claim | FR-015 |
| `POST /json/held_messages/{id}/release` | Claimer or organization administrator releases | none | item | FR-015 |
| `POST /json/held_messages/{id}/handoff` | Claimer hands to another reviewer | `user_id`, optional `note` | item with new claim | FR-017 |
| `POST /json/held_messages/{id}/resolve` | Resolve | `action` (approve, approve_and_trust, reject), optional `reason` | `{"result": "approved" or "rejected", "already_resolved": false}` or the earlier resolution (who and when) | FR-016, FR-020, FR-021 |
| `POST /json/held_messages/bulk_resolve` | Bulk approve or reject, one channel | `ids[]` (max 50), `action`, optional `reason` | per-id result | FR-018, A-5 |

Error cases (all reported with explanation, nothing changed):
- Claimed by someone else: names the claimer (Story 3 scenario 3).
- Sender can no longer post: approval refused, item kept (FR-023).
- Trust with role-based skip-review group: `approve_and_trust` not offered (FR-004).
- Edit or withdraw after resolution: refused with explanation (Story 2 scenario 3).
- Sender at pending cap: send refused with a clear error (FR-013). This error is returned by the normal send endpoint.

## 2. Channel review settings

Read and write through the existing channel update endpoint with new fields, so the group picker and permission checks stay shared.

| Field | Type | Notes |
|---|---|---|
| `review_policy` | `"off" \| "guests" \| "new_members" \| "everyone"` | FR-002 |
| `can_review_group` | group setting value (same shape as other channel group settings) | FR-003 |
| `can_skip_review_group` | group setting value, or null | FR-004 |
| `review_classifier_url` | string, or null for "inherit" | FR-005; empty string turns off |

Test action: `POST /json/streams/{stream_id}/review_classifier/test` with the address to test. Sends a sample held message and returns `{"status_code", "elapsed_ms", "response_excerpt"}`, where `response_excerpt` is at most 2,000 characters (Story 7 scenario 7).

Realm: `review_default_classifier_url` in the realm settings endpoint, admin only.

## 3. One-click pages (signed out)

Route shape: `GET /review/{action_key}` for the landing page and `POST /review/{action_key}/{action}` for actions. The key is the only credential.

| Action | Effect | Spec |
|---|---|---|
| `view` | Landing page: message content, channel, sender, verdict, and the buttons | FR-033 |
| `approve` | Approve, `via` email | FR-036 |
| `approve_and_trust` | Approve and trust, `via` email | FR-020, FR-036 |
| `reject` | Reject, `via` email | FR-021 |
| `withdraw` | Sender's withdraw link | FR-012 |

Responses:
- Resolved by someone else: the page reports who resolved it and when, and changes nothing (FR-034).
- Resolved, withdrawn or expired: no action is possible (FR-035).
- Unknown key: a generic "not found" page that does not say whether the key ever existed.

Security requirements for this contract (R-4, A-14):
- No sign-in. The key is the credential. Rate-limit per IP.
- Pages are not indexable (`X-Robots-Tag: noindex`) and set `Referrer-Policy: no-referrer`.
- Responses are not cached.
- Action POSTs require the key in the path. A GET never changes state.

## 4. Real-time events (`zerver/tornado` event types)

| Event | Recipients | Payload | Spec |
|---|---|---|---|
| `held_message_review_count` | reviewers of affected channels, and the caller's own count | count of pending unclaimed items in their channels | FR-027 |
| `held_message_added` | reviewers of the channel | item summary without content | FR-014 |
| `held_message_updated` | reviewers of the channel (and the sender for their own items) | latest content and claim | FR-009, FR-011 |
| `held_message_removed` | reviewers and the sender | item id and final state | FR-010, FR-021 |
| `held_message_delivered` | sender | item id and delivered message id | Story 3 scenario 5 |

Events for held items go only to the sender and reviewers, never to channel subscribers (FR-007, SC-002). Each event type must be added to the event schema and to `web/src/server_events_dispatch` (see R-6).

## 5. Queue workers

| Queue | Producer | Consumer | Purpose | Spec |
|---|---|---|---|---|
| `held_message_classifier` | hold, sender edit | `zerver/worker/held_message_classifier.py` | Call the classifier with a 10-second timeout; retry once after 30 seconds for connection and 5xx errors only; record the verdict | FR-024 to FR-026 |
| `held_message_maintenance` | periodic schedule | `zerver/worker/held_message_maintenance.py` | Claim lapse, sender waiting email at 15 minutes, expiry at 14 days, purge of rejected items at 30 days, retry of rows stuck in `approving`, rejection on channel or sender change | FR-012, FR-015, FR-021, FR-022, FR-023 |
| `review_digest_emails` | hold, claim changes | digest worker modeled on `zerver/worker/digest_emails.py` | Digest at most every 10 minutes per reviewer | FR-029 |

Queue registration goes through `zerver/lib/queue.py` and `assign_queue` in `zerver/worker/base.py`.

## 6. Outbound classifier request

```text
POST <review_classifier_url>
Content-Type: application/json
X-Smokescreen-Role: held-message-classifier   (added by OutgoingSession)

{
  "channel": "<channel name>",
  "topic": "<topic>",
  "sender": {"email": "<sender email>", "full_name": "<name>"},
  "content": "<raw content>",
  "attachments": [{"name": "<file name>", "size": <bytes>}],
  "held_message_id": <id>,
  "event": "hold" | "edit"
}
```

Expected response (the only fields read):

```json
{"verdict": "approve" | "reject" | "review", "reason": "<short text>"}
```

Anything else is treated as an error and the item stays in the queue (FR-026). The request body contains message content, sender identity and attachment metadata (A-13). The security implications are in research R-5.

## 7. Email templates

| Template | Recipient | Actions | Spec |
|---|---|---|---|
| Reviewer digest | reviewers with email digests on | Approve, Reject, Open per item | FR-029 |
| Sender waiting | sender, after 15 minutes offline | View, Withdraw | FR-012 |
| Sender rejected | sender | none; shows the reason | FR-021 |
| Sender deactivated or channel gone | sender | none | Edge Cases |

Templates follow the existing email templates in `templates/zerver/emails/`. Email actions use the action-key links from section 3 and are the only place a key is sent.
