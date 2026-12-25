# Contract: Queue API

`GET /plugin-catalog/queue/api/json` (Overall/Read). Standard Stapler `@Exported` output.

```json
{"entries":[{"id":12,"type":"INSTALL","pluginId":"git","resolvedVersion":"5.7.0-nw3","siteId":"northwind","downloadUrl":"https://…/git.hpi","sha256":"…","queuedBy":"alice","requestId":7,"status":"QUEUED","reason":null,"advisoryUrl":null,"queuedAt":"…","startedAt":null,"finishedAt":null}]}
```

Guarantees: `downloadUrl` has any token query parameter removed. No token field exists. Supports `tree` and `depth`. Status values are listed in [data-model.md](../data-model.md).
