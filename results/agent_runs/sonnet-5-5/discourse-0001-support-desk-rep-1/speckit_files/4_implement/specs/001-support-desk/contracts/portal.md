# Contract: Requester Portal (FR-029..034)

Server-rendered pages under `/support-desk/portal/`; each has a `.json` equivalent at the same path. Separate session cookie; no forum login state. All responses `Cache-Control: private, no-store`.

| Path | Method | Behaviour |
|---|---|---|
| `/portal/sign-in` | GET/POST | POST takes an email; response is identical whether or not tickets exist; link emailed only if ≥1 ticket; rate limited per email and client |
| `/portal/link/:token` | GET | Confirmation page only (scanner-safe); no consumption |
| `/portal/link/:token` | POST | Consumes single-use token (30 min), creates 30-day portal session, redirects to list; used/expired → message with new-link offer |
| `/portal/tickets` | GET | Own + participant tickets, newest first, 30/page (`?page=`), `?closed=1` shows Closed; fields: reference, subject, status, updated_at |
| `/portal/tickets/:ref` | GET | Public replies, attachments, status. Not on the ticket ≡ non-existent → identical 404 |
| `/portal/tickets/:ref/replies` | POST | Reply as the user (201) |
| `/portal/tickets/:ref/solve` | POST | Mark solved (204/200) |
| `/portal/tickets/:ref/participants/:id` | DELETE | Requester removes participant (204) |
| `/portal/ratings/:token` | GET/POST | GET shows Good/Bad buttons (no write); POST records rating + optional comment; token bound to recipient+ticket, cannot read ticket data |
| `/portal/sign-out` | POST | Revokes the portal session |

JSON never includes internal notes, agent-only events or other users' data.
