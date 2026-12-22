# Contract: `--secret-sharing-config` file

Accepted by **kube-apiserver** and **kube-controller-manager**; operators pass the same file to both (research R8). Strictly decoded (unknown fields are errors). Read once at startup.

```yaml
apiVersion: sharing.config.k8s.io/v1alpha1
kind: SecretSharingConfiguration
localClusterID: us-east              # required when peers is non-empty
excludedNamespaces:                  # default shown; replacing the list replaces the defaults
- kube-system
- kube-public
- kube-node-lease
remoteSyncPeriod: 60s                # 10s..10m
peers:
- clusterID: eu-central
  server: https://api.eu-central.example:6443
  alternateServers:                  # allowed redirect targets for this peer only
  - https://api-2.eu-central.example:6443
  certificateAuthority: /etc/kubernetes/sharing/eu-central-ca.crt
  # certificateAuthorityData: <base64 PEM>   (mutually exclusive with certificateAuthority)
  tlsServerName: api.eu-central.example
```

## Validation

| Rule | Error |
|---|---|
| `clusterID` unique, DNS-1123 label, ≠ `localClusterID` | `peers[1].clusterID: Duplicate value: "eu-central"` |
| `server`/`alternateServers` are `https://` with host, no path/query/userinfo | `peers[0].server: Invalid value: "http://x": must use https` |
| exactly one of `certificateAuthority`, `certificateAuthorityData` (KCM only checks the file is readable PEM) | `peers[0]: Required value: one of certificateAuthority or certificateAuthorityData` |
| `remoteSyncPeriod` within bounds | `remoteSyncPeriod: Invalid value: "5s": must be between 10s and 10m` |
| `excludedNamespaces` entries DNS-1123 labels | |

Invalid file → component fails to start with the error above and the file path. Missing flag → defaults (no peers, default excluded set, 60 s).

## Component usage

| Field | kube-apiserver | kube-controller-manager |
|---|---|---|
| `excludedNamespaces` | create-time consumer checks | every write |
| `peers[].clusterID` | `spec.peer` validation; `fetch` caller check | which peers exist |
| `peers[]` endpoints/CA | ignored | remote transport |
| `localClusterID` | ignored | — (documented: used by peers' authn audiences) |
| `remoteSyncPeriod` | ignored | remote poll interval |

Both components export `secret_sharing_config_info{hash}` (gauge = 1) so operators can alert when the two hashes differ.
