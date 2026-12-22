# Contract: On-call sources

Covers FR-024, FR-025, FR-033. Rationale: [research.md R14](../research.md). Configuration lives in
`AccessPolicy.spec.onCall` ([data-model.md §4.1](../data-model.md)).

## Common behaviour

- Lookup is triggered once when a request is created for a home whose effective policy has `onCall`
  and the request is within `autoApprove` scope and not cross-org and not Admin elevation.
- Timeout 5 s (context deadline covering DNS, connect, TLS and body). Max response body 1 MiB.
- Result: a set of lower-cased emails. Match = requester's Grafana account email (lower-cased) ∈ set.
- Cache: per `(policy name, policy resourceVersion)`, TTL `oncall_cache_ttl`. Errors are not cached.
- Any error (timeout, non-2xx, parse, empty selector result of the wrong type) → "not on call", metric
  `grafana_access_requests_oncall_lookup_errors_total{source_type}`, timeline event
  `oncallLookupFailed` (no secrets, no body). The request stays pending for humans.
- Outbound requests use `User-Agent: Grafana/<version>` and the SSRF-safe client for `custom` and
  `grafana_irm` URLs.

## Provider requests

| Type | Request | Auth | Email extraction |
|---|---|---|---|
| `grafana_irm` | `GET {url}/api/v1/schedules/{scheduleID}/` then `GET {url}/api/v1/users/{id}/` for `on_call_now[]` | `Authorization: {apiToken}` | `email` of each user |
| `pagerduty` | `GET https://api.pagerduty.com/oncalls?schedule_ids[]={scheduleID}&earliest=true&include[]=users` | `Authorization: Token token={apiToken}` | `oncalls[].user.email` |
| `opsgenie` | `GET https://api{.eu}.opsgenie.com/v2/schedules/{scheduleID}/on-calls?scheduleIdentifierType=id&flat=true` | `Authorization: GenieKey {apiToken}` | `data.onCallRecipients[]` (user names are emails in Opsgenie) |
| `custom` | `{method} {url}` with `secure.headers` | headers | JMESPath `emailSelector` over the JSON body, which must yield `[string]` |

## Custom endpoint expectations (what customers implement)

- HTTPS (HTTP only if the operator sets `oncall_allow_http = true`).
- The host must resolve to a public address unless it is listed in `oncall_allowed_hosts`. Every redirect
  (max 3) is re-validated.
- Responds `2xx` with `application/json` within 5 s.
- Example: body `{"oncall":{"primary":[{"email":"kemal@example.com"}]}}` with selector
  `oncall.primary[].email`.

## Test source (`POST /policies/{name}/test-oncall`)

Response `{ ok, httpStatus, emails[], error }`. The error is a short category
(`timeout`, `blockedAddress`, `httpStatus`, `invalidJSON`, `selectorError`, `selectorNotStringList`,
`tls`), never the body.

## Authorization for configuration

| Type | Who may set it on a folder/team/data source policy |
|---|---|
| any type in org setting `homeAdminOnCallTypes` | Admins of the home and org admins |
| other types (default: `custom`) | org admins only |
| any type on `org-default` | org admins |
