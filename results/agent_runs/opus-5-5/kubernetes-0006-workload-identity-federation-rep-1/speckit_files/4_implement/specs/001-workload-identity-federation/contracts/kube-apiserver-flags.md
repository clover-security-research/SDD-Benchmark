# Contract: kube-apiserver operator configuration and metrics

Flags are added to `BuiltInAuthenticationOptions` (`pkg/kubeapiserver/options/authentication.go`), flag set `authentication`. Setting any of them while the feature gate is disabled is a startup error: `--workload-identity-federation-* flags require the WorkloadIdentityFederation feature gate`.

| Flag | Type | Default | Validation |
|------|------|---------|------------|
| `--workload-identity-federation-max-per-namespace` | int | `50` | ≥ 1 |
| `--workload-identity-federation-max-issuers` | int | `500` | ≥ 1 |
| `--workload-identity-federation-audience` | string | `https://<--external-hostname or advertise address>` | non-empty |
| `--workload-identity-federation-allowed-issuers` | []string | empty (any public host) | each: hostname, `host:port`, or `https://` URL prefix |
| `--workload-identity-federation-allowed-private-cidrs` | []string | empty | each a valid CIDR; loopback/link-local CIDRs rejected with an explanation |
| `--workload-identity-federation-in-cluster-issuer-hosts` | []string | empty | each ends in `.svc` or `.svc.cluster.local`; requires an egress selector config with a `cluster` entry, or direct dialing is used |

Deferred to beta (see plan Complexity Tracking): `--workload-identity-federation-cache-ttl`.

Enablement also requires `--runtime-config=authentication.k8s.io/v1alpha1=true`; with the gate on and the version off, kube-apiserver logs: `WorkloadIdentityFederation is enabled but authentication.k8s.io/v1alpha1 is not served; add --runtime-config=authentication.k8s.io/v1alpha1=true` and installs no federation authenticator.

## Metrics (stability ALPHA)

| Name | Type | Labels |
|------|------|--------|
| `apiserver_authentication_workload_identity_federation_attempts_total` | counter | `result` ∈ `success`, `no_match`, `invalid`, `ambiguous`, `target_unavailable` |
| `apiserver_authentication_workload_identity_federation_issuer_fetches_total` | counter | `result` (see issuer-fetch-policy.md) |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds` | histogram | `result` |
| `apiserver_authentication_workload_identity_federation_issuers` | gauge | — |
| `apiserver_authentication_workload_identity_federation_federations` | gauge | — |

## Audit

No new audit code: audit events already record `user.username`, `user.uid`, `user.groups` and `user.extra`, so federated requests carry `authentication.k8s.io/federation`. Federation/consent writes are ordinary audited API writes.
