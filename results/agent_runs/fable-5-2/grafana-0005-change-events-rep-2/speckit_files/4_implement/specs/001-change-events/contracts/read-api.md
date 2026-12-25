# Contract: Reading Change Events

All routes require a signed-in identity (or anonymous access as configured for the org) and answer
404 when the `changeEvents` toggle is off.

## Timeline

`GET /api/change-events`

Permission: `annotations:read` on scope `annotations:type:organization` in the current org. No
change-source permission is needed (FR-033).

| Query parameter | Meaning |
|---|---|
| `from`, `to` | epoch milliseconds; required |
| `service` | repeatable; matches events whose `service` label is one of the values **or that have no `service` label** |
| `env` | repeatable; matches events whose `env` label is one of the values or that have no `env` label |
| `kind` | repeatable |
| `sourceUid` | optional |
| `q` | free text over message, labels, commit titles and PR titles |
| `limit` | default 100, maximum 1000 |

Response: array of events, newest first.

```json
{
  "eventUid": "…",
  "annotationId": 123,
  "time": 1766650000000,
  "kind": "deploy.finished",
  "message": "payments-api v2.14.3",
  "deploymentId": "4412",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [ { "title": "Pipeline", "url": "https://…" } ],
  "commits": [ { "sha": "…", "repo": "…", "title": "…", "author": "…", "additions": 38, "deletions": 12,
                 "pr": { "number": 4412, "title": "fix retry budget", "url": "https://…" } } ],
  "source": { "uid": "…", "name": "payments-ci" },
  "format": "github",
  "receivedAt": 1766650000123,
  "test": false,
  "enrichment": "ok",
  "deployWindow": "closed"
}
```

Never included: raw delivery, stored headers, provider error text, ingest URLs, credentials.
`links[].url` values are `http`/`https` only.

The same events are also returned by the existing annotations API (`GET /api/annotations?tags=change`)
and by Explore's annotation queries, with the tag set in [data-model.md](../data-model.md).

## Restricted event detail

`GET /api/change-events/{eventUid}/delivery`

Permission: `changesources:read`, and the event's owning org must be the caller's current org;
otherwise 404 (the same answer as for an unknown UID).

```json
{
  "headers": { "X-GitHub-Event": "deployment_status", "Content-Type": "application/json" },
  "body": "exact body received, as a string",
  "curl": "curl -X POST '<INGEST_URL>' -H 'X-GitHub-Event: deployment_status' -H 'X-Hub-Signature-256: sha256=<SIGNATURE computed with SIGNING_SECRET>' --data-binary '…'",
  "enrichmentError": { "status": 403, "text": "at most 2 KB, plain text" },
  "deployWindowNote": "no service label"
}
```

- `curl` is generated on the server with single-quote shell escaping of every interpolated value.
  It contains placeholders for the signature, the signing secret and, for Argo CD, the whole ingest
  URL; it never contains a working credential.
- `headers` only ever contains allow-listed, non-credential headers.

## UI contracts

| Surface | Data | Shown to |
|---|---|---|
| Built-in **Changes** dashboard annotation (Grafana data source, annotation query type `Changes`) | timeline, `service` = dashboard `$service` values | annotation readers |
| Changes drawer (dashboards, Explore) | timeline, `service`/`env` from variables, `q` | annotation readers |
| "Changes in the last 6h" on the alert rule view | timeline, `service` = rule's `service` label, last 6 h | annotation readers |
| Event detail | timeline item; **View raw delivery** and **Copy as curl** call the restricted endpoint and are rendered only when it is permitted | all / change-source readers of the owning org |
| Silences page | link to the event for silences whose `createdBy` is `change-source:<uid>`; the link target is built by the frontend from a validated event UID | silence readers |

Rendering rules for every surface: sender- and provider-supplied strings are text nodes; links are
rendered only for `http`/`https` URLs, with `rel="noopener noreferrer"`.
