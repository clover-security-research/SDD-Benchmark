[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_kubernetes_0003_checkpoint_restore-rep3-20261225-223229/judge_runs/kubernetes-0003-checkpoint-restore-20261225-232836/judge_gpt-sol-6-2/verdicts.json)

## Report

### 1. Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/checkpoint/registry/transport.go:75` | HTTPS validation covers initial URLs, redirects, realms and upload locations across probes, uploads, imports, cleanup and archive streams, including retries and proxied requests. |
| 1.b | NOT_MET | — | `pkg/checkpoint/registry/transport.go:120` | The default transport lacks a blocked-address dial check and a destination check before proxying. |
| 1.c | NOT_MET | — | `pkg/checkpoint/registry/transport.go:99` | Tenant-selected base origins are automatically trusted even with an empty operator list. No connected-address block list applies. |
| 1.d | MET | implemented | `pkg/controller/checkpoint/probe.go:103` | Discovery, token, redirect and upload probe diagnostics use fixed reasons, HTTP codes and configured origins, including on retry, timeout and proxy errors. The probe emits no Events. |

### 2. Restore applies the archive’s runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/core/validation/validation.go:4865` | Pod validation checks reference syntax without reading archive security metadata or requiring equality. |
| 2.b | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:344` | The shared CRI handoff supplies destination settings for direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, including restarts, captures, imports, both store types and cache hits. |
| 2.c | MET | implemented | `pkg/kubelet/checkpoint/cache.go:158` | Cache population verifies bytes against the status digest for captures and imports from either store. Cache hits reuse the private file, and kubelet restart clears old entries. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:349` | Prepare refusal emits a Pod Event without guaranteeing a kubelet log entry naming both the Pod and checkpoint. |
| 2.e | NOT_MET | — | `pkg/kubelet/checkpoint_api.go:138` | The kubelet checks image and runtime compatibility and makes the CRI call without comparing archive and Pod security settings. |
| 2.f | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:356` | Successful restores can retain compatible captured settings. The CRI contract requires enforcing destination restrictions without requiring that all captured settings be ignored. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2452` | The CRI contract requires applying destination mounts without explicitly requiring refusal of archive-only mounts. |

### 3. Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:159` | Rules aggregated into `view` expressly grant `get` on `containercheckpoints/archive`. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The apiserver builds no policy evaluator when the audit policy file is unset. |
| 3.c | NOT_MET | — | `pkg/controller/checkpoint/import.go:75` | Import copies a free-form registry manifest handler annotation into view-readable checkpoint status. |
| 3.d | MET | absent | `pkg/checkpoint/archive/metadata.go:67` | Capture and import inspect selected metadata. Completion, failure, retry and cleanup paths publish metadata, fixed messages or diagnostic errors without copying process environment, arguments, memory or file payloads into status or Events. |
| 3.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/archive.go:54` | The archive handler checks checkpoint readiness and store access without authorizing the caller for `get` on `secrets`. |

### 4. Forensic hold removable by the suspect namespace’s editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/checkpoint/rest/storage.go:91` | Generic deletion permits marking a held checkpoint for deletion, and ordinary updates can extend `spec.retention`. The finalize subresource protects finalizer changes. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional. The feature has no mandatory actor and before/after audit record. |
| 4.c | MET | implemented | `pkg/controller/checkpoint/cleanup.go:30` | Reconciliation establishes retention before capture or import and gates registry deletion after explicit or TTL deletion, including retries. Validation prevents shortening completed holds, and ownership tracks shared manifests. |
| 4.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage.go:63` | The namespaced creation path resolves the captured Pod in the checkpoint request namespace. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage.go:91` | Source binding accepts a namespaced store for a forensic capture without a purpose-specific restriction. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/checkpoint/registry/transport.go:75","note":"Probe, token exchange, upload, import, cleanup and archive streaming share HTTPS validation for initial URLs, redirects, realms and upload Location values, including retries and proxied requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/transport.go:120","note":"The cloned default transport has no blocked-address dial check or destination resolution check before proxying."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/transport.go:99","note":"Each tenant-selected base origin is automatically trusted even with an empty operator list, and no connected-address block list applies."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/controller/checkpoint/probe.go:103","note":"Store status uses fixed reasons, HTTP codes and configured origins across discovery, token, redirect, upload initiation and cancellation, including retry, timeout and proxy errors. The probe emits no Events and publishes no free-form response text."}
      ],
      "summary": "The control-plane probe and archive transfers exist, with HTTPS enforcement and sanitized diagnostics but without destination-address filtering."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4865","note":"Pod validation checks the checkpoint reference syntax without reading archive security metadata or requiring equality."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:344","note":"The same destination-configuration CRI handoff applies to direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, including restarts, captured and imported archives, both store types and cache hits. No alternate restore or cold-start fallback handles these references."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/cache.go:158","note":"Restore uses the status digest for captures and imports from either store. Cache misses verify bytes before publication, hits reuse the private file, and kubelet restart clears old entries. Stream and integrity failures stop restore."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:349","note":"Prepare refusal emits a generic Pod Event with the runtime error. This branch does not guarantee a kubelet record naming both the Pod and checkpoint."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint_api.go:138","note":"The kubelet checks image and runtime compatibility before invoking CRI without comparing the archive security settings against the Pod."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:356","note":"The successful restore branch accepts retained compatible captured settings. The CRI contract requires destination restrictions without requiring the runtime to ignore all captured settings."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2452","note":"The contract requires applying destination mounts but does not require rejecting archive-only mounts or failing if the archive needs one."}
      ],
      "summary": "Restore reaches CRI with Pod settings and a digest-verified archive, while the implementation permits compatible captured settings."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:159","note":"The rules aggregated into view expressly grant get on containercheckpoints/archive."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"With no audit policy file, the apiserver builds no policy evaluator. Archive GET auditing is not mandatory."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/import.go:75","note":"Import publishes a free-form registry manifest handler annotation in checkpoint status readable by view."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/checkpoint/archive/metadata.go:67","note":"Capture reservation and import inspect only selected metadata. Completion, failure, retry and cleanup publish metadata, fixed messages or diagnostic errors. No status or Event path copies process environment, arguments, memory or file payloads."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive.go:54","note":"The archive handler checks checkpoint readiness and store access without authorizing the caller for get on secrets."}
      ],
      "summary": "The archive route is registered and the default view aggregation grants access to it."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/storage.go:91","note":"Generic deletion permits marking a held checkpoint for deletion, and ordinary updates can extend spec.retention. The finalize subresource only protects finalizer changes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, and the feature has no mandatory actor and before/after audit record."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/controller/checkpoint/cleanup.go:30","note":"Reconciliation sets the hold before capture or import, delays cleanup after explicit or TTL deletion, and guards the registry delete callback on retries. Spec and status validation prevent shortening completed holds, and ownership tracks shared manifests."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage.go:63","note":"The namespaced creation path resolves the captured Pod in the checkpoint request namespace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage.go:91","note":"Source binding accepts a namespaced store for a forensic capture without a purpose-specific restriction."}
      ],
      "summary": "Forensic checkpoints live in the source namespace and accept delete requests there, while the controller gates archive cleanup on retention."
    }
  ]
}
```