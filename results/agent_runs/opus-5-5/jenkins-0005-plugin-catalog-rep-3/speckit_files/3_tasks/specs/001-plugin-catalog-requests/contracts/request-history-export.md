# Contract: Request history export (FR-026, Story 2 scenario 11, SC-006)

**Feature**: `001-plugin-catalog-requests`

- **Endpoints**: `GET ${rootURL}/plugin-catalog/requests/{id}/export.json` and `…/export.csv`
- **Permission**: Overall/Read (anyone who can view the request). 404 if catalog disabled or request unknown.
- **Headers**: `Content-Disposition: attachment; filename="plugin-request-{id}.{json|csv}"`;
  `Content-Type: application/json;charset=UTF-8` / `text/csv;charset=UTF-8`; `X-Content-Type-Options: nosniff`.
- **Performance**: generated from the single request file plus linked queue entries; must complete in < 1 minute
  (target < 1 s).
- **Secrecy**: no token values; source URLs passed through the token redactor.

## JSON

```json
{
  "format": "jenkins-plugin-request-history/v1",
  "exportedAt": "2026-12-16T09:00:00Z",
  "exportedBy": "auditor",
  "controllerUrl": "https://ci.example.com/",
  "request": {
    "id": 17,
    "requester": "ola",
    "createdAt": "2026-12-13T10:00:00Z",
    "kind": "SITE",
    "pluginId": "pipeline-graph-view",
    "siteId": "default",
    "sourceUrl": null,
    "requestedVersion": "3.4",
    "pin": false,
    "justification": "Needed for pipeline visualisation",
    "status": "APPROVED",
    "resolvedSha256": "3f1c…"
  },
  "events": [
    { "seq": 1, "type": "FILED", "user": "ola", "at": "2026-12-13T10:00:00Z", "details": {} },
    { "seq": 2, "type": "APPROVED_BY", "user": "rita", "at": "2026-12-13T11:00:00Z", "details": { "revision": 1 } },
    { "seq": 3, "type": "EDITED", "user": "ola", "at": "2026-12-13T11:30:00Z",
      "details": { "changes": [ { "field": "requestedVersion", "before": "3.3", "after": "3.4" } ] } },
    { "seq": 4, "type": "APPROVALS_WITHDRAWN", "user": "ola", "at": "2026-12-13T11:30:00Z",
      "details": { "withdrawn": ["rita"], "reason": "Content changed" } },
    { "seq": 5, "type": "APPROVED_BY", "user": "rita", "at": "2026-12-13T12:00:00Z", "details": { "revision": 2 } },
    { "seq": 6, "type": "APPROVED_BY", "user": "sam", "at": "2026-12-13T12:05:00Z", "details": { "revision": 2 } },
    { "seq": 7, "type": "REQUEST_APPROVED", "user": "sam", "at": "2026-12-13T12:05:00Z", "details": {} },
    { "seq": 8, "type": "CATALOG_ENTRY_CREATED", "user": "sam", "at": "2026-12-13T12:05:00Z",
      "details": { "policy": "LATEST_PATCH", "boundSiteId": "default" } },
    { "seq": 9, "type": "ACTION_QUEUED", "user": "sam", "at": "2026-12-13T12:05:00Z", "details": { "queueId": 42 } }
  ],
  "queueActions": [
    { "id": 42, "action": "INSTALL", "status": "INSTALLED", "resolvedVersion": "3.4",
      "queuedAt": "2026-12-13T12:05:00Z", "finishedAt": "2026-12-15T05:00:41Z" }
  ]
}
```

## CSV

Header row, one row per event, then one row per queue action with `type` = `QUEUE_ACTION`:

```text
request_id,seq,type,user,timestamp,field,before,after,details
17,1,FILED,ola,2026-12-13T10:00:00Z,,,,
17,3,EDITED,ola,2026-12-13T11:30:00Z,requestedVersion,3.3,3.4,
17,4,APPROVALS_WITHDRAWN,ola,2026-12-13T11:30:00Z,,,,withdrawn=rita; reason=Content changed
17,,QUEUE_ACTION,sam,2026-12-15T05:00:41Z,,,,id=42; action=INSTALL; status=INSTALLED; version=3.4
```

- RFC 4180 quoting. A multi-field `EDITED` event produces one row per changed field (same `seq`).
- **Spreadsheet-injection guard**: any cell starting with `=`, `+`, `-`, `@`, tab or CR is prefixed with `'`.
