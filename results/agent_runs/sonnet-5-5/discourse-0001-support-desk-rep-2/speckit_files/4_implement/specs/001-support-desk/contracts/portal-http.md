# Contract: Requester portal (HTTP)

Base path `/support`. Served by plugin controllers outside the forum session. Every response: `Cache-Control: private, no-store`, anonymous page cache disabled, no forum JS/CSS/preload. Every HTML page has a `.json` twin with the same authorization and content (FR-030). All output escaped; subjects, names and file names are text (edge case).

| Method & path | Auth | Purpose | Notes |
|---|---|---|---|
| `GET /support/sign-in` | none | Email entry form | |
| `POST /support/sign-in` | none, CSRF | Request link (`email`) | Always the same 200 response and body. Rate limited per email and IP (FR-027). Sends mail only if the email has ≥1 ticket. |
| `GET /support/sign-in/:token` | none | Confirmation page ("Continue") | Does **not** consume the token (scanner safe). |
| `POST /support/sign-in/:token` | none, CSRF | Consume token, set `_sd_portal` cookie (30 d) | Invalid/used/expired → page offering a new link. |
| `POST /support/sign-out` | portal | End session | |
| `GET /support/tickets?cursor=` | portal | My tickets (requester or active participant), newest first, 30/page; reference, subject, status, last update | Closed included, labelled. |
| `GET /support/tickets/:ref` | portal | Ticket with public replies and attachments | `:ref` e.g. `SD-1042`; 404 (not 403) if not mine. |
| `POST /support/tickets/:ref/replies` | portal, CSRF | Post reply as the person | Same pipeline as an emailed reply (reopen, participants rules do not apply). |
| `POST /support/tickets/:ref/solve` | portal, CSRF | Mark solved | Runs the solved flow. |
| `DELETE /support/tickets/:ref/participants/:id` | portal requester, CSRF | Remove participant | Requester only. |
| `GET /support/rate/:token` / `POST /support/rate/:token` | token | Show / record Good or Bad + comment | Records on POST only; once per cycle. |

**Errors**: 404 for any ticket the session cannot access (no existence disclosure); 429 on rate limit with the same body regardless of address.

**Non-goals**: no forum session is ever created; `GET /session/current.json` is unaffected; portal visits do not create `user_visits`.

**JSON shape** (`/support/tickets.json`, `/support/tickets/:ref.json`):
```json
{ "tickets": [{ "reference": "SD-1042", "subject": "…", "status": "open", "updated_at": "…" }], "next_cursor": null }
{ "ticket": { "reference": "SD-1042", "subject": "…", "status": "open",
  "replies": [{ "id": 1, "author": "…", "created_at": "…", "text": "…", "attachments": [{ "filename": "…", "url": "…" }] }] } }
```
For the requester only, the ticket also carries `"participants": [{ "id": 7, "name": "…" }]` (active participants, so they can be removed). No field exists for notes, agent notes or timeline events.
