# Contract: Configuration, Permissions and Observability

**Feature**: `001-workload-identity` | Requirements: FR-018 – FR-021, FR-052 – FR-053, FR-057 – FR-061 | Research: [R6, R11–R13](../research.md)

## Feature toggle

`workloadIdentity` — default off. The feature is active only when the toggle **and** `[workload_identity] enabled` are both on. Changing either needs a restart.

## Instance settings — `conf/defaults.ini`

```ini
[workload_identity]
# Accept platform identity tokens in exchange for short-lived service account credentials.
enabled = false

# Upper bound for any trust policy's maximum token lifetime.
max_workload_token_lifetime = 12h

# How long an issuer's discovery metadata and keys are cached.
issuer_cache_ttl = 15m

# Exchanges per minute per issuer and subject, counted for verified tokens only.
exchange_rate_limit = 600

# Exchange history entries kept per service account.
history_size = 500

# Private, loopback or link-local issuer destinations Grafana may contact.
# Space or comma separated: host, host:port, IP address or CIDR. Empty blocks all of them.
allowed_private_issuers =

# Additional issuers that serve many unrelated customers and therefore require a pinning condition.
# Space or comma separated issuer URLs. GitHub Actions and GitLab.com are always included.
shared_public_issuers =
```

| Key | Type | Default | Validation at startup |
|---|---|---|---|
| `enabled` | bool | `false` | — |
| `max_workload_token_lifetime` | duration | `12h` | 1 m – 24 h; out of range → startup error |
| `issuer_cache_ttl` | duration | `15m` | 1 m – 24 h |
| `exchange_rate_limit` | int | `600` | ≥ 1 |
| `history_size` | int | `500` | 1 – 10,000 |
| `allowed_private_issuers` | list | empty | each entry parses as host, host:port, IP or CIDR; an unparsable entry → startup error (not ignored) |
| `shared_public_issuers` | list | empty | each entry is an `https` URL without query or fragment |

Settings follow the usual environment override form, for example `GF_WORKLOAD_IDENTITY_ENABLED=true`.

An invalid security-relevant value stops startup rather than falling back to a default, so a typo cannot silently widen or narrow what the operator intended.

## Frontend settings

`workloadIdentityEnabled: boolean` — true when the toggle and instance setting are on. Nothing else from `[workload_identity]` is sent to the browser.

## Permissions

| Action | Scope | Grants |
|---|---|---|
| `serviceaccounts.trustpolicies:read` | `serviceaccounts:id:<id>` or `serviceaccounts:*` | list trust policies, view exchange history, read org on/off (org-wide scope) |
| `serviceaccounts.trustpolicies:write` | `serviceaccounts:id:<id>` or `serviceaccounts:*` | create/edit/enable/disable/delete policies, Check issuer, Check policy, revoke a token, set org on/off (org-wide scope) |

| Where granted | read | write |
|---|---|---|
| Service account permission level **Edit** | yes | no |
| Service account permission level **Admin** (includes the creator when permissions-on-creation is on) | yes | yes |
| `fixed:serviceaccounts:reader` (org Admin) | yes, all | no |
| `fixed:serviceaccounts:writer` (org Admin) | yes, all | yes, all |

Existing Edit/Admin grants receive the new actions without any action by the grantee.

## Metrics

| Name | Type | Labels |
|---|---|---|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind`, `outcome` |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind` |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` |

Label values are closed sets: `issuer_kind` ∈ `github`, `gitlab`, `gitlab_self_managed`, `kubernetes`, `generic`, `unknown`; `outcome` ∈ `success`, `invalid_grant`, `invalid_request`, `rate_limited`, `error`; `role` ∈ `Viewer`, `Editor`, `Admin`. No label value comes from a presented token. For unverified requests `issuer_kind` is `unknown`.

## Logs

| Logger | Event | Fields |
|---|---|---|
| `workloadidentity` | every exchange | `referenceId`, `outcome`, `reasonCode`, `issuerKind`, and when known `orgId`, `serviceAccountId`, `policyUid`, `tokenId`, `role`, `expiresIn`, plus sanitised attribution |
| `workloadidentity` | policy create/update/enable/disable/delete, org on/off, token revoke | acting user ID and UID, `orgId`, `serviceAccountId`, `policyUid` / `tokenId`, action |
| request log (`context`) | every request made with a workload token | `wiTokenId`, `wiPolicy`, `wiRepository`, `wiRef`, `wiRunId`, `wiProjectPath`, `wiPipelineId`, `wiSub` (present values only) |

Never logged: presented identity tokens, their signatures, issued workload tokens, pasted tokens from Check policy, pasted key sets, issuer response bodies.

## Audit (Enterprise)

Successful exchanges, policy changes, org on/off changes and revocations are passed to an audit recorder. In this repository the recorder is a no-op.
