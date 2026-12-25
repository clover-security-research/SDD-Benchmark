# Contract: Action Links, Emails and Push

## Landing page

`GET /review/act/<action_key>?action=<action>` displays; `POST` to the same path acts. No sign-in.

- The key determines item, recipient and role. `action` only preselects a button.
- **Sender role**: `view`, `withdraw`. **Reviewer role**: `view`, `approve`, `approve_and_trust` (where available), `reject`. An action outside the role is treated as `view` on GET and refused on POST.
- POST fields: `action`, `version`, `reason`, CSRF token.
- `GET /review/act/<action_key>/file/<attachment_id>` checks the key again, then redirects to a short-lived file URL.

| Situation | Page |
|-----------|------|
| Allowed, pending | Current message, a note if changed since the email, one confirm button, other permitted actions |
| Submitted version is old | Nothing done; latest version shown for a new decision |
| Claimed by someone else | "Being reviewed by someone else"; no content or action |
| Recipient deactivated, or no longer a reviewer | Generic "This link can't be used"; no content |
| Resolved | Outcome and time only, such as "Already approved by the review team at 10:42" |
| Unknown key | Same generic page |
| Approved now | "Approved — delivered to #help > install issues" |

The "resolved" page is shown only to a recipient who is still eligible. Times use the recipient's time zone.

**Required protections**: `Cache-Control: no-store`; `X-Robots-Tag: noindex, nofollow`; `<meta name="referrer" content="strict-origin">` first in the head; no third-party resources; key hidden in request logs; nginx `access_log off`; rate limit by IP address. HEAD and prefetch requests never change anything.

## Emails

| Email | When | Contents |
|-------|------|----------|
| Review | At least one item became ready since the last one, 10 minutes passed, and unclaimed items exist | Up to 50 items with channel, topic, sender, content; Approve, Approve & trust, Reject, Open; link to the full queue |
| Sender | Once, after 15 minutes offline, while pending | Message; View, Withdraw |

If the organization or recipient keeps content out of emails, message content, topic and sender names are omitted from both; buttons remain. Items the recipient cannot act on are never listed. The review email has an unsubscribe link for its setting.

## Push

```json
{"type": "review_queue", "total": 3, "channels": [{"stream_id": 9, "name": "help", "count": 3}]}
```

plus the standard base payload. Legacy payloads use `event` instead of `type`, as existing ones do. Alert text: "3 messages waiting for review in #help". No topic, sender or content.
