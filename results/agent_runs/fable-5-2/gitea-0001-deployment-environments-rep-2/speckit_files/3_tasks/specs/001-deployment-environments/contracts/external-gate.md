# Contract: External gate

Covers FR-030–FR-035. Two HTTP exchanges: Gitea asks, the external system answers later.

## 1. Gate request (Gitea → external system)

Sent once, when a deployment to an environment with a gate becomes held and its ref policy passed.

```http
POST <environment gate URL>
Content-Type: application/json
X-Gitea-Event: deployment_protection_rule
X-Gitea-Delivery: <uuid>
X-Gitea-Signature: <hex HMAC-SHA256 of the body, keyed with the environment's gate secret>
```

`X-Gitea-Signature` is present when the environment has a gate secret; it is how the receiver verifies
the request comes from this instance (FR-031).

```json
{
  "action": "requested",
  "deployment_id": 41,
  "environment": "production",
  "repository": {"id": 9, "full_name": "org/app", "html_url": "https://gitea.example/org/app"},
  "run": {"id": 120, "attempt": 1, "html_url": "https://gitea.example/org/app/actions/runs/120"},
  "job": {"id": 311, "name": "deploy"},
  "sha": "5f3c…",
  "ref": "refs/heads/main",
  "sender": {"id": 5, "login": "dana"},
  "callback_url": "https://gitea.example/api/v1/repos/org/app/environments/production/deployments/41/gate",
  "token": "<single-use credential for this deployment>",
  "expires_at": "2026-12-26T10:00:00Z"
}
```

- The body never contains secrets or variables of the environment (FR-030).
- The connection is made under the instance's webhook outbound policy (`[security] EGRESS_MODE`, `ALLOWED_HOST_LIST`), enforced when connecting, so redirects and DNS changes are covered (FR-035).
- Any `2xx` answer means "received". A denied host, connection error, timeout (`[webhook] DELIVER_TIMEOUT`) or other status rejects the deployment with reason `gate_undeliverable` (FR-034).
- The answer's body is ignored; a decision is only accepted through the callback.

## 2. Decision callback (external system → Gitea)

```http
POST /api/v1/repos/{owner}/{repo}/environments/{environment_name}/deployments/{id}/gate
X-Gitea-Gate-Token: <token from the request>
Content-Type: application/json

{"state": "approved", "comment": "CHG-1234 approved"}
```

| Field | Type | Notes |
|---|---|---|
| `state` | `approved` \| `rejected` | Required |
| `comment` | string | Optional; shown on the deployment and stored in the audit entry |

No Gitea account or access token is involved; the token is the only credential.

| Status | When |
|---|---|
| `204` | Decision accepted |
| `403` | Anything else: token missing or wrong, issued for another deployment, already used, past `expires_at`, deployment no longer held, path not matching the token's deployment |
| `422` | Valid token but malformed body; the token stays usable |

- The token is single-use: the first accepted decision is final (FR-033).
- `approved` satisfies only the gate rule; reviewers and the wait timer still apply.
- `rejected` rejects the deployment.
- A refused call that addresses an existing gate is written to the audit log as `actions:environment:deployment:gate:refuse`, without the presented token (FR-032, FR-039).
- No decision by `expires_at` rejects the deployment with reason `gate_timeout` (FR-034).
