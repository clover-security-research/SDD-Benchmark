# Contract: Requester Portal (`/support`)

Served by plugin controllers inheriting `DiscourseSupportDesk::Portal::BaseController`. Background: [research R11, R14](../research.md). Requirements: FR-039 to FR-049, FR-061.

## Rules that apply to every route

- **Feature off** (`support_desk_enabled = false`): every route answers 404.
- **Identity**: resolved only from the `_sd_portal` cookie → `support_desk_portal_sessions` (not expired, not revoked, user not suspended/anonymised). `current_user` and forum cookies are never read or written. A forum login does **not** grant portal access and a portal session does **not** grant forum access.
- **Cookie**: `_sd_portal=<opaque>; Path=/support; HttpOnly; Secure; SameSite=Lax; Max-Age=2592000`.
- **Authorisation on every request**: a ticket is visible iff the portal user is its requester or an `active` participant. Every other case — unknown reference, another desk's reference, someone else's ticket, removed or pending participant — returns the *same* 404 body.
- **Caching**: every response that depends on the session carries `Cache-Control: no-store, private` and `Vary: Cookie` and is never passed to the anonymous cache. Only `GET /support` is cacheable.
- **CSRF**: every non-GET requires a valid authenticity token; failure → 403 and no change.
- **Formats**: every page is also available at the same path with `.json`, with identical access rules; the HTML view renders from the same payload.
- **Not signed in**: HTML → redirect to `/support`; JSON → 401 `{ "error": "not_signed_in" }`.
- **Never present in any payload or page**: internal notes, agent-only notes, small actions, timeline events, deleted or hidden posts, edit history, SLA fields, assignee, priority, tags, any email address other than the portal user's own, rating tokens.

## Routes

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/support` | none | Sign-in form (desk-neutral; cacheable) |
| POST | `/support/sign-in-link` | none | Request a link |
| GET | `/support/sign-in/:token` | none | Confirmation page; **changes nothing** |
| POST | `/support/sign-in` | none | Consume link, start session |
| POST | `/support/sign-out` | session | Revoke session |
| GET | `/support/my` | session | Ticket list |
| GET | `/support/my/:reference` | session | Ticket page |
| POST | `/support/my/:reference/replies` | session | Reply |
| POST | `/support/my/:reference/solve` | session | Mark as solved |
| DELETE | `/support/my/:reference/participants/:id` | session (requester only) | Remove participant |
| GET | `/support/my/:reference/attachments/:upload_id` | session | Download attachment |
| GET | `/support/rate/:token` | token | Rating confirmation page; **records nothing** |
| POST | `/support/rate` | token | Record rating |

### `POST /support/sign-in-link`

Body: `email` (string, ≤ 254).

Response is **always** 200 with the same page / `{ "status": "ok" }`, whether or not the address has tickets, is malformed, or is rate-limited per address. Work happens in a background job. A link is mailed only when the address belongs to a user who is requester or active participant on ≥ 1 ticket.

Limits: 3 per address per hour (silent), 10 per IP per hour (429 for that IP, independent of the address).

### `GET /support/sign-in/:token` → `POST /support/sign-in`

GET shows "Continue to your requests" with a form posting `token`. It does not look the token up, so the page is identical for valid, used, expired and invalid tokens.

POST consumes the token atomically.

| Case | Result |
|---|---|
| Valid, unused, ≤ 30 min old | Sets `_sd_portal`, 302 to `/support/my` (JSON: 200 `{ "status": "signed_in" }`) |
| Used, expired, unknown | 422 page offering a new link; identical for all three |

### `GET /support/my(.json)`

Query: `page` (integer ≥ 1). 30 per page, ordered by last update descending, all statuses including Solved and Closed, across all desks.

```json
{
  "tickets": [
    {
      "reference": "SD-1042",
      "subject": "Printer will not connect",
      "status": "open",
      "updated_at": "2027-02-03T10:15:00Z",
      "available": true
    }
  ],
  "page": 1,
  "has_more": false,
  "portal": { "title": "Northwind support", "logo_url": "/uploads/…" }
}
```

`available: false` when the underlying conversation was deleted (subject shown, page not openable).

### `GET /support/my/:reference(.json)`

`:reference` is case-insensitive (`sd-1042`).

```json
{
  "ticket": {
    "reference": "SD-1042",
    "subject": "Printer will not connect",
    "status": "open",
    "created_at": "…",
    "updated_at": "…",
    "is_requester": true,
    "can_reply": true,
    "can_mark_solved": true
  },
  "replies": [
    {
      "id": 501,
      "author_name": "Dana (Northwind support)",
      "author_role": "agent",
      "created_at": "…",
      "html": "<p>…</p>",
      "attachments": [
        { "id": 77, "filename": "crash.log", "size": 10240,
          "url": "/support/my/SD-1042/attachments/77" }
      ]
    }
  ],
  "participants": [ { "id": 9, "name": "Sam Lee", "removable": true } ]
}
```

- `replies` comes only from the public-replies allow-list ([data-model](../data-model.md#read-model-used-for-every-customer-facing-surface)).
- `author_role` ∈ `requester | participant | agent`. `author_name` is a display name; never an email address.
- `participants[].removable` is true only when the viewer is the requester.
- `can_reply` is false for Closed tickets (a reply by email opens a follow-up ticket).

### `POST /support/my/:reference/replies`

Body: `raw` (string, site post length limits). Creates a regular post as the portal user with the same effects as an emailed reply (status moves, agent notifications, reopen-window rule). Limit: 20 per user per hour → 429.

201 with the new reply object. 404 if not on the ticket. 422 with messages on validation failure.

### `POST /support/my/:reference/solve`

Requester or active participant. 200 `{ "status": "solved" }`. Idempotent: already Solved/Closed → 200, no second solved email.

### `DELETE /support/my/:reference/participants/:id`

Requester only; a participant calling it gets the standard 404. 204 on success. Effective immediately for mail, portal access and the removed person's existing sessions.

### `GET /support/my/:reference/attachments/:upload_id`

Serves the file only if that upload is attached to a public reply of this ticket; `Content-Disposition: attachment`; `Cache-Control: no-store, private`. Otherwise 404.

### `GET /support/rate/:token` → `POST /support/rate`

GET query: `rating=good|bad` (pre-selects). Renders a form; records nothing.

POST body: `token`, `rating` (`good` | `bad`), `comment` (optional, ≤ 2,000). 200 thank-you page. Replaces any earlier rating on the ticket. Invalid/expired token → 404. Sets no cookie and creates no session.

## Contract tests to write (request specs)

1. Sign-in-link response is byte-identical for known, unknown and malformed addresses, and no mail is enqueued for unknown ones.
2. GET of a sign-in link any number of times does not consume it; second POST fails.
3. With a portal session, `GET /` and `GET /session/current.json` behave as logged out; no `UserVisit`, no `last_seen_at` change.
4. Two sessions requesting `/support/my` and `/support/my.json` interleaved never receive each other's tickets; the anonymous cache holds no entry for those paths; headers include `no-store`.
5. `/support/my/SD-<n>` returns identical 404s for nonexistent, not-yours, removed-participant, pending-participant.
6. No payload or page for a ticket with internal notes contains any note text (checked against HTML and JSON).
7. Non-GET without authenticity token → 403; cross-site form POST changes nothing.
8. GET on rating link records nothing; POST records; second POST replaces.
9. Feature disabled → 404 everywhere.
