# Contract: Dashboard file (`<group>.dcdashboard.json`), format version 1

**Feature**: [../spec.md](../spec.md) (FR-052–FR-058) | **Research**: [../research.md](../research.md) (R15)

A UTF-8 JSON document. The file is treated as untrusted on import, whoever uploads it.

## Shape

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2026-12-25T10:00:00Z",
  "tiles": [
    {
      "title": "Backlog — last 2 weeks",
      "visualization": "bar",
      "size": "2x1",
      "params": { "days": "14" },
      "report": {
        "name": "Ticket backlog by priority",
        "description": "Open tickets grouped by priority",
        "sql": "-- [params]\n-- int :days = 14\nSELECT …",
        "params": [{ "identifier": "days", "type": "int", "default": "14", "nullable": false }]
      }
    }
  ]
}
```

The order of `tiles` is the dashboard layout (reading order).

## Fields

| Field | Required | Rule |
|---|---|---|
| `format` | yes | exactly `discourse-data-explorer-dashboard` |
| `version` | yes | exactly `1` |
| `exported_at` | no | ISO 8601; informational |
| `tiles` | yes | array, 0 to `data_explorer_dashboard_max_tiles` entries |
| `tiles[].title` | yes | string, 1–120 characters, plain text |
| `tiles[].visualization` | yes | `table` \| `number` \| `bar` \| `line` |
| `tiles[].size` | yes | `1x1` \| `2x1` \| `2x2` |
| `tiles[].params` | yes | object of string → string or null |
| `tiles[].report.name` | yes | string, 1–255 characters |
| `tiles[].report.description` | no | string, ≤ 10 000 characters |
| `tiles[].report.sql` | yes | string, 1–100 000 characters |
| `tiles[].report.params` | no | informational; on import the declarations are always re-derived from `sql` |

Any key not listed here, at any level, makes the file invalid. In particular a file cannot carry share links, embed codes, subscriptions, recipients, manager lists, results, group names, user names or ids.

## Export

- Contains the tiles the exporter is allowed to see, in dashboard order. Tiles that are restricted for the exporter, `waiting_for_report` or `declined` are left out.
- Never contains share links, embed state or codes, subscriptions, recipients, stored results, creator or editor identities, or the group's identity (the group name appears only in the download's file name).

## Import

Whole-file checks, then per tile, in file order. The first failure stops the import; nothing is changed (all-or-nothing).

1. Size ≤ 1 MB; valid JSON; `format` and `version` as above; no unknown keys; tile count within the limit.
2. Per tile: title, visualization and size valid; report name and SQL within limits; the SQL's parameter declarations parse; no per-viewer (`current_user_id`) parameter; `params` validate against those declarations.
3. Per tile, resolve the report:

| Importer | Match found | Outcome |
|---|---|---|
| Report manager | a visible report **shared with this dashboard's group** with the same name and identical SQL | Tile attached to that report; refreshed |
| Report manager | none | Tile stored as "waiting for report"; a report proposal is recorded for admins. **No report is created, changed or shared, and the file's SQL is not executed** |
| Admin | a visible report on the site with the same name and identical SQL | Tile attached; the report is shared with the group if it was not |
| Admin | none | Report created from the file (owner: the admin; label `imported-dashboard`; shared with the group); tile attached and refreshed |

"Identical SQL" compares the text after normalising line endings and removing trailing whitespace on each line and at the end; nothing else is normalised.

4. On confirmation, in one transaction: existing tiles are removed (ending their share links, embeds, tile subscriptions and stored results), dashboard subscriptions are removed, and the new tiles are created in file order.

Text from the file (titles, names, descriptions) is stored and displayed as plain text everywhere, including the admin proposals page, the group activity log and notifications.

## Compatibility

A reader of version 1 rejects any other `version`. Future versions must bump the number; there is no partial or best-effort import.
