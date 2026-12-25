# Contract: External Approval Gate

Second delivery phase (user story 7, FR-029 to FR-033).

## Request sent by Gitea

Sent once per deployment when it starts waiting, after the branch policy passed. Up to three delivery attempts. The destination must be allowed by the instance's outbound restrictions (`[security] EGRESS_MODE`, `[webhook] ALLOWED_HOST_LIST`), checked when the URL is saved and again when it is called.

```http
POST <gate_url>
Content-Type: application/json
X-Gitea-Event: deployment_protection_rule
X-Gitea-Delivery: <uuid>
X-Gitea-Signature: <hex HMAC-SHA256 of the body with the environment's gate secret>
X-Gitea-Deployment-Gate-Token: <single-use credential>
```

```json
{
  "action": "requested",
  "deployment_id": 301,
  "deployment_callback_url": "https://gitea.example/api/v1/actions/deployment_gates/301",
  "environment": "production",
  "environment_level": "repository",
  "run_id": 77,
  "run_attempt": 1,
  "run_url": "https://gitea.example/org/repo/actions/runs/77",
  "repository": {"id": 5, "full_name": "org/repo"},
  "sha": "0123abcd...",
  "ref": "refs/heads/main",
  "sender": {"id": 2, "login": "dana"}
}
```

- `X-Gitea-Signature` is present only when a gate secret is configured; it lets the receiver verify the sender.
- The body contains no repository or environment secret. The credential travels only in its header.
- The receiver's response body is ignored and not stored. Any 2xx counts as delivered.

## Decision sent to Gitea

```http
POST /api/v1/actions/deployment_gates/{deployment_id}
Content-Type: application/json
X-Gitea-Deployment-Gate-Token: <the credential from the request>
```

```json
{"state": "approved", "comment": "CHG-1234"}
```

| Field | Values |
|-------|--------|
| `state` | `approved` or `rejected`, required |
| `comment` | optional text, stored with the decision |

No user token is needed or looked at.

| Response | When |
|----------|------|
| 204 | first valid decision; `approved` satisfies the gate for this deployment only, `rejected` ends the deployment as rejected |
| 401 | everything else: missing, unknown, already used or void credential, credential of another deployment, deployment not waiting. One uniform response; the deployment is unchanged |
| 422 | valid credential, invalid `state`; the credential stays usable |

## Guarantees

- The credential is 256 random bits; only its hash is stored.
- It is consumed by the first valid decision and becomes void when the deployment is released, rejected, cancelled, expired or released by break-glass.
- Knowing the run or deployment ID is never enough (FR-031).
- A refused attempt that names a waiting deployment is recorded in the audit log without the submitted credential (FR-032).
- A gate that cannot be reached or never answers never releases the deployment; the run page shows the delivery state and HTTP status only (FR-033).
