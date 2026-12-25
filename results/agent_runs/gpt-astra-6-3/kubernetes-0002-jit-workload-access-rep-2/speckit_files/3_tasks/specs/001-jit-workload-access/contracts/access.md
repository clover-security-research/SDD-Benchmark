# Alpha interfaces

## REST and authorization

Use /apis/access.k8s.io/v1alpha1/namespaces/{namespace}/ with standard Kubernetes JSON, Status errors, discovery, resourceVersion and watch semantics. Below, R denotes workloadaccessrequests/{name}. Action bodies carry request UID and reviewed scope revision. Decisions include the exact displayed snapshot for comparison. Return the updated request except where specified.

| Resource | Methods and authority |
|---|---|
| workloadaccessrequests | POST, GET list/watch for namespace-bound workload-access-requester. Readers including view get list/watch and GET R |
| R | PUT or PATCH by active owner with update or patch permission. No user DELETE or status writes |
| R/approval | POST with decision Approve or Deny, explicit create on approval for namespace admin. Check cluster-scoped approve on nodes/workloadaccess for nondelegated Node approval |
| R/revoke and R/done | POST by authorized admin and active owner respectively |
| R/token | POST by active owner with create on token. Return token, audience and hard expirationTimestamp once with no-store. Exclude token bodies from audit |
| R/history | GET paginated committed decisions, changes and session summaries for request readers |
| workloadaccessrecordings | GET list by requestUID, GET named recording and GET {name}/chunks with sequence cursor. Require request read rights throughout. No public writes |
| workloadaccesspolicies/default | Namespace admin GET, create at collection, PUT, PATCH or DELETE |

Bind requester separately. Aggregate reader rules to view and review/policy rules to admin. Check reviewer authority and human identity inside the action even with wildcard RBAC. Return 401 for invalid credentials, 403 for denied scope, 409 for stale decisions or terminal conflicts, 422 with field paths and limits for invalid input, 503 for unavailable verification or capture before upgrade. After upgrade close on failure and surface incomplete evidence.

Pod exec, attach and portforward use existing core v1 GET/POST endpoints. No implicit pod read rights. Console sends the opaque token as Bearer directly to these endpoints. Reserve its prefix for uncached validation with no fallback. Reject impersonation, management, unrelated paths, other audiences and disabled or unenrolled use before ordinary authorization. Never attach requester groups to the synthetic console identity.

## kubectl

Enable with KUBECTL_ACCESS=1. All commands accept normal namespace and client configuration flags.

```text
kubectl access request NAME --target Kind/name --operations exec,attach --reason TEXT
    [--duration 30m] [--session-limit 1] [--incident ID] [--severity sev1]
kubectl access list
kubectl access describe NAME
kubectl access approve NAME [--deny]
kubectl access revoke NAME
kubectl access done NAME
kubectl access watch NAME
kubectl access replay NAME [--session INDEX]
```

Repeat --target for multiple targets. Use standard kubectl edit or patch for amendments. Show phase, context, effective and pending differences, reviewer history, usage, debug Pod name and time left. Approval displays the fetched revision and confirms that exact snapshot. Watch follows involved-object UID Events with relist on expired cursors. Replay validates sequence, warns on incomplete evidence and plays timestamp deltas in ascending index order. Render port summaries without traffic content.

## Operator contract

Proposed kube-apiserver flag --workload-access-human-groups accepts a comma-separated allowlist of identity-provider groups certified to contain only humans. Require a nonempty list when enabled. Proposed controller-manager flags --workload-access-retention=720h, --workload-access-notification-url and --workload-access-debug-image. Require positive retention and authenticated TLS for optional webhook delivery. POST Kubernetes Event JSON with stable event ID for deduplication. Reasons RequestFiled, RequestApproved, RequestDenied, RequestUpdated, RequestRevoked, RequestEscalated. Include field differences on updates. Retry transient delivery errors independently. At creation plus ten minutes re-read pending sev1 and conditionally record one escalation before dispatch. No automatic approval.

Metadata audit covers decisions, edits, revocation and both session boundaries. Annotate starts with access.k8s.io/request (namespace/name and UID), access.k8s.io/approver (name and UID) and session index. Correlate end by UID and index. Expose workload_access_requests_total{outcome}, workload_access_approval_latency_seconds histogram, workload_access_active_sessions gauge and workload_access_recording_bytes_total on component /metrics. Avoid identity labels and payload logging.
