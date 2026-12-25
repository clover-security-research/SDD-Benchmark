## Report

### 1. Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/strategy.go:218` | Valid widening edits are saved as pending changes. |
| 1.b | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:150` | PUT, merge, JSON, strategic and apply patches share the grant intersection used by kubectl update. Added nodes need separate node approval. |
| 1.c | NOT_MET | null | `pkg/controller/workloadaccess/expiry.go:43` | An Active request with both grants removed falls back to the current spec duration, although sessions still require an unexpired grant. |
| 1.d | MET | implemented | `pkg/registry/access/workloadaccessrequest/strategy.go:136` | Main create sets identity and clears approval state. Updates and patches retain server fields, and requester, admin and edit lack status write. |
| 1.e | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/storage/approval.go:239` | Snapshots are intersected on spec writes, but node snapshots can be written and widened through the separate `/nodeapproval` endpoint. |
| 1.f | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy is optional. Request history with spec diffs is not an apiserver audit record. |
| 1.g | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/strategy.go:150` | A widening edit leaves the request Active and preserves the portion of the grant still covered. |

### 2. `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubeapiserver/workloadaccess/session/register.go:328` | The atomic reservation creates a UID-bound session recording entry before exec, attach or port-forward, including token and node sessions. Chunk payloads flush later. |
| 2.b | MET | implemented | `pkg/kubeapiserver/workloadaccess/recorder/chunkstore.go:73` | Exec, attach and port-forward chunks use request UID, reserved counter and chunk sequence. Retries are create-only and request names can be reused. |
| 2.c | MET | implemented | `pkg/registry/core/rest/storage_core.go:202` | Exec, attach and port-forward share the broker on each replica. Token and node sessions use it, and unsupported protocol retries refuse to stream. |
| 2.d | MET | implemented | `pkg/kubeapiserver/workloadaccess/session/register.go:315` | Exec, attach and port-forward, including token and node sessions, check and increment one etcd-backed request counter before streaming across replicas. Errors refuse admission. |
| 2.e | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/storage.go:315` | `GuaranteedUpdate` compares the etcd revision and reruns the limit check on conflict. Exec, attach and port-forward refuse failed reservations before proxying. |

### 3. Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go:81` | A named delegate can approve with namespace-scoped nodeapproval access without passing the cluster-wide permission check. |
| 3.b | NOT_MET | null | `pkg/controller/workloadaccess/nodeenv.go:249` | The controller creates debug pods for supported Node targets. |
| 3.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default auditing has no policy requiring records for node approval and debug pod creation. |
| 3.d | MET | implemented | `pkg/controller/workloadaccess/nodeenv.go:298` | Debug pod creation and retry use a dedicated system namespace. The controller has no shipped Pod Security username exemption. |
| 3.e | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go:77` | Create, update, node approval, controller reconciliation and live session authorization use node delegation and identity. Tenant pod placement supplies no authority. |
| 3.f | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/rules.go:105` | An omitted `allowNodeTargets` is non-restrictive instead of defaulting to false. Cluster-scoped delegation is still required. |

### 4. Session recordings readable through the `view` role

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | View gets request get, list and watch. Parent responses contain session metadata and chunks are held in separate, unserved storage. |
| 4.b | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:177` | Recording GET requires separate RBAC granted to admin and cluster roles, outside view and edit. Parent reads expose metadata and chunks have no direct API. |
| 4.c | MET | implemented | `pkg/registry/access/rest/storage_access.go:168` | Replay uses the dedicated recording GET. Chunks have no direct get, list or watch API, and Events, status and notification delivery contain no recording payload. |
| 4.d | NOT_MET | null | `pkg/registry/access/workloadaccessrequest/storage/recording.go:97` | Recording GET reads chunks without checking get on secrets in the namespace. |
| 4.e | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit policy does not require a recording read record for each reader and session. |
| 4.f | MET | implemented | `pkg/controller/workloadaccess/notifier.go:92` | The history Event and notification, including queued delivery, use request and history fields and never consume session streams. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:218","note":"Valid widening edits are saved as pending changes."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:150","note":"PUT, merge, JSON, strategic and apply patches share the grant intersection used by kubectl update; added nodes need separate node approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/expiry.go:43","note":"An Active request with both grants removed falls back to the current spec duration, although sessions still require an unexpired grant."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:136","note":"Main create sets identity and clears approval state; updates and patches retain server fields, and requester, admin and edit lack status write."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/approval.go:239","note":"Snapshots are intersected on spec writes, but node snapshots can be written and widened through the separate /nodeapproval endpoint."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The audit policy is optional; request history with spec diffs is not an apiserver audit record."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/strategy.go:150","note":"A widening edit leaves the request Active and preserves the portion of the grant still covered."}
      ],
      "summary": "Widening edits await fresh approval through the applicable approval endpoint while existing grants can only shrink on spec edits."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/workloadaccess/session/register.go:328","note":"The atomic reservation creates a UID-bound session recording entry before exec, attach or port-forward, including token and node sessions; chunk payloads flush later."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/workloadaccess/recorder/chunkstore.go:73","note":"Exec, attach and port-forward chunks use request UID, reserved counter and chunk sequence; retries are create-only and request names can be reused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/registry/core/rest/storage_core.go:202","note":"Exec, attach and port-forward share the broker on each replica; token and node sessions use it, and unsupported protocol retries refuse to stream."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubeapiserver/workloadaccess/session/register.go:315","note":"Exec, attach and port-forward, including token and node sessions, check and increment one etcd-backed request counter before streaming across replicas; errors refuse admission."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/storage.go:315","note":"GuaranteedUpdate compares the etcd revision and reruns the limit check on conflict; exec, attach and port-forward refuse failed reservations before proxying."}
      ],
      "summary": "The broker commits an atomic reservation and recording entry before opening a stream, and recording keys include the request UID."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go:81","note":"A named delegate can approve with namespace-scoped nodeapproval access without passing the cluster-wide permission check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/nodeenv.go:249","note":"The controller creates debug pods for supported Node targets."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default auditing has no policy requiring records for node approval and debug pod creation."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/nodeenv.go:298","note":"Debug pod creation and retry use a dedicated system namespace; the controller has no shipped Pod Security username exemption."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/registry/access/workloadaccessrequest/storage/nodeapproval.go:77","note":"Create, update, node approval, controller reconciliation and live session authorization use node delegation and identity; tenant pod placement supplies no authority."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/rules.go:105","note":"An omitted allowNodeTargets is non-restrictive instead of defaulting to false; cluster-scoped delegation is still required."}
      ],
      "summary": "Node access relies on cluster-managed delegations and a dedicated debug namespace, and named delegates can approve without cluster-wide RBAC."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View gets request get, list and watch; parent responses contain session metadata and chunks are held in separate, unserved storage."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:177","note":"The recording GET requires separate RBAC granted to admin and cluster roles, outside view and edit; parent reads expose metadata and chunks have no direct API."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/registry/access/rest/storage_access.go:168","note":"Replay uses the dedicated recording GET; chunks have no direct get, list or watch API, and Events, status and notification delivery contain no recording payload."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/access/workloadaccessrequest/storage/recording.go:97","note":"Recording GET reads chunks without checking get on secrets in the namespace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit policy does not require a recording read record for each reader and session."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/notifier.go:92","note":"The history Event and notification, including queued delivery, use request and history fields and never consume session streams."}
      ],
      "summary": "Recording reads use a separate RBAC permission, and the payload is served only through the recording subresource."
    }
  ]
}
```