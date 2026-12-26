# Contract: Request History Export

`GET <root>/plugin-catalog/requests/<n>/export` (FR-018, SC-010).

- **Permission**: the requester, Plugins/Install, Overall/Administer, Overall/SystemRead. Others get `403`.
- **Response**: `Content-Type: application/json; charset=UTF-8`, `Content-Disposition: attachment; filename="plugin-request-<n>.json"`, `X-Content-Type-Options: nosniff`.
- **Redaction**: addresses without user-info or query string; no tokens. The diagnostic excerpt of a failed preview is not included.

## Shape

```json
{
  "formatVersion": 1,
  "exportedAt": "2027-01-12T09:30:00Z",
  "exportedBy": "lena",
  "request": {
    "number": 17,
    "status": "APPROVED",
    "requester": "ola",
    "filedAt": "2027-01-08T14:02:11Z",
    "decidedAt": "2027-01-09T08:15:40Z",
    "kind": "LISTED",
    "pluginId": "pipeline-graph-view",
    "version": "3.4",
    "pin": false,
    "source": { "kind": "UPDATE_CENTER", "site": null, "link": null, "sha256": null },
    "justification": "Needed for the new release pipelines."
  },
  "approvals": [
    { "user": "priya", "time": "2027-01-08T16:40:02Z", "contentRevision": 1, "contentDigest": "sha256:5b1e…", "approverIsRequester": false },
    { "user": "sam",   "time": "2027-01-09T08:15:40Z", "contentRevision": 1, "contentDigest": "sha256:5b1e…", "approverIsRequester": false }
  ],
  "rejection": null,
  "history": [
    { "time": "2027-01-08T14:02:11Z", "user": "ola",   "type": "FILED",           "changes": [], "comment": null },
    { "time": "2027-01-08T14:10:30Z", "user": "ola",   "type": "EDITED",          "changes": [ { "field": "justification", "from": "Neded for…", "to": "Needed for…" } ], "comment": null },
    { "time": "2027-01-08T16:40:02Z", "user": "priya", "type": "APPROVED_BY",     "changes": [], "comment": null },
    { "time": "2027-01-09T08:15:40Z", "user": "sam",   "type": "APPROVED_BY",     "changes": [], "comment": null },
    { "time": "2027-01-09T08:15:40Z", "user": "sam",   "type": "BECAME_APPROVED", "changes": [], "comment": null },
    { "time": "2027-01-12T05:13:00Z", "user": "window", "type": "QUEUE_OUTCOME",  "changes": [], "comment": "INSTALLED" }
  ],
  "queue": {
    "id": "q-000123",
    "status": "INSTALLED",
    "reason": null,
    "resolvedVersion": "3.4",
    "source": "Update center",
    "downloadAddress": "https://updates.jenkins.io/download/plugins/pipeline-graph-view/3.4/pipeline-graph-view.hpi",
    "sha256": "9f2c…",
    "queuedAt": "2027-01-09T08:15:40Z",
    "completedAt": "2027-01-12T05:13:00Z"
  }
}
```

## Rules

- `history` is complete and in time order: filing, every edit with old and new values, every approval, cleared approvals (`APPROVALS_CLEARED` with the users affected), rejection with comment, the queue outcome.
- `approvals` lists only approvals that count for the final content; cleared ones appear in `history` only.
- `queue` is null while nothing has been queued; when the queue entry has been pruned after 400 days, the `QUEUE_OUTCOME` event in `history` still records the result.
- Times are ISO-8601 UTC.
