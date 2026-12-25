# Contract: Dashboard export file (`<group>.dcdashboard.json`)

**Feature**: `001-report-dashboards` | Related: [member-api.md](./member-api.md) (Export and import), [research.md](../research.md) R18

UTF-8 JSON, at most 1 MB.

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2026-12-25T10:00:00Z",
  "source": { "group_name": "alumni-office" },
  "tiles": [
    {
      "title": "Backlog — last 2 weeks",
      "visualization": "bar",
      "size": "2x1",
      "params": { "days": "14" },
      "report": {
        "name": "Ticket backlog by priority",
        "description": "Open tickets grouped by priority",
        "sql": "-- [params]\n-- int :days = 7\n\nSELECT ..."
      }
    }
  ]
}
```

## Fields

| Field | Required | Rules |
|-------|----------|-------|
| `format` | yes | Must equal `discourse-data-explorer-dashboard` |
| `version` | yes | Must equal `1`; any other value is refused |
| `exported_at` | no | Informational |
| `source.group_name` | no | Informational; the file can be imported into any group |
| `tiles` | yes | Array, 0 to `data_explorer_dashboard_max_tiles` entries; array order is dashboard order |
| `tiles[].title` | yes | 1–120 characters |
| `tiles[].visualization` | yes | `table`, `number`, `bar`, `line` |
| `tiles[].size` | yes | `1x1`, `2x1`, `2x2` |
| `tiles[].params` | yes | Object of string values keyed by parameter identifier; must validate against the parameters declared in `report.sql` |
| `tiles[].report.name` | yes | 1–255 characters |
| `tiles[].report.description` | no | ≤ 10 000 characters |
| `tiles[].report.sql` | yes | 1–100 000 characters |

Unknown top-level or tile keys are refused, so a later format version cannot be half-understood.

## What an export contains

- Only tiles the exporting person can see.
- No ids, no results, no tokens, no subscriptions, recipients, share links or embed state, no usernames.
- Tiles awaiting approval or whose report is unavailable are left out.

## Import semantics

1. The whole file is validated first; any failure refuses the import with the index and title of the failing tile, and nothing changes.
2. For each tile, a report on this site **matches** when its name is equal and its SQL is identical after trimming trailing whitespace, it is not hidden, and the importing person can open it.
3. Matching tile → attached to that report. The report and its sharing are not modified.
4. Non-matching tile, importer is an admin → the report is created by that admin through the existing report-creation service, shared with the dashboard's group.
5. Non-matching tile, importer is not an admin → the definition is stored as a pending request; the tile shows "Awaiting admin approval". **The SQL is not executed and no report is created** until an admin approves.
6. `report.sql` is read for parameter declarations only (text parsing). A report whose result depends on the person running it is refused as a tile.
7. On success the dashboard's existing tiles — with their stored results, share links, embeds and tile-level subscriptions — are replaced by the file's tiles. Dashboard-level subscriptions are kept.
