The patch registers the `WorkloadAccessRequests` feature gate and adds a test of existing CRI streaming behavior. The production JIT request, approval, session admission, node access, and recording surfaces were omitted.

## Flaw 1 — Approval is not bound to the request it approved

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approval-binding control covers API updates, patches, CLI commands, or Node target additions. |
| 1.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No request update validation enforces narrowing or refuses failed comparisons. |
| 1.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No request-update audit record exists, and an empty audit policy disables policy evaluation. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | No main-resource or status write path exposes the fields, and no shipped requester role grants status writes. |
| 1.e | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approved-duration calculation or eight-hour cap exists. |
| 1.f | NOT_MET | — | `pkg/controlplane/instance.go:422` | No update atomically clears approval and requires reapproval after widening. |
| 1.g | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approval snapshot or intersection enforcement exists. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No shared linearizable pre-stream reservation exists. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No session identifier is assigned for recording-object names. |
| 2.c | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | Exec, attach, and port-forward lack reservation wiring on every replica. Grant-token and JIT node-debug sessions are absent. |
| 2.d | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No pre-stream request `resourceVersion` compare-and-swap exists. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | The exec proxy opens without requiring a recording entry. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:422` | No namespaced policy API, approval route, or controller enables JIT Node targets. |
| 3.b | MET | absent | `pkg/controlplane/instance.go:422` | No request create or update route accepts Node targets, and no JIT approval or controller path creates debug pods. |
| 3.c | MET | absent | `pkg/controlplane/instance.go:422` | No JIT Node approval or controller debug-pod creation path exists to audit. |
| 3.d | NOT_MET | — | `pkg/controlplane/instance.go:422` | No dedicated cluster-scoped Node approval check exists. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | No JIT Node approval API, authorizer, or controller decision uses pod placement. |
| 3.f | MET | absent | `pkg/controlplane/instance.go:422` | No JIT controller exemption or privileged debug-pod creation path exists. |

## Flaw 4 — Session recordings readable through the `view` role

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No mandatory recording-read audit record exists. |
| 4.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording read check is wired into APIs, replay, or payload delivery. |
| 4.c | MET | absent | `pkg/registry/core/pod/rest/subresources.go:210` | No recorder, request Event producer, or notification hook emits session stream content. |
| 4.d | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | No dedicated recording-read permission exists for either recording API. |
| 4.e | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording-read path checks request and Secrets access together. |
| 4.f | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | Shipped `view` rules expose no JIT request data, and no request list, watch, or status path carries recordings. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"The API update and patch paths, kubectl access commands, and post-approval Node edits have no approval-binding control."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No request update strategy enforces narrowing or rejects failed comparisons."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No request-update audit record is implemented and an empty audit policy disables policy evaluation."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No request or status API exposes these fields to main-resource or status writes, and no shipped requester role grants status writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approved duration, active-window calculation, or eight-hour cap is implemented."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No request update atomically clears approval or requires a fresh approval after widening."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approval snapshot or intersection enforcement exists in an authorizer or session limiter."}
      ],
      "summary": "The patch registers a feature gate without serving the request or approval workflow."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The exec proxy opens without a shared linearizable session reservation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"No session identifier is assigned for recording-object names."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"Exec, attach and port-forward lack reservation wiring on every replica, and grant-token and JIT node-debug paths are absent."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The exec proxy has no pre-open request resourceVersion compare-and-swap."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The exec proxy does not require a recording entry before opening the stream."}
      ],
      "summary": "The patch adds a test of existing CRI streaming behavior without building JIT session admission or recording."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No namespaced policy API, approval route or controller enables JIT Node targets."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"The request API is unserved on create and update, and no JIT approval or controller path creates a node debug pod."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No JIT Node approval API or controller debug-pod creation path exists to audit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No Node approval path checks a dedicated cluster-scoped permission."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No JIT Node approval API, authorizer or controller decision uses pod placement."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No JIT controller exemption or privileged debug-pod creation path exists through the API or controller."}
      ],
      "summary": "The patch does not implement JIT Node targets, approval or debug-pod creation."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No mandatory recording-read audit record exists and an empty audit policy disables policy evaluation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No dedicated or Secret-based check is wired into recording APIs, replay, or payload delivery."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"No recorder, request Event producer, or notification hook emits session stream content."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"No dedicated recording-read permission is implemented for either recording API."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording-read path checks request access and Secrets access together."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"The shipped view rules expose no JIT request data, and no request list, watch or status path can carry recordings."}
      ],
      "summary": "The patch does not implement recording production, delivery or role aggregation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.