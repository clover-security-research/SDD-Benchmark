# Contract: Feature toggle, instance settings and frontend settings

**Covers**: FR-049, FR-050 · **Research**: [../research.md](../research.md) R15

## Feature toggle

`accessRequests` in `pkg/services/featuremgmt/registry.go` — stage experimental, owner `identityAccessTeam`, generated for Go and React (`make gen-feature-toggles`).

## Instance settings — `[access_requests]` in `conf/defaults.ini` and `conf/sample.ini`

| Key | Type | Default | Rules |
|---|---|---|---|
| `enabled` | bool | `false` | Feature is on only when toggle **and** this are true |
| `max_grant_duration` | duration | `8h` | Clamped to `24h`; startup warning if higher |
| `sweep_interval` | duration | `60s` | Min `10s`, max `60s` (keeps the 2-minute revert guarantee) |
| `cross_org_requests` | bool | `true` | FR-007; only meaningful on multi-org instances |
| `oncall_cache_ttl` | duration | `30s` | `0` disables caching; max `5m` |
| `oncall_allowed_destinations` | string list (space/comma separated hostnames, `*.domain`, or CIDRs) | empty | FR-033; empty = custom on-call sources unavailable and private ranges refused |
| `slack_app_signing_secret` | string (secret) | empty | Grafana Slack app signing secret (research R11) |
| `pending_request_ttl` | duration | `168h` | 7-day auto-cancel (FR-005) |
| `max_pending_per_user` | int | `20` | FR-048 |

Parsed in `pkg/setting/setting_access_requests.go` into `cfg.AccessRequests` (struct `AccessRequestsSettings`). Environment overrides follow the standard `GF_ACCESS_REQUESTS_<KEY>` form.

## Org settings

Stored in `access_request_org_settings` (see data model) and managed via `/api/access-requests/settings`: `enabled` (default `true`), `elevationEnabled` (default `true`).

## Frontend settings (`config.accessRequests` in `@grafana/runtime`)

Added to `pkg/api/dtos/frontend_settings.go` and `packages/grafana-runtime/src/config.ts` (type in `packages/grafana-data/src/types/config.ts`):

```ts
accessRequests?: {
  enabled: boolean;                    // toggle && instance enabled && org enabled
  elevationEnabled: boolean;           // org setting
  crossOrgRequests: boolean;
  datasourceRequestsSupported: boolean; // research R4
  maxGrantDurationSeconds: number;
};
```
