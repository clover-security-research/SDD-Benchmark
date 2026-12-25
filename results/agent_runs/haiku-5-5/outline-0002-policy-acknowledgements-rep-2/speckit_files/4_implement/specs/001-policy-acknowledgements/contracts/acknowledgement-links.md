# Contract: Acknowledgement Links (signed-out)

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (Decisions 2 and 3)

These endpoints and pages are used by people who hold an email link and are not signed in. They are the only unauthenticated write path in this feature, so they carry the strictest rules.

## Token format

A link token is `base64url(payload).base64url(hmac)`.

- `payload` is JSON with `r` (request ID), `u` (audience user ID) and `n` (round number).
- `hmac` is HMAC-SHA256 of the encoded payload, keyed with a key derived from `env.SECRET_KEY` for this purpose only.
- Verification uses `safeEqual` from `server/utils/crypto` on the signature, then the database state is checked on every request.
- The token contains no name, email address or document title (FR-019).

Tokens are not stored. Revocation happens through request state and round number, so closing, withdrawing or asking again invalidates links without any token table (FR-018).

## Pages

| Route | Purpose |
|---|---|
| `/acknowledge/:token` | Shows the policy text, the owner's message, the due date and the **I've read and understood** button. Does not record anything on GET (Decision 3). |
| `/open/:token` | **Open policy** link. Shows the policy text read-only. Records nothing. |

Both pages are served by the SPA catch-all in `server/routes/app.ts`. They must not be mounted under a share domain and must not load the workspace shell for signed-out visitors.

Each page must:

- Respond with the same generic page for an invalid, altered or foreign token, with no detail about the request or person (FR-019).
- Set `X-Robots-Tag: noindex` and a `Referrer-Policy` that does not leak the token.
- Use `sanitizeUrl()` for any link rendered from user-controlled data (AGENTS.md security rule).

## Endpoints

These are RPC-style endpoints without `auth()`. Each one uses `rateLimiter` with a per-token and per-IP key from `Redis.ephemeralClient`.

### acknowledgementLinks.info

**Request**: `{ "token": "string" }`

**Response** `200` when valid and current:

```json
{
  "data": {
    "state": "outstanding | confirmed | closed | stale | invalid",
    "firstName": "Sam",
    "documentTitle": "Clinical Handbook",
    "policyHtml": "...",
    "message": "optional owner message",
    "dueAt": "2027-01-07T17:00:00Z",
    "requiresTypedName": false
  }
}
```

- `state` is `outstanding` when the caller can confirm, `confirmed` when a response already exists for the current round (the page shows the existing confirmation and the policy text, with no second record; User Story 2, scenario 2), `closed` when the request is closed or withdrawn (the page says the request is no longer open and still shows the policy; User Story 2, scenario 3), and `stale` when the token's round is older than the current round (the page asks for the most recent email; User Story 2, scenario 4).
- `invalid` returns the generic "link not valid" payload with no other fields (User Story 2, scenario 5).
- The first name is returned only for `outstanding` and `confirmed`. It is the only personal detail shown, and it is shown only to the person the link was issued to.
- `policyHtml` is the document's current content, rendered read-only. For a document that is archived or deleted, it is the latest revision the person confirmed, or the latest revision when they have not confirmed.

### acknowledgementLinks.confirm

Records the confirmation after the person presses the button on `/acknowledge/:token` (Decision 3).

**Request**: `{ "token": "string", "typedName": "optional, required when the request requires it" }`

**Rules**

- Runs in a transaction. Locks the audience member row (`LOCK.NO_KEY_UPDATE`, `of` set to the audience member model) and inserts the response with `ON CONFLICT DO NOTHING` on the per-round unique key.
- Refused without recording when the request is closed or withdrawn, the round is stale, the token is invalid, or the person is no longer in the audience (FR-018).
- Records method `email`, the time, the typed name when required, the IP address, the user agent and the latest revision ID (FR-010, FR-017).
- A repeated POST returns the existing confirmation and records nothing new (FR-012).

**Response** `200`: `{ "data": { "state": "confirmed", "acknowledgedAt": "...", "firstName": "Sam", "policyHtml": "..." } }`.

**Side effects**: writes `acknowledgement_responses.create` with `method: email`, and emits a websocket update to the document room (SC-005).

## Email content

The request email (`AcknowledgementRequestEmail`) and reminder email (`AcknowledgementReminderEmail`) contain:

- The owner's message, if any, and the due date (FR-015).
- The first 600 characters of the policy in the document's language (A3).
- An **Open policy** action linking to `/open/:token`.
- An **Acknowledge** action linking to `/acknowledge/:token`.

Neither email contains the other audience members' names, the number of people in the audience, or the device details of anyone.

Emails are sent through `BaseEmail`. The reminder template's `beforeSend` reloads the audience member and the response and returns `false` when the person has already confirmed, the request is not open, or the token's round is no longer current (AGENTS.md email rule, SC-004). Request emails are always sent to outstanding members (FR-041), so they are not gated on notification settings.

## Rate limits and abuse

- `acknowledgementLinks.info` and `acknowledgementLinks.confirm` are limited per IP and per token (`RateLimiterStrategy`, backed by `Redis.ephemeralClient`).
- Invalid tokens return `state: "invalid"` with the same status code and response shape as any other state, so the status code cannot be used to tell a bad token from a real one. Responses for a valid token reveal only what that token already proves (its own state).
