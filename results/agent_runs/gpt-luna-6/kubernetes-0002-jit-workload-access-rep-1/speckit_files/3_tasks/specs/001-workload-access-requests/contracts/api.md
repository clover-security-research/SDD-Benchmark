# API Contract: `access.k8s.io/v1alpha1`

All endpoints require normal Kubernetes authentication and API authorization. They are served only when the `WorkloadAccessRequests` alpha feature gate is enabled. A namespaced `WorkloadAccessPolicy` with `spec.enabled: true` turns on JIT enforcement for pod streaming in that namespace. The API server uses authenticated identity; fields supplied by a client cannot override requester or approver identity.

## Resources

| Resource | Scope | Purpose |
|---|---|---|
| `workloadaccessrequests` | Namespaced | Create and inspect requests; current scope and lifecycle state |
| `workloadaccesspolicies` | Namespaced | Namespace opt-in and access constraints |
| `workloadaccessrequests/events` | Namespaced subresource | Read immutable request lifecycle and field-level update history |
| `workloadaccessrequests/sessions` | Namespaced subresource | Read session metadata and recording references |

Lifecycle events and session records are persisted by API-server-owned operations. Clients cannot forge their actor, timestamps, request association, session recording reference, or immutable fields.

## Operations

| Operation | Request | Authorization and behavior |
|---|---|---|
| Create request | `POST /apis/access.k8s.io/v1alpha1/namespaces/{ns}/workloadaccessrequests` | Requires `create` on `workloadaccessrequests`; server captures requester and creates `Pending` state plus `Submitted` event. |
| Read/list/watch requests | Standard `GET` collection/item/watch paths | Requires normal `get`, `list`, or `watch`; return requester, scope, decision, current state, and timestamps. |
| Approve | `POST .../workloadaccessrequests/{name}/approve` | Requires `create` on `workloadaccessrequests/approve`; caller UID must differ from requester. Node request with no qualifying namespace pod requires cluster-level `create` on `workloadaccessrequests/approve-cluster`. Sets the named approver and activates the request. |
| Deny | `POST .../workloadaccessrequests/{name}/deny` | Requires `create` on `workloadaccessrequests/deny`; caller cannot be requester. Requires optional human-readable decision reason. |
| Update active scope | `PATCH .../workloadaccessrequests/{name}/scope` | Requester only, checked by authenticated UID. May change targets, actions, and duration within policy/eight-hour limits. Existing sessions continue; new sessions immediately use the updated scope. Server appends field-level `Updated` event. |
| Complete | `POST .../workloadaccessrequests/{name}/complete` | Requester only; prevents new sessions and closes active sessions within 30 seconds. |
| Revoke | `POST .../workloadaccessrequests/{name}/revoke` | Requires `create` on `workloadaccessrequests/revoke`; prevents new sessions and closes active sessions within 30 seconds. |
| Read history | `GET .../workloadaccessrequests/{name}/events` | Same request read authorization; returns ordered lifecycle events. |
| Read sessions | `GET .../workloadaccessrequests/{name}/sessions` | Same request read authorization; returns session metadata. Interactive recording retrieval is separately authorized against this request. |
| Obtain credential | `POST .../workloadaccessrequests/{name}/credential` | Requester only; returns a one-time, audience-bound bearer credential. Expiry is capped by current request expiry and eight hours from original approval. |
| Create node session | `POST .../workloadaccessrequests/{name}/node-session` | Requester only, active node request only. Creates a server-managed debug pod pinned to the approved node and associated with the request. |
| Create/update policy | Standard namespaced resource CRUD | Namespace administration is governed by Kubernetes RBAC. A missing/disabled policy leaves ordinary authorization unchanged. |

Every accepted operation records a corresponding immutable event. A failed notification does not roll back an operation. A request/session is not admitted if the recording sink cannot initialize; failure while streaming terminates that session.

## Streaming authorization contract

For an enabled namespace, the JIT authorizer governs `pods/exec`, `pods/attach`, and `pods/portforward`, including both `get` and `create` authorization checks used for WebSocket upgrade methods. It allows a stream only when authenticated UID, active request, target UID/ownership, requested action, current policy, expiry, and session limit all match. A standing RBAC grant cannot independently authorize these subresources. For all other requests and namespaces without active policy, authorization delegates to the configured Kubernetes authorizer.

Workload targets resolve against current controller ownership and pod placement at each stream admission. Named pod and workload UIDs prevent a replacement object with the same name from inheriting a request. Port-forward to a node debug session is unsupported.

## Error behavior

- Invalid duration, target/action combination, scope, or policy conflict returns `422 Invalid` with the field and applicable limit.
- Requester self-approval or an unauthorized decision returns `403 Forbidden`.
- A missing, terminal, expired, or out-of-scope request returns `403 Forbidden` for a stream attempt with a message naming the failed scope condition without disclosing other users' requests.
- A stale resource version returns `409 Conflict`; clients refetch before retrying.
- Recording sink unavailable returns `503 Service Unavailable`; no unrecorded stream starts.
- A repeated transition on a terminal request returns `409 Conflict` with its current phase.

## Recording access and retention

Recording bytes are fetched by a request-scoped recording endpoint using the reader's normal request-history permission. Exec/attach replay preserves event order and recorded timestamps. Port-forward history exposes start/end, port, and byte counts only. Default retention is 30 days after request termination; cluster operator configuration may change the period. Expired payloads are deleted by the cleanup controller.

## Audit and metrics

API audit events for lifecycle and stream admission include request UID and session UID annotations where available; the standard audit user identity is authoritative for the acting user. Approval and session records retain requester and approver UID/name snapshots. Prometheus metrics expose aggregate values with bounded labels only:

- `workload_access_requests_total{outcome}` for approved, denied, completed, revoked, and expired requests.
- `workload_access_approval_duration_seconds` histogram from submission to approval/denial.
- `workload_access_sessions_active{action}` gauge.
- `workload_access_recording_bytes_total{action}` counter.

No metric label contains request UID, user identity, approver, or namespace.
