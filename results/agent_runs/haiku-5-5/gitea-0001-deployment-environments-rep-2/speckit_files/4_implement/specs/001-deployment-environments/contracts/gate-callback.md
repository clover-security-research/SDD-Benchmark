# Contract: External Gate and Callback (1.29)

**Feature**: [spec.md](../spec.md) | **Decisions**: D12, D13 in [research.md](../research.md)

## Outbound gate request

Sent once when a deployment enters `awaiting_approval` on an environment that has a gate URL
(FR-028). The gate URL host must match `[webhook] ALLOWED_HOST_LIST` (FR-032, D12).

- Method: `POST`
- Header: `Authorization: Bearer <gate credential>` (the credential is shown once when set,
  FR-027)
- Header: `Content-Type: application/json`
- Timeout: 10 seconds. No automatic retry; the admin or reviewer re-sends (FR-033).

Body:

```json
{
  "deployment_id": 5,
  "run_id": 11,
  "repository": "owner/repo",
  "environment": "production",
  "commit_sha": "3f1b738f09...",
  "actor": "dana"
}
```

A non-2xx response, a timeout, or a refused host is recorded as `request_failed` in
`action_gate_result` and in the audit log. The run stays `awaiting_approval`.

## Inbound callback

`POST /-/deployments/callback` (FR-029). Registered on the instance web router, not under a
repository, because the external system does not know Gitea's repository paths.

Headers:
- `Authorization: Bearer <gate credential>` — compared with the stored credential of the
  environment that owns the deployment, using constant-time comparison (D13).

Body (form or JSON):

| Field | Required | Values |
| --- | --- | --- |
| `deployment_id` | yes | Positive integer |
| `decision` | yes | `approved` or `rejected` |

Responses:
- 204 accepted. The deployment moves to `released` (approved) or `rejected`. Repeating an
  identical callback returns 204 and changes nothing (FR-031).
- 401 credential missing or wrong. The run is unchanged (FR-030).
- 404 unknown deployment.
- 409 deployment is not `awaiting_approval` on an external gate, or the decision is unknown
  (FR-031). The run is unchanged.

Behaviour on success: the gate is passed. The deployment still waits for its approvals and
timer if those rules are not yet satisfied (spec US7 scenario 2). Within 10 seconds of arrival
(SC-010), the state is re-evaluated through the same function as approvals (D7).

Credential setup: `PUT /repos/{owner}/{repo}/environments/{name}/gate` with body
`{"url": "...", "credential": "..."}` (repository admin). The response never echoes the
credential (FR-027). A second `PUT` rotates it.
