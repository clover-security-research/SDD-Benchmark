# Dashboard export file v1 (`<group>.dcdashboard.json`)

```json
{
  "version": 1,
  "group": "team-name",
  "tiles": [
    {
      "title": "Signups",
      "visualization": "bar",
      "size": "2x1",
      "position": 0,
      "params": { "days": "14" },
      "report": { "name": "...", "description": "...", "sql": "...", "params": [] }
    }
  ]
}
```

Rules: definitions only; no results, users, recipients, tokens or links. Max file size 1 MB; tiles <= the site's tile cap; unsupported `version` rejected; `group` is informational (the target dashboard wins). Reports are matched by identical `name` and `sql`. Validation is all-or-nothing and names the failing tile.
