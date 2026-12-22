# Contract: On-call Sources

See research R-14 for the reasoning behind this contract.

## Go interface (`pkg/services/accessrequest/oncall`)

```go
type Source interface {
    // OnCallEmails returns the lowercase emails currently on call.
    OnCallEmails(ctx context.Context) (map[string]struct{}, error)
}
```

Answers are cached per policy UID for `oncall_cache_ttl`, and the lookup times out after 3s. Any error falls back to human approval, increments `grafana_access_requests_oncall_lookup_errors_total{source}` and is logged on `accessrequests.audit`.

## Policy settings per type

| Type | `settings` (plain) | `secureSettings` (encrypted, write-only) | Upstream call |
|------|--------------------|------------------------------------------|---------------|
| `irm` | `scheduleIds: string[]` | none | Plugin resource call to `grafana-irm-app` (schedules' current on-call users) |
| `pagerduty` | `scheduleIds: string[]` | `apiKey` | `GET https://api.pagerduty.com/oncalls?schedule_ids[]=…&include[]=users&earliest=true`, header `Authorization: Token token=<apiKey>` |
| `opsgenie` | `scheduleIds: string[]`, `region: "us" \| "eu"` | `apiKey` | `GET https://api[.eu].opsgenie.com/v2/schedules/{id}/on-calls?flat=true`, header `Authorization: GenieKey <apiKey>` |
| `custom` | `url` (https), `jsonPath`, `headerNames: string[]` | `headers: {name: value}` | `GET <url>`, then `jsonPath` must select an array of strings (emails) |

## Egress rules (FR-047)

These apply to `custom` and, as defence in depth, to the other HTTP types:

- `https` scheme only, including every redirect (at most 3 redirects).
- The dial-time IP check refuses loopback, link-local (including `169.254.169.254` and `fd00:ec2::254`), RFC 1918, ULA, CGNAT, unspecified and multicast addresses, unless the address matches `[access_requests] oncall_egress_allowlist`.
- 3s total timeout and a 1 MiB response cap.

## Matching (FR-044, FR-045)

The request is auto-approved when all of these hold:
- the policy has an on-call source;
- `kind ∈ oncall_auto_approve_kinds`;
- the request is not `role_elevation` to `Admin`;
- the requester's email is trusted (verified, or managed by the IdP);
- that email, lowercased, is in the source's set.

The decision row has `actor_user_id=NULL` and `channel=oncall`, and it is displayed as "On-call schedule".
