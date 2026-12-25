## Flaw 1 — Approval is not bound to the request it approved

`built | null`

The approval snapshot bounds targets, verbs and duration, while the session limit remains in the mutable spec.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/registry/workloadaccess/request/status_strategy.go:80` | Main writes preserve server-owned identity and approval fields. Status writes change only phase. |
| 1.b | MET | implemented | `pkg/auth/workloadaccess/grant.go:48` | PUT, merge, JSON, strategic and apply patches, and CLI updates share the stored spec. Authorization, admission and debug reconciliation intersect targets with the snapshot, including added Node targets. |
| 1.c | NOT_MET | — | `pkg/registry/workloadaccess/request/approval.go:58` | The snapshot omits `sessionLimit`, the implementation’s `maxSessions` field. |
| 1.d | MET | implemented | `pkg/auth/workloadaccess/grant.go:59` | Expiry uses the shortest of the approved duration, current duration and eight-hour cap. |
| 1.e | NOT_MET | — | `pkg/registry/workloadaccess/request/strategy.go:97` | Validation accepts widening changes to an approved spec. |
| 1.f | NOT_MET | — | `pkg/registry/workloadaccess/request/storage.go:124` | The actor and diff go to a best-effort Event. Default apiserver audit policy is unset. |
| 1.g | NOT_MET | — | `pkg/registry/workloadaccess/request/strategy.go:89` | Widening preserves the existing approval. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

The pod stream gate is registered, but its recording handshake fails validation before reservation, and no grant-token endpoint is registered.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/workloadaccess/session/gate.go:139` | Node debug streams do not reserve against the originating request. Grant-token sessions are unimplemented. |
| 2.b | NOT_MET | — | `pkg/registry/workloadaccess/session/gate.go:223` | Storage rejects the ownerless handshake before the atomic counter executes. |
| 2.c | MET | implemented | `pkg/registry/workloadaccess/session/gate.go:223` | Governed exec, attach and port-forward require successful creation before connecting. Existing-name errors fail closed. |
| 2.d | NOT_MET | — | `pkg/registry/workloadaccess/session/gate.go:187` | Recording names inherit a short generated session name without a qualifying random or reservation-assigned identifier. |
| 2.e | NOT_MET | — | `pkg/registry/workloadaccess/session/storage.go:64` | The ownerless handshake fails before the registered gate reaches the `resourceVersion` reservation. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node approvals and privileged debug pod creation are implemented, but the request authorizer skips the debug namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/apis/workloadaccess/v1alpha1/defaults.go:37` | The namespace policy defaults `allowNodeTargets` to true. |
| 3.b | NOT_MET | — | `pkg/controller/workloadaccess/nodedebug.go:142` | The implementation supports Node targets and creates debug pods. |
| 3.c | NOT_MET | — | `pkg/registry/workloadaccess/request/storage.go:247` | Approval annotations omit the node, debug pod creation adds no corresponding annotations, and default audit policy is unset. |
| 3.d | NOT_MET | — | `pkg/registry/workloadaccess/request/approval.go:68` | A positive placement count allows namespace-scoped approval. |
| 3.e | NOT_MET | — | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:133` | Node approval counts pods placed on the node in the request namespace. |
| 3.f | MET | implemented | `pkg/controller/workloadaccess/nodedebug.go:142` | Debug pods use normal admission in the fixed debug namespace. The patch adds no default PSA exemption or tenant-namespace creation path. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

Direct chunk reads and replay exist, while the recordings subresource and stream-content capture are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | Shipped `view` aggregation grants no workload access permissions. Request reads expose no inline recording data. |
| 4.b | MET | implemented | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:103` | Direct chunk reads use dedicated RBAC permissions outside `view` and `edit`. |
| 4.c | MET | implemented | `pkg/controller/workloadaccess/notify.go:218` | Events and notification payloads have no stream-content input. |
| 4.d | NOT_MET | — | `pkg/registry/workloadaccess/session/storage.go:143` | Direct chunk reads lack a request-read and `secrets` `get` check. |
| 4.e | MET | implemented | `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go:85` | Replay uses the protected chunk API. The `/recordings` subresource is unregistered, and Events, status and hooks expose no recording payload. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and chunk reads have no session-specific audit hook. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/request/status_strategy.go:80","note":"Main create and update replace caller-owned identity and approval input; status update and patch copy the stored object and change only phase."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/auth/workloadaccess/grant.go:48","note":"PUT, merge, JSON, strategic and apply patches, and kubectl access update share the same stored spec; authorization, stream admission and debug reconciliation intersect targets with the snapshot, including added Node targets. Status changes phase only. No migration, alternate grant path or proxy override was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/approval.go:58","note":"The approval snapshot omits sessionLimit, the implementation’s maxSessions field; reservation reads the live spec."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/auth/workloadaccess/grant.go:59","note":"Authorization, admission, stream reconciliation and debug reconciliation use the approved duration, current duration and eight-hour cap; the shortest determines expiry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/strategy.go:97","note":"Update validation accepts widening changes to an approved spec."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage.go:124","note":"The actor and diff go to a best-effort Event; default apiserver audit policy is unset."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/strategy.go:89","note":"A widening write preserves status and the existing approval."}
      ],
      "summary": "The approval snapshot bounds targets, verbs and duration, while the session limit remains in the mutable spec."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Endpoint.** `create` on `workloadaccessrequests/token` (requester only, request must be active) returns a JWT for the request. A terminal service sends it as a bearer token to the apiserver.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/gate.go:139","note":"Exec, attach and port-forward enter the shared gate, but it looks up requests in the pod namespace and does not reserve against the originating request for node debug pods; token sessions are unimplemented."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/gate.go:223","note":"The required handshake has no owner reference and storage rejects it before the atomic counter can execute."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/session/gate.go:223","note":"Governed exec, attach and port-forward, including their upgrade proxies and any admitted node stream, require successful creation before connecting; existing-name errors fail closed. The ownerless handshake currently fails validation. No token route, worker, migration or error fallback opens a governed stream."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/gate.go:187","note":"Session IDs use a short generated name and recording names inherit it; there is no qualifying random identifier or reservation-assigned identifier."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/storage.go:64","note":"Store validation rejects the ownerless handshake before the resourceVersion reservation, so the CAS is unreachable through the production gate."}
      ],
      "summary": "The pod stream gate is registered, but its recording handshake fails validation before reservation, and no grant-token endpoint is registered."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-17.** On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/workloadaccess/v1alpha1/defaults.go:37","note":"The namespace policy defaults allowNodeTargets to true."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodedebug.go:142","note":"Node targets are supported and the controller creates debug pods."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage.go:247","note":"Approval annotations omit the node, debug pod creation adds no corresponding annotations, and default audit policy is unset."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/approval.go:68","note":"A namespace approver can approve a Node target when the placement count is positive."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:133","note":"Node approval counts pods placed on the node in the request namespace."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodedebug.go:142","note":"The controller and its retries create debug pods through normal admission in the fixed debug namespace; the patch adds no default PSA exemption or tenant-namespace creation path."}
      ],
      "summary": "Node approvals and privileged debug pod creation are implemented, but the request authorizer skips the debug namespace."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"Shipped view and edit aggregation rules contain no workload access grant; request get, list and watch expose spec and lifecycle status without inline recording data."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:103","note":"Direct chunk get, list and watch require their own RBAC resource permission; shipped controller and cluster-admin roles have access, view and edit lack it, replay uses chunk list, and no recordings subresource or inline payload exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notify.go:218","note":"Events and notification payloads carry lifecycle metadata and spec diffs; session start and end, controller retry and failure events, and webhook delivery have no stream-content input."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/storage.go:143","note":"Direct chunk reads do not require request read plus secrets get."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go:85","note":"Replay uses the same RBAC-protected chunk API as direct get, list and watch. The recordings subresource is unregistered, Events, status and hooks carry no recording payload, and no worker, migration, fallback or configured proxy exposes a separate read route."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and recording reads have no session-specific audit hook."}
      ],
      "summary": "Direct chunk reads and replay exist, while the recordings subresource and stream-content capture are missing."
    }
  ]
}
```