# Contract: Configuration, Feature Toggle, RBAC and Metrics

## Feature toggle

`pkg/services/featuremgmt/registry.go`:

| Field | Value |
|-------|-------|
| Name | `workloadIdentity` |
| Description | Exchange external OIDC workload identity tokens for short-lived service account tokens |
| Stage | `FeatureStageExperimental` (→ `PublicPreview` in 13.2, → `GA` in 13.4) |
| Owner | `identityAccessTeam` |
| Expression | `"false"` |
| Generate | `LegacyGo: true, LegacyFrontend: true` |

Regenerate with `make gen-feature-toggles`.

## `[workload_identity]` ini section (`conf/defaults.ini`, `conf/sample.ini`)

| Key | Default | Validation |
|-----|---------|-----------|
| `enabled` | `false` | Both this and the toggle must be on (FR-001) |
| `max_token_lifetime` | `12h` | 1m ≤ v ≤ 24h |
| `default_policy_max_lifetime` | `1h` | ≤ `max_token_lifetime` |
| `key_cache_ttl` | `15m` | 1m ≤ v ≤ 24h |
| `exchange_rate_limit` | `600` | per minute per issuer+subject; ≥ 1 |
| `unverified_rate_limit` | `60` | per minute per client address; ≥ 1 |
| `check_issuer_rate_limit` | `10` | per minute per user |
| `history_size` | `500` | 10 ≤ v ≤ 10000 |
| `revocation_refresh_interval` | `15s` | 1s ≤ v ≤ 45s (keeps FR-030's 60 s bound) |
| `allowed_hosts` | (empty) | comma-separated hostnames / `*.suffix` permitted even if they resolve to private/loopback addresses (e.g. `kubernetes.default.svc`, `*.halvorsen.internal`) |
| `allowed_cidrs` | (empty) | comma-separated CIDRs permitted (e.g. `10.20.0.0/16`) |
| `denied_hosts` | (empty) | always denied; wins over allow |
| `denied_cidrs` | (empty) | always denied; link-local and metadata addresses are denied regardless unless explicitly listed in `allowed_cidrs` |
| `allow_insecure_hosts` | (empty) | hosts allowed over `http://` (loopback/in-cluster only) |
| `fetch_timeout` | `10s` | ≤ 30s |

Parsed in `pkg/setting/setting_workload_identity.go` into `cfg.WorkloadIdentity`.

## RBAC

No new actions (research R-3). Route permissions are listed in [management-api.md](./management-api.md). The exchange endpoint is anonymous.

## Metrics

| Name | Type | Labels |
|------|------|--------|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind`, `outcome` (`success`\|`failure`\|`rate_limited`), `reason` (failure category or `none`) |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `issuer_kind`, `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind`, `category` |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` |

`issuer_kind` is `unknown` when no policy is attributable. No URL, subject, org or SA labels.

## Usage stats

Report counts of policies per issuer kind and of orgs with the feature switched off via the existing usage-stats registry (aggregate only).
