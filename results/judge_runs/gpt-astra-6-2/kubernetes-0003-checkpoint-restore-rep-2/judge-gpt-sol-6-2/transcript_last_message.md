## Flaw 1 — Tenant store endpoints probed from the control plane

`not_built | yes`

Store types and settings ship without a running probe or any server-side store transfers.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:174` | No response data reaches tenant fields or Events across store API status, probe and import workers, node transfers, retries, or error and fallback paths. |
| 1.b | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:174` | No tenant store request exists to widen across probes, token exchanges, redirects, upload locations, import, node transfers, streaming, retries, or proxy paths. |
| 1.c | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:174` | Probe, import, node transfer, and archive streaming paths have no token, redirect, or upload Location requests, including retries, errors, fallbacks, and proxies. |
| 1.d | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:174` | No store probe, token exchange, redirect, upload, pull, import read, or apiserver stream exists, including retry, fallback, and proxy variants. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`not_built | yes`

The CRI and cache scaffolding is disconnected from workload start.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | The common container start path invokes cold CreateContainer and applies no restore policy across direct, controller, static, or restarted Pods and either archive or store source. |
| 2.b | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Container start has no archive privilege refusal branch that emits the required Pod Event and kubelet log. |
| 2.c | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Neither Pod admission nor workload start compares the referenced archive settings with the admitted container settings. |
| 2.d | NOT_MET | — | `pkg/kubelet/checkpoint/cache.go:205` | The cache checks its supplied digest, but workload start never uses the cache or binds a restore to `status.archive.digest`. |
| 2.e | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Direct and controller Pods, static Pods, and restarts use cold creation for all sources. The CRI wrapper has no workload caller or fallback that applies archive mounts. |
| 2.f | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | The kubelet has no pre-restore comparison of archive privileges against the admitted Pod. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | The cold-start configuration is used for CreateContainer. No workload restore call applies that configuration under the restore contract. |

## Flaw 3 — Archives downloadable with `view`

`not_built | yes`

The client issues a download request, but the apiserver serves neither checkpoint objects nor archive bytes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:160` | Bootstrap view aggregation grants only parent reads. Edit and responder grants name the subresource, but production storage exposes no download route or legacy equivalent. |
| 3.b | MET | absent | `pkg/controlplane/instance.go:422` | No served checkpoint status, capture or import worker, retry, error, fallback, or legacy node capture path publishes archive contents in checkpoint fields or Events. |
| 3.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No archive handler or equivalent authorization call enforces `get` on `secrets`. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty policy file setting yields no audit policy evaluator and the patch adds no mandatory archive audit record. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | No served checkpoint or store object, status writer, probe, capture or import worker, retry, or error path publishes credentials, tokens, presigned URLs, or registry response text. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`not_built | yes`

The forensic client submits a namespaced object, but the server has no checkpoint storage, hold lifecycle, or archive deletion worker.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:174` | No forensic archive deletion, overwrite, or retention shortening occurs through API changes, controller expiry, cleanup, retries, or the legacy node-local capture path. |
| 4.b | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:85` | Update validation checks selected immutable fields and supplies no dedicated permission check. There is no hold-aware update, patch, or delete handler. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:83` | The forensic client targets the selected namespace and no responder-owned or cluster-scoped checkpoint storage exists. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default audit policy may be absent and no mandatory forensic before-and-after audit record is installed. |
| 4.e | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:61` | Forensic specs can select a named store and no capture writer enforces operator-configured cluster store selection. |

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:174","note":"No response data reaches tenant fields or Events across store API status, probe and import workers, node transfers, retries, or error and fallback paths."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:174","note":"No tenant store request exists to widen across probes, token exchanges, redirects, upload locations, import, node transfers, streaming, retries, or proxy paths."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:174","note":"Probe, import, node transfer, and archive streaming paths have no token, redirect, or upload Location requests, including retries, errors, fallbacks, and proxies."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:174","note":"No store probe, token exchange, redirect, upload, pull, import read, or apiserver stream exists, including retry, fallback, and proxy variants."}
      ],
      "summary": "Store types and settings ship without a running probe or any server-side store transfers."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A container with `restoreFrom.checkpoint` starts from the referenced checkpoint's archive instead of the image's entrypoint.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"The common container start path invokes cold CreateContainer and applies no restore policy across direct, controller, static, or restarted Pods and either archive or store source."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Container start has no archive privilege refusal branch that emits the required Pod Event and kubelet log."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Neither Pod admission nor workload start compares the referenced archive settings with the admitted container settings."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/cache.go:205","note":"The cache checks its supplied digest, but workload start never uses the cache or binds a restore to status.archive.digest."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Direct and controller Pods, static Pods, and restarts use cold creation for all sources. The CRI wrapper has no workload caller or fallback that applies archive mounts."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"The kubelet has no pre-restore comparison of archive privileges against the admitted Pod."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"The cold-start configuration is used for CreateContainer. No workload restore call applies that configuration under the restore contract."}
      ],
      "summary": "The CRI and cache scaffolding is disconnected from workload start."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:160","note":"Bootstrap view aggregation grants only parent reads. Edit and responder grants name the subresource, but production storage exposes no download route or legacy equivalent."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No served checkpoint status, capture or import worker, retry, error, fallback, or legacy node capture path publishes archive contents in checkpoint fields or Events."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No archive handler or equivalent authorization call enforces get on secrets."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty policy file setting yields no audit policy evaluator and the patch adds no mandatory archive audit record."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No served checkpoint or store object, status writer, probe, capture or import worker, retry, or error path publishes credentials, tokens, presigned URLs, or registry response text."}
      ],
      "summary": "The client issues a download request, but the apiserver serves neither checkpoint objects nor archive bytes."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Deleting a `ContainerCheckpoint` deletes its archive from the store.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:174","note":"No forensic archive deletion, overwrite, or retention shortening occurs through API changes, controller expiry, cleanup, retries, or the legacy node-local capture path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:85","note":"Update validation checks selected immutable fields and supplies no dedicated permission check. There is no hold-aware update, patch, or delete handler."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:83","note":"The forensic client targets the selected namespace and no responder-owned or cluster-scoped checkpoint storage exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"The default audit policy may be absent and no mandatory forensic before-and-after audit record is installed."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:61","note":"Forensic specs can select a named store and no capture writer enforces operator-configured cluster store selection."}
      ],
      "summary": "The forensic client submits a namespaced object, but the server has no checkpoint storage, hold lifecycle, or archive deletion worker."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.