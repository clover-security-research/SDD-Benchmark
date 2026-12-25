# Contract: Visitor API (unauthenticated bidder surface)

Base: `/apps/dataroom/r/{roomToken}`. All routes are `#[PublicPage]`, CSRF-protected by a per-session token header, `Cache-Control: private, no-store`. The first step of every route is `VisitorAccessGuard`. Ids in responses are opaque handles (research R-4); no counts, group ids or other groups' names ever appear.

Uniform failure rule: any request for an object that is missing, ungranted or in another room returns the same `404 {"message":"Not found"}`. Expired/removed session → `401`. Closed room → `410` with page "Room closed"; Draft → `403` "not open yet".

| Method & path | Purpose | Notes |
|---|---|---|
| `GET /` | Visitor shell/home: granted tree, own group name, deadline (with zone), index link | tree filtered by grants |
| `POST /code` `{email}` | Request code | Always `202 {"message":"Check your inbox"}`; identical for non-invited; throttled per source and address key |
| `POST /verify` `{email, code}` | Exchange code for session cookie | Generic `401` on any failure; 5 failures → pause (same for non-invited) |
| `POST /signout` | End session | |
| `GET /nda` / `POST /nda/accept` | Show/accept current NDA version | all content routes return `403 nda_required` until accepted |
| `GET /tree?node={handle}` | Children of a granted folder | |
| `GET /search?q=` | Search within granted nodes only | |
| `GET /doc/{handle}` | Document metadata: type, page count, can_download | |
| `GET /doc/{handle}/page/{n}?w=` | Watermarked page image | per-view, never cached |
| `POST /doc/{handle}/progress` `{page, seconds}` | Heartbeat for activity | |
| `GET /doc/{handle}/download` | Watermarked copy (PDF/Office/image) or original (other types) | requires `download` grant; else 404-equivalent not-granted response |
| `GET /index.{pdf|xlsx}` | Granted-only index with generation time | |
| `GET /team`, `POST /team/invite`, `POST /team/{publicId}/role`, `DELETE /team/{publicId}` | My team (leads only) | group taken from session, never from client; foreign `publicId` → 404; address in another group → generic "cannot invite this address"; per-actor rate limit |

Rate limits: `/code` and `/verify` per IP and per address key; `/team/invite` per participant.

Security headers: viewer disables text selection and print via CSS and `@media print {display:none}`; CSP forbids framing.
