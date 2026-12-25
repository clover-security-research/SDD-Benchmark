# Contract: Requester portal (HTTP)

Base path `/support` (title/logo per desk). All responses: `Cache-Control: private, no-store`, `X-Robots-Tag: noindex, nofollow`. No forum session is read or created. When the feature is disabled every route returns 404. Each page also has a JSON form (`.json` or `Accept: application/json`) with identical access rules (FR-040).

| Method & path | Purpose | Notes |
|---|---|---|
| `GET /support/sign-in` | email entry form | |
| `POST /support/sign-in` | request a link | Always `200` with the same body and same work done (enqueue-only). Rate limited per address and per IP; over-limit returns the same generic body for addresses and `429` only for per-IP flooding. |
| `GET /support/link/:token` | confirmation page | Does not consume the token (scanner-safe) |
| `POST /support/link/:token` | consume token | Single use, ≤ 30 min; sets `_sd_portal` cookie (30 d, HttpOnly, Secure, SameSite=Lax). Used/expired → refusal page inviting a new request. |
| `DELETE /support/session` | sign out | `204` |
| `GET /support/tickets?page=&closed=1` | list | requester or participant tickets only; newest first; 30 per page; closed hidden unless `closed=1` |
| `GET /support/tickets/:reference` | ticket page | public replies, attachments, status. Not-on-ticket and nonexistent both → identical `404`. Never includes internal notes or any trace of them. |
| `POST /support/tickets/:reference/replies` | reply | CSRF-protected; posted as the visitor; `201` |
| `POST /support/tickets/:reference/solve` | mark solved | CSRF-protected; calls `Ticket::Solve`; `204` |
| `DELETE /support/tickets/:reference/participants/:id` | remove participant (requester only) | `204`; participant loses access immediately |
| `GET /support/rate/:token` | rating confirmation page | does not record |
| `POST /support/rate/:token` | record Good/Bad + comment | once per token; `201`; repeat → idempotent notice |

Token handling: 256-bit random, stored as digest, single user binding, revocable.

JSON list item: `{reference, subject, status, updated_at, relationship: "requester"|"participant"}`. JSON ticket: `{reference, subject, status, posts:[{id,author,created_at,cooked,attachments:[{filename,url}]}], participants}` with public posts only.
