# Contract: Public Dashboards API (anonymous)

This API is served under `/api/public/` (`apps/api/plane/space/urls/dashboard.py`, views in `apps/api/plane/space/views/dashboard.py`).

**Common rules**

- `permission_classes = [AllowAny]`, with no session authentication.
- Throttle: `DashboardPublicRateThrottle`, per client IP, default 120 requests per minute (FR-050). It returns `429` with no body detail.
- Every endpoint checks `get_public_status(dashboard_id)` before computing anything (research R-08). That status combines public on, not deleted, owner active, workspace flag on, workspace allows public, instance allows public, and a matching generation.
- **Uniform failure**: an unknown, disabled, rotated, tampered, expired or stale-generation link, or a non-live status, always returns `404 {"error": "not_available"}`, with the same headers and comparable timing (FR-050).
- Responses are built *only* by `public_projection.project_public` (R-09). The required negative assertions are listed at the end of this file.
- `Cache-Control: no-store`, so that browsers and intermediaries do not keep data after revocation.
- No public endpoint returns CSV, work-item rows or drill-in data (FR-047).

## Endpoints

| Method & path | Purpose | Response |
|---|---|---|
| `GET dashboards/anchor/{anchor}/` | Public page | `200 PublicDashboard` |
| `GET dashboards/embed/{token}/` | Embed | `200 PublicDashboard`. The token is validated as described in [tokens.md](./tokens.md) |
| `GET dashboards/anchor/{anchor}/meta/` | OG tags for the space server loader | `200 {name}`, or the uniform 404 |
| `POST dashboards/unsubscribe/` | Digest unsubscribe (form or RFC 8058 one-click) | Body `token=<token>` (form-encoded) or `{"token": "…"}`. Returns `200 {"status": "unsubscribed", "dashboard_name": "…"}` and is idempotent. An invalid token returns `200 {"status": "unsubscribed"}` without a name, so the endpoint cannot be used to test which tokens are valid. Throttled by the existing `AnonRateThrottle` |

The public page and the embed also refresh by polling the same `GET` every 5 minutes. Results come from the `owner` surface cache (R-07).

## PublicDashboard

```json
{
  "name": "EMEA Ops",
  "logo_props": {"in_use": "emoji", "emoji": {"value": "📊"}},
  "widgets": [
    {
      "id": "a1b2c3d4e5f6",
      "type": "bar",
      "title": "Work items by state",
      "position": {"x": 0, "y": 0, "w": 6, "h": 4},
      "display": {"variant": "stacked", "palette": "modern", "show_legend": true, "sort": "value_desc"},
      "data": {
        "state": "ok",
        "series": [{"label": "In Progress", "value": 12, "segments": [{"label": "High", "value": 5}]}]
      }
    },
    { "id": "…", "type": "table",    "title": "Oldest open", "position": {…}, "display": {}, "data": {"state": "ok", "row_count": 37} },
    { "id": "…", "type": "number",   "title": "Overdue",     "position": {…}, "display": {}, "data": {"state": "ok", "value": 9} },
    { "id": "…", "type": "external", "title": "Incidents",   "position": {…}, "display": {"show_sparkline": true},
      "data": {"state": "stale", "value": 3, "unit": "", "sparkline": [["iso", 3]], "stale_since": "iso"} }
  ],
  "generated_at": "iso"
}
```

**Field rules**

- `widgets[].id` is an opaque alias computed as `sha256(generation:widget_id)[:12]`. It changes on rotate. It is not the database ID.
- `series[].label` is a display label only. There is no `key` or ID.
  - When the group or segment is assignee, the labels are `"Assignee 1"…"Assignee n"`, and the null bucket is `"Unassigned"` (FR-046).
  - State, state group, priority, label, cycle and module names are allowed as display labels.
- `data.state` takes one of `ok`, `no_data`, `stale`, `disabled`, `credentials_needed` or `projects_unavailable`.
  - A partial-visibility note is never shown on public surfaces, because results always use the owner's scope.
  - `stale` carries `stale_since`, rendered as "Couldn't refresh, showing value from <time>" (FR-032).

## Negative assertions (contract tests)

These are checked by a recursive key and value scan of the response in `apps/api/plane/tests/contract/app/test_dashboard_public_contract.py`.

The response MUST NOT contain:

1. The keys `project`, `project_id`, `project_ids`, `projects`, `filters`, `saved_filters`, `config`, `url`, `header_name`, `header_value`, `has_header_value`, `excerpt`, `error`, `owner`, `email`, `avatar`, `avatar_url`, `display_name`, `member`, `members`, `rows`, `assignee_ids`, `label_ids`.
2. Any UUID of a work item, project, user, state, label, cycle, module or widget belonging to the workspace.
3. Any work-item `name`, comment text, user display name or email present in the fixture data.
4. The external widget's URL host or path, or its header value.

## Frame and response headers

| Surface | Served by | Frame policy |
|---|---|---|
| `GET {SPACE}/dashboards/embed/{token}` | `apps/space` route `dashboards/embed/:token` | `Content-Security-Policy: frame-ancestors *`, no `X-Frame-Options` (FR-051) |
| `GET {SPACE}/dashboards/{anchor}` | `apps/space` route `dashboards/:anchor` | `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'` |
| `GET {SPACE}/dashboards/unsubscribe/{token}` | `apps/space` route | `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` |
| `/api/public/dashboards/*` | Django | default `X-Frame-Options: DENY` (XHR only) |
