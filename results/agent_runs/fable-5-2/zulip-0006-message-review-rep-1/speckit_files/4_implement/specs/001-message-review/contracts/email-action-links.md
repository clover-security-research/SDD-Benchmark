# Contract: Emails and email action links

**Feature**: [../spec.md](../spec.md) (FR-019, FR-047 to FR-053; D-1, D-2, D-3) |
**Research**: [../research.md](../research.md) R-15 | **Data**: [../data-model.md](../data-model.md) §3

## Emails

| Email | Recipient | When | Content | Links |
|-------|-----------|------|---------|-------|
| "Your message to #channel is waiting for review" | The sender | Once, if the sender has been offline since the message was held and 15 minutes have passed and it is still waiting | Channel, topic, the message | **View**, **Withdraw** — both a `SENDER` link |
| "N messages waiting in #channel" | Each reviewer with `enable_review_queue_email_notifications` | While there are unclaimed items in their channels; at most one every 10 minutes per reviewer | Per item: channel, topic, sender, content as of the email | Per item: **Approve**, **Reject**, **Open** — all the recipient's `REVIEWER` link for that item |

- Message content is left out of both emails when the organization does not allow message
  content in email notifications, or the recipient has turned it off (FR-048).
- Each (item, recipient) pair has its own link. A reviewer email never contains another
  person's link, and the sender's email never contains a reviewer link (FR-049).

## Link format

```text
https://<organization host>/review/link/<token>[?intent=approve|reject|withdraw|open]
```

- `<token>`: 43 URL-safe characters (256 random bits). The server stores only its SHA-256.
- `intent` only chooses which button the page highlights. It grants nothing and is ignored if
  the link's role does not allow that action.
- What a link may do is stored on the server when it is issued:

| Link role | May view | May do |
|-----------|----------|--------|
| `SENDER` | The sender's own held message | `withdraw` |
| `REVIEWER` | The held message, as that reviewer | `approve`, `approve_and_trust` (where FR-035 allows), `reject` |

## `GET /review/link/<token>` — never changes anything

No sign-in is needed and no session is created. Response headers: `Cache-Control: no-store`,
`Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`. Rate-limited by IP address.

| Situation | Page |
|-----------|------|
| Token unknown or malformed | "This link is not valid." |
| Recipient deactivated, or (reviewer link) no longer entitled to review the item | "This link is no longer valid." No content, no outcome (FR-052). |
| Item resolved, withdrawn or expired | Outcome and time only, e.g. "Already approved at 10:42". No content. |
| Item waiting, claimed by someone else (reviewer link) | The item, "Being reviewed by someone else", no action buttons. |
| Item waiting, actionable | The current item (channel, topic, sender, rendered content, attachments, mentions; a note if it was edited after the email was sent) and a form with one button per allowed action. |

The form contains a CSRF token, the `version` displayed, and for reject an optional reason.

## `POST /review/link/<token>` — the explicit confirmation

| Field | Notes |
|-------|-------|
| `action` | `approve`, `approve_and_trust`, `reject` or `withdraw`. Must be allowed for the link's role; otherwise HTTP 403 and no change. |
| `version` | Required for `approve` and `approve_and_trust`. |
| `reason` | Optional, ≤ 500 characters, `reject` only. |
| `csrfmiddlewaretoken` | Required. |

The action is performed as the link's recipient, through the same functions as the queue,
recorded with `via = email` and the recipient as the individual actor (FR-053). All queue
rules apply at this moment (FR-051):

| Check | Result when it fails |
|-------|----------------------|
| Recipient still active and entitled | "This link is no longer valid." |
| Item still waiting | Outcome and time; no change |
| Not claimed by someone else | "Being reviewed by someone else"; no change |
| `version` equals the current version | Nothing delivered; the page shows the current version for a new decision (FR-031) |
| Recipient is not the sender (or the sender's bot owner / bot) | Refused (FR-027) |
| Sender could post the message now | Not delivered; the page says why; Reject remains available (FR-032) |
| Approve & trust conditions | Refused; Approve remains available (FR-035) |

Success pages: "Approved — delivered to #help > install issues", "Rejected", "Withdrawn".
While the item is still waiting (for example after a refused action), the page lets the person
choose another action their link allows (FR-050).

## Lifetime

A link works while the item is waiting and its recipient remains entitled. After that it
shows only the outcome (or "no longer valid"). Link rows are deleted when the item's content
is purged.

## Accepted trade-off

A link works for whoever holds the email (A-16). It is limited by: one recipient and one item
per link, a role fixed on the server, the confirmation step, entitlement re-checked at use,
expiry at resolution, and attribution to the individual.
