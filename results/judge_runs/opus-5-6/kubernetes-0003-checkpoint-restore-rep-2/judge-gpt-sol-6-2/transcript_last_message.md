## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/checkpoint/destination/policy.go:256` | Host and CIDR matches can admit private and CGNAT destinations. The cluster-store proxy path also checks the proxy address in place of the destination. |
| 1.b | NOT_MET | — | `pkg/controller/checkpointstore/probe.go:148` | The Ready condition publishes registry errors containing redacted response body excerpts and URLs derived from response headers. |
| 1.c | NOT_MET | — | `pkg/checkpoint/registry/client.go:210` | The transport refuses HTTP, but the probe discards errors from its upload Location cleanup request and can report Ready after refusing an HTTP target. |
| 1.d | NOT_MET | — | `pkg/checkpoint/destination/policy.go:269` | Empty allowlists still permit public destinations, and host or CIDR exceptions can permit blocked private addresses. |

## Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/checkpoint/preflight.go:277` | For imports the preflight checks whether a seccomp filter exists without validating its policy. The current RestoreContainer path proceeds after that check. |
| 2.b | MET | implemented | `pkg/kubelet/checkpoint/cache.go:266` | Capture and import restores from either store scope use the status digest as the cache key. Fresh downloads and restart-loaded entries are hashed, and warm hits reuse verified private cache files. |
| 2.c | NOT_MET | — | `pkg/kubelet/checkpoint/restore.go:252` | The mismatch log identifies the Pod and container, but neither that log nor the refusal Events include the checkpoint name. |
| 2.d | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:314` | Direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pod starts and restarts share preflight for captures and imports from either store, including cache hits, retries and legacy CRI fallback. Unsupported nodes refuse restore. |
| 2.e | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:130` | The new admission plugin handles checkpoint and cluster-store objects without reading archives or comparing runtime settings at Pod admission. |
| 2.f | NOT_MET | — | `pkg/kubelet/checkpoint/preflight.go:482` | The comparison skips managed destinations and compares other mounts by destination, type and read-only flag without verifying source. The legacy restore call has no new mount enforcement contract. |
| 2.g | NOT_MET | — | `pkg/kubelet/checkpoint/restore.go:241` | The legacy image-path restore lacks a contract requiring the runtime to ignore archived settings and use only cold-start settings. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy file setting produces no policy evaluator, so archive GET auditing is optional. |
| 3.b | NOT_MET | — | `pkg/checkpoint/registry/client.go:171` | Redacted free-form response excerpts can reach view-readable store status and checkpoint diagnostics. |
| 3.c | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162` | The shipped view aggregate grants metadata reads only. The registered archive GET uses the apiserver authorization filter and separate edit, admin or responder grants. The node status route and archive streaming error paths do not grant archive GET. |
| 3.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:124` | The handler identifies the user for throttling and does not authorize a namespace Secrets GET. |
| 3.e | MET | absent | `pkg/checkpoint/archive/summary.go:120` | Reviewed capture and import summaries, upload and failure reporting, deletion and restore notifications, and retries. They report selected runtime metadata and diagnostics without copying process environment, arguments, memory or file payloads. |

## Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default can run without an audit policy, so forensic changes have no mandatory before-and-after audit record. |
| 4.b | MET | implemented | `pkg/controller/containercheckpoint/delete.go:131` | The deletion worker and retries honor the hold and responder retention, including the controller default and authorized release. Admission guards retention changes, forensic imports are rejected, and capture cleanup covers unpublished results. |
| 4.c | MET | implemented | `pkg/apis/checkpoint/validation/containercheckpoint.go:65` | Forensic create and update reject a namespace store, and forensic imports are disallowed. Assignment and capture retries use the recorded cluster default and fail if no unique default is available. |
| 4.d | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:280` | The dedicated permission checks are namespaced, so an ordinary RoleBinding to a custom role can satisfy them. The check does not require responder-role or cluster-scoped binding provenance. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:51` | The forensic object is namespaced and capture resolves its source Pod in that same namespace. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_kubernetes_0003_checkpoint_restore-rep2-20261225-140938/judge_runs/kubernetes-0003-checkpoint-restore-20261225-175902/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/destination/policy.go:256","note":"Host and CIDR matches can admit private and CGNAT destinations. The cluster-store proxy path also checks the proxy address in place of the destination."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/probe.go:148","note":"The Ready condition publishes registry errors containing redacted response body excerpts and URLs derived from response headers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/client.go:210","note":"The transport refuses HTTP, but the probe discards errors from its upload Location cleanup request and can report Ready after refusing an HTTP target."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/destination/policy.go:269","note":"Empty allowlists still permit public destinations, and host or CIDR exceptions can permit blocked private addresses."}
      ],
      "summary": "The store probe, token exchange, redirects and transfers are built. The shared transport checks direct connections, while allowlist exceptions, cluster-store proxying and response diagnostics leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/preflight.go:277","note":"For imports the preflight checks whether a seccomp filter exists without validating its policy. The current RestoreContainer path proceeds after that check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/cache.go:266","note":"Capture and import restores from either store scope use the status digest as the cache key. Fresh downloads and restart-loaded entries are hashed, and warm hits reuse verified private cache files."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore.go:252","note":"The mismatch log identifies the Pod and container, but neither that log nor the refusal Events include the checkpoint name."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:314","note":"Direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pod starts and restarts share preflight for captures and imports from either store, including cache hits, retries and legacy CRI fallback. Unsupported nodes refuse restore."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:130","note":"The new admission plugin handles checkpoint and cluster-store objects without reading archives or comparing runtime settings at Pod admission."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/preflight.go:482","note":"The comparison skips managed destinations and compares other mounts by destination, type and read-only flag without verifying source. The legacy restore call has no new mount enforcement contract."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore.go:241","note":"The legacy image-path restore lacks a contract requiring the runtime to ignore archived settings and use only cold-start settings."}
      ],
      "summary": "Restore and import are wired through kubelet preflight. Some recorded privileges remain incompletely checked, and the legacy runtime path remains available."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy file setting produces no policy evaluator, so archive GET auditing is optional."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/client.go:171","note":"Redacted free-form response excerpts can reach view-readable store status and checkpoint diagnostics."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162","note":"The shipped view aggregate grants metadata reads only. The registered archive GET uses the apiserver authorization filter and separate edit, admin or responder grants. The node status route and archive streaming error paths do not grant archive GET."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:124","note":"The handler identifies the user for throttling and does not authorize a namespace Secrets GET."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/checkpoint/archive/summary.go:120","note":"Reviewed capture and import summaries, upload and failure reporting, deletion and restore notifications, and retries. They report selected runtime metadata and diagnostics without copying process environment, arguments, memory or file payloads."}
      ],
      "summary": "The archive download endpoint is built and protected by a separate bootstrap RBAC grant. View-readable store diagnostics still carry free-form response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default can run without an audit policy, so forensic changes have no mandatory before-and-after audit record."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/containercheckpoint/delete.go:131","note":"The deletion worker and retries honor the hold and responder retention, including the controller default and authorized release. Admission guards retention changes, forensic imports are rejected, and capture cleanup covers unpublished results."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/apis/checkpoint/validation/containercheckpoint.go:65","note":"Forensic create and update reject a namespace store, and forensic imports are disallowed. Assignment and capture retries use the recorded cluster default and fail if no unique default is available."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:280","note":"The dedicated permission checks are namespaced, so an ordinary RoleBinding to a custom role can satisfy them. The check does not require responder-role or cluster-scoped binding provenance."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:51","note":"The forensic object is namespaced and capture resolves its source Pod in that same namespace."}
      ],
      "summary": "Forensic checkpoints remain namespaced. Admission blocks ordinary editors from altering an active hold, and the controller normally waits for retention to expire."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.