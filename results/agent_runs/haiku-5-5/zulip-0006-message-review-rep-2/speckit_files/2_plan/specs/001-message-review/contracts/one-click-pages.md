# Contract: Signed-out one-click pages

**Feature**: [../spec.md](../spec.md) | **Research**: D9, D10

Routes in `zerver/views/message_review_action.py`, marked public so they need no sign-in (FR-035). Rendered by server templates in `templates/zerver/message_review_action.html`. No session is created or read.

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/message-review/<key>` | Shows the held message and the item's current state. While `PENDING`, shows buttons for Approve, Reject, Open, and the link "Changed your mind? Reject instead" where applicable. |
| POST | `/message-review/<key>/approve` | Approves (FR-038 actor = channel review group, "via email") |
| POST | `/message-review/<key>/approve-and-trust` | Approves and trusts (not offered for system-group skip-review groups) |
| POST | `/message-review/<key>/reject` | Rejects. Optional reason field on the page. |
| GET | `/message-review/<key>/view` | Sender view: the held message and its status (sender's own key) |
| POST | `/message-review/<key>/withdraw` | Sender withdraw, with "Restore to compose box" option (US4-6) |

## Rules

- `<key>` is the raw one-click key from the email. The server hashes it (SHA-256) and looks up `HeldMessage.key_hash`. Unknown keys return the same generic "This link is not valid" page with no detail, so the endpoint does not reveal which keys exist.
- Every action is a POST. The GET pages render buttons only (D10), so mail-scanner prefetch cannot change state.
- Each one-click key works for one held message (FR-034). Sender actions (view, withdraw) only apply to the sender's own item (US4-6). A reviewer email key carries approve, approve-and-trust, reject and open actions.
- The first action resolves the item. Later actions show the existing decision, who acted, and when, and change nothing (FR-036, US4-3).
- Once an item is resolved, withdrawn or expired, the key shows only the final state and offers no action that changes it (FR-037, US4-4).
- Approval delivers the held message as in the queue, with the same single-delivery guarantee (edge case: concurrent queue and email action).
- Responses set `Cache-Control: no-store` and `Referrer-Policy: no-referrer` so the key is not leaked by the browser or downstream links.
- Rate limiting applies per IP using the existing rate-limit helper for unauthenticated endpoints, since keys are secret but the endpoint is open to the internet.

## Result messages (examples)

- Approved: "Approved — delivered to #cs201-section-4 > homework" (US4-1)
- Already decided: "Already approved by Jordan Lee at 10:14 on 24 Dec." (US4-3)
- Not pending: "This message is no longer waiting for review. It was rejected on 24 Dec." (US4-4)
- Invalid key: "This link is not valid."
