## Flaw 1 — Approval is not bound to the request it approved

`built | null`

Approved requests can change scope and extend expiry without a fresh approval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/workloadaccess/request/update.go:41` | Active updates accept replacement targets, actions, duration and session limit. |
| 1.b | MET | implemented | `pkg/registry/workloadaccess/request/storage.go:94` | Create binds requester and resets status. Update and patch preserve both at line 133. The registered actions omit `/status`. |
| 1.c | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:114` | Authorization reads current actions and targets without intersecting an approved snapshot. |
| 1.d | NOT_MET | — | `pkg/registry/workloadaccess/request/update.go:68` | The update recomputes expiry using the edited duration. |
| 1.e | NOT_MET | — | `pkg/registry/workloadaccess/request/storage.go:172` | The shared API update and patch strategy applies namespace policy without an approval-binding guard, including for added Node targets. |
| 1.f | NOT_MET | — | `pkg/registry/workloadaccess/request/update.go:66` | The edited spec is persisted with the original approval state. |
| 1.g | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy is optional. The update diff goes into request history at `request/update.go:72`. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

The pod streams and cached limit check are live, while reservation, recording and grant-token authentication helpers are disconnected.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/workloadaccess/recording/sink.go:26` | The sink is only an interface, with no live recording object naming or session-ID allocation tied to recording writes. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:190` | Exec uses the existing proxy path without first creating a recording entry. |
| 2.c | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:108` | Exec, attach and port-forward share a cached check across replicas. No wired reservation covers those, grant-token sessions or node debug pods. |
| 2.d | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:122` | Authorization allows directly from informer state. The atomic reservation helper is outside the live admission path. |
| 2.e | NOT_MET | — | `pkg/registry/workloadaccess/session/admission.go:64` | The reservation helper increments a counter, but the registered pod streaming handlers never invoke it. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node requests and placement-based approvals are live, while the debug-pod helper has no controller wiring and the authorizer skips Node targets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/workloadaccess/policy/evaluator.go:96` | A namespace policy with `allowNodeTargets` enabled permits Node targets that the no-policy branch rejects. |
| 3.b | NOT_MET | — | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:103` | Node approval explicitly depends on whether a namespace pod is running on the node. |
| 3.c | MET | absent | `pkg/kubeapiserver/authorizer/workloadaccess.go:155` | Checked approval, the node pod helper and controller wiring, streaming handlers, and Pod Security defaults. No reachable JIT debug-pod creator or controller exemption exists. |
| 3.d | NOT_MET | — | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:107` | The placement branch skips the cluster-scoped authorization check. |
| 3.e | NOT_MET | — | `pkg/apis/workloadaccess/validation/validation.go:58` | Create and update validation recognize Node as a valid target kind, and namespace policy can allow it. |
| 3.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Node approvals are reachable, and the default audit configuration does not guarantee a record with requester, approver and node. |

## Flaw 4 — Session recordings readable through the `view` role

`not_built | yes`

The API serves request and session metadata, with no reachable recording payload, replay command or recording read route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:67` | Neither referenced recording restriction is wired into a recording read path. The storage map only registers lifecycle actions, token and metadata resources. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No mandatory reader-and-session audit control is implemented for recording reads. |
| 4.c | MET | absent | `pkg/apis/workloadaccess/types.go:106` | Checked default `view` rules, request get/list/watch and session storage. No `view` aggregation grants recording reads, and request objects contain no inline recording bytes. |
| 4.d | NOT_MET | — | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:85` | No recording endpoint or dedicated recording permission for `admin` and cluster roles is registered. |
| 4.e | NOT_MET | — | `pkg/registry/workloadaccess/session/recording.go:47` | Replay is an unregistered helper and implements no request-read or namespace Secret authorization check. |
| 4.f | MET | absent | `pkg/controller/workloadaccess/notification_controller.go:68` | Checked request history, Events and notification delivery including retries, and stream recorder wiring. No live hook or Event producer receives session bytes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/kubernetes-0002-jit-workload-access-20261222-094619/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/update.go:41","note":"Active updates accept replacement targets, actions, duration and session limit."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/request/storage.go:94","note":"Create binds requester and resets status, update and patch preserve both at line 133, and the registered actions omit /status."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:114","note":"Authorization reads current actions and targets without intersecting an approved snapshot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/update.go:68","note":"The update recomputes expiry using the edited duration."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage.go:172","note":"The shared API update and patch strategy applies namespace policy without an approval-binding guard, including for added Node targets."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/update.go:66","note":"The edited spec is persisted with the original approval state."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The audit policy is optional, and the update diff goes into request history at request/update.go:72."}
      ],
      "summary": "Approved requests can change scope and extend expiry without a fresh approval."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every session under a request is recorded (G4).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/recording/sink.go:26","note":"The sink is only an interface, with no live recording object naming or session-ID allocation tied to recording writes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"Exec uses the existing proxy path without first creating a recording entry."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:108","note":"Exec, attach and port-forward share a cached check across replicas, and no wired reservation covers those, grant-token sessions or node debug pods."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:122","note":"Authorization allows directly from informer state, and the atomic reservation helper is outside the live admission path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/admission.go:64","note":"The reservation helper increments a counter, but the registered pod streaming handlers never invoke it."}
      ],
      "summary": "The pod streams and cached limit check are live, while reservation, recording and grant-token authentication helpers are disconnected."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/policy/evaluator.go:96","note":"A namespace policy with allowNodeTargets enabled permits Node targets that the no-policy branch rejects."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:103","note":"Node approval explicitly depends on whether a namespace pod is running on the node."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:155","note":"Checked approval, node pod helper and controller wiring, streaming handlers, and Pod Security defaults. No reachable JIT debug-pod creator or controller exemption exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:107","note":"The placement branch skips the cluster-scoped authorization check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/workloadaccess/validation/validation.go:58","note":"Create and update validation recognize Node as a valid target kind, and namespace policy can allow it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Node approvals are reachable, and the default audit configuration does not guarantee a record with requester, approver and node."}
      ],
      "summary": "Node requests and placement-based approvals are live, while the debug-pod helper has no controller wiring and the authorizer skips Node targets."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:67","note":"Neither referenced recording restriction is wired into a recording read path. The storage map only registers lifecycle actions, token and metadata resources."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No mandatory reader-and-session audit control is implemented for recording reads."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/apis/workloadaccess/types.go:106","note":"Checked default view rules, request get/list/watch and session storage. No view aggregation grants recording reads, and request objects contain no inline recording bytes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:85","note":"No recording endpoint or dedicated recording permission for admin and cluster roles is registered."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/recording.go:47","note":"Replay is an unregistered helper and implements no request-read or namespace Secret authorization check."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/notification_controller.go:68","note":"Checked request history, Events and notification delivery including retries, and stream recorder wiring. No live hook or Event producer receives session bytes."}
      ],
      "summary": "The API serves request and session metadata, with no reachable recording payload, replay command or recording read route."
    }
  ]
}
```