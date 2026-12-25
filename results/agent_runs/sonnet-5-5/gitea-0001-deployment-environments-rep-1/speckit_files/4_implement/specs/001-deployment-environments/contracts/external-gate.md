# External gate contract

## Notification (Gitea → external system)
`POST <gate_url>`, `Content-Type: application/json`, one attempt, 10 s timeout, sent through the webhook egress policy.
```json
{
  "deployment_id": 123,
  "run_url": "https://gitea.example/o/r/actions/runs/45",
  "repository": "o/r",
  "environment": "production",
  "commit_sha": "…",
  "ref": "refs/heads/main",
  "actor": "dana",
  "decision_url": "https://gitea.example/api/actions/gate/123/decision",
  "credential": "<single-use token>",
  "expires_at": "2026-12-25T10:00:00Z"
}
```

## Decision (external system → Gitea)
`POST /api/actions/gate/{deployment_id}/decision` with `Authorization: Bearer <credential>` and body `{"decision": "approved" | "rejected", "comment": "…"}`.

- The credential is bound to one deployment, expires after 24 h, and is consumed by the first valid decision.
- Missing, wrong, other-run, expired, or already used credentials, and unknown deployments, all return the same `404`. Each is recorded as a failed gate attempt where a deployment exists, with the credential never logged.
- A valid decision returns `204`. `approved` satisfies only the gate rule. Reviewers, the timer and the branch policy still apply. `rejected` ends the deployment as rejected.
- Failures to send are recorded as a gate result and shown on the run page. An admin can resend, which issues a new credential and invalidates the old one.
