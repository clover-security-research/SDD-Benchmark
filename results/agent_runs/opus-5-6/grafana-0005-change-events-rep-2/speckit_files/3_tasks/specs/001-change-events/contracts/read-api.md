# Contract: Reading Changes

All routes return `404` when `changeEvents` is off. All require `annotations:read` on `annotations:type:organization` and return only events in the caller's current org.

## GET /api/change-events

| Parameter | Meaning |
|---|---|
| `from`, `to` | Unix ms. Required; range at most 90 days |
| `service` | Repeatable; matches any. Omit for all services |
| `env` | Repeatable; matches any |
| `kind` | Repeatable |
| `q` | Case-insensitive substring over message, labels, commit and PR titles. At most 200 characters; wildcards are escaped |
| `limit` | Default 100, maximum 500 |
| `cursor` | From the previous page |

With `service` set, events without a `service` label are included when their source covers one of the requested services (FR-024).

```json
{ "items": [ { "…": "ChangeEvent" } ], "nextCursor": null }
```

Newest first, ordered by event time and then ID.

## GET /api/change-events/{eventUid}

One `ChangeEvent`, or `404` if it is missing, in another org, or its annotation was deleted.

## ChangeEvent

```json
{
  "uid": "…", "annotationId": 812, "kind": "deploy.started",
  "time": 1798200000000, "receivedAt": 1798200000450,
  "message": "payments-api v2.14.3", "author": "luis.m",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [{ "title": "Pipeline", "url": "https://…" }],
  "deploymentId": "812", "test": false,
  "source": { "uid": "…", "name": "payments-ci" },
  "ownerOrgName": null,
  "commits": [{
    "sha": "…", "url": "https://…", "title": "fix retry budget", "author": "luis.m",
    "additions": 38, "deletions": 12,
    "pullRequest": { "number": 4412, "title": "…", "url": "https://…" }
  }],
  "moreCommits": false,
  "enrichment": "done",
  "canTroubleshoot": false
}
```

- `source`, `kind`, `time`, `receivedAt`, `test` and `ownerOrgName` come from the index. The rest comes from the annotation and is validated again on read.
- `ownerOrgName` is set only in target orgs.
- `enrichment` is `none`, `pending`, `done` or `unavailable`. The reason for `unavailable` is never included.
- `canTroubleshoot` is true only for callers with `changesources:read` in the owning org, when that is their current org. It controls whether the UI asks for the delivery; the delivery route checks permission itself.
- All strings are plain text.

`annotation.data` stores the same content under `changeEvent`, without `canTroubleshoot`, `annotationId` and `ownerOrgName`.

## GET /api/change-events/dashboard-links/{dashboardUid}

`{"linked": true}` if a live source in this org links the dashboard or one of its ancestor folders. Also requires `dashboards:read` on the dashboard.

## Other surfaces

| Surface | Behaviour |
|---|---|
| `/api/annotations` with tag `change` | Unchanged; returns events with escaped `text` |
| Public dashboards | Events removed on the server, whatever the query and whether or not the toggle is on |
| Dashboard snapshots | The Changes layer is left out |

## Changes annotation query

Stored in dashboards with the `-- Grafana --` data source:

```json
{
  "name": "Changes", "enable": true, "iconColor": "blue",
  "datasource": { "type": "grafana", "uid": "-- Grafana --" },
  "target": { "queryType": "changes", "serviceVariable": "service", "envVariable": "env", "limit": 100 }
}
```

- A missing variable, or "All", applies no filter. Multi-value variables match any selected value.
- The variable's values are read directly instead of through string interpolation, so values with commas or braces work.
