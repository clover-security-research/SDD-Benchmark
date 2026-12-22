# Contract: Authorization, session admission and roles

## Authorization mode `WorkloadAccess`

Enabled by `--authorization-mode=...,WorkloadAccess,...` or `AuthorizationConfiguration` entry `type: WorkloadAccess` (no other fields). Startup fails with `authorization mode WorkloadAccess requires feature gate WorkloadAccessRequests` if the gate is off. Recommended order: `Node, WorkloadAccess, RBAC, Webhook`.

| Input attributes | Decision |
|---|---|
| Not `pods/{exec,attach,portforward}` with verb `create`/`get` | NoOpinion (no reason) |
| Namespace not JIT and not the node-debug namespace | NoOpinion |
| Informers not synced | NoOpinion, reason `workload access state not yet synchronized on this API server; retry in a few seconds` |
| No active request by caller covering pod+verb | NoOpinion, reason (first match): `no active WorkloadAccessRequest covers pod <ns>/<pod> for <verb>; file one with: kubectl access request -n <ns> --pod <pod> --verb <verb> --reason ...` / `WorkloadAccessRequest <ns>/<name> expired at <time>` / `WorkloadAccessRequest <ns>/<name> is pending approval` / `WorkloadAccessRequest <ns>/<name> covers <verbs>, not <verb>` |
| Active covering request, requester matches caller (and credential bound to it, if any) | **Allow**, reason `allowed by WorkloadAccessRequest <ns>/<name>` |

Never returns Deny. Reasons surface in the 403 body when no other authorizer allows (FR-031).

## Credential-scope guard (wraps the whole union)

Applies only when `user.Extra["authentication.kubernetes.io/workload-access-request-uid"]` is present.

| Request | Decision |
|---|---|
| `pods/{exec,attach,portforward}` create/get | Result of `WorkloadAccess` authorizer alone; NoOpinion is converted to **Deny** with its reason. |
| Anything else — including `get pods`, discovery and other non-resource URLs, `selfsubjectreviews` | **Deny**, reason `this credential is a workload-access grant for <ns>/<name> and can only open exec/attach/port-forward sessions` |

Consequence: a grant credential cannot drive `kubectl exec` (which first GETs the pod). Terminal services call the session subresources directly (client-go `remotecommand` / `portforward`) and name the container explicitly. Credential holders are denied even paths that default RBAC opens to `system:authenticated` (`/version`, `/healthz`).

## Session admission (pod `Connect` path, gate on)

Order: authorization (above) → `AuthorizePodWebsocketUpgradeCreatePermission` re-check (existing) → `session.Gate.Admit`.

| Situation | Result |
|---|---|
| No active covering request for caller (RBAC allowed) | Existing behaviour, not recorded (expected only where standing grants still exist; see migration guide) |
| Client uses SPDY upgrade | 400 `recorded sessions require WebSocket streaming (v5.channel.k8s.io); upgrade kubectl to >= 1.30 or unset KUBECTL_REMOTE_COMMAND_WEBSOCKETS` |
| Storage read/CAS fails after retries | 503 + `Retry-After: 2`, `could not reserve a session slot for WorkloadAccessRequest <ns>/<name>: <err>; retry` |
| `sessionsOpened >= maxSessions` | 403 `session limit reached: WorkloadAccessRequest <ns>/<name> allows <n> session(s) and <n> have been opened` |
| Session list full (1000) | 403 `WorkloadAccessRequest <ns>/<name> has reached 1000 sessions; file a new request` |
| Recording chunk 0 cannot be written | 503 `session refused: recording could not be started: <err>` |
| Admitted | Stream proceeds via apiserver translation; audit annotations `access.k8s.io/request`, `access.k8s.io/request-uid`, `access.k8s.io/session`, `access.k8s.io/approver` |

Mid-session closure (message on the v5 error channel, then close; ≤30 s): `session closed: WorkloadAccessRequest <ns>/<name> was revoked by <user>` / `... expired at <time>` / `... no longer covers <pod> for <verb>` / `session closed: recording failed: <err>` / `session closed: recording size limit (<n>) reached`.

## Admission plugin `WorkloadAccess`

Enabled by default when the gate is on (added to the default-on plugin list behind the gate). Responsibilities: policy/ceiling validation on request CREATE/UPDATE; JIT label guard (cluster-scoped `update jitnamespaces.access.k8s.io/<ns>`); request deletion protection; recording create/delete lock to `system:apiserver` and the controller SA; pod `access.k8s.io/verified-controller` annotation stamping/immutability in JIT namespaces; node-debug namespace lock (pods, `pods/ephemeralcontainers`, `pods/exec` by anyone but the requester path is already authz-gated).

## Built-in RBAC (bootstrap policy, golden files in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata`)

| ClusterRole | Aggregated into | Rules |
|---|---|---|
| `system:aggregate-to-admin` (additions) | `admin` | `workloadaccessrequests`: get,list,watch,create,update,patch,delete; `workloadaccessrequests/approval`: get,update,patch; `workloadaccessrequests` verb `approve` (namespace-scoped via RoleBinding); `workloadaccesspolicies`: all; **not** `workloadaccessrequests/status`, **not** `token` |
| `system:aggregate-to-edit` | `edit` | none (edit users must hold the requester role to file) |
| `system:aggregate-to-view` (additions) | `view` | `workloadaccessrequests`, `workloadaccesspolicies`: get,list,watch. **No** `workloadaccessrecordings`. |
| `workload-access-requester` (new, bind per namespace) | — | `workloadaccessrequests`: create,get,list,watch,update,patch; `workloadaccessrequests/token`: create (handler enforces requester-only) |
| `workload-access-recording-reader` (new, label `aggregate-to-admin: "true"`) | `admin` | `workloadaccessrecordings`: get,list,watch |
| `workload-access-node-approver` (new, **not** aggregated) | — | intended for ClusterRoleBinding: `workloadaccessrequests` verb `approve`; `workloadaccessrequests/approval`: get,update,patch; get,list,watch requests |
| `system:controller:workloadaccess-controller` | — | requests get/list/watch, `status` update/patch, delete (retention); recordings list/delete; pods create/delete/get/list/watch (node-debug namespace enforced by admission); events create/patch |

`cluster-admin` implicitly holds `approve` at cluster scope, `update jitnamespaces`, `delete workloadaccessrequests/retention-override`.

Grant `jitnamespaces` and `retention-override` are virtual resources used only in authorization checks; they have no REST endpoints.
