# Contract: Visitor API (public pages, no Nextcloud account)

Base: `/apps/dataroom/r/{roomUuid}`. All routes are `#[PublicPage]`. Authentication after sign-in is the opaque session cookie (see research R2). Every handler order: load session → room state → participant/group → role/grant → action. Failing any step for an item returns the same 404 as a non-existent item.

| Method & path | Session | Behaviour |
|---|---|---|
| `GET /` | none | Sign-in page; Draft → same page with sign-in disabled; Closed → *Room closed* |
| `POST /code` {email} | none | Always `200 {status:"check_inbox"}` with identical body and headers; `AnonRateLimit` per client |
| `POST /verify` {email, code} | none | Success sets cookie; failure generic `400`; 5 failures lock the address 15 min (generic message) |
| `POST /nda` | signed in | Accept current NDA version; required before every route below |
| `GET /tree?item=`, `GET /search?q=` | + NDA | Only granted items, opaque item ids |
| `GET /items/{itemId}/pages/{n}.jpg` | + NDA | Watermarked page, `Cache-Control: private, no-store` |
| `POST /items/{itemId}/heartbeat` | + NDA | Page/seconds for activity |
| `GET /items/{itemId}/download` | + NDA, Download grant | Watermarked PDF or original; View grant → 404 |
| `GET /index.{pdf,xlsx}` | + NDA | Filtered to grants |
| `GET/POST/PUT/DELETE /team[/{participantId}]` | + NDA, lead | Group from session only; no client-supplied group param is read; other groups → 404 |
| `POST /signout` | any | Revokes session |

Never present in any response: other group names/ids/counts, raw file ids, owner uid, file paths outside the granted view.
