# Contract: Configuration, Logs and Metrics

## Settings

In `conf/defaults.ini` and `conf/sample.ini`:

| `[workload_identity]` key    | Default | Meaning                                                                  |
| ---------------------------- | ------- | ------------------------------------------------------------------------ |
| `enabled`                    | `false` | Instance setting. The `workloadIdentity` toggle must also be on          |
| `max_token_lifetime`         | `12h`   | Between 1 minute and 24 hours                                            |
| `jwks_cache_ttl`             | `15m`   | Issuer key cache; at least 1 minute                                      |
| `exchange_rate_limit`        | `600`   | Per minute, per issuer and subject, per server                           |
| `exchange_client_rate_limit` | `300`   | Per minute, per client address, per server                               |
| `exchange_client_ip_header`  | empty   | Trusted proxy header; empty uses the connection's address                |
| `exchange_history_limit`     | `500`   | Entries kept per service account                                         |
| `allowed_private_issuers`    | empty   | Comma-separated hosts, IPs or CIDRs. Metadata addresses need an exact IP |

Invalid values stop Grafana at startup only when the feature is enabled.

## Request log

For requests with a workload token, these keys are added: `workloadTokenId`, `workloadPolicyUid` and `workloadAttribution` (sorted `claim=value` pairs). Successful `POST`, `PUT`, `PATCH` and `DELETE` requests are logged even when `router_logging` is off.

## Exchange log

Logger `workloadidentity`, one line per exchange, with `referenceId`, `outcome`, `reason`, `issuer` and `subject`. Matched exchanges add `orgId`, `serviceAccountUid` and `policyUid`; successes add `tokenId`, `role` and `expiresIn`.

Values from tokens are cut to 256 characters with control characters replaced. No log line contains a token, a signature or an issuer response.

## Audit events (Enterprise)

`AuditRecorder` receives `exchange.success`, `policy.create`, `policy.update`, `policy.enable`, `policy.disable`, `policy.delete` and `org_setting.update`, each with actor, org, service account and policy. The OSS implementation does nothing.

## Metrics

Names need checking against PRD §12 ([R18](../research.md#r18-points-to-check-against-the-prd)).

| Metric                                                      | Type      | Labels                             |
| ----------------------------------------------------------- | --------- | ---------------------------------- |
| `grafana_workload_identity_exchanges_total`                 | counter   | `outcome`, `reason`, `issuer_kind` |
| `grafana_workload_identity_exchange_duration_seconds`       | histogram | `outcome`                          |
| `grafana_workload_identity_authentications_total`           | counter   | `result`                           |
| `grafana_workload_identity_issuer_requests_total`           | counter   | `step`, `result`                   |
| `grafana_workload_identity_issuer_request_duration_seconds` | histogram | `step`                             |
| `grafana_workload_identity_snapshot_age_seconds`            | gauge     | none                               |
| `grafana_workload_identity_history_dropped_total`           | counter   | none                               |
| `grafana_workload_identity_policies`                        | gauge     | `issuer_kind`, `enabled`           |

All label values come from fixed lists. `issuer_kind` is `unknown` when no policy is involved.
