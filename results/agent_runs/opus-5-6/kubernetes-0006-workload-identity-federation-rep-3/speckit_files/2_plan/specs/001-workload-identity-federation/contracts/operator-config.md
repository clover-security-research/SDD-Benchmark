# Contract: Operator Configuration

## Enabling

```text
--feature-gates=WorkloadIdentityFederation=true
--runtime-config=authentication.k8s.io/v1alpha1=true
--workload-identity-federation-config=/etc/kubernetes/federation.yaml   # optional
```

| Combination | Behaviour |
|---|---|
| Gate off, config flag set | Startup fails: the flag requires the gate |
| Gate on, API version not served | Startup succeeds with a warning; federation is inactive |
| Gate on, no config file | Defaults: limit 50, no cluster audience, no permitted destinations, no approvals |

All API servers must use the same file.

## File

```yaml
apiVersion: apiserver.config.k8s.io/v1alpha1
kind: WorkloadIdentityFederationConfiguration
clusterAudience: https://api.prod.example.com
maxFederationsPerNamespace: 50
permittedDestinations:
- host: build-cluster.internal.example.com
  ports: [6443]
- cidr: 10.20.0.0/24
- host: oidc.identity.svc
groupApprovals:
- issuer:
    url: https://idp.internal.example.com
    certificateAuthority: |
      -----BEGIN CERTIFICATE-----
      ...
  claim: groups
  prefix: "oidc:"
  namespaces: [claims-api]
extraApprovals:
- key: vantor.example/repository
```

Decoding is strict: unknown and duplicate fields are errors. Field rules are in [data-model.md](../data-model.md#workloadidentityfederationconfiguration-operator-file).

## Reload

- Changes apply within 10 seconds, without a restart.
- An invalid file at startup stops the server. On reload, the last good policy stays active, an error is logged, and `config_reload_total{status="failure"}` increases. An operator withdrawing an approval must check that the reload succeeded.
- A new policy applies to existing federations at once. After a destination change, keys must be fetched again under the new policy before use.

## Destination rules

Applied to every fetch and redirect hop, in this order:

1. The scheme must be `https`, without user info. At most 5 redirects.
2. An IP-literal host in an always-refused range is refused.
3. A Service-shaped or single-label host is refused unless `host` permits it.
4. If the connection uses a proxy or the cluster egress, refuse unless `host` permits it, since the final address is unknown.
5. Otherwise resolve and dial. The address actually dialled is refused if it is always refused, or if it is non-public or a control-plane endpoint and neither `host` nor `cidr` permits it.

| Class | Examples | Can be permitted |
|---|---|---|
| Always refused | loopback, link-local, unspecified, multicast, cloud metadata | No |
| Non-public or own control plane | RFC 1918, `fc00::/7`, `100.64.0.0/10`, Service CIDRs, API server and etcd addresses even if public | Yes |
| Public | everything else | Not needed for direct connections |

`ports` restricts permitted entries only. A public address needs no entry on any port.

Connections by path:

| Host | Path |
|---|---|
| `<service>.<namespace>.svc[.<suffix>]` | `cluster` egress if configured, else direct |
| Any other | API server's own network, honouring `HTTPS_PROXY` and `NO_PROXY` |

Requests carry no credentials, cookies or client certificates.

## Notes for operators

- Trusting another cluster usually needs two permissions. Its discovery document points to a `jwks_uri` whose host is often the API server's internal address and port `6443`.
- That cluster must also allow unauthenticated access to its discovery endpoints, for example by binding `system:service-account-issuer-discovery` to `system:unauthenticated`.
- Clusters that share an issuer URL, such as the default `https://kubernetes.default.svc.cluster.local`, cannot federate with each other.
- Kubelets and other `TokenReview` clients cache results on their own schedule.
- Disabling the feature leaves stored federations in etcd. They become active again when it is re-enabled.
