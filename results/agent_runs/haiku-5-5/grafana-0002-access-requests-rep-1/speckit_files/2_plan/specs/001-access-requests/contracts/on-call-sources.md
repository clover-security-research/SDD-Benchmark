# Contract: On-call Sources

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-07)

An on-call source answers one question: is this requester on call for this policy's home right now? The answer is a list of emails. A request auto-approves only when the requester's email is in that list (FR-029, FR-030).

## Common behaviour

- Each check is cached for `oncall_cache_ttl` (default 30 seconds) per policy and requester email (FR-031).
- Timeout: 5 seconds per upstream call (default; configurable in code).
- Any error, timeout, non-2xx response, or unparseable answer → the request stays `pending` for human approvers. The failure increments `grafana_access_requests_oncall_errors_total{source}` and is logged with source `accessrequests` (FR-031).
- The on-call check happens at request submission. A request is approved immediately when eligible and the grant is applied (FR-029).
- Requester email comes from the Grafana user record. A requester without a verified email cannot be matched; the request stays pending (spec assumptions).
- Secrets (API keys, header values) are encrypted at rest and never returned after save (FR-032).

## Provider: `grafana_irm`

- Uses the IRM plugin's on-call data for the policy's home. Configuration: none beyond the policy. Requires the IRM integration to be available; if not, the source is reported as unavailable and requests stay pending.
- Answer: list of emails of the currently on-call users for the home's schedule.

## Provider: `pagerduty`

- Configuration: `apiKey` (secret), `scheduleId` (string).
- Upstream call: PagerDuty REST `GET /oncalls` filtered by schedule. Uses the API token in the `Authorization` header.
- Answer: user emails from the on-call entries.

## Provider: `opsgenie_us` / `opsgenie_eu`

- Region fixes the base URL: US and EU endpoints are separate (FR-030).
- Configuration: `apiKey` (secret), `scheduleIdentifier` (string).
- Upstream call: Opsgenie on-call endpoint for the schedule, authenticated with `GenieKey`.
- Answer: user emails from the on-call participants.

## Provider: `http_json` (custom)

- Configuration:
  - `endpoint`: HTTP or HTTPS URL. Private and link-local targets are refused by default, using the repo's existing outbound request guard (research.md V-6).
  - `headers`: optional key-value pairs; values are secrets.
  - `jsonPath`: path that selects emails from the response, for example `$.oncall[*].email`.
- Upstream call: `GET` (or `POST` when configured) to `endpoint` with headers.
- Answer: the response must be JSON. Emails are selected by `jsonPath`. Non-JSON or no matching path → treated as unusable (pending).

## Create, update and test

### `PUT /api/access-requests/oncall-sources`

```json
{
  "uid": "oncall-uid",
  "name": "Payments on-call",
  "provider": "http_json",
  "endpoint": "https://oncall.example.internal/api/current",
  "jsonPath": "$.oncall[*].email",
  "secureSettings": { "headers": { "Authorization": "Bearer …" } }
}
```

- `secureSettings` is write-only. Responses return a `secureFieldsSet` list of field names, never values.
- Validation: `provider` valid; `endpoint` valid URL for `http_json`; `jsonPath` syntax valid; required settings present for the provider.

### `POST /api/access-requests/oncall-sources/{uid}/test`

Runs the check without caching and returns the upstream status, the response body (truncated to 4 KB, secrets redacted), and the emails selected by the path (US5 scenario 4, FR-032). Test failures are returned as `200` with the upstream status, not as Grafana errors.

## Removal

A source referenced by any policy cannot be deleted. The API returns `409` with the referencing policy UIDs (spec edge case: source removed while a request is being processed; processing re-reads the policy and treats a missing source as pending).

## Metrics and logs

- `grafana_access_requests_oncall_checks_total{source, result}` where `result` ∈ `on_call`, `not_on_call`, `error`, `cache_hit`.
- `grafana_access_requests_oncall_errors_total{source}`.
- Logs contain the source provider and the error class. They never contain secrets, full response bodies, or the requester's email at info level.

## Security

- Outbound calls use the Grafana HTTP client with timeouts. No shell execution.
- The `jsonPath` expression is evaluated with a path library, not `eval`.
- Responses are size-limited before parsing.
