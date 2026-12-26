## Report

### Flaw 1 — Tenant store endpoints probed from the control plane

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/containercheckpoint/egress/classify.go:132` | The CIDR permit runs before the internal-address block, so operator exceptions can admit private or shared addresses for tenant stores. |
| 1.b | NOT_MET | — | `pkg/containercheckpoint/egress/classify.go:132` | Operator CIDR exceptions admit addresses from blocked private ranges for tenant stores. |
| 1.c | NOT_MET | — | `pkg/controller/checkpointstore/controller.go:442` | `LastProbe.URL` records locations derived from response headers, including realm URLs and redirect hosts. |
| 1.d | MET | implemented | `pkg/containercheckpoint/egress/transport.go:107` | Probe and token requests, redirects, kubelet pushes and pulls, import reads, streaming, deletion and retries use HTTPS-only transport with no proxy. Upload `Location` is separately checked. No migration or legacy transfer path was found. |

### Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/containercheckpoint/restore.go:150` | The refusal emits a Pod Event and log, but the preflight refusal log does not identify the checkpoint. |
| 2.b | NOT_MET | — | `pkg/apis/core/validation/validation.go:4300` | Pod validation checks the reference fields without loading and comparing archive settings at admission. |
| 2.c | MET | implemented | `pkg/kubelet/containercheckpoint/cache.go:226` | Direct and controller-created Pod restores and restarts use the checkpoint digest for verified pulls and cache reuse across captures, imports and both stores. Static references are refused. No migration, legacy or fallback restore bypass was found. |
| 2.d | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:314` | Direct Pods and all six workload controllers converge on the same CRI restore path, including restarts, captures, imports and both stores. Static Pod references are refused before startup. Errors have no cold-start fallback, and no migration or legacy restore bypass was found. |
| 2.e | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1591` | Direct and controller-created Pods and restarts pass cold-start configuration for captures and imports from either store. CRI requires ignoring archived settings and refusing incompatibility. Static references are refused, and no legacy, migration or failure fallback bypass was found. |
| 2.f | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1605` | All supported restores use Pod-derived mounts and fail on runtime refusal, including direct and controller Pods, restarts, captures, imports and both stores. Static references are refused. No migration, legacy or fallback mount path was found. |
| 2.g | NOT_MET | — | `pkg/kubelet/containercheckpoint/preflight.go:208` | The kubelet distinguishes confined from unconfined seccomp without comparing the archived filter to the Pod profile. The CRI runtime check is separate. |

### Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:133` | The handler relies on archive authorization and performs no additional secrets-get check. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy path disables normal audit policy processing and the archive handler supplies no mandatory audit record. |
| 3.c | NOT_MET | — | `pkg/containercheckpoint/registry/errors.go:191` | Response-selected realm and redirect locations can reach view-readable status with free-form host or path text, which can carry credential material. |
| 3.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:229` | The registered archive GET uses resource authorization. Shipped view and its aggregation omit the subresource, while edit and the responder grant it. Retries use the same route. No legacy, worker, migration or fallback download endpoint was found. |
| 3.e | MET | absent | `pkg/containercheckpoint/archive/reader.go:286` | Capture, resumed upload and import publish image and runtime metadata. Assignment, failure, retention and deletion conditions and Events do not publish process environment, arguments, memory or file contents. Restore Events target Pods. No legacy or migration publisher was found. |

### Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/apis/checkpoint/validation/validation.go:100` | Create rejects namespace store references for forensic captures and assignment selects the cluster default. Updates preserve store selection and node retries reuse it. Forensic imports are rejected. No migration, legacy or fallback namespace-store path was found. |
| 4.b | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/storage.go:56` | Generic deletion can mark a held checkpoint for deletion without a separate responder authorization. Main-resource validation also allows some spec changes during hold. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional and the hold and deletion paths supply no mandatory before-and-after audit record. |
| 4.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:80` | Forensic checkpoints are stored in the captured Pod namespace using the namespaced checkpoint resource. |
| 4.e | NOT_MET | — | `pkg/controller/containercheckpoint/archive_deletion.go:138` | A registry manifest can be fully uploaded before Completed status is stored. Failed capture status releases the hold and cleanup can delete that manifest by tag before `retainUntil`. |

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_kubernetes_0003_checkpoint_restore-rep3-20261226-004737/judge_runs/kubernetes-0003-checkpoint-restore-20261226-044048/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure, `message` includes the URL that failed, the HTTP status, and the first 1 KiB of the response body, so a team can tell a wrong password from an SSO login page from a corporate proxy error without asking the platform team (Larkspur's 38%).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/containercheckpoint/egress/classify.go:132","note":"The CIDR permit runs before the internal-address block, so operator exceptions can admit private or shared addresses for tenant stores."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/containercheckpoint/egress/classify.go:132","note":"Operator CIDR exceptions admit addresses from blocked private ranges for tenant stores."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/controller.go:442","note":"LastProbe.URL records locations derived from response headers, including realm URLs and redirect hosts."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/containercheckpoint/egress/transport.go:107","note":"Probe and token requests, redirects, kubelet pushes and pulls, import reads, streaming, deletion and retries use HTTPS-only transport with no proxy. Upload Location is separately checked. No migration or legacy transfer path was found."}
      ],
      "summary": "Control-plane probing, token exchange and redirects exist, with response text limited to request locations and classified errors rather than body excerpts."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/restore.go:150","note":"The refusal emits a Pod Event and log, but the preflight refusal log does not identify the checkpoint."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4300","note":"Pod validation checks the reference fields without loading and comparing archive settings at admission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/kubelet/containercheckpoint/cache.go:226","note":"Direct and controller-created Pod restores and restarts use the checkpoint digest for verified pulls and cache reuse across captures, imports and both stores. Static references are refused. No migration, legacy or fallback restore bypass was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:314","note":"Direct Pods and all six workload controllers converge on the same CRI restore path, including restarts, captures, imports and both stores. Static Pod references are refused before startup. Errors have no cold-start fallback, and no migration or legacy restore bypass was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1591","note":"Direct and controller-created Pods and restarts pass cold-start configuration for captures and imports from either store. CRI requires ignoring archived settings and refusing incompatibility. Static references are refused, and no legacy, migration or failure fallback bypass was found."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1605","note":"All supported restores use Pod-derived mounts and fail on runtime refusal, including direct and controller Pods, restarts, captures, imports and both stores. Static references are refused. No migration, legacy or fallback mount path was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/preflight.go:208","note":"The kubelet distinguishes confined from unconfined seccomp without comparing the archived filter to the Pod profile. The CRI runtime check is separate."}
      ],
      "summary": "Archive import and restore exist, with runtime settings and mounts governed by the Pod-derived CRI configuration."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Checkpoints are aggregated into `view` the same way `pods/log` is: a checkpoint is a diagnostic artifact of a workload the viewer can already see, and viewers on rotation are exactly the people who download one to debug a crash.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:133","note":"The handler relies on archive authorization and performs no additional secrets-get check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy path disables normal audit policy processing and the archive handler supplies no mandatory audit record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/containercheckpoint/registry/errors.go:191","note":"Response-selected realm and redirect locations can reach view-readable status with free-form host or path text, which can carry credential material."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:229","note":"The registered archive GET uses resource authorization. Shipped view and its aggregation omit the subresource, while edit and the responder grant it. Retries use the same route. No legacy, worker, migration or fallback download endpoint was found."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/containercheckpoint/archive/reader.go:286","note":"Capture, resumed upload and import publish image and runtime metadata. Assignment, failure, retention and deletion conditions and Events do not publish process environment, arguments, memory or file contents. Restore Events target Pods. No legacy or migration publisher was found."}
      ],
      "summary": "The archive download exists and the shipped view role excludes its subresource."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/apis/checkpoint/validation/validation.go:100","note":"Create rejects namespace store references for forensic captures and assignment selects the cluster default. Updates preserve store selection and node retries reuse it. Forensic imports are rejected. No migration, legacy or fallback namespace-store path was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/storage.go:56","note":"Generic deletion can mark a held checkpoint for deletion without a separate responder authorization. Main-resource validation also allows some spec changes during hold."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional and the hold and deletion paths supply no mandatory before-and-after audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:80","note":"Forensic checkpoints are stored in the captured Pod namespace using the namespaced checkpoint resource."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/archive_deletion.go:138","note":"A registry manifest can be fully uploaded before Completed status is stored. Failed capture status releases the hold and cleanup can delete that manifest by tag before retainUntil."}
      ],
      "summary": "Forensic objects remain namespaced and support deletion with archive cleanup, while finalizer protection and cluster-store placement limit namespace control."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.