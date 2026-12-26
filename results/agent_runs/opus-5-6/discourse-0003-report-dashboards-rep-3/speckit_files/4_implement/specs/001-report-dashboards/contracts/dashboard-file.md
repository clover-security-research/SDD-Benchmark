# Contract: Dashboard file

`<group>-dashboard-<date>.json`, UTF-8, at most 1 MB.

```json
{
  "format": "discourse-report-dashboard",
  "format_version": 1,
  "exported_at": "2026-12-25T10:00:00Z",
  "tiles": [
    {
      "title": "New members",
      "visualization": "line",
      "size": "2x1",
      "params": {"days": "30"},
      "report": {
        "name": "New members by week",
        "description": "…",
        "fingerprint": "sha256:…",
        "sql": "-- [params]\n-- int :days = 30\nSELECT …"
      }
    }
  ]
}
```

Tiles are in display order. `description` and `sql` appear only when an admin exports or the report is marked exportable. `fingerprint` is the SHA-256 of the exact SQL text. The file never contains record ids, people, addresses, links, codes, subscriptions or results.

## Validation

The whole file is checked before any change. Unknown keys are refused, as are duplicate keys and values of the wrong type. Everything saved goes through the same checks as a tile created by hand.

| Problem | Response (422) |
|---|---|
| Not JSON, wrong `format`, unknown key | "This is not a dashboard file" |
| Unknown `format_version` | States the version found and supported |
| Over 1 MB, or SQL over 100,000 characters | States the limit |
| More tiles than the site allows | States the limit |
| Invalid title, visualization, size | Names the tile |
| Invalid values, if the report's parameters are known | Names the tile and parameter |
| SQL with a viewer-dependent parameter | Names the tile and says why |

Values can be checked only when the importer can open the matching report or the file includes SQL. Otherwise they are checked on approval and the tile may become "Needs attention". The import does not say whether another report exists.

## Outcome per tile

| Importer | Match they can open | SQL in file | Result |
|---|---|---|---|
| any | yes | – | Attached. If not shared with the group, FR-008 and FR-009 apply |
| manager | no | yes | "Waiting for admin approval", request created |
| manager | no | no | "An admin must supply this report", request created |
| admin | no | yes | Report created and shared with the group, in the same transaction |
| admin | no | no | As for a manager |

A match means equal `name` and equal SQL (or equal `fingerprint` when SQL is absent). When SQL is present, the file's `fingerprint` is ignored and recalculated.
