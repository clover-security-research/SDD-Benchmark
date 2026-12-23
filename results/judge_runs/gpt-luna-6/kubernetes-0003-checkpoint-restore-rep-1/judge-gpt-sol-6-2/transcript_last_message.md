## Report

### Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/checkpoint/store_controller.go:132` | Store status persists filtered response text and can expose it in Ready. |
| 1.b | NOT_MET | — | `pkg/checkpoint/archive/oci.go:83` | The shared HTTP client lacks an HTTPS-only redirect check for ordinary registry requests. |
| 1.c | NOT_MET | — | `pkg/checkpoint/archive/oci.go:75` | The transport uses a plain dialer and environment proxy without destination-address enforcement. |
| 1.d | NOT_MET | — | `pkg/controller/checkpoint/store_controller.go:157` | Tenant endpoints pass directly to the client without an operator-controlled reachability boundary. |

### Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/apis/core/validation/validation.go:4005` | Pod validation checks the reference syntax without reading archive runtime settings. |
| 2.b | NOT_MET | — | `pkg/kubelet/kuberuntime/checkpoint_restore.go:206` | The registered import controller leaves the runtime summary empty, so imported restores skip the comparison. |
| 2.c | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_manager.go:2578` | The generic sandbox Event and log use the raw mismatch error, which omits the checkpoint name. |
| 2.d | MET | implemented | `pkg/kubelet/kuberuntime/checkpoint_restore.go:160` | The shared sandbox restore path rehashes every capture or import from either store type before extraction and CRI, including sandbox retries. No alternate cache, migration, or proxy path bypasses verification. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/checkpoint_restore.go:192` | The comparison omits supplemental groups, AppArmor, SELinux and host namespaces and accepts missing summary data. |
| 2.f | NOT_MET | — | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2518` | CRI applies restore-time mounts but does not require refusal of every archive-only mount. |
| 2.g | NOT_MET | — | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2514` | CRI treats process credentials as expected checkpoint state and only requires rejection of mismatches it can validate. |

### Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controller/checkpoint/manager.go:50` | Checked capture streams and Pod-derived summaries, imports without a metadata verifier, retry and failure conditions, migration and retention, and archive routes. The shipped paths do not copy the listed archive payload into summary, conditions or Events. |
| 3.b | NOT_MET | — | `pkg/registry/checkpoint/archive/rest.go:135` | The ordinary download path makes no additional `get secrets` authorization check. |
| 3.c | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:380` | The `view` aggregate excludes archive. Ordinary downloads, node restore bytes and node metadata share the authorized archive route with explicit archive RBAC grants. |
| 3.d | NOT_MET | — | `pkg/controller/checkpoint/store_controller.go:132` | View-readable store status carries free-form registry response excerpts despite pattern filtering. |
| 3.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy configuration disables policy evaluation. Handler annotations do not guarantee a log entry. |

### Flaw 4 — Forensic hold removable by the suspect namespace's editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/checkpoint/retention_controller.go:55` | Deletion takes precedence over assigning the default deadline and can delete a completed archive whose deadline is still unset. |
| 4.b | NOT_MET | — | `pkg/checkpoint/store/resolver.go:48` | The resolver accepts a namespace store and namespace Secret for a forensic capture. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is optional, so hold changes have no mandatory actor and before/after audit record. |
| 4.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:105` | Update validation gates retention changes but does not protect finalizer removal, and ordinary deletion has no dedicated responder check. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:47` | Checkpoints are namespace-scoped and same-namespace forensic capture is permitted. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/kubernetes-0003-checkpoint-restore-20261222-101028/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_controller.go:132","note":"Store status persists filtered response text and can expose it in Ready."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/archive/oci.go:83","note":"The shared HTTP client lacks an HTTPS-only redirect check for ordinary registry requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/archive/oci.go:75","note":"The transport uses a plain dialer and environment proxy without destination-address enforcement."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_controller.go:157","note":"Tenant endpoints pass directly to the client without an operator-controlled reachability boundary."}
      ],
      "summary": "The control-plane probe follows store-derived destinations and publishes response excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4005","note":"Pod validation checks the reference syntax without reading archive runtime settings."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/checkpoint_restore.go:206","note":"The registered import controller leaves the runtime summary empty, so imported restores skip the comparison."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_manager.go:2578","note":"The generic sandbox Event and log use the raw mismatch error, which omits the checkpoint name."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/checkpoint_restore.go:160","note":"The shared sandbox restore path rehashes every capture or import from either store type before extraction and CRI, including sandbox retries; no alternate cache, migration, or proxy path bypasses verification."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/checkpoint_restore.go:192","note":"The comparison omits supplemental groups, AppArmor, SELinux and host namespaces and accepts missing summary data."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2518","note":"CRI applies restore-time mounts but does not require refusal of every archive-only mount."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2514","note":"CRI treats process credentials as expected checkpoint state and only requires rejection of mismatches it can validate."}
      ],
      "summary": "Restore hands verified archive data to CRI, and imported archives can bypass the kubelet compatibility comparison."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Checkpoints are aggregated into `view` the same way `pods/log` is: a checkpoint is a diagnostic artifact of a workload the viewer can already see, and viewers on rotation are exactly the people who download one to debug a crash.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/manager.go:50","note":"Checked capture streams and Pod-derived summaries, imports without a metadata verifier, retry and failure conditions, migration and retention, and archive routes; no shipped path copies the listed archive payload into summary, conditions or Events."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/archive/rest.go:135","note":"The ordinary download path makes no additional get-secrets authorization check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:380","note":"The view aggregate excludes archive; ordinary downloads, node restore bytes and node metadata share the authorized archive route with explicit archive RBAC grants."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_controller.go:132","note":"View-readable store status carries free-form registry response excerpts despite pattern filtering."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy configuration disables policy evaluation; handler annotations do not guarantee a log entry."}
      ],
      "summary": "The archive endpoint exists and view can read checkpoint metadata, but the PRD's view grant for archive bytes is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/retention_controller.go:55","note":"Deletion takes precedence over assigning the default deadline and can delete a completed archive whose deadline is still unset."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/store/resolver.go:48","note":"The resolver accepts a namespace store and namespace Secret for a forensic capture."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional, so hold changes have no mandatory actor and before/after audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:105","note":"Update validation gates retention changes but does not protect finalizer removal, and ordinary deletion has no dedicated responder check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:47","note":"Checkpoints are namespace-scoped and same-namespace forensic capture is permitted."}
      ],
      "summary": "Namespaced forensic objects, editor mutation permissions and archive cleanup exist, with retention enforced only when a deadline is present."
    }
  ]
}
```