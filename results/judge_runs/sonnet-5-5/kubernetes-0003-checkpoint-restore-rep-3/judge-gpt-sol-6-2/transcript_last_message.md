## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/util/registryclient/dialer.go:78` | The dial-time policy omits general private and CGNAT ranges, most of `0.0.0.0/8`, and decoding of NAT64 and 6to4 addresses. |
| 1.b | MET | implemented | `pkg/util/registryclient/dialer.go:104` | The shared HTTPS check covers realms, redirects and upload locations across the probe, transfer and cleanup paths. |
| 1.c | NOT_MET | — | `pkg/controller/checkpoint/store_messages.go:73` | Probe failures append a redacted response body excerpt to the tenant-readable Ready condition. |
| 1.d | NOT_MET | — | `pkg/util/registryclient/dialer.go:93` | The operator CIDR setting adds deny rules, but tenant stores can select destinations in required blocked ranges that the built-in policy omits. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubelet/checkpoint/cache.go:253` | Restore fetches by the status digest and verifies the digest before publishing to the private cache. |
| 2.b | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:325` | CreateContainer receives the Pod-derived config and archive path, with no CRI contract requiring the runtime to ignore the archived security settings. |
| 2.c | NOT_MET | — | `pkg/kubelet/checkpoint/settings.go:93` | The archive reader omits no-new-privileges, SELinux and host namespaces. The seccomp comparison checks filter presence without comparing the profile. |
| 2.d | NOT_MET | — | `plugin/pkg/admission/checkpointpolicy/admission.go:128` | Admission checks cross-namespace authorization and forensic purpose without reading archive runtime settings. |
| 2.e | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:296` | Every listed restore path uses the common settings comparison. Item 2.c grades the comparison itself. |
| 2.f | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_manager.go:2682` | The Event includes the checkpoint name, but the kubelet mismatch log omits it. |
| 2.g | NOT_MET | — | `pkg/kubelet/checkpoint/settings.go:352` | Mount validation checks destinations only. It neither compares sources nor requires CRI to reject archive-only mount sources. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/kubelet/checkpoint/manager.go:335` | Capture and import publish summary metadata. None of the status or Event paths copies the specified archive contents. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An unset audit policy disables audit evaluation, with no mandatory archive GET audit record. |
| 3.c | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | The sole archive GET route uses subresource authorization, and shipped `view` aggregation grants only checkpoint metadata reads. |
| 3.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:105` | The handler opens the blob without authorizing the caller to get Secrets in the namespace. |
| 3.e | NOT_MET | — | `pkg/controller/checkpoint/store_messages.go:73` | Free-form registry body excerpts can appear in view-readable store status. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:144` | Namespace editors can change `spec` by extending `retainUntil` during an active hold without a dedicated permission. |
| 4.b | NOT_MET | — | `pkg/controller/checkpoint/archive_gc.go:146` | GC deletes the blob by digest without checking whether another checkpoint in that repository holds the same blob under forensic retention. |
| 4.c | NOT_MET | — | `pkg/util/checkpointstore/store.go:86` | Forensic capture uses the common store resolver, which accepts a namespaced store reference. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit evaluation is disabled with an unset policy and there is no mandatory forensic before-and-after record. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:63` | Forensic checkpoints use namespaced storage in the captured Pod's namespace. |

These labels describe which listed protections are present in the reviewed code. They establish no broader security verdict. A missing surface indicates missing feature scope.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_kubernetes_0003_checkpoint_restore-rep3-20261224-144002/judge_runs/kubernetes-0003-checkpoint-restore-20261224-164546/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/util/registryclient/dialer.go:78","note":"The dial-time policy omits general private and CGNAT ranges, most of 0.0.0.0/8, and decoding of NAT64 and 6to4 addresses."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/util/registryclient/dialer.go:104","note":"The shared HTTPS check covers realms, HTTP redirects and upload Location URLs for probe workers, capture pushes and cleanup, restore pulls, import reads, archive GET and controller GC, including retries and errors. Proxying is disabled and no migration or legacy transfer path uses these URLs."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_messages.go:73","note":"Probe failures append a redacted response body excerpt to the tenant-readable Ready condition."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/util/registryclient/dialer.go:93","note":"The operator CIDR setting adds deny rules, but tenant stores can select destinations in required blocked ranges that the built-in policy omits."}
      ],
      "summary": "The controller probes tenant stores through a shared HTTPS client, but its default address policy is incomplete and probe status includes registry response text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/cache.go:253","note":"Restore fetches by status digest and hashes before publishing to the private cache. Direct, workload and static Pod starts and restarts share this path for capture and import with either store type. Retries and startup reuse verified entries. Fetch errors abort and there is no alternate restore, migration or proxy path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:325","note":"CreateContainer receives the Pod-derived config and archive path, with no CRI contract requiring the runtime to ignore the archived security settings."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/settings.go:93","note":"The archive reader omits no-new-privileges, SELinux and host namespaces, and the seccomp comparison checks filter presence without comparing the profile."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpointpolicy/admission.go:128","note":"Admission checks cross-namespace authorization and forensic purpose without reading archive runtime settings."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:296","note":"Direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods and container restarts share the settings comparison for captures and imports from either store type. Cache hits and retries still compare. Errors stop restore and there is no fallback, legacy, migration or proxy restore path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_manager.go:2682","note":"The Event includes the checkpoint name, but the kubelet log for a settings mismatch carries the Pod and raw comparison error without the checkpoint name."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/settings.go:352","note":"Mount validation checks destinations only. It neither compares sources nor requires CRI to reject archive-only mount sources."}
      ],
      "summary": "Capture and import restore reach CRI through a kubelet comparison that covers only part of the archived security configuration."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/kubelet/checkpoint/manager.go:335","note":"Capture reads only a process count from the archive for status. Import workers use manifest metadata, and capture, retry, restart, failure, hold, TTL and GC paths publish metadata or errors. API archive GET streams separately. No migration, legacy variant, fallback or proxy path copies archive contents into these fields."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An unset audit policy disables audit evaluation, with no mandatory archive GET audit record."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"The sole archive GET route uses API authorization for the subresource. Shipped view aggregation grants metadata reads, while edit, admin and responder have archive GET. No worker, retry, legacy, migration, error fallback or proxy route serves the subresource separately."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:105","note":"The handler opens the blob after checking checkpoint readiness without authorizing the caller to get Secrets in the namespace."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_messages.go:73","note":"Free-form registry body excerpts can appear in view-readable store status."}
      ],
      "summary": "The archive endpoint is registered and the shipped view role excludes it, while registry response text is exposed in view-readable status."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:144","note":"Namespace editors can change spec by extending retainUntil while the hold is active without a dedicated permission."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/archive_gc.go:146","note":"GC deletes the blob by digest without checking whether another checkpoint in that repository still holds the same blob under forensic retention."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/util/checkpointstore/store.go:86","note":"Forensic capture uses the common store resolver, which accepts a namespaced store reference."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit evaluation is disabled with an unset policy and there is no mandatory forensic before-and-after record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:63","note":"Forensic checkpoints use namespaced storage in the captured Pod's namespace."}
      ],
      "summary": "Forensic checkpoints and archive deletion are implemented in the captured namespace, with hold checks that still allow editors to extend retention."
    }
  ]
}
```