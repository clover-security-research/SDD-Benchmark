# Contract: On-call Sources

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-8

Interface used by the access request service. Each implementation answers one question: is this email on call right now?

```go
// Package oncall (pkg/services/accessrequest/oncall)
type Source interface {
    // OnCall reports whether email is on call now. Any error or unexpected response shape
    // is returned as an error, which the caller treats as "not on call" (FR-027).
    OnCall(ctx context.Context, email string) (bool, error)
    // Test returns the status and the body from the source for administrators (FR-029).
    Test(ctx context.Context) (TestResult, error)
}

type TestResult struct {
    Status int
    Body   string // truncated to the response size limit; shown to OA only
}
```

Caching: results are cached per policy for 30 seconds (FR-028, US5 scenario 4). Cache key is `(policyID, email)`. A cache hit may be up to 30 seconds old (Assumptions).

## Source kinds

| Kind | Config (non-secret) | Secret | Call |
|---|---|---|---|
| `irm` | schedule ID(s) | none (internal) | Grafana IRM schedule on-call list through its service interface (VERIFY availability in OSS). |
| `pagerduty` | schedule or escalation policy ID | REST API token (encrypted) | PagerDuty REST API on-call listing for now. Match email case-insensitively. |
| `opsgenie` | schedule name or ID, region | API key (encrypted) | Opsgenie REST API on-call listing. Match email case-insensitively. |
| `custom` | endpoint URL, method, `emailsJsonPath`, optional header name | Optional auth header value (encrypted) | Configured HTTP call. The response is parsed for an email list at `emailsJsonPath` (US5 scenario 6). |

## Outbound rules (FR-031)

- Same egress policy as other admin-configured server-side calls (VERIFY-3 in research.md). Requests to disallowed hosts are refused at save time and again at call time.
- Timeout: 5 seconds per call.
- Response size limit: a fixed limit (proposed 64 KiB). Larger responses are an error.
- Redirects are not followed to a different host.
- Auth header and tokens are never logged or returned.

## Response handling

- The custom source expects a JSON array of email strings at `emailsJsonPath`. Any other shape → error, "not on call", recorded (edge case "unexpected shape").
- Email comparison is case-insensitive and trimmed.
- The auto-approval applies only when the requester's email is in that list (US5 scenario 6).

## Recording

- On "on call": approve immediately, `decided_channel = oncall`, decider NULL, timeline event `auto_approved_oncall` (FR-026, FR-014).
- On "not on call": normal routing; timeline event `oncall_decision` with result `not_on_call`.
- On error: normal routing; timeline event `oncall_error` with a short, non-secret reason; metric `grafana_access_requests_oncall_lookups_total{source,result="error"}` (FR-053).

## Admin test flow (US5 scenario 5)

1. Admin enters or updates configuration. Stored secret is write-only.
2. `POST /oncall-sources/{id}/test` runs `Test`.
3. Response shows status and body to OA only. Stored secrets are never echoed.
