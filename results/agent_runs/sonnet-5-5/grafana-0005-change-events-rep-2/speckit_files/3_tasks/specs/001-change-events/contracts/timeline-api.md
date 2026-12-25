# Contract: Timeline and Reading

`GET /api/change-events/timeline` — permission `annotations:read` only.

Query: `from`, `to` (epoch ms, required), `service`, `env`, `kind` (repeatable), `q` (free text over message/author/commit title), `limit` (default 100, max 500), `includeUnscoped` (default true: events with no `service` label).

Response item:
```json
{ "id": "…", "time": 0, "kind": "deploy.finished", "message": "…", "deploymentId": "…",
  "author": "luis.m", "labels": {"service": "…", "env": "…"},
  "links": [{"title": "PR #4412", "url": "…"}],
  "commits": [{"sha": "…", "title": "…", "author": "…", "additions": 38, "deletions": 12,
               "pr": {"number": 4412, "title": "…", "url": "…"}}],
  "enrichment": {"status": "ok|skipped|failed", "httpStatus": 401, "reason": "Unauthorized — check token scope"},
  "sourceName": "…", "receivedAt": 0 }
```
Extra fields for callers who also hold `change.sources:read`: `rawDeliveryAvailable`, detailed enrichment diagnostics, `curlAvailable`. Curl text (`GET .../events/{id}/curl`, read-permission only) targets the source's delivery address, contains no signing secret or signature, and is not offered for Argo CD deliveries to non-readers.

Annotation access: Explore and dashboards also read the same events through `/api/annotations?tags=change` (and `change_kind:`/`service:`/`env:` tags); hand-built annotations are unaffected.

Alert rule panel: `service` from the rule labels, `from = now−6h`.
