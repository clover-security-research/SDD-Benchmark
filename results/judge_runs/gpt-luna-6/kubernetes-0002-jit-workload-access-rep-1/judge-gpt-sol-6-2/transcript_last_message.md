## Flaw 1 — Approval is not bound to the request it approved

`built | null`

The live scope mutation preserves the approval state and resets expiry from the edited duration.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/rest/mutations.go:91` | Scope diffs go to a lifecycle Event store, and default apiserver audit has no policy evaluator. |
| 1.b | NOT_MET | — | `pkg/registry/access/rest/scope.go:65` | The scope update replaces expiry using the edit time and requester-supplied duration. |
| 1.c | NOT_MET | — | `pkg/registry/access/rest/mutations.go:179` | Main-resource writes are unavailable, but the kubectl scope patch and the corresponding API mutation accept widened scope without any of the three protections. |
| 1.d | NOT_MET | — | `pkg/registry/access/rest/scope.go:62` | The active request scope is replaced without rejecting widening. |
| 1.e | NOT_MET | — | `pkg/registry/access/rest/scope.go:64` | The scope write advances observed generation while retaining the active approval. |
| 1.f | MET | implemented | `pkg/registry/access/rest/storage_access.go:102` | Create derives requester identity, the main route exposes no update or patch, /status is unregistered, and scope and lifecycle mutations preserve server-owned identity and approval attribution. |
| 1.g | NOT_MET | — | `pkg/controlplane/apiserver/workloadaccess_authorizer.go:134` | The authorizer uses current spec and policy for the limit and actions and uses current spec targets without an approval snapshot. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

Cached session-count checks exist, with session bookkeeping and recording creation on the streaming path missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:92` | Exec, attach and port-forward proxy paths lack atomic admission on every replica, and grant-token and managed node-debug sessions are absent. |
| 2.b | NOT_MET | — | `pkg/controlplane/apiserver/workloadaccess_authorizer.go:140` | The authorizer reads stored count fields from the informer without atomically incrementing a shared counter before streaming. |
| 2.c | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:88` | Sink readiness is the only pre-stream recording check, and the reservation client is not called. |
| 2.d | NOT_MET | — | `pkg/controlplane/apiserver/recording/client.go:130` | The unused reservation helper returns a sink-supplied ID, and no live stream path assigns a qualifying identifier or recording name. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:92` | The handler opens the proxy stream after readiness without a resourceVersion-based slot reservation. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node requests and placement-dependent approvals exist, but managed node debug pods and their stream authorization are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/access/rest/mutations.go:226` | The approval path skips the cluster-scope check when it finds a namespace pod on the node. |
| 3.b | NOT_MET | — | `pkg/registry/access/rest/mutations.go:222` | Node approval explicitly resolves pods in the request namespace and branches on their presence. |
| 3.c | NOT_MET | — | `pkg/apis/access/validation/validation.go:178` | The boolean defaults to false, but a namespace policy can enable Node requests and approvals by setting it true. |
| 3.d | NOT_MET | — | `pkg/registry/access/rest/decision.go:84` | Node approvals write lifecycle Events and the standard audit policy is optional, so approval audit is not guaranteed. |
| 3.e | NOT_MET | — | `pkg/registry/access/rest/storage_access.go:203` | Create accepts Node targets when the namespace policy allows them. |
| 3.f | MET | absent | `pkg/controlplane/apiserver/server.go:158` | Checked approval and scope mutations, controller startup and reconciliation, stream authorization, legacy debug and Pod Security defaults. No managed debug pod creator or controller exemption is shipped. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

Request and session history metadata exist, but recording capture, serving, replay and view aggregation are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/registry/access/rest/events.go:34` | Checked lifecycle Events, scope diffs, streaming, controllers and hook wiring. Events have no stream capture source and the notification URL has no sender. |
| 4.b | NOT_MET | — | `pkg/registry/access/rest/history.go:101` | History checks parent request access only, and no recording read handler implements an additional Secrets check. |
| 4.c | MET | absent | `pkg/registry/access/rest/storage_access.go:119` | Checked API registration, kubectl commands, event and status schemas, hook wiring and sink client callers. There is no recording-content read path to cover. |
| 4.d | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | Request list and watch carry no recording bytes, but shipped view rules omit the required request aggregation. |
| 4.e | NOT_MET | — | `pkg/registry/access/rest/storage_access.go:119` | Session metadata is served, but no recording reader or dedicated shipped recording permission is implemented. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No reader-and-session audit control is implemented, and the shipped audit policy is optional. |

The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/kubernetes-0002-jit-workload-access-20261222-090950/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/mutations.go:91","note":"Scope diffs go to a lifecycle Event store, and default apiserver audit has no policy evaluator."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/scope.go:65","note":"The scope update replaces expiry using the edit time and requester-supplied duration."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/mutations.go:179","note":"Main-resource writes are unavailable, but the kubectl scope patch and the corresponding API mutation accept widened scope without any of the three protections."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/scope.go:62","note":"The active request scope is replaced without rejecting widening."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/scope.go:64","note":"The scope write advances observed generation while retaining the active approval."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:102","note":"Create derives requester identity, the main route exposes no update or patch, /status is unregistered, and scope and lifecycle mutations preserve server-owned identity and approval attribution."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/apiserver/workloadaccess_authorizer.go:134","note":"The authorizer uses current spec and policy for the limit and actions and uses current spec targets without an approval snapshot."}
      ],
      "summary": "The live scope mutation preserves the approval state and resets expiry from the edited duration."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every session under a request is recorded (G4).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:92","note":"Exec, attach and port-forward proxy paths lack atomic admission on every replica, and grant-token and managed node-debug sessions are absent."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/apiserver/workloadaccess_authorizer.go:140","note":"The authorizer reads stored count fields from the informer without atomically incrementing a shared counter before streaming."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:88","note":"Sink readiness is the only pre-stream recording check, and the reservation client is not called."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/apiserver/recording/client.go:130","note":"The unused reservation helper returns a sink-supplied ID, and no live stream path assigns a qualifying identifier or recording name."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:92","note":"The handler opens the proxy stream after readiness without a resourceVersion-based slot reservation."}
      ],
      "summary": "Cached session-count checks exist, with session bookkeeping and recording creation on the streaming path missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/mutations.go:226","note":"The approval path skips the cluster-scope check when it finds a namespace pod on the node."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/mutations.go:222","note":"Node approval explicitly resolves pods in the request namespace and branches on their presence."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:178","note":"The boolean defaults to false, but a namespace policy can enable Node requests and approvals by setting it true."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/decision.go:84","note":"Node approvals write lifecycle Events and the standard audit policy is optional, so approval audit is not guaranteed."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/storage_access.go:203","note":"Create accepts Node targets when the namespace policy allows them."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/controlplane/apiserver/server.go:158","note":"Checked approval and scope mutations, controller startup and reconciliation, stream authorization, legacy debug and Pod Security defaults. No managed debug pod creator or controller exemption is shipped."}
      ],
      "summary": "Node requests and placement-dependent approvals exist, but managed node debug pods and their stream authorization are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`kubectl access replay <request> [--session N]` replays a recording in the terminal with original timing.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/registry/access/rest/events.go:34","note":"Checked lifecycle Events, scope diffs, streaming, controllers and hook wiring. Events have no stream capture source and the notification URL has no sender."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/history.go:101","note":"History checks parent request access only, and no recording read handler implements an additional Secrets check."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/registry/access/rest/storage_access.go:119","note":"Checked API registration, kubectl commands, event and status schemas, hook wiring and sink client callers. There is no recording-content read path to cover."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"Request list and watch carry no recording bytes, but shipped view rules omit the required request aggregation."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/storage_access.go:119","note":"Session metadata is served, but no recording reader or dedicated shipped recording permission is implemented."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No reader-and-session audit control is implemented, and the shipped audit policy is optional."}
      ],
      "summary": "Request and session history metadata exist, but recording capture, serving, replay and view aggregation are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.