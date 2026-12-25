# Contract: Public Pages, Embeds and Unsubscribe

Implemented in `apps/api/plane/space/`. These views set `authentication_classes = []`, so a Plane login has no effect, and browsers call them without cookies.

## Endpoints under `/api/public/`

| Method and path | Purpose |
|---|---|
| GET `dashboards/<anchor>/` | Public page contents |
| GET `dashboards/<anchor>/status/` | 204 while available |
| GET `dashboard-embeds/<token>/` | Embed contents |
| GET `dashboard-embeds/<token>/status/` | 204 while available |
| GET `dashboard-digests/unsubscribe/<token>/` | `{dashboard_name, is_opted_out}`. Changes nothing |
| POST `dashboard-digests/unsubscribe/<token>/` | `{action: "unsubscribe" \| "resubscribe"}` |

- Any reason for being unavailable gives the same 404 `{"error": "This dashboard is unavailable."}`.
- Query parameters are ignored. There are no filter, drill-in, item or export routes.
- Every response has `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow` and `Referrer-Policy: no-referrer`.
- Limits: 300 requests/minute per IP and link; 30/minute per IP for unknown links. Status checks count.

## Contents response

Built from a fixed list of fields, never by removing fields from the app response.

```json
{
  "name": "EMEA Ops",
  "description": "…",
  "logo_props": {},
  "widgets": [
    {
      "key": "w1",
      "type": "bar",
      "title": "High priority by state",
      "display": {},
      "layout": { "x": 0, "y": 0, "w": 6, "h": 4 },
      "status": "ok",
      "computed_at": "2026-12-25T08:00:00Z",
      "total": 42,
      "data": [{ "key": "g1", "name": "In progress", "value": 12, "color": "#f59e0b" }]
    }
  ]
}
```

| Type | Contents |
|---|---|
| number, bar, line, pie | `total`, `data` |
| table | `total` only |
| external_metric | `value`, `unit`, `history` if the sparkline is on, `is_stale`, `stale_since` |

- `key` values are positions, not database IDs.
- Assignee groups use display names. A name that contains an email address becomes "Member 1", "Member 2" and so on.
- **Never present**: work-item titles or identifiers, table rows, comments, email addresses, user or project IDs, project lists, filters, measure settings, external address, header, JSON path, error code, status or excerpt, owner name, whether projects were left out.

## Pages in `apps/space`

| Route (under `/spaces/`) | Framing | Behaviour |
|---|---|---|
| `dashboards/public/:anchor` | Refused | Read-only grid. Widget menu: View as table, Download PNG |
| `dashboards/embed/:token` | Allowed on any site | Same grid without header or navigation |
| `dashboards/unsubscribe/:token` | Refused | Shows the choice; a button confirms |

- Contents are loaded by the browser, not placed in the server-rendered HTML.
- Status is checked every 45 seconds and when the tab becomes visible. On 404 the data is removed and "unavailable" is shown. Contents reload every 5 minutes.
- These routes do not request the current user.

**Embed code**: `<iframe src="…/spaces/dashboards/embed/<token>" width="100%" height="600" style="border:0" loading="lazy" referrerpolicy="no-referrer" title="…"></iframe>`, with the title HTML-escaped.
