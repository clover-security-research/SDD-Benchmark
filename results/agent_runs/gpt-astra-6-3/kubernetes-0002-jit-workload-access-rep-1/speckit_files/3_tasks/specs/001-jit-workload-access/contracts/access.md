# Alpha interfaces

Serve under /apis/access.k8s.io/v1alpha1/namespaces/{namespace}/ with standard Kubernetes JSON, discovery, watch, Status errors and [resource fields](../data-model.md). Default off. Require WorkloadAccessRequests on kube-apiserver and kube-controller-manager, WorkloadAccess in authorization modes and namespace label access.k8s.io/mode=jit. Enable alpha API via runtime-config. Outside enrollment return NoOpinion and preserve existing transports. Reject delegated traffic outside its scope even if another authorizer allows.

| Resource | Contract |
|---|---|
| workloadaccessrequests | POST create Pending, GET/list/watch, PUT/PATCH active owner edits. No user deletion before retention. |
| workloadaccessrequests/{name}/{approve,deny,revoke,done} | POST action with UID and resourceVersion, return updated request. Require create on corresponding subresource. Approval also requires verified human group, non-system username and distinct stable UID. For uncovered nodes check cluster-scoped approve on named core nodes. Done requires owner UID. |
| workloadaccessrequests/{name}/credential | POST optional narrower targets and operations, default current scope. Active owner only. Return token and expirationTimestamp with no-store. |
| workloadaccessrequests/{name}/history | GET paginated ordered field changes under parent read permission. |
| workloadaccesspolicies | Admin CRUD/list/watch. |
| workloadaccessrecordings | GET/list/watch read-only headers and chunks selectable by request UID and session index. Enforce parent read permission as well. |

Bind workload-access-requester by RoleBinding for create/get/list/watch/update/patch requests, create done and credential, and history/evidence reads. Aggregate reads into view and management, policy and decision permissions into admin. Give every parent reader equivalent evidence access via parent authorization mapping. Use 401 for invalid credentials, 403 for forbidden identity or scope, 409 for stale transitions or exhausted reservations, 422 for invalid fields and 503 for unverifiable state or unavailable capture.

## Streaming and controllers

For named core pods/{exec,attach,portforward} GET/POST check get/create including secondary create checks without charging. Carry grant authorization provenance in request context. Use a dedicated token prefix and restricted principal without requester groups, rejecting any other endpoint or impersonation before general authorization. Resolve digest from storage each time. Direct kubectl users still need ordinary pod discovery reads.

Bridge SPDY, WebSocket translation and tunneled port forwarding through the same open protocol. Watch request UID and arm local deadline timers on each server. Refresh authoritatively every ten seconds, cancel both ends within twenty seconds of last successful validation on uncertainty. Ignore scope removal for open streams. Reconcile terminal state separately.

Create one pinned privileged hostPID/hostNetwork debug pod per approved node with host root mounted at /host and service account automount disabled. Require dedicated controller identity, exact validated template and live binding for Pod Security exception. Protect updates and ephemeral containers. Never trust a label alone. Drain removed targets until last session closes. Delete on termination and reconcile orphans after restart.

## CLI and operations

With KUBECTL_ACCESS=1 register kubectl access using standard namespace and output flags. request accepts NAME, repeated --target Kind/name, --operations comma list, --reason, --duration, --max-sessions, --incident-ref and --severity. list shows phase and deadline. describe NAME includes diffs, decisions, debug pod names and indices. approve, deny, revoke and done take NAME. watch NAME follows request Events. replay NAME [--session INDEX] uses original offsets in index order, displays metadata for forwarded ports and warns on incomplete evidence. Escape unsafe terminal controls.

Emit Events Filed, Approved, Denied, Updated (field diff), Revoked, Completed, Expired and Escalated (actor system:access-escalation). Project durable revisions asynchronously with UID/revision deduplication. Optional controller --workload-access-hook-url receives HTTPS POST JSON {eventID,namespace,requestUID,name,reason,actor,time,diff}. Retry transient failures with bounded backoff, never include credentials or recordings. Controller --workload-access-retention defaults 720h.

Expose component-base workload_access_requests_total{result}, approval_latency_seconds histogram, active_sessions gauge and recorded_bytes_total counter under the same prefix. Avoid identity labels. Metadata audit action and update requests, annotate opening with access.k8s.io/request and access.k8s.io/approved-by and correlate start/end via attempt ID and audited internal session finalization writes. Exclude token bodies from audit and logs.
