# Contract: requester portal

Server-rendered HTML under `/support`. Works without JavaScript and on sites with `login_required`. All routes return 404 while the plugin is off.

| Method and path | Session | Purpose |
|---|---|---|
| `GET /support` | optional | Ticket list, or the sign-in form |
| `POST /support/sign-in` | – | Ask for a link. Always the same page |
| `GET /support/sign-in/:token` | – | Confirm page. Changes nothing |
| `POST /support/sign-in/:token` | – | Uses the link up, sets the cookie, redirects |
| `POST /support/sign-out` | yes | Revokes the session |
| `GET /support/tickets/:reference` | yes | Ticket page |
| `POST /support/tickets/:reference/replies` | yes | Reply, with attachments |
| `POST /support/tickets/:reference/solve` | yes | Mark solved |
| `POST /support/tickets/:reference/participants` | requester | Add a person |
| `POST /support/tickets/:reference/participants/:id/remove` | requester | Remove a person |
| `GET /support/files/:public_id/:filename` | portal or forum | Open an attachment |
| `GET /support/rate/:token?score=good` | – | Rating page, choice preselected. Records nothing |
| `POST /support/rate/:token` | – | Records the rating |

There is no JSON form of these pages in v1. If one is added, it must use the same base controller.

## Rules for every response

1. Identity comes only from the `_support_portal` cookie. `current_user` is never read, except on the files route, and no forum session is created.
2. `Cache-Control: private, no-store`. `discourse_expires_in` is never called.
3. `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, `frame-ancestors 'none'`.
4. If `env["DISCOURSE_FORCE_ANON"]` is set, reply 503 with `Retry-After`, not the sign-in page.
5. Tickets are found only through `Ticket.on_ticket(user)`. A ticket the person is not on and a missing one share one code path and return the same 404.
6. Every change is a POST with a CSRF token.

## What the ticket page may contain

Reference, subject, status, people on the ticket, and public posts with author, time and attachments. Posts are counted from 1 in the portal; forum post numbers are not shown. Never: notes, held messages, proposals, timeline events, assignee, priority, SLA, tags, verification state, macro names, or any count or time derived from them.

The page is built from `Portal::TicketPresenter`, which has no access to notes or held messages. People are shown by name; the email address is shown only for the visitor and, to the requester, for participants.

## Sign-in

- The request form normalises the address, applies limits, enqueues `Jobs::SupportDesk::SendPortalLink` and renders. It never looks the address up.
- Limits: 5 per address per hour and 20 per IP per hour. Hitting the address limit still shows the normal page. Hitting the IP limit gives 429, whatever the address.
- Expired and used links show the same page with a button to ask for a new one.

## Files

Access is checked per request against the attachment's owner (see [data-model.md](../data-model.md#attachment--support_desk_attachments)). Failure is 404. Without any session, the route redirects to sign-in without saying whether the file exists. Files download as attachments; only raster images may show inline. The response has `nosniff` and CSP `sandbox`, and never exposes the storage URL.
