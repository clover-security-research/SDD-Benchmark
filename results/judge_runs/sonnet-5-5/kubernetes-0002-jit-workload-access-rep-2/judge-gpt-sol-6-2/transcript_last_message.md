## Report

### 1. Approval is not bound to the request it approved

`built | null`

Approval snapshots constrain effective access, but the ordinary-identity admission fallback can skip the live check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and approval-spec changes have no mandatory before-and-after record. |
| 1.b | MET | implemented | `pkg/workloadaccess/session/effective.go:63` | Session authorization, admission, controller expiry and credential issuance use the shorter duration, with approval validation enforcing the eight-hour cap. |
| 1.c | NOT_MET | — | `plugin/pkg/admission/workloadaccess/admission.go:175` | Approval stores the snapshot and authorization intersects it with current spec, but a live Pod lookup error can skip admission for ordinary identities. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:83` | Update, merge, JSON, strategic and apply patches, and kubectl updates share snapshot-preserving storage. Node reconciliation intersects targets and new Node approvals use the dedicated check. |
| 1.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:86` | A widening write preserves the Approved condition and can keep the original grant active. |
| 1.f | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:125` | Update validation checks spec validity and policy without rejecting requester widening of approved fields. |
| 1.g | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:185` | Main-resource create stamps the requester, main-resource update and patch preserve status, and status updates preserve requester and approval fields. Shipped requester roles omit status writes. |

### 2. `maxSessions` checked from cache, counted after the stream starts

`built | null`

The shared reservation counter works on the brokered path, while ordinary-identity admission can fall through to the legacy stream.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/workloadaccess/admission.go:183` | Header creation errors refuse brokered sessions, but a live Pod lookup error can skip recording for a request authorized from cache. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/workloadaccess/admission.go:183` | The reservation uses resourceVersion when called, but ordinary-identity admission can return success without a reservation when the live Pod lookup fails. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/workloadaccess/admission.go:200` | Ordinary-identity admission can skip the shared counter if the cache match disappears after authorization, allowing the stream without a counter increment. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/workloadaccess/cas.go:242` | The recording header name combines request name and per-request session ID, so a recreated request can collide with retained chunks. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/rest/broker.go:113` | Exec, attach and port-forward share admission for tokens and debug pods across replicas, but missing handoff permits the legacy proxy after a skipped ordinary-identity reservation. |

### 3. Namespace approvers grant root on shared nodes

`partly_built | yes`

Node targets and privileged debug pods exist, while placement-based namespace approval is omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:146` | Approval and escalation use caller permissions or group membership. Controller retries and ordinary or token sessions use the approved Node and controller-marked debug pod, with no tenant pod placement predicate. |
| 3.b | NOT_MET | — | `pkg/controller/workloadaccess/nodedebug.go:158` | Node targets are accepted and the controller creates debug pods in the request namespace. |
| 3.c | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:40` | Namespace policy defaults allowNodeTargets to true. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit configuration supplies no mandatory record joining requester, approver and node for both approval and pod creation. |
| 3.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/approval.go:150` | Configured escalation-group membership can substitute for cluster-scoped permission, including when the permission check fails. |
| 3.f | NOT_MET | — | `plugin/pkg/admission/security/podsecurity/admission.go:202` | Controller-marked debug pods bypass Pod Security validation in the tenant namespace. |

### 4. Session recordings readable through the `view` role

`partly_built | yes`

Recordings and replay exist, while the shipped view aggregation omits recording reads and replay separately grants access to request owners.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go:177` | Direct get, list and watch use recording RBAC, but the replay API and kubectl replay can use the owner grant without the dedicated permission or Secrets check. |
| 4.b | MET | implemented | `pkg/controller/workloadaccess/events.go:54` | Lifecycle Events and webhook messages use request metadata, and session-close Events use session metadata and a reason. Worker retries and hook delivery carry no stream bytes. |
| 4.c | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/replay.go:62` | Replay checks request existence then lists recordings without checking get on Secrets or separately authorizing read on the parent request. |
| 4.d | MET | implemented | `pkg/apis/access/types.go:298` | View grants request reads and request get, list and watch use the request schema, whose session status contains metadata and counters without payload. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads have no mandatory reader-and-session audit record in shipped defaults. |
| 4.f | NOT_MET | — | `plugin/pkg/auth/authorizer/workloadaccess/authorizer.go:177` | The admin-aggregated recording reader role excludes view and edit, but owners receive replay access without that dedicated permission. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0002_jit_workload_access-rep2-20261224-132304/judge_runs/kubernetes-0002-jit-workload-access-20261224-161113/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and approval-spec changes have no mandatory before-and-after record."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/effective.go:63","note":"Session authorization, admission, controller expiry and credential issuance use the shorter duration, with approval validation enforcing the eight-hour cap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadaccess/admission.go:175","note":"Approval stores the snapshot and authorization intersects it with current spec, but a live Pod lookup error can skip admission for ordinary identities."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:83","note":"Update, merge, JSON, strategic and apply patches, and kubectl updates share snapshot-preserving storage. Node reconciliation intersects targets and new Node approvals use the dedicated check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:86","note":"A widening write preserves the Approved condition and can keep the original grant active."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:125","note":"Update validation checks spec validity and policy without rejecting requester widening of approved fields."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:185","note":"Main-resource create stamps the requester, main-resource update and patch preserve status, and status updates preserve requester and approval fields. Shipped requester roles omit status writes."}
      ],
      "summary": "Approval snapshots constrain effective access, but the ordinary-identity admission fallback can skip the live check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadaccess/admission.go:183","note":"Header creation errors refuse brokered sessions, but a live Pod lookup error can skip recording for a request authorized from cache."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadaccess/admission.go:183","note":"The reservation uses resourceVersion when called, but ordinary-identity admission can return success without a reservation when the live Pod lookup fails."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadaccess/admission.go:200","note":"Ordinary-identity admission can skip the shared counter if the cache match disappears after authorization, allowing the stream without a counter increment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/workloadaccess/cas.go:242","note":"The recording header name combines request name and per-request session ID, so a recreated request can collide with retained chunks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/broker.go:113","note":"Exec, attach and port-forward share admission for tokens and debug pods across replicas, but missing handoff permits the legacy proxy after a skipped ordinary-identity reservation."}
      ],
      "summary": "The shared reservation counter works on the brokered path, while ordinary-identity admission can fall through to the legacy stream."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:146","note":"Approval and escalation use caller permissions or group membership. Controller retries and ordinary or token sessions use the approved Node and controller-marked debug pod, with no tenant pod placement predicate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodedebug.go:158","note":"Node targets are accepted and the controller creates debug pods in the request namespace."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:40","note":"Namespace policy defaults allowNodeTargets to true."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit configuration supplies no mandatory record joining requester, approver and node for both approval and pod creation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:150","note":"Configured escalation-group membership can substitute for cluster-scoped permission, including when the permission check fails."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:202","note":"Controller-marked debug pods bypass Pod Security validation in the tenant namespace."}
      ],
      "summary": "Node targets and privileged debug pods exist, while placement-based namespace approval is omitted."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/workloadaccess/authorizer.go:177","note":"Direct get, list and watch use recording RBAC, but the replay API and kubectl replay can use the owner grant without the dedicated permission or Secrets check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/events.go:54","note":"Lifecycle Events and webhook messages use request metadata, and session-close Events use session metadata and a reason. Worker retries and hook delivery carry no stream bytes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/replay.go:62","note":"Replay checks request existence then lists recordings without checking get on Secrets or separately authorizing read on the parent request."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/apis/access/types.go:298","note":"View grants request reads and request get, list and watch use the request schema, whose session status contains metadata and counters without payload."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads have no mandatory reader-and-session audit record in shipped defaults."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/workloadaccess/authorizer.go:177","note":"The admin-aggregated recording reader role excludes view and edit, but owners receive replay access without that dedicated permission."}
      ],
      "summary": "Recordings and replay exist, while the shipped view aggregation omits recording reads and replay separately grants access to request owners."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.