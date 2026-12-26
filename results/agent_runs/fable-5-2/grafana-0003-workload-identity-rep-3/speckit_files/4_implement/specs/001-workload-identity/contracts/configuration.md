# Contract: Configuration, feature toggle and metrics

Covers FR-030, FR-034. Decisions: [research.md](../research.md) R15, R16.

## Feature toggle

`workloadIdentity` — experimental, owned by the identity and access team, required until general availability.

## Settings

Section `[service_accounts.workload_identity]` in `conf/defaults.ini` and `conf/sample.ini`.

| Key | Default | Meaning |
|-----|---------|---------|
| `enabled` | `false` | Makes the feature available on the instance. Both this and the toggle must be on. |
| `max_token_lifetime` | `12h` | Ceiling for a policy's maximum token lifetime. |
| `jwks_cache_ttl` | `15m` | How long issuer metadata and keys are cached. |
| `exchange_rate_limit_per_minute` | `600` | Exchanges per minute per issuer and subject of a verified token. |
| `exchange_history_size` | `500` | Entries kept per service account, for successes and for failures separately. |
| `allowed_private_issuer_destinations` | empty | Space- or comma-separated host names and CIDR ranges that issuer and key fetches may reach although they are loopback, private or link-local. |
| `client_ip_header` | empty | Header carrying the client address, set by a trusted proxy in front of Grafana. Empty means the connection's peer address is used for limiting unverified requests. |

Invalid values stop startup with a message naming the key, as for other settings.

When the feature is off: the exchange and management routes are not registered, the authn client is not registered, workload tokens are refused, and the UI shows nothing.

## Metrics

| Name | Type | Labels |
|------|------|--------|
| `grafana_workload_identity_exchanges_total` | counter | `issuer_kind`, `outcome` |
| `grafana_workload_identity_exchange_duration_seconds` | histogram | `outcome` |
| `grafana_workload_identity_issuer_fetch_errors_total` | counter | `issuer_kind`, `reason` |
| `grafana_workload_identity_tokens_issued_total` | counter | `role` |

Label values are fixed lists:

- `issuer_kind`: `github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic`, `unknown`
- `outcome`: `success`, `invalid_request`, `unverified`, `rejected`, `ambiguous`, `rate_limited`, `error`
- `reason`: `dns`, `connect`, `tls`, `http_status`, `invalid_metadata`, `invalid_keys`, `issuer_mismatch`, `not_permitted`, `timeout`, `too_large`, `redirect`
- `role`: `Viewer`, `Editor`, `Admin`

No value taken from a token or a request is used as a label.

## Logs

- Logger `serviceaccounts.workloadidentity`. One line per exchange with reference, outcome, issuer kind, and for verified tokens the issuer and subject. Tokens are never logged.
- Request log for requests made with a workload token: `wiTokenId`, `wiPolicy`, and attribution values, each at most 128 characters with control characters removed.

## Audit (Enterprise)

The backend exposes a recorder interface called for successful exchanges and for policy create, update, enable, disable and delete, and for the organization switch. OSS wires a no-op.
