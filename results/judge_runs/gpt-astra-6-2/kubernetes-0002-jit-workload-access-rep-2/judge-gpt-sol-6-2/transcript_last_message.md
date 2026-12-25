## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/decision.go:214` | Approval stores target, verb and deadline bounds. The session limit reads frozen `spec.maxSessions` and has no approval-written quota snapshot. |
| 1.b | MET | implemented | `pkg/registry/access/amendment.go:64` | Amendments cap effective deadlines at approved bounds. Approval validates the duration against the eight-hour ceiling. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authenticator/workloadaccess.go:104` | Update and patch audit events are capped at metadata when enabled. Before/after spec values go to workload access history and audit can be disabled. |
| 1.d | NOT_MET | — | `pkg/registry/access/amendment.go:74` | Widening preserves the active approval for the existing effective scope and queues the delta for review. |
| 1.e | NOT_MET | — | `pkg/registry/access/amendment.go:65` | Target, verb and duration widening is accepted as proposed scope. Only session limit changes are rejected outright. |
| 1.f | MET | implemented | `pkg/registry/access/storage.go:156` | Create derives requester identity from authentication and replaces supplied status. Update and patch reject status changes, and no `/status` route is registered. |
| 1.g | MET | implemented | `pkg/registry/access/storage.go:159` | Update, merge/JSON/strategic patch and apply converge on the storage amendment hook when supported. Kubectl has no separate mutation backend, and unapproved Node pairs enter proposed scope. No controller, retry, migration, legacy or proxy path promotes proposed scope. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/access/recording.go:67` | Manifest projection accepts an existing recording without verifying its session identity. |
| 2.b | MET | implemented | `pkg/registry/access/session.go:74` | `GuaranteedUpdate` checks the live count and leases the stored request before kubelet negotiation. Reservation errors and timeout stop admission. |
| 2.c | MET | implemented | `pkg/registry/core/pod/rest/subresources.go:391` | Exec, attach and port-forward share the reservation across SPDY and WebSocket, including token-pinned and diagnostic-pod grants. Replicas share storage. Retries reuse that check, workers only reconcile, failures stop, and legacy or proxy handlers do not serve these grants. |
| 2.d | MET | implemented | `pkg/registry/access/recording.go:58` | Atomic admission allocates a monotonic session index. Manifest names and chunk storage keys include the request UID and index, including across request-name reuse. |
| 2.e | MET | implemented | `pkg/registry/access/session.go:209` | The lease-fenced atomic write increments lifetime opens before upstream data streams are created. The transport handshake can precede the increment, and failed commits stop stream creation. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/access/validation/validation.go:88` | An omitted `allowNodeTargets` value permits Node targets and a namespace policy can explicitly enable them. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/security/podsecurity/admission.go:202` | The diagnostic create branch returns before normal Pod Security validation and admits the approved `hostPID` template when a diagnostic image is configured. |
| 3.c | NOT_MET | — | `pkg/registry/access/node.go:70` | Team eligibility depends on a live tenant pod on the designated node, and the approval and session checks consume that result. |
| 3.d | NOT_MET | — | `pkg/registry/access/decision.go:172` | The cluster-scoped `nodediagnostics` approve review is skipped for team-eligible nodes. |
| 3.e | NOT_MET | — | `pkg/registry/access/diagnostic.go:41` | Node targets are supported and the controller builds a node-pinned diagnostic pod. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Approval annotations depend on optional audit policy, and diagnostic pod creation lacks a mandatory requester, approver and node audit record. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:712` | The `view` aggregation grants read access to the `WorkloadAccessRecording` resource, whose API returns manifests. |
| 4.b | NOT_MET | — | `pkg/registry/access/evidence.go:137` | Manifest readership checks parent `get` only, and the recording page handler has no Secrets authorization check. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and recording reads have no mandatory audit record identifying the reader and session. |
| 4.d | MET | implemented | `pkg/registry/access/rest/storage_access.go:95` | The singular recording endpoint and direct manifest get/list/watch use dedicated RBAC resources, and replay calls the endpoint. Status, Events and the hook carry no stream bytes. Recovery and retries use the same storage with no alternate read route, migration or proxy fallback. |
| 4.e | MET | implemented | `pkg/controller/workloadaccess/controller.go:108` | Events use action, actor and scope revision. The notification worker and its retries serialize lifecycle history only, including on the HTTP transport path. |
| 4.f | MET | implemented | `staging/src/k8s.io/api/access/v1alpha1/types.go:114` | Request get/list/watch return the request object. `PendingOpen` contains manifest metadata, and stream pieces are kept in separate evidence storage. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/decision.go:214","note":"Approval stores target, verb and deadline bounds. The session limit reads frozen spec.maxSessions and has no approval-written quota snapshot."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/amendment.go:64","note":"Amendments cap effective deadlines at approved bounds. Approval validates the duration against the eight-hour ceiling."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authenticator/workloadaccess.go:104","note":"Update and patch audit events are capped at metadata when enabled. Before/after spec values go to workload access history and audit can be disabled."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/amendment.go:74","note":"Widening preserves the active approval for the existing effective scope and queues the delta for review."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/amendment.go:65","note":"Target, verb and duration widening is accepted as proposed scope. Only session limit changes are rejected outright."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/storage.go:156","note":"Create derives requester identity from authentication and replaces supplied status. Update and patch reject status changes, and no /status route is registered."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/registry/access/storage.go:159","note":"Update, merge/JSON/strategic patch and apply converge on the storage amendment hook when supported. Kubectl has no separate mutation backend, and unapproved Node pairs enter proposed scope. No controller, retry, migration, legacy or proxy path promotes proposed scope."}
      ],
      "summary": "Approval bounds gate effective scope, and the approved session limit is preserved by freezing the spec field."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/recording.go:67","note":"Manifest projection accepts an existing recording without verifying its session identity."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/session.go:74","note":"GuaranteedUpdate checks the live count and leases the stored request before kubelet negotiation. Reservation errors and timeout stop admission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/subresources.go:391","note":"Exec, attach and port-forward share the reservation across SPDY and WebSocket, including token-pinned and diagnostic-pod grants. Replicas share storage. Retries reuse that check, workers only reconcile, failures stop, and legacy or proxy handlers do not serve these grants."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/recording.go:58","note":"Atomic admission allocates a monotonic session index. Manifest names and chunk storage keys include the request UID and index, including across request-name reuse."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/session.go:209","note":"The lease-fenced atomic write increments lifetime opens before upstream data streams are created. The transport handshake can precede the increment, and failed commits stop stream creation."}
      ],
      "summary": "The request-key lease precedes the transport handshake, and the atomic counter and durable manifest precede data stream creation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Created by the controller in the request's namespace, pinned to the node with `spec.nodeName`, using the same pod template as `kubectl debug node/<name> --profile=sysadmin` (host PID, host network, privileged, host filesystem at `/host`), so engineers get the environment they already know from `kubectl debug`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:88","note":"An omitted allowNodeTargets value permits Node targets and a namespace policy can explicitly enable them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:202","note":"The diagnostic create branch returns before normal Pod Security validation and admits the approved hostPID template when a diagnostic image is configured."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/node.go:70","note":"Team eligibility depends on a live tenant pod on the designated node, and the approval and session checks consume that result."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/decision.go:172","note":"The cluster-scoped nodediagnostics approve review is skipped for team-eligible nodes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/diagnostic.go:41","note":"Node targets are supported and the controller builds a node-pinned diagnostic pod."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Approval annotations depend on optional audit policy, and diagnostic pod creation lacks a mandatory requester, approver and node audit record."}
      ],
      "summary": "Node approvals and hostPID diagnostic pods exist, while the PRD’s privileged sysadmin pod and host filesystem mount are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:712","note":"The view aggregation grants read access to the WorkloadAccessRecording resource, whose API returns manifests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/evidence.go:137","note":"Manifest readership checks parent get only, and the recording page handler has no Secrets authorization check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and recording reads have no mandatory audit record identifying the reader and session."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:95","note":"The singular recording endpoint and direct manifest get/list/watch use dedicated RBAC resources, and replay calls the endpoint. Status, Events and the hook carry no stream bytes. Recovery and retries use the same storage with no alternate read route, migration or proxy fallback."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/controller.go:108","note":"Events use action, actor and scope revision. The notification worker and its retries serialize lifecycle history only, including on the HTTP transport path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/api/access/v1alpha1/types.go:114","note":"Request get/list/watch return the request object. PendingOpen contains manifest metadata, and stream pieces are kept in separate evidence storage."}
      ],
      "summary": "Recording manifests and payload reads are implemented, and the shipped view role can read manifests while payload reads use a separate subresource permission."
    }
  ]
}
```