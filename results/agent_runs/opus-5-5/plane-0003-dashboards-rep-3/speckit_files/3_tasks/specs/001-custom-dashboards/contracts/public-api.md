# Contract: Public API (`/api/public/…`) — public page, embed, unsubscribe

**Feature**: `001-custom-dashboards` | Consumers: `apps/space` (via `packages/services/src/workspace-dashboard/sites-dashboard.service.ts`), email clients (one-click unsubscribe)

Mounted under the existing `api/public/` include (`apps/api/plane/space/urls/`), new module
`apps/api/plane/space/urls/dashboard.py`, views in `apps/api/plane/space/views/dashboard.py`.

Common rules
- Anonymous (`AllowAny`), no session or cookies used, `Cache-Control: no-store`.
- Throttle `PublicDashboardThrottle`: 120 requests/min per client IP per dashboard ⇒ `429` (FR-045).
- **Uniform refusal**: invalid/rotated/disabled anchor, deleted dashboard, feature flag off,
  workspace or instance disallowing public dashboards, owner inactive, bad/expired/tampered/old-generation
  embed token ⇒ `404 {"error": "dashboard_not_shared"}` — no name, no data (FR-043, edge cases).
- Data is computed for the dashboard **owner** with the **saved** filters, audience `public`
  (never shared with app results, FR-016).
- **Forbidden content** (FR-041, SC-007) — must never appear in any response body: work-item ids,
  sequence ids, titles, descriptions, comments; user ids, emails, avatars; project ids, identifiers or
  names; label/state/cycle/module **ids**; external URL, header name/value, JSON path, error status or
  excerpt. Contract tests assert this with a recursive key/value scan.

---

## `GET /api/public/dashboards/anchor/<anchor>/`

Public page metadata + widget list.

```json
{
  "name": "EMEA Ops",
  "description": "…",
  "logo_props": {},
  "refreshed_at": "2026-12-12T08:00:00Z",
  "widgets": [
    {"key": "w1", "widget_type": "bar", "title": "By state", "x": 0, "y": 0, "w": 6, "h": 4,
     "chart": {"variant": "stacked", "show_legend": true}}
  ]
}
```

`key` is an opaque per-response alias (not the widget UUID) used only to request widget data within the
same anchor.

## `GET /api/public/dashboards/anchor/<anchor>/widgets/<key>/`

```json
{
  "status": "ok" | "empty" | "stale" | "disabled",
  "number": {"value": 42, "unit": null},
  "series": {"data": [{"key": "0", "name": "In Progress", "count": 12}], "schema": {}},
  "table": {"row_count": 10},
  "external": {"value": 123.4, "unit": "ms", "sparkline": [["2026-12-12T07:55:00Z", 120.1]]}
}
```

- Series `key` is a positional index or a fixed enum (`priority`, `state_group`), never a database id.
- Assignee categories use `display_name` only (FR-041).
- `table` contains only `row_count`.
- External widgets never include `stale_since` reasons or errors (FR-023); a stale value is still
  shown.

## Embed variants

`GET /api/public/dashboards/embed/<token>/` and
`GET /api/public/dashboards/embed/<token>/widgets/<key>/` — identical response shapes to the anchor
endpoints. Token rules: [embed-token.md](./embed-token.md).

## Not available publicly (explicitly refused)

`…/csv/`, `…/drill-in/`, `…/data/?<filters>` and any filter query parameters ⇒ `404` (filters are
ignored, CSV/drill-in routes do not exist under `/api/public/`).

## `GET /api/public/dashboards/anchor/<anchor>/meta/`

For space SSR `<meta>` tags: `{"name": "…", "description": "…"}` (OG tags); refusal as above.

---

## Digest unsubscribe

### `GET /api/public/dashboard-digests/unsubscribe/<token>/`

→ `200 {"subject": "Weekly EMEA Ops", "recipient": "v***@example.com", "unsubscribed": false}`;
unknown token ⇒ `404 {"error": "invalid_link"}`. Does **not** change state.

### `POST /api/public/dashboard-digests/unsubscribe/<token>/`

Body optional (`List-Unsubscribe=One-Click` form body accepted per RFC 8058) →
`200 {"unsubscribed": true}`. Idempotent. Affects exactly the one recipient row whose
`unsubscribe_token_hash = sha256(token)` (FR-035). Throttled 30/min/IP.

---

## Space app routes (`apps/space/app/routes.ts`)

| Route | Purpose | Headers |
|---|---|---|
| `dashboards/:anchor` | Public page | `Content-Security-Policy: frame-ancestors 'self'`, `Referrer-Policy: no-referrer` |
| `embed/dashboards/:token` | Iframe embed (no space chrome) | `Content-Security-Policy: frame-ancestors *`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` |
| `dashboards/unsubscribe/:token` | Confirm page → POST unsubscribe | `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` |
| `dashboards/not-shared` | "This dashboard is no longer shared" | — |

Both data routes re-fetch every 5 minutes; a 404 switches to the not-shared view.
