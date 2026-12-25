# Contract: Dashboard File

`<group>.dcdashboard.json`, version 1. UTF-8 JSON, at most 1 MB.

> The PRD that defines this format is not in the repository. This version is written from the spec and must be compared with the PRD before beta.

```json
{
  "type": "discourse-data-explorer-dashboard",
  "version": 1,
  "exported_at": "2027-01-25T09:00:00Z",
  "reports": [
    {
      "key": "r1",
      "name": "Ticket backlog by priority",
      "description": "Open tickets per priority",
      "sql": "-- [params]\n-- int :days = 7\nSELECT ...",
      "params": [{ "identifier": "days", "type": "int", "default": "7", "nullable": false }]
    }
  ],
  "tiles": [
    { "report": "r1", "title": "Backlog", "visualization": "bar", "size": "2x1", "params": { "days": "14" } }
  ]
}
```

- `tiles` is in dashboard order. `visualization`: `table`, `number`, `bar`, `line`. `size`: `1x1`, `2x1`, `2x2`.
- `params` under `reports` is for people reading the file. **Import ignores it** and reads parameters from `sql`.
- Never contains results, subscriptions, addresses, links, secrets, usernames, or the ids of tiles, reports or groups. Saved parameter values are included as they are, so a value such as a category id may mean something else on another site.
- A borrowed tile is exported only if the exporter is an admin or manages a group the report is shared with.
- Unavailable, waiting and rejected tiles are not exported.

## Import checks

All must pass, or nothing changes. Errors name the tile by title and position.

1. Valid JSON of this `type`, nesting no deeper than 10, and `version` equal to 1. Unknown keys are ignored.
2. No more tiles than the site's limit. Every tile refers to a report in the file; report keys are unique.
3. Each report has a name and SQL of at most 100,000 characters, with no `;` and with valid parameter declarations.
4. No report depends on the viewer.
5. Titles, visualizations, sizes and parameter values follow the rules for tiles.

## Matching reports

| Importer can open a report with the same name and identical SQL? | Manager | Admin |
|---|---|---|
| Yes | attach it; sharing does not change | attach it; sharing does not change |
| No | tile waits for approval | create and share it after confirmation |

If several match, prefer one shared with the group, then the lowest id. "Identical" means exactly equal. An attached report that is not shared with the group makes a borrowed tile.
