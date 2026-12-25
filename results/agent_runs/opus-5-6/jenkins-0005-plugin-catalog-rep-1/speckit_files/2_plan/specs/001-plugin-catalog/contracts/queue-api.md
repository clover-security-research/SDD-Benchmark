# Contract: `GET /plugin-catalog/queue/api/json`

Requires Overall/Read. Standard Jenkins `Api` parameters (`tree`, `depth`, `pretty`) work. Same data and visibility as the Queue page.

```json
{
  "_class": "jenkins.plugins.catalog.CatalogQueue",
  "nextWindow": 1798776000000,
  "items": [
    {
      "id": "0d0c3f0e-6a55-4c1c-9d0b-0a4f1b0f9b57",
      "kind": "INSTALL",
      "plugin": "git",
      "version": "5.7.1-nw1",
      "site": "northwind-plugins",
      "downloadAddress": "https://repo.northwind.example/plugins/git-5.7.1-nw1.hpi",
      "sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
      "queuedBy": "tomasz",
      "policy": null,
      "window": null,
      "request": 42,
      "status": "QUEUED",
      "reason": null,
      "message": null,
      "advisoryUrl": null,
      "queuedAt": 1798700000000,
      "startedAt": null,
      "finishedAt": null
    }
  ]
}
```

- `version`, `site`, `downloadAddress` and `sha256` are `null` until resolved.
- `sha256` is lowercase hexadecimal.
- `downloadAddress` never has user information, a query or a fragment.
- Automatic actions have `queuedBy: null`, and set `policy` and `window`.
- `request` is only a number. Reading the request needs its own permission.
- `message` is built from the reason code, never from remote content or exception text.
- `status` and `reason` values are in [data-model.md](../data-model.md#queueaction). Clients must tolerate new ones.
