# Contract: One-click email links and emails (Message Review)

Non-API web views live in `zerver/views/message_review.py`; routes in
`zproject/urls.py` under `i18n_urls`. Templates go in
`templates/zerver/message_review/`. Email templates go in
`templates/zerver/emails/`, each as a `.html`, `.txt` and `.subject.txt`
triple, sent with `send_email` / `send_future_email` conventions from
`zerver/lib/send_email.py`. Design: research R9.

## URL

`/review/link/<token>/`, where `token` is 43 URL-safe characters
(32 random bytes). The server looks up `sha256(token)`. Every response
sets `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.

## `GET /review/link/<token>/` (landing page, FR-036)

- Never changes state. Safe for email scanners and link previews
  (US5 AS3).
- If the link is valid, renders:
  - channel, topic, sender, send time, and the **current** rendered
    content (attachments listed by file name);
  - a "This message changed since the email was sent" notice when
    `held.version != link.email_version` (US5 AS4);
  - the allowed actions. The action from the email's button
    (`?action=approve|reject|approve_and_trust|withdraw`, a
    preselection hint only) is the primary confirmation button. The
    other allowed actions appear as "… instead" links. Reject shows an
    optional reason field;
  - a hidden `version` field holding the version displayed;
  - an "Open in Zulip" link (requires sign-in).
- If the link is not valid, renders an explanation and no content
  (US5 AS5, AS7; FR-038):
  - already resolved: "Already approved by <name> at 10:42" (time in
    the recipient's timezone);
  - withdrawn, expired, link older than 14 days, or no longer
    authorized: a matching explanation.

## `POST /review/link/<token>/` (confirm)

Form fields: `action`, `version`, `reason?`, `csrfmiddlewaretoken`.

1. Re-validate the link and authorization for `action` against the
   link's `role`:
   - reviewer: `approve`, `approve_and_trust` (only if offered),
     `reject`;
   - sender: `withdraw`.
   Any other action → 400 page (FR-035).
2. Run the same action function as the API, with
   `acting_user=link.recipient` and `via=email` (FR-039).
3. Show the result page. For approval: "Approved — delivered to #help >
   install issues" with a link to the delivered message (US5 AS2). On
   `HELD_MESSAGE_VERSION_MISMATCH`, re-render the landing page with the
   new version and the changed notice.

Rate-limited per IP and per token.

## Emails

| Template | Recipient | Trigger | Links |
|---|---|---|---|
| `held_message_waiting` | Sender | Pending 15 min and sender idle (FR-014). Once per item. | View (sender link), Withdraw (sender link, `?action=withdraw`). |
| `message_review_digest` | Each reviewer with `enable_message_review_email_notifications` | Unclaimed items waiting in their channels. At most every 10 min (FR-040). | Per item: Approve, Reject (reviewer links, one per recipient per item), Open (`#review-queue` deep link, sign-in). |

Emails include the content as of sending and the version it
corresponds to. The subject uses counts and channel names, for example
"3 messages waiting in #cs201-section-4". Links are created per
recipient at send time. A forwarded email therefore acts only as its
original recipient, and stops working when that recipient loses
permission.
