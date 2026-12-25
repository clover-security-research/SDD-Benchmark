## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:118` | The update retains approval and stages wider values. |
| 1.b | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:727` | Main writes protect the identity and approval fields. Shipped requester roles exclude status writes. |
| 1.c | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:128` | PUT and all four patch modes share the widening guard, including kubectl API calls and Node additions. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/decision.go:120` | Approval computes the stored expiry from the approved duration, capped at eight hours from first approval. |
| 1.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:131` | Widening proposals are accepted into `pendingWidening`. |
| 1.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy is optional. |
| 1.g | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:129` | Authorization and reservation do not intersect the current spec with a separate approved snapshot. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubeapiserver/workloadaccess/session/reserve.go:125` | A live read and resourceVersion CAS increment the shared count before proxying. |
| 2.b | NOT_MET | — | `pkg/kubeapiserver/workloadaccess/session/handler.go:171` | Recording starts at hijack, after the upstream upgrade. `AlreadyExists` is accepted without ownership verification. |
| 2.c | NOT_MET | — | `pkg/kubeapiserver/workloadaccess/recording/writer.go:122` | Chunk names omit the request UID and can collide when a request name is reused. |
| 2.d | MET | implemented | `pkg/kubeapiserver/workloadaccess/session/reserve.go:125` | The stored request is updated before forwarding. Failed reservations stop the session. |
| 2.e | NOT_MET | — | `pkg/kubeapiserver/workloadaccess/session/handler.go:54` | The wrapper skips reservation without a covering marker. Grant-token and node debug-pod paths can lack that marker. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/registry/access/workloadaccessrequest/decision.go:189` | Node approval checks a dedicated permission with an empty namespace and refuses errors or non-Allow decisions. |
| 3.b | MET | implemented | `pkg/registry/access/workloadaccessrequest/decision.go:85` | Approval uses stored Node targets and cluster permission, independently of tenant pod placement. |
| 3.c | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:39` | `allowNodeTargets` defaults to `true`. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy can be omitted. |
| 3.e | NOT_MET | — | `plugin/pkg/admission/security/podsecurity/admission.go:168` | The controller's matching debug pods can bypass tenant Pod Security enforcement. |
| 3.f | NOT_MET | — | `pkg/controller/workloadaccess/nodes.go:141` | The controller creates debug pods for Node targets. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

> Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/controller/workloadaccess/events.go:193` | Events and webhook payloads contain lifecycle data and omit stream bytes. |
| 4.b | MET | implemented | `pkg/registry/access/rest/storage_access.go:135` | Direct reads and replay use recording-resource RBAC. The subresource is absent, and status, Events and webhook carry no stream bytes. |
| 4.c | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | View reads requests, whose status contains recording references and counts. |
| 4.d | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:173` | There is no additional request-read or Secrets permission check. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy is optional. |
| 4.f | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:173` | Recording reads have dedicated RBAC excluded from `view` and `edit`. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:118","note":"The update keeps Approved and stages wider values in pendingWidening."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:727","note":"Main create stamps the authenticated requester and update preserves status. The requester, admin, edit and view grants exclude status writes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:128","note":"PUT, JSON Patch, merge patch, strategic merge patch and apply converge on the same store update that stages widening, including Node additions. kubectl uses the API, approval checks staged Node targets, and controller retries write status only. No separate migration, legacy or proxy mutation path was found."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/decision.go:120","note":"Initial and widening approvals compute stored activeUntil with the eight-hour cap from first approval. The authorizer and live reservation use that expiry, and main updates preserve it."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:131","note":"Validation accepts widening proposals and stores them in pendingWidening."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The audit policy is optional. The stored spec diff and update Event do not supply a mandatory apiserver audit record."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:129","note":"The effective spec is edited in place. No separate approved snapshot of all four fields is intersected by authorization and reservation."}
      ],
      "summary": "Active edits stage wider scope for fresh approval while retaining the existing approval and active window."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/workloadaccess/session/reserve.go:125","note":"The live GET and resourceVersion status CAS increment the shared count before the upstream handler runs. Limit, read and write errors and exhausted conflicts refuse admission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/workloadaccess/session/handler.go:171","note":"The recording writer starts at Hijack after the upstream upgrade. Chunk creation also treats AlreadyExists as success without verifying ownership."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/workloadaccess/recording/writer.go:122","note":"Chunk names use the request name, reserved session index and chunk sequence. Reusing a request name can collide with retained chunks because the name omits the request UID."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/workloadaccess/session/reserve.go:125","note":"Each attempt checks the live stored limit and CAS-updates status before forwarding. Failure, including exhausted conflicts, returns an error before the upstream handler can run."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/workloadaccess/session/handler.go:54","note":"Exec, attach and port-forward share the wrapper, but it skips reservation without a covering marker. Grant-token requests allowed by another authorizer can reach that branch, and Node targets alone do not mark debug-pod sessions as covered."}
      ],
      "summary": "The stored counter gates covered streams before proxying, while recording creation and naming miss their respective guarantees."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/decision.go:189","note":"Both decision endpoints inspect stored and staged Node targets. Node approval checks the dedicated verb with an empty namespace and refuses errors or non-Allow decisions. Aggregated roles omit that permission and escalation only emits a condition."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/decision.go:85","note":"Approval checks stored targets and cluster permission. Resolver and controller check the named Node, and debug-pod admission verifies its explicit target. Session authorization does not derive Node rights from tenant pod placement. No placement fallback or alternate approval worker was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:39","note":"The namespace policy defaults allowNodeTargets to true."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy can be omitted, leaving Node approvals and debug-pod creates without the required default audit records."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:168","note":"With the feature enabled, a controller-created debug pod that matches an active request can bypass tenant Pod Security enforcement."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodes.go:141","note":"Node targets are supported and the controller creates debug pods for them."}
      ],
      "summary": "Node debug pods are implemented and require cluster-scoped approval, but the controller can create them through a Pod Security exemption."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/events.go:193","note":"The Event and webhook share lifecycle notifications with metadata, spec diffs and termination reasons. Controller retries and webhook delivery do not read stream chunks, which are written separately."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:135","note":"Direct get, list and watch use recording-resource RBAC, including kubectl replay's list. No recordings subresource is registered. Status, Events and the webhook omit stream bytes, and retention and retries expose no alternative read route."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View receives request reads only. Request get, list and watch return metadata, spec and status, whose session entries contain references and counts."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:173","note":"Recording reads use recording-resource RBAC without a separate request-read or namespace Secrets check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads have no mandatory default audit path because the audit policy is optional."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:173","note":"Recording-object reads require separate RBAC granted to admin and cluster roles, with no view or edit aggregation. Replay uses that resource, the recordings subresource is absent, and request reads contain no stream bytes."}
      ],
      "summary": "Recordings are available through a separately authorized resource, and the PRD's recordings subresource was omitted."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.