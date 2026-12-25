# Contract: Dashboard file

`<group>.dcdashboard.json`, UTF-8 JSON, at most 2 MB.

```json
{
  "format": "discourse-report-dashboard",
  "version": 1,
  "exported_at": "2027-01-25T09:00:00Z",
  "reports": [
    {
      "key": "r1",
      "name": "Ticket backlog by priority",
      "description": "Open tickets by priority",
      "params": [
        { "identifier": "days", "type": "int", "default": null, "nullable": false }
      ],
      "sql_fingerprint": "<64 hex characters>",
      "sql": "SELECT …"
    }
  ],
  "tiles": [
    {
      "report": "r1",
      "title": "Backlog — last 2 weeks",
      "params": { "days": "14" },
      "visualization": "bar",
      "size": "2x1"
    }
  ]
}
```

- Tile order is dashboard order.
- `sql` is present only if the exporter is an admin or the report is marked exportable by managers.
- Never included: results, group, people, recipients, share links, embed identifiers or state, ids.
- Tiles that the exporter cannot open, or that wait for approval, are left out and listed in the export response as positions. No title is given for a tile the exporter cannot open.

## Validation

The whole file is refused at the first of these groups that has errors, and nothing changes:

1. Size, valid JSON, `format`, and a supported `version`.
2. Unknown keys, wrong types, missing keys, and lengths: title 120, name 255, description 10,000, SQL 100,000 characters.
3. 1 to `data_explorer_dashboard_max_tiles` tiles; no more reports than tiles; unique `key`; every tile's `report` exists and every report is used.
4. `sql_fingerprint` is 64 hex characters and equals the SHA-256 of `sql` when present. The SQL contains no semicolon, as for any report.
5. `visualization` and `size` are allowed values.
6. Parameters are declared and valid. Declarations are read from `sql` if present, otherwise from `params`. A current-user parameter makes the tile invalid.
7. For a matched report the importer can open, parameters are also valid for that report.

Check 7 is skipped silently for matches the importer cannot open, so the reply does not reveal that one exists.

## Matching

A report matches when its name and exact SQL are equal and it is not hidden.

| Importer | Match they can open | No match, or one they cannot open |
|---|---|---|
| Manager | Tile attached | Import request and waiting tile |
| Admin | Tile attached | With SQL: created and shared if `create_reports` is true, otherwise an import request. Without SQL: import request |

Admins can open every report, so the second column means "no match" for them.
