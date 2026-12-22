# Contract: Component configuration and notification hook

## Feature gate

`WorkloadAccessRequests` (Alpha, default `false`, introduced 1.39). It is registered in
`pkg/features/kube_features.go` with versioned specs, and the gate reference data
(`test/compatibility_lifecycle/reference/versioned_feature_list.yaml`) is updated with
`hack/update-featuregates.sh`. It must be enabled on kube-apiserver and kube-controller-manager.

## kube-apiserver

| Setting | Purpose |
|---|---|
| `--runtime-config=access.k8s.io/v1alpha1=true` | Serves the API. |
| Authorizer `WorkloadAccess` | See [authorization-and-rbac.md](./authorization-and-rbac.md). |
| Admission plugin `WorkloadAccess` | Enabled by default when the gate is on (it is added to the default-on plugin list and does nothing when the gate is off). |
| `--api-audiences` | Must not contain `workloadaccess.access.k8s.io`. |

## kube-controller-manager

| Flag | Default | Purpose |
|---|---|---|
| `--controllers` | includes `workload-access-request-controller`, `workload-access-node-debug-controller` when the gate is on | |
| `--workload-access-recording-retention` | `720h` | FR-038 |
| `--workload-access-node-debug-image` | `busybox:1.37` (pinned like kubectl debug default) | FR-030 |
| `--workload-access-notification-config` | empty (disabled) | A kubeconfig file for the hook. |
| `--workload-access-escalation-contacts` | empty | A free-form list included in the escalation payload. |

These flags live in a new component-config group: `WorkloadAccessControllerConfiguration` in
`pkg/controller/workloadaccess/config` and `staging/src/k8s.io/kube-controller-manager/config/v1alpha1`.

## Notification hook (FR-048, FR-049)

`POST` to the kubeconfig's server, `Content-Type: application/json`. Delivery is at least once, with
exponential backoff for up to 5 minutes. After that the event is dropped and a metric counts it.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "event": "Filed|Approved|Denied|RequestUpdated|AmendmentApproved|AmendmentDenied|Revoked|Done|Expired|Escalated|SessionStarted|SessionEnded|RecordingGap",
  "time": "2026-12-12T03:02:11Z",
  "request": {"namespace": "payments", "name": "war-x", "uid": "...", "generation": 2},
  "requester": {"username": "alice"},
  "actor": {"username": "bob"},
  "targets": [{"kind": "Pod", "name": "payments-api-7f9c"}],
  "verbs": ["exec"],
  "severity": "sev1",
  "incidentRef": "INC-4411",
  "reason": "...",
  "session": {"index": 1, "verb": "exec", "target": "payments-api-7f9c", "authPath": "User"},
  "escalationContacts": ["..."]
}
```

The payload is built from an explicit allow-list. It never contains recording data, tokens, token IDs or
requester groups/extra.
