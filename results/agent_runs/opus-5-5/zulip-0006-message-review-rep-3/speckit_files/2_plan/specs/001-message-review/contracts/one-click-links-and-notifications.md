# Contract: One-click links, emails and push (Message Review)

## One-click links (FR-037–FR-040)

**URL**: `https://<realm host>/review/action/<token>/?action=<action>`

- `<token>` is `secrets.token_urlsafe(32)` (256 bits). The server stores only its SHA-256 hash
  in `HeldMessageActionToken`.
- Allowed `<action>` values per role:
  - sender token: `view`, `withdraw`
  - reviewer token: `view`, `approve`, `approve_and_trust` (only if offered to that reviewer
    when the link is used), `reject`
- Any other action for the token's role is treated as `view`.

### `GET` (never changes state)

| Token / item state | Page shows |
|---|---|
| Unknown token | Generic "This link is not valid." (HTTP 404). |
| Item no longer pending | Only the outcome: "Already approved by <name> at <time>" / "Already rejected by …" / "Withdrawn by the sender" / "Expired". No actions. |
| The recipient lost the right (deactivated, not a reviewer any more, realm deactivated) | "This link is no longer valid." No content (HTTP 403). |
| Valid | The realm name, channel, topic, sender, and the **current** rendered content. If `version ≠ email_version`, a notice that the message was edited since the email. "You are acting as <recipient>." A confirm button for the requested action, and the alternative action ("Reject instead", "Approve instead") on the same page. Reject has an optional reason field. |

The page needs no session and works on mobile browsers (SC-006: open the link, then one
confirming tap). It sets `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, and
`X-Robots-Tag: noindex`.

### `POST` (form with a CSRF token; fields `action`, `version`, `reason?`)

- The action is performed as `recipient`, with `via=email`, through the same action functions as
  the API. Concurrency, version and permission rules are identical.
- On success the page shows, for example, "Approved — delivered to #help > install issues" with
  a "View message" link. The link needs a login to view the message. There is no undo.
- On failure it shows the outcome or the error (version mismatch → the page reloads with the
  latest version).
- The endpoint is rate-limited per IP.

## Sender "waiting" email (FR-015)

- Template: `templates/zerver/emails/held_message_waiting.{subject.txt,txt,html}`
- Subject: "Your message to #<channel> is waiting for review"
- Body: the channel, topic, a content excerpt, a **View** link (sender token, `action=view`) and
  a **Withdraw** link (sender token, `action=withdraw`). There are no approve, reject or trust
  links.
- Sent once per held message, when the item is still pending 15 minutes after it was held and the
  sender has been inactive since.

## Reviewer digest email (FR-034, FR-035)

- Template: `templates/zerver/emails/review_queue_digest.{subject.txt,txt,html}`
- Subject: "<N> messages waiting for review in <realm name>"
- For each new unclaimed item (up to 20 per email, with a "and N more" link to the queue): the
  channel, topic, sender name, rendered content as of the email, and **Approve** / **Reject**
  (reviewer token) and **Open** (`/#review-queue/<id>`, requires sign-in) links.
- Sent at most once per 10 minutes per reviewer, only while unclaimed items exist in their
  channels, and only if `enable_review_queue_email_notifications` is on.
- Footer: a link to manage notification settings, following existing email conventions.

## Reviewer mobile push (FR-034)

The payload is sent through the existing push pipeline and bouncer. It is documented in
`api_docs/mobile-notifications.md`:

```json
{"event": "review_queue", "realm_url": "...", "realm_id": 2, "user_id": 7,
 "unclaimed_count": 2, "channels": [{"id": 10, "name": "help", "count": 2}]}
```

- It contains **no message content and no sender names**. Channel names appear only for channels
  the recipient reviews.
- It is throttled to at most once per 10 minutes per reviewer, and is sent only if
  `enable_review_queue_push_notifications` is on.
- E2EE push uses the same encryption as message pushes.
- Clients that don't recognize `event: "review_queue"` ignore it.
