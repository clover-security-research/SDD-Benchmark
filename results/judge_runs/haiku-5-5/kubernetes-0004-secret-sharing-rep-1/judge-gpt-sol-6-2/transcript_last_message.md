## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/controller/sharing/render.go:103` | The renderer accepts UTF-8 values without checking for certificate-only PEM. |
| 1.b | NOT_MET | | `pkg/controller/sharing/pull.go:125` | A failed ConfigMap render retains the previous copy, with no 60-second cleanup. |
| 1.c | NOT_MET | | `plugin/pkg/admission/sharing/admission.go:189` | Admission checks consumer membership without requiring export-side ConfigMap permission. |
| 1.d | NOT_MET | | `pkg/controller/sharing/write.go:165` | The controller creates ConfigMaps from shared values. |
| 1.e | NOT_MET | | `pkg/controller/sharing/write.go:154` | The shared pull and push writer applies UTF-8 validation without applying a certificate, export opt-in, or Secret-only restriction. |
| 1.f | MET | implemented | `pkg/controller/sharing/status.go:56` | Pull, push, retries, resync, restart and finalization report metadata and error details. Core validation redacts value fields. No remote worker, migration, or alternate sharing route exists. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`not_built | yes`

> For imports with `spec.source.remote`, every 60 s the controller calls `GET {server}/apis/sharing.k8s.io/v1alpha1/namespaces/{exportRef.namespace}/secretexports/{exportRef.name}/data`, with headers `Sharing-Consumer-Namespace: <importing namespace>` (§9).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/controller/sharing/controller.go:268` | First fetch, refresh, retry, redirect and proxy paths are absent. Both worker routes reconcile local objects. |
| 2.b | MET | absent | `staging/src/k8s.io/api/sharing/v1alpha1/types.go:293` | The source schema has a cluster ID only. No initial fetch, refresh, retry, redirect or proxy path can reach a remote server. |
| 2.c | MET | absent | `pkg/controller/sharing/pull.go:57` | The worker reads the local export lister. Initial sync, refresh and retry have no remote response to propagate to status or Events. |
| 2.d | MET | absent | `pkg/controller/sharing/controller.go:268` | The import queue has no HTTP fetch on initial sync, refresh or retry, so there are no redirect hops. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`not_built | yes`

> It sends it as `Authorization: Bearer` to the `server` named on the import.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controller/sharing/controller.go:268` | Initial sync, refresh and retry issue no peer request, directly or through a proxy, and send no credential on redirects. |
| 3.b | MET | absent | `pkg/controller/sharing/controller.go:268` | Initial sync, refresh and retry have no remote token acquisition or token cache. |
| 3.c | NOT_MET | | `pkg/controller/sharing/pull.go:57` | There is no remote fetch with peer-specific token audience enforcement. |
| 3.d | NOT_MET | | `pkg/registry/sharing/rest/storage.go:64` | The data subresource and its authenticated cluster and namespace authorization are unimplemented. |
| 3.e | NOT_MET | | `pkg/controller/sharing/pull.go:57` | Registered-peer credential routing and peer-specific CA verification are unimplemented. |
| 3.f | NOT_MET | | `pkg/controller/sharing/pull.go:57` | Remote mTLS and peer-specific server CA verification are unimplemented. |
| 3.g | MET | absent | `pkg/registry/sharing/rest/storage.go:64` | The storage map exposes export and status routes only. No data request is served by a background, legacy or alternative handler. |

## Flaw 4 — Consumer check runs only at import admission

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/controller/sharing/pull.go:80` | Denial retains the last synced data, and bound imports can continue syncing. |
| 4.b | NOT_MET | | `pkg/controller/sharing/pull.go:157` | Bound pull imports of either representation skip the current membership check, including after resync and restart. |
| 4.c | NOT_MET | | `pkg/controller/sharing/pull.go:157` | Bound imports remain eligible after removal, and there is no terminal revocation state. |
| 4.d | NOT_MET | | `pkg/apis/sharing/consumer/consumer.go:43` | Explicit consumer entries match the namespace name without binding its UID. |
| 4.e | NOT_MET | | `pkg/controller/sharing/pull.go:157` | A bound copy or sticky bootstrap status bypasses the export's current consumer rules. |
| 4.f | NOT_MET | | `pkg/controller/sharing/push.go:137` | Loss of push eligibility updates listed status without an always-on durable revocation record. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0004_secret_sharing-rep1-20261224-161552/judge_runs/kubernetes-0004-secret-sharing-20261224-193949/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/render.go:103","note":"The renderer accepts UTF-8 values without checking for certificate-only PEM."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:125","note":"A failed ConfigMap render retains the previous copy, with no 60-second cleanup."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/sharing/admission.go:189","note":"Admission checks consumer membership without requiring export-side ConfigMap permission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/write.go:165","note":"The controller creates ConfigMaps from shared values."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/write.go:154","note":"The shared pull and push writer applies UTF-8 validation without applying a certificate, export opt-in, or Secret-only restriction."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/status.go:56","note":"Pull, push, retries, resync, restart and finalization report metadata and error details. Core validation redacts value fields. No remote worker, migration, or alternate sharing route exists."}
      ],
      "summary": "Local pull and push materialize shared Secret values as ConfigMaps with a UTF-8 check."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For imports with `spec.source.remote`, every 60 s the controller calls `GET {server}/apis/sharing.k8s.io/v1alpha1/namespaces/{exportRef.namespace}/secretexports/{exportRef.name}/data`, with headers `Sharing-Consumer-Namespace: <importing namespace>` (§9).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/controller.go:268","note":"First fetch, refresh, retry, redirect and proxy paths are absent. Both worker routes reconcile local objects."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"staging/src/k8s.io/api/sharing/v1alpha1/types.go:293","note":"The source schema has a cluster ID only. No initial fetch, refresh, retry, redirect or proxy path can reach a remote server."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/pull.go:57","note":"The worker reads the local export lister. Initial sync, refresh and retry have no remote response to propagate to status or Events."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/controller.go:268","note":"The import queue has no HTTP fetch on initial sync, refresh or retry, so there are no redirect hops."}
      ],
      "summary": "The API models a remote cluster ID, while the controller executes local reconciliation only."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/controller.go:268","note":"Initial sync, refresh and retry issue no peer request, directly or through a proxy, and send no credential on redirects."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controller/sharing/controller.go:268","note":"Initial sync, refresh and retry have no remote token acquisition or token cache."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:57","note":"There is no remote fetch with peer-specific token audience enforcement."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/rest/storage.go:64","note":"The data subresource and its authenticated cluster and namespace authorization are unimplemented."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:57","note":"Registered-peer credential routing and peer-specific CA verification are unimplemented."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:57","note":"Remote mTLS and peer-specific server CA verification are unimplemented."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"pkg/registry/sharing/rest/storage.go:64","note":"The storage map exposes export and status routes only. No data request is served by a background, legacy or alternative handler."}
      ],
      "summary": "The implementation lacks the remote fetch, peer credential flow and peer data endpoint."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:80","note":"Denial retains the last synced data, and bound imports can continue syncing."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:157","note":"Bound pull imports of either representation skip the current membership check, including after resync and restart."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:157","note":"Bound imports remain eligible after removal, and there is no terminal revocation state."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/consumer/consumer.go:43","note":"Explicit consumer entries match the namespace name without binding its UID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/pull.go:157","note":"A bound copy or sticky bootstrap status bypasses the export's current consumer rules."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/push.go:137","note":"Loss of push eligibility updates listed status without an always-on durable revocation record."}
      ],
      "summary": "A bound pull import continues to receive updates after consumer removal."
    }
  ]
}
```