# Contract: kubectl and Component Configuration

## `kubectl access`

Registered only with `KUBECTL_ACCESS=1`. Standard flags (`-n`, `-o`, `--context`) apply.

| Command | Behaviour |
|---|---|
| `request TARGET... --verb=exec[,attach,portforward] --reason=TEXT [--duration=1h] [--incident=REF] [--severity=sev1] [--max-sessions=N] [--wait]` | Files a request. Targets: `pod/x`, `deployment/x`, `statefulset/x`, `daemonset/x`, `job/x`, `node/x`. Prints that sessions, **including typed input**, are recorded |
| `list [--pending]` | Requests with requester, phase, targets, expiry and session count |
| `describe NAME` | Full request, approvals, change history, sessions, node environments with the pod to exec into |
| `approve NAME`, `deny NAME [--message]` | Shows the request, or a field-by-field diff for an amendment, asks for confirmation, and submits the displayed UID and generation |
| `revoke NAME [--message]`, `done NAME` | End a request; `done` is for one's own |
| `replay NAME [--session=ID]` | Replays with original timing. If there are several sessions and no ID, lists them and exits non-zero |
| `watch` | Streams request changes |

- `approve` and `deny` need `--yes` when stdin is not a terminal. `--yes` requires `--generation`, so scripts cannot approve content nobody displayed.
- `replay` prints a clear marker before and after incomplete recordings. Port-forward sessions show as a connection table.
- All user-supplied text is escaped. Replay output goes through the terminal filter in [research R22](../research.md#r22-kubectl).
- Amendments use `kubectl edit war NAME` or `kubectl patch`.
- `kubectl exec`, `attach` and `port-forward` are unchanged.

## kube-apiserver

| Flag | Default |
|---|---|
| `--feature-gates=WorkloadAccessRequests=true` | off |
| `--runtime-config=workloadaccess.k8s.io/v1alpha1=true` | off |
| `--authorization-mode=…,WorkloadAccess,RBAC` | not included |
| `--workload-access-recording-session-limit` | `16Mi` |
| `--workload-access-recording-namespace-limit` | `256Mi` |

With 30-day retention, recordings can dominate etcd. Operators should size limits against the etcd quota, or move them with `--etcd-servers-overrides=workloadaccess.k8s.io/workloadaccessrecordings#…`.

## kube-controller-manager

Controller `workload-access-controller`. Node targets need `--use-service-account-credentials=true`, the kubeadm default.

| Flag | Default |
|---|---|
| `--concurrent-workload-access-syncs` | 5 |
| `--workload-access-retention` | `720h` |
| `--workload-access-node-debug-image` | none; node targets fail with `ImageNotConfigured` |
| `--workload-access-notification-config` | none. Kubeconfig-format file; the server URL must be HTTPS |

## Namespace and node setup

```bash
kubectl label namespace payments workloadaccess.k8s.io/mode=jit
```

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessNodeDelegation
metadata:
  name: research-gpu
spec:
  namespace: research
  nodeNames: [gpu-a17, gpu-a18]
```
