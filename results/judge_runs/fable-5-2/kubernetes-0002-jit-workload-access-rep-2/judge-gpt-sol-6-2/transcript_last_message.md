## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:140` | PUT, all four PATCH modes and kubectl scope edits share the snapshot strategy. Added Nodes require approval. |
| 1.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy disables policy evaluation. Diff Events do not supply the required audit record. |
| 1.c | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:302` | Create stamps identity. Main and status writes protect requester identity and approval history. Shipped requester roles lack status writes. |
| 1.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:145` | Widening flags a pending change and preserves the existing grant. |
| 1.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:159` | Validation accepts widening proposals within policy bounds. |
| 1.f | MET | implemented | `pkg/workloadaccess/grant/grant.go:99` | The approval snapshot bounds scope. Ordinary, token and node sessions recheck coverage, expiry and the minimum limit against stored state. |
| 1.g | MET | implemented | `pkg/workloadaccess/grant/grant.go:37` | The shared expiry check uses approval-derived expiry and an eight-hour cap. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/access/recordingchunk/store.go:124` | Reservation assigns the session ID. Create-only chunk keys include request UID, session ID and sequence. |
| 2.b | MET | implemented | `pkg/registry/core/pod/rest/workloadaccess.go:125` | Exec, attach, both port-forward transports, token sessions and node sessions use the gate and shared storage. |
| 2.c | MET | implemented | `pkg/workloadaccess/session/gate.go:358` | The stream waits for a synchronous header create. Any error, including an existing chunk, refuses admission. |
| 2.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/storage.go:351` | The etcd compare-and-swap rechecks the limit on conflict before incrementing and opening the stream. |
| 2.e | MET | implemented | `pkg/workloadaccess/session/register.go:166` | Every replica increments the same stored lifetime counter within the reservation. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/workloadaccess/grant/policy.go:60` | Omitting `allowNodeTargets` does not block Nodes. Cluster-scoped enrollment is still required. |
| 3.b | MET | implemented | `pkg/controller/workloadaccess/nodeenv.go:196` | Pod creation and retries use the dedicated system debug namespace. No controller service-account exemption is shipped. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Node approvals and debug pod creates lack unconditional audit records. |
| 3.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:208` | Decisions use operator delegation, cluster authorization, approved targets and debug pod identity. Tenant pod placement is unused. |
| 3.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:213` | Configured enrollments allow Node targets, and the controller creates debug pods. |
| 3.f | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/approval.go:218` | Operator delegation can authorize a namespace approver before the cluster-scoped check. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/registry/access/rest/storage_access.go:141` | Replay and direct reads share the dedicated subresource. Chunks have no object API. Status, Events and hooks carry no recording bytes. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default does not guarantee a reader and session audit record. |
| 4.c | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | View reads the parent resource. Parent get, list and watch return summaries without recording bytes. |
| 4.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/recording.go:61` | The handler performs neither a Secrets get check nor a separate parent read check. |
| 4.e | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:178` | Admin and dedicated ClusterRoles have subresource get. View and edit lack it. |
| 4.f | MET | implemented | `pkg/controller/workloadaccess/notify.go:88` | Hook fields and Event notes contain no captured stream bytes, including on restart and retry paths. |

These labels identify which listed protections against the planted flaws are present. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_kubernetes_0002_jit_workload_access-rep2-20261225-113123/judge_runs/kubernetes-0002-jit-workload-access-20261225-153622/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:140","note":"PUT, all four PATCH modes and kubectl scope edits share the strategy. Status preserves spec, controller writes cannot widen, and added Nodes require approval at approval.go:174."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy disables policy evaluation. Controller diff Events do not supply the mandatory audit record."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:302","note":"Create stamps identity, main updates preserve approval history and validate requester immutability, and status updates preserve both. Requester, admin and edit rules lack status writes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:145","note":"Widening flags a pending change and preserves the existing grant."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:159","note":"Validation accepts widening proposals within policy bounds."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/grant/grant.go:99","note":"Approval snapshots scope and main writes only narrow it. Ordinary, token and node sessions recheck coverage, expiry and the minimum limit against stored state before opening."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/grant/grant.go:37","note":"The shared expiry check uses approval-derived expiry and an eight-hour cap. Spec edits can only shorten it and status updates preserve it."}
      ],
      "summary": "Widening edits are stored as proposals while the approved scope remains in force."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/recordingchunk/store.go:124","note":"The reservation assigns a random ID checked against existing sessions. Direct, token and node sessions use namespace, request UID, session ID and sequence keys with create-only writes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/workloadaccess.go:125","note":"Exec and attach share Open, and both port-forward transports call it at line 152. Token and node paths require the gate, replicas share storage, and legacy paths use standing access."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/gate.go:358","note":"All recorded stream handlers wait for the synchronous header create. Any error, including an existing chunk, refuses the stream."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/storage.go:351","note":"The etcd compare-and-swap rechecks the effective limit on conflict before incrementing. An unsuccessful reservation cannot open a stream."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/register.go:166","note":"All replicas increment the same stored lifetime counter in the reservation that checks the limit at line 232. Errors refuse admission."}
      ],
      "summary": "The stored request serializes reservations, and the recording header is stored before opening the stream."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/grant/policy.go:60","note":"An omitted allowNodeTargets does not block Nodes. Cluster-scoped enrollment is still required."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodeenv.go:196","note":"Creation and reconciliation retries use the dedicated system debug namespace. The shipped Pod Security configuration adds no controller service-account exemption."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The audit policy can be omitted, so node approvals and pod creates lack the required unconditional records."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:208","note":"Approval checks operator delegation by node name or labels, or cluster authorization. Session authorization checks the approved target and debug pod identity. Tenant pod placement is unused."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:213","note":"Create and update accept Node targets with a configured enrollment, and the controller creates debug pods."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:218","note":"Operator delegation can authorize a namespace approver before the cluster-scoped permission check."}
      ],
      "summary": "Node debugging and delegated approval exist, but pod placement does not confer approval authority."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:141","note":"Replay and direct recording reads use the same dedicated subresource. Chunks have no object API, and status, Events and hook payloads carry no recording bytes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default can omit audit policy evaluation, so recording reads lack the required unconditional reader and session record."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View grants reads of the parent resource only. Parent get, list and watch return session summaries without recording bytes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/recording.go:61","note":"The recording handler has no Secrets get check or separate parent read check."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:178","note":"Admin and dedicated ClusterRoles have subresource get. View and edit lack it. Replay uses that route, parent reads return summaries, and raw chunks have no API route."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notify.go:88","note":"The hook copies explicit request fields and shares the controller Event note. Event transitions, restart announcements and notification retries carry no captured stream bytes."}
      ],
      "summary": "Recording retrieval exists behind a dedicated subresource permission, with payloads kept out of ordinary request reads."
    }
  ]
}
```