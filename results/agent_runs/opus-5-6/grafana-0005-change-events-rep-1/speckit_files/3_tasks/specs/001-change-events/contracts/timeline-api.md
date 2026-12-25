# Contract: Timeline API

Under `/api/change-events`. All routes except the raw delivery require `annotations:read` on `annotations:type:organization`, and return only events in the caller's current org. All routes return `404` when the toggle is off.

| Method and path | Purpose |
|---|---|
| `GET /api/change-events/events` | Timeline |
| `GET /api/change-events/events/{eventUID}` | One event |
| `GET /api/change-events/events/{eventUID}/delivery` | Raw delivery. **Restricted** |
| `GET /api/change-events/dashboards/{dashboardUID}/linked` | `{"linked": bool}`: a source links this dashboard or one of its parent folders. Also requires read access to the dashboard |

## Query parameters

| Name | Notes |
|---|---|
| `from`, `to` | Unix milliseconds. Default: the last 6 hours |
| `service` | Repeatable, up to 100. Exact match on any. Events with no service always match |
| `env` | Repeatable, up to 100. Same rule |
| `kind` | Repeatable |
| `q` | Free text, up to 200 characters, not case-sensitive |
| `limit` | Default 100, maximum 1000 |
| `cursor` | From the previous response |

Ordered newest first.

## Response

```json
{
  "events": [
    {
      "uid": "ce8d2k",
      "annotationId": 42,
      "kind": "deploy.finished",
      "time": 1798156800000,
      "receivedAt": 1798156800120,
      "message": "Deploy payments-api v2.14.3",
      "edited": false,
      "author": "luis.m",
      "deploymentId": "123",
      "labels": { "service": "payments-api", "env": "prod" },
      "labelsDropped": 0,
      "repository": "https://github.com/example/payments",
      "links": [{ "title": "Pipeline", "url": "https://ci.example.com/run/1" }],
      "source": { "uid": "fe2k9x", "name": "payments" },
      "isTest": false,
      "quiet": { "status": "closed" },
      "enrichment": {
        "status": "ok",
        "failureCategory": "",
        "commits": [
          {
            "sha": "9fceb02d0ae598e95dc970b74767f19372d61af8",
            "title": "fix retry budget",
            "author": "luis.m",
            "additions": 38,
            "deletions": 12,
            "pullRequest": { "number": 4412, "title": "fix retry budget", "url": "https://github.com/example/payments/pull/4412" }
          }
        ]
      },
      "canViewDelivery": false
    }
  ],
  "nextCursor": ""
}
```

- All strings are plain text. Clients must not render them as HTML or Markdown.
- `source` comes from Grafana's own record. Hand-made annotations never appear here, whatever their tags.
- `canViewDelivery` only tells the interface whether to offer the restricted view. The restricted route checks permission itself.

## Raw delivery

Requires `changesources:read`, and the current org must be the source's owning org. Everyone else gets `404`, including source managers in receiving orgs.

```json
{
  "format": "github",
  "body": "{\"ref\":\"refs/heads/main\"}",
  "ingestUrl": "https://grafana.example.com/api/change-events/ingest/fe2k9x",
  "enrichment": { "providerStatus": 404, "providerDetail": "Not Found" },
  "quietError": ""
}
```

Request headers and the Argo CD credential are never stored, so they cannot be returned. The response has `Cache-Control: no-store`.

### Copy as curl

The interface builds the command in the browser from this response:

- The credential is a placeholder variable at the top. For GitHub and Generic, the command computes a new signature locally. For Argo CD, the placeholder takes the place of the credential in the URL.
- Non-ASCII characters are written as JSON `\u` escapes. The body goes into a quoted heredoc whose delimiter does not occur in it, and is piped to `curl --data-binary @-`.
- Resending a stored GitHub, GitLab or Argo CD body usually returns `duplicate`. The interface says so.

## Annotation as seen by existing APIs

| Field | Value |
|---|---|
| `text` | HTML-escaped summary, updated after enrichment |
| `tags` | `change`, `change_kind:<kind>`, `change_source:<uid>`, then `service`, `env` and other labels while they fit. Test events also have `change_test` |
| `data` | Not set |
| `dashboardUID` | Not set (organization annotation) |
