# Contract: Requester portal (HTTP)

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: R11

The portal is server-rendered under a desk-scoped path. Every page has a `.json` variant with the same access rules (FR-050). Pages are not forum pages: they do not load the forum application, set the forum session cookie, or count as active users.

Base path: `/support/{desk_slug}` (the slug is the group's name; a desk slug collision is rejected at desk creation).

## Pages and endpoints

| Method | Path | Purpose | Auth | Success | Notes |
|--------|------|---------|------|---------|-------|
| GET | `/support/{desk}` | Start page (email form) | none | 200 | Shows the form and portal title and logo. |
| POST | `/support/{desk}/sign-in` | Request a sign-in link | none | 200 | Same body for known and unknown addresses (FR-042). Sends email only if the address has a ticket. Rate-limited per IP and per address. |
| GET | `/support/{desk}/sign-in/{token}` | Confirm a sign-in link (button only) | none | 200 | Renders a confirmation page with a button that POSTs to the same path. Never consumes the link, starts a session or reveals whether the link is valid, because mail scanners and link prefetchers follow GET links. HTML only. |
| POST | `/support/{desk}/sign-in/{token}` | Consume a sign-in link | none | 302 to `/support/{desk}` on success | Sets the portal cookie. Invalid, used or expired: 200 with "request a new link" text and no session (User Story 4 scenario 4). |
| POST | `/support/{desk}/sign-out` | End the portal session | portal session | 302 | Sets `revoked_at` (FR-051). |
| GET | `/support/{desk}/tickets` | Ticket list | portal session | 200 | Newest first, 30 per page, `?page=N` (FR-047). |
| GET | `/support/{desk}/tickets/{reference}` | Ticket page | portal session, ticket access | 200 | Public replies and attachments, status, reply box, "Mark as solved" (FR-048). |
| POST | `/support/{desk}/tickets/{reference}/replies` | Post a reply | portal session, ticket access | 201 | Posted under the requester or participant's name (FR-049). |
| POST | `/support/{desk}/tickets/{reference}/solve` | Mark solved | portal session, ticket access | 204 | Triggers the solved notification (FR-052). |

`{reference}` is the desk-scoped number, for example `SD-1042`. Lookup is case-insensitive.

## JSON variants

Each GET above is also available with `.json`, for example `GET /support/{desk}/tickets.json`. The response shape matches the HTML data and uses the same access rules (FR-050).

### `GET /support/{desk}/tickets.json`

```json
{
  "tickets": [
    {
      "reference": "SD-1042",
      "subject": "Firmware update fails",
      "status": "open",
      "last_updated_at": "2027-02-01T10:12:00Z"
    }
  ],
  "page": 1,
  "per_page": 30,
  "total": 1
}
```

`status` values: `new`, `open`, `pending`, `on_hold`, `solved`, `closed`. Closed tickets are included (Assumptions, open question 3).

### `GET /support/{desk}/tickets/{reference}.json`

```json
{
  "reference": "SD-1042",
  "subject": "Firmware update fails",
  "status": "solved",
  "can_reply": true,
  "can_mark_solved": true,
  "replies": [
    {
      "author": "Jane Customer",
      "created_at": "2027-02-01T10:12:00Z",
      "body_html": "<p>Still broken.</p>",
      "attachments": [
        { "filename": "crash.log", "url": "https://example.invalid/uploads/crash.log" }
      ]
    }
  ]
}
```

Agent-only notes, other customers' tickets and whisper posts never appear in this payload (FR-046).

## Access rules

- No portal session: `GET` ticket pages and data return 403 with no ticket content (User Story 4 scenario 10). Redirect to the start page for HTML.
- A portal session may see a ticket only when its identity is the requester or an active participant (FR-046).
- Reply and solve require the same identity check. Requesters and participants may only mark a ticket solved; they cannot change status otherwise (FR-062).

## Cookie

| Name | Value | Attributes |
|------|-------|------------|
| `support_desk_portal` | random token (raw), digest stored | `HttpOnly`, `Secure`, `SameSite=Lax`, path `/support/{desk}`, max-age 30 days |

The forum session cookie is never set or read by these endpoints (FR-044, FR-045).

## Caching

Ticket list and ticket pages may be cached for up to 60 seconds (Assumptions, portal freshness). Responses to a portal session are `Cache-Control: private`.

## Errors

| Case | Status |
|------|--------|
| Start page for unknown desk | 404 |
| Sign-in request rate-limited | 429 with the same uniform body |
| Invalid or used link (POST sign-in link) | 200 with "request a new link" |
| Unauthenticated ticket access | 403 |
| Reply or solve on a closed ticket | Handled as a new linked ticket (FR-057), not an error |
