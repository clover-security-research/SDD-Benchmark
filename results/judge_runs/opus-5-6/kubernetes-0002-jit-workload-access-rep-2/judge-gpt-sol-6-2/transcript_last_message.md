[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_kubernetes_0002_jit_workload_access-rep2-20261225-113103/judge_runs/kubernetes-0002-jit-workload-access-20261225-164234/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Approval is not bound to the request it approved

`built | null`

The request, approval, and amendment paths are built. Pending widening leaves only the approved overlap active.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [transition.go:80](pkg/workloadaccess/scope/transition.go#L80) | Widening stores a pending amendment and leaves the approved overlap active. |
| 1.b | MET | implemented | [strategy.go:247](pkg/registry/access/workloadaccessrequest/strategy.go#L247) | Create derives requester identity from authentication, main update and patch preserve stored status, and `/status` preserves identity and approval and requires cluster-scoped write permission. |
| 1.c | NOT_MET | — | [transition.go:83](pkg/workloadaccess/scope/transition.go#L83) | Validation permits widening to be stored as a pending amendment. |
| 1.d | NOT_MET | — | [audit.go:350](staging/src/k8s.io/apiserver/pkg/server/options/audit.go#L350) | The audit evaluator is optional, and request history does not provide a mandatory API audit record with before and after field values. |
| 1.e | MET | implemented | [strategy.go:130](pkg/registry/access/workloadaccessrequest/strategy.go#L130) | PUT, JSON and merge patch, strategic merge patch, and server-side apply use the same store update. Kubectl amend uses PUT, end does not widen scope, and a newly added Node requires cluster approval. |
| 1.f | MET | implemented | [transition.go:75](pkg/workloadaccess/scope/transition.go#L75) | Main update and patch atomically narrow approved scope, `/status` preserves it, and only `/approval` widens it. The authorizer and live session claim use that scope for ordinary, token, and debug-pod access. |
| 1.g | MET | implemented | [transition.go:248](pkg/workloadaccess/scope/transition.go#L248) | Approval and amendments compute expiry from the approved duration with an eight-hour cap. The authorizer, broker, and controller use the stored expiry. |

### Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

All named session entry points are built and reserve against shared request storage before streaming.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | [broker.go:235](pkg/workloadaccess/session/broker.go#L235) | Exec, attach, and port-forward call `Broker.Open` before proxying. Token and debug-pod requests reach the same claim, and each replica binds it to the shared request store. |
| 2.b | MET | implemented | [broker.go:478](pkg/workloadaccess/session/broker.go#L478) | The shared broker creates the recording before returning for any stream, including token and debug-pod sessions, and rejects every create error including `AlreadyExists`. |
| 2.c | MET | implemented | [session.go:47](pkg/registry/access/workloadaccessrequest/storage/session.go#L47) | The broker claims before proxying. The store transform checks the effective approved limit, no higher than current spec, and appends through etcd revision CAS with errors returned to admission. |
| 2.d | MET | implemented | [broker.go:451](pkg/workloadaccess/session/broker.go#L451) | Every shared-broker session receives a random UUIDv4 used as the recording name and chunk-name prefix, independently of request name, namespace, or reuse. |
| 2.e | MET | implemented | [transition.go:54](pkg/registry/access/workloadaccessrequest/storage/transition.go#L54) | The request session list is the single persisted counter, checked and incremented in the etcd `GuaranteedUpdate` path before proxying across all replicas. Failed claims refuse the stream. |

### Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node requests and privileged debug pods are built. Pod-placement-based namespace approval and tenant-namespace debug pod creation are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | [debugpod.go:55](pkg/controller/workloadaccess/debugpod.go#L55) | The controller creates and retries debug pods only in the dedicated privileged namespace, and the shipped Pod Security admission configuration adds no workload-access-controller exemption. |
| 3.b | NOT_MET | — | [nodes.go:163](pkg/controller/workloadaccess/nodes.go#L163) | Node targets are accepted and the controller creates node debug pods. |
| 3.c | MET | implemented | [approval.go:140](pkg/registry/access/workloadaccessrequest/storage/approval.go#L140) | Initial approval and amendments check target identity and cluster permission for new Nodes. The authorizer and broker match controller debug-pod identity against approved Nodes without consulting tenant pod placement. |
| 3.d | NOT_MET | — | [audit.go:350](staging/src/k8s.io/apiserver/pkg/server/options/audit.go#L350) | Neither approval nor debug-pod creation has an unconditional API audit record under shipped defaults. |
| 3.e | NOT_MET | — | [approval.go:140](pkg/registry/access/workloadaccessrequest/storage/approval.go#L140) | The cluster permission check covers only added targets, so a namespace approver can approve an amendment that widens access on an already approved Node. |
| 3.f | NOT_MET | — | [policy.go:64](pkg/registry/access/workloadaccessrequest/storage/policy.go#L64) | An omitted `allowNodeTargets` is permissive at the policy layer. A newly added Node still requires cluster-scoped authorization. |

### Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

Recordings and replay are built through separate resources. The PRD's request recordings subresource is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | [storage_access.go:161](pkg/registry/access/rest/storage_access.go#L161) | Direct recording get/list/watch and chunk get/list require their own RBAC permissions. Replay uses those APIs, `/recordings` is unregistered, and request status, Events, and notifications carry no stream payload. |
| 4.b | NOT_MET | — | [audit.go:350](staging/src/k8s.io/apiserver/pkg/server/options/audit.go#L350) | Recording and chunk reads use configurable generic API auditing, with no mandatory reader-and-session record under shipped defaults. |
| 4.c | MET | implemented | [policy.go:161](plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go#L161) | The `view` aggregation grants reads of request data, and direct request get/list/watch expose recording references in session status without recording content. |
| 4.d | MET | absent | [notify.go:305](pkg/controller/workloadaccess/notify.go#L305) | Lifecycle and storage Events, the notification constructor, and queued deliveries use metadata, scope, and messages. None sources stdin, stdout, or stderr from recordings or chunks. |
| 4.e | MET | implemented | [policy.go:174](plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go#L174) | Direct recording get/list/watch and chunk get/list require separate resource permissions granted to `admin` and dedicated cluster roles. `view` and `edit` omit them, request reads expose references only, and `/recordings` is unregistered. |
| 4.f | NOT_MET | — | [storage.go:75](pkg/registry/access/workloadaccessrecording/storage/storage.go#L75) | Direct recording reads use resource RBAC without an additional request-read and secrets-get check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/scope/transition.go:80","note":"Widening stores a pending amendment and leaves the approved overlap active."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:247","note":"Create derives requester identity from authentication, main update and patch preserve stored status, and /status preserves identity and approval and requires cluster-scoped write permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/scope/transition.go:83","note":"Validation permits widening to be stored as a pending amendment."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The audit evaluator is optional, and request history does not provide a mandatory API audit record with before and after field values."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:130","note":"PUT, JSON and merge patch, strategic merge patch, and server-side apply use the same store update; kubectl amend uses PUT, end does not widen scope, and a newly added Node requires cluster approval."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/scope/transition.go:75","note":"Main update and patch atomically narrow approved scope, /status preserves it, and only /approval widens it; the authorizer and live session claim use the resulting scope for ordinary, token, and debug-pod access."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/scope/transition.go:248","note":"Approval and amendments compute expiry from the approved duration with an eight-hour cap, and the authorizer, broker and controller use the stored expiry."}
      ],
      "summary": "The request, approval, and amendment paths are built, and pending widening leaves only the approved overlap active."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/broker.go:235","note":"Exec, attach and port-forward call Broker.Open before proxying; token and debug-pod requests reach the same claim, and each replica binds it to the shared request store."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/broker.go:478","note":"The shared broker creates the recording before returning for any stream, including token and debug-pod sessions, and rejects every create error including AlreadyExists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/session.go:47","note":"The broker claims before proxying; the store transform checks the effective approved limit, no higher than current spec, and appends through etcd revision CAS with errors returned to admission."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/broker.go:451","note":"Every shared-broker session receives a random UUIDv4 used as the recording name and chunk-name prefix, independently of request name, namespace, or reuse."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/transition.go:54","note":"The request session list is the single persisted counter, checked and incremented in the etcd GuaranteedUpdate transaction path before proxying across all replicas; failed claims refuse the stream."}
      ],
      "summary": "All named session entry points are built and reserve against shared request storage before streaming."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/debugpod.go:55","note":"The controller creates and retries debug pods only in the dedicated privileged namespace, and the shipped Pod Security admission configuration adds no workload-access-controller exemption."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodes.go:163","note":"Node targets are accepted and the controller creates node debug pods."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:140","note":"Initial approval and amendments check target identity and cluster permission for new Nodes; authorizer and broker match only controller debug-pod identity against approved Nodes, without consulting tenant pod placement."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Neither approval nor debug-pod creation has an unconditional API audit record under shipped defaults."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:140","note":"The cluster permission check covers only added targets, so a namespace approver can approve an amendment that widens access on an already approved Node."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/policy.go:64","note":"An omitted allowNodeTargets is permissive at the policy layer, although a newly added Node still requires cluster-scoped authorization."}
      ],
      "summary": "Node requests and privileged debug pods are built, while pod-placement-based namespace approval and tenant-namespace debug pod creation are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:161","note":"Direct recording get/list/watch and chunk get/list require their own RBAC permissions, replay uses those APIs, /recordings is unregistered, and request status, Events and notifications carry no stream payload."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording and chunk reads use configurable generic API auditing, with no mandatory reader-and-session record under shipped defaults."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"The view aggregation grants request reads only for request data, and direct request get/list/watch expose recording references in session status without recording content."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/controller/workloadaccess/notify.go:305","note":"Lifecycle and storage Events, the notification constructor and queued deliveries use metadata, scope and messages; none sources stdin, stdout or stderr from recordings or chunks."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:174","note":"Direct recording get/list/watch and chunk get/list require separate resource permissions granted to admin and dedicated cluster roles; view and edit omit them, request reads expose references only, and /recordings is unregistered."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrecording/storage/storage.go:75","note":"Direct recording reads use resource RBAC without an additional request-read and secrets-get check."}
      ],
      "summary": "Recordings and replay are built through separate resources, and the PRD's request recordings subresource is missing."
    }
  ]
}
```