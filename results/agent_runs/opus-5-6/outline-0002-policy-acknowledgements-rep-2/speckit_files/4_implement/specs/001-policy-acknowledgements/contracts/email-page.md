# Contract: Email and email page

## Emails

| Template | To | Content |
|---|---|---|
| `AcknowledgementRequestedEmail` | Outstanding people | Who asked, title, due date, message, excerpt, **Open policy**, **Acknowledge**. Variants: `request`, `reminder`, `nudge` |
| `AcknowledgementRecordedEmail` | People recorded in person | Who recorded it, policy, briefing date, and what to do if it is wrong |

- Props hold ids only (`memberId`, `deliveryId`, `variant`). The link is built in `beforeSend` and never placed in props.
- `beforeSend` returns `false` unless the person is outstanding, in the audience, active and able to open the document, and the round, request and feature are active.
- The excerpt is at most 600 characters of plain text. It is left out when `PreviewsInEmails` is off, or when FR-027 requires sign-in.
- There is no unsubscribe link and no tracking pixel.
- Export completion uses the existing `ExportSuccessEmail`.

## `GET /acknowledge?token=<memberId>.<signature>`

Records nothing. Always answers `200` with HTML, so status codes reveal nothing. `HEAD` behaves the same.

| Situation | Page |
|---|---|
| Valid, documents outstanding | "This page is for **{name}**", due date, message, a notice for anyone else, each outstanding document in full, a typed-name field if required, and one button: **I've read and understood** |
| Valid, all confirmed | "Thank you, {name}. You confirmed on {date}", with the text that was confirmed |
| Sign-in required (FR-027) | "Sign in to read and confirm this policy", with a link to the document. No name, title or text |
| Inactive, altered or unknown | "This link is no longer active. Open {app name} to see what you need to confirm, or ask the person who sent it." Identical for every cause. No person, workspace, title or text |

Hidden fields: `token`, `roundId`, and `versionId` for each document shown. A document that changes after rendering keeps the version shown.

The notice reads: "Only {name} may confirm here. If this isn't you, don't confirm. Use the link in your own email, or ask your manager to record you in person."

## `POST /acknowledge`

`application/x-www-form-urlencoded`: `token`, `roundId`, `versionId` (repeated), `typedName`.

1. Validate as for `GET`. If inactive, show the inactive page and record nothing.
2. If the typed name is required and blank, show the page again with an error next to the field.
3. Record a confirmation for each submitted version whose document is still outstanding, in one transaction, with `method = email`.
4. Redirect with `303` to the `GET` page.

If the page is out of date, for example because of an unknown version, nothing is recorded and the page is shown again with the current text and a message.

## Requirements for both

- Headers: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`; the global CSP; not frameable.
- No scripts, no analytics, no session read or created.
- Limits: 30 requests per minute per token; 20 invalid tokens per minute per IP. Valid tokens are not limited by IP beyond the existing server-wide default limiter.
- Signatures are compared with `safeEqual`.
- Accessible: a `main` landmark, one `h1`, labelled fields, errors linked with `aria-describedby`, 44 px touch targets, `lang` and `dir` set from the person's language.
- Comments, history, other people's status and other documents are never included.
