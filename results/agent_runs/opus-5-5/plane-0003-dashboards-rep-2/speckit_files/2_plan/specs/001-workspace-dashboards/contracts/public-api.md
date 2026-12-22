# Contract: Public API (`/api/public/…`) and Space Routes

These endpoints are unauthenticated, served by `plane.space` (`apps/api/plane/space/urls/dashboard.py`, `apps/api/plane/space/views/dashboard.py`) and rendered by `apps/space`. Client: `packages/services/src/workspace-dashboard/sites-workspace-dashboard.service.ts`.

## Shared rules

- **Read-only.** The only public endpoint that writes anything is the unsubscribe `POST`, and it changes only that one recipient's state.
- **Payload allow-list (FR-037, SC-007).** Responses are produced only by `PublicDashboardSerializer` / `PublicWidgetResultSerializer`. They **never** contain:
  - work-item ids, sequence ids, titles or descriptions
  - comments
  - email addresses
  - user ids
  - project/state/label/cycle/module ids or project identifiers
  - external-source `url`, `header_name`, `header_value`, `json_path`, error excerpts or HTTP status
  - drill-in `segment` tokens

  Assignee groups carry `display_name` only. Group keys are per-response indexes (`"g0"`, `"g1"`, …).
- **Owner view.** Data is computed with the owner's current visibility and the saved filters. While the owner is inactive, the endpoints answer `unavailable`.
- **Availability check** (per request; cached ≤ 60 s and deleted on every change). The share is available only when all of these hold:
  - the share row is live
  - the anchor/`gen` matches
  - the dashboard is not deleted
  - the workspace flag is on
  - the workspace `allow_public_dashboards` is on
  - the instance `ENABLE_PUBLIC_DASHBOARDS` is on
  - the owner is active
- **Neutral failure.** Any failed check returns `404 {"error": "unavailable"}` with no other detail. Expired embed tokens return `410 {"error": "expired"}`. Neither response reveals the dashboard's name or existence (FR-039).
- **Headers.**
  - `Cache-Control: public, max-age=30`. This is below the 60 s revocation budget, and anchor rotation changes the URL anyway.
  - `X-Robots-Tag: noindex`.
  - Anonymous throttle (`AnonRateThrottle`) applies.

---

## Endpoints

### `GET /api/public/anchor/<anchor>/dashboard/`

Used by the public page.

**200**

```json
{
  "name": "EMEA Ops",
  "description": "…",
  "logo_props": {},
  "theme": "light",
  "widgets": [
    {"key": "w0", "widget_type": "bar", "title": "By state", "x": 0, "y": 0, "w": 6, "h": 4,
     "display": {"donut": false, "stacked": false, "show_legend": true, "show_values": false}}
  ]
}
```

- `key` is an opaque per-response widget index derived from the widget UUID with an HMAC. It is stable for the anchor, so data calls can refer to it, but the widget UUID itself is never exposed.
- `description` is the dashboard's own description. It is owner/editor-authored text, not work-item data.

### `GET /api/public/anchor/<anchor>/dashboard/data/`

**200**

```json
{
  "widgets": {
    "w0": {"empty": false, "reason": null,
           "series": [{"key": "g0", "label": "In Progress", "value": 12}],
           "schema": {}},
    "w1": {"number": {"value": 42}},
    "w2": {"table": {"row_count": 37}},
    "w3": {"external": {"value": 12.5, "unit": "ms", "history": [["2026-12-12T08:00:00Z", 11.9]],
                        "fetched_at": "…", "stale": true}}
  }
}
```

- Table widgets carry `row_count` only.
- External widgets carry `value`, `unit`, `history`, `fetched_at` and `stale` only. When `stale` is true, the UI shows "Data may be out of date".
- External widgets disabled at the instance level carry `{"external": {"disabled": true}}`.

### `GET /api/public/dashboard-embeds/<token>/`

### `GET /api/public/dashboard-embeds/<token>/data/`

These have the same response shapes as the anchor endpoints above, plus `"theme"` from the token's `th` claim.

Token validation order:

1. Signature and `v`.
2. `exp`: if expired, return `410 expired`.
3. Availability check, including `gen` = `sha256(current anchor)[:16]`.
4. `wid` matches the dashboard's workspace.

Any other failure returns `404 unavailable`.

### Refused (no public route exists)

The following have **no** public route:

- CSV export
- table rows
- drill-in / segment lists
- test connection
- digest operations
- the authenticated data endpoints

A request with no session to the authenticated equivalents returns `401`. Public tokens and anchors are never accepted as credentials there (acceptance US4-3).

### Unsubscribe

| Method & path | Response |
|---|---|
| `GET /api/public/dashboard-digests/unsubscribe/<token>/` | `200 {"state": "active"\|"unsubscribed"\|"inactive", "subject": "Weekly EMEA"?, "recipient": "v•@c•••.com"?}`. When `state = inactive` (digest or dashboard deleted, unknown token), no other fields are returned |
| `POST /api/public/dashboard-digests/unsubscribe/<token>/` | `200 {"state": "unsubscribed"}`. Idempotent. Accepts form-encoded `List-Unsubscribe=One-Click` (RFC 8058). Unknown or inactive tokens return `200 {"state":"inactive"}` |

The token is looked up by `sha256(token)`. Only that recipient row is changed (FR-031).

---

## Space app routes (`apps/space/app/routes.ts`)

| Route | Purpose | Notes |
|---|---|---|
| `dashboards/:anchor` | Public page | Read-only grid (CSS grid, 12 cols). There are no filter, drill-in, table, CSV or PNG controls. Data is re-polled every 5 min |
| `embed/dashboards/:token` | Wiki embed | Chrome-less, fills the iframe, light/dark from the token. Shows the neutral "This dashboard is unavailable" or "This embed has expired" view |
| `dashboards/unsubscribe/:token` | Unsubscribe page | Shows status and a **Unsubscribe** button (POST). It never acts on GET |

**Framing**: neither `apps/space/nginx/nginx.conf` nor `apps/proxy/Caddyfile.ce` sets `X-Frame-Options`, so the embed route can be framed by Confluence, Notion and Google Sites. Self-hosters with stricter proxy headers must allow `frame-ancestors` for `/embed/dashboards/*`; this is noted in the admin docs.
