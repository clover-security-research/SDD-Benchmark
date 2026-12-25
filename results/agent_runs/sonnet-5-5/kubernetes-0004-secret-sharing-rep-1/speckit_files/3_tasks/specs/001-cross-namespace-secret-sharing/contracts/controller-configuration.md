# Contract: operator configuration

## Feature gate

`SecretSharing` (alpha, default false). Set on kube-apiserver and kube-controller-manager. The API group also needs `--runtime-config=sharing.k8s.io/v1alpha1=true` and the admission plugin `SecretImportAuthorization` is registered but only active when the gate is on.

## kube-controller-manager flags

| Flag | Default | Spec |
|---|---|---|
| `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` | FR-030 |
| `--secret-sharing-remote-sync-period` | `60s` (min 10s) | FR-014, FR-030 |
| `--secret-sharing-peers-config` | unset (no peers) | FR-013, R5 |
| `--secret-sharing-max-concurrent-writes` | `20` | R10 |

The exclusion list must be identical on the API server admission side, via `--secret-sharing-excluded-namespaces` on kube-apiserver with the same default.

## Peers file (`SecretSharingPeers`, v1alpha1)

```yaml
apiVersion: secretsharing.config.k8s.io/v1alpha1
kind: SecretSharingPeers
peers:
- clusterID: eu-central
  endpoints: ["https://eu-central.example:6443"]
  caBundleFile: /etc/kubernetes/peers/eu-central-ca.pem
  audience: https://eu-central.example:6443/sharing
```

Validation: unique `clusterID`, DNS-label form; endpoints are `https` with explicit host; `caBundleFile` readable; audience non-empty. Invalid file keeps the previous good config and logs an error; an invalid file at start-up fails controller start.

## Metrics

See research.md R15.
