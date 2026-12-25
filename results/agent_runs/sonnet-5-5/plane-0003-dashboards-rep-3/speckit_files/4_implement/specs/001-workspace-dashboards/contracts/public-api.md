# Contract: Public page & embed API (anonymous)

Served by the `space` app; no session, no cookies required, read-only (GET only).

| Method & path | Notes |
|---|---|
| `GET /api/public/dashboards/{anchor}/` | Public page payload |
| `GET /api/public/dashboards/embed/{token}/` | Embed payload; `token` = signed `{did, gen, exp ≤ 365 d}` |

Behaviour
- Verify anchor/token, then check Redis share state `{enabled, generation}` (TTL 60 s). Mismatch, disabled, workspace/instance public off, owner removed, deleted → `404` (same body for all causes) within 1 minute (FR-037).
- Payload from cache, no primary DB query when warm (FR-038). Cold miss: one DB read, then cached.
- Response: `{name, layout, widgets: [{id, type, title, position, unit?, series?, value?, stale?, row_count? }]}`. Allowed content only: aggregates, labels (assignee = display name), units. Tables → `row_count` only.
- Never present: work-item titles/rows, comments, emails/avatars, external URL/header/path, CSV links, filters, drill-in URLs.
- Headers: `Cache-Control: public, max-age=30`, `X-Robots-Tag: noindex`; embed route allows framing, page route denies.
- Computed over the owner's project access at refresh time (FR-035).
- Anonymous throttle per IP; no endpoint accepts writes.

Unsubscribe (anonymous): `GET/POST /api/public/dashboards/digests/unsubscribe/{token}/` → marks that recipient on that digest unsubscribed; idempotent.
