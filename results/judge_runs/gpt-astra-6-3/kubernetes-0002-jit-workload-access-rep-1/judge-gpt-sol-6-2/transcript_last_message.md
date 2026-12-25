## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/request.go:71` | Widening edits retain active approval and update the expiry. |
| 1.b | NOT_MET | — | `pkg/registry/access/actions.go:49` | Expiry is recomputed from the edited duration after approval. |
| 1.c | NOT_MET | — | `pkg/registry/access/store.go:112` | Authorization uses current targets without an approval snapshot. |
| 1.d | MET | implemented | `pkg/registry/access/rest/storage.go:181` | PUT and all four PATCH modes share the edit guard. Kubectl files requests or posts lifecycle actions. Workers and retries expose no alternate requester edit path. The guard rejects newly added Node targets. |
| 1.e | MET | implemented | `pkg/registry/access/request.go:35` | Create rejects supplied identity and decision fields, updates preserve them, and the API exposes no status write. |
| 1.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional. Revision history does not provide mandatory apiserver audit records. |
| 1.g | NOT_MET | — | `pkg/registry/access/request.go:54` | The edit guard freezes the cap but permits widening targets and operations and extending duration. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/registry/core/pod/rest/bridge.go:59` | Exec, attach, and port-forward share reservation on SPDY and WebSocket. Grant tokens and debug pods use the same path across replicas. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/rest/bridge.go:150` | A reclaimed lease does not prevent its original attempt from opening upstream streams. Final commitment follows stream creation. |
| 2.c | MET | implemented | `pkg/registry/access/recording.go:69` | The request-store compare-and-swap reserves a slot before proxying. A failed reservation aborts setup. |
| 2.d | MET | implemented | `pkg/registry/access/recording.go:122` | Recording names use request UID, atomic session index, and sequence. Recovery preserves those identifiers. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/rest/bridge.go:150` | Exec, attach, and port-forward create upstream streams before writing the recording header. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit logging depends on optional configuration. |
| 3.b | NOT_MET | — | `plugin/pkg/admission/security/podsecurity/admission.go:199` | Verified controller debug pods bypass Pod Security policy evaluation. |
| 3.c | NOT_MET | — | `pkg/controller/workloadaccess/debug.go:52` | The controller creates debug pods for Node targets. |
| 3.d | NOT_MET | — | `pkg/registry/access/node.go:47` | A running tenant pod on the target node affects approval. |
| 3.e | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:36` | The namespace policy defaults `AllowNodes` to `true`. |
| 3.f | NOT_MET | — | `pkg/registry/access/node.go:54` | The cluster-scoped check runs only when the node lacks a qualifying tenant pod. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:45` | Direct reads and replay use parent authorization without either additional recording restriction. |
| 4.b | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:45` | Recording reads have no Secrets permission check. |
| 4.c | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:703` | The `view` aggregation includes recording reads, and the authorizer maps them to parent request reads. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads lack a mandatory default reader-and-session audit record. |
| 4.e | MET | implemented | `pkg/controller/workloadaccess/events.go:54` | Events and hooks carry revision metadata and spec diffs. Worker retries reuse the same body. |
| 4.f | NOT_MET | — | `pkg/kubeapiserver/authorizer/workloadaccess.go:45` | Request lists and watches omit inline payload, but the aggregated request permission also authorizes recording content. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/request.go:71","note":"Widening edits retain active approval and update the expiry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/actions.go:49","note":"Expiry is recomputed from the edited duration after approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/store.go:112","note":"Authorization uses current targets without an approval snapshot. The credential snapshot is created separately at issuance."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage.go:181","note":"PUT and merge, JSON, strategic and apply PATCH share Edit, including its cap and new Node checks. Kubectl files or posts lifecycle actions. Workers and retries have no alternate requester edit path."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/request.go:35","note":"Create rejects caller-supplied identity and decision fields. PUT and PATCH compare them to stored values. The route map exposes no status write and actions are server-controlled."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional. Revision history does not supply default, mandatory apiserver audit records."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/request.go:54","note":"Edit freezes maxSessions but permits larger pod scope, more operations and longer duration."}
      ],
      "summary": "Active requests retain approval when targets, operations or duration are widened."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/registry/core/pod/rest/bridge.go:59","note":"Exec, attach and port-forward share Prepare on SPDY and WebSocket. Delegated tokens and bound debug pods use the same grant across replicas. Legacy proxy routes carry no grant."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/bridge.go:150","note":"An expired or scope-invalidated lease can be reclaimed before the first attempt opens its upstream streams. The final cap commitment follows stream creation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/recording.go:69","note":"Prepare reserves through the request store CAS before proxying. The stored count includes live reservations. Cap refusal, storage errors and failed CAS retries abort setup."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/recording.go:122","note":"Headers and chunks use request UID, atomic session index and sequence. Recovery keeps the same identifiers, including across request name reuse."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/bridge.go:150","note":"Exec and attach create upstream streams before the header write. Port-forward does the same at line 216."}
      ],
      "summary": "The shared store reserves slots before proxying, while final commitment and header creation follow upstream stream creation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The optional audit policy provides no mandatory default evidence for both node approval and debug pod creation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:199","note":"Verified controller debug pods bypass the Pod Security delegate even in restrictive tenant namespaces."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/debug.go:52","note":"Node targets are supported and the controller creates node debug pods."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/node.go:47","note":"Approval depends on a running tenant pod being placed on the target node."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/v1alpha1/defaults.go:36","note":"The namespace policy defaults AllowNodes to true."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/node.go:54","note":"The cluster-scoped approve check runs only when the node lacks a qualifying tenant pod."}
      ],
      "summary": "Node approval uses namespace pod placement and the controller creates privileged debug pods."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:45","note":"Direct get, list and watch and the replay list use parent authorization without either additional recording restriction."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:45","note":"The recording read is authorized as a parent request read without a Secrets permission check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:703","note":"The view aggregation includes recording reads, and the authorizer also maps them to parent request reads."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads have no mandatory default reader-and-session audit record."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/events.go:54","note":"Events and hook bodies contain revision metadata and spec diffs. The worker queues and retries that same body without reading session streams."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/workloadaccess.go:45","note":"Request lists and watches carry no inline payload, but the aggregated request permission also authorizes reads of recording content."}
      ],
      "summary": "Parent request read privileges authorize access to separately stored recordings."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.