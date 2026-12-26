# Contract: `GET /plugin-catalog/queue/api/json`

Requires Overall/Read. Standard Jenkins remote API: `tree`, `depth` and `/api/xml` work, including ranges such as
`actions[id,plugin]{0,50}`. Records are newest first and contain the same data and redaction as the queue page.

```json
{
  "catalogEnabled": true,
  "nextWindow": 1767405600000,
  "windowRunning": false,
  "actions": [
    {
      "id": 42,
      "action": "INSTALL",
      "plugin": "pipeline-graph-view",
      "fromVersion": null,
      "version": "3.4",
      "requiredBy": null,
      "source": { "kind": "ADMIN_SITE", "id": "default", "name": "default" },
      "downloadAddress": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
      "sha256": "9f2c…",
      "queuedBy": "tomasz",
      "automatic": false,
      "requestId": 17,
      "status": "INSTALLED",
      "reason": null,
      "message": null,
      "advisoryUrl": null,
      "queuedAt": 1767340000000,
      "startedAt": 1767405600000,
      "finishedAt": 1767405700000
    }
  ]
}
```

- Times are epoch milliseconds or `null`. `nextWindow` is `null` without a schedule: actions wait for **Apply now**.
- `status` and `reason` values are listed in [data-model.md](../data-model.md#queuerecord). Clients must accept new `reason` values.
- `sha256` is lowercase hexadecimal. `downloadAddress` has no user information, query or fragment.
- For automatic actions, `queuedBy` is `SYSTEM` and `automatic` is `true`.
- `requestId` is visible to all readers; opening the request still requires permission.
