# Contract: Ingest API

**Endpoint**: `POST /api/change-events/ingest/{ingestId}`
**Auth**: none (no Grafana login, session or API key, FR-007). Credential is per format, below.
**Available**: only when the `changeEvents` feature toggle is on; otherwise the route does not exist (404).
**Body limit**: 1 MB (1 048 576 bytes). `Content-Type: application/json` expected (GitLab/GitHub/Argo CD send it).

## Format detection (FR-008), first match wins

1. Header `X-GitHub-Event` present → `github`
2. Header `X-Gitlab-Event` present → `gitlab`
3. `User-Agent` starts with `argocd-notifications`, or the JSON body has a top-level object `app` → `argocd`
4. Otherwise → `generic`

If the detected format is not in the source's `formats`, the request is answered `403` and nothing is recorded,
whatever credential it carries (US6-2).

## Credentials (FR-009, FR-010)

| Format | Header | Value |
|--------|--------|-------|
| github | `X-Hub-Signature-256` | `sha256=` + hex(HMAC-SHA256(secret, rawBody)) |
| gitlab | `X-Gitlab-Token` | secret |
| argocd | `X-Grafana-Change-Token` | secret |
| generic | `X-Grafana-Signature` | `t=<unix seconds>,v1=` + hex(HMAC-SHA256(secret, `<t>` + `.` + rawBody)); `|now − t| ≤ 300` |

The current secret and (within 24 h of a rotation, unless revoked) the previous secret are accepted.
All comparisons are constant time.

## Responses

All bodies are JSON. No response ever includes secrets or echoes request headers.

| Status | When | Body |
|--------|------|------|
| `202` | Recorded | `{"status":"accepted","eventId":"ce_…"}` |
| `202` | Authenticated but unsupported event type/action, or push to a non-default branch (FR-012) | `{"status":"ignored","reason":"unsupported event: star"}` |
| `202` | Duplicate (FR-015) | `{"status":"duplicate","eventId":"<earlier id>"}` |
| `400` | Authenticated but body is not valid JSON / required fields missing (Generic) | `{"status":"error","message":"…"}` |
| `401` | Credential missing, wrong, or Generic timestamp outside ±5 min | `{"status":"unauthorized"}` |
| `403` | Detected format not accepted by the source | `{"status":"forbidden","message":"format not accepted by this source"}` |
| `404` | Unknown ingest ID | `{"status":"not_found"}` |
| `410` | Source disabled or deleted (FR-013) | `{"status":"gone"}` |
| `413` | Body > 1 MB | `{"status":"too_large"}` |
| `429` | Over the per-source limit (FR-014) | `{"status":"rate_limited"}` + `Retry-After: <seconds>` |

Check order: size → source lookup (404) → state (410) → rate limit (429) → format (403) → credential (401) →
dedupe → parse (400) → map (202 ignored) → record (202).

## Generic body

```json
{
  "kind": "deploy.started",
  "message": "payments-api v2.14.3",
  "time": "2026-12-12T10:00:00Z",
  "deploymentId": "payments-api-2.14.3-prod",
  "author": "luis.m",
  "labels": {"service": "payments-api", "env": "prod"},
  "repository": "https://github.com/acme/payments",
  "commits": ["4f3c2a1…"],
  "links": [{"title": "Pipeline", "url": "https://ci.example.com/run/42"}]
}
```

- `kind` optional; unknown or missing → `custom`.
- `message` optional; empty → generated from kind and labels.
- `time` optional RFC 3339 or epoch ms; outside ±24 h of receipt → receipt time.
- All other fields optional. Limits: 32 labels, 20 commits, 20 links (extra dropped and flagged).

## Argo CD notification template (shipped in setup instructions)

```yaml
# argocd-notifications-cm
service.webhook.grafana-changes: |
  url: https://grafana.example.com/api/change-events/ingest/<ingestId>
  headers:
  - name: X-Grafana-Change-Token
    value: $grafana-change-token          # key in argocd-notifications-secret
  - name: Content-Type
    value: application/json
template.grafana-change-sync-running: |
  webhook:
    grafana-changes:
      method: POST
      body: |
        {"trigger":"on-sync-running","app":{"metadata":{"name":"{{.app.metadata.name}}"}},
         "revision":"{{.app.status.operationState.syncResult.revision}}",
         "repoURL":"{{.app.spec.source.repoURL}}",
         "labels":{"service":"{{.app.metadata.name}}"}}
# …same for on-sync-succeeded, on-sync-failed, on-deployed with their trigger names
```

Mapping: `on-sync-running` → `deploy.started`; `on-sync-succeeded`, `on-deployed` → `deploy.finished`;
`on-sync-failed` → `deploy.failed`; other triggers → ignored (202). Deployment ID `argocd:<app name>:<revision>`.

## GitHub and GitLab mappings

See [research.md R5](../research.md#r5-event-mapping-per-format-fr-017). Event types not listed there are
`ignored`. Recorded fixtures for every mapped and one unmapped event per provider live in
`pkg/services/changeevents/ingest/testdata/`.

## Send test event

`POST /api/change-sources/{uid}/test` (management API, `changesources:write`) builds a sample delivery for the
source's primary format, signs it with the current secret server-side, and passes it through the same
ingest pipeline as an external request (US1-3). Response: same body as ingest.
