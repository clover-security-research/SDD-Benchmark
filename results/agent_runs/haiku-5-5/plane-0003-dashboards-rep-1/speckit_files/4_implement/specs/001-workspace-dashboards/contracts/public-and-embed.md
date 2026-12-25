# Contract: Public page and embed (anonymous)

**Feature**: `001-workspace-dashboards` | **Served by**: `apps/space` (pages) and `apps/api/plane/space` (read endpoints)
**Auth**: none. Access is granted only by a valid, enabled slug or embed token.

## Public page

### `GET /api/public/dashboards/{slug}/`
Anonymous read endpoint used by the public page.
- Response 200:
  ```json
  {
    "name": "EMEA Ops",
    "description": "...",
    "icon": "📊",
    "as_of": "2026-12-24T09:00:00Z",
    "widgets": [
      { "id": "...", "type": "number", "title": "Open items", "total": 412 },
      { "id": "...", "type": "bar", "title": "By state", "labels": ["Todo","Done"], "values": [120, 292] },
      { "id": "...", "type": "table", "title": "Overdue", "row_count": 37 },
      { "id": "...", "type": "external_metric", "title": "Uptime", "value": 99.92, "unit": "%", "status": "ok" }
    ]
  }
  ```
- Response 404 with body `{ "error": "not_available" }` when the slug is unknown, rotated, or public access is off (FR-039, FR-040). The page renders the "not available" state (US5 scenario 6).

**Allow-list rules (FR-037, FR-038)**
- Only these fields may appear: widget `id`, `type`, `title`, `labels`, `values`, `total`, `row_count`, `value`, `unit`, `status`, `as_of`, and dashboard `name`, `description`, `icon`.
- Never present: work-item titles, work-item comments, work-item rows, assignee or any person name, email, avatar, or other contact details, the external metric header name or value, last error body excerpt.
- Table widgets return `row_count` and no rows.
- External metric `last_error` is reduced to `{ "status": "warning" }` for public visitors. The tooltip text may say "last update failed" but not the response excerpt.
- Group-by labels for state, state group, priority, label, cycle, module and dates are allowed, since they are not people's details. For **assignee** grouping, public and embed responses replace names with generic labels ("Assignee 1", "Assignee 2", …) in a stable order, so that no person's name is returned (FR-038).

**Read path (FR-042)**: Reads `DashboardSnapshot` rows for the dashboard's current widget versions. A miss computes once under a lock, stores the snapshot, and returns it. There is no per-view computation after the snapshot exists.

**Headers**: `Cache-Control: public, max-age=60`. `X-Robots-Tag: noindex`.

**No drill-in and no export**: The page has no endpoints for export or drill-in, and no links into the app (FR-016, FR-037).

## Embed

### `GET /api/public/dashboards/embed/{token}/`
Anonymous read endpoint used by the iframe page. Same response and allow-list as the public page.
- The token is a `django.core.signing` value (salt `dashboards.embed`) carrying `{dashboard_id, link_version}`.
- Response 200 only when all hold:
  1. the signature verifies;
  2. the token age is ≤ 365 days (FR-041; US5 scenario 7);
  3. `DashboardPublicLink.is_enabled` is true;
  4. the token's `link_version` equals the current `link_version` (FR-039, FR-040).
- Otherwise 404 `{ "error": "not_available" }`. The response reveals nothing about which check failed.

**Embed page**: `GET /embed/dashboards/{token}` in `apps/space` renders the same read-only content inside an iframe. It sends `Content-Security-Policy: frame-ancestors *` (the page is meant for wikis) and no other framing headers relaxed.

**Latency target**: p95 < 300 ms (SC-005), served from snapshot.

## Public behavior summary

| Action | Public page | Embed |
|---|---|---|
| View charts and totals | yes | yes |
| View table row count | yes | yes |
| View table rows | no | no |
| Drill-in to work items | no | no |
| CSV export of work items | no | no (FR-037) |
| Chart PNG download | no | no (FR-037: no export controls on the public surface) |
| Edit, filter | no | no |
| Work-item titles, comments, people's contact details | never | never |

## Security notes

- Slug and token entropy: slug 128-bit (`token_urlsafe(16)`); token signed with the Django secret key.
- Responses for "unknown" and "disabled" are identical (404 `not_available`) to avoid leaking state.
- Rate limit anonymous reads per IP (use existing throttling; value to set during implementation).
- Clickjacking is intentionally relaxed only for the embed route, and only for `frame-ancestors`.
