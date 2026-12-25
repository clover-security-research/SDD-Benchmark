# Contract: kube-apiserver operator controls

## Enabling

```text
--feature-gates=WorkloadIdentityFederation=true
--runtime-config=authentication.k8s.io/v1alpha1=true
```

Gate: `WorkloadIdentityFederation`, alpha, default off, introduced in v1.39.

## Flags

| Flag | Type | Default | Meaning |
|---|---|---|---|
| `--workload-identity-federation-audience` | string | unset | Audience unique to this cluster, from which each federation's default audience is derived. Recommended: the API server's external URL. Until set, federations without `spec.audiences` authenticate nothing and report `ClusterAudienceNotConfigured`. |
| `--workload-identity-federation-max-per-namespace` | int | 50 | Maximum federations per namespace. |
| `--workload-identity-federation-cache-ttl` | duration | 15m | Longest time a verified token's result may be reused. `0` verifies every request. |
| `--workload-identity-federation-allowed-issuer-cidrs` | []CIDR | none | Non-public networks that federations may use as issuer destinations. |
| `--workload-identity-federation-allowed-issuer-hosts` | []string | none | Exact host names (for example `oidc.build.svc`) that federations may use as issuer destinations whatever they resolve to. Dialled through the `cluster` egress selector when one is configured. |

## Validation at start-up

| Input | Result |
|---|---|
| Audience empty string, > 512 bytes, with whitespace, or ending in `/` | error |
| `max-per-namespace` < 1 | error |
| `cache-ttl` < 0 | error |
| CIDR unparsable, or overlapping loopback (`127.0.0.0/8`, `::1/128`) or link-local (`169.254.0.0/16`, `fe80::/10`) | error |
| Host not a DNS name, an IP literal, or `localhost` | error |
| Any of these flags set while the gate is off | ignored, with a warning in the log |

## Guarantees to the operator

- Destinations: with the defaults, issuer fetches go only to public addresses. Loopback and
  link-local are refused under every configuration when the API server makes the connection. Checks
  apply to the address connected to, for the discovery URL, the key-set URL and every redirect.
- Fetches do not use `HTTP_PROXY` / `HTTPS_PROXY`.
- Operator-configured authenticators behave exactly as without the feature. Issuers they handle, and
  the cluster's own ServiceAccount issuers, are never served by a federation.
- Every API server of a control plane should carry the same values; `status.acceptedAudiences` is
  computed from them.

## Metrics (ALPHA stability)

| Metric | Type | Labels |
|---|---|---|
| `apiserver_federation_authentication_total` | counter | `result`: `success`, `cache_hit`, `no_match`, `invalid` |
| `apiserver_federation_issuer_fetch_total` | counter | `result`: `success`, `name_resolution`, `connection`, `timeout`, `certificate`, `http_status`, `invalid_document`, `issuer_mismatch`, `destination_refused`, `redirect_refused`, `too_large` |
| `apiserver_federation_issuer_fetch_duration_seconds` | histogram | `result` (same values) |
| `apiserver_federation_cache_entries` | gauge | none |

No label carries an issuer, namespace, subject or any other tenant-supplied value (FR-037).
