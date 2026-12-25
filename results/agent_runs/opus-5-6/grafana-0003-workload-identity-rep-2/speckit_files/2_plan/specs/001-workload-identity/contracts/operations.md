# Contract: Configuration, metrics and logs

Setting and metric names are to be compared with the PRD (research R0).

## Configuration

Feature toggle: `workloadIdentity`.

```ini
[workload_identity]
# Also requires the workloadIdentity feature toggle.
enabled = false
# Longest lifetime of a workload token. Applies to all later exchanges.
max_token_lifetime = 12h
# How long fetched issuer keys are kept.
jwks_cache_ttl = 15m
# Verified exchanges per minute for each issuer and subject, on each server.
exchange_rate_limit = 600
# Successes, and separately failures, kept for each service account.
exchange_history_limit = 500
# Private destinations issuers may use: hosts or CIDRs, optional port, separated by spaces.
# Example: gitlab.internal 10.20.0.0/16:6443
allowed_private_destinations =
```

Invalid values stop the server at startup. A permitted host may resolve to any private address, but never to a cloud metadata address. Every host involved must be permitted, including the one serving the keys. Outbound proxies are not used.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind`, `outcome`, `reason` |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `outcome` |
| `grafana_workload_identity_unverified_requests_total` | counter | `reason` |
| `grafana_workload_identity_jwks_fetches_total` | counter | `outcome` |
| `grafana_workload_identity_jwks_fetch_duration_seconds` | histogram | none |
| `grafana_workload_identity_authentications_total` | counter | `outcome`, `reason` |
| `grafana_workload_identity_state_age_seconds` | gauge | none |
| `grafana_workload_identity_history_dropped_total` | counter | none |

All label values come from fixed lists in code. `issuer_kind` is `unknown` when no policy was chosen. Alert on `state_age_seconds` above 30: at 50 the server rejects workload tokens.

## Server log

Logger `workload-identity`. Every verified exchange outcome: `outcome`, `reason`, `referenceId`, `issuer`, `subject`, and for successes `orgId`, `serviceAccountId`, `policyUid`, `tokenId`, `role`. Unverified requests: at most one line every 10 s for each reason, with a count.

## Request log

`wiTokenId`, `wiPolicyUid`, and `wiRepository`, `wiRef`, `wiRunId`, `wiProjectPath`, `wiPipelineId`, `wiSubject` when present. Successful requests are logged only with `[server] router_logging = true`.

OIDC tokens and workload tokens are never logged.

## Audit events (Enterprise)

Sent through `AuditRecorder`: `exchange.success`, `policy.create`, `policy.update`, `policy.delete`, `org-setting.update`. Each has the time, org, actor and target; updates include which fields changed. For an exchange the actor is the workload's issuer and subject.
