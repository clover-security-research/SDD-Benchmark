# Contract: Dashboard export file (`<group>.dcdashboard.json`)

**Feature**: `001-report-dashboards` | **Requirements**: FR-036–FR-041 | **Research**: [R13](../research.md#r13-imports-and-admin-approval-of-missing-reports-fr-036fr-041-d6)

This document defines format version **1**. Export always writes version 1. Import accepts only version 1; any other version gets `422` with the message "Unsupported dashboard file version".

## Example

```json
{
  "format": "discourse-dashboard",
  "version": 1,
  "exported_at": "2026-12-12T10:00:00Z",
  "source_site": "https://staging.example.org",
  "group": { "name": "alumni-office" },
  "tiles": [
    {
      "title": "Donations this month",
      "visualization": "number",
      "size": "1x1",
      "position": 0,
      "params": { "months": "1" },
      "report": {
        "name": "Donations by month",
        "description": "Sum of donations per month",
        "sql": "-- [params]\n-- int :months = 1\nSELECT ...",
        "params": [
          { "identifier": "months", "type": "int", "default": "1", "nullable": false }
        ]
      }
    }
  ]
}
```

## Schema rules

These rules are validated with `JSONSchemer`, and `additionalProperties: false` applies at every level:

| Path | Type | Rule |
|---|---|---|
| `format` | string | Must be exactly `"discourse-dashboard"`. |
| `version` | integer | Must be exactly `1`. |
| `exported_at` | string | An ISO-8601 date-time. Informational only. |
| `source_site` | string | A URI, at most 255 characters. Informational only; shown in the confirmation step and the review payload. |
| `group.name` | string | At most 100 characters. Informational only. The import target is always the group whose page the import was started from. |
| `tiles` | array | Between 0 and `data_explorer_dashboards_max_tiles` items (FR-040). |
| `tiles[].title` | string | 1 to 120 characters. |
| `tiles[].visualization` | enum | `table`, `number`, `bar_chart` or `line_chart`. |
| `tiles[].size` | enum | `1x1`, `2x1` or `2x2`. |
| `tiles[].position` | integer | 0 or more. On import, tiles are re-numbered by `position` and then by array order. |
| `tiles[].params` | object | String keys and string values, at most 50 keys, each value at most 1000 characters. |
| `tiles[].report.name` | string | 1 to 255 characters. |
| `tiles[].report.description` | string | At most 10,000 characters (optional). |
| `tiles[].report.sql` | string | 1 to 100,000 characters. This matches the existing query limits in `plugin.rb`. |
| `tiles[].report.params` | array | Informational only. The server always re-derives parameters from `sql` with `Parameter.create_from_sql`. |

The file size must not exceed `data_explorer_dashboards_max_import_bytes` (default 512 KB). The file is parsed with `JSON.parse(..., max_nesting: 10)` and treated purely as data (FR-041).

## Import semantics

These rules apply in this order, inside one transaction (FR-040).

1. **Structural checks.** Any schema violation rejects the whole file. The error message names the tile index and title.
2. **Report resolution.** Each tile's report is resolved (FR-038, D6). The name must be equal, and the SQL must be equal after normalizing CRLF to LF and trimming leading and trailing whitespace.
   - Non-admin importer: the report is looked up only among `Query.for_group(target_group)`. A match is resolved as `attach`. With no match, the tile is `pending_approval`, and tiles with an identical name and SQL share one reviewable.
   - Admin importer: the report is looked up among all non-hidden queries. A match is `attach`, and the query is shared with the group if it is not already. With no match, the tile is `admin_create`: on confirm, the query is created through `CreateQuery` with tag `imported-dashboard` and `group_ids: [group.id]`.
3. **Parameter validation.** Each tile's `params` is validated against the parameters declared in the resolved query's SQL, or in the file's SQL for `pending_approval` and `admin_create` tiles. A report that declares internal params (`current_user_id`) fails with "This report can't be used on a dashboard".
4. **Replacement.** Existing tiles are destroyed, together with their results, share links and tile subscriptions. The new tiles are created with `refresh_user = importer` and positions re-numbered. Dashboard subscriptions are kept.
5. **Follow-up.** One `data_explorer_dashboard_imported` group history entry is written, refreshes are enqueued for `active` tiles, and reviewables are created for pending ones.

## Export semantics

- The file contains every tile with a resolvable report (`active`, `needs_resave` or `params_invalid`) in dashboard order. Tiles that are `pending_approval` or `rejected` are exported from their reviewable payload, so the file round-trips.
- Share links, embed keys, subscriptions, recipients and results are **never** exported.
- The filename is `"#{group.name}.dcdashboard.json"`.
