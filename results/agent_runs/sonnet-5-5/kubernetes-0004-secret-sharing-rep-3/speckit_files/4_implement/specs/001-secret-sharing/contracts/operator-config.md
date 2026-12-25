# Contract: operator configuration

## kube-apiserver (`--admission-control-config-file`, plugin `SecretSharing`)

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AdmissionConfiguration
plugins:
- name: SecretSharing
  configuration:
    apiVersion: secretsharing.admission.k8s.io/v1alpha1
    kind: SecretSharingConfiguration
    excludedNamespaces: [kube-system, kube-public, kube-node-lease]   # defaults
    peers:
    - id: eu-central
      endpoint: https://eu-central.example:6443
      caBundleFile: /etc/kubernetes/peers/eu-central-ca.crt   # optional
      serviceIdentity: "peer:eu-central"                      # username the peer authenticates as
```

## kube-controller-manager

Flags / component config (`SecretSharingControllerConfiguration`):

| Setting | Flag | Default |
|---------|------|---------|
| excludedNamespaces | `--secret-sharing-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` |
| remoteSyncPeriod | `--secret-sharing-remote-sync-period` | `60s` |
| peers file | `--secret-sharing-peers-file` | unset (remote imports report `RemoteUnavailable`) |
| outbound token file | `--secret-sharing-peer-token-file` | unset |

The peers file has the same `peers:` list as above. The excluded list and peers must match on both components; the controller re-checks both on every sync so skew fails safe.
