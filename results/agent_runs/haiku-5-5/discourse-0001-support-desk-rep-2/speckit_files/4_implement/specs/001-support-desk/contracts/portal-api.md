# Contract: Requester portal

**Covers**: FR-034 to FR-040, FR-041 to FR-045 (rating and reopen, customer side), FR-039. Feature: [spec.md](../spec.md) | Plan: [plan.md](../plan.md) | Research: R10, R11, R12

The portal is a standalone page per desk. It is not part of the forum shell and never creates a forum session (FR-036). Every screen is rendered from the JSON below (FR-040). Paths are not under `/t/` or `/u/`, so forum routes and session handling do not apply.

Base path: `/support/:desk_slug` (desk slug is the desk's group name, lowercased).

Session cookie: `support_desk_portal`. HTTP-only, secure, same-site lax, separate from the forum's session cookie. Its value is a random token whose SHA-256 is stored in `support_desk_portal_sessions`.

Caching: the HTML shell and the sign-in page may be cached publicly for up to 60 seconds. All JSON under `/support/:desk_slug/api/...` is served with `Cache-Control: private, no-store`, because it is person-specific (research R11).

## Sign-in

### `POST /support/:desk_slug/api/sign-in-requests`
Body: `{ "email": "sam@example.com" }`

Response is always the same, regardless of whether the email has tickets:
- `202 Accepted`
- `{ "message": "If this address has support requests, a sign-in link is on its way." }`

Behaviour:
- A sign-in link email is enqueued only if the address has at least one ticket on the desk where the person is the requester or a participant (FR-034).
- The enqueue, the response and the timing are the same in both cases. Only the enqueued work differs (SC-007).
- Rate limited per IP and per email with `RateLimiter`. Over the limit returns `429` with the same body shape, so the limit does not reveal account existence.

### `GET /support/:desk_slug/sign-in/:token`
Consumes a link.
- Valid, unused, under 30 minutes: sets the portal session cookie (30 days), marks the link consumed, and redirects to `/support/:desk_slug`. Works from any browser (spec edge case).
- Used, expired or unknown: renders a page asking the visitor to request a new link (US5 scenario 3). Returns `410 Gone` for an expired or used link, and `404` for an unknown one, with the same page body.

The forum session is not touched in any case (FR-036).

### `POST /support/:desk_slug/sign-out`
Ends the portal session → `204`.

## Ticket list

### `GET /support/:desk_slug/api/tickets?page=1`
Requires a portal session. Lists tickets where the signed-in person is the requester or a non-removed participant, newest first, 30 per page (FR-037). Closed tickets are included with their status (spec, Assumptions).

```json
{
  "tickets": [
    {
      "reference": "SD-1042",
      "subject": "Firmware update fails",
      "status": "open",
      "updated_at": "2026-12-24T10:00:00Z",
      "role": "requester"
    }
  ],
  "page": 1,
  "has_more": false
}
```

Without a valid session: `401` with `{ "error": "sign_in_required" }`.

## Ticket

### `GET /support/:desk_slug/api/tickets/:reference`
Requires a portal session.

Returns the ticket only if the signed-in person is the requester or a non-removed participant. Otherwise returns `404` with the same body as a ticket that does not exist (FR-039, US5 scenario 5). The response never reveals whether the reference exists.

```json
{
  "reference": "SD-1042",
  "subject": "Firmware update fails",
  "status": "open",
  "role": "requester",
  "solved_at": null,
  "auto_close_at": null,
  "can_reply": true,
  "can_mark_solved": true,
  "posts": [
    {
      "id": 501,
      "author": { "name": "Sam", "role": "requester" },
      "cooked": "<p>Still failing on 4.2.1</p>",
      "created_at": "2026-12-24T10:00:00Z",
      "attachments": [
        { "id": 88, "filename": "crash.log", "url": "/uploads/...", "size": 14002 }
      ],
      "source_link": null
    }
  ],
  "rating": null
}
```

Rules:
- `posts` contains only public replies (FR-018, SC-005). Internal notes are never included in this response.
- `attachments` lists files the desk attached, including downloaded linked files (FR-033, US7 scenario 7).
- `cooked` is sanitized server-side with the existing cooking pipeline. Client code must render it as HTML only through the sanitized path (CLAUDE.md XSS rules).
- `author.role` is `agent` for an agent's public reply and `requester` or `participant` otherwise. It does not reveal agent identity beyond the name used in public replies.

## Replies and solve

### `POST /support/:desk_slug/api/tickets/:reference/replies`
Body: `{ "raw": "...", "upload_ids": [] }`. Requires a portal session and that the person is on the ticket (FR-038).

- `201 Created` with the new post in the same shape as above.
- Recorded under the person's name, as if sent by email (US5 scenario 6).
- A reply on a Solved ticket within 14 days reopens it to `open`. After 14 days it creates a new ticket linked to this one (FR-045).

### `POST /support/:desk_slug/api/tickets/:reference/solve`
Marks the ticket solved → `204`. Sends the solved email as any other solve (FR-041). Already solved → `204`, no second email.

## Participants

### `DELETE /support/:desk_slug/api/tickets/:reference/participants/:user_id`
Requires a portal session. Only the requester may remove a participant (FR-016). Removal sets `removed_at` on the participant row, which also revokes that person's portal access to the ticket.

- `204` on success.
- `403` with `{ "error": "forbidden" }` when the signed-in person is on the ticket but is not its requester.
- `404` when the ticket is not visible to the signed-in person, or the user is not an active participant on it.

## Uploads

### `POST /support/:desk_slug/api/uploads`
Multipart. Requires a portal session. Returns `201` with `{ "id": 88, "url": "..." }`. Uses `UploadCreator` (FR-033), owned by the requester.

## Rating (from the solved email)

### `GET /support/:desk_slug/rate/:token`
Landing page with Good and Bad buttons and an optional comment field. Does not record anything (research R12, CLAUDE.md: state changes use POST). The token is a signed `ActiveSupport::MessageVerifier` value binding the ticket and requester, expiring with the reopen window.

### `POST /support/:desk_slug/rate/:token`
Body: `{ "rating": "good" | "bad", "comment": "optional" }`
- `204` on first rating, recorded on the ticket (FR-044).
- A second rating replaces the first and updates `rated_at`.
- Invalid or expired token → `404`.

## Error shape

All JSON errors: `{ "error": "<code>", "message": "<human text>" }`. Codes used: `sign_in_required`, `not_found`, `rate_limited`, `invalid`, `forbidden`.

State-changing requests (POST, DELETE) to the JSON API must send the header `X-Support-Desk-Request: portal`. Without it the response is `403` with code `invalid`. The rating form is exempt because its signed token is the authorization.

## Out of scope for this contract

- Internal-note access of any kind (SC-005)
- Forum login, user directory, or any forum route (FR-036)
- Transcript export for requesters (the customer transcript arrives by email, FR-042)
