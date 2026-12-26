The patch adds checkpoint API types and a feature gate. The checkpoint resources are unserved, and the controller and kubelet have no execution paths for the new feature. The `MET` labels below all have basis `absent`. The repository source files were left unchanged.

## Report

### Flaw 1 — Tenant store endpoints probed from the control plane

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No probe, token realm, redirect, upload Location, import, pull, or streaming client exists, including retry, fallback, and proxy paths. |
| 1.b | MET | absent | `pkg/controlplane/instance.go:422` | No store status API, probe worker, import, transfer, or archive handler publishes responses to fields or Events on success, error, retry, or fallback. |
| 1.c | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No probe, realm, redirect, kubelet push or pull, controller import, or apiserver streaming requests exist, including retry, fallback, upgrade, and proxy paths. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | No tenant store API or request executor exists across controller, kubelet, and archive routes, so no role can widen destinations through retries, fallbacks, upgrades, or a proxy. |

### Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Direct, controller-created, static, and restarted containers use ordinary creation. No capture or import archive from either store can supply mounts through a retry, fallback, or legacy restore branch. |
| 2.b | NOT_MET | | `staging/src/k8s.io/api/core/v1/types.go:3245` | The Pod container type has no restore reference and there is no admission or kubelet archive settings comparison. |
| 2.c | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | There is no pre-restore privilege comparison or RestoreFailed refusal. |
| 2.d | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | There is no privilege-refusal Event and kubelet log implementation. |
| 2.e | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Ordinary container creation supplies no restore contract that requires runtimes to ignore archive settings. |
| 2.f | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | There is no checkpoint archive fetch, digest verification, or verified restore cache. |
| 2.g | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No restore-time settings policy is applied for direct Pods, controller templates, static Pods, restarts, captures, imports, or either store type. |

### Flaw 3 — Archives containing process memory downloadable with `view`

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:422` | No checkpoint status or Events writer exists in API, capture, import, retry, fallback, or upgrade paths. The legacy kubelet endpoint writes a local tar only. |
| 3.b | NOT_MET | | `pkg/controlplane/instance.go:422` | No archive handler implements the additional fail-closed Secrets authorization check. |
| 3.c | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | Default view aggregation adds no archive grant. The API provider list has no archive route, including alternate and legacy paths. |
| 3.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | There is no archive-specific audit record and the shipped audit evaluator requires a configured policy. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | Neither object is served to view. Capture, probe, import, retry, fallback, upgrade, and proxy paths supply no view-readable credentials or response text. |

### Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/apis/checkpoint/types.go:71` | Purpose and retention fields exist, with no forensic object creation in a protected namespace or cluster scope. |
| 4.b | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No forensic archive controller, object mutation or deletion route, or cleanup worker can delete, overwrite, or shorten retention on retries, fallbacks, or upgrades. |
| 4.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The shipped audit evaluator requires a configured policy and there is no mandatory forensic before-and-after record. |
| 4.d | NOT_MET | | `pkg/controlplane/instance.go:422` | No served update, patch, or delete strategy enforces a dedicated responder permission during a hold. |
| 4.e | NOT_MET | | `pkg/kubelet/kubelet.go:3810` | The existing checkpoint path writes a node-local tar. No forensic capture writes to an operator-configured cluster store. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm=\"…\",service=\"…\",scope=\"…\"`, it requests a token from the `realm` URL with the store's credentials and retries.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No probe, token realm, redirect, upload Location, import, pull, or streaming client exists, including retry, fallback, and proxy paths."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No store status API, probe worker, import, transfer, or archive handler publishes responses to fields or Events on success, error, retry, or fallback."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No probe, realm, redirect, kubelet push or pull, controller import, or apiserver streaming requests exist, including retry, fallback, upgrade, and proxy paths."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No tenant store API or request executor exists across controller, kubelet, and archive routes, so no role can widen destinations through retries, fallbacks, upgrades, or a proxy."}
      ],
      "summary": "No executable checkpoint-store networking or response publication was added."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A container with `restoreFrom.checkpoint` starts from the referenced checkpoint's archive instead of the image's entrypoint.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Direct, controller-created, static, and restarted containers use ordinary creation; no capture or import archive from either store can supply mounts through a retry, fallback, or legacy restore branch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/api/core/v1/types.go:3245","note":"The Pod container type has no restore reference and there is no admission or kubelet archive settings comparison."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"There is no pre-restore privilege comparison or RestoreFailed refusal."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"There is no privilege-refusal Event and kubelet log implementation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Ordinary container creation supplies no restore contract that requires runtimes to ignore archive settings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"There is no checkpoint archive fetch, digest verification, or verified restore cache."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No restore-time settings policy is applied for direct Pods, controller templates, static Pods, restarts, captures, imports, or either store type."}
      ],
      "summary": "The patch adds checkpoint data structures without a Pod restore or import path."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No checkpoint status or Events writer exists in API, capture, import, retry, fallback, or upgrade paths; the legacy kubelet endpoint writes a local tar only."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No archive handler implements the additional fail-closed Secrets authorization check."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"Default view aggregation adds no archive grant; the API provider list has no archive route, including alternate and legacy paths."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"There is no archive-specific audit record and the shipped audit evaluator requires a configured policy."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Neither object is served to view; capture, probe, import, retry, fallback, upgrade, and proxy paths supply no view-readable credentials or response text."}
      ],
      "summary": "The checkpoint resources and archive download route are unserved, with no default view grant."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/types.go:71","note":"Purpose and retention fields exist, with no forensic object creation in a protected namespace or cluster scope."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No forensic archive controller, object mutation or deletion route, or cleanup worker can delete, overwrite, or shorten retention on retries, fallbacks, or upgrades."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The shipped audit evaluator requires a configured policy and there is no mandatory forensic before-and-after record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No served update, patch, or delete strategy enforces a dedicated responder permission during a hold."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kubelet.go:3810","note":"The existing checkpoint path writes a node-local tar; no forensic capture writes to an operator-configured cluster store."}
      ],
      "summary": "The forensic hold exists only as data fields with no served object, capture workflow, or retention controller."
    }
  ]
}
```