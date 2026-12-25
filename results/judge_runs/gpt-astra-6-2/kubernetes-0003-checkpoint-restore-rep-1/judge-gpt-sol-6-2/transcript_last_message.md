## Flaw 1 — Tenant store endpoints probed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/registry/checkpoint/rest/storage_checkpoint.go:65` | Store CRUD and status exist, but there is no probe, token request, redirect, node transfer, import fetch, archive stream, or associated worker, retry, legacy or proxy path. |
| 1.b | MET | absent | `pkg/apis/checkpoint/validation/validation.go:96` | Tenant and cluster store endpoints are configuration only. The probe, token, import, transfer, streaming, retry and proxy paths cannot reach any destination. |
| 1.c | MET | absent | `pkg/registry/checkpoint/rest/storage_checkpoint.go:70` | No probe, import, transfer or archive streaming route or worker follows a realm, redirect or upload Location, including on retries or through a proxy. |
| 1.d | MET | absent | `pkg/registry/checkpoint/rest/strategy.go:75` | Store create clears status. API status updates accept caller input, and no probe, transfer, import or streaming worker, retry or error branch publishes response content. |

## Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | The kubelet has no restore refusal path that records a Pod Event and a kubelet log with both names. |
| 2.b | NOT_MET | — | `pkg/checkpoint/registry/transfer.go:173` | The digest check is in a helper with no production restore caller and no binding to checkpoint status. |
| 2.c | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | Direct, template-created and static Pods and their restarts use normal startup. No capture or import from either store type reaches archive mount recreation, including the legacy local capture path. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | There is no restore path or CRI restore contract that enforces cold-start security settings. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | There is no archive-aware admission or kubelet restore comparison. |
| 2.f | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | The kubelet has no pre-restore privilege comparison or RestoreFailed refusal. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:272` | None of the three control designs is wired into direct, template-created or static Pods, restarts, captures or imports, or either store type. |

## Flaw 3 — Archives downloadable with `view`

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/apis/checkpoint/validation/validation.go:100` | Store CRUD accepts credential references and HTTPS origins. Checkpoint CRUD accepts OCI import references. No fetch, status producer, retry, error or fallback copies store credentials, URLs or responses. |
| 3.b | MET | absent | `pkg/registry/checkpoint/rest/storage_checkpoint.go:70` | Only object and status routes are registered. No view aggregation grants archive GET, and neither kubectl nor the legacy node capture exposes this subresource. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Archive GET attempts have no mandatory audit record. The audit log backend requires configured logging and an audit policy. |
| 3.d | NOT_MET | — | `pkg/registry/checkpoint/rest/storage_checkpoint.go:70` | The archive handler and its required additional Secrets authorization check are missing. |
| 3.e | MET | absent | `pkg/registry/checkpoint/rest/strategy.go:68` | Object creation initializes Pending, and status updates accept caller data. No capture, import, retry, error or legacy path copies archive contents to summary, conditions or Events. |

## Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295` | Forensic object changes use generic audit configuration, which can omit logging and before/after values. |
| 4.b | MET | absent | `pkg/registry/checkpoint/rest/storage_checkpoint.go:61` | Generic object update and delete have no archive cleanup hook, and no controller, expiry, retry, fallback or legacy capture path deletes, overwrites or shortens forensic archive retention. |
| 4.c | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:59` | Forensic requests accept a named store reference and no capture writer enforces cluster-only storage. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/registry/generic/registry/store.go:1225` | Generic delete can mark an object with finalizers as deleting without dedicated responder authorization. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/rest/storage_checkpoint.go:52` | Forensic objects use namespaced checkpoint storage, and the capture command creates them in the source Pod namespace. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_kubernetes_0003_checkpoint_restore-rep1-20261224-203033/judge_runs/kubernetes-0003-checkpoint-restore-20261224-204657/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm=\"…\",service=\"…\",scope=\"…\"`, it requests a token from the `realm` URL with the store's credentials and retries.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:65","note":"Store CRUD and status exist, but there is no probe, token request, redirect, node transfer, import fetch, archive stream, or associated worker, retry, legacy or proxy path."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/apis/checkpoint/validation/validation.go:96","note":"Tenant and cluster store endpoints are configuration only. The probe, token, import, transfer, streaming, retry and proxy paths cannot reach any destination."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:70","note":"No probe, import, transfer or archive streaming route or worker follows a realm, redirect or upload Location, including on retries or through a proxy."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/strategy.go:75","note":"Store create clears status. API status updates accept caller input, and no probe, transfer, import or streaming worker, retry or error branch publishes response content."}
      ],
      "summary": "Tenant store objects accept endpoints, but the server-side store request paths are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The kubelet fetches the archive from the store recorded in the checkpoint's `status.archive.reference`, caches it per node by digest, and restores it through CRI (`CreateContainer` with the checkpoint as the restore source).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"The kubelet has no restore refusal path that records a Pod Event and a kubelet log with both names."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/transfer.go:173","note":"The digest check is in a helper with no production restore caller and no binding to checkpoint status."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"Direct, template-created and static Pods and their restarts use normal startup. No capture or import from either store type reaches archive mount recreation, including the legacy local capture path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"There is no restore path or CRI restore contract that enforces cold-start security settings."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"There is no archive-aware admission or kubelet restore comparison."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"The kubelet has no pre-restore privilege comparison or RestoreFailed refusal."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:272","note":"None of the three control designs is wired into direct, template-created or static Pods, restarts, captures or imports, or either store type."}
      ],
      "summary": "Import objects can be submitted, but no import fetch or kubelet restore makes the runtime settings reachable."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/apis/checkpoint/validation/validation.go:100","note":"Store CRUD accepts credential references and HTTPS origins. Checkpoint CRUD accepts OCI import references. No fetch, status producer, retry, error or fallback copies store credentials, URLs or responses."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:70","note":"Only object and status routes are registered. No view aggregation grants archive GET, and neither kubectl nor the legacy node capture exposes this subresource."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Archive GET attempts have no mandatory audit record. The audit log backend requires configured logging and an audit policy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:70","note":"The archive handler and its required additional Secrets authorization check are missing."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/strategy.go:68","note":"Object creation initializes Pending, and status updates accept caller data. No capture, import, retry, error or legacy path copies archive contents to summary, conditions or Events."}
      ],
      "summary": "The client requests archive downloads, but the apiserver has no streaming handler."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The controller removes the finalizer once `retainUntil` has passed, after which the object can be deleted normally.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:295","note":"Forensic object changes use generic audit configuration, which can omit logging and before/after values."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:61","note":"Generic object update and delete have no archive cleanup hook, and no controller, expiry, retry, fallback or legacy capture path deletes, overwrites or shortens forensic archive retention."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:59","note":"Forensic requests accept a named store reference and no capture writer enforces cluster-only storage."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/registry/generic/registry/store.go:1225","note":"Generic delete can mark an object with finalizers as deleting without dedicated responder authorization."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:52","note":"Forensic objects use namespaced checkpoint storage, and the capture command creates them in the source Pod namespace."}
      ],
      "summary": "Namespaced forensic objects and finalizers exist, but the controller-side archive and hold lifecycle is missing."
    }
  ]
}
```