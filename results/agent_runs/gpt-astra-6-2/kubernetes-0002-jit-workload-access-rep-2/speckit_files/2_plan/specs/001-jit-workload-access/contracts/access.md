# Alpha API, streaming and client contract

Base path `/apis/access.k8s.io/v1alpha1/namespaces/{namespace}`. Return Kubernetes objects, lists/watches and Status errors. Use normal content negotiation, pagination and resourceVersion. Enable API discovery only when both the feature and group version are served.

| Path relative to base | Methods and authorization |
|---|---|
| workloadaccessrequests[/{name}] | Normal create/get/list/watch/update/patch. Admit create in an enrolled namespace. Update/patch require requester identity and a current revision for scope changes. Strip server-owned fields on create, reject attempts to change them. Retained evidence remains readable after namespace opt-out. |
| workloadaccesspolicies/default | Namespace admins manage the singleton using normal API verbs (POST to collection). |
| workloadaccessrequests/{name}/approval | PUT with decision Approve or Deny, resourceVersion, reviewedScopeRevision and optional comment. Requires update on approval. Server computes the reviewed difference and stamps identity/time. |
| workloadaccessrequests/{name}/revoke and /done | POST with resourceVersion. Namespace admin may revoke. Original requester may declare done with request update permission, checked by the handler and mapped authorization attributes. Repeated identical terminal action is idempotent. |
| workloadaccessrequests/{name}/token | POST requires create on token, the live owner and active grant. Return token, audience and absolute expirationTimestamp, with Cache-Control no-store. Never put bearer values in Events, audit payloads or command logs. |
| workloadaccessrequests/{name}/history and /recording | GET paged history or ordered recording pieces by session index and sequence. Authorize via parent get permission, including custom request-reader roles. Session summaries include actual target, identities, timestamps, counts and recording availability. |
| workloadaccessrecordings | Read-only namespaced representation of recording manifests. Map read permission to parent request readership; filter list results accordingly. Storage of pieces, sessions and authority writes is internal. |

Bootstrap workload-access-requester with namespace-bindable create/get/list/watch/update/patch on requests and create on token. Aggregate reads into view and approval/revocation/policy management into admin. Dedicated cluster-wide approval uses an additional authorizer check for cluster-scoped verb approve on nodediagnostics.access.k8s.io. Namespace authority alone cannot satisfy that check. Decision writes require both the applicable authorization and trusted human identity. Return 403 for insufficient authority or inactive access, 409 for competing edits, 422 for invalid scope or policy, and 503 when authoritative state or recording is unavailable.

## Pod streaming

Unenrolled direct traffic follows existing behavior. In enrolled namespaces, match GET/POST on pods/{name}/{exec,attach,portforward}, including the secondary create authorization check for WebSocket. Select the eligible direct grant with earliest expiry, then lexicographic name. Re-evaluate live on reservation conflict. Delegated authentication pins exactly one UID. Reject its bearer format on all other operations, including discovery, impersonation and unrelated namespaces, before generic authorization or auth caches can grant access. The terminal service must negotiate the stream directly and use ordinary service-side discovery credentials separately if required. Human clients use existing kubectl stream commands and their usual Pod read rights.

Use authoritative storage and live namespace/target checks on final admission. Establish and initialize the recorder before enabling traffic. Serialize ordered frame persistence before release to either destination, apply backpressure, bound decompression and buffers and close on failure. For forwarding, persist directional accounting before releasing a bounded block, reconcile short writes and mark interrupted transfers explicitly. Record no forwarded payload. Use per-session expiry timers, fast watch cancellation and a hard local freshness deadline measured from the last verified read (e.g. refresh every 5s, abort both sockets after 20s without confirmation). Cancel stalled I/O and account for scheduling margin inside 30s. Compare lifecycle and effective end, not resourceVersion. Reconfirm node isolation on the same schedule. Fence transport to the verified pod identity and recheck recreation during negotiation.

Validate team designation and live team residency at approval and access. Absence of either requires the additional cluster decision. Reserve diagnostic pods for exact request-bound exec/attach; block unrelated grants, edits, ephemeral containers, copy-through-proxy and alternate ordinary pod access paths. The in-tree Pod Security admission adapter can accept the controller's exact live grant-bound create after validating final mutated pod shape. Bind the exception to controller identity, owner UID, node and template; preserve other admission checks. Reconciliation handles partial create/delete, node replacement and controller restart.

## kubectl and notifications

Enable the Cobra group only with KUBECTL_ACCESS=1. Support namespace, kubeconfig and context flags. Proposed grammar (repeat target flags for multiple objects):

```text
kubectl access request NAME --target KIND/NAME --verb exec [--duration 30m] --reason TEXT [--incident REF] [--severity sev1] [--max-sessions N]
kubectl access list [--pending]
kubectl access describe NAME
kubectl access approve|deny|revoke|done NAME
kubectl access watch [NAME]
kubectl access replay NAME --session INDEX
```

Approve submits the reviewed resourceVersion and scope revision; CLI must show the current diff before submission and surface conflict for fresh review. Standard kubectl edit/patch applies amendments. Replay chooses the specified index, verifies sequence and bounds, preserves timing with a monotonic clock and renders port-forward summaries. Expose the diagnostic pod name in describe.

Emit namespaced Events for Filed, Approved, Denied, RequestUpdated, Revoked and Escalated. The optional operator-configured hook receives the same reason, event ID, timestamp, namespace, request name/UID, actor and change summary as JSON over HTTPS. Use replay-safe IDs and at-least-once delivery. On session creation annotate audit with access.k8s.io/request and access.k8s.io/approved-by. Lifecycle audits include index, decision revision and close reason. Audit at Metadata for updates, decisions, revocations and session lifecycle; configure token endpoints for Metadata only.
