# Contract: Ingest API

**Feature**: `001-change-events` | **Consumers**: GitHub, GitLab, Argo CD notifications, any CI that can send HTTP | **Spec**: FR-008 to FR-021, US1, US2, US7, US8

## Endpoint

```text
POST /api/change-sources/ingest/{uid}
```

- Served without session authentication (`reqNoAuth`, `pkg/api/api.go`). Authentication is per format.
- Served only when the `grafana.changeEvents` toggle is on. When off, the route is not registered and the response is `404`.
- `{uid}` is the source's ingest identifier.
- Request body limit: 256 KB by default (R24). Larger bodies get `413` before parsing.

## Format recognition (FR-009)

Checked in this order, first match wins:

| Order | Condition | Format |
| --- | --- | --- |
| 1 | Header `X-GitHub-Event` present | `github` |
| 2 | Header `X-Gitlab-Event` present | `gitlab` |
| 3 | User-Agent starts with the Argo CD notifications prefix, or the JSON body has a top-level `application` object | `argocd` |
| 4 | None of the above | `generic` |

## Authentication per format

| Format | Required header | Check | Failure |
| --- | --- | --- | --- |
| `github` | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body with the signing secret (current or previous within 24 h), constant-time compare | `401` |
| `gitlab` | `X-Gitlab-Token` | Constant-time compare with the signing secret (current or previous within 24 h) | `401` |
| `argocd` | None | The ingest uid alone (FR-014) | Not applicable |
| `generic` | `X-Grafana-Change-Timestamp` (Unix seconds) and `X-Grafana-Change-Signature: sha256=<hex>` | HMAC-SHA256 over `<timestamp>.<raw body>`; timestamp within 5 minutes of server time (FR-013) | `401` |

All `401` responses have the same body and do not say which check failed.

## Source-state responses (checked before authentication)

| Condition | Status | Body | Writes |
| --- | --- | --- | --- |
| Unknown uid | `404` | `{"message":"change source not found"}` | None (FR-016) |
| Source disabled | `410` | `{"message":"change source disabled"}` | None (FR-017) |
| Source in "Recently deleted" | Processed as active | Normal response | Normal (FR-018) |
| Rate limit exceeded (600/min default) | `429` | `{"message":"too many requests"}` plus `Retry-After` | None (FR-020) |

## Success response (FR-021)

```text
HTTP/1.1 202 Accepted
Content-Type: application/json

{
  "id": 12345,
  "source": "<uid>",
  "format": "github",
  "kind": "deploy.finished"
}
```

- `id` is the annotation ID in the source's own organization.
- Returned after the primary write, before enrichment, fan-out and quiet-window work.

## Acknowledged without writing (FR-010)

When the format is recognized but the event type is not mapped (for example a GitHub `star` event):

```text
HTTP/1.1 202 Accepted
Content-Type: application/json

{"ignored": true, "reason": "unmapped event type", "format": "github"}
```

No annotation, detail row or job is written. The sending tool does not disable the webhook.

## Event mapping (FR-027)

| Format | Event | Kind |
| --- | --- | --- |
| `github` | `deployment` | `deploy.started` |
| `github` | `deployment_status` with state `success` | `deploy.finished` |
| `github` | `deployment_status` with state `failure` or `error` | `deploy.failed` |
| `github` | `push` to default branch | `custom` (commit) |
| `github` | `release` | `custom` (release) |
| `gitlab` | `Deployment Hook` | Mapped by status (started, finished, failed) |
| `gitlab` | `Push Hook` to default branch | `custom` (commit) |
| `gitlab` | `Release Hook` | `custom` (release) |
| `argocd` | sync-running | `deploy.started` |
| `argocd` | sync-succeeded, deployed | `deploy.finished` |
| `argocd` | sync-failed | `deploy.failed` |
| `generic` | Sent as `kind` in the body (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.changed`, `flag.changed`, `custom`) | As sent |

Labels: source default labels overlaid by delivery labels; delivery wins (FR-023). The Argo CD deployment identifier is the application name plus the synced revision (spec Assumptions).

## Self-test delivery

The management API's "send test event" action (see `management-api.md`) posts a sample payload through the same handler path, using the same authentication as the chosen format, and marks the annotation with `test:true` in tags. It does not bypass authentication.

## Logging (FR-060)

One line per delivery: source uid, format, result (`accepted`, `ignored`, `unauthorized`, `gone`, `not_found`, `rate_limited`, `too_large`, `invalid`). Never logs secrets, tokens, or authentication headers.

## Examples

Generic delivery:

```bash
TS=$(date +%s)
BODY='{"kind":"deploy.started","service":"payments-api","environment":"prod","deploymentId":"d1","message":"v2.3.1"}'
SIG=$(printf '%s.%s' "$TS" "$BODY" | openssl dgst -sha256 -hmac "$SECRET" | cut -d' ' -f2)
curl -sS -X POST "$GRAFANA/api/change-sources/ingest/$UID" \
  -H 'Content-Type: application/json' \
  -H "X-Grafana-Change-Timestamp: $TS" \
  -H "X-Grafana-Change-Signature: sha256=$SIG" \
  --data-binary "$BODY"
```

Argo CD delivery: no signing step. The uid in the URL is the credential.
