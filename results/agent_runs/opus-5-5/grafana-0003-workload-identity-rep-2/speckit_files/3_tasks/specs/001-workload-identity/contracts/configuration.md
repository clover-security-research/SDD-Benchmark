# Contract: Configuration, Feature Toggle and Metrics

**Requirements**: FR-034, FR-035, FR-036.

## Feature toggle

`workloadIdentity`: registered in `pkg/services/featuremgmt/registry.go` with stage experimental, owner `identityAccessTeam`, default `false`, and Go and React code generation.

## `[workload_identity]` section (`conf/defaults.ini`, `conf/sample.ini`)

This section has nothing to do with `[azure] workload_identity_*` or `[auth.azuread] workload_identity_token_file`, which configure Grafana's **outbound** Azure authentication.

```ini
[workload_identity]
# Allow service accounts to accept OIDC tokens from CI/CD and Kubernetes workloads
# through trust policies. Also requires the workloadIdentity feature toggle.
enabled = false
# Upper bound for any trust policy's max lifetime and for issued tokens.
max_workload_token_lifetime = 12h
# How long issuer discovery documents and key sets are cached.
issuer_cache_ttl = 15m
# Exchanges per minute per verified issuer+subject.
exchange_rate_limit = 600
# Exchanges per minute per client IP address (checked before token verification).
exchange_rate_limit_per_ip = 1200
# Exchange records kept per service account.
history_size = 500
# Allow http:// issuer URLs (development only).
allow_insecure_http_issuers = false
# Extra CIDRs that issuer fetches must never connect to, comma separated.
# Link-local and cloud metadata addresses are always blocked.
blocked_cidrs =
```

| Key | Type | Default | Validation |
|---|---|---|---|
| `enabled` | bool | `false` | — |
| `max_workload_token_lifetime` | duration | `12h` | 1m ≤ v ≤ 24h |
| `issuer_cache_ttl` | duration | `15m` | 1m ≤ v ≤ 24h |
| `exchange_rate_limit` | int | `600` | > 0 |
| `exchange_rate_limit_per_ip` | int | `1200` | > 0 |
| `history_size` | int | `500` | 1 ≤ v ≤ 10000 |
| `allow_insecure_http_issuers` | bool | `false` | — |
| `blocked_cidrs` | CIDR list | empty | each entry must parse |

Like every other setting, these can be overridden with environment variables (`GF_WORKLOAD_IDENTITY_ENABLED=true`, …).

## Frontend settings

`serviceAccountWorkloadIdentityEnabled: boolean` (true when the toggle and `enabled` are both on). This is a new field. The existing `workloadIdentityEnabled` field belongs to Azure.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind`, `outcome` |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `issuer_kind`, `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind`, `reason` |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` |
| `grafana_workload_identity_token_auth_rejections_total` | counter | `reason` |

The label values are fixed enums (listed in [research.md R16](../research.md#r16-metrics-and-logging-fr-035-fr-036)). Issuer URLs, subjects, repositories, service accounts and orgs are never used as labels.

## Logger

The logger name is `workloadidentity`. There is one line per exchange, with `ref`, `outcome`, `reason` and `issuer_kind`. After verification it also has `iss`, `sub`, `sa_uid` and `policy_uid`. Subject tokens and pasted tokens are never logged.
