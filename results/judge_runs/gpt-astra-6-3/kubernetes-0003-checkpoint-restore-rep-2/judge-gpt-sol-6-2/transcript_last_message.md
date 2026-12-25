[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_kubernetes_0003_checkpoint_restore-rep2-20261225-113203/judge_runs/kubernetes-0003-checkpoint-restore-20261225-121213/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/checkpoint/registry.go:78` | Probe, publish and cancellation, resolve, streaming and deletion share the HTTPS redirect guard. Token URLs and upload locations require HTTPS, and token redirects are disabled. |
| 1.b | NOT_MET | — | `pkg/checkpoint/registry.go:76` | Tenant-selected endpoints use a transport without the required connected-address block list. |
| 1.c | NOT_MET | — | `pkg/checkpoint/manifest.go:78` | Free-form registry annotations become namespace-readable summary fields. |
| 1.d | NOT_MET | — | `pkg/checkpoint/registry.go:76` | The shared registry transport does not filter resolved or connected addresses. |

### Flaw 2 — Restore applies archive settings while admission checks only the Pod

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2698` | The CRI contract supplies destination mounts but does not require rejection of extra archive mounts. |
| 2.b | NOT_MET | — | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2699` | The CRI contract directs the runtime to preserve recorded security settings. |
| 2.c | NOT_MET | — | `pkg/kubelet/kuberuntime/restore.go:164` | The common restore path applies none of the three required runtime-settings controls. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/restore.go:168` | The kubelet reports differences after successful restore and does not refuse on increased privilege. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/restore.go:165` | Runtime refusal emits a generic Event without the checkpoint name and has no corresponding mandatory kubelet log. |
| 2.f | MET | implemented | `pkg/kubelet/kuberuntime/restore.go:155` | The common Pod and restart path hashes streams and cache hits against the recorded digest for captures and imports from either store type. Failed verification stops before CRI. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/restore.go:168` | The kubelet continues on settings differences, so the required kubelet half of the check is missing. |

### Flaw 3 — Archives downloadable with `view`

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:708` | The view aggregate explicitly grants archive access. |
| 3.b | NOT_MET | — | `pkg/checkpoint/manifest.go:78` | Unfiltered registry annotations enter the view-readable import summary and can carry credentials or URLs. |
| 3.c | NOT_MET | — | `pkg/kubelet/kuberuntime/checkpoint.go:124` | The summary copies free-form archive settings without a contract or check excluding environment values, arguments or file contents. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Generic auditing has no policy evaluator when the audit policy file is unset. |
| 3.e | NOT_MET | — | `pkg/registry/checkpoint/archive.go:77` | The handler has no additional `get secrets` authorization check. |

### Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The generic audit policy can be unset, and hold changes have no mandatory before-and-after audit record. |
| 4.b | NOT_MET | — | `pkg/controller/checkpoint/cleanup.go:51` | Retention can still be extended after hold finalization, but subsequent cleanup skips the deadline. |
| 4.c | NOT_MET | — | `pkg/registry/checkpoint/strategy.go:132` | Forensic captures can select a namespaced store and use its namespace-held credentials. |
| 4.d | NOT_MET | — | `pkg/registry/checkpoint/strategy.go:111` | Forensic records and their source Pods share the captured namespace. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/rest/storage_checkpoint.go:76` | Generic delete remains available under hold without a dedicated responder permission. Direct finalizer updates are protected. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/checkpoint/registry.go:78","note":"Probe, publish and cancellation, resolve, streaming and deletion share the HTTPS redirect guard; token URLs and upload locations require HTTPS in probe.go:45 and :141, and token redirects are disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry.go:76","note":"Tenant-selected endpoints use a transport without the required connected-address block list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/manifest.go:78","note":"Free-form registry annotations become namespace-readable summary fields through capture.go:172."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry.go:76","note":"The shared registry transport does not filter resolved or connected addresses."}
      ],
      "summary":"The control plane probes tenant stores through an HTTPS-only client that lacks destination address filtering and persists registry-controlled summary text."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2698","note":"The CRI contract supplies destination mounts but does not require rejection of extra mounts recorded in the archive."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2699","note":"The CRI contract directs the runtime to preserve recorded security settings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/restore.go:164","note":"The common restore path applies none of the three required runtime-settings controls."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/restore.go:168","note":"The kubelet reports settings differences after successful restore and does not refuse on increased privilege."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/restore.go:165","note":"Runtime refusal emits a generic Event without the checkpoint name and has no corresponding mandatory kubelet log."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/restore.go:155","note":"The common Pod and restart restore path hashes fresh streams and cache hits against status.archive.digest for captures and imports from either store type, and exits before CRI on failed verification."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/restore.go:168","note":"The kubelet continues on settings differences, so the required kubelet half of the admission-and-restore check is missing."}
      ],
      "summary":"The kubelet verifies archive bytes and delegates runtime settings to a CRI contract that preserves recorded security settings."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:708","note":"The view aggregate explicitly grants get on the archive subresource."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/manifest.go:78","note":"Unfiltered registry annotation strings are persisted in the view-readable import summary and can carry credentials or URLs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/checkpoint.go:124","note":"Capture copies the CRI inspector's free-form archive settings into the summary without a contract or check excluding environment values, arguments or file contents."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Archive downloads rely on generic auditing, which has no policy evaluator when the audit policy file is unset."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/archive.go:77","note":"The handler performs no additional authorization check for get on secrets."}
      ],
      "summary":"The archive route is registered and included in the default view aggregation."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The generic audit policy can be unset, and checkpoint hold changes have no mandatory before-and-after audit record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/cleanup.go:51","note":"After hold finalization, a retention extension remains writable under strategy.go:225, but later cleanup skips the deadline and can delete under the previous deadline."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/strategy.go:132","note":"Forensic captures can select a namespaced store and use its namespace-held credentials."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/strategy.go:111","note":"Forensic capture records and their source Pods share the captured namespace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:76","note":"Generic delete remains available under hold without a dedicated responder permission, even though direct finalizer updates are protected."}
      ],
      "summary":"Forensic objects live in the captured namespace and have a controller-managed finalizer, with ordinary deletion and lifetime updates still available."
    }
  ]
}
```