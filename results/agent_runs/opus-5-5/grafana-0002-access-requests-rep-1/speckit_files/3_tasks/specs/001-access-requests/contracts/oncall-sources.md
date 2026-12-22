# Contract: On-call sources

**Covers**: FR-030–FR-035, Story 3 · **Code**: `pkg/services/accessrequests/oncall/` · **Research**: [../research.md](../research.md) R12

## `OnCallSource` (policy JSON)

```jsonc
// Grafana IRM
{ "type": "irm", "scheduleId": "SBM7DV7BKFUYU", "secure": { "apiToken": "…" } }

// PagerDuty
{ "type": "pagerduty", "scheduleId": "PABC123", "secure": { "apiKey": "…" } }

// Opsgenie
{ "type": "opsgenie", "region": "us" | "eu", "scheduleId": "4a2c…", "secure": { "apiKey": "…" } }

// Custom HTTP(S)
{ "type": "custom", "url": "https://rota.halvorsen.internal/api/oncall/payments",
  "method": "GET" | "POST", "body": "…" /* POST only, ≤ 4 KB */,
  "headerNames": ["Authorization"], "secure": { "headers.Authorization": "Bearer …" },
  "emailsSelector": "data.primary[].email" /* JMESPath */ }
```

On read, `secure` is replaced by `"secureFieldsSet": { "apiKey": true }`. On write, a missing key keeps the stored value, `""` clears it.

## Provider calls

| Type | Request | Emails extracted from |
|---|---|---|
| `irm` | `GET {irmApiUrl}/api/v1/schedules/{scheduleId}/` then `GET {irmApiUrl}/api/v1/users/{id}/` for each `on_call_now` (max 20), header `Authorization: {apiToken}`. `irmApiUrl` comes from the `grafana-irm-app` plugin settings; unavailable if the plugin is not enabled | `users[].email` |
| `pagerduty` | `GET https://api.pagerduty.com/oncalls?schedule_ids[]={id}&include[]=users&earliest=true`, `Authorization: Token token={apiKey}`, `Accept: application/vnd.pagerduty+json;version=2` | `oncalls[].user.email` |
| `opsgenie` | `GET https://api.opsgenie.com/v2/schedules/{id}/on-calls?flat=true` (`api.eu.opsgenie.com` for `eu`), `Authorization: GenieKey {apiKey}` | `data.onCallRecipients[]` |
| `custom` | configured method/URL/headers/body | JMESPath `emailsSelector`; result must be a string or array of strings |

## Guarantees

- **Timeout**: whole lookup (including IRM fan-out) ≤ 5s (FR-032).
- **Response size**: read at most 1 MB; anything larger → error. Test source shows ≤ 64 KB as plain text (FR-034).
- **Destinations** (FR-033): every connection goes through a dialer that refuses loopback, link-local (incl. `169.254.169.254`, `fd00:ec2::254`), RFC 1918 / ULA private, CGNAT, unspecified and multicast IPs *after DNS resolution*, unless the host or CIDR is listed in `[access_requests] oncall_allowed_destinations`. `custom` URLs must additionally match that list (default empty → custom sources unavailable). Max 3 redirects, each re-checked by the dialer. Schemes `http`/`https` only.
- **Matching** (FR-031): case-insensitive comparison of extracted emails with the requester's Grafana account email; only when that email is trusted (verified, or the user is managed by an external auth provider). Otherwise → normal approval.
- **Caching**: per policy+source, TTL `oncall_cache_ttl` (default 30s); errors are not cached.
- **Failure** (FR-032, Story 3.3): any error/timeout → request stays pending, `oncallStatus = "unavailable"`, requester informed in the response and in-app, `grafana_access_requests_oncall_lookup_errors_total{source}` incremented; error logged without the response body or secrets.
- **Elevation to Admin** (FR-016): never auto-approved unless the policy's org-admin-only `allowAdminElevationByOnCall` is `true`.
- **Recording**: auto-approval writes a decision with `actor_kind = "oncall"`, `channel = "oncall"`, displayed as "On-call schedule".
