# Contract: Operations

## Configuration

| Component | Flag | Default |
|---|---|---|
| kube-apiserver, kube-controller-manager | `--feature-gates=WorkloadAccessRequest=true` | off |
| kube-apiserver | `--runtime-config=access.k8s.io/v1alpha1=true` | off |
| kube-apiserver | `--workload-access-recording-session-limit` | `16Mi` |
| kube-apiserver | `--workload-access-recording-namespace-limit` | `128Mi` |
| kube-apiserver | `--workload-access-recording-cluster-limit` | `2Gi` |
| kube-controller-manager | `--workload-access-retention` | `720h` |
| kube-controller-manager | `--workload-access-node-debug-image` | unset: node environments fail with an explanation |
| kube-controller-manager | `--workload-access-notification-config-file` | unset: no notifications |
| kube-controller-manager | `--concurrent-workload-access-syncs` | `5` |

kube-apiserver refuses to start with the gate on but the API version or `WorkloadAccess` admission plugin off.

**Order matters.** Enable the gate on *every* kube-apiserver before labelling a namespace: an instance without it would allow unrecorded standing access. To back out, remove labels first, then the gate.

## Notification hook

HTTPS POST; destination and credentials from a kubeconfig-format file.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "id": "<request-uid>/<sequence>",
  "type": "Escalated",
  "time": "2027-03-01T03:10:00Z",
  "audience": ["NamespaceApprovers", "ClusterOperators"],
  "request": {
    "namespace": "payments", "name": "war-x7k2p", "uid": "...",
    "requester": "...", "targets": [], "verbs": [], "reason": "...",
    "severity": "sev1", "incidentRef": "...", "phase": "Pending"
  },
  "actor": "...",
  "diff": []
}
```

`type`: `Filed`, `Approved`, `Denied`, `Changed`, `Revoked`, `Expired`, `Escalated`, `NodeEnvironmentReady`, `NodeEnvironmentFailed`. Delivery is at least once; deduplicate on `id`. Any 2xx is success. Redirects are not followed. No session content, token or hash is sent. Text is supplied by users: receivers must escape it.

Kubernetes Events use the same types and name the request as the involved object.

## Audit annotations

Prefix `workload-access.k8s.io/`.

| Key | On |
|---|---|
| `request`, `request-uid`, `requester`, `approver`, `session` | Sessions under a request |
| `grant-token-id` | Sessions using a token |
| `outside-request` = `true` | Exempt sessions in a JIT namespace |
| `decision`, `generation` | Approval and denial |
| `end-reason` | End of session (`ResponseComplete`) |

The audit event itself already records the original user under impersonation. The token subresource and recording chunks are never audited above `Metadata`. Policies set to `None` for `pods/exec` or this group lose the record; the migration guide says so.

## Metrics

Alpha stability. No user, namespace or request labels, to bound cardinality.

| Metric | Type | Labels |
|---|---|---|
| `workload_access_requests_total` | Counter | `result` |
| `workload_access_approval_duration_seconds` | Histogram | `kind` (`initial`, `amendment`) |
| `workload_access_active_sessions` | Gauge | `verb` |
| `workload_access_session_admission_duration_seconds` | Histogram | `result` |
| `workload_access_recording_bytes` | Gauge | none: cluster total stored |
| `workload_access_recording_limit_bytes` | Gauge | `scope` |
| `workload_access_recording_failures_total` | Counter | `reason` |
| `workload_access_notification_failures_total` | Counter | none |

Per-namespace usage is shown by summing `status.recording.storedBytes` over sessions. A Warning Event is emitted on the Namespace at 80% of its limit.
