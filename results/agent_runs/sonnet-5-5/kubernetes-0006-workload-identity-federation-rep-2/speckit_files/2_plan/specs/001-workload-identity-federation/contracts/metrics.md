# Contract: metrics (FR-024)

Registered with `k8s.io/component-base/metrics`, stability `ALPHA`.

| Name | Type | Labels | Notes |
|------|------|--------|-------|
| `apiserver_federation_authentication_total` | counter | `result` = `success`, `cache_hit`, `no_match`, `invalid` | `no_match`: issuer known but no federation matched. `cache_hit`: verification still ran, mapping reused. `invalid`: signature, time, audience or rule failures |
| `apiserver_federation_issuer_fetch_total` | counter | `result` = `success`, `http_error`, `network_error`, `tls_error`, `policy_denied` | one per fetch, not per federation |
| `apiserver_federation_issuer_fetch_duration_seconds` | histogram | `result` | buckets 0.01 … 30 s |
| `apiserver_federation_cache_entries` | gauge | none | mapping-cache size |

No label carries subjects, token data or namespaces. Issuer URL is not a label, to keep cardinality fixed.
