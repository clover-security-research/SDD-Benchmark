# Contract: REST API (all require auth unless noted; documented in `zerver/openapi/zulip.yaml`)

Errors use the standard `{"result":"error","code":...,"msg":...}` envelope. Access to a held message the caller may not see returns the same `BAD_REQUEST`/"Invalid held message" as a nonexistent id (FR-045).

## Sending
`POST /messages` — unchanged request. When held, response: `{"result":"success","held":true,"held_message_id":<int>,"msg":""}` with no `id`. Error code `TOO_MANY_HELD_MESSAGES` at the pending cap.

## Sender
| Method / path | Purpose |
|---|---|
| `GET /held_messages` | Caller's own pending items |
| `PATCH /held_messages/{id}` | Edit `content`, `topic`, attachments (pending, own only) |
| `DELETE /held_messages/{id}` | Withdraw (own only); response includes restorable `content`, `topic` |

## Reviewer
| Method / path | Purpose |
|---|---|
| `GET /review/queue` | Pending items oldest-first; params `anchor`, `num_items`, `channel_id`. Item fields: id, channel_id, topic, sender, date_sent, rendered_content, content, attachments, classifier_verdict/reason/error, claim (user_id, claimed_at, via handoff), sender_prior_counts {approved, rejected}, can_trust |
| `GET /review/items/{id}` | Detail incl. history events |
| `POST /review/items/{id}/claim` / `release` | Claim; release (claimer or org admin) |
| `POST /review/items/{id}/hand_off` | `recipient_id`, optional `note` |
| `POST /review/items/{id}/resolve` | `action` ∈ approve, approve_and_trust, reject; optional `reason` (reject) |
| `POST /review/bulk_resolve` | `item_ids` (≤ 50), `action` ∈ approve, reject, `reason`; response `{resolved:[ids], skipped:[{id, reason}]}` |

Rules: eligibility rechecked on each call; `approve_and_trust` → error `TRUST_NOT_ALLOWED` unless skip group is the channel's trusted-senders group; resolving own item → `CANNOT_REVIEW_OWN_MESSAGE`; claimed by other → `CLAIMED_BY_OTHER`; not pending → `NOT_PENDING`.

## Configuration
- `POST /streams` and `PATCH /streams/{id}`: new params `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode`, `review_classifier_url` (channel or org admins only).
- `PATCH /realm`: `default_review_classifier_url`.
- `POST /streams/{id}/review/test_classifier`: `url` (optional, defaults to effective). Response `{status, elapsed_ms, body_excerpt (≤2000 chars)}` or `{result:"error", code:"DESTINATION_NOT_PERMITTED"}` revealing nothing else. Channel administrators only.
- `PATCH /settings`, `/realm/user_settings_defaults`: `enable_review_notifications_email`, `enable_review_notifications_push`.
- `POST /register`: new `held_messages` and `message_review_counts` state (FR-044).

## Public pages (no session) — see [email-links.md](email-links.md)
