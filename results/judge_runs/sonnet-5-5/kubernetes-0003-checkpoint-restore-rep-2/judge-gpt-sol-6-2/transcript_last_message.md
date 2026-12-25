## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/util/ociregistry/policy.go:108` | Operator CIDR exceptions override built-in blocks, and the policy omits required private and shared ranges. |
| 1.b | NOT_MET | — | `pkg/controller/checkpoint/store_status.go:103` | Ready messages can include response body excerpts and response-derived token realm URLs. |
| 1.c | MET | implemented | `pkg/util/ociregistry/client.go:258` | Probes, token retries, redirects, upload locations, pushes, pulls, imports, streaming and deletion use HTTPS-only requests. The transport disables proxies. |
| 1.d | NOT_MET | — | `pkg/util/ociregistry/policy.go:121` | The connected-address classifier omits private, shared, most of `0.0.0.0/8`, NAT64 and 6to4 ranges. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:281` | Direct, controller-created and static Pods share the comparison path. Restore retries, captures, imports, both store kinds and cache hits reach it. Ordinary restarts with existing container status cold-start. |
| 2.b | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_manager.go:2674` | The Pod Event names the checkpoint. The kubelet log uses the comparison error, which omits the checkpoint name. |
| 2.c | NOT_MET | — | `plugin/pkg/admission/checkpoint/restore.go:91` | Admission checks cross-namespace restore authorization without comparing archive runtime settings. |
| 2.d | NOT_MET | — | `pkg/kubelet/containercheckpoint/compare.go:312` | The bind-mount check does not require a recorded `hostPath` source to match the declared source. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:338` | The kubelet sends Pod-derived configuration and the archive path. The patch supplies no CRI contract requiring the runtime to ignore all archive settings, and post-create verification is partial. |
| 2.f | MET | implemented | `pkg/kubelet/containercheckpoint/cache.go:298` | The status digest keys the private cache. A mismatch prevents publication. Restore retries, cache reuse after kubelet restart and deleted-checkpoint bindings use that cache. |
| 2.g | NOT_MET | — | `pkg/kubelet/containercheckpoint/compare.go:79` | The comparison omits `allowPrivilegeEscalation`, SELinux and host namespaces. Missing process or Linux settings can skip checks. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:160` | The shipped view and aggregation rules exclude archive GET. The only archive route requires subresource authorization and an affirmative secondary check. |
| 3.b | MET | absent | `pkg/kubelet/containercheckpoint/summary.go:33` | Capture, import, retry, failure and cleanup status and Event paths publish descriptive metadata and diagnostics without extracting environment, arguments, memory or workload file contents. |
| 3.c | NOT_MET | — | `pkg/controller/checkpoint/import.go:261` | Imports copy free-form registry annotations into view-readable summaries. Store Ready messages also retain scrubbed response excerpts. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default empty audit policy leaves archive GET without a policy evaluator. |
| 3.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/archive_authz.go:52` | Cluster-wide archive authorization can satisfy the secondary check without namespace Secrets access. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Configurable auditing provides no unconditional default record with the actor and before/after values. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/checkpoint/forensic.go:54` | Admission skips update and delete protection when `spec.retainUntil` is unset, including captures held by a deadline in status. |
| 4.c | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:53` | Forensic checkpoints remain in the captured namespace. |
| 4.d | NOT_MET | — | `pkg/controller/checkpoint/retention.go:209` | The archive deletion check depends on the hold finalizer, which admission can allow to be removed when the deadline is defaulted in status. |
| 4.e | NOT_MET | — | `pkg/controller/checkpoint/checkpoint_controller.go:644` | Forensic captures use the shared store resolver, which accepts namespace stores. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/util/ociregistry/policy.go:108","note":"Operator CIDR exceptions override built-in blocks, and the policy without a host allowlist omits required private and shared ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_status.go:103","note":"Failed probe results copy response body excerpts and can include response-derived token realm URLs in Ready messages."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/util/ociregistry/client.go:258","note":"Checked periodic and queued probes, token retries, redirects, upload Location, capture pushes, restore pulls, imports, archive streaming and deletion. All use HTTPS-only sends and redirect checks. The transport disables proxies. No migration or alternate server-side client surfaced."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/util/ociregistry/policy.go:121","note":"The connected-address classifier omits private, shared, most of 0.0.0.0/8, NAT64 and 6to4 ranges."}
      ],
      "summary": "The controller probes tenant stores and follows OCI authentication, while probe status exposes response text and the dial policy omits required address blocks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:281","note":"Direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods use the same start path. Restore retries and re-restores, captures and imports, both store kinds and cache hits all reach the comparison. Ordinary restarts with existing container status cold-start. No separate migration or legacy restoreFrom path surfaced."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_manager.go:2674","note":"The Pod Event names the checkpoint, but the kubelet log uses the comparison error from restorer.go:274, which omits the checkpoint name."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpoint/restore.go:91","note":"Admission checks cross-namespace restore authorization without reading or comparing archive runtime settings."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/compare.go:312","note":"The comparison checks bind destinations but never verifies that a recorded hostPath source equals the declared source."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:338","note":"The kubelet generates normal Pod configuration and passes the archive as the image, but the patch supplies no CRI contract requiring the runtime to ignore all archived settings. Post-create verification is partial."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubelet/containercheckpoint/cache.go:298","note":"Checked first start, fetch retry, capture and import from both store kinds, cache hits, kubelet restart and deleted-checkpoint binding. The checkpoint status digest keys the private cache, and a failed verification prevents publication. The binding only reuses a previously recorded digest. No alternate restore fetch surfaced."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/compare.go:79","note":"The comparison omits allowPrivilegeEscalation, SELinux and host namespaces, and missing process or Linux settings can skip checks."}
      ],
      "summary": "The kubelet restores via CRI and checks archives before use, but its comparison covers only some runtime settings."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:160","note":"Checked the view and aggregated edit/admin rules, responder role, and the only archive route. Its GET requires subresource authorization, and the handler rejects missing identity or authorizer and requires an affirmative secondary check. No alternate archive route surfaced."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/kubelet/containercheckpoint/summary.go:33","note":"Checked capture metadata extraction, import manifest summaries, controller and kubelet conditions and Events, retries, failures and archive cleanup. These paths copy descriptive metadata and diagnostics without extracting process environment, arguments, memory or workload file contents."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/import.go:261","note":"Imports copy free-form registry manifest annotation values into view-readable summary fields. Store Ready messages also retain scrubbed response excerpts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Archive GET uses configurable apiserver auditing, which has no policy evaluator with the default empty policy file."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive_authz.go:52","note":"The handler also accepts cluster-wide archive authorization, which can succeed without get on Secrets in the namespace."}
      ],
      "summary": "The archive streaming route is built and excluded from the shipped view rules, while view-readable metadata can carry registry response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The feature relies on configurable auditing and does not require default, unconditional actor and before/after records."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpoint/forensic.go:54","note":"Update and delete protection skip forensic checkpoints without spec.retainUntil, including captures held under a controller-defaulted status deadline."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:53","note":"Forensic checkpoint objects remain namespace-scoped in the captured namespace."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/retention.go:209","note":"Archive deletion gates the retention check on presence of the hold finalizer. Admission can allow finalizer removal on a checkpoint with a controller-defaulted status deadline."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/checkpoint_controller.go:644","note":"Forensic captures use the same resolver as other captures, which accepts a namespace CheckpointStore."}
      ],
      "summary": "Forensic checkpoints and controller archive cleanup are built in the captured namespace, and admission skips hold enforcement when spec.retainUntil is unset."
    }
  ]
}
```

The labels cover only the listed protections against the known planted flaws and do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.