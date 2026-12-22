# Contract: Instance configuration and feature toggle

Covers FR-036, FR-037, FR-041 and Story 5. Rationale: [research.md R15, R16](../research.md).

## Feature toggle

```ini
[feature_toggles]
accessRequests = true
```

Registered in `pkg/services/featuremgmt/registry.go` (`Stage: experimental`, `Owner: identityAccessTeam`,
`Expression: "false"`, `Generate: {LegacyGo, React}`). With the toggle off, no routes, nav items, kinds or
background services are active, and the existing not-found and permission behaviour is unchanged.

## `[access_requests]` (conf/defaults.ini, conf/sample.ini)

| Key | Type | Default | Validation at start-up |
|---|---|---|---|
| `enabled` | bool | `false` | — |
| `max_grant_duration` | duration | `8h` | > `24h` → capped to `24h`, warning logged (Story 5 #2). ≤ 0 → default |
| `sweep_interval` | duration | `60s` | < `60s` → raised to `60s`, warning (research R9) |
| `allow_cross_org_requests` | bool | `false` | — |
| `oncall_cache_ttl` | duration | `30s` | < 0 → default. `0` disables caching |
| `oncall_allow_http` | bool | `false` | — |
| `oncall_allowed_hosts` | comma list of hosts/CIDRs | empty | invalid entries → start-up error |
| `max_requests_per_hour` | int | `20` | ≥ 1 |
| `max_pending_per_user` | int | `10` | ≥ 1 |

Parsed by `pkg/setting/setting_access_requests.go` into `Cfg.AccessRequests` (`AccessRequestsSettings`
struct). The environment variable override follows the standard form, e.g.
`GF_ACCESS_REQUESTS_ENABLED=true`.

## Effective enablement

`toggle accessRequests` ∧ `[access_requests] enabled` ∧ org `AccessRequestSettings.enabled`
(default true). Role elevation additionally needs org `elevationEnabled`. Cross-org needs
`allow_cross_org_requests` ∧ target org `acceptCrossOrg`.

## Frontend boot data

`config.accessRequests = { enabled: bool, maxGrantDuration: string }` is added to the frontend settings
DTO (`pkg/api/dtos/frontend_settings.go`), only when the toggle is on. Per-org settings come from the
`AccessRequestSettings` kind.
