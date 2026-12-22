# Contract: External gate request and callback

## Outbound request (Gitea → gate URL)

Sent once per deployment attempt, when the deployment enters `awaiting` and the environment has a gate (FR-026). The request goes through the webhook egress policy (`[webhook] ALLOWED_HOST_LIST`, `[security] EGRESS_MODE`), which is enforced at dial time.

```http
POST {gate_url}
Content-Type: application/json
User-Agent: Gitea
X-Gitea-Event: deployment_gate
X-Gitea-Delivery: 7f9c…-uuid
X-Gitea-Signature-256: sha256=<hex(HMAC-SHA256(gate_secret, raw_body))>
```

```json
{
  "action": "requested",
  "delivery": "7f9c…-uuid",
  "timestamp": "2026-11-29T16:15:17Z",
  "deployment": {"id": 42, "status": "awaiting", "sha": "abc…", "ref": "refs/heads/main", "attempt": 1, "is_rerun": false},
  "environment": {"id": 7, "name": "production", "url": "https://prod.example.com"},
  "repository": {"id": 1, "full_name": "aether/payments", "html_url": "…"},
  "run": {"id": 100, "html_url": "…", "workflow": ".gitea/workflows/deploy.yml", "event": "push"},
  "job": {"id": 555, "name": "deploy-prod"},
  "sender": {"id": 5, "login": "dana"},
  "callback": {
    "url": "https://gitea.example.com/api/v1/actions/deployment-gates/callback",
    "token": "<one-time token>",
    "expires_at": "2026-12-29T16:15:17Z"
  }
}
```

**Never included**: secret values, variable values, the gate secret, or the job's Actions token (FR-026, FR-033).

**Delivery**
- Up to 3 attempts, with 10s and 60s waits between them and a per-attempt timeout of `[webhook] DELIVER_TIMEOUT`.
- Only a 2xx response counts as delivered.
- When all attempts fail, the deployment ends `error` / `gate_delivery_failed` and the job fails (FR-029).
- When the egress policy denies the URL at call time, the deployment fails at once with a message naming the policy, without retrying (US6-5).

**Receiver verification**: compute the HMAC-SHA256 of the raw body with the shared secret, compare it in constant time with `X-Gitea-Signature-256`, and reject stale `timestamp` values.

## Callback (gate → Gitea)

```http
POST /api/v1/actions/deployment-gates/callback
Content-Type: application/json

{"token": "<one-time token>", "state": "approved", "comment": "CHG0012345"}
```

- The token alone identifies the deployment. There is no run ID or repository in the request, so a run ID cannot be used to approve (FR-027).
- Accepted when the token hash matches, the token is not used and not expired, and the deployment is `awaiting`. When accepted, the token is marked used in the same conditional update that records the gate decision.
- `approved` sets the gate state to approved; the job is released once the other rules are satisfied (US6-3).
- `rejected` rejects the deployment and fails the job (US6-4).
- Every refusal returns 404 and is audited as `actions:environment:deployment:gate_refused`. The audit entry contains the reason and the deployment ID when the token matched, never the token itself (US6-2).
