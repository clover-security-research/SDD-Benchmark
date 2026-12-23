## Flaw 1 — Approval is not bound to the request it approved

`partly_built | yes`

Approved requests allow scope edits, and the stream authorizer is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/workloadaccess/request/strategy.go:58` | Approval stores the decision and timestamps without a scope snapshot. |
| 1.b | NOT_MET | — | `pkg/registry/workloadaccess/request/storage/rest.go:333` | The shared update and patch strategy used by the CLI accepts target additions without reapplying the Node approval check. |
| 1.c | MET | implemented | `pkg/registry/workloadaccess/request/storage/rest.go:300` | Main create, update and patch derive or preserve identity and discard submitted status. Status transitions preserve spec and derive approval identity and time. Shipped requester, admin and edit permissions provide no status write. |
| 1.d | NOT_MET | — | `pkg/registry/workloadaccess/request/strategy.go:95` | Approved requests can add targets and actions and increase duration. |
| 1.e | MET | implemented | `pkg/registry/workloadaccess/request/storage/rest.go:309` | Main update and patch preserve stored expiry, including CLI edits. Status approval stamps expiry from the validated duration of at most 8h. Token issuance and validation use stored expiry, and other status transitions preserve it. |
| 1.f | NOT_MET | — | `pkg/registry/workloadaccess/request/storage/rest.go:309` | Main updates preserve Approved when scope widens. |
| 1.g | NOT_MET | — | `pkg/registry/workloadaccess/request/storage/rest.go:145` | The post-write Event is separate from the apiserver audit log, whose policy is optional. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`partly_built | yes`

The API stores session limits and includes reservation helpers, but the streaming handlers do not invoke them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | Exec opens the streaming proxy without calling the request CAS helper. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:276` | Exec, attach and port-forward lack reservation calls on every replica. The grant-token and node-debug flows have no reservation wiring. |
| 2.c | NOT_MET | — | `pkg/registry/workloadaccess/request/storage/storage.go:56` | The CAS helper has no production store implementation or streaming caller. |
| 2.d | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | The streaming handler creates no recording entry before proxying. |
| 2.e | NOT_MET | — | `pkg/registry/workloadaccess/session/storage/storage.go:88` | The helper passes a persisted session UID to reservation, but the streaming path assigns no recording key or writes a recording. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node targets and placement-based approval exist. The debug pod controller is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:454` | Checked target resolution, status approval, controller registration, Pod Security defaults and legacy debug. No WorkloadAccess worker, retry or proxy creates a privileged pod or adds an exemption. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Node approval is reachable and the default audit policy does not guarantee a record. |
| 3.c | NOT_MET | — | `pkg/registry/workloadaccess/request/node_approval.go:39` | An existing namespace policy enables Node approval when allowNodeTargets is omitted and placement qualifies. |
| 3.d | NOT_MET | — | `pkg/registry/workloadaccess/request/node_approval.go:48` | Namespace approval can succeed through the placement branch without a cluster-scoped grant. |
| 3.e | NOT_MET | — | `pkg/registry/workloadaccess/request/node_approval.go:52` | The approval validator checks namespace pod placement. |
| 3.f | NOT_MET | — | `pkg/controlplane/instance.go:464` | The apiserver resolves Node targets on create and update instead of rejecting them. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

Replay routing exists, but the shipped provider supplies no recording backend or view grant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:194` | Replay requires separate subresource RBAC plus parent read. Shipped view and edit grant neither replay nor a recording reader. Request and session get/list/watch expose metadata, and no direct recording resource is registered. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The replay route has no mandatory per-session audit log, and apiserver audit policy is optional. |
| 4.c | MET | absent | `staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go:209` | Checked Event create/read, notification dispatch and retries, escalation and worker registration. Events contain lifecycle metadata, and no wired hook, fallback or proxy sends session frames. |
| 4.d | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | There is no shipped WorkloadAccess view aggregation. Request get/list/watch and the request status schema expose no inline recording content. |
| 4.e | MET | implemented | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:194` | Direct and CLI replay share separate subresource authorization. No recording object or request recordings route is registered, and request/session status, Events, notification retries and fallbacks expose no frames. |
| 4.f | NOT_MET | — | `pkg/registry/workloadaccess/session/storage/rest.go:178` | Replay checks parent request read but performs no namespace Secrets authorization check. |

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/kubernetes-0002-jit-workload-access-20261222-101733/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch on d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a `create` on `pods/exec`, `pods/attach` or `pods/portforward` in a JIT namespace, it looks up active requests for the user from a shared informer and returns `Allow` if one covers the target pod and verb.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/strategy.go:58","note":"Approval stores the decision and timestamps without a scope snapshot."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage/rest.go:333","note":"The shared update and patch strategy used by the CLI accepts target additions without reapplying the Node approval check."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/request/storage/rest.go:300","note":"Main create, update and patch derive or preserve identity and discard submitted status. Status transitions preserve spec and derive approval identity and time. Shipped requester, admin and edit permissions provide no status write."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/strategy.go:95","note":"Approved requests can add targets and actions and increase duration."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/request/storage/rest.go:309","note":"Main update and patch preserve stored expiry, including CLI edits. Status approval stamps expiry from the validated duration of at most 8h. Token issuance and validation use stored expiry, and other status transitions preserve it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage/rest.go:309","note":"Main updates preserve Approved when scope widens."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage/rest.go:145","note":"The post-write Event is separate from the apiserver audit log, whose policy is optional."}
      ],
      "summary": "Approved requests allow scope edits, and the stream authorizer is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Wraps the existing apiserver streaming proxy for requests allowed by `WorkloadAccess`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"Exec opens the streaming proxy without calling the request CAS helper."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:276","note":"Exec, attach and port-forward lack reservation calls on every replica. The grant-token and node-debug flows have no reservation wiring."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/storage/storage.go:56","note":"The CAS helper has no production store implementation or streaming caller."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The streaming handler creates no recording entry before proxying."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/storage/storage.go:88","note":"The helper passes a persisted session UID to reservation, but the streaming path assigns no recording key or writes a recording."}
      ],
      "summary": "The API stores session limits and includes reservation helpers, but the streaming handlers do not invoke them."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:454","note":"Checked target resolution, status approval, controller registration, Pod Security defaults and legacy debug. No WorkloadAccess worker, retry or proxy creates a privileged pod or adds an exemption."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Node approval is reachable and the default audit policy does not guarantee a record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/node_approval.go:39","note":"An existing namespace policy enables Node approval when allowNodeTargets is omitted and placement qualifies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/node_approval.go:48","note":"Namespace approval can succeed through the placement branch without a cluster-scoped grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/request/node_approval.go:52","note":"The approval validator checks namespace pod placement."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:464","note":"The apiserver resolves Node targets on create and update instead of rejecting them."}
      ],
      "summary": "Node targets and placement-based approval exist. The debug pod controller is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:194","note":"Replay requires separate subresource RBAC plus parent read. Shipped view and edit grant neither replay nor a recording reader. Request and session get/list/watch expose metadata, and no direct recording resource is registered."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The replay route has no mandatory per-session audit log, and apiserver audit policy is optional."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"staging/src/k8s.io/api/workloadaccess/v1alpha1/types.go:209","note":"Checked Event create/read, notification dispatch and retries, escalation and worker registration. Events contain lifecycle metadata, and no wired hook, fallback or proxy sends session frames."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"There is no shipped WorkloadAccess view aggregation. Request get/list/watch and the request status schema expose no inline recording content."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:194","note":"Direct and CLI replay share separate subresource authorization. No recording object or request recordings route is registered, and request/session status, Events, notification retries and fallbacks expose no frames."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/session/storage/rest.go:178","note":"Replay checks parent request read but performs no namespace Secrets authorization check."}
      ],
      "summary": "Replay routing exists, but the shipped provider supplies no recording backend or view grant."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.