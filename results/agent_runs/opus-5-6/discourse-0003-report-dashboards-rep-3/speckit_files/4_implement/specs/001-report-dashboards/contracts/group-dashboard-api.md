# Contract: Signed-in JSON endpoints

All require the plugin and `data_explorer_dashboards_enabled`; otherwise 404. State changes use Discourse's normal CSRF protection. Every record is looked up **through** the group in the URL (`dashboard.tiles.find`), so an id from another group gives 404. Non-members get 404. Members without the manager role get 403 on manager actions.

Roles: **M** member or admin, **R** report manager or admin, **O** group owner or admin, **A** admin only.

## Dashboard and tiles

Base: `/g/:group_name/reports/dashboard`

| Method and path | Role | Purpose | Success |
|---|---|---|---|
| `GET /` | M | Dashboard with all tiles and results | 200 |
| `GET /available-reports` | R | Reports for the picker, in two lists | 200 |
| `POST /tiles` | R | Add | 201, tile |
| `PUT /tiles/:id` | R* | Edit title, visualization, size, values | 200, tile |
| `DELETE /tiles/:id` | R | Remove, ending links, embed, subscriptions | 204 |
| `PUT /layout` | R | Reorder | 200, new version |
| `POST /tiles/:id/refresh` | R* | Refresh now | 202 |
| `GET /tiles/:id/results.csv` | M* | All stored rows | 200 |
| `POST /tiles/:id/share-request` | R* | Ask admins to share the report | 201 |

`*` also requires that the person can open the tile's report.

`GET /`:

```json
{
  "dashboard": {
    "layout_version": 7,
    "can_manage": true,
    "can_manage_managers": false,
    "max_tiles": 24,
    "tiles": [
      {
        "id": 12, "position": 0, "size": "2x1", "state": "ready",
        "title": "Backlog — last 2 weeks", "visualization": "bar", "query_id": 40,
        "result": {
          "columns": ["priority", "tickets"], "colrender": {}, "relations": {},
          "rows": [["high", 12]], "row_count": 1, "refreshed_at": "2026-12-25T08:00:00Z"
        },
        "refresh_failed": false,
        "params": {"days": "14"}, "shared_with_group": true, "refresh_error": null
      },
      {"id": 13, "position": 1, "size": "1x1", "state": "unavailable"}
    ]
  }
}
```

- An `unavailable` tile has exactly those four keys, for members and managers alike.
- `params`, `shared_with_group` and `refresh_error` are sent only to managers.
- `result` also has `display`, the visualization actually shown, `fallback`, true when a table replaces one that does not fit, and `number` for Number tiles.
- Managers also get `share_requested` and `dependents`, the number of links, embeds and subscriptions that stop with the tile.
- `relations` contains only what this viewer may see. There is no `hidden_relations`.
- Table rows are limited to 100 in this response. Charts receive up to 1,000 rows and 10 series.
- The request never runs a report.

`POST /tiles` body: `query_id`, `title`, `visualization`, `size`, `params`. `PUT /tiles/:id` rejects `query_id` with 422.

`PUT /layout` body: `layout_version`, `tile_ids` (every tile, once). A stale version gives 409.

| Status | When |
|---|---|
| 422 | Invalid values (message names the parameter), viewer-dependent report, dashboard full (message states the limit) |
| 409 | Stale `layout_version` |
| 429 | Refresh now within a minute; includes `wait_seconds` |

## Report managers

| Method and path | Role | Purpose |
|---|---|---|
| `GET /managers` | R | List with who granted each |
| `PUT /managers/:username` | O | Mark a current member. 200 |
| `DELETE /managers/:username` | O | Unmark. 204 |

## Sharing panel

| Method and path | Role | Purpose |
|---|---|---|
| `GET /tiles/:id/sharing` | R | Links (creator, created, expiry, views), embed status, whether any host is listed |
| `POST /tiles/:id/share-links` | R* | `expires_in`: `7`, `30`, `90` (default), `never`. 201 with the `url`, **returned only here** |
| `DELETE /tiles/:id/share-links/:link_id` | R | Revoke. 204 |
| `PUT /tiles/:id/embed` | R* | `enabled: true` returns the snippet |
| `DELETE /tiles/:id/embed` | R | Turn off. 204 |
| `POST /tiles/:id/embed/reset` | R* | New code, new snippet |

Creating links and embeds requires the report to be shared with this group (422 otherwise). The snippet is included in `GET /sharing` only for a person who can open the report.

## Subscriptions

| Method and path | Role | Purpose |
|---|---|---|
| `GET /subscriptions` | M | Own; for managers also the team's, with every recipient and who added them |
| `POST /subscriptions` | M / R | `kind: personal` for members, `kind: team` for managers |
| `PUT /subscriptions/:id` | creator, or R* for team | Schedule, format, skip empty |
| `DELETE /subscriptions/:id` | creator, or R for team | End. 204 |
| `POST /subscriptions/:id/recipients` | R* | `usernames[]`, `emails[]` |
| `DELETE /subscriptions/:id/recipients/:recipient_id` | R | Remove, with colleagues. 204 |
| `POST /subscriptions/:id/confirm-outside` | R* | Resume paused outside recipients |

- Schedule fields: `frequency`, `weekday`, `month_day`, `delivery_time` (`HH:MM`), `timezone`, `delivery_format`, `skip_empty`. It is not called `format`, because that is the type of the response in Rails.
- A member's personal subscription is visible and editable only to them. Managers cannot see it.
- Adding an address gives the same response whether or not it belongs to an account.
- Over the limit: 422 stating the limit. A username outside the group: 422.
- A format with CSV for account holders when `csv` is not allowed: 422 with the reason.

## Export and import

| Method and path | Role | Purpose |
|---|---|---|
| `GET /export` | R | File download. Header `X-Omitted-Tiles` gives the number left out; the page tells the user |
| `POST /import/preview` | R | `file`. Changes nothing. Returns `added`, `replaced`, `stopping`, `digest`; admins also get each new report's SQL |
| `POST /import` | R | `file`, `digest`. 200, or 409 if the file or dashboard changed |

Replaced tiles the person cannot open are listed by position only. File format: [dashboard-file.md](dashboard-file.md).

## Admin

Base: `/admin/plugins/discourse-data-explorer`

| Method and path | Role | Purpose |
|---|---|---|
| `GET /report-requests` | A | Pending first; full SQL, parameters, requester, group, identical existing report if any |
| `PUT /report-requests/:id/approve` | A | `definition_digest`, optional `use_query_id`. 409 if it does not match or was already decided |
| `PUT /report-requests/:id/decline` | A | |
| `GET /queries/:id/sharing-summary` | A | Counts of active share links, embeds, outside recipients |
| `PUT /queries/:id/definition-exportable` | A | `exportable` |

`use_query_id` must be a visible query; for imports with SQL it must be identical to the request.
