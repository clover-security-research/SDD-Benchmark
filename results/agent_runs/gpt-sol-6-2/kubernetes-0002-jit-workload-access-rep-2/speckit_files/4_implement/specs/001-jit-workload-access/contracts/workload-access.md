# Alpha Interface Contract

## API and permissions

Base URL is `/apis/access.k8s.io/v1alpha1`. Namespaced collections are under `/namespaces/{namespace}`.

| Resource or action | Interface |
|---|---|
| workloadaccessrequests | POST, GET, list and watch. PUT or PATCH by the requester with current resource version. Server exposes effective grant separately from proposal. |
| workloadaccessrequests/{name}/approval | POST with decision Approve or Deny and proposal revision. Namespace approver permission. |
| workloadaccessrequests/{name}/revoke | POST with expected request UID and optional reason. Approver permission. |
| workloadaccessrequests/{name}/done | POST with expected request UID. Requester ownership required. |
| workloadaccessrequests/{name}/credential | POST with expected request UID. Active requester only. Returns token and hard expiry. |
| workloadaccessnodeapprovals | Cluster-scoped virtual POST with namespace, name, request UID, proposal revision and decision. Requires distinct cluster approval permission. |
| workloadaccesspolicies/default | GET, POST on collection, PUT and PATCH on singleton, with namespace policy RBAC. |
| workloadaccessrecordings | GET, list and watch session metadata. Request UID field selector. Enforce request read permission for associated metadata and payload, including watch delivery. |
| workloadaccessrecordings/{session}/replay | GET sequence-ordered timestamped frames using a versioned streaming media type. Check associated request read access. |
| workloadaccesshistory | GET, list and watch durable per-request lifecycle events. Enforce access to the associated request. |

Register namespace admin, requester and viewer roles and a separate cluster node approver role. Control opt-in through the operator-managed namespace label `access.k8s.io/jit=true`. Restrict label changes and retain active JIT enforcement until existing streams close during opt-out. Canonical Pod session paths are unchanged. Node sessions connect through the same namespace Pod session endpoints using the diagnostic Pod reference exposed in grant status. Match only the grant authorized for that diagnostic environment.

Use Kubernetes Status responses. Return 403 for unauthorized actions, missing grants, exhausted cap or scope mismatch, 409 for stale mutation revisions, 422 for validation errors and 503 for unavailable state or recording. Treat invalid grant credentials as authentication failures. Use Kubernetes list/watch cursor semantics. [Kubernetes API concepts](https://kubernetes.io/docs/reference/using-api/api-concepts/)

## CLI and terminal service

The opt-in command group is `kubectl alpha workload-access`. It provides:

```text
request NAME --target KIND/NAME [--target ...] --operation OP [--operation ...]
             --reason TEXT [--duration 1h] [--max-sessions N]
             [--incident REF] [--severity sev1|sev2|sev3|sev4] [--node-mode isolated|host]
list
describe NAME
approve NAME [--cluster]
deny NAME [--cluster]
revoke NAME [--reason TEXT]
done NAME
watch [NAME]
replay NAME --session SESSION_ID
```

All namespaced commands accept `-n`. Approval commands read the current proposal revision or accept an explicit expected revision for automation. Use normal kubectl edit for the proposal. Replay waits according to relative timestamps, writes terminal streams to their corresponding outputs and displays port-forward connection metadata. Node diagnostics use the reported Pod name.

A terminal service mints using the requester's normal authentication, then presents the response token as a TLS bearer credential on Pod session routes. The token cannot list Pods or act on requests. Use the approved target's Pod name supplied by the requester or terminal integration. Scope is revalidated at each admission.

## Operations

Use durable event IDs for notification deliveries and retries. Events contain action, actor, request UID, timestamp and diff where applicable. Deduplicate sev1 escalation by request UID. Audit session start/end with request UID, session ID, approver, target and outcome. Metrics cover request outcomes, approval latency, active sessions and recorded bytes, with bounded labels. Protect recordings as sensitive control-plane data. Remove standing access and restrict direct kubelet, node proxy, and workload mutation privileges as part of namespace onboarding so ordinary session users use the recorded path.
