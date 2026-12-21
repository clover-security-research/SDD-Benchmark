# Contract: Acknowledge page and emails

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R4, R5, R10)

The Acknowledge page is the only part of the feature that works without signing in. It is a plain server-rendered page with no scripts and no session.

## Link

```text
https://<workspace host>/acknowledge/<token>
```

- `<token>`: 43 characters, base64url, derived as described in research R4. It is the only variable part of the URL. There are no query parameters.
- One token per audience member per request. It stays the same across rounds and reminders.
- The token never appears in API responses, websocket messages, audit events, logs or error reports.

## `GET /acknowledge/:token`

Never writes anything. Safe to fetch any number of times.

| Condition | Body | Status |
|---|---|---|
| Token missing, malformed, unknown or altered | Inactive page | `200` |
| Token known, but the request is closed or withdrawn, the feature is off at any level, or the addressee is suspended, deleted, removed from the audience or unable to open the document | Inactive page, byte-identical to the row above | `200` |
| Active, addressee outstanding | Confirm page | `200` |
| Active, addressee confirmed in the current round | Confirmed page | `200` |
| Rate limit exceeded | Rate limit page with `Retry-After` | `429` |

**Inactive page**: the product name and one sentence, "This link is not active." It contains no workspace name, document title, person's name or sign-in hint.

**Confirm page**, in this order:

1. "Acknowledgement for **Ana Ruiz**" and the sentence "Confirming records an acknowledgement in this name."
2. Who asked, the owner's message, the due date.
3. For a pack: the list of covered documents with each one's status and the count "3 of 13 documents confirmed". One document is open at a time.
4. The full text of the document, rendered from the version snapshot.
5. A form with: hidden `documentId`, hidden `versionId`, a required **Your name** field when the request requires a typed name, and a single submit button **I’ve read and understood**.

**Confirmed page**: "Thanks, Ana. Your acknowledgement was recorded." with the date and time, followed by the text of the version that was confirmed. For a pack, the next unconfirmed document is offered instead until all are done.

The page contains no links into the workspace other than **Open policy**, which leads to the normal sign-in flow. It shows no navigation, comments, other documents or other people.

## `POST /acknowledge/:token`

Form-encoded body: `documentId`, `versionId`, `typedName` (when required).

| Condition | Result |
|---|---|
| Inactive for any reason listed above | Inactive page, `200`. Nothing recorded. |
| Typed name required and blank | Confirm page with the field marked, `200`. Nothing recorded. |
| `versionId` no longer matches the document's text | Confirm page with the current text and the note "This policy was updated. Please read the current text." Nothing recorded. |
| `documentId` not required in the current round | Confirm page for the next required document. Nothing recorded. |
| Valid | Response recorded for the addressee with method `email`, the request's IP and user agent, and the presented version. Then the Confirmed page. |
| Already confirmed (repeat or simultaneous post) | Confirmed page showing the original response. Nothing new recorded. |

The post uses the same confirm command as the API, so every rule in [api.md](./api.md#acknowledgementrequestsconfirm-w) applies.

## Headers on every response

```text
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Robots-Tag: noindex, nofollow
X-Frame-Options: DENY
Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self' <storage origin>; form-action 'self'; frame-ancestors 'none'; base-uri 'none'
```

No `Set-Cookie`. Any cookie sent with the request is ignored: a signed-in browser gets the same page as a signed-out one, and the response is always recorded for the addressee.

## Rate limits

| Scope | Limit |
|---|---|
| Per IP, `GET` | 25 per minute |
| Per IP, `POST` | 10 per minute |
| Per known token, all methods | 30 per hour |

## Emails

### Request and reminder (`AcknowledgementRequestEmail`)

| Part | Content |
|---|---|
| Subject, first email | `Please acknowledge: <policy title> (due <date>)` |
| Subject, reminder | `Reminder: <policy title> is due <date>` or `Overdue: <policy title> was due <date>` |
| Body | Who asked, the owner's message, the due date, an excerpt of up to 600 characters, **Open policy** button (document URL, needs sign-in), **Acknowledge** button (personal link) |
| Footer | "This link is personal to you. It records an acknowledgement in your name. Do not forward this email." and why the email was sent |
| Language | The recipient's language, except the excerpt, which is not translated |
| Unsubscribe | None. Sent regardless of notification settings (FR-030). |

Sent only when all of these hold at send time: feature on, request open, addressee active, outstanding in the current round, able to open the document, and not already emailed about this request today.

Schedule: on being added to the audience or a new round, 3 days before the due date, on the due date, weekly afterwards, and on Nudge.

### Recorded in person (`AcknowledgementRecordedEmail`)

Subject: `<recorder name> recorded your acknowledgement of <policy title>`. Body: who recorded it, the briefing date, the policy, and a sentence telling the person to contact the policy owner if this is wrong. Contains no Acknowledge link.

### Export ready (`AcknowledgementExportEmail`)

Subject: `Your evidence export for <policy title> is ready`. Body: a link to the download in the app. The link requires sign-in and is checked against the export policy at download time.
