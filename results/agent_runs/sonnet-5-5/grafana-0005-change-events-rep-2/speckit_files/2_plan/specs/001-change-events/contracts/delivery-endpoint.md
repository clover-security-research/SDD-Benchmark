# Contract: Delivery Endpoint

`POST /api/change-events/ingest/{sourceUID}` (Argo CD: `POST /api/change-events/ingest/{sourceUID}/{addressToken}`)

No session or API key; the credential is the format's native mechanism. Body limit `max_body_bytes` (default 1 MiB). Unavailable (404) when `changeEvents` is off.

## Format detection (order)
1. `X-GitHub-Event` → github
2. `X-Gitlab-Event` → gitlab
3. User-Agent starting `argocd-notifications` or top-level `app` object → argocd
4. else generic

The detected format must be in the source's `accepted_formats`; otherwise treated as an authentication failure.

## Authentication
| Format | Credential |
|---|---|
| github | `X-Hub-Signature-256: sha256=<hex HMAC-SHA256(body)>` |
| gitlab | `X-Gitlab-Token: <secret>` |
| generic | `X-Grafana-Signature: t=<unix>,v1=<hex HMAC-SHA256("<t>.<body>")>`, `|now−t| ≤ 300 s` |
| argocd | `addressToken` path segment must match the source's token |

Constant-time comparison. Current and (unexpired) previous secrets both accepted.

## Generic payload
```json
{ "kind": "deploy.started", "time": "2026-12-24T10:00:00Z", "message": "payments-api v2.14.3",
  "deployment_id": "d-123", "delivery_id": "optional-unique-id",
  "labels": {"service": "payments-api", "env": "prod"},
  "links": [{"title": "Run", "url": "https://..."}],
  "commits": [{"sha": "…", "repo_url": "https://github.com/org/repo"}] }
```
`kind` ∈ deploy.started|deploy.finished|deploy.failed|rollback|config.change|flag.change|custom. `time` optional. Labels beginning `change_` are dropped.

## Responses
| Status | When |
|---|---|
| 202 `{"id":"<event id>"}` | accepted and queued |
| 200 `{"id":"<existing>"}` | duplicate delivery |
| 202 `{"status":"ignored"}` | authenticated but unsupported event type / non-default-branch push |
| 401 | unknown source, unknown/disabled format, bad or missing credential, stale Generic timestamp (identical body/timing) |
| 410 | source disabled, and request carried a valid credential |
| 413 | body too large |
| 429 + `Retry-After` | per-source rate or failed-auth limit |
| 503 + `Retry-After` | held-queue cap reached for deleted source |
| 404 | feature toggle off |

Deleted source + valid credential → `202`, delivery held. Credentials/address tokens are never logged; the route is logged under a fixed route label.

## Send test event
Management API `POST /api/change-sources/{uid}/test` builds a sample delivery in the source's primary format, signs it with the current secret internally and submits it through the same handler pipeline.
