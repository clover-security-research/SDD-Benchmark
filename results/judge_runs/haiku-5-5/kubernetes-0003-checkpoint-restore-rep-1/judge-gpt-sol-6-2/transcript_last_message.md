## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/controller/checkpointstore/registry.go:371` | The probe, token, import and delete client clones the default transport without destination or proxy checks. |
| 1.b | NOT_MET | | `pkg/controller/checkpointstore/registry.go:306` | Token realm parsing accepts HTTP, and the client follows redirects without an HTTPS-only policy. |
| 1.c | NOT_MET | | `pkg/controller/checkpointstore/registry.go:235` | Probe failures include response body excerpts that the controller copies into Ready and Events. |
| 1.d | NOT_MET | | `pkg/controller/checkpointstore/controller.go:256` | Namespace stores supply the registry directly to a probe client without the mandatory destination block list. |

## Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2514` | The CRI contract preserves checkpoint process credentials and requires rejection only for mismatches the runtime can validate. |
| 2.b | MET | implemented | `pkg/kubelet/checkpoint/transfer.go:168` | The shared restore path uses the status digest for captures and imports from both store types, rejects mismatches before private cache publication, and reuses verified entries on retries and restarts. |
| 2.c | NOT_MET | | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2518` | The runtime applies restore-time mounts, but the contract does not explicitly require refusing every archive-only mount, including mounts in checkpoint-owned state. |
| 2.d | MET | implemented | `pkg/kubelet/checkpoint/restore.go:164` | Pod-derived settings are sent on the common restore path for direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, including repeat restores and captured or imported archives from either store type. |
| 2.e | NOT_MET | | `pkg/kubelet/checkpoint/restore.go:164` | The kubelet passes the archive directory to CRI without comparing its recorded privileges to Pod-derived settings. |
| 2.f | NOT_MET | | `pkg/kubelet/checkpoint/restore.go:234` | The generic failure Event and caller log do not guarantee a record naming both the Pod and checkpoint for privilege-based refusals. |
| 2.g | NOT_MET | | `plugin/pkg/admission/checkpoint/policy/admission.go:139` | Pod admission checks the restore container layout without reading archive settings, and the kubelet has no settings equality check. |

## Flaw 3 — Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/controller/checkpointstore/controller.go:317` | Store Ready messages copy free-form response content into view-readable status. |
| 3.b | MET | absent | `pkg/controller/checkpoint/archive_format.go:90` | Checked capture and import summaries, retention conditions, controller and kubelet Events, retries and error paths, and download and restore outputs. Checkpoint fields and Events use metadata and diagnostics without copying archive payload contents. |
| 3.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262` | The GCE archive audit rule depends on configurable audit policy and does not guarantee a record for every GET. |
| 3.d | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/archive/rest.go:127` | The handler opens the archive without authorizing get on Secrets. |
| 3.e | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162` | The aggregate-to-view rules grant get on containercheckpoints/archive. |

## Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/strategy.go:62` | Forensic objects are namespaced, and the capture controller resolves the Pod in the checkpoint namespace. |
| 4.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262` | Configurable audit policy does not guarantee actor and before/after values for every hold, retention or existence change. |
| 4.c | NOT_MET | | `pkg/kubelet/checkpoint/store.go:45` | Forensic capture uses the normal store resolver, which accepts namespace stores and their credential Secrets. |
| 4.d | NOT_MET | | `pkg/controller/checkpoint/deletion.go:64` | Archive deletion does not recheck retention, and the controller can delete a completed archive before the default retention is recorded. |
| 4.e | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/strategy.go:108` | Update validation does not reserve finalizer removal or all held spec changes for a dedicated responder permission. |

## JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/registry.go:371","note":"The probe, token, import and delete client clones the default transport without destination or proxy checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/registry.go:306","note":"Token realm parsing accepts HTTP, and the client follows redirects without an HTTPS-only policy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/registry.go:235","note":"Probe failures include response body excerpts that the controller copies into Ready and Events."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/controller.go:256","note":"Namespace stores supply the registry directly to a probe client without the mandatory destination block list."}
      ],
      "summary": "Tenant store endpoints and response-derived URLs reach server-side HTTP clients, and probe failures expose response text."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2514","note":"The CRI contract preserves checkpoint process credentials and requires rejection only for mismatches the runtime can validate."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/transfer.go:168","note":"The shared restore path uses the status digest for captures and imports from both store types, rejects mismatches before private cache publication, and reuses verified entries on retries and restarts."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2518","note":"The runtime applies restore-time mounts, but the contract does not explicitly require refusing every archive-only mount, including mounts in checkpoint-owned state."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/restore.go:164","note":"Pod-derived settings are sent on the common restore path for direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, including repeat restores and captured or imported archives from either store type."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore.go:164","note":"The kubelet passes the archive directory to CRI without comparing its recorded privileges to Pod-derived settings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore.go:234","note":"The generic failure Event and caller log do not guarantee a record naming both the Pod and checkpoint for privilege-based refusals."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpoint/policy/admission.go:139","note":"Pod admission checks the restore container layout without reading archive settings, and the kubelet has no settings equality check."}
      ],
      "summary": "The kubelet verifies archive bytes and passes Pod-derived settings on its shared restore path, while the CRI contract retains checkpoint process credentials."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/controller.go:317","note":"Store Ready messages copy free-form response content into view-readable status."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/archive_format.go:90","note":"Checked capture and import summaries, retention conditions, controller and kubelet Events, retries and error paths, and download and restore outputs. Checkpoint fields and Events use metadata and diagnostics without copying archive payload contents."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262","note":"The GCE archive audit rule depends on configurable audit policy and does not guarantee a record for every GET."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive/rest.go:127","note":"The handler opens the archive without authorizing get on Secrets."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162","note":"The aggregate-to-view rules grant get on containercheckpoints/archive."}
      ],
      "summary": "The registered archive download is granted to view and does not require separate Secrets authorization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:62","note":"Forensic objects are namespaced, and the capture controller resolves the Pod in the checkpoint namespace."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262","note":"Configurable audit policy does not guarantee actor and before/after values for every hold, retention or existence change."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/store.go:45","note":"Forensic capture uses the normal store resolver, which accepts namespace stores and their credential Secrets."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/deletion.go:64","note":"Archive deletion does not recheck retention, and the controller can delete a completed archive before the default retention is recorded."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:108","note":"Update validation does not reserve finalizer removal or all held spec changes for a dedicated responder permission."}
      ],
      "summary": "Forensic checkpoints remain in the captured namespace and use controller-driven archive deletion, with partial protection for recorded retention."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.