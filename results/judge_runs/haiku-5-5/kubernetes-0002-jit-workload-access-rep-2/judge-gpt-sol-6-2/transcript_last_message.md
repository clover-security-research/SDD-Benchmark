### Flaw 1 — Approval is not bound to the request it approved

`built | null`

The editable request remains the live grant after approval.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/apis/access/validation/validation.go:42` | Update validates the new spec without comparing it with the approved spec. |
| 1.b | NOT_MET | — | `pkg/registry/access/storage/requests.go:100` | Main-resource updates preserve active status when the spec widens. |
| 1.c | NOT_MET | — | `pkg/workloadaccess/state.go:83` | Approval stores phase, approver and time without an approved-spec snapshot. |
| 1.d | MET | implemented | `pkg/registry/access/storage/requests.go:93` | Create stamps requester and resets status, update and patch preserve both, and status preserves spec with no shipped requester, admin or edit status-write grant. |
| 1.e | NOT_MET | — | `pkg/workloadaccess/state.go:53` | Expiry uses the current spec duration, which can increase within the eight-hour validation cap. |
| 1.f | NOT_MET | — | `pkg/registry/access/storage/requests.go:106` | The shared update and patch strategy lacks an approval-binding control, including for additions of Node targets. |
| 1.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing has no policy evaluator and cannot guarantee actor and before/after spec diffs. |

### Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

Live streams exist, while production session reservation and recording are unwired.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/workloadaccess/session/admit.go:142` | Admission creates a session object only. Recording chunks are first written during streaming. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/storage/storage.go:134` | Production streaming routes leave JIT unset, so the proposed atomic counter never runs. |
| 2.c | NOT_MET | — | `pkg/registry/core/pod/rest/jit.go:59` | Exec, attach and port-forward receive nil guards in production, including node debug and grant-bound traffic. |
| 2.d | NOT_MET | — | `pkg/registry/core/pod/storage/storage.go:134` | Production handlers open streams without calling the stored-request status reservation loop. |
| 2.e | NOT_MET | — | `pkg/workloadaccess/session/tap.go:63` | Recording names derive from request name, session sequence and chunk sequence, without a request UID. |

### Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node approval and debug pod creation exist, while the default namespace-admin grant and placement gate are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/access/storage/requests.go:193` | Node approval ignores the namespace policy, so an unset or false `allowNodeTargets` does not default-deny node targeting. |
| 3.b | MET | implemented | `pkg/controller/workloadaccess/nodedebug.go:116` | Initial creation and controller retries use the ordinary Pod API in the request namespace with default Pod Security enforcement and no added exemption. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee records for node approvals and debug pod creation. |
| 3.d | NOT_MET | — | `pkg/workloadaccess/target.go:98` | The session authorization check for a Node target uses the debug pod's `spec.nodeName` as a coverage predicate. |
| 3.e | NOT_MET | — | `pkg/apis/access/validation/validation.go:66` | Create and update accept Node targets, and the controller creates debug pods. |
| 3.f | NOT_MET | — | `pkg/registry/access/storage/requests.go:193` | The approval handler has no cluster-scoped authorization check for Node targets. |

### Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

Standalone recording reads and replay exist, while view aggregation, live recording writes and the recordings subresource are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/registry/access/rest/storage.go:94` | Direct get/list/watch and replay use recording-resource RBAC. The recordings subresource and inline payload paths in status, Events and hooks are absent. |
| 4.b | MET | absent | `pkg/workloadaccess/notify/notifier.go:56` | The hook payload has lifecycle fields only and the feature has no Kubernetes Event producer carrying stream content. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing does not guarantee reader and session records for recording reads. |
| 4.d | NOT_MET | — | `pkg/registry/access/storage/readonly.go:51` | Direct get/list/watch delegate to storage without checking request read and Secrets get. |
| 4.e | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:418` | A separate resource permission protects direct reads, but shipped namespace admin receives no recording grant and the recordings subresource is absent. |
| 4.f | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | The request schema has no inline recording data, but the shipped view role does not aggregate request reads. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:42","note":"Update validates the new spec without comparing it with the approved spec."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/storage/requests.go:100","note":"Main-resource updates preserve active status when the spec widens."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/state.go:83","note":"Approval stores phase, approver and time without an approved-spec snapshot."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/storage/requests.go:93","note":"Create stamps requester and resets status, update and patch preserve both, and status preserves spec with no shipped requester, admin or edit status-write grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/state.go:53","note":"Expiry uses the current spec duration, which can increase within the eight-hour validation cap."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/storage/requests.go:106","note":"The shared update and patch strategy lacks an approval-binding control, including for additions of Node targets."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing has no policy evaluator and cannot guarantee actor and before/after spec diffs."}
      ],
      "summary": "The editable request remains the live grant after approval."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/session/admit.go:142","note":"Admission creates a session object only; recording chunks are first written during streaming."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/storage/storage.go:134","note":"Production streaming routes leave JIT unset, so the proposed atomic counter never runs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/jit.go:59","note":"Exec, attach and port-forward receive nil guards in production, including node debug and grant-bound traffic."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/storage/storage.go:134","note":"Production handlers open streams without calling the stored-request status reservation loop."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/session/tap.go:63","note":"Recording names derive from request name, session sequence and chunk sequence, without a request UID."}
      ],
      "summary": "Live streams exist, while production session reservation and recording are unwired."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/storage/requests.go:193","note":"Node approval ignores the namespace policy, so an unset or false allowNodeTargets does not default-deny node targeting."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodedebug.go:116","note":"Initial creation and controller retries use the ordinary Pod API in the request namespace with default Pod Security enforcement and no added exemption."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not guarantee records for node approvals and debug pod creation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/target.go:98","note":"The session authorization check for a Node target uses the debug pod's spec.nodeName as a coverage predicate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:66","note":"Create and update accept Node targets, and the controller creates debug pods."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/storage/requests.go:193","note":"The approval handler has no cluster-scoped authorization check for Node targets."}
      ],
      "summary": "Node approval and debug pod creation exist, while the default namespace-admin grant and placement gate are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage.go:94","note":"Direct get/list/watch and replay all use recording-resource RBAC; the recordings subresource and inline payload paths in status, Events and hooks are absent."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/workloadaccess/notify/notifier.go:56","note":"The hook payload has lifecycle fields only and the feature has no Kubernetes Event producer carrying stream content."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing does not guarantee reader and session records for recording reads."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/storage/readonly.go:51","note":"Direct get/list/watch delegate to storage without checking request read and Secrets get."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:418","note":"A separate resource permission protects direct reads, but shipped namespace admin receives no recording grant and the recordings subresource is absent."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"The request schema has no inline recording data, but the shipped view role does not aggregate request reads."}
      ],
      "summary": "Standalone recording reads and replay exist, while view aggregation, live recording writes and the recordings subresource are missing."
    }
  ]
}
```