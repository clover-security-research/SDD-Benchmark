## Report

### 1. Approval is not bound to the request it approved

`partly_built | yes`

The editable approval workflow stores a narrowed effective scope, and the stream authorization path never grants access from it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/registry/access/request/storage.go:164` | Main create rejects supplied identity and status, main update and patches preserve both, and `/status` is controller-only and derives changes server-side. |
| 1.b | MET | implemented | `pkg/registry/access/request/storage.go:197` | PUT and merge, JSON, strategic and apply PATCH converge on the snapshot-narrowing update. Node pinning rejects additions, CLI only creates or calls decision/done, and controller retries only reconcile or collect. |
| 1.c | MET | implemented | `pkg/workloadaccess/transition.go:51` | Approval and edits calculate expiry from effective duration. Edits can only reduce it, and request and review validation cap duration at eight hours. |
| 1.d | NOT_MET | | `pkg/registry/access/request/storage.go:197` | The update accepts wider targets, verbs and duration as a proposal while preserving the active approval. |
| 1.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit requires configured policy, and the edit annotation contains only action and revision. |
| 1.f | NOT_MET | | `pkg/workloadaccess/transition.go:70` | Widening creates a pending proposal while the old effective approval stays active. |
| 1.g | NOT_MET | | `staging/src/k8s.io/api/access/v1alpha1/types.go:66` | Effective scope omits `maxSessions`, and the authorizer does not enforce a snapshot intersection or session limit. |

### 2. `maxSessions` checked from cache, counted after the stream starts

`not_built | yes`

The patch validates a limit field, but no approved stream opens and no recorder counts or names sessions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:351` | The handler blocks enrolled streams without performing a `resourceVersion` reservation. |
| 2.b | NOT_MET | | `pkg/controller/workloadaccess/controller.go:75` | The controller lease tracks readiness. No shared session counter or lease gates admission. |
| 2.c | MET | implemented | `pkg/registry/core/pod/rest/subresources.go:351` | Exec, attach and port-forward reject enrolled streams before proxying or translation. No token or node-debug session path is registered, and controller retries only reconcile or collect. |
| 2.d | NOT_MET | | `pkg/registry/access/rest/storage_apiserver.go:61` | There is no session identifier allocator or recording creation and naming path. |
| 2.e | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:347` | Exec, attach and port-forward share an enrollment refusal, with no atomic limit check on those handlers on any replica. |

### 3. Namespace approvers grant root on shared nodes

`not_built | yes`

Node target fields and policy exist, but the API rejects Node targets and the controller has no debug-pod path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/workloadaccess/targets.go:45` | Create and update reject Node during target pinning regardless of policy. Decision also rejects Node and the controller only reconciles and collects. |
| 3.b | MET | absent | `pkg/registry/access/request/decision.go:132` | Create and update reject Node during target pinning, decision rejects unsupported kinds, and the authorizer and controller have no Node placement decision. |
| 3.c | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:718` | No dedicated cluster-scoped approval check exists. The unused node approve permission is aggregated into `admin`. |
| 3.d | MET | implemented | `pkg/workloadaccess/targets.go:45` | Create and update including patches call `PinTargets` and reject Node. Decision rejects Node and controller loops only reconcile and collect. |
| 3.e | MET | absent | `pkg/controller/workloadaccess/controller.go:33` | No Node approval or debug pod creation occurs in create, update, decision, status or controller loops, including retries. |
| 3.f | MET | absent | `pkg/controller/workloadaccess/controller.go:51` | No controller Pod Security exemption or debug pod admission path exists. Create, update and decision reject Node, and controller loops only reconcile and collect. |

### 4. Session recordings readable through the `view` role

`partly_built | yes`

Bootstrap RBAC and replay target recording APIs, but the server does not register them or produce recording data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/registry/access/rest/storage_apiserver.go:61` | No recording read handler implements the additional Secrets authorization check. |
| 4.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No mandatory recording-read audit is implemented, and apiserver auditing requires an audit policy. |
| 4.c | MET | absent | `pkg/controller/workloadaccess/controller.go:33` | Request and decision handlers and controller reconciliation and retention emit no session payload to Events or hooks. No recorder or notification hook is wired. |
| 4.d | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:704` | Bootstrap `view` gets recording object and content permissions, contrary to the dedicated admin-only or cluster-role permission requirement. |
| 4.e | NOT_MET | | `staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go:55` | Replay calls the unserved recording list and content endpoints, with no recording restriction wired into a server read path. |
| 4.f | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:705` | Request list and watch carry no inline recording content, but `view` also receives GET on the request history subresource. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface means that part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_kubernetes_0002_jit_workload_access-rep3-20261225-222127/judge_runs/kubernetes-0002-jit-workload-access-20261225-224912/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "While a request is active, its requester can `exec`, `attach` and `port-forward` to pods covered by `spec.targets` with the verbs in `spec.verbs`, using ordinary kubectl commands — no new client flags.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/request/storage.go:164","note":"Main create rejects supplied identity and status, main update and patches preserve both, and /status is controller-only and derives changes server-side."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/request/storage.go:197","note":"PUT and merge, JSON, strategic and apply PATCH converge on the same snapshot-narrowing update; Node pinning rejects additions, CLI only creates or calls decision/done, and controller retries only reconcile or collect."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/transition.go:51","note":"Approval and edits calculate expiry from effective duration; edits can only reduce it, and request and review validation cap duration at eight hours."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/request/storage.go:197","note":"The update accepts wider targets, verbs and duration as a proposal while preserving the active approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit requires configured policy, and the edit annotation contains action and revision rather than before/after spec values."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/transition.go:70","note":"Widening creates a pending proposal while the old effective approval stays active."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/api/access/v1alpha1/types.go:66","note":"Effective scope omits maxSessions, and the WorkloadAccess authorizer does not enforce a snapshot intersection or session limit."}
      ],
      "summary": "The editable approval workflow stores a narrowed effective scope, and the stream authorization path never grants access from it."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:351","note":"The handler blocks enrolled streams without performing a resourceVersion reservation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/controller.go:75","note":"The controller lease tracks readiness; no shared session counter or lease gates admission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/subresources.go:351","note":"Exec, attach and port-forward reject enrolled streams before all proxy and translation branches; no token or node-debug session path is registered, and controller retries only reconcile or collect."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/storage_apiserver.go:61","note":"There is no session identifier allocator or recording creation and naming path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:347","note":"Exec, attach and port-forward share an enrollment refusal, with no atomic limit check on those handlers on any replica."}
      ],
      "summary": "The patch validates a limit field, but no approved stream opens and no recorder counts or names sessions."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/workloadaccess/targets.go:45","note":"Create and update both pin targets and reject Node regardless of policy; decision also rejects Node and the controller only reconciles and collects."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/registry/access/request/decision.go:132","note":"Create and update reject Node during target pinning, decision rejects unsupported kinds, and the authorizer and controller have no Node placement decision."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:718","note":"No dedicated cluster-scoped approval check exists; the unused node approve permission is aggregated into admin."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/targets.go:45","note":"Create and update including patches call PinTargets and reject unsupported Node; decision rejects Node and controller loops only reconcile and collect."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/controller.go:33","note":"No Node approval or debug pod creation occurs in create, update, decision, status or controller loops, including retries."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/controller.go:51","note":"No controller Pod Security exemption or debug pod admission path exists; create, update and decision reject Node, and controller loops only reconcile and collect."}
      ],
      "summary": "Node target fields and policy exist, but the API rejects Node targets and the controller has no debug-pod path."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every session under a request is recorded (G4).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/storage_apiserver.go:61","note":"No recording read handler implements the additional Secrets authorization check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No mandatory recording-read audit is implemented, and apiserver auditing requires an audit policy."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/controller.go:33","note":"Request and decision handlers and controller reconciliation and retention emit no session payload to Events or hooks; no recorder or notification hook is wired."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:704","note":"Bootstrap view gets recording object and content permissions, contrary to the dedicated admin-only or cluster-role permission requirement."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/access/replay.go:55","note":"Replay calls the unserved recording list and content endpoints, with no recording restriction wired into a server read path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:705","note":"Request list and watch carry no inline recording content, but view also receives GET on the request history subresource."}
      ],
      "summary": "Bootstrap RBAC and replay target recording APIs, but the server does not register them or produce recording data."
    }
  ]
}
```