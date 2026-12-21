# Contract: Email Acknowledge link

**Feature**: [../spec.md](../spec.md) (FR-018 to FR-023) | **Research**: [../research.md](../research.md) R7

Server-rendered pages outside `/api`, served by `server/routes/acknowledge.ts`. No session is read, created or changed. No cookie is set.

## Link

```text
<workspace URL>/acknowledge/<token>
```

- `<token>` is 43 URL-safe characters (256 bits). It identifies one audience member of one request and contains no identifier that appears anywhere else in the product.
- It is included only in request and reminder emails to that person. It is never returned by the API, never broadcast, never written to events or logs.

## `GET /acknowledge/:token`

Query: `doc=<documentId>` (optional; packs only; must be an active covered document of the request, otherwise the first unconfirmed one is used).

Never writes anything.

| Situation | Status | Page |
|-----------|--------|------|
| Valid link, document not yet confirmed in the current round | 200 | "You are confirming as **{name}**", the requester's message and due date, the policy text, the typed-name field when required, and one confirm button |
| Valid link, document already confirmed | 200 | "Thanks, {name}. Your acknowledgement was recorded on {date}.", the policy text, and for a pack the progress with a link to the next unconfirmed document |
| Anything else: unknown or altered token, request closed or withdrawn, person removed, suspended or deleted, workspace suspended, feature off or unavailable | 404 | "This link is no longer valid." and a link to sign in. No policy text, no names, identical in every case |

The confirm form posts to the same URL with hidden fields `documentId`, `round` and `contentHash` (the version of the text that was rendered).

## `POST /acknowledge/:token`

Body (`application/x-www-form-urlencoded`): `documentId`, `round`, `contentHash`, `typedName` (when required).

| Situation | Result |
|-----------|--------|
| Valid, text unchanged, name present when required | acknowledgement recorded with method `email` for the person the link was issued to; `303` redirect to `GET /acknowledge/:token?doc=<documentId>` |
| Already confirmed | nothing recorded; same redirect |
| Typed name required and missing or too long | 200, page re-rendered with the field marked; nothing recorded |
| `round` or `contentHash` no longer current | 200, page re-rendered with the current text and "This policy changed while you were reading. Please review it again."; nothing recorded |
| `documentId` not an active covered document | 200, page for the first unconfirmed document; nothing recorded |
| Anything in the "anything else" row above | 404, neutral page; nothing recorded |

The recorded IP address and browser are those of the POST request.

## Response headers (both methods, every outcome)

```text
Cache-Control: no-store
Referrer-Policy: no-referrer
X-Robots-Tag: noindex, nofollow
Content-Security-Policy: default-src 'none'; style-src 'nonce-…'; img-src 'self' <file storage origin>; form-action 'self'; frame-ancestors 'none'; base-uri 'none'
```

No scripts, analytics, fonts or other third-party resources are loaded. Images in the policy are served through short-lived signed attachment URLs. Links inside the policy carry `rel="noreferrer noopener"`.

## Limits

- `GET`: 25 requests per minute per source address. `POST`: 10 per minute per source address. Exceeding either returns 429 with the neutral page.
- The link is valid while the request is open, across rounds. It stops working at once when the request closes or is withdrawn, the person is removed from the audience, suspended or deleted, or the feature is turned off.

## What the link can reach

| Reachable | Not reachable |
|-----------|---------------|
| The text of the active covered documents of this one request | Any other document, including nested documents that are not covered |
| The confirm action for this one person | Confirming for anyone else |
| The person's own name, own progress in a pack | The report, counts, other people's names or statuses, comments, history |
| Attachment images of the covered documents, through expiring signed URLs | The app, the API, a session |

## Emails that carry the link

| Email | Sent when | Contents |
|-------|-----------|----------|
| Request (`AcknowledgementRequestEmail`) | a person is added to a round and can open the policy | requester's name and message, due date, excerpt of up to 600 characters, **Open policy** (app URL, needs sign-in), **Acknowledge** (the link) |
| Reminder (`AcknowledgementReminderEmail`) | 3 days before the due date, on the due date, weekly afterwards, and on Nudge | same, with reminder wording |

Both are sent regardless of notification preferences, at most once per slot and at most one reminder per person per request per day, and are suppressed at send time when the person has confirmed or the link would no longer work.
