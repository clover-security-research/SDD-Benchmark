# Contract: Store connectivity, events, metrics, configuration

## Store connections (FR-016)

Applies to every request to a store from kube-controller-manager, kube-apiserver and the kubelet. Details in [../research.md](../research.md) R7.

| Rule | Behaviour |
|---|---|
| Scheme | `https` only: endpoint, each redirect, token realm |
| Address check | all resolved addresses checked; the checked IP is the one dialled |
| Always refused | loopback, link-local, unspecified, multicast, cloud-metadata, control-plane addresses, IPv4-mapped forms |
| Operator lists | `deniedCIDRs`, optional `allowedCIDRs` |
| Redirects | max 5; credentials not forwarded across hosts |
| Credentials | only to the endpoint host and the realm it names |
| Proxy | none |
| Refusal | no packet sent; reason `DestinationNotPermitted`, message names the host and the class of address, not the address list |

## Store `Ready` condition (FR-015)

Message template: `<step> <url> failed: <status or error class>[: <registry error code>: <registry message>]` or `…: <description of response kind>`.

| Reason | Example message |
|---|---|
| `Ready` | `push check succeeded` |
| `AuthFailed` | `authenticate https://reg.example.com/v2/ failed: 401: UNAUTHORIZED: authentication required` |
| `PushDenied` | `start upload https://reg.example.com/v2/team/ckpt/blobs/uploads/ failed: 403: DENIED: requested access to the resource is denied` |
| `RepositoryNotFound` | `… failed: 404: NAME_UNKNOWN: repository name not known to registry` |
| `NotARegistry` | `ping https://reg.example.com/v2/ failed: 200: HTML page, likely a login or proxy page` |
| `TLSFailed` | `ping https://reg.example.com/v2/ failed: certificate signed by unknown authority` |
| `Unreachable` | `ping https://reg.example.com/v2/ failed: no such host` / `connection refused` / `timeout` |
| `DestinationNotPermitted` | `ping https://reg.example.com/v2/ refused: host resolves to a link-local address` |
| `CredentialsInvalid` | `secret "reg-cred" not found` / `secret "reg-cred" must be of type kubernetes.io/dockerconfigjson` |

Registry text is at most 1 KiB, printable characters only. URLs never include userinfo or query strings.

## Events (FR-035)

| Object | Reason | Type |
|---|---|---|
| ContainerCheckpoint | `Captured`, `Uploaded`, `Imported`, `ArchiveDeleted` | Normal |
| ContainerCheckpoint | `CaptureFailed` | Warning |
| Pod | `Restored` | Normal |
| Pod | `RestoreFailed` | Warning |

## Metrics (alpha stability)

| Name | Type | Labels | Component |
|---|---|---|---|
| `kubelet_container_checkpoint_captures_total` | counter | `purpose`, `result` | kubelet |
| `kubelet_container_checkpoint_capture_duration_seconds` | histogram | `purpose`, `result` | kubelet |
| `kubelet_container_checkpoint_restores_total` | counter | `result` | kubelet |
| `kubelet_container_checkpoint_restore_duration_seconds` | histogram | `result` | kubelet |
| `kubelet_container_checkpoint_archive_size_bytes` | histogram | — | kubelet |
| `checkpoint_controller_store_checks_total` | counter | `result` | kube-controller-manager |
| `checkpoint_controller_store_check_duration_seconds` | histogram | `result` | kube-controller-manager |
| `apiserver_container_checkpoint_downloads_total` | counter | `result` | kube-apiserver |

`result` is a small closed set (`success` plus failure reasons); no namespace or object names in labels.

## Audit

No dedicated code. Creates, updates and deletes of the new kinds and every `GET …/archive` are ordinary audited requests. `checkpointaccess` and `storecredentials` responses contain credentials: recommended audit level `Metadata`.

## Operator configuration (FR-034)

| Component | Setting | Default |
|---|---|---|
| kube-apiserver | `--container-checkpoint-default-ttl` | `168h` |
| kube-apiserver | `--container-checkpoint-default-forensic-retention` | `2160h` |
| kube-apiserver | `--container-checkpoint-max-archive-size` | `64Gi` |
| kube-apiserver | `--container-checkpoint-max-concurrent-downloads` | `4` |
| kube-apiserver, kube-controller-manager | `--container-checkpoint-store-denied-cidrs`, `--container-checkpoint-store-allowed-cidrs` | empty |
| kube-controller-manager | `ContainerCheckpointController.storeCheckInterval` | `60s` |
| kube-controller-manager | `ContainerCheckpointController.maxArchiveSize` | `64Gi` |
| kube-controller-manager | `ContainerCheckpointController.concurrentSyncs` | `5` |
| kubelet | `containerCheckpoint.*` | see [cri.md](./cri.md) |
| all | feature gate `ContainerCheckpointAPI` | off |
| kube-apiserver | `--runtime-config=checkpoint.k8s.io/v1alpha1=true` | off |
