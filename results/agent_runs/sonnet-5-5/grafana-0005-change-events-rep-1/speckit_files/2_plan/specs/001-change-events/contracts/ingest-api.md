# Contract: Ingest endpoint

`POST /api/change-events/ingest/{sourceUid}` (Argo CD: `POST /api/change-events/ingest/{sourceUid}/{argoToken}`)

Unauthenticated at the Grafana session layer; authenticated per source. Body ≤ 1 MiB, JSON.

## Format detection (FR-005)
1. `X-GitHub-Event` → github
2. `X-Gitlab-Event` → gitlab
3. User-Agent starts with `argocd`/`Argo` or top-level `app` object → argocd
4. otherwise generic

The detected format must be in the source's `enabled_formats`; otherwise the response is the same 401 as a bad credential.

## Authentication
| Format | Credential |
|---|---|
| github | `X-Hub-Signature-256: sha256=<hmac(body, secret)>` |
| gitlab | `X-Gitlab-Token: <secret>` |
| generic | `X-Grafana-Timestamp: <unix>` and `X-Grafana-Signature: sha256=<hmac(timestamp + "." + body)>`; ±5 min |
| argocd | token in URL path, constant-time equal to the source's Argo token |

Current or unexpired previous secret accepted. Constant-time comparisons.

## Generic payload
```json
{ "kind": "deploy.started", "time": "2026-12-24T10:00:00Z", "message": "payments-api v2.14.3",
  "deploymentId": "d-123", "labels": {"service": "payments-api", "env": "prod"},
  "links": [{"title": "Run", "url": "https://ci.example/run/1"}],
  "commits": [{"repoUrl": "https://github.com/acme/payments", "sha": "abc123"}] }
```

## Responses
| Status | When | Body |
|---|---|---|
| 202 | accepted (also authenticated-but-unsupported event type, `"dropped": true`) | `{"eventId":"<uuid>"}` / `{"dropped":true}` |
| 400 | empty / invalid JSON (authenticated) | `{"message": ...}` |
| 401 | unknown source, deleted source, disabled format, bad/missing credential | identical body |
| 410 | source disabled (after authentication) | `{"message":"source disabled"}` |
| 413 | body too large | |
| 429 | per-source limit exceeded (authenticated traffic only) or queue full | `Retry-After` |

Side effects: none on any non-202 response.
