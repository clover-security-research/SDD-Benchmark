# Contract: Change Events Read API

Base path `/api/change-events`. Signed-in identities only; every endpoint returns data of the identity's current organization only. Exists only when the `changeEvents` toggle is on.

Permission for all endpoints unless stated: `annotations:read` on scope `annotations:type:organization`.

## Endpoints

| Method | Path | Extra requirement | Purpose |
|---|---|---|---|
| `GET` | `/api/change-events` | | Timeline. |
| `GET` | `/api/change-events/:uid` | | Event detail. |
| `GET` | `/api/change-events/:uid/delivery` | `changesources:read`, and the current organization owns the event's source | Raw delivery and Copy as curl. |
| `GET` | `/api/change-events/links` | | Whether a dashboard is linked to any source. |
| `GET` | `/api/change-events/deploy-windows` | `alert.silences:read` | Open deploy windows in the current organization. |

## Timeline

`GET /api/change-events?from=<ms>&to=<ms>&service=<s>&env=<e>&kind=<k>&q=<text>&limit=<n>&cursor=<c>`

- `from` and `to` are required; the range may not exceed 31 days.
- `service` returns events with that `service` label and events with none. `env` likewise.
- `kind` may repeat.
- `q` is a case-insensitive substring match on the message.
- `limit` defaults to 100, maximum 1000. Results are newest first; `cursor` continues after the last item.

```json
{
  "items": [
    {
      "uid": "ev9d2k1",
      "kind": "deploy.finished",
      "time": "2026-12-24T10:21:07Z",
      "receivedAt": "2026-12-24T10:21:08Z",
      "message": "payments-api v2.14.3",
      "summary": "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m",
      "deploymentId": "88213",
      "labels": { "service": "payments-api", "env": "prod", "team": "payments" },
      "links": [{ "title": "Pipeline", "url": "https://ci.example.com/run/88213" }],
      "source": { "uid": "ce1f0c2a9k3", "name": "payments-ci" },
      "format": "github",
      "test": false,
      "enrichmentStatus": "ok",
      "commits": [
        {
          "repoUrl": "https://github.com/acme/payments-api",
          "sha": "9f2c1e7",
          "title": "fix retry budget",
          "author": "luis.m",
          "additions": 38,
          "deletions": 12,
          "pullRequest": { "number": 4412, "title": "Fix retry budget" }
        }
      ]
    }
  ],
  "nextCursor": null
}
```

All string fields are plain text supplied by a delivery or a repository provider. Clients must display them as text. `links[].url` is always `http` or `https`.

`enrichmentStatus` is one of `none`, `pending`, `ok`, `partial`, `unavailable`.

## Event detail

`GET /api/change-events/:uid` returns the timeline item plus:

```json
{
  "canViewDelivery": true,
  "enrichmentError": { "status": 404, "body": "{\"message\":\"Not Found\"}" }
}
```

- `canViewDelivery` is true only when the caller holds `changesources:read` and the current organization owns the source.
- `enrichmentError` is present only when `canViewDelivery` is true and enrichment failed. `body` is at most 2 KB of text.
- `404` when the event was not written to the current organization.

## Raw delivery

`GET /api/change-events/:uid/delivery`

```json
{
  "format": "github",
  "headers": { "Content-Type": "application/json", "X-GitHub-Event": "deployment_status" },
  "body": "{\"deployment_status\":{...}}",
  "curl": "curl -X POST 'https://grafana.example.com/api/change-events/ingest/ce1f0c2a9k3' \\\n  -H 'Content-Type: application/json' \\\n  -H 'X-GitHub-Event: deployment_status' \\\n  -H 'X-GitHub-Delivery: <NEW-UUID>' \\\n  -H 'X-Hub-Signature-256: sha256=<SIGNATURE>' \\\n  --data-binary '{...}'"
}
```

- `body` is the exact received body as a string. The UI pretty-prints it for display only.
- `curl` always targets the standard ingest URL, carries a placeholder for the credential, and contains no secret, no earlier signature and no Argo CD URL secret. The body is single-quoted so that a POSIX shell passes it through unchanged and runs nothing else.
- `404` for callers without the requirement above (the same answer as for an unknown event). `Cache-Control: no-store`.

## Dashboard link lookup

`GET /api/change-events/links?dashboardUid=<uid>` → `{ "linked": true }`

True when the dashboard, or a folder above it, is linked to a live source of the current organization. Returns nothing else about the source.

## Deploy windows

`GET /api/change-events/deploy-windows` →

```json
{ "items": [{ "silenceId": "5b1c...", "eventUid": "ev9d2k1", "sourceName": "payments-ci", "deploymentId": "88213", "endsAt": "2026-12-24T10:36:07Z" }] }
```

Used by the Silences page to link a silence to its event.

## Existing annotations API

Unchanged (FR-067). Change events appear in `GET /api/annotations?tags=change` as organization annotations with HTML-escaped `text`, the tags `change`, `change_kind:<kind>`, `service:<v>`, `env:<v>`, `change_source:<uid>`, and a `data` object limited to the fields of the timeline item above. Annotation `data` and tags are not a source of truth: no Change Events surface reads provenance from them.
