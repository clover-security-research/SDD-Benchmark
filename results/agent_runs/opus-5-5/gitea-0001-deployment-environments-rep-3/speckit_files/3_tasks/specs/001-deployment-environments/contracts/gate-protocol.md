# Contract: External Change-Management Gate

This is a two-step protocol between Gitea and an external system (FR-026 to FR-030).

## 1. Gate request (Gitea → external system)

- **When**: once, when a deployment to an environment with a gate URL enters `waiting`.
- **Transport**: `POST <gate_url>` using the webhook egress policy (`egress.NewWebhookPolicy()`): `[security] EGRESS_MODE`, `ALLOWED_HOST_LIST` and the webhook proxy. The host is checked when the gate is saved and on every attempt.
- **Timeout per attempt**: `[webhook] DELIVER_TIMEOUT`.
- **Headers**:
  - `Content-Type: application/json`
  - `User-Agent: Gitea-Deployment-Gate`
  - `X-Gitea-Event: deployment_gate`
  - `X-Gitea-Delivery: <uuid>`, the same value for every retry
  - `X-Gitea-Deployment-Signature: sha256=<hex HMAC-SHA256(gate_secret, raw_body)>`. Omitted when no secret is set, and the settings page then warns about it.
- **Body** (`DeploymentGatePayload`):

```json
{
  "action": "requested",
  "deployment_id": 42,
  "environment": { "id": 7, "name": "production", "url": "https://pay.example.com" },
  "repository": { "id": 1, "full_name": "org/repo", "html_url": "…" },
  "run": { "id": 120, "attempt": 2, "html_url": "…/actions/runs/120" },
  "job": { "id": 991, "name": "deploy-prod" },
  "workflow": "deploy.yml",
  "commit_sha": "abc…",
  "ref": "refs/heads/main",
  "triggering_user": { "id": 5, "login": "dana" },
  "decision": {
    "callback_url": "https://gitea.example.com/api/v1/actions/deployment-gates/decision",
    "token": "<64 hex chars, single use, only valid for deployment 42>",
    "expires_at": "2026-11-27T22:50:33Z"
  }
}
```

The body never contains secret or variable values (FR-026).

- **Success**: any 2xx response. The body is ignored, and the deployment stays `waiting` until a decision arrives.
- **Retries**: a non-2xx response, a network error or an egress refusal is retried up to 5 attempts in total, with backoff of 1, 2, 4, 8 and 16 minutes, driven by the cron sweep. After the last failure the deployment becomes `rejected` with reason `gate_delivery`, fail-closed. An egress refusal is not retried: the deployment is rejected immediately with a clear "gate host not allowed" summary.

## 2. Gate decision (external system → Gitea)

```http
POST /api/v1/actions/deployment-gates/decision
Authorization: Bearer <decision.token>
Content-Type: application/json

{"state": "approved" | "rejected", "comment": "optional, ≤ 4096 chars"}
```

Rules:

1. The token is looked up by its last 8 characters and then compared with the PBKDF2 hash in constant time.
2. A decision is accepted only when the gate row is `used = false`, `now < expires_at`, and the deployment is `waiting`. The token is consumed with `UPDATE … SET used = true WHERE id = ? AND used = false`, and only the request whose update changes a row continues.
3. On acceptance, a `gate` decision is recorded with the Gitea Actions system actor and credential `deployment-gate:<environment_id>`, and the run is re-emitted. `rejected` rejects the deployment. `approved` satisfies only the gate rule; reviewers and the wait timer still apply.
4. Every other case returns `404 {"message": "deployment gate decision not found"}` and records an `actions:environment:gate:decision:refused` audit entry. The entry stores the token's last 8 characters and the client IP, never the token itself.
5. When the deployment leaves `waiting` for any other reason (cancelled, rejected by a reviewer, break-glass, expired), its gate row is marked `used`.

## Timeout

The deadline is `GateDeadline = created + GateTimeoutMinutes`, which defaults to 1440 and can be set from 1 to 43200. After it, the cron sweep rejects the deployment with reason `gate_timeout` and records `actions:environment:gate:timeout`.
