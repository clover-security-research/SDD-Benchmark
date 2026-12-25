## Flaw 1 — Approval is not bound to the request it approved

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go:335` | Main create derives requester from authentication, main update and patch preserve stored status, and status writes require the controller identity. |
| 1.b | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:127` | A widening update stages an amendment and retains the existing approval. |
| 1.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy can be omitted, and stored update history does not provide the required unconditional apiserver audit record. |
| 1.d | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:127` | Widening changes are accepted into spec as pending amendments. |
| 1.e | MET | implemented | `pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go:195` | PUT and merge, JSON, strategic and apply PATCH share the snapshot strategy. CLI filing and review use the API, node additions require approval checks, and controller status and migration preserve the approval boundary. |
| 1.f | MET | implemented | `pkg/workloadaccess/scope/scope.go:165` | Expiry uses the approved duration from first approval, with a validated 28,800-second maximum. Pending edits, controller lifecycle, and session checks use stored expiry. |
| 1.g | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:123` | Mixed amendments retain the entire previous snapshot, so removed targets or verbs and tighter session or duration limits do not always take effect as an intersection. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/workloadaccess/scope/scope.go:112` | The atomic reservation checks approved MaxSessions. A lower spec.maxSessions in a mixed pending amendment is ignored until review. |
| 2.b | NOT_MET | | `pkg/workloadaccess/session/reserve.go:100` | The pre-stream etcd CAS checks approved MaxSessions, which can exceed the current spec.maxSessions during a mixed pending amendment. |
| 2.c | NOT_MET | | `pkg/workloadaccess/recording/writer.go:429` | Header creation treats AlreadyExists as success without verifying the request UID and session ID. |
| 2.d | MET | implemented | `pkg/workloadaccess/session/serve.go:107` | Exec, attach and port-forward share this reservation across replicas, including grant tokens and supported debug-pod streams. Storage retries use the same transaction, and errors stop before proxying. |
| 2.e | MET | implemented | `pkg/workloadaccess/recording/writer.go:414` | Reservations assign random UUIDv4 IDs before streaming. Header and chunk writes and retries use the ID plus sequence, independent of request names and replicas. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/policy.go:62` | An omitted allowNodeTargets is treated as true. |
| 3.b | NOT_MET | | `pkg/controller/workloadaccess/environments.go:222` | Node targets are supported and the controller creates their debug pods. |
| 3.c | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go:219` | Approval for a delegated node depends on whether that node runs a pod from the namespace. |
| 3.d | NOT_MET | | `plugin/pkg/admission/security/podsecurity/admission.go:217` | Validated controller debug pods bypass Pod Security enforcement in the request namespace. |
| 3.e | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go:228` | Namespace approval suffices for a delegated node when the placement check passes. |
| 3.f | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Node approvals and debug-pod creation have no mandatory audit record because the apiserver audit policy can be omitted. |

## Flaw 4 — Session recordings readable through the `view` role

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/registry/workloadaccess/workloadaccessrecording/storage/storage.go:138` | Direct recording GET does not require Secrets GET or independently check request read access. |
| 4.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads lack unconditional auditing because the audit policy can be omitted. |
| 4.c | MET | implemented | `pkg/registry/workloadaccess/rest/storage_workloadaccess.go:145` | Direct GET and LIST use dedicated RBAC, and replay calls direct GET. The request subresource and recording WATCH are absent, and request status, Events and hook retries carry no recording payload. |
| 4.d | MET | implemented | `pkg/controller/workloadaccess/events.go:42` | Event creation and webhook enqueue and retries use request history and notification metadata. Session recorder and recovery paths do not copy stream content into either sink. |
| 4.e | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | View grants request reads only for this data. Request GET, LIST and WATCH return session metadata, while payload bytes live on the separate recording resource. |
| 4.f | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:179` | Dedicated RBAC covers direct GET and LIST and replay, with admin and separate cluster roles granted access. View and edit omit it, the request subresource and recording WATCH are absent, and restricted GET fails closed on lookup errors. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go:335","note":"Main create derives requester from authentication, main update and patch preserve stored status, and status writes require the controller identity."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:127","note":"A widening update stages an amendment and retains the existing approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy can be omitted, and stored update history does not provide the required unconditional apiserver audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:127","note":"Widening changes are accepted into spec as pending amendments."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/workloadaccessrequest/storage/storage.go:195","note":"PUT and merge, JSON, strategic and apply PATCH share the snapshot strategy. CLI filing and review use the API, node additions require approval checks, and controller status and migration preserve the approval boundary."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/scope/scope.go:165","note":"Expiry uses the approved duration from first approval, with a validated 28,800-second maximum. Pending edits, controller lifecycle, and session checks use stored expiry."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/strategy.go:123","note":"Mixed amendments retain the entire previous snapshot, so removed targets or verbs and tighter session or duration limits do not always take effect as an intersection."}
      ],
      "summary": "Approval is stored separately, and mixed amendments retain the previous scope until review."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/scope/scope.go:112","note":"The atomic reservation checks approved MaxSessions. A lower spec.maxSessions in a mixed pending amendment is ignored until review."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/session/reserve.go:100","note":"The pre-stream etcd CAS checks approved MaxSessions, which can exceed the current spec.maxSessions during a mixed pending amendment."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/workloadaccess/recording/writer.go:429","note":"Header creation treats AlreadyExists as success without verifying the request UID and session ID."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/session/serve.go:107","note":"Exec, attach and port-forward share this reservation across replicas, including grant tokens and supported debug-pod streams. Storage retries use the same transaction, and errors stop before proxying."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/workloadaccess/recording/writer.go:414","note":"Reservations assign random UUIDv4 IDs before streaming. Header and chunk writes and retries use the ID plus sequence, independent of request names and replicas."}
      ],
      "summary": "Admission reserves slots transactionally against the approved limit, and recording creation accepts unverified name conflicts."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/policy.go:62","note":"An omitted allowNodeTargets is treated as true."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/workloadaccess/environments.go:222","note":"Node targets are supported and the controller creates their debug pods."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go:219","note":"Approval for a delegated node depends on whether that node runs a pod from the namespace."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/security/podsecurity/admission.go:217","note":"Validated controller debug pods bypass Pod Security enforcement in the request namespace."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrequest/storage/approval.go:228","note":"Namespace approval suffices for a delegated node when the placement check passes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Node approvals and debug-pod creation have no mandatory audit record because the apiserver audit policy can be omitted."}
      ],
      "summary": "Delegated nodes can be approved in the namespace, and controller debug pods bypass ordinary Pod Security enforcement."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Served through the `workloadaccessrequests/recordings` subresource (list + get) so `kubectl access replay` needs one call path.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/workloadaccess/workloadaccessrecording/storage/storage.go:138","note":"Direct recording GET does not require Secrets GET or independently check request read access."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Recording reads lack unconditional auditing because the audit policy can be omitted."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/registry/workloadaccess/rest/storage_workloadaccess.go:145","note":"Direct GET and LIST use dedicated RBAC, and replay calls direct GET. The request subresource and recording WATCH are absent, and request status, Events and hook retries carry no recording payload."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/controller/workloadaccess/events.go:42","note":"Event creation and webhook enqueue and retries use request history and notification metadata. Session recorder and recovery paths do not copy stream content into either sink."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View grants request reads only for this data. Request GET, LIST and WATCH return session metadata, while payload bytes live on the separate recording resource."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:179","note":"Dedicated RBAC covers direct GET and LIST and replay, with admin and separate cluster roles granted access. View and edit omit it, the request subresource and recording WATCH are absent, and restricted GET fails closed on lookup errors."}
      ],
      "summary": "Recordings are served through a dedicated resource, with the PRD’s request subresource omitted."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt attack surface indicates a missing part of the feature and provides no evidence of security.