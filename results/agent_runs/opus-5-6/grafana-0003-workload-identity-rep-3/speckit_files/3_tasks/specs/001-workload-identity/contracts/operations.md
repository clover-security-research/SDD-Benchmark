# Contract: Configuration, logs and metrics

## Feature toggle

`workloadIdentity`: public preview, off by default, restart required, owned by the identity and access team. Both the toggle and the setting below must be on.

## Settings

Added to `conf/defaults.ini` and `conf/sample.ini`, with the usual `GF_WORKLOAD_IDENTITY_*` environment variables.

```ini
[workload_identity]
enabled = false
# Upper limit for token lifetime. Minimum 1m.
max_token_lifetime = 12h
key_cache_ttl = 15m
# Per minute and per Grafana server. 0 turns a limit off.
exchange_rate_limit_per_subject = 600
exchange_rate_limit_per_source = 1200
issuer_check_rate_limit_per_user = 10
# Entries kept per service account.
exchange_history_size = 500
# Space- or comma-separated hosts, IP addresses or CIDR ranges.
allowed_private_issuers =
# Header holding the real client address. Set only behind a proxy that overwrites it.
trusted_client_ip_header =
```

An invalid value stops startup with a clear message. It is never replaced by a more permissive value. All settings need a restart.

## Server log

Logger `workloadidentity`. One entry per exchange:

| Level | Event | Fields |
|---|---|---|
| Info | Exchange succeeded | `reference`, `orgId`, `serviceAccountUid`, `policyUid`, `tokenId`, `role`, `issuerKind`, attribution, `duration` |
| Warn | Exchange refused | `reference`, `reason`, `issuer`, `subject`, `remoteAddr`, `duration` |
| Info | Policy created, changed or deleted; org turned on or off; issuer checked | `actor`, `orgId`, target, what changed |

Rate-limited refusals are summarised, not logged one by one. Values are limited to 256 characters. Tokens, request bodies and pasted keys are never logged; parser errors are mapped to fixed reasons first.

## Request log

Requests made with a workload token add `workloadTokenId`, `workloadPolicyUid` and one field per attribution claim: `workloadRepository`, `workloadRef`, `workloadRunId`, `workloadProjectPath`, `workloadPipelineId`, `workloadSub`. Requests other than GET, HEAD and OPTIONS are always logged, even when `router_logging` is off.

## Events for Enterprise audit

Published on the internal bus with actor, org, target, time and outcome: exchange completed, policy created, policy updated, policy deleted, issuer checked, org setting changed. Events contain no tokens. A failed listener must not change the outcome.

## Metrics

> Proposed because PRD §12 is not in the repository. Confirm before release.

| Name | Type | Labels |
|---|---|---|
| `grafana_workload_identity_exchanges_total` | Counter | `issuer_kind`, `outcome` |
| `grafana_workload_identity_exchange_duration_seconds` | Histogram | `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | Counter | `issuer_kind`, `category` |
| `grafana_workload_identity_tokens_issued_total` | Counter | `role` |

Label values are fixed lists: issuer kinds plus `unknown`, `outcome` as `success` or a [reason](../data-model.md#reasons), and issuer-check categories. An issuer used by policies of different kinds is reported by its server-derived kind, otherwise `generic_oidc`. No label holds a claim, issuer URL, org or policy.
