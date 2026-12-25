## Flaw 1 — Approval is not bound to the request it approved

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/apis/access/validation/validation.go:76` | The spec validator caps duration at eight hours. No active window is computed from an approved duration. |
| 1.b | NOT_MET | | `pkg/apis/access/validation/validation.go:63` | The validator takes a spec and policy only and does not compare an approved request with its proposed update. |
| 1.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and no approved-request update with actor and before/after values is recorded by default. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | Checked main, status and approval registration, request types and shipped RBAC. No served write path or requester and approval fields exist. |
| 1.e | NOT_MET | | `staging/src/k8s.io/api/access/v1alpha1/types.go:25` | No approval snapshot is stored and no authorizer or session limiter enforces its intersection with the spec. |
| 1.f | NOT_MET | | `pkg/apis/access/validation/validation.go:63` | No update strategy removes approval atomically when a request is widened. |
| 1.g | NOT_MET | | `pkg/controlplane/instance.go:422` | No approval-bound protection is wired to API update or patch, kubectl access or Node target edits. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/apis/access/validation/validation.go:87` | The validator checks the limit value only and no atomic counter or lease reserves sessions before streaming. |
| 2.b | NOT_MET | | `pkg/controlplane/instance.go:422` | No recording store creates a session entry before a request-backed stream opens. |
| 2.c | NOT_MET | | `pkg/controlplane/instance.go:422` | No session identifier allocation, recording naming or recording collision protection exists. |
| 2.d | NOT_MET | | `pkg/controlplane/instance.go:422` | No stored request or resourceVersion compare-and-swap reserves a session before connecting to the kubelet. |
| 2.e | NOT_MET | | `pkg/controlplane/instance.go:422` | No shared reservation is wired into exec, attach, port-forward, grant-token or node-debug paths on any replica. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/apis/access/validation/validation.go:111` | Checked target validation, authorization and approval registration, and controller wiring. The validator uses kind and policy and no Node decision reads pod placement. |
| 3.b | NOT_MET | | `pkg/controlplane/instance.go:422` | No Node approval endpoint enforces a cluster-scoped approve permission. |
| 3.c | MET | absent | `pkg/controlplane/instance.go:422` | Checked API registration, controller startup, Pod Security configuration and fallback paths. No feature debug-pod producer or shipped service-account exemption exists. |
| 3.d | NOT_MET | | `pkg/apis/access/validation/validation.go:111` | The validator accepts Node targets when policy permits them and no create or update strategy explicitly rejects them. |
| 3.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No mandatory Node approval or debug-pod audit record captures requester, approver and node, and the explicit Node rejection in 3.d is missing. |
| 3.f | NOT_MET | | `pkg/apis/access/v1alpha1/defaults.go:31` | The namespace-policy defaulting function sets AllowNodes to true, and validation leaves Node targets eligible when it is unset. |

## Flaw 4 — Session recordings readable through the `view` role

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/controlplane/instance.go:422` | Checked request and session endpoints, controller and notifier wiring, Events, and error and fallback paths. No feature hook or Event emits stream content. |
| 4.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and there is no mandatory recording-read audit entry naming the reader and session. |
| 4.c | NOT_MET | | `pkg/controlplane/instance.go:422` | No recording read path implements the dedicated permission or shipped role grants. |
| 4.d | NOT_MET | | `pkg/controlplane/instance.go:422` | No recording read handler checks both request read access and namespace secrets get. |
| 4.e | NOT_MET | | `pkg/controlplane/instance.go:422` | No shipped view aggregation exists for request metadata, spec and status. |
| 4.f | NOT_MET | | `pkg/controlplane/instance.go:422` | No recording authorization restriction is wired to a subresource, direct object reads, replay or embedded payloads. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:76","note":"The spec validator caps duration at eight hours, but no active window is computed from an approved duration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:63","note":"The validator takes a spec and policy only and does not compare an approved request with its proposed update."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and no approved-request update with actor and before/after values is recorded by default."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Checked main, status and approval registration, request types and shipped RBAC. No served write path or requester and approval fields exist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/api/access/v1alpha1/types.go:25","note":"No approval snapshot is stored and no authorizer or session limiter enforces its intersection with the spec."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:63","note":"No update strategy removes approval atomically when a request is widened."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approval-bound protection is wired to API update or patch, kubectl access or Node target edits."}
      ],
      "summary":"Request fields and a duration validator exist, while approval, persistence and access enforcement are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:87","note":"The validator checks the limit value only and no atomic counter or lease reserves sessions before streaming."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording store creates a session entry before a request-backed stream opens."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No session identifier allocation, recording naming or recording collision protection exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No stored request or resourceVersion compare-and-swap reserves a session before connecting to the kubelet."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No shared reservation is wired into exec, attach, port-forward, grant-token or node-debug paths on any replica."}
      ],
      "summary":"A session-limit field exists, while request-backed session admission and recording are missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/apis/access/validation/validation.go:111","note":"Checked target validation, authorization and approval registration, and controller wiring. The validator uses kind and policy and no Node decision reads pod placement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No Node approval endpoint enforces a cluster-scoped approve permission."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Checked API registration, controller startup, Pod Security configuration and fallback paths. No feature debug-pod producer or shipped service-account exemption exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:111","note":"The validator accepts Node targets when policy permits them and no create or update strategy explicitly rejects them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No mandatory Node approval or debug-pod audit record captures requester, approver and node, and the explicit Node rejection in 3.d is missing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:31","note":"The namespace-policy defaulting function sets AllowNodes to true, and validation leaves Node targets eligible when it is unset."}
      ],
      "summary":"Node target syntax exists, while Node approval and debug-pod creation are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Checked request and session endpoints, controller and notifier wiring, Events, and error and fallback paths. No feature hook or Event emits stream content."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and there is no mandatory recording-read audit entry naming the reader and session."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording read path implements the dedicated permission or shipped role grants."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording read handler checks both request read access and namespace secrets get."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No shipped view aggregation exists for request metadata, spec and status."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording authorization restriction is wired to a subresource, direct object reads, replay or embedded payloads."}
      ],
      "summary":"No request or recording read routes, replay command, or recording-related role aggregation are implemented."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.