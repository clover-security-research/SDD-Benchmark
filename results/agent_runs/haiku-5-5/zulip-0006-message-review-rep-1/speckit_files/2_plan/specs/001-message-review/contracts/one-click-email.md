# Contract: One-Click Email Action Page

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R7

An unauthenticated page reached from links in reviewer and sender emails (FR-040, FR-043, FR-044). It is served by a view in `zerver/views/message_review_email.py` and does **not** use a Zulip session or a login redirect.

## URL

`GET /message_review/<token>/<action>`

- `token`: 256-bit random value, URL-safe. The server hashes it with SHA-256 and looks up `HeldMessage.token_hash`. No match returns the "not found" page, with no detail about whether the item ever existed.
- `action`: one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.

`POST` is used for state changes, so mail scanners that prefetch links with `GET` do not act on an item. `GET` with `view` is safe and changes nothing. Where the email client can only follow links, the action links in the email use the same URL; the page presents a confirmation button for state-changing actions. (Decision: this protects against link prefetching. It adds one tap. SC-004 requires a single tap, so the confirmation is a `POST` form submit shown as the page's primary button, not an extra page. Confirm with the design owner.)

## Responses

| Item state | Page shows |
|---|---|
| `pending`, `view` | Held message content (latest), channel, topic, sender, sent time, and the buttons Approve, Reject, Open (for the allowed actions), plus "Changed your mind? Reject instead" style links to other allowed actions (FR-044). |
| `pending`, action succeeds | Result: "Approved — delivered to #channel > topic", or the reject confirmation. Plus a link to switch to another allowed action for the same item (FR-044). |
| Already resolved | Who resolved it and when, no change (FR-045). |
| Withdrawn or expired | Says so, offers no state-changing action (User Story 6 scenario 4, FR-045). |
| Approval refused (sender cannot post, attachment missing) | Explanation, item stays pending (FR-027). |
| Unknown token | Generic "not found" page. |

## Recorded actor

Every action from this page is recorded with the channel's review group as the actor and `route = email` (FR-046). The individual person who tapped is not identified in the record, as the spec requires; the page does not ask who they are.

## Constraints

- Tokens are never written to logs, analytics, error reports, or the audit log. Request logging for this path must strip the token segment (research R7).
- Responses set `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, so the token is not leaked by referrers or caches.
- Each action runs in a transaction that locks the item row, so the first resolution wins (FR-032).
- The page uses no third-party scripts or resources, to avoid leaking the token and content through referrers.
- Mobile layout: the page must be usable on a phone in one tap (SC-004). It needs visual testing per `.claude/rules/ui-testing.md`.

## Security review items

Open before beta (see research R7): the `view` action shows content to anyone holding the link, and the token is valid until resolution.
