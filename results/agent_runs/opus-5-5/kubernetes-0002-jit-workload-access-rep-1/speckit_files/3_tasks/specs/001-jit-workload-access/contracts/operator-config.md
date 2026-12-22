# Contract: Operator configuration, notifications, audit and metrics

## Feature gates

| Gate | Components | Stage | Default |
|---|---|---|---|
| `WorkloadAccessRequests` | kube-apiserver, kube-controller-manager | Alpha 1.39 | false |
| `WorkloadAccessNodeTargets` | kube-apiserver, kube-controller-manager | Alpha 1.39 (depends on `WorkloadAccessRequests`) | false |

## kube-apiserver flags

| Flag | Default | Meaning |
|---|---|---|
| `--authorization-mode` / `AuthorizationConfiguration` | — | Add `WorkloadAccess` (required, FR-001). |
| `--runtime-config=access.k8s.io/v1alpha1=true` | off | Serve the API. |
| `--workload-access-max-duration` | `8h` | Cluster ceiling (≤8h). |
| `--workload-access-allowed-verbs` | `exec,attach,portforward` | Cluster ceiling. |
| `--workload-access-require-max-sessions` | `false` | Cluster ceiling. |
| `--workload-access-allow-node-targets` | `true` (only effective with node gate) | Cluster switch (FR-035). |
| `--workload-access-max-session-recording-bytes` | `16Mi` | FR-051. |
| `--workload-access-max-namespace-recording-bytes` | `1Gi` | FR-051. |
| `--workload-access-node-debug-namespace` | `kube-workload-access` | Must match KCM. |
| `--etcd-servers-overrides=access.k8s.io/workloadaccessrecordings#<urls>` | — | Optional: isolate recordings. |

## kube-controller-manager flags

| Flag | Default | Meaning |
|---|---|---|
| `--controllers=...,workloadaccess` | on when gate on | Controller name `workload-access-controller`. |
| `--workload-access-recording-retention` | `720h` | FR-050. |
| `--workload-access-node-debug-namespace` | `kube-workload-access` | Operator creates it, labelled `pod-security.kubernetes.io/enforce=privileged`, no RoleBindings. |
| `--workload-access-node-debug-image` | kubectl's default debug image | |
| `--workload-access-notification-webhook-config` | unset | kubeconfig file for the hook (FR-057). |
| `--workload-access-escalation-interval` | `10m` | sev1 escalation (FR-018). |

## Notification hook payload

`POST` JSON, one message per event, at-least-once delivery, retried with backoff; content never includes recording data.

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "type": "RequestFiled|RequestApproved|RequestDenied|RequestUpdated|AmendmentApproved|AmendmentDenied|RequestRevoked|RequestExpired|RequestCompleted|EscalationNeeded|SessionStarted|SessionEnded",
  "time": "2027-03-01T03:02:11Z",
  "request": {"namespace": "payments", "name": "inc-4821", "uid": "…", "severity": "sev1", "incidentRef": "INC-4821", "reason": "latency"},
  "requester": {"username": "alice@example.com"},
  "actor": {"username": "bob@example.com"},
  "audience": ["namespace-approvers", "cluster-approvers"],
  "diff": [{"field": "spec.targets", "added": ["Deployment/payments-worker"], "removed": []}],
  "session": {"id": 2, "verb": "exec", "pod": "payments-api-7f9c"}
}
```

## Audit

Every relevant call is already an API request and appears in the audit log; required operator policy (in the migration guide):

```yaml
- level: Metadata
  resources:
  - group: access.k8s.io
  - group: ""
    resources: ["pods/exec", "pods/attach", "pods/portforward"]
```

Annotations added: `access.k8s.io/request`, `access.k8s.io/request-uid`, `access.k8s.io/session`, `access.k8s.io/approver` (session creation); `access.k8s.io/token-jti` (issuance); `access.k8s.io/recording-read` (recording get/list/watch). The apiserver logs a warning at startup if the loaded policy would record `workloadaccessrecordings` reads at level `None`.

## Metrics (ALPHA)

`workload_access_requests_total{result=filed|approved|denied|revoked|expired|completed}`, `workload_access_approval_latency_seconds`, `workload_access_active_sessions{verb}`, `workload_access_recorded_bytes_total`, `workload_access_session_refusals_total{reason=limit|recording|unsynced|protocol|storage}`, `workload_access_recording_failures_total`, `workload_access_escalations_total`.

## Standing-access report (FR-005)

`kubectl access standing [-n NS | -A]` lists, for each JIT namespace, the subjects (User/Group/ServiceAccount) whose RoleBindings or ClusterRoleBindings grant `create` or `get` on `pods/exec`, `pods/attach` or `pods/portforward` there, with the binding and role that grant it. It evaluates rules client-side with `k8s.io/component-helpers/auth/rbac/validation` (`Covers`), so the caller needs list on namespaces and RBAC objects (cluster operator). `cluster-admin` and `system:masters` are always listed with a note that they are expected. Aggregated ClusterRoles are evaluated from their already-aggregated rules. Webhook/ABAC authorizers are out of reach and the output says so.

The migration guide (KEP + website docs) walks through: label nothing yet → bind `workload-access-requester` → run `kubectl access standing` → remove standing grants → label the namespace `access.k8s.io/mode=jit` → roll workloads once so pods carry the verified-controller marker.
