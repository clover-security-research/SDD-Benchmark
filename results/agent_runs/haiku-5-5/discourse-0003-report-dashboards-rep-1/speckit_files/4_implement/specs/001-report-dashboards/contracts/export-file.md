# Export File Contract: Dashboard Export

**Feature**: [../spec.md](../spec.md) | **Endpoints**: [http-api.md](./http-api.md) (export and import)

A dashboard export is one JSON document. Its format is versioned so a site can refuse a file it does not understand (FR-044).

## Document

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2026-12-24T10:00:00Z",
  "source": { "site_title": "Acme Forum", "group_name": "marketing" },
  "tiles": [
    {
      "position": 0,
      "title": "Signups this month",
      "visualization": "number",
      "size": "1x1",
      "params": { "start": "2026-01-01" },
      "report": {
        "name": "Signups by month",
        "description": "Count of new users per month",
        "sql": "SELECT COUNT(*) FROM users WHERE created_at >= [start]",
        "parameters": [
          { "identifier": "start", "type": "date", "nullable": false, "default": null }
        ]
      }
    }
  ]
}
```

## Field rules

| Field | Required | Rule |
|---|---|---|
| `format` | yes | Must equal `discourse-data-explorer-dashboard` |
| `version` | yes | Integer. This document describes version `1`. Any other value is refused with `unsupported_version` (FR-044) |
| `exported_at` | yes | ISO 8601 UTC. Informational |
| `source.group_name` | yes | The exporting group. Informational; the import target is the group in the URL, not this value (FR-040) |
| `tiles` | yes | Array of 0 to 24 entries (the site's `data_explorer_dashboard_max_tiles` applies on import) |
| `tiles[].position` | yes | Integer, unique within the file. Import sets the layout from it |
| `tiles[].title` | yes | 1 to 120 characters |
| `tiles[].visualization` | yes | `table`, `number`, `bar` or `line` |
| `tiles[].size` | yes | `1x1`, `2x1` or `2x2` |
| `tiles[].params` | yes | Saved parameter values keyed by identifier. Checked against `report.parameters` on import (FR-006) |
| `tiles[].report.name` | yes | Matched on import together with `sql` (FR-042) |
| `tiles[].report.sql` | yes | Matched exactly; not normalised, so any difference means "not identical" |
| `tiles[].report.parameters` | yes | Declared parameters as the report defines them (`identifier`, `type`, `nullable`, `default`) |

**Not exported**: share links, embeds, subscriptions, recipients, creator ids, tile results and view counts. These are site-specific or sensitive (research §11, §12).

## Import rules

1. Reject the document if `format` or `version` is not recognised (422, `unsupported_version`). Nothing changes (FR-044, edge case).
2. Validate every tile before writing anything:
   - Parameters pass the same checks as a saved tile (type, required, list element types). A failing tile stops the whole import and is named in the response (FR-043).
   - Position values are unique.
   - Tile count is within `data_explorer_dashboard_max_tiles`.
3. For each tile's report, on the importing site:
   - **Exact match** on `name` and `sql` → the tile attaches to that report. No duplicate is created (US6 scenario 3).
   - **No match** → the report is needed. Creating it is **admin-only** until the blocking decision in [research.md §17](../research.md) is made. A non-admin manager gets a 422 listing the missing reports.
   - When an admin creates a report: owner is the importing admin, tagged `dashboard-import`, shared with the target group (FR-042).
4. Replace the dashboard in one transaction (FR-043): remove existing tiles (revoking their share links and deleting their subscriptions), create the new tiles in `position` order, set `creator_user_id` to the importing manager, and queue their first refresh.
5. Record the import in the staff action log (research §8).

## Compatibility

- Version `1` is the first version. A later, incompatible change increments `version`. Older sites refuse newer files rather than guessing.
- A version bump is needed for any change to field meaning or to required fields. Adding an optional field needs no bump, and an importer ignores unknown fields.

## Example refusal

```json
{ "errors": ["This export file has version 2, which this site does not support."], "error": "unsupported_version" }
```
