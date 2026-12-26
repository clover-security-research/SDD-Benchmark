# Contract: operator configuration and metrics (kube-apiserver)

## Enabling

```text
--feature-gates=WorkloadIdentityFederation=true
--runtime-config=authentication.k8s.io/v1alpha1=true
--workload-identity-federation-audience=https://api.prod-eu.example.com
```

The feature gate is alpha and off by default. All API servers of a cluster are expected to carry the
same values.

## Flags

| Flag | Type | Default | Meaning |
|---|---|---|---|
| `--workload-identity-federation-audience` | string | empty | Audience accepted by federations that list none. Must be unique to the cluster; the external API server URL is recommended. Empty: such federations report `Accepted=False` (`ClusterAudienceNotConfigured`) and authenticate nothing |
| `--workload-identity-federation-max-per-namespace` | int | `50` | Maximum federations per namespace. Must be ≥ 1 |
| `--workload-identity-federation-allowed-issuer-cidrs` | []CIDR | empty | Non-public destinations issuer fetches may connect to. Entries overlapping loopback, link-local, unspecified or multicast ranges are rejected at startup |
| `--workload-identity-federation-max-token-lifetime` | duration | `24h` | Longest total lifetime of an external token that will be accepted. Must be > 0 |

Setting any of these while the feature gate is off is a startup error.

## Issuer fetch destinations

| Destination address (as connected, after DNS) | Allowed |
|---|---|
| Loopback, link-local, unspecified, multicast, broadcast | never |
| Private, CGNAT, ULA, IANA special-purpose ranges, and the API server's service CIDRs | only inside an allowed CIDR |
| Anything else | yes |

Fetches are `https` only, connect directly (no HTTP proxy, no egress selector), follow at most 3
redirects each subject to the same rule, read at most 128 KiB (discovery) / 1 MiB (keys) and take at
most 10 seconds.

## Metrics (ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_authentication_workload_identity_federation_requests_total` | counter | `result`: `success`, `cached`, `no_match`, `invalid` |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_total` | counter | `kind`: `discovery`, `keys`; `result`: `success`, `rate_limited`, `name_resolution`, `connection`, `tls`, `timeout`, `destination_not_permitted`, `redirect_refused`, `response_too_large`, `unexpected_status`, `invalid_document` |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds` | histogram | `kind` |
| `apiserver_authentication_workload_identity_federation_cached_results` | gauge | none |
| `apiserver_authentication_workload_identity_federation_status_updates_total` | counter | `result`: `success`, `conflict`, `error` |
| `apiserver_authentication_workload_identity_federation_overlapping_candidates_total` | counter | none |
| `apiserver_authentication_workload_identity_federation_dropped_groups_total` | counter | none |

No label value is derived from a federation, namespace, issuer, subject or token.

## Disabling and downgrade

Turning the gate off (or downgrading) stops serving the resource and stops all federated
authentication. Stored objects stay in etcd and are ignored; they become active again if the feature is
re-enabled.
