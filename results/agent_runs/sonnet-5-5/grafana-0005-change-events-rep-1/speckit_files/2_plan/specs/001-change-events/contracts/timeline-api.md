# Contract: Change timeline

`GET /api/change-events/timeline` — permission: `annotations:read` (FR-020).

Query: `from`, `to` (epoch ms), `service`, `env`, `kind` (repeatable), `q` (free text over message/labels/PR title), `limit` (default 100, max 500).

Service filter semantics: events whose `service` label equals the value **or** that have no `service` label (FR-015).

Response:
```json
{ "events": [ { "id": 1, "eventId":"…","time":1766570400000,"kind":"deploy.finished","message":"…",
  "deploymentId":"d-123","labels":{},"links":[],"sourceName":"…","receivedAt":1766570401000,
  "commits":[{"sha":"…","repoUrl":"…"}],
  "enrichment":{"title":"fix retry budget","prNumber":4412,"prTitle":"…","author":"luis.m","additions":38,"deletions":12},
  "rawDelivery": "<only if caller has changesources:read in the owning org>" } ] }
```
Without source-read: no `rawDelivery`, no ingest URL, no secrets (FR-025/026). "Copy as curl" is generated client-side only for source readers and uses a `$SIGNING_SECRET` placeholder.

Annotation access: events are also returned by `GET /api/annotations?tags=change`; `data` there never contains the raw delivery (R1).
