# Contract: Configuration, Feature Toggle and Metrics

This contract covers FR-019, FR-020, FR-021, FR-032 and FR-033 (research R-05, R-10, R-14 and R-16).

## Feature toggle

| Name | Stage | Owner | Default |
|---|---|---|---|
| `workloadIdentity` | experimental | `identityAccessTeam` | `false` |

The feature is active only when **both** conditions hold:

- the `workloadIdentity` toggle is on;
- `[workload_identity] enabled = true`.

When the feature is inactive:

- the exchange route returns `404`;
- the policy, history and org routes return `404`;
- the authn client is skipped;
- the frontend tabs are hidden.

## `[workload_identity]` section

This section is added to `conf/defaults.ini` and `conf/sample.ini` and parsed by `pkg/setting/setting_workload_identity.go`.

```ini
[workload_identity]
# Master switch (also requires the workloadIdentity feature toggle). Off by default.
enabled = false
# Upper bound for any trust policy's max lifetime. Must be between 1m and 12h.
max_token_lifetime = 12h
# Default max lifetime pre-filled for new policies.
default_token_lifetime = 1h
# How long issuer discovery documents and key sets are cached.
jwks_cache_ttl = 15m
# Minimum interval between forced key refreshes for one issuer (unknown kid).
jwks_min_refresh_interval = 30s
# Refresh interval of the in-memory revocation snapshot. Must be between 5s and 30s,
# so revocation takes effect within 60s.
snapshot_refresh_interval = 15s
# Exchange rate limits (per Grafana instance).
exchange_rate_limit_per_subject = 600
exchange_rate_limit_per_ip = 60
exchange_rate_limit_per_ip_burst = 20
# History entries kept per service account.
history_max_entries = 500
# Comma/space separated host names or CIDRs that issuer fetches may reach even when they
# resolve to private or loopback addresses (e.g. private Kubernetes API servers).
issuer_allowed_hosts =
# Host names or CIDRs that issuer fetches may never reach (always wins).
issuer_denied_hosts =
# Allow http:// issuers (e.g. in-cluster). Off by default.
allow_insecure_http_issuers = false
# Limits for issuer fetches.
issuer_fetch_timeout = 10s
issuer_fetch_max_bytes = 262144
```

### Validation at startup

If any of the following holds, the feature logs an error and stays **disabled**. Grafana itself still starts.

- `max_token_lifetime` is not in `[1m, 12h]`.
- `default_token_lifetime` is greater than `max_token_lifetime`.
- `snapshot_refresh_interval` is not in `[5s, 30s]`.
- An entry in `issuer_allowed_hosts` or `issuer_denied_hosts` cannot be parsed.

### Grafana Cloud override

Grafana Cloud plans to turn the feature on by default from 2027-03-01. It will do this through its own config overlay, so this repository needs no change for it.

## Metrics

All metrics are registered once through `promauto.With(registerer)` and follow `contribute/backend/instrumentation.md`.

| Metric | Type | Labels (closed sets) |
|---|---|---|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind` ∈ {github_actions, gitlab_com, gitlab_self_managed, kubernetes, generic_oidc, unknown}; `outcome` ∈ {success, invalid_request, verification_failed, no_match, ambiguous, rate_limited, internal_error} |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `issuer_kind`, `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind`; `reason` = the Check issuer reason enum |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` ∈ {None, Viewer, Editor, Admin} |
| `grafana_workload_identity_token_auth_total` | counter | `result` ∈ {ok, invalid, expired, revoked, org_mismatch, state_stale} |
| `grafana_workload_identity_snapshot_age_seconds` | gauge | — |

Label values never include issuer URLs, subjects, orgs or policy identifiers.

The `issuer_kind` label is `unknown` when no policy matched. This avoids echoing attacker-controlled issuers into labels.

## Logs

| Logger | Content |
|---|---|
| `workload-identity.exchange` | One line per exchange: `outcome`, `reason_code`, `issuer_kind`, `org_id`, `sa_uid`, `policy_uid`, `jti`, `client_addr`. Never the token. |
| `workload-identity.policy` | Policy create, update and delete; org switch changes. |
| Request log (`context` logger) | Adds the `wi_*` attribution fields for requests authenticated with a workload token. |
