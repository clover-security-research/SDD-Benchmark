# Contract: Metrics and audit

## Metrics

All ALPHA, prefix `apiserver_authentication_workload_identity_federation_`. The names need checking against the PRD (research R18).

| Name | Type | Labels |
|---|---|---|
| `attempts_total` | counter | `result`: `success`, `no_match`, `invalid_signature`, `invalid_time`, `rule_failed`, `expression_error`, `service_account_unavailable`, `issuer_unavailable`, `stale` |
| `duration_seconds` | histogram | `result`: `success`, `failure` |
| `issuer_fetches_total` | counter | `result`: `success` or an `IssuerReady` failure reason |
| `issuer_fetch_duration_seconds` | histogram | `result`: `success`, `failure` |
| `cache_entries` | gauge | none |
| `config_reloads_total` | counter | `result`: `success`, `failure` |

`attempts_total` counts tokens whose issuer has at least one federation; other tokens are not federation attempts. No label carries an issuer, subject, namespace or other caller-controlled value.

## Audit annotations

Added to every request authenticated through a federation, whether or not the result was cached:

| Key | Value |
|---|---|
| `authentication.k8s.io/federation` | `<namespace>/<name>` |
| `authentication.k8s.io/federation-issuer` | Verified `iss` |
| `authentication.k8s.io/federation-subject` | Verified `sub`, in full |
| `authentication.k8s.io/federation-issuer-override` | `"true"`, only if the federation sets `discoveryURL` or `certificateAuthority`. The issuer name is then only as trustworthy as whoever can edit the federation. |

The ServiceAccount is in the event's `user` field.
