# Contract: Dashboard File (`<group>.dcdashboard.json`)

**Feature**: [spec.md](../spec.md) | **Research**: [R13, C1, C8](../research.md) | **Version**: 1

A dashboard file carries a group's layout, its tiles and the definition of each tile's report. It is the only format for moving dashboards between sites (US6, SC-007). It is portable between sites running the same feature version (spec Assumption: report definitions in export).

## Envelope

```json
{
  "format": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2026-12-24T10:00:00Z",
  "source": { "group_name": "escalations", "site_host": "forum.example.org" },
  "dashboard": {
    "layout": [
      { "position": 0, "tile": "tile-1" },
      { "position": 1, "tile": "tile-2" }
    ],
    "tiles": [
      {
        "key": "tile-1",
        "title": "Weekly signups",
        "visualization": "bar",
        "size": "2x1",
        "saved_params": { "start_date": "2026-12-01" },
        "report": {
          "name": "Signups by week",
          "description": "Count of new accounts per ISO week.",
          "sql": "SELECT date_trunc('week', created_at) AS week, COUNT(*) FROM users WHERE created_at >= :start_date GROUP BY 1",
          "parameters": [
            { "identifier": "start_date", "type": "date", "required": true, "default": null, "list": null }
          ]
        }
      }
    ]
  }
}
```

## Field rules

| Field | Rule |
|---|---|
| `format` | Must equal `discourse-data-explorer-dashboard`. Otherwise the file is refused with `import_invalid_file` (US6 AC7). |
| `version` | Must equal `1`. Unknown versions are refused. |
| `exported_at`, `source` | Informational. Not used to decide anything. |
| `dashboard.tiles` | At most the site's `data_explorer_dashboard_max_tiles` entries. Each `key` is unique within the file. |
| `dashboard.layout` | Exactly one entry per tile key. `position` values are unique. |
| `title` | Required. At most 120 characters. |
| `visualization` | `table`, `number`, `bar` or `line`. |
| `size` | `1x1`, `2x1` or `2x2`. |
| `saved_params` | Object of parameter identifier to value. Checked against the report's declared parameters with the same rules as a normal tile save (FR-004, FR-016). |
| `report.name` | Required. Used for attachment matching (exact name plus exact SQL). |
| `report.sql` | Required. Maximum 100,000 characters. Used for attachment matching and, for admins only, for creating new reports (research C1). |
| `report.parameters` | Informational. The server re-derives parameters from the SQL and does not trust this list. A mismatch between this list and the SQL is an import failure for that tile. |
| `report.description` | Optional. At most 10,000 characters. |

**Excluded from export on purpose**: subscriptions, recipients and email addresses, manage tokens, share links, embedding flags, creators, user IDs, report IDs, group IDs, view counts and delivery history. Each is personal data, a credential, or specific to the source site (research R13).

## Size and parsing

- Files larger than 1 MB are refused before parsing (`import_invalid_file`).
- Parsing rejects invalid UTF-8, non-object roots and duplicate keys in an object.
- Every string is treated as data. Titles and descriptions are escaped on output. SQL is never executed during import or preview. It is only compared, and then stored, by an admin.

## Import outcome per tile

| Case | Result | Who can do it |
|---|---|---|
| A report exists with the same name and exact SQL, and the importer can open it | `attach` | Any manager or admin (research R13) |
| No match, and the importer is an admin | `create`, owned by the importer, tagged `imported-dashboard`, shared with the dashboard's group (FR-040) | Admin only (research C1) |
| No match, and the importer is a manager | Refused. The preview reports `requires_admin`. | Nobody below admin |
| Saved parameters fail FR-004 for this tile | The whole import is refused, naming the tile (FR-041, US6 AC5) | Any |

A file that succeeds for an admin but contains a `create` tile is refused for a manager with `import_requires_admin`. The manager is asked to have an admin create the report first, then import again. Nothing is changed in either case.

## Versioning

- Version 1 is the only version. Future versions must add a new `version` value and keep reading version 1.
- A version 1 file must keep working after the feature is updated. Changes that would break it need a new version and a migration path, which is out of scope for v1.
