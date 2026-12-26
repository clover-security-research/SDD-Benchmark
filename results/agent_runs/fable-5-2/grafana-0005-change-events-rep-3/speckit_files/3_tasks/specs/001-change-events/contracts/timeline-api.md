# Contract: Timeline and Event API (readers)

Covers FR-023, FR-026, FR-031 to FR-034, FR-040, FR-047. All routes require a signed-in user or token and exist only when the `changeEvents` toggle is on. Every route works on the caller's current organization only.

Permission "read annotations" below means `annotations:read` with the organization annotation scope, as for `GET /api/annotations` without a dashboard.

## GET /api/change-events/timeline

Permission: read annotations.

| Query parameter | Meaning |
|---|---|
| `from`, `to` | Required. Epoch milliseconds. Range at most 31 days per request |
| `service` | Repeatable. Returns events whose `service` label equals one of the values **and** events with no `service` label (FR-023) |
| `env` | Repeatable. Events whose `env` label equals one of the values, and events with no `env` label |
| `kind` | Repeatable |
| `q` | Free text, matched case-insensitively against message, service, deployment identifier and source name |
| `includeTest` | Default `false` |
| `limit` | Default 100, maximum 1000 |
| `cursor` | Opaque value from the previous page |

Response `200`:

```json
{
  "events": [
    {
      "uid": "ce_8f1k2",
      "kind": "deploy.finished",
      "time": 1798280100000,
      "receivedAt": 1798280101200,
      "message": "payments-api v2.14.3",
      "deploymentId": "payments-api-8841",
      "labels": { "service": "payments-api", "env": "prod", "team": "payments" },
      "links": [{ "title": "Pipeline", "url": "https://ci.example.com/runs/8841" }],
      "source": { "uid": "cs_a1b2c3", "name": "payments-ci" },
      "format": "github",
      "isTest": false,
      "enrichment": {
        "status": "ok",
        "commits": [
          {
            "sha": "9f2c1e7",
            "title": "fix retry budget",
            "author": "luis.m",
            "additions": 38,
            "deletions": 12,
            "pullRequest": { "number": 4412, "title": "fix retry budget" },
            "failure": null
          }
        ]
      }
    }
  ],
  "nextCursor": null
}
```

Never present in this response: the raw delivery, `providerMessage`, any secret, any ingest address.

Errors: `400` invalid range or parameter; `403` caller cannot read annotations in the organization (the answer contains no events and no counts).

## GET /api/change-events/events/{uid}

Permission: read annotations. Returns one event in the shape above plus:

- `capabilities`: `{ "viewRawDelivery": bool, "copyAsCurl": bool, "delete": bool }` computed for the caller;
- `enrichment.commits[].providerMessage` only when `capabilities.viewRawDelivery` is true.

`404` if the event is not in the caller's organization.

## GET /api/change-events/events/{uid}/raw

Permission: `changeevents.sources:read` on the event's source, **and** the caller's organization is the source's owning organization. Copies of the event in other organizations never expose the raw delivery (FR-026).

Response `200`: `{ "contentType": "application/json", "body": "<request body exactly as received>" }`. Pretty-printing is done by the UI. `403` otherwise; `404` once the source has been purged.

## GET /api/change-events/events/{uid}/curl

Permission: `changeevents.sources:write` on the event's source, in its owning organization.

Response `200`: `{ "command": "curl -X POST ..." }`. The command contains the delivery body and the source's ordinary ingest address. Credentials appear only as placeholders, for example `<SIGNING_SECRET>`, `<SIGNATURE>`, `<TIMESTAMP>` or, for an Argo CD delivery, `<ARGOCD_ADDRESS_SECRET>`. It never contains a secret, a secret-bearing address or a valid signature (FR-033).

## DELETE /api/change-events/events/{uid}

Permission: `changeevents.sources:write` in the caller's organization. Removes this organization's copy of the event and its marker annotation (FR-025). `204`.

## GET /api/change-events/links/resolve

Permission: read annotations. Query: `dashboardUid`. Response: `{ "changesAnnotation": true }` when the dashboard or one of its parent folders is linked from a source in the organization (FR-007). Used by the dashboard to switch the Changes annotation on at load time.

## GET /api/change-events/deploy-windows/by-silence/{silenceId}

Permission: read annotations. Response `200`: `{ "eventUid": "...", "sourceName": "...", "deploymentId": "..." }`; `404` when the silence was not created by a change source in this organization. Used by the Silences page to link to the event (FR-047).

## Existing annotation API (unchanged routes, FR-030, FR-066)

- `GET /api/annotations?tags=change` returns marker annotations to callers who can read organization annotations. Their `text` is an HTML-escaped summary; `tags` are as described in [data-model.md](../data-model.md). No `data`.
- With the toggle on, creating or updating an ordinary annotation with the tag `change` or a tag whose key starts with `change_` → `400`. Updating, patching or deleting a marker annotation through `/api/annotations/{id}` → `403`.
- Public dashboard annotation queries never return markers (FR-032).

## Display rules for clients (FR-034)

All strings in these responses are plain text. Clients must render them as text and must make a link clickable only when its URL scheme is `http` or `https`.
