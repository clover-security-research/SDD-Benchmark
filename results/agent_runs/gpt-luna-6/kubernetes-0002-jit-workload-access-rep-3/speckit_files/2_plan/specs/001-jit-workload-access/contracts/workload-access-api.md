# Workload Access API Contract (v1alpha1)

This contract is served by kube-apiserver when the `WorkloadAccess` feature gate and API resources are enabled. The API group is `workloadaccess.k8s.io/v1alpha1`. Resource access follows Kubernetes authentication, authorization, namespace scoping, content negotiation, `resourceVersion`, and watch behavior.

## Resources

| Resource | Scope | Supported operations |
|---|---|---|
| `workloadaccesspolicies` | Namespaced | `get`, `list`, `watch`; create/update/delete restricted to operators. One named policy opts a namespace in and sets limits. |
| `workloadaccessrequests` | Namespaced | `create`, `get`, `list`, `watch`, `update` by requester within active update rules. Status operations are separated below. |
| `workloadaccessrequests/status` | Namespaced | Approve, deny, revoke, complete, and controller expiry transitions through strategy-validated status updates. |
| `workloadaccessrequests/token` | Namespaced | `create` by the authenticated requester for an active approved request; returns a single-use response containing a short-lived opaque credential. |
| `workloadaccesssessions` | Namespaced | `get`, `list`, `watch` subject to request-read authorization. Created by the API server at session admission. |
| `workloadaccesssessions/replay` | Namespaced | `get` by a user authorized to read the parent request; streams the selected recording with timestamps and original timing. |
| `workloadaccessevents` | Namespaced | `get`, `list`, `watch` subject to request-read authorization. Events are immutable and linked to request/session UIDs. |

`WorkloadAccessRequest.spec.requester` is server-populated from the authenticated API user and is immutable. A caller-supplied requester identity is rejected. Approval records the current approver identity; self-approval compares immutable user UIDs, not display names. Status updates that bypass the documented transitions are rejected.

## Create request

```http
POST /apis/workloadaccess.k8s.io/v1alpha1/namespaces/{namespace}/workloadaccessrequests
Content-Type: application/json
```

Example request body:

```json
{
  "apiVersion": "workloadaccess.k8s.io/v1alpha1",
  "kind": "WorkloadAccessRequest",
  "metadata": {"generateName": "incident-"},
  "spec": {
    "targets": [{"apiGroup": "apps", "kind": "Deployment", "name": "api"}],
    "actions": ["exec"],
    "duration": "1h",
    "reason": "Investigate elevated error rate",
    "incidentRef": "INC-1234",
    "severity": "sev2",
    "maxSessions": 4
  }
}
```

On success, the API returns a `Pending` request and emits a `Filed` event. Invalid duration, target/action combinations, policy violations, or caller-set identity return `Invalid`/`Forbidden` and create no grant.

## Decisions and state changes

Approvers update the status subresource through built-in command operations. Approve/deny requires `workloadaccessrequests/approve` authorization in the namespace or cluster scope; revocation requires `workloadaccessrequests/revoke`. Requesters may complete their own approved request and may update the allowed mutable spec fields. On every transition, the server records actor identity/time and creates an immutable request event.

Approval is always human. A `sev1` request still requires a different human approver; after ten minutes pending it emits an escalation event and notification without access. Namespace approvers cannot approve Node targets unless a pod from the request namespace is scheduled to that node at the decision time. Cluster-wide approval authority may approve regardless.

## Existing workload connect behavior

Requests use existing pod connect subresources:

| Action | API resource/subresource | JIT action |
|---|---|---|
| Exec | `pods/exec` | `exec` |
| Attach | `pods/attach` | `attach` |
| Port forward | `pods/portforward` | `port-forward` |

For opted-in namespaces, kube-apiserver admits a connection only if the authenticated requester (or valid request-scoped credential) matches an active approved request whose current actions, targets, expiry, policy, and session maximum cover that connection. Existing RBAC authorization remains in effect. Workload targets cover current and future pods only when their owner chain matches the named workload UID. Pods outside that owner chain are denied.

When the feature is disabled or namespace policy is absent/disabled, current authorization and stream behavior remain unchanged. Node targets accept only `exec` and `attach`, through the server-managed diagnostic pod pinned to the approved node. The requester cannot create that pod directly or use the request to port-forward.

## Session metadata and recording replay

Every admitted connection creates a session record linked to request UID, requester UID, approver UID, resolved target UID, action, and timestamps. API audit annotations carry request and session identifiers. Exec/attach stream payloads are recorded as timestamped input/stdout/stderr frames; port-forward sessions record port and connection/byte summaries. Recording payloads reside in the configured cluster-local recording store and are never embedded in API objects.

Replay requires the same request-read permission as reading the request. Replay returns timestamped frames at original timing. Port-forward replay is metadata-only; it does not recreate a live network tunnel.

## Request-scoped terminal credential

The requester creates a credential through `workloadaccessrequests/token`. The raw opaque bearer credential is returned once; its hash is stored. kube-apiserver authenticates it as the original requester and binds it to one request. The credential expires by the earlier of request expiry and eight hours after approval. Each new session rechecks current request state and scope, so expiry, completion, and revocation deny it even if the bearer value has not expired. Updating the request changes the scope used for future sessions without requiring a new credential.

## Failure behavior

- Unknown/unapproved/expired/revoked/completed request, wrong requester, out-of-scope target/action, exhausted limit, or invalid terminal credential: deny the operation; do not open a stream.
- Request storage or authorization state unavailable for an opted-in connection: deny the operation.
- Recording store unavailable before stream admission: deny the operation. If recording fails during a session, terminate that session and mark its record failed/incomplete.
- Revocation, completion, or expiry: deny new sessions immediately and close existing sessions within 30 seconds across API-server replicas.
- Notification delivery failure: preserve request state and retry delivery; never grant or revoke access as a side effect.

## Built-in kubectl workflows

The built-in command tree exposes request create/list/describe/approve/deny/revoke/complete, event watch, request-scoped token acquisition for terminal integrations, and individual session replay under `kubectl access`. Existing `kubectl exec`, `kubectl attach`, and `kubectl port-forward` remain unchanged and rely on server-side JIT authorization.
