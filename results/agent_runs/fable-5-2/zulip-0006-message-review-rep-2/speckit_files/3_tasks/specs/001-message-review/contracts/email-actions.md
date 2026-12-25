# Contract: Emails and email action pages

Design rationale: research R-14, R-15. Requirements: FR-015, FR-044–FR-052.

## Emails

Templates live in `templates/zerver/emails/` (`.html`, `.txt`,
`.subject.txt`) and are sent with `send_email` /
`zerver/lib/send_email.py`.

### `held_message_waiting` — to the sender

- Sent once per held message, 15 minutes after the hold if the sender has
  been inactive since.
- Content: channel, topic, the message (if content is allowed in emails),
  buttons **View** and **Withdraw**.
- Links: the sender's `HeldMessageEmailLink` (`role = SENDER`).

### `held_messages_review_digest` — to a reviewer

- At most one per reviewer per 10 minutes; lists pending, unclaimed items
  the reviewer can review **at send time** that have not been emailed to
  them before; none ⇒ no email.
- Subject: "N messages waiting in #channel" (or "in N channels").
- Per item: channel, topic, sender, content as of the email, buttons
  **Approve**, **Reject**, **Open**.
- Links: that reviewer's `HeldMessageEmailLink` (`role = REVIEWER`) for
  that item. Each reviewer gets different links.
- Honors `enable_review_queue_email_notifications`.

### Content-free variant (FR-046)

If `realm.message_content_allowed_in_email_notifications` is false or the
recipient's `message_content_in_email_notifications` is false: the emails
contain channel names and counts only, no topic, sender or content; no
`HeldMessageEmailLink` is created; buttons link to the web app
(`/#review-queue` or the conversation), which requires sign-in.

## Link format

```text
https://<realm host>/held_message/email/<token>?action=<hint>
```

- `<token>`: 43-character URL-safe random string (256 bits). The server
  stores only its SHA-256.
- `action` is a **hint** for which option is pre-selected (`view`,
  `approve`, `reject`, `withdraw`). It grants nothing. Unknown or
  not-permitted hints fall back to `view`.
- What a link permits is determined only by the stored row
  (`recipient`, `role`) and the current state:

| Link role | Permitted on the page |
|---|---|
| `SENDER` | View own held message; withdraw it. Nothing else, whatever the URL or form says. |
| `REVIEWER` | View; approve; reject; approve & trust if `get_review_capabilities` allows it for this recipient right now. |

## `GET /held_message/email/<token>`

No sign-in. **Never changes state**, never marks anything used, never
resets a claim timer.

| Situation | Page |
|---|---|
| Token unknown or malformed | Generic "This link is not valid" (HTTP 404). No detail. |
| Wrong realm host | Same as unknown. |
| Recipient deactivated; reviewer no longer in the review group; reviewer is the sender | "This link no longer works." No content. |
| Item resolved (any state) | "Already approved by the review team at 10:42" / rejected / withdrawn / expired, with time in the recipient's time zone. No content, no actions. For reviewer links the actor's name may be shown; for sender links it is always "the review team". |
| Item claimed by someone else (reviewer link) | "<name> is reviewing this message." No actions. |
| Pending and permitted | Channel, topic, sender, **current** rendered content, attachment names and sizes, a notice if it was edited after the email, a radio group of permitted actions with the hinted one selected, an optional reason field for reject, and a **Confirm** button. |

Form (POST to the same URL): `action`, `expected_version` (hidden, the
version rendered), `reason`, CSRF token.

Response headers on every response from this view:
`Referrer-Policy: no-referrer`, `Cache-Control: no-store`,
`X-Robots-Tag: noindex, nofollow`, `X-Frame-Options: DENY`. The page
includes no third-party resources; uploaded images and files are shown as
names, not fetched or linked.

## `POST /held_message/email/<token>`

1. Look up the link by token hash; apply every check in the GET table again.
2. Check `action` against the permitted set computed now; otherwise
   HTTP 403 page "This link cannot be used for that action", nothing done.
3. Call the same action function as the queue API with
   `acting_user = link.recipient`, `route = EMAIL`,
   `expected_version` from the form.
4. Outcomes:
   - Success → result page: "Delivered to #channel > topic" /
     "Rejected" / "Withdrawn". `used_at` set.
   - `HELD_MESSAGE_CHANGED` → the GET page again with the new content and
     "This message was edited. Please review the new version." Nothing done.
   - `HELD_MESSAGE_ALREADY_RESOLVED` / `ALREADY_CLAIMED` → the
     corresponding GET page.
   - `HELD_MESSAGE_SENDER_CANNOT_POST` → explanation; item stays pending.

CSRF protection is enabled (not `csrf_exempt`). The view is rate-limited by
IP address.

## Recording (FR-051)

- `HeldMessageHistory`: `route = EMAIL`, `actor = link.recipient`.
- `RealmAuditLog`: `acting_user = link.recipient`,
  `extra_data = {"held_message_id", "route": "email"}`.
- Sender-visible text never names the reviewer.

## Guarantees tested

- GET of every link type with every `action` hint changes no row
  (scenario 5.3).
- A sender link POSTed with `action=approve`, `approve_and_trust` or
  `reject` is refused (scenario 5.6).
- A reviewer link stops working on group removal, deactivation and
  resolution (scenario 5.7, FR-049).
- Two reviewers' links for one item: first confirmed wins, second sees the
  outcome (FR-050).
