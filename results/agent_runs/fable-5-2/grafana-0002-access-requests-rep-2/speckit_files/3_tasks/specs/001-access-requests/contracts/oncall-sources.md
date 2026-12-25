# Contract: On-call sources

**Feature**: [../spec.md](../spec.md) (User Story 3, FR-040 to FR-044) | **Research**: [../research.md](../research.md#r13-on-call-sources-and-outbound-calls)

An on-call source answers one question for a policy: which email addresses are on call right now. Every source implements the same internal interface, `OnCallEmails(ctx, policy) ([]string, error)`, and all of them call out through the guarded client described below.

## Source types

| `type` | Destination | Configuration | Secret | Emails taken from |
|--------|-------------|---------------|--------|-------------------|
| `pagerduty` | `api.pagerduty.com` (fixed) | `scheduleId` | `onCallToken` (API key) | Users currently on call for the schedule |
| `opsgenie_us` | `api.opsgenie.com` (fixed) | `scheduleId` | `onCallToken` | Current on-call participants of the schedule |
| `opsgenie_eu` | `api.eu.opsgenie.com` (fixed) | `scheduleId` | `onCallToken` | As above |
| `grafana_irm` | `[access_requests] irm_api_url` (operator-set) | `scheduleId` | `onCallToken` | Users currently on call for the schedule |
| `custom` | `url` on the policy | `url`, `emailsPath`, `headerNames[]` | `onCallToken` (sent as `Authorization: Bearer`), `onCallHeader.<name>` | `emailsPath` applied to the JSON response |

The exact provider paths and response fields are taken from each provider's current API documentation during implementation and pinned by recorded-response tests.

### Custom endpoint

- Request: `GET {url}` with `Accept: application/json`, the configured headers and nothing else. No request body, no user data, no request identifiers.
- Response: status 2xx, JSON, at most 1 MiB.
- `emailsPath`: a JSONPath expression that must yield a string or a list of strings, for example `$.oncall[*].email`. Anything else is a failure.

## Outbound call rules (all types)

| Rule | Value |
|------|-------|
| Scheme | `https`; `http` only for an origin the operator has allow-listed |
| Address check | On the address actually connected to, at connection time, for every connection |
| Refused unless allow-listed | Loopback; private ranges; link-local (includes cloud metadata addresses); `100.64.0.0/10`; unspecified; multicast; IPv6 unique-local and link-local; IPv4-mapped forms; the server's own addresses |
| Allow-list | `[access_requests] oncall_allowed_endpoints`: hosts, `host:port`, CIDRs |
| Redirects | At most 3; each checked the same way; secrets and custom headers dropped when the host changes |
| Proxy | Environment proxy settings are not used |
| Timeout | 5 seconds for the whole call |
| Response size | 1 MiB; larger is a failure |

A `custom` URL outside the rules is refused when the policy is saved and when it is tested, with no call made (FR-043). The rules are enforced again at every lookup, so a host that later resolves somewhere else is refused then.

## Matching a requester

A requester is on call if all of these hold (FR-041):

1. The source's list contains the requester's email address, compared case-insensitively.
2. That address is verified for the requester: verified through Grafana's email verification, or supplied by an identity provider for an account whose profile the user cannot edit.
3. No other user on the instance has that string as email or as login.

Then the request is approved at once and recorded as decided by "On-call schedule" with channel `oncall`. The policy's allowed kinds and durations and the elevation rule still apply (FR-040, FR-013). An on-call approval satisfies a policy that requires two approvals.

## Failure

Timeout, refused address, connection error, non-2xx status, oversize body, invalid JSON, or a path that does not yield strings: no automatic approval. The request goes to the human approvers, the request's timeline gets `oncall_check_failed` with a fixed reason code, the policy's status records the failure for its managers, and `grafana_access_requests_oncall_lookup_failures_total{source_type}` is incremented (FR-042).

## Caching

Answers are reused for `[access_requests] oncall_cache_ttl` (default and maximum 30 seconds), keyed by policy and policy version. Failures are not cached.

## Secrets

- Stored as secure values on the policy; never returned, never logged, never placed in error messages or in `responseSample`.
- Bound to `type` and `url`. Changing either requires entering the secrets again; otherwise they are removed and the source is treated as unconfigured until they are supplied (FR-034).

## Test source

`POST /api/access-requests/policies/{homeKind}/{homeUid}/test-oncall` — see [http-api.md](./http-api.md#post-policieshomekindhomeuidtest-oncall). Same rules as a real lookup, bypasses the cache, 5 calls per minute per user and policy (FR-044).
