# Contract: Operator Configuration

## Flags

| Component | Flag |
|---|---|
| kube-apiserver, kube-controller-manager | `--feature-gates=CrossNamespaceSecretSharing=true` |
| kube-apiserver | `--runtime-config=sharing.k8s.io/v1alpha1=true` |
| kube-apiserver, kube-controller-manager | `--secret-sharing-config-file=<path>` (optional; same content for both) |
| kube-controller-manager | `--concurrent-secret-sharing-syncs` (default 50, range 1-200) |
| kube-controller-manager | `--use-service-account-credentials=true`, as recommended for all controllers |

## `SecretSharingConfiguration`

```yaml
apiVersion: sharing.config.k8s.io/v1alpha1
kind: SecretSharingConfiguration
excludedNamespaces: [kube-system, kube-public, kube-node-lease]   # default
administratorLabelKeys: [platform.example.com/tier]               # default: none
remoteRefreshPeriod: 60s                                          # default; minimum 10s
peers:
- clusterID: eu-central
  server: https://api.eu-central.example.com
  certificateAuthorityData: <base64 PEM>                          # omit for system roots
  approvedEndpoints: [https://api-b.eu-central.example.com]
```

- `excludedNamespaces` replaces the default list when set. `kubernetes.io/metadata.name` is always permitted in selectors.
- `clusterID` is a unique DNS label and must mean the same cluster on every member of the fleet.
- URLs must be `https`, without user info, query or fragment. There is no option to skip TLS verification.
- Unknown fields and invalid values stop the component at startup. Changes need a restart.

## Accepting a peer

On the serving cluster (`eu-central`), for each calling cluster (`us-east`), add to `--authentication-config`:

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://issuer.us-east.example.com           # us-east's own, unique ServiceAccount issuer
    audiences: ["sharing.k8s.io/eu-central"]          # this cluster only; never shared between clusters
  claimValidationRules:
  - expression: "claims.sub == 'system:serviceaccount:kube-system:secret-sharing-controller'"
    message: only the secret sharing controller may authenticate
  claimMappings:
    username: {expression: "'sharing-peer:us-east'"}  # a constant, not taken from the token
    uid: {claim: sub}                                 # required by the endpoint
```

Then bind `ClusterRole/system:sharing-peer` to user `sharing-peer:us-east` with a ClusterRoleBinding.

- Without the `sub` rule, any `edit` user in us-east could authenticate. The endpoint still refuses them through the UID,
  but the rule is required.
- us-east must have a distinct `--service-account-issuer`, with discovery and signing keys reachable from eu-central.
- To disconnect a peer, remove the binding first. It takes effect without a restart.

## Audit

Set `level: Metadata` for `secretexports/shareddata`, as for `secrets`, ahead of broader rules.
`cluster/gce/gci/configure-helper.sh` gets this rule. The policy in `hack/local-up-cluster.sh` already uses `Metadata`.
