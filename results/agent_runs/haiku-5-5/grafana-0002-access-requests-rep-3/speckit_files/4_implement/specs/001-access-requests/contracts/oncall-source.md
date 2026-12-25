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

## Implementation decisions

Recorded while implementing T075 to T086 in `pkg/services/accessrequest/oncall/`, `pkg/services/accessrequest/oncall_lookup.go`, `pkg/services/accessrequest/oncall_sources.go` and `pkg/api/accessrequest_policy.go`. No reviewer was available, so these are my calls and can be changed in review.

- **IRM deferred (T080).** No Grafana IRM on-call interface exists in OSS `pkg/` (research R-8). `irm.go` is not written. A save with kind `irm` is refused with a validation error (400), and the `source` label keeps the three v1 kinds.
- **On-call approval does not go through `Service.Decide`.** `Decide` needs an authorised user, and an on-call decision has none. `approveOnCall` moves the request `pending` to `approved` with `decided_by_user_id` NULL and `decided_channel` `oncall`, inserts a `Decision` row with a NULL decider, and then applies the grant. The same conditional `WHERE state='pending'` transition is used. `Decide` still refuses channel `oncall` (400), so a human cannot record an on-call decision.
- **On-call runs once per new request, after the request row is written** and before approver notifications. A request approved by on-call sends no approver email and no Slack card. The requester gets the decision email. Duplicate pending requests return early and do not look up on-call again.
- **Lookup failures** (missing source row, decrypt or build error, transport error, non-2xx, oversize, unexpected shape) record `oncall_error` with the source kind and a short reason, count `result="error"`, and route the request normally. They never approve.
- **Not on call** records `oncall_decision` with `result="not_on_call"`. An empty requester email is not on call and makes no call.
- **PagerDuty** (`pagerduty.go`): config is exactly one of `scheduleId` or `escalationPolicyId`. Listing uses `GET /oncalls`, which does not include email addresses, so each distinct on-call user is then read with `GET /users/{id}`. More than 25 distinct users on call at once is an error, so the check fails closed. Auth is `Authorization: Token token=...`.
- **Opsgenie** (`opsgenie.go`): config is `scheduleIdentifier`, `identifierType` (`name` or `id`) and `region` (`us` or `eu`). It reads `GET /v2/schedules/{id}/on-calls?flat=true` and matches `onCallRecipients`. The base URL is fixed per region. Auth is `Authorization: GenieKey ...`.
- **Custom** (`custom.go`): config is `url`, `method` (`GET` or `POST`), `emailsJsonPath` (dotted key names; empty means the response is the array) and optional `authHeader`. The response must be a JSON array of strings at that path, or the answer is an error. A secret is sent only in `authHeader`, and `authHeader` is refused for `Host`, `Content-Length`, `Transfer-Encoding` and `Connection`.
- **Outbound rules (FR-031).** The client comes from the shared `httpclient.Provider` (`oncall.NewClient`), so the data source egress validator applies to every call (a no-op in OSS). Each lookup or test runs under a 5 second context deadline and a 5 second client timeout, and covers all requests it makes. Responses are read with `io.LimitReader` at 64 KiB, and a larger answer is an error (`ErrResponseTooLarge`). Redirects are followed up to 3 times and only to the same `host:port`. Transport errors are returned as fixed messages, so a URL that carries a credential is never logged or shown.
- **Save-time and call-time checks.** `ParseConfig` runs on save and refuses non-https URLs, URLs with `localhost`, loopback, private, link-local or unspecified literals, unknown fields and missing fields. `Build` runs on each cache miss and checks the scheme and required fields only. **Known gap:** a public hostname that resolves to a private address is not caught by the literal check. The shared provider's egress validator is the place for that, and it is a no-op in OSS. Security review (T126) should confirm this.
- **Cache (FR-028).** Only successful answers are cached, keyed by `(policyId, normalised email)`, for 30 seconds. A failed lookup is not cached. The source is built on a miss, so a cache hit does not decrypt the credential. Changing a policy's source can serve the old answer for up to 30 seconds. Concurrent misses for the same key may each call the source.
- **Metrics.** `grafana_access_requests_oncall_lookups_total{source,result}` is incremented once per lookup. `result` is `on_call`, `not_on_call` or `error`. `source` is the stored kind, or `unknown` when the row is missing. No identifiers are labels.
- **Secrets (FR-030).** A credential is encrypted with `secrets.Service` (`WithoutScope()`) into `OnCallSource.secret_encrypted`. The API returns `hasSecret` and never the value. An update with an empty `secret` keeps the stored one. A change of kind drops the stored one, so a credential for one service is never sent to another. A custom source with no `authHeader` drops it too. The test route redacts the stored credential from the body it returns.
- **Authorisation.** Create, update and test are org admin only. The list is org admin, or a policy admin who passes `homeType` and `homeUid` (`folder`, `datasource` or `team`) and holds Admin on that home directly. The contract names PA without saying how the home is given, so the query parameters are my choice. Other callers get 403 with `not_policy_admin` or `not_org_admin`.
- **Test route response.** `POST /oncall-sources/{id}/test` returns 200 with `{status, body, error}`. A transport failure is reported in `error`, not as 503, so the administrator sees the reason. The body is truncated to 64 KiB and has the credential removed.
- **Validation.** Name is required, trimmed, at most 100 characters, and unique within the org (checked in the service). Kind must be `pagerduty`, `opsgenie` or `custom`. The secret is at most 4096 bytes. The config must be a JSON object with no unknown fields. Violations are 400 with the `invalid access request input` prefix.
- **No DELETE route.** The contract names none, so the store's delete method is not exposed.
- **Wiring.** `ProvideService` takes `secrets.Service` and `httpclient.Provider`. `pkg/server/bootstrap/wire/wire_gen.go` was regenerated with the repo's `pkg/build/wire` generator (the same command as `make gen-go`), and the diff is limited to the two new arguments.

Recorded while implementing T087 (frontend, US5). `Policy/OnCallSourceForm.tsx` is the on-call source form and `api/api.ts` holds its RTK Query endpoints.

- **Org admin only.** Create, edit and test are org admin only, as the backend requires. The form renders nothing for anyone else (`contextSrv.hasRole('Admin')`), and the list endpoint is not used here.
- **Kinds offered.** PagerDuty, Opsgenie and Custom. IRM is not offered, because a save with that kind is a 400.
- **Secret is write-only.** The secret field is a password input and is always empty, even on edit. A saved source with a stored credential shows "A secret is stored. Leave blank to keep it." The secret is left out of the request body when the field is blank, so an update keeps the stored value.
- **Secret shown only where used.** PagerDuty and Opsgenie always show it. Custom shows it only once an auth header name is set, because the backend refuses a secret for a custom source without one.
- **Test button.** It shows on saved sources only, since the test route needs an id. The result shows `Status: <n>` and the body in a preformatted block. A transport failure from the source is shown as an error, not as a status, because the route reports it in `error`.
- **Help text outside the field.** The PagerDuty and Custom help lines are separate text, not `Field` descriptions, so each field keeps its bare label for queries and assistive technology.
