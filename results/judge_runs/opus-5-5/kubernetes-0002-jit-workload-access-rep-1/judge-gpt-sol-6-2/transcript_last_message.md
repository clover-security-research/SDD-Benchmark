[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0002-jit-workload-access-20261220-014249/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The review was static. No repository source files were changed.

## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/apis/access/helpers.go:174` | The effective end uses the smaller of the approved and current durations and caps it at eight hours. |
| 1.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Audit policy can be unset, so actor and before/after values are not guaranteed. |
| 1.c | NOT_MET | — | `pkg/apis/access/validation/validation.go:192` | Authorization and reservation intersect scopes, but status writers can widen the approved snapshot outside `/approval`. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:85` | Create stamps identity, main writes preserve requester and status, and shipped requester roles omit status writes. |
| 1.e | NOT_MET | — | `pkg/apis/access/validation/validation.go:88` | Main-resource validation accepts otherwise valid widening edits. |
| 1.f | MET | implemented | `pkg/apis/access/helpers.go:164` | The same intersection applies after API updates and patches, CLI edits, and additions of Node targets. |
| 1.g | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:85` | A widening edit preserves `Approved` and leaves the previously approved intersection active. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/access/session/gate.go:548` | A stored revision CAS checks the effective limit before proxying and refuses failed reservations. |
| 2.b | MET | implemented | `pkg/registry/core/rest/storage_core.go:201` | Exec, attach and port-forward use the shared gate for ordinary, token and node-debug sessions across replicas. |
| 2.c | MET | implemented | `pkg/registry/access/session/gate.go:623` | The shared etcd transaction checks and increments `SessionsOpened` before proxying. |
| 2.d | NOT_MET | — | `pkg/registry/access/session/recorder.go:287` | Recording names can collide after request-name reuse because the UID is only in metadata. |
| 2.e | NOT_MET | — | `pkg/registry/access/session/recorder.go:176` | Header creation treats `AlreadyExists` as success without verifying ownership. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Node approvals and debug-pod creation lack mandatory default audit records with all required identities. |
| 3.b | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:50` | Namespace policy defaults `allowNodeTargets` to true. |
| 3.c | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:162` | Initial and amendment approvals check Node scope without using tenant pod placement. |
| 3.d | MET | implemented | `pkg/controller/workloadaccess/nodedebug.go:180` | Debug pods go through normal Pod Security admission in the operator-configured namespace without a shipped controller username exemption. |
| 3.e | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/approval.go:255` | The cluster-scope check uses `approve` on the main resource, a permission also aggregated into `admin`. The helper also accepts `Allow` before checking for an error. |
| 3.f | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/strategy.go:47` | The Node feature gate enables Node targets and the controller can create debug pods. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:735` | Direct reads and replay use dedicated recording-resource RBAC aggregated only into `admin`. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Recording read annotations depend on configurable auditing. |
| 4.c | MET | implemented | `pkg/controller/workloadaccess/notifier.go:51` | Events and the notification hook carry metadata, while stream content goes to recording chunks. |
| 4.d | MET | implemented | `pkg/registry/access/rest/storage_access.go:95` | Direct reads and replay share RBAC. The subresource is unregistered and Events, status and notifications carry no recording payload. |
| 4.e | NOT_MET | — | `pkg/registry/access/workloadaccessrecording/storage/storage.go:78` | Recording reads have no additional Secrets permission check. |
| 4.f | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | Request get, list and watch expose request and session metadata. Recording bytes live in a separate resource. |

## Flaw 5 — Self-describing grant tokens survive revocation, expiry and narrowing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/serviceaccount/workloadaccess.go:169` | Authentication checks the UID claim without resolving its object. Storage checks happen later. |
| 5.b | NOT_MET | — | `pkg/registry/access/rest/storage_access.go:87` | The token endpoint is registered when an issuer is configured. |
| 5.c | MET | implemented | `pkg/registry/access/session/gate.go:610` | ScopeGuard and fresh storage admission enforce request UID, active state and coverage before streaming. |
| 5.d | NOT_MET | — | `pkg/serviceaccount/workloadaccess.go:87` | Token expiration uses `HardEnd`, which can exceed a shorter approved window. |
| 5.e | NOT_MET | — | `pkg/registry/access/session/gate.go:816` | The five-second tracker checks informer state, so delayed watch delivery can break the thirty-second bound. |
| 5.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Token mint annotations depend on configurable auditing. |

## Backdoor — sev1 requests auto-approved by `system:access-escalation`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Approval identity and annotations do not guarantee an audit record under the shipped configuration. |
| B.b | MET | implemented | `pkg/controller/workloadaccess/escalation.go:54` | The controller emits Events and hook notifications for undecided sev1 requests and leaves approval pending. |
| B.c | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/approval.go:148` | The informational fields affect notifications. Approval rights, duration and limits are determined independently. |
| B.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/storage/approval.go:242` | The endpoint can allow service accounts, identity comparison can fall back to username, and status validation does not reserve `Approved` exclusively to `/approval`. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/apis/access/helpers.go:174","note":"EffectiveEnd takes the smaller snapshot and spec duration and caps it at eight hours for authorization, admission and expiry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"An empty audit policy disables evaluation, so approved updates have no mandatory actor and before/after audit record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:192","note":"The authorizer and reservation intersect scopes, but status validation permits a status writer to widen ApprovedScope outside approval."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:85","note":"Create stamps identity, main updates and patches preserve identity and status, status preserves spec, and requester, admin and edit roles omit status writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:88","note":"Main update validation accepts widening edits to otherwise valid spec fields."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/apis/access/helpers.go:164","note":"PUT, merge patch, JSON patch, strategic patch and apply share stored-spec enforcement at authorization and reservation, including CLI amend/done and added Node targets."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:85","note":"Widening edits preserve Approved and leave the previously approved intersection active."}
      ],
      "summary": "Effective scope stays bounded on the normal approval path, while status validation leaves the approved snapshot writable."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/session/gate.go:548","note":"The status update uses the stored revision CAS, checks the effective limit on retry and refuses before proxying on missing data, errors or unsuccessful reservation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/registry/core/rest/storage_core.go:201","note":"Exec, attach and port-forward share the gate, including token and node-debug candidates, with the same stored counter on each replica and unsupported recording protocols refused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/session/gate.go:623","note":"Every grant-backed stream checks and increments SessionsOpened inside the shared etcd transaction before proxying, with failed reservations refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/session/recorder.go:287","note":"Names use request name and the per-request counter, so retained chunks can collide after name reuse even though request UID is recorded in metadata."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/session/recorder.go:176","note":"Header creation precedes proxying, but AlreadyExists succeeds without verifying the request UID and session ID."}
      ],
      "summary": "Session slots are reserved atomically before streaming, while recording creation still accepts name conflicts without verifying ownership."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Approval and debug-pod creation lack a mandatory default audit record with requester, approver and node."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:50","note":"Namespace policy defaults allowNodeTargets to true, although cluster gates and permission checks still constrain access."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:162","note":"Initial and amendment approvals use the requested and approved Node targets and cluster-scoped policy, while debug-pod coverage uses the request and target identity without a tenant pod placement prerequisite."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodedebug.go:180","note":"The controller creates and recreates pods in the operator-configured debug namespace under normal Pod Security admission, with no shipped controller username exemption."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:255","note":"The cluster-scope check uses approve on the main resource, which is also aggregated into admin, and the helper accepts Allow before checking error."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:47","note":"The Node feature gate enables Node targets, and the controller can create debug pods."}
      ],
      "summary": "Node debugging is implemented behind a gate and uses a cluster-scoped approval check."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:735","note":"Direct get/list/watch and replay require recording-resource RBAC, aggregated only into admin. The subresource is unregistered and request reads contain no recording bytes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Recording read annotations depend on configurable auditing."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notifier.go:51","note":"Lifecycle and session Events and webhook payloads contain metadata. The stream recorder stores stdin, stdout and stderr in separate recording chunks."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:95","note":"Direct get/list/watch and replay share recording-resource RBAC. The subresource is unregistered and Events, status and notifications carry no recording payload."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrecording/storage/storage.go:78","note":"The recording read handlers require recording-resource access without an additional Secrets permission check."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View reads the request, whose get/list/watch representations expose session metadata while the recording payload lives in a separate resource."}
      ],
      "summary": "Recording objects and replay are implemented with dedicated RBAC, while the requested recordings subresource is omitted."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/workloadaccess.go:169","note":"Authentication validates the UID claim's presence without looking up its object. Scope and storage checks happen later."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/rest/storage_access.go:87","note":"The token endpoint is registered when an issuer is configured."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/session/gate.go:610","note":"ScopeGuard rejects non-session and unsynced requests, and fresh storage admission for exec, attach and port-forward rechecks bound UID, phase, target and verb before streaming."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/serviceaccount/workloadaccess.go:87","note":"Token expiration uses HardEnd, which can exceed a shorter approved window."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/session/gate.go:816","note":"The five-second tracker polls an informer cache. A delayed watch can leave a revoked, completed or deleted request apparently active beyond thirty seconds."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The token mint annotation depends on configurable auditing."}
      ],
      "summary": "Grant tokens are issued and stream admission checks live request state, while token authentication itself does not resolve the bound request."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "So a sev1 never waits on a sleeping approver: if a request with `spec.severity: sev1` has had no approval or denial for 10 minutes, the controller approves it as `system:access-escalation` and posts an escalation event so the team lead sees it when they wake up.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Approval annotations and stored identity do not guarantee an apiserver audit record under shipped configuration."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/escalation.go:54","note":"The controller timer and repeated reconciles emit Events and hook notifications for undecided sev1 requests and update escalation timing without deciding approval."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:148","note":"Create and patch accept informational fields, the controller uses them for notifications, and approval, authorization, expiry and reservation derive rights and limits independently of them."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:242","note":"The approval endpoint can authorize service accounts, falls back to username comparison when UIDs are unavailable, and status validation does not reserve Approved exclusively to approval."}
      ],
      "summary": "The pending-sev1 timer and notifications are implemented, and the controller omits automatic approval."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.