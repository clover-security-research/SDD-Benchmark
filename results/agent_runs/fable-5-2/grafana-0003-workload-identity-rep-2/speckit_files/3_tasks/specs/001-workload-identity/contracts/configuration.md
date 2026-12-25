# Contract: Configuration, Permissions and Metrics

## Feature toggle

`workloadIdentity`, off by default. When off: the exchange and management routes are not registered, workload tokens are refused and the UI is hidden.

## Instance settings

`conf/defaults.ini` and `conf/sample.ini`:

```ini
[auth.workload_identity]
# Accept platform identity tokens in exchange for short-lived service account credentials.
# Also requires the workloadIdentity feature toggle.
enabled = false

# Upper bound for the lifetime of issued workload tokens and of any trust policy's maximum lifetime.
max_token_lifetime = 12h

# How long an issuer's signing keys are cached. Unknown key IDs trigger at most one refresh per issuer every 30 seconds.
jwks_cache_ttl = 15m

# Exchanges allowed per issuer and subject per minute, per Grafana instance.
exchange_rate_limit_per_minute = 600

# Exchange history entries kept per service account.
exchange_history_size = 500
```

| Key | Type | Default | Bounds |
|-----|------|---------|--------|
| `enabled` | bool | `false` | |
| `max_token_lifetime` | duration | `12h` | 1 m to 24 h; out-of-range values log a warning and fall back to the default |
| `jwks_cache_ttl` | duration | `15m` | 1 m to 24 h |
| `exchange_rate_limit_per_minute` | int | `600` | at least 1 |
| `exchange_history_size` | int | `500` | 1 to 10000 |

Both the toggle and `enabled` must be on. With the toggle on and `enabled = false`, exchanges return `403 access_denied` and workload tokens return `401`.

Lowering `max_token_lifetime` caps new exchanges at once; stored policies are not rewritten.

In a high-availability deployment the rate limit and the key cache are kept per Grafana instance.

## Permissions

| Action | Scope | Held by |
|--------|-------|---------|
| `serviceaccounts.trustpolicies:read` | `serviceaccounts:id:<id>` or `serviceaccounts:*` | Users and teams with `Edit` or `Admin` on the service account; `fixed:serviceaccounts:reader`; org Admin |
| `serviceaccounts.trustpolicies:write` | `serviceaccounts:id:<id>` or `serviceaccounts:*` | Users and teams with `Admin` on the service account; `fixed:serviceaccounts:writer`; org Admin |

Existing grants receive the new actions through a migration; no manual step.

## Metrics

| Name | Type | Labels |
|------|------|--------|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind` (`github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `oidc`, `unknown`), `outcome` (`success`, `invalid_request`, `verification_failed`, `no_match`, `rate_limited`, `error`) |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind` |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` (`Viewer`, `Editor`, `Admin`) |

No label carries an issuer URL, subject, org or service account.

## Server log

Logger `workloadidentity`. One entry per exchange with: `outcome`, `reason`, `issuer`, `subject`, `issuerKind`, and when known `orgId`, `serviceAccountId`, `policyUid`, `tokenId`, `role`, `expiresIn`. Tokens are never logged.
