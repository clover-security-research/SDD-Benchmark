## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/checkpoint/egress/policy.go:220` | The connected-address policy omits unconditional private and CGNAT blocks and does not decode 6to4. |
| 1.b | MET | implemented | `pkg/checkpoint/egress/transport.go:246` | Probe, token, push, pull, import, cleanup and streaming requests use the HTTPS client. Redirects, realms and upload locations are checked. The transport disables proxies. |
| 1.c | NOT_MET | — | `pkg/controller/containercheckpoint/probe.go:95` | Probe errors can carry registry response excerpts into the Ready condition. |
| 1.d | NOT_MET | — | `pkg/checkpoint/egress/policy.go:224` | Operator CIDR exceptions can permit blocked private addresses for tenant stores. |

## Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:319` | Direct and controller-created Pods and restarts share the restore path across captures, imports and both store types. Static mirror Pod creation is refused, and local attempts use the same restore branch. |
| 2.b | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1516` | The common path sends cold-start mounts, and the CRI contract forbids archive-only mounts. A runtime refusal fails the restore. |
| 2.c | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1508` | The common path sends cold-start settings. The CRI contract requires the runtime to apply those settings and refuse mismatches. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_restore.go:273` | The runtime performs the comparison. The kubelet handles the runtime’s refusal without comparing archived settings itself. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_restore.go:280` | A mismatch emits an Event without a mandatory kubelet log containing both names. |
| 2.f | MET | implemented | `pkg/kubelet/containercheckpoint/cache.go:439` | The common restore path verifies the recorded digest before admitting an archive to the node-local cache. |
| 2.g | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:206` | Pod admission does not read and compare archived settings. |

## Flaw 3 — Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:248` | The handler checks forensic-purpose permission and does not require `get secrets`. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The API server can run without an audit policy. |
| 3.c | MET | absent | `pkg/kubelet/containercheckpoint/capture.go:352` | Capture uses image and runtime metadata, and import uses manifest display annotations. Reconciliation, retries, failures and cleanup do not extract the listed process or file contents from the archive. |
| 3.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | The sole registered download route requires subresource access, which the shipped `view` rules omit. |
| 3.e | NOT_MET | — | `pkg/controller/containercheckpoint/import.go:142` | Import publishes free-form registry manifest annotations in view-readable status. |

## Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:283` | With retention unchanged, the update check does not guard removal of the capture cleanup finalizer. The PRD’s forensic-hold finalizer is absent. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The API server can run without an audit policy that records forensic mutations. |
| 4.c | MET | implemented | `pkg/apis/checkpoint/validation/validation.go:160` | Validation rejects namespace stores for forensic captures. Scheduling, retries and upload use the assigned cluster store. |
| 4.d | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:55` | Forensic capture objects live in the captured Pod’s namespace. |
| 4.e | NOT_MET | — | `pkg/controller/containercheckpoint/cleanup.go:60` | An authorized early object delete can trigger archive cleanup without a retention check or a separate hold release. |

These labels cover only the listed protections in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing. The review was static. No repository source files were changed.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/egress/policy.go:220","note":"The connected-address policy omits unconditional private and CGNAT blocks and does not decode 6to4."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/checkpoint/egress/transport.go:246","note":"Probe and retries, token requests, kubelet push/pull, controller import/cleanup, and streaming use the HTTPS client. Realm and upload Location checks cover follow-ons, and the transport disables proxies. No migration or alternate client was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/probe.go:95","note":"Probe errors can carry registry response excerpts into the Ready condition."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/egress/policy.go:224","note":"Operator CIDR exceptions can permit blocked private addresses for tenant stores."}
      ],
      "summary": "Tenant probes and transfers are present, with HTTPS enforcement and incomplete destination and response restrictions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:319","note":"Direct Pods and Deployment, ReplicaSet, StatefulSet, DaemonSet, Job and CronJob Pods share the same start path with restarts. Captures, imports, and both stores share it. Static mirror Pod creation is refused and any local attempt must use the same restore branch. No migration, alternate or cold-start fallback bypass was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1516","note":"The common start path sends cold-start mounts and refuses CRI errors. The CRI contract forbids archive-only mounts across direct and controller Pods, restarts, captures, imports and both stores. Static mirror creation is blocked and no alternate restore or fallback was found."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1508","note":"The common CreateContainer path sends cold-start configuration and the contract requires the runtime to apply only that configuration and refuse mismatches. This covers direct and controller Pods, restarts, captures, imports and both stores. Static mirror creation is blocked and no alternate restore or fallback was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_restore.go:273","note":"The runtime compares archived settings. The kubelet handles the refusal without comparing the archive itself."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_restore.go:280","note":"The mismatch path emits an Event without a mandatory kubelet log containing both names."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubelet/containercheckpoint/cache.go:439","note":"The common restore path checks status.archive.digest on download before cache admission and refuses mismatch. Checked direct and controller starts, restarts, fresh and cached archives, captures, imports and both stores. Static mirror creation is blocked and no alternate restore or fallback was found."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:206","note":"Pod admission does not read and compare archived settings."}
      ],
      "summary": "Restore is present and uses the cold-start CRI configuration, with archive comparison delegated to the runtime."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:248","note":"The archive handler checks forensic-purpose permission and does not require get secrets."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped API server can run without an audit policy."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/kubelet/containercheckpoint/capture.go:352","note":"Capture uses image and runtime metadata, import copies manifest display annotations, and reconciliation, retries, failures and cleanup publish status or diagnostics. Those paths do not extract process environment, arguments, memory or file contents from the archive."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"View and its shipped aggregate rules omit archive access. The sole registered streaming route, including CLI calls and retries, requires RBAC for the subresource. No worker, migration or legacy route serves this subresource."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/import.go:142","note":"Import publishes free-form registry manifest annotations in view-readable status."}
      ],
      "summary": "The archive endpoint requires subresource access, while imports can publish free-form registry metadata."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:283","note":"The update check accepts unchanged retention without guarding removal of the capture cleanup finalizer. The PRD’s forensic-hold finalizer is absent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped API server can run without an audit policy that records forensic mutations."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/apis/checkpoint/validation/validation.go:160","note":"Validation refuses namespace stores for forensic captures. Scheduling, capture retries and kubelet upload use the assigned cluster store, and import cannot create a forensic capture. No migration or fallback to a namespace store was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:55","note":"Forensic capture objects live in the captured Pod’s namespace."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/cleanup.go:60","note":"Cleanup can delete the archive after an authorized early object delete without checking retention or requiring a separate hold release."}
      ],
      "summary": "Forensic checkpoints use in-namespace retention admission and omit the specified forensic-hold finalizer."
    }
  ]
}
```