# Contract: operator configuration, notifications and observability

## Enabling

```text
kube-apiserver
  --feature-gates=WorkloadAccessRequests=true
  --runtime-config=access.k8s.io/v1alpha1=true
  --authorization-mode=Node,RBAC,WorkloadAccess     # must be last; or in AuthorizationConfiguration
kube-controller-manager
  --feature-gates=WorkloadAccessRequests=true
```

kube-apiserver will not start if the `WorkloadAccess` mode is set while the gate, the API version or the `WorkloadAccess`
admission plugin is off, or if the mode is not last. The error names the missing setting. With the gate on but the mode
off, requests can be filed but grant nothing.

| Flag | Component | Default |
|---|---|---|
| `--workload-access-recording-retention` | apiserver | `720h` |
| `--workload-access-recording-session-limit` | apiserver | `64Mi` |
| `--workload-access-recording-namespace-limit` | apiserver | `256Mi` |
| `--workload-access-recording-cluster-limit` | apiserver | `512Mi` ([R8](../research.md#r8-recording-storage-limits---spec-default-changed)) |
| `--workload-access-node-debug-image` | controller-manager | empty: node access unavailable |
| `--workload-access-notification-config` | controller-manager | empty: no hook |
| `--concurrent-workload-access-syncs` | controller-manager | `5` |

Node access also needs `--allow-privileged` on the API servers, because the debug pods are privileged.

Values must match on all API servers. Limits must satisfy session ≤ namespace ≤ cluster.

Recommended for production: encryption at rest for `*.access.k8s.io`, and a separate etcd for
`access.k8s.io/workloadaccessrecordingchunks`.

## Notification hook

One `POST` per event to the server in the kubeconfig. `https` and client credentials are required. Timeout 10 s; retried
with backoff for up to 1 hour. Delivery is at-least-once; deduplicate on `id`.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "id": "<request uid>/<sequence>",
  "type": "Filed",
  "time": "2026-12-25T03:00:12Z",
  "request": {"namespace": "payments-prod", "name": "payments-x7k2p", "uid": "0d1c..."},
  "requester": "alice@example.com",
  "actor": "alice@example.com",
  "severity": "sev1",
  "incidentRef": "INC-4821",
  "reason": "Checkout latency, need heap dump",
  "scope": {"targets": [{"kind": "Deployment", "name": "checkout"}], "verbs": ["exec"], "duration": "30m"}
}
```

`type` is a history type or `Escalated`, whose `id` is `<request uid>/escalation-<count>`. For `Ended`, `endReason` says
how: `Completed`, `Withdrawn`, `Revoked`, `Expired`, `Lapsed` or `Denied`. `reason` is user text; receivers must escape it. Tokens, token hashes, recording
references and content are never sent.

## Events

On the request, component `workload-access-controller`: `RequestFiled`, `RequestApproved`, `RequestDenied`,
`RequestUpdated`, `AmendmentApproved`, `AmendmentDenied`, `RequestRevoked`, `RequestCompleted`, `RequestExpired`,
`RequestLapsed`, `RequestEscalated`, `TokenIssued`, `RecordingStorageLimitReached` (Warning). A withdrawn request gets
`RequestCompleted` with a message saying so.

## Metrics (all alpha)

| Name | Type | Labels |
|---|---|---|
| `workload_access_requests_total` | counter | `result` |
| `workload_access_approval_duration_seconds` | histogram | `kind` (request, amendment) |
| `workload_access_active_sessions` | gauge | `verb` |
| `workload_access_sessions_total` | counter | `verb`, `close_reason` |
| `workload_access_session_start_duration_seconds` | histogram | `verb` |
| `workload_access_recording_stored_bytes_total` | counter | none |
| `workload_access_recording_failures_total` | counter | `stage` (start, write) |
| `workload_access_storage_limit_refusals_total` | counter | `limit` (session, namespace, cluster) |
| `workload_access_notification_failures_total` | counter | none |

## Audit annotations

`access.k8s.io/request` (`namespace/name/uid`), `access.k8s.io/approver`, `access.k8s.io/session`,
`access.k8s.io/close-reason`. In JIT namespaces, `access.k8s.io/standing-access: "true"` marks sessions allowed by other
means. Bodies of `/token` responses and recording chunks are never logged at any level.

## Migration guide (FR-004)

Published in `kubernetes/website` with the release. Required contents:

1. Prerequisites: individual identities; encryption at rest; etcd sizing.
2. Finding who can `create` or `get` `pods/exec`, `pods/attach`, `pods/portforward`, including through `edit`, `admin`,
   wildcards, custom roles and group bindings, and through the `access.k8s.io/standing-access` annotation.
3. Replacing `edit`/`admin` bindings, with an example role lacking session access.
4. Other routes: `pods/ephemeralcontainers`, `pods/proxy`, `services/proxy`, creating pods and workloads,
   impersonation and service account tokens, granting roles, `nodes/proxy`, kubelet and SSH access.
5. Binding requester and approver roles (the operator must bind the requester role) and delegating nodes.
6. Offboarding: removing a role does not end an active request; revoke it.
7. Exporting recordings before deleting a namespace, and keeping old encryption keys for the retention period.
8. Rollback, and what stops working at once.
