# Workload Access API Contract

This contract describes the proposed alpha Kubernetes REST surface for `workloadaccess.k8s.io/v1alpha1`. Standard Kubernetes authentication, authorization, content negotiation, resource versions, watch semantics, and status error responses apply. The feature is served only when the `WorkloadAccess` feature gate is enabled.

## Resources

### WorkloadAccessRequests

Base path: `/apis/workloadaccess.k8s.io/v1alpha1/namespaces/{namespace}/workloadaccessrequests`

| Method | Path | Access and behavior |
|---|---|---|
| `POST` | collection | Create a pending request. Server derives requester identity from authentication; reject caller-supplied requester identity. Apply defaults and validate namespace opt-in and policy. |
| `GET` | collection or `{name}` | List/read according to request-read authorization. Includes request scope, decision, event history, and session summaries. |
| `WATCH` | collection or `{name}` | Watch request and decision state using Kubernetes watch semantics. |
| `PUT` / `PATCH` | `{name}` | Requester may update targets, actions, duration, and optional context while active. Server derives identity, validates policy, appends field-level history, and leaves current sessions open. |
| `POST` | `{name}/approval` | Authorized different person submits `WorkloadAccessDecision` with `decision: Approve` or `Deny` and optional message. Server records identity/time. Node approval checks placement; namespace approval is rejected when a cluster operator is required. |
| `POST` | `{name}/completion` | Requester marks their active request complete. Prevents new sessions and cancels open sessions. |
| `POST` | `{name}/revocation` | Authorized namespace approver or cluster operator revokes an active request. Prevents new sessions and cancels open sessions. |
| `POST` | `{name}/token` | Only the authenticated requester may obtain a terminal-service credential for an active request. Response is `WorkloadAccessToken` and is non-cacheable. |

Approval, completion, revocation, and token endpoints are action subresources. They do not permit clients to patch server-managed status directly. The precise Kubernetes REST storage interfaces and RBAC verbs must match existing API machinery conventions during implementation.

### WorkloadAccessPolicies

Base path: `/apis/workloadaccess.k8s.io/v1alpha1/namespaces/{namespace}/workloadaccesspolicies`

The collection is namespaced and accepts only the singleton name `default`. Namespace administrators may read and update duration, required/maximum session limit, allowed actions, and node-target policy, subject to cluster RBAC. Only cluster operators control namespace opt-in on the Namespace object.

### WorkloadAccessSessions

Base path: `/apis/workloadaccess.k8s.io/v1alpha1/namespaces/{namespace}/workloadaccesssessions`

Sessions are created and updated by the API server and lifecycle controller. Clients may list and read them only when authorized to read the owning request. Client create, update, patch, and delete are forbidden. Session metadata includes request and user attribution, concrete target/action, start/end times, port-forward metadata, and recording reference/digest/retention deadline.

Recording path: `/apis/workloadaccess.k8s.io/v1alpha1/namespaces/{namespace}/workloadaccesssessions/{name}/recording`

`GET` streams the finalized recording in the versioned recording envelope, requires request-read authorization, and is unavailable after retention cleanup. Interactive records contain timestamped input/output frames; port-forward records contain connection metadata only. The endpoint never returns sink credentials.

## Request shapes

### WorkloadAccessDecision

```json
{
  "apiVersion": "workloadaccess.k8s.io/v1alpha1",
  "kind": "WorkloadAccessDecision",
  "decision": "Approve",
  "message": "Incident response approval"
}
```

The authenticated user is the approver; caller-supplied identity or decision time is rejected. Valid decisions are `Approve` and `Deny`.

### WorkloadAccessToken response

```json
{
  "apiVersion": "workloadaccess.k8s.io/v1alpha1",
  "kind": "WorkloadAccessToken",
  "status": {
    "token": "<short-lived bearer token>",
    "expirationTimestamp": "<RFC3339 timestamp>"
  }
}
```

The token is scoped to the request and requester, has a terminal-service audience, is not valid beyond the request expiry, and expires no later than eight hours after approval. The response must include `Cache-Control: no-store`; the token must not appear in audit annotations, events, or logs.

### WorkloadAccessRequest example

```yaml
apiVersion: workloadaccess.k8s.io/v1alpha1
kind: WorkloadAccessRequest
metadata:
  name: incident-2026-0042
  namespace: payments
spec:
  targets:
  - apiVersion: v1
    kind: Pod
    name: payments-api-0
  actions:
  - exec
  duration: 1h
  reason: Investigate elevated error rate
  incidentReference: INC-2026-0042
  severity: sev2
  sessionLimit: 1
```

`requester` is intentionally omitted; the API server records it from the authenticated request. Workload targets may instead name a Deployment, StatefulSet, DaemonSet, or Job and then cover its current/future Pods for the active grant. Node targets cannot request `port-forward`.

## Authorization and lifecycle invariants

- A request cannot grant broader actions or targets than its accepted spec and namespace policy.
- An opted-in namespace denies streaming requests without a matching active request, including callers with standing RBAC grants; non-opted-in namespaces retain existing behavior.
- Self-approval and approval by an unauthorized person return `403 Forbidden`; invalid state transitions return `409 Conflict`; scope/policy violations return `422 Unprocessable Entity` with field-specific causes.
- Session admission atomically checks request phase, expiry, request scope, policy, and concurrent session capacity before proxying to a kubelet.
- A decision or accepted update is visible through resource watch and immutable request history. Revocation, completion, and expiry prevent new sessions immediately and cancel active sessions within 30 seconds.
- Credential use always checks current request state and scope. Token expiry alone does not define authorization.
- The system stores request/session metadata in Kubernetes resources, but recording payloads in the configured sink. Sink unavailability prevents starting a JIT session.

## Notification webhook

The operator-configured HTTPS webhook receives one JSON event for each committed request filing, decision, update, revocation, session start/end, and automated escalation. Payloads contain `apiVersion`, event UID, event type, timestamp, request UID/namespace/name, actor identity, and a minimal redacted summary. They do not contain session input/output, credentials, or recording payloads. Delivery uses bounded retries; a webhook outage does not roll back API state. The endpoint and credentials are control-plane configuration, never namespace policy fields.
