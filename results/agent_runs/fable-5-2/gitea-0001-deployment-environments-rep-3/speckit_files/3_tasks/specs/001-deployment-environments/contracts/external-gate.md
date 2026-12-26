# Contract: External Gate

## Request sent by Gitea

Sent once per deployment when it reaches an environment that has a gate and its branch policy is satisfied.

```text
POST {gate address}
Content-Type: application/json
X-Gitea-Event: deployment_protection_rule
X-Gitea-Delivery: {gate request id}
X-Gitea-Signature: {hex HMAC-SHA256 of the raw body, keyed with the environment's gate signing secret}
```

```json
{
  "delivery_id": 42,
  "sent_at": "2026-12-25T10:00:00Z",
  "expires_at": "2027-01-24T10:00:00Z",
  "deployment": {"id": 1007, "environment": "production", "sha": "…", "ref": "refs/heads/main"},
  "run": {"id": 311, "attempt": 1, "job": "deploy", "workflow": "release.yml", "html_url": "…"},
  "repository": {"id": 5, "full_name": "acme/shop", "html_url": "…"},
  "triggered_by": {"id": 9, "login": "dana"},
  "callback_url": "https://gitea.example/api/v1/repos/acme/shop/actions/runs/311/deployment_protection_rule",
  "callback_token": "…64 hex characters…"
}
```

- The body contains no secret or variable values.
- The address must be `http` or `https` and permitted by the instance's outbound policy for webhooks (`[security] EGRESS_MODE`, `ALLOWED_HOST_LIST`). It is checked when saved and again when connecting. A refused address sends nothing and is reported as a failed delivery.
- Redirects are not followed. Any 2xx status counts as delivered. The response body is discarded; configurers see only "delivered" or "failed".
- Failed deliveries are retried with increasing delay until the gate's waiting period ends. A retry carries the same delivery ID and credential.
- An undelivered or unanswered gate never releases a deployment; at `expires_at` the deployment fails.

## Decision reported to Gitea

```text
POST /api/v1/repos/{owner}/{repo}/actions/runs/{run}/deployment_protection_rule
X-Gitea-Gate-Token: {callback_token}
Content-Type: application/json

{"state": "approved" | "rejected", "comment": "optional text"}
```

| Outcome | Status | Effect |
|---------|--------|--------|
| Credential matches a gate request of a deployment of this run that is still awaiting a decision and has not expired | 204 | Decision recorded and final; credential consumed |
| Body invalid, credential valid | 422 | Nothing recorded; credential still usable |
| Credential missing, unknown, for another run, already used, or expired | 403 | Nothing recorded; attempt audited |

- The header is the only accepted authorisation. Cookies, access tokens and workflow tokens are ignored on this route, and there is no `GET` form of it.
- `approved` satisfies the gate; the job proceeds once every other rule is satisfied. `rejected` fails the deployment.
- Refused attempts are audited with the origin address and reason, at most once per deployment, origin and minute.
