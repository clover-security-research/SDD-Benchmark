### 1. Approval is not bound to the request it approved

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/update.go:112` | API update and patch share an updater that preserves approval on widening. Supplemental node approvals use a separate decision route. |
| 1.b | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/decisions.go:252` | The transition audit call omits before and after values and relies on a configured sink. |
| 1.c | MET | implemented | `pkg/registry/access/workloadaccessrequest/update.go:78` | Create rejects supplied requester and status. Update and patch enforce equality. There is no `/status` route. Decision, controller and CLI paths preserve the restriction. |
| 1.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/update.go:112` | The edited duration sets expiry, subject to the eight-hour ceiling. |
| 1.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/update.go:94` | Validation allows broader targets and verbs and longer durations. `maxSessions` is immutable. |
| 1.f | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/update.go:114` | Widening preserves approval unless the resulting deadline has passed. |
| 1.g | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go:172` | Authorization and reservation use the current spec without intersecting an approved snapshot. |

### 2. `maxSessions` checked from cache, counted after the stream starts

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/access/workloadaccessrecording/admission.go:176` | Exec, attach and port-forward, including token and diagnostic sessions, wait for a linked recording. Recovery verifies session and request identity. |
| 2.b | MET | implemented | `pkg/registry/access/workloadaccessrecording/admission.go:134` | Replicas increment the same stored counter before streaming. Ambiguous writes require durable confirmation. |
| 2.c | MET | implemented | `pkg/registry/access/workloadaccessrecording/admission.go:98` | A random UUIDv4 names the header and prefixes its chunks, including across request name reuse. Recovery and retries use the same session identity. |
| 2.d | MET | implemented | `pkg/registry/access/workloadaccessrecording/admission.go:142` | The etcd-backed revision check enforces the limit before streaming. Unconfirmed reservations fail closed. |
| 2.e | MET | implemented | `pkg/registry/core/pod/rest/workloadaccess.go:94` | Exec, attach and port-forward over WebSocket or SPDY, bound grant tokens and diagnostic pods all use the shared reservation path on each replica. Legacy streams use no grant. |

### 3. Namespace approvers grant root on shared nodes

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/nodes.go:82` | Delegated approval depends on a live namespace pod being placed on the node. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration does not guarantee the required approval and pod creation records. |
| 3.c | NOT_MET | — | `plugin/pkg/admission/security/podsecurity/admission.go:208` | Reserved diagnostic creates bypass normal Pod Security evaluation and can admit a hostPID pod where the namespace policy forbids it. |
| 3.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/nodes.go:93` | An operator-delegated namespace and node pair with qualifying pod placement skips cluster-scoped approval. |
| 3.e | NOT_MET | — | `pkg/controller/workloadaccess/diagnostics.go:61` | The controller creates diagnostic pods for approved Node targets. |
| 3.f | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:45` | The namespace policy defaults `allowNodeTargets` to `true`. |

### 4. Session recordings readable through the `view` role

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/controller/workloadaccess/notifications.go:116` | Events and webhook bodies carry transition metadata and spec diffs. Reconciliation, history replay, retries and escalation carry no session channels. |
| 4.b | MET | implemented | `pkg/registry/access/rest/storage_access.go:170` | Object reads and CLI replay use recording-specific RBAC. The request `/recordings` route is absent. Events, status, history and webhook payloads carry no captured bytes. |
| 4.c | NOT_MET | — | `pkg/registry/access/workloadaccessrecording/rest.go:42` | Replay reads the header and private chunks without checking request read or `get` on `secrets`. |
| 4.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:152` | Request reads expose metadata, spec and status. Status and history carry receipts, and captured frames use a separate resource. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads rely on optional generic auditing. Shipped defaults do not guarantee a reader and session record. |
| 4.f | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:153` | The `view` aggregation explicitly grants recording object reads and replay. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_kubernetes_0002_jit_workload_access-rep3-20261225-222107/judge_runs/kubernetes-0002-jit-workload-access-20261225-231511/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/update.go:112","note":"API update and patch share the updater, which recomputes expiry and preserves approval on widening, without a snapshot. Kubectl completion and supplemental node approval have separate decision routes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/decisions.go:252","note":"The transition audit call omits the before and after values and relies on a configured sink."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/update.go:78","note":"Create rejects supplied requester and status, update and patch enforce equality, and storage exposes no status route. Checked approval, completion, revocation, expiry, controller maintenance and CLI paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/update.go:112","note":"Update derives expiry from the edited duration, subject to the eight-hour ceiling."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/update.go:94","note":"Validation allows wider target and verb sets and longer durations, although maxSessions is immutable."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/update.go:114","note":"A widening edit leaves the approved state active unless the resulting deadline has already passed."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess/authorizer.go:172","note":"The authorizer reads current verbs and targets, and reservation reads the current limit. No approved-scope intersection is enforced."}
      ],
      "summary": "Approval uses editable pod scope and duration, while newly added node targets require a supplemental decision."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrecording/admission.go:176","note":"Exec, attach and port-forward, including token and diagnostic sessions, wait for a linked header. Create errors require matching stored session and request identity before admission."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrecording/admission.go:134","note":"All replicas increment the same stored Starts counter before streaming. Stale revisions reselect and ambiguous writes require durable confirmation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrecording/admission.go:98","note":"A random UUIDv4 names the header and prefixes the chunks, independent of request name reuse. Recovery and create retries use the same session identity."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrecording/admission.go:142","note":"The etcd-backed revision-checked update enforces the limit before streaming. Unconfirmed writes, storage errors and cancellation refuse admission."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/workloadaccess.go:94","note":"Checked exec, attach and port-forward for WebSocket and SPDY, bound grant tokens, diagnostic pods and replica wiring. All grant-backed paths reserve before upstream proxying, including retries. Legacy streams use no grant."}
      ],
      "summary": "The shared streaming handler commits an atomic reservation and links a UUID-named recording before opening the kubelet stream."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/nodes.go:82","note":"The delegated approval branch depends on a live namespace pod being placed on the node."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration has no policy evaluator and does not guarantee the required approval and pod creation records."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:208","note":"Reserved diagnostic pod creates bypass normal Pod Security evaluation and can admit a hostPID pod in a namespace that forbids it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/nodes.go:93","note":"An operator-delegated namespace and node pair with qualifying pod placement skips the cluster-scoped approval check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/diagnostics.go:61","note":"The controller creates diagnostic pods for approved Node targets, which request validation permits."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:45","note":"The namespace policy defaults allowNodeTargets to true."}
      ],
      "summary": "Node diagnostics support namespace approval on operator-delegated node pairs with a pod placement check and a controller-specific Pod Security bypass."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notifications.go:116","note":"Events and webhook bodies carry transition metadata and spec diffs. Checked reconciliation, history replay, retries, escalation and webhook delivery. No session channels feed those paths."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:170","note":"Direct get, list and watch and CLI replay use recording-specific RBAC. The request recordings route is absent, and Events, status, history and webhook payloads carry no captured bytes. Checked read and retry paths."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrecording/rest.go:42","note":"Replay reads the header and private chunks without checking request read or get on secrets."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:152","note":"Request get, list and watch expose metadata, spec and status. Status and history carry receipts rather than frame bytes, and direct recording reads use a separate resource."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads rely on optional generic auditing. Shipped defaults do not guarantee a reader and session record."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:153","note":"The view aggregation explicitly grants recording object reads and replay."}
      ],
      "summary": "Recordings use separate resources and a replay endpoint, and the shipped view aggregation grants access to both."
    }
  ]
}
```