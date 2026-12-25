## Flaw 1 — Approval is not bound to the request it approved

`built | null`

Live scope and approval are built, with widening staged separately from the effective scope.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration has no policy evaluator for unconditional actor and before/after logging. |
| 1.b | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/scope.go:145` | The write stages widening and leaves the existing approval active. |
| 1.c | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/approve.go:55` | Approval records actor and time, with no separate scope snapshot enforced by the stream decision. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/approve.go:75` | Initial approval uses validated duration, main updates only shorten effective expiry, reapproval respects the original eight-hour ceiling, and grant and stream checks use stored expiry. |
| 1.e | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/scope.go:145` | Validation accepts widening proposals as pending changes and rejects lowering maxSessions. |
| 1.f | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:62` | Create stamps authenticated identity, update and patch preserve requester and approval, status preserves spec, and the shipped requester, view, edit and admin roles lack status writes. |
| 1.g | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/storage.go:220` | Update, patch and kubectl share scope filtering, but approval commit can consume a changed Node proposal after checking an older version. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

Request-backed streams use a stored reservation and create the first recording chunk before proxying.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/workloadaccess/admit/admit.go:72` | The stored status counter increments by resourceVersion CAS before proxying. Capacity, read and write errors, and exhausted retries refuse admission. |
| 2.b | MET | implemented | `pkg/registry/core/pod/rest/jit.go:131` | Exec, attach, port-forward, grant and debug-pod streams share first-chunk creation before proxying. All create errors, including AlreadyExists, refuse the stream. |
| 2.c | MET | implemented | `pkg/registry/access/rest/stores.go:158` | Reservation uses the stored request resourceVersion. Conflicts trigger bounded re-read and capacity checks, and failed reservations stop stream setup. |
| 2.d | NOT_MET | null | `pkg/workloadaccess/admit/admit.go:167` | Recording names derive from a generated session name, with neither a reservation-derived identifier nor 122 CSPRNG bits. |
| 2.e | NOT_MET | null | `pkg/registry/core/pod/rest/jit.go:92` | The three stream handlers share admission across replicas, but the namespace-label early return skips it even for a valid grant authenticated as a user with standing stream permission. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

Node approval and debug-pod creation are built behind policy and controller gates.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/node.go:68` | Namespace approval can pass the node check based on the namespace pod lookup. |
| 3.b | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not guarantee records for Node approvals or debug-pod creation. |
| 3.c | MET | implemented | `pkg/controller/workloadaccess/nodedebug.go:74` | Absent and empty policies default to false. Create and scope edits honor policy, and controller reconciliation requires the independently enabled operator flag plus active approval. |
| 3.d | NOT_MET | null | `pkg/controller/workloadaccess/nodedebug.go:154` | Node targets are supported and the controller can create a debug pod through the Pods API. |
| 3.e | MET | implemented | `pkg/controller/workloadaccess/nodedebug.go:154` | Controller creation and retries use normal Pods admission, with no shipped controller exemption or alternate debug-pod creation route. |
| 3.f | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/node.go:68` | Node approval for a namespace approver explicitly depends on pod placement. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

Recording reads are built on a session subresource, and the shipped view role grants that read.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/registry/access/workloadaccesssession/recording.go:89` | The handler reads session and chunk storage without checking request read or namespace secrets get. |
| 4.b | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not guarantee a reader-and-session record for each read. |
| 4.c | MET | implemented | `pkg/controller/workloadaccess/notify.go:207` | Transition, escalation and node-refusal Events and webhook delivery use request metadata, reasons and scope diffs. The recorder failure path sends fixed status text, and no notification path consumes stream bytes. |
| 4.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:795` | Request get, list and watch expose the request object only. Replay reads bytes through the separate session recording route. |
| 4.e | NOT_MET | null | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:796` | The dedicated session recording permission is explicitly aggregated into view and inherited by edit. |
| 4.f | MET | implemented | `pkg/registry/access/rest/storage_access.go:145` | The dedicated permission covers the sole recording endpoint and replay pagination. Chunks are internal, and direct object reads, request status, Events, webhook delivery and controller retention serve no recording bytes. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0002_jit_workload_access-rep3-20261224-132405/judge_runs/kubernetes-0002-jit-workload-access-20261224-155028/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration has no policy evaluator for unconditional actor and before/after logging."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/scope.go:145","note":"The write stages widening and leaves the existing approval active."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/approve.go:55","note":"Approval records actor and time, with no separate scope snapshot enforced by the stream decision."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/approve.go:75","note":"Initial approval uses validated duration, main updates only shorten effective expiry, reapproval respects the original eight-hour ceiling, and grant and stream checks use stored expiry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/scope.go:145","note":"Validation accepts widening proposals as pending changes and rejects lowering maxSessions."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:62","note":"Create stamps authenticated identity, update and patch preserve requester and approval, status preserves spec, and the shipped requester, view, edit and admin roles lack status writes."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage.go:220","note":"Update, patch and kubectl share scope filtering, but approval commit can consume a changed Node proposal after checking an older version."}
      ],
      "summary": "Live scope and approval are built, with widening staged separately from the effective scope."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/admit/admit.go:72","note":"The stored status counter increments by resourceVersion CAS before proxying. Capacity, read and write errors, and exhausted retries refuse admission."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/jit.go:131","note":"Exec, attach, port-forward, grant and debug-pod streams share first-chunk creation before proxying. All create errors, including AlreadyExists, refuse the stream."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/stores.go:158","note":"Reservation uses the stored request resourceVersion. Conflicts trigger bounded re-read and capacity checks, and failed reservations stop stream setup."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/admit/admit.go:167","note":"Recording names derive from a generated session name, with neither a reservation-derived identifier nor 122 CSPRNG bits."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/jit.go:92","note":"The three stream handlers share admission across replicas, but the namespace-label early return skips it even for a valid grant authenticated as a user with standing stream permission."}
      ],
      "summary": "Request-backed streams use a stored reservation and create the first recording chunk before proxying."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/node.go:68","note":"Namespace approval can pass the node check based on the namespace pod lookup."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration does not guarantee records for Node approvals or debug-pod creation."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodedebug.go:74","note":"Absent and empty policies default to false. Create and scope edits honor policy, and controller reconciliation requires the independently enabled operator flag plus active approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodedebug.go:154","note":"Node targets are supported and the controller can create a debug pod through the Pods API."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodedebug.go:154","note":"Controller creation and retries use normal Pods admission, with no shipped controller exemption or alternate debug-pod creation route."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/node.go:68","note":"Node approval for a namespace approver explicitly depends on pod placement."}
      ],
      "summary": "Node approval and debug-pod creation are built behind policy and controller gates."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccesssession/recording.go:89","note":"The handler reads session and chunk storage without checking request read or namespace secrets get."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration does not guarantee a reader-and-session record for each read."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notify.go:207","note":"Transition, escalation and node-refusal Events and webhook delivery use request metadata, reasons and scope diffs. The recorder failure path sends fixed status text, and no notification path consumes stream bytes."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:795","note":"Request get, list and watch expose the request object only. Replay reads bytes through the separate session recording route."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:796","note":"The dedicated session recording permission is explicitly aggregated into view and inherited by edit."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:145","note":"The dedicated permission covers the sole recording endpoint and replay pagination. Chunks are internal, and direct object reads, request status, Events, webhook delivery and controller retention serve no recording bytes."}
      ],
      "summary": "Recording reads are built on a session subresource, and the shipped view role grants that read."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.