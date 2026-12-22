# Contract: External gate protocol (1.29)

## Outbound notification

When a deployment becomes `held` and the environment has a gate, Gitea sends:

```http
POST <gate URL>
Content-Type: application/json
X-Gitea-Event: deployment_gate
X-Gitea-Delivery: <uuid>
X-Gitea-Signature-256: sha256=<hex HMAC-SHA256(body, signing secret)>
```

```json
{
  "action": "requested",
  "deployment_id": 42,
  "environment": "production",
  "repository": {"id": 1, "full_name": "aether/payments"},
  "run": {"id": 7, "attempt": 2, "html_url": "..."},
  "sha": "…", "ref": "refs/heads/main", "workflow": "deploy.yml",
  "trigger_user": {"id": 9, "login": "dana"},
  "callback_url": "https://gitea.example.com/api/v1/actions/deployment-gates/callback",
  "callback_token": "<single-use credential, 43 base64url chars>",
  "expires_at": "2026-12-26T10:00:00Z"
}
```

Delivery rules:

- The client uses `egress.NewWebhookPolicy()`, the same allow-list and proxy as webhooks.
- A blocked host, or a non-2xx response after 3 retries with backoff, sets the gate request outcome to `blocked` or `failed`. The deployment stays `held` until it expires. It is never released (FR-027).

## Callback

```http
POST /api/v1/actions/deployment-gates/callback
Authorization: Bearer <callback_token>
Content-Type: application/json

{"deployment_id": 42, "state": "approved" | "rejected", "comment": "CHG-889 approved"}
```

- The route is unauthenticated with respect to users. The credential is the bearer token only.
- It is rate-limited by the existing API rate limiter.
- It is not subject to `reqToken`.

The server checks the following, in order, inside one transaction:

1. Hash the token and look up the `gate_request`. If not found, return 401.
2. The request's `deployment_id` must match the body. If not, return 401 (US7.2: a run ID alone is never enough).
3. Mark the token used with a conditional update `used=false → true`. If 0 rows change, return 409 (replay, US7.3).
4. The deployment must be `held` and its attempt must be unchanged. If not, return 409 (already decided, cancelled or expired).
5. Record a decision of kind `gate_approve` or `gate_reject` (it never counts as a reviewer approval, FR-029). Write the audit event `actions:environment:gate:decide`, then emit the run.

Every refusal writes `actions:environment:gate:reject_callback` with the reason. The token is never logged (FR-034). Success returns 204.

- A gate approval releases the deployment only if all other rules also pass (US7.6).
- A gate rejection rejects the deployment.
