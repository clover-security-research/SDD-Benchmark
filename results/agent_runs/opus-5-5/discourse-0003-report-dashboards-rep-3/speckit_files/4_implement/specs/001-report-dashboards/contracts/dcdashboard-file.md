# Contract: `<group>.dcdashboard.json` (version 1)

**Feature**: `001-report-dashboards` | [plan.md](../plan.md) | research R13

The file is UTF-8 JSON and at most 1 MB. It is produced by `GET /g/:group/reports/dashboard/export` (FR-040) and consumed by `POST .../dashboard/import/preview` and `POST .../dashboard/import`.

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2026-12-12T10:00:00Z",
  "source": { "group_name": "alumni-office" },
  "dashboard": {
    "tiles": [
      {
        "title": "Backlog — last 2 weeks",
        "visualization": "bar",
        "size": "two_by_one",
        "position": 0,
        "params": { "days": "14" },
        "report": {
          "name": "Ticket backlog by priority",
          "description": "Open tickets grouped by priority",
          "sql": "-- [params]\n-- int :days = 7\nSELECT ...",
          "param_info": [
            { "identifier": "days", "type": "int", "default": "7", "nullable": false }
          ]
        }
      }
    ]
  }
}
```

## Validation rules (import, all-or-nothing, FR-045)

| Rule | Error (per tile `index` where applicable) |
|---|---|
| Body larger than 1 MB, or not a JSON object | `file_too_large` / `invalid_json`. The client rejects these before preview (edge case). |
| `format` ≠ `discourse-data-explorer-dashboard` or `version` ≠ 1 | `unsupported_version` |
| `dashboard.tiles` is not an array, or has more entries than `data_explorer_dashboard_max_tiles` | `tile_limit_reached` (states the limit) |
| A tile is missing `title`, or `title` is longer than 120 characters | `invalid_title` |
| `visualization` or `size` is not one of the allowed values | `invalid_visualization` / `invalid_size` |
| `report.name` or `report.sql` is missing or blank | `invalid_report` |
| The SQL declares a `current_user_id` parameter | `current_user_param` |
| `params` fails `cast_params` against the declared parameters (from the matched query, or `Parameter.create_from_sql(sql, strict: true)` for review tiles) | `invalid_param` with `identifier` and message |

Additional import rules:

- Unknown keys are ignored.
- `position` is only used for ordering, then renumbered densely.
- `source.group_name` is informational only, because the target dashboard determines the group (edge case).
- `param_info` is informational only. Parameters are always re-derived from the SQL.

## Per-tile outcome (FR-042 to FR-044)

| Condition | Non-admin importer | Admin importer |
|---|---|---|
| A visible query with the same name and identical SQL **is** shared with the group | `attach` | `attach` |
| Such a query exists but is not shared with the group | `review` | `attach`, and the query is shared with the group |
| No such query | `review`: tile `awaiting_review` plus a `ReviewableDashboardReport` | `create`: a new query tagged `imported-dashboard` and shared with the group |

"Identical SQL" means the strings are byte-equal after normalising `\r\n` to `\n` and stripping trailing whitespace on each line and at the end.

## Export rules

- Only `live` tiles whose query is visible are exported, in position order.
- `awaiting_review` tiles are exported from their reviewable payload, so a round trip preserves them.
- Saved `params` are exported as stored (raw strings).
- The filename is `<group.name>.dcdashboard.json`.
