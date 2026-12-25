# Contract: Requester portal

Server-rendered pages for requesters and participants (FR-046–FR-056). No forum application is loaded and no forum sign-in is created or used.

## Common rules

- Base path: `/support-desk/portal/:desk_slug`. Unknown desk, or feature off → 404.
- Works on login-required sites; never redirects to the forum login.
- **Session**: cookie `_sd_portal` — opaque random value, `HttpOnly`, `Secure` on HTTPS sites, `SameSite=Lax`, `Path=/support-desk/portal`, 30 days. The server stores only its SHA-256 digest. The forum auth cookie is ignored by these controllers.
- **Caching**: every response that depends on the session is generated per request with `Cache-Control: no-store`. These controllers never opt in to the shared logged-out page cache. Only the sign-in form (identical for everyone) may be cached.
- **Access check on every request**: the session's user must currently be the ticket's requester or a non-removed participant, and must not be suspended or have a screened address.
- **Not found**: a ticket the person is not on and a reference that does not exist return the same 404 page/body, with the same status and headers.
- **State changes**: `POST` only, with a CSRF authenticity token rendered into each form. A request without a valid token → 403, nothing changes.
- **Data variants**: each `GET` page is also available with a `.json` suffix under the same rules and contains only what the page shows (FR-055). Without a session, `.json` returns 401 `{ "error": "sign_in_required" }`; HTML redirects to the sign-in page.
- **Busy**: when the site is shedding load and has dropped cookies for the request, the portal returns 503 with `Retry-After` and a "busy, try again" page; it does not show the sign-in page and does not clear the session.
- Portal pages contain no forum navigation, no forum content, and never any internal note, note author, timeline event, assignee, SLA data, held email or suggested participant.

## Sign-in

| Method & path | Behaviour |
|---|---|
| `GET /sign-in` | Email form with the desk's portal title and logo |
| `POST /sign-in` | Body `email`. **Always** renders the same "If that address has requests with us, we've sent a sign-in link" page with the same status, whether or not the address has tickets, is malformed, is blocked, or is rate limited. If the address belongs to a requester or participant of a ticket in this desk, a link valid for 30 minutes is emailed. Limits: 5 requests per address per hour, plus a per-source limit; exceeding them changes nothing visible (FR-046, FR-048) |
| `GET /sign-in/:token` | Shows a "Continue to your requests" confirmation button. Does **not** consume the token or create a session (mail scanners). An invalid, used or expired token shows the same page offering a new link |
| `POST /sign-in/:token` | Consumes the token (single use, atomic) and starts a 30-day session, then redirects to `/tickets`. Used or expired → the "request a new link" page (FR-047) |
| `POST /sign-out` | Deletes the session server-side and clears the cookie; redirects to `/sign-in` |

The link in a "You've been added" email is a sign-in token of the same kind with the same rules (FR-024).

## Tickets

| Method & path | Behaviour |
|---|---|
| `GET /tickets[?page=N]` | Tickets in this desk where the person is requester or participant, newest first, 30 per page, Closed included and labelled (FR-050) |
| `GET /tickets/:reference` | Ticket page (FR-051) |
| `POST /tickets/:reference/replies` | Body `raw` (1–site max post length). Posts as the person, treated like an email reply (may reopen a Solved ticket inside the reopen window; Pending → Open). Closed tickets → 422 with a "send a new request" message. Rate limited per person; over the limit → 429. Redirects back to the ticket |
| `POST /tickets/:reference/solve` | Requester or participant. Moves the ticket to Solved (same effects as any other solve, FR-057). Already Solved or Closed → no change |
| `POST /tickets/:reference/participants/:participant_id/remove` | **Requester only**; participants get 403. Removed person loses access at their next request (FR-025) |

### `GET /tickets.json`

```json
{
  "tickets": [
    { "reference": "SD-1042", "subject": "Printer will not pair",
      "status": "pending", "last_update_at": "2027-02-03T10:15:00Z" }
  ],
  "page": 1,
  "has_more": false
}
```

### `GET /tickets/:reference.json`

```json
{
  "reference": "SD-1042",
  "subject": "Printer will not pair",
  "status": "pending",
  "created_at": "2027-02-01T09:00:00Z",
  "last_update_at": "2027-02-03T10:15:00Z",
  "can_remove_participants": true,
  "participants": [ { "id": 7, "name": "Sam Lee" } ],
  "replies": [
    { "author_name": "Dana (Support)", "from_support": true,
      "created_at": "2027-02-01T09:20:00Z", "html": "<p>…</p>",
      "attachments": [ { "filename": "guide.pdf", "size": 48211, "url": "…" } ] }
  ],
  "received_files": [ { "filename": "crash.dmp", "size": 183500211 } ]
}
```

- `replies` are the ticket's regular, visible, non-deleted posts only, oldest first.
- `attachments` are files on those replies, including copies fetched from public trusted hosts (FR-043).
- `received_files` are receipts (name and size, no URL) for copies fetched from admin-approved private-network hosts.
- `status` is one of `new, open, pending, on_hold, solved, closed`.
- Participant `id` is an opaque id valid for this ticket; no email addresses of other people are exposed beyond what the email thread already shows them by name.

## Satisfaction rating (outside the portal session)

| Method & path | Behaviour |
|---|---|
| `GET /support-desk/rate/:token[?rating=good\|bad]` | Confirmation page with the rating preselected and an optional comment field. Records nothing |
| `POST /support-desk/rate/:token` | Body `rating` (`good`/`bad`), `comment` (≤ 1000). Records the rating; a later submission replaces it. Invalid or superseded token → generic "this link is no longer valid" page (FR-061) |

The token is unguessable, tied to one ticket and one solve; only its digest is stored.

## Portal emails

| Email | To | Content rules |
|---|---|---|
| Sign-in link | the address entered | Link valid 30 minutes; nothing about tickets |
| Acknowledgement | requester | Subject `[SD-1042] <original subject>`; not sent in response to auto-replies |
| You've been added to [SD-1042] | new participant, once per ticket | Public replies so far, oldest first, attachments as links, portal sign-in link; no notes |
| Your request SD-1042 has been solved | requester and each participant, once per solve | `SD-1042-transcript.pdf` (customer transcript); the requester's copy has Good / Bad links. If the PDF exceeds the site's email attachment limit it is omitted and the email points to the portal |
