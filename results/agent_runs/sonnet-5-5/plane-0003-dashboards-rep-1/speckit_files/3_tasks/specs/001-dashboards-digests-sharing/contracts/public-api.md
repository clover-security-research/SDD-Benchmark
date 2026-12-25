# Contract: Unauthenticated public / embed / unsubscribe API

Implemented in `plane/space/views/dashboard.py` (routes under `/api/public/dashboards/…`, mirroring the published-project space API). No session; all endpoints throttled per client IP (`PublicDashboardThrottle`). Only `GET` for data; `POST` only for unsubscribe confirm.

| Method & path | Purpose |
|---|---|
| `GET /api/public/dashboards/<anchor>/` | Public page definition + aggregate series |
| `GET /api/public/dashboards/embed/?token=<token>` | Same payload for an embed; token = signed `{dashboard, link, epoch, iat}` |
| `GET /api/public/dashboards/unsubscribe/<token>/` | Confirm page data (digest title only, no recipient info) |
| `POST /api/public/dashboards/unsubscribe/<token>/` | Idempotent unsubscribe |

## Behavior
- **Uniform failure**: unknown, disabled, rotated, expired, deleted, workspace/instance-disabled, owner-deactivated, bad signature, Redis unavailable → identical `404 {"error": "not_available"}` (same headers/timing class).
- **Revocation**: epoch compare via Redis, effective on the next request (≤60 s budget).
- **Payload allow-list** (anything else is dropped by construction):
  ```
  { name, icon, widgets: [{ id, type, title, layout{x,y,w,h}, unit?,
      series: [{label, value}] | value | sparkline[]  | row_count (table),
      stale: bool }] , computed_at }
  ```
  - No work-item titles/descriptions/comments, emails, user ids, project list/ids, external URL/header/error text, filters UI config.
  - Assignee group-by buckets: display name only.
  - Table widgets: `row_count` only.
- **Not exposed**: rows, CSV, PNG, drill-in, filters, editing, activity.
- Computation audience: `owner_aggregate` (projects the owner currently belongs to); cache-first, so no DB work on the hot path.
- Embed route sets `Content-Security-Policy: frame-ancestors *`; the public page sets `frame-ancestors 'none'`. Both set `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on errors, short public cache (≤60 s) on success.
- Unsubscribe token: HMAC over `{digest_id, recipient_id}`; works without login; response never echoes email or other recipients.

## Web routes (apps/space)
`/dashboards/<anchor>` (page) and `/dashboards/embed?token=…` (iframe-friendly chrome-less variant). Embed code copied by owners/editors:
```html
<iframe src="<SPACE_BASE_URL>/dashboards/embed?token=…" width="100%" height="600" loading="lazy" referrerpolicy="no-referrer"></iframe>
```
