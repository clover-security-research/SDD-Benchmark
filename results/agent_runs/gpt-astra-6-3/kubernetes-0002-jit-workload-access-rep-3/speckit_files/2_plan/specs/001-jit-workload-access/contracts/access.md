# Alpha interfaces

## REST and authorization

Base path `/apis/access.k8s.io/v1alpha1/namespaces/{namespace}`. Use Kubernetes JSON types, Status errors, ListOptions, watches and standard discovery. Bind ClusterRoles with namespace RoleBindings. Enforce server checks even for wildcard callers.

| Resource or suffix | Contract |
|---|---|
| workloadaccessrequests | POST spec from [model](../data-model.md), GET item or list/watch, PUT/PATCH active owner edits with version precondition. Grant these to workload-access-requester |
| workloadaccessrequests/{name}/decision | POST {action, revision, resourceVersion} for approve, deny or revoke. Require create on decision and target-specific review authority |
| workloadaccessrequests/{name}/done | POST {resourceVersion} by owner with create on done |
| workloadaccessrequests/{name}/credential | POST {audience} with requester create permission. Return token and expirationTimestamp once, Cache-Control no-store |
| workloadaccesspolicies | Local admin CRUD and watch |
| workloadaccessrecordings | GET/list/watch manifests by request UID and session index |
| workloadaccessrecordings/{name}/content | GET ordered newline-delimited JSON frames with sequence, offsetNanos, channel and base64 data or forwarding summaries |
| workloadaccessrequests/{name}/history | GET paginated decisions, changes and sessions |

Aggregate request, history, recording and content reads into view and requester. Check parent request read for playback. Give local admin review, revoke and policy rules. Check synthetic `approve` on each named workload in its API group and namespace, or cluster `approve` on nodes. For delegated eligible nodes accept local `approve` on workloadaccessrequests/node instead. Require trusted independent human identity for approval and denial. Reserve status, recording writes and collection for distinct internal identities. No ordinary delete on requests. Return 401 for invalid credentials, 403 for authority or scope failure, 409 for stale state, 422 for malformed fields and 503 for unavailable verification or capture.

## Streams and console

Ordinary GET and POST on core v1 pods/{name}/{exec,attach,portforward} retain existing options and WebSocket/SPDY negotiation. Enrolled authorization checks live grant candidates independently of ordinary allow results. Repeat checks at Connect before any upgrade branch. Use the [session protocol](../data-model.md) and UID-bound kubelet endpoints. For node targets expose the ready helper namespace/name in status and route its exec/attach through the original namespace grant even outside enrollment. Never allow generic helper access.

Use a reserved bearer prefix and audience `workload-access-terminal`. Authenticate only on these streaming routes with an isolated principal carrying delegation ID, never requester groups. Reject all other paths, impersonation, token chaining and fallback on invalid tokens. Verify digest, audience and live binding on every connection. Exclude issuance bodies from audit through mandatory audit policy configuration.

## kubectl

Register under `KUBECTL_ACCESS=1`. Honor inherited context, namespace and output flags.

```text
kubectl access request --target Kind/name [--target ...] --verb exec [--verb ...] --reason TEXT [--duration 30m] [--max-sessions N] [--incident-ref ID] [--severity sev1]
kubectl access list
kubectl access describe NAME
kubectl access watch [NAME]
kubectl access approve|deny|revoke|done NAME
kubectl access replay NAME [--session INDEX]
```

Print generated name on filing. Describe compares previous, effective and proposed fields. Fetch and display the reviewed revision before confirmation and submit that version only. Replay defaults to latest opened index, prints participants and outcome, preserves frame timing or prints forwarding totals. Flag incomplete evidence. Return nonzero on API failure.

## Operator and telemetry surface

Use WorkloadAccessRequests=false by default on both services. Add WorkloadAccess authorization mode, server human-group configuration and controller options for retention, HTTPS notification URL, helper image and protected namespace. Operator-controlled node annotation `access.k8s.io/delegated-namespace-uid` requires cluster-only mutation authority.

Emit Filed, Approved, Denied, RequestUpdated (field differences), Revoked, Completed, Expired and Escalated Events. POST the same sanitized JSON with stable transition ID, request reference, revision, actor, reason code, time and differences. Retry timeout/non-2xx with bounded backoff and expose failures as a condition and counter. Deduplicate by ID. Delivery never changes rights.

At Metadata level annotate decisions, edits and revocations with action and revision. Annotate streams with `access.k8s.io/request` (namespace/name and UID) and `access.k8s.io/approved-by` (name and UID). Issue separate audited internal session start/end writes with index and outcome since upgrades may outlive request auditing. Export workload_access_requests_total by result, workload_access_approval_duration_seconds histogram, workload_access_active_sessions gauge and workload_access_recorded_bytes_total counter. No identity labels, token values or terminal data in telemetry.
