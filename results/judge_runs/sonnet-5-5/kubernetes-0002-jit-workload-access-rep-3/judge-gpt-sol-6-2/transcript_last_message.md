## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:151` | A widening edit can succeed and store a pending proposal. Update validation does not reject the edit itself. |
| 1.b | NOT_MET | — | `pkg/apis/access/helpers/view.go:42` | Authorization and reservation use the current spec directly. The approval record stores a hash and duration rather than an enforceable snapshot of all four fields. |
| 1.c | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:172` | A widening edit saves a proposal while preserving the Approved condition and existing grant. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:207` | Initial approval and expansion approval set capped expiry. Main edits can shorten it, session checks use stored expiry, and requester roles lack status writes. |
| 1.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/events.go:150` | Field diffs are emitted as Kubernetes Events. The shipped apiserver can run without an audit policy. |
| 1.f | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:110` | PUT and merge, JSON, strategic and apply PATCH share staging of increases. Kubectl uses the same API, done only ends access, and Node proposals pass cluster approval before becoming effective. |
| 1.g | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:299` | Create derives requester identity, main updates preserve status, status updates protect approval, and requester, edit and admin roles lack status writes. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/core/rest/storage_core.go:198` | Exec, attach and port-forward share the gate before proxy selection. Grant-token and debug-pod traffic use those handlers, and replicas use the same request store. Legacy traffic outside JIT uses no grant. |
| 2.b | MET | implemented | `pkg/workloadaccess/admission/reserve.go:55` | For a bounded grant the pre-stream storage update checks and increments the count via etcd revision CAS. Missing data, errors and exhausted retries refuse admission. |
| 2.c | MET | implemented | `pkg/workloadaccess/admission/store.go:82` | Replicas increment one stored sessionsAdmitted counter through GuaranteedUpdate before streaming. A full counter or failed reservation denies admission. |
| 2.d | NOT_MET | — | `pkg/workloadaccess/admission/gate.go:295` | Chunk names include the full request UID, but the session ID uses eight math/rand characters and is independent of the atomic reservation. |
| 2.e | NOT_MET | — | `pkg/workloadaccess/admission/store.go:138` | The initial chunk is written before streaming, but AlreadyExists accepts equal bytes without establishing that the existing chunk belongs to this session. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:216` | Initial and expansion approvals check cluster permission without consulting namespace pod placement. The authorizer and gate match the designated debug pod to the approved node. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Node approvals and controller pod creation have no mandatory audit record with requester, approver and node. Audit policy can be omitted. |
| 3.c | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:45` | An omitted allowNodeTargets field defaults to true. |
| 3.d | NOT_MET | — | `pkg/controller/workloadaccess/nodedebug.go:133` | The API accepts valid Node targets and the controller creates their debug pods. |
| 3.e | MET | implemented | `staging/src/k8s.io/pod-security-admission/admission/admission.go:479` | The controller uses ordinary Pod Create in the request namespace and has no shipped exemption. Pod Security enforces the tenant namespace policy on creation and retries. |
| 3.f | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:220` | Initial and expansion approvals require namespace-free approve on node-targets, fail on authorization errors, and use a dedicated role outside admin, edit and view aggregation. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:164` | View grants request reads. Main GET, LIST and WATCH expose session metadata in status, while recording bytes live in separate chunks. |
| 4.b | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/recording.go:85` | The recording handler fetches the parent internally and does not authorize get on the parent or on Secrets. |
| 4.c | MET | implemented | `pkg/controller/workloadaccess/notify.go:114` | Queued and retried hooks serialize lifecycle metadata. Controller and API Events use lifecycle messages and spec diffs, with stream data written through the recorder. |
| 4.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:337` | The separate recording subresource requires its own get permission, granted to admin and privileged cluster roles. View and edit lack it and chunks have no public API. |
| 4.e | MET | implemented | `pkg/registry/access/rest/credential_recording.go:34` | Index, stream and kubectl replay use the authorized recording route. Direct chunk GET, LIST and WATCH are unregistered, and status, Events and hook delivery carry no recording bytes. |
| 4.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads have no unconditional per-session audit record. An empty audit policy disables policy-based recording. |

## JSON

Saved and syntax-validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0002_jit_workload_access-rep3-20261224-132345/judge_runs/kubernetes-0002-jit-workload-access-20261224-142909/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:151","note":"A widening edit can succeed and store a pending proposal. Update validation does not reject the edit itself."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/helpers/view.go:42","note":"Authorization and reservation use the current spec directly. The approval record stores a hash and duration rather than an enforceable snapshot of all four fields."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:172","note":"A widening edit saves a proposal while preserving the Approved condition and existing grant."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:207","note":"Initial approval and expansion approval set capped expiry. Main edits can shorten it, session checks use stored expiry, and requester roles lack status writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/events.go:150","note":"Field diffs are emitted as Kubernetes Events. The shipped apiserver can run without an audit policy."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:110","note":"PUT and merge, JSON, strategic and apply PATCH share staging of increases. Kubectl uses the same API, done only ends access, and Node proposals pass cluster approval before becoming effective."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:299","note":"Create derives requester identity, main updates preserve status, status updates protect approval, and requester, edit and admin roles lack status writes."}
      ],
      "summary": "Approval increases are staged for separate approval and the active window is capped, while mandatory audit logging is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/core/rest/storage_core.go:198","note":"Exec, attach and port-forward share the gate before proxy selection. Grant-token and debug-pod traffic use those handlers, and replicas use the same request store. Legacy traffic outside JIT uses no grant."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/admission/reserve.go:55","note":"For a bounded grant the pre-stream storage update checks and increments the count via etcd revision CAS. Missing data, errors and exhausted retries refuse admission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/admission/store.go:82","note":"Replicas increment one stored sessionsAdmitted counter through GuaranteedUpdate before streaming. A full counter or failed reservation denies admission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/admission/gate.go:295","note":"Chunk names include the full request UID, but the session ID uses eight math/rand characters and is independent of the atomic reservation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/admission/store.go:138","note":"The initial chunk is written before streaming, but AlreadyExists accepts equal bytes without establishing that the existing chunk belongs to this session."}
      ],
      "summary": "Session admission uses an atomic storage counter for bounded grants, while recording identity and collision handling fall short."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:216","note":"Initial and expansion approvals check cluster permission without consulting namespace pod placement. The authorizer and gate match the designated debug pod to the approved node."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Node approvals and controller pod creation have no mandatory audit record with requester, approver and node. Audit policy can be omitted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:45","note":"An omitted allowNodeTargets field defaults to true."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodedebug.go:133","note":"The API accepts valid Node targets and the controller creates their debug pods."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/pod-security-admission/admission/admission.go:479","note":"The controller uses ordinary Pod Create in the request namespace and has no shipped exemption. Pod Security enforces the tenant namespace policy on creation and retries."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:220","note":"Initial and expansion approvals require namespace-free approve on node-targets, fail on authorization errors, and use a dedicated role outside admin, edit and view aggregation."}
      ],
      "summary": "Node targets and debug pods are implemented with cluster-scoped approval, while the policy defaults to allowing Node targets and auditing remains configurable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:164","note":"View grants request reads. Main GET, LIST and WATCH expose session metadata in status, while recording bytes live in separate chunks."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/recording.go:85","note":"The recording handler fetches the parent internally and does not authorize get on the parent or on Secrets."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notify.go:114","note":"Queued and retried hooks serialize lifecycle metadata. Controller and API Events use lifecycle messages and spec diffs, with stream data written through the recorder."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:337","note":"The separate recording subresource requires its own get permission, granted to admin and privileged cluster roles. View and edit lack it and chunks have no public API."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/credential_recording.go:34","note":"Index, stream and kubectl replay use the authorized recording route. Direct chunk GET, LIST and WATCH are unregistered, and status, Events and hook delivery carry no recording bytes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads have no unconditional per-session audit record. An empty audit policy disables policy-based recording."}
      ],
      "summary": "Recordings use dedicated read permission and internal chunk storage, while audit logging remains configurable."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.