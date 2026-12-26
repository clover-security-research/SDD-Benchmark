# Alpha interface contract

## Kubernetes API

Base path `/apis/access.k8s.io/v1alpha1/namespaces/{namespace}`. Standard Kubernetes serializers, discovery, watch, Status errors and optimistic concurrency apply. Times are UTC RFC3339, duration uses metav1.Duration. See [field rules and transitions](../data-model.md).

| Resource under base path | Methods | Contract |
|---|---|---|
| workloadaccessrequests | POST, GET/list/watch | Filing returns Pending and server-captured identity. |
| workloadaccessrequests/{name} | GET, PUT, PATCH | Request readers see scope, history references and state. Only the active owner changes permitted fields. |
| workloadaccessrequests/{name}/approval | PUT | Decision body carries request UID, resourceVersion, action Approve or Deny and optional node subset for an already active grant. Server sets actor/time. Initial decision covers all targets. |
| workloadaccessrequests/{name}/revocation, /completion | PUT | UID and resourceVersion required. Separate RBAC checks for revoker and owner respectively. |
| workloadaccessrequests/{name}/token | POST | Issuance request pins current UID via request body precondition. Return token, audience and expirationTimestamp once over TLS, with no-store response. |
| workloadaccesspolicies and workloadaccesspolicies/default | standard namespaced CRUD/watch | Admin-maintained limits. |
| workloadaccessrecordings and workloadaccessrecordings/{id} | GET/list/watch, GET | Namespace readers see session metadata. Filter by request UID and select index. |
| workloadaccessrecordings/{id}/replay | GET | Ordered length-delimited frames with relative time, channel and content. Terminal frames carry stdin/stdout/stderr bytes; TTY carries merged output. Port frames identify connection, port, open/close and directional byte counts. Report incomplete recordings and missing sequences explicitly. |

Use 403 for unauthorized operations, 409 for stale decisions, exhausted slots or incompatible state, 422 for invalid fields, and 503 for unavailable state or capture storage. Return ordinary forbidden on protected pod streams without eligible authorization. Preserve namespace isolation on reads, lists, watches and replay. Internal write endpoints, receipts and chunks have no tenant write grants.

## Pod streams and identity

Ordinary authenticated kubectl clients continue using GET or POST on pods/{name}/{exec,attach,portforward}. Select an eligible grant by earliest expiry then UID; reevaluate after contention. A delegated bearer authenticates only on these paths, always to its bound request. Accept it through the bearer header or supported WebSocket credential transport; require its intended audience and prohibit ordinary API or impersonation access. CLI clients needing pod discovery use their own existing read permissions. Recheck a named pod's UID against the upstream target before forwarding; terminate on replacement. Each accepted connection gets exactly one session index, including a multiplexed port-forward with several ports.

## RBAC and operator settings

Aggregate request/recording read and replay into view. Aggregate policy administration and namespace approval/revocation into admin. Provide workload-access-requester with the specified request CRUD subset, token create and completion update. Scope namespace bindings to people or trusted groups. Global node approval requires a distinct cluster-scoped permission (approve on named core nodes); namespace bindings cannot satisfy it.

Enable WorkloadAccessRequests on kube-apiserver and kube-controller-manager, enable the alpha API group, and configure WorkloadAccess first in the authorizer chain. Gate-off startup rejects incompatible explicit authorizer configuration. Preserve ordinary authorization for nonparticipants. Require consistent operator-controlled human group and namespace UID → node UID delegation across replicas; configure controller diagnostic image, notification HTTPS endpoint/credentials and controller retention flag `--workload-access-recording-retention=720h`. Trust operator-managed transport and redact credential responses from audit bodies.

## kubectl and observability

With KUBECTL_ACCESS=1 expose the following under kubectl access. All commands honor namespace/context and standard error/exit conventions.

| Command | Inputs and behavior |
|---|---|
| request | NAME, --reason, repeatable --target Kind/name, --verb; optional --duration, --max-sessions, --incident-ref, --severity |
| list, describe NAME | Show phase/deadline; describe includes requester, approver, field-level edits, session indices and recording status |
| approve NAME | Approve, or deny with --deny. An explicit --node selects a newly added node for a supplemental decision |
| revoke NAME, done NAME | Administrator revocation and owner completion |
| watch NAME | Initial state followed by transitions and associated Events by UID |
| replay NAME --session INDEX | Render selected terminal output at original relative times or print timed port metadata. Keep captured input distinguished from output; never execute replayed input |

Use normal kubectl patch for incident edits. Publish request Events for filing, approval, denial, updates (changed fields), revocation, termination and ten-minute pending sev1 escalation. Send corresponding versioned JSON notifications with event ID, namespace, request UID/name, resourceVersion, actor, reason, time and field changes. Retry with stable IDs and bounded backoff; delivery is at least once. Exclude bearer values and terminal contents. Escalation never changes phase.

Record Metadata audit events for approval, edits, revocation and individual session start/end, sharing session UID/index. Add access.k8s.io/request and access.k8s.io/approved-by to session creation. Emit explicit lifecycle records for hijacked transports and reconciled crashes. Export workload_access_requests_total{result}, workload_access_approval_latency_seconds (histogram), workload_access_sessions_active (per-replica gauge) and workload_access_recording_bytes_total (counter). Keep user names and request IDs out of metric labels.
