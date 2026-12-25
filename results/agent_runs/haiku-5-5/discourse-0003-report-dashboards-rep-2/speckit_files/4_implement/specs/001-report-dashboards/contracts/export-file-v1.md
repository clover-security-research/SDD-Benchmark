# Contract: Dashboard export file, version 1

**Feature**: `001-report-dashboards` | **Plan**: [../plan.md](../plan.md) | **Spec**: FR-042 to FR-048, FR-052

File name: `<group.name>.dcdashboard.json`. Encoding UTF-8. Media type `application/json`.

## Shape

```json
{
  "format": "discourse-dashboard",
  "format_version": 1,
  "exported_at": "2026-12-24T09:00:00Z",
  "group": { "name": "reporting-team" },
  "layout": [
    { "tile": "t1", "x": 0, "y": 0, "w": 2, "h": 1 },
    { "tile": "t2", "x": 2, "y": 0, "w": 1, "h": 1 }
  ],
  "tiles": [
    {
      "key": "t1",
      "title": "Escalations this week",
      "visualization": "bar",
      "size": "2x1",
      "params": { "start_date": "2026-12-01" },
      "report": {
        "name": "Escalations by week",
        "description": "Count of escalated topics per week",
        "sql": "SELECT ... -- read-only SQL",
        "params": [
          { "identifier": "start_date", "type": "date", "required": true, "list_options": null }
        ]
      }
    }
  ]
}
```

Field rules:

| Field | Rule |
|---|---|
| `format` | Must equal `discourse-dashboard`. |
| `format_version` | Must equal `1`. Any other value is rejected with a message naming the version (FR-042). |
| `group.name` | Informational. The import target is the group in the URL, not this value. |
| `layout[].tile` | Must reference a `tiles[].key` in the same file. Sizes follow FR-002. |
| `tiles[].key` | Unique within the file. Used for layout and error messages. |
| `tiles[].title` | 1 to 120 characters (FR-002). |
| `tiles[].visualization` | One of `table`, `number`, `bar`, `line`. |
| `tiles[].size` | One of `1x1`, `2x1`, `2x2`. |
| `tiles[].params` | Values for the report's declared parameters. Validated against `report.params` on import (FR-004, FR-047). |
| `report.name` | Used for matching (FR-045). |
| `report.sql` | Matching requires identical SQL, byte for byte after line-ending normalization (FR-045). |
| `report.params` | Declared parameters: `identifier`, `type`, `required`, `list_options`. Shape as produced by the existing Data Explorer parameter parser. |

Limits: at most `data_explorer_dashboard_max_tiles` tiles (default 24). Files larger than the existing Data Explorer SQL limit per query (100,000 characters) for any `sql` value are rejected.

## Import procedure

1. **Parse and validate** the whole file. Any schema or parameter failure rejects the file with a message naming the failing tile `key` and `title` (FR-047). Nothing is written.
2. **Preview** (`POST .../import/preview`): return the tile list and, per tile, whether it attaches to an existing report (name and identical SQL, FR-045) or creates a pending one (FR-046). The UI shows this list for confirmation (FR-044).
3. **Commit** (`POST .../import`, `confirm: true`), in one transaction:
   - Attach each tile to the matched existing report, or create the report:
     - `user_id`: importing manager
     - tag: `imported-dashboard`
     - `pending_approval: true`
     - no `data_explorer_query_groups` rows (not shared with any group)
   - Replace the dashboard's tiles and layout with the file's (FR-044).
   - Write one `GroupHistory` entry: dashboard imported (FR-052).
4. **After commit**, refresh tiles whose reports are available (matched and not pending) (FR-048). Tiles on pending reports show "waiting for admin approval" and are not run (FR-046).

## Export procedure

- Manager of the group, or an admin, may export (FR-043).
- Includes layout, every tile's title, visualization, size and saved params, and each tile's report name, description, SQL and declared parameters (FR-042).
- Does not include results, recipients, subscriptions, share links or embed settings.
- Export includes SQL. Managers can therefore read the SQL of reports shared with their group. This is an open item for the Data Explorer maintainer (spec assumption).
