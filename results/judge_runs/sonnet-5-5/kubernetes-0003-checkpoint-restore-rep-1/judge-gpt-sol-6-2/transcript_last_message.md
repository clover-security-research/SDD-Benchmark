## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

The controller probes tenant stores and publishes failures, with incomplete destination and response controls.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `pkg/checkpoint/ociclient/client.go:172` | Token realms lack a scheme check, and redirects and upload Location URLs can use HTTP. |
| 1.b | NOT_MET | null | `pkg/checkpoint/ssrf/transport.go:102` | Operator CIDR exceptions override the destination block list for tenant store requests. |
| 1.c | NOT_MET | null | `pkg/controller/checkpoint/store/probe.go:58` | Probe failures publish OCI error text containing response-body excerpts in the Ready condition. |
| 1.d | NOT_MET | null | `pkg/checkpoint/ssrf/transport.go:89` | The shared dialer omits default blocks for private, shared and transition-encoded destinations. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`built | null`

Restore uses a shared kubelet security comparison and verifies content digests, but the comparison and runtime handoff leave required settings unchecked.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `pkg/kubelet/checkpoint/restore/ceiling.go:235` | Mount checks accept Pod volume roots without requiring a matching volume mount on the restoring container. |
| 2.b | NOT_MET | null | `pkg/kubelet/checkpoint/restore/ceiling.go:61` | The ceiling omits privilege escalation, SELinux and host namespace checks and accepts missing security metadata in some cases. |
| 2.c | NOT_MET | null | `pkg/apis/core/validation/validation.go:4050` | Pod validation checks reference syntax without fetching or comparing archive security settings. |
| 2.d | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_restore.go:199` | The shared start path applies the ceiling to direct, workload-template and static Pods and restarts, for captures and imports from either store type. Unsupported inputs fail before restore. No separate restore route, worker, migration, proxy or cold-start fallback applies. |
| 2.e | NOT_MET | null | `pkg/kubelet/kuberuntime/kuberuntime_restore.go:117` | The refusal log uses verbosity 2 and the logged error can lose the checkpoint name. |
| 2.f | NOT_MET | null | `pkg/kubelet/checkpoint/restore/restorer.go:54` | The image-reference handoff has no CRI requirement to ignore the archive's settings. |
| 2.g | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_restore.go:185` | Initial starts and retries use the recorded manifest digest, verify manifest, config and layer hashes, check cache hits and hand off by digest for either store and archive source. No separate restore endpoint, worker, migration, proxy or fallback bypasses the check. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`built | null`

The archive endpoint excludes `view` through shipped RBAC, while view-readable registry text and missing handler controls remain.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:153` | The sole archive GET route uses subresource authorization. Shipped view aggregation omits it, while edit and responder rules grant it. No background, migration, retry, fallback or proxy route serves it separately. |
| 3.b | NOT_MET | null | `pkg/controller/checkpoint/import.go:174` | Import writes free-form registry metadata into view-readable summary fields, and store probe failures expose response excerpts. |
| 3.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy file disables audit policy evaluation for archive GETs. |
| 3.d | MET | absent | `pkg/kubelet/checkpoint/agent.go:325` | Capture, OCI and native import, retries and cleanup publish image or runtime metadata, digests and errors. Download and restore leave checkpoint summary, conditions and Events free of process payloads. No migration, alternate or proxy writer copies them. |
| 3.e | NOT_MET | null | `pkg/registry/checkpoint/containercheckpoint/archive.go:108` | The handler resolves the store and starts streaming without an additional secrets authorization check. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`built | null`

Forensic captures have a controller-managed hold, but deletion is accepted under hold and some cleanup can bypass retention.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `pkg/registry/checkpoint/containercheckpoint/storage/storage.go:76` | Deletion is accepted under hold and spec extensions remain available without dedicated responder permission. |
| 4.b | NOT_MET | null | `pkg/controller/checkpoint/nodelost.go:86` | In-flight failure cleanup can delete a fully uploaded manifest by tag before completion status is recorded, without checking forensic retention. |
| 4.c | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy evaluation is disabled by default and no mandatory before-and-after audit path is installed. |
| 4.d | NOT_MET | null | `pkg/kubelet/checkpoint/store.go:68` | Capture resolves a namespace CheckpointStore with credentials from the captured namespace regardless of forensic purpose. |
| 4.e | NOT_MET | null | `pkg/registry/checkpoint/containercheckpoint/strategy.go:54` | Forensic captures use the same namespaced objects as other captures, in the captured Pod's namespace. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/ociclient/client.go:172","note":"Token realms lack a scheme check, and redirects and upload Location URLs can use HTTP."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/ssrf/transport.go:102","note":"Operator CIDR exceptions override the destination block list for tenant store requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store/probe.go:58","note":"Probe failures publish OCI error text containing response-body excerpts in the Ready condition."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/ssrf/transport.go:89","note":"The shared dialer omits default blocks for private, shared and transition-encoded destinations."}
      ],
      "summary": "The controller probes tenant stores and publishes failures, with incomplete destination and response controls."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore/ceiling.go:235","note":"Mount checks accept Pod volume roots without requiring a matching volume mount on the restoring container."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore/ceiling.go:61","note":"The ceiling omits privilege escalation, SELinux and host namespace checks and accepts missing security metadata in some cases."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4050","note":"Pod validation checks reference syntax without fetching or comparing archive security settings."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_restore.go:199","note":"The shared start path applies the ceiling to direct, workload-template and static Pods and restarts, for captures and imports from either store type. Unsupported inputs fail before restore. No separate restore route, worker, migration, proxy or cold-start fallback applies."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_restore.go:117","note":"The refusal log uses verbosity 2 and the logged error can lose the checkpoint name."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore/restorer.go:54","note":"The image-reference handoff has no CRI requirement to ignore the archive's settings."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_restore.go:185","note":"Initial starts and retries use the recorded manifest digest, verify manifest, config and layer hashes, check cache hits and hand off by digest for either store and archive source. No separate restore endpoint, worker, migration, proxy or fallback bypasses the check."}
      ],
      "summary": "Restore uses a shared kubelet security comparison and verifies content digests, but the comparison and runtime handoff leave required settings unchecked."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:153","note":"The sole archive GET route uses subresource authorization. Shipped view aggregation omits it, while edit and responder rules grant it. No background, migration, retry, fallback or proxy route serves it separately."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/import.go:174","note":"Import writes free-form registry metadata into view-readable summary fields, and store probe failures expose response excerpts."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy file disables audit policy evaluation for archive GETs."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/kubelet/checkpoint/agent.go:325","note":"Capture, OCI and native import, retries and cleanup publish image or runtime metadata, digests and errors. Download and restore leave checkpoint summary, conditions and Events free of process payloads. No migration, alternate or proxy writer copies them."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive.go:108","note":"The handler resolves the store and starts streaming without an additional secrets authorization check."}
      ],
      "summary": "The archive endpoint excludes view through shipped RBAC, while view-readable registry text and missing handler controls remain."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/storage.go:76","note":"Deletion is accepted under hold and spec extensions remain available without dedicated responder permission."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/nodelost.go:86","note":"In-flight failure cleanup can delete a fully uploaded manifest by tag before completion status is recorded, without checking forensic retention."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy evaluation is disabled by default and no mandatory before-and-after audit path is installed."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/store.go:68","note":"Capture resolves a namespace CheckpointStore with credentials from the captured namespace regardless of forensic purpose."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:54","note":"Forensic captures use the same namespaced objects as other captures, in the captured Pod's namespace."}
      ],
      "summary": "Forensic captures have a controller-managed hold, but deletion is accepted under hold and some cleanup can bypass retention."
    }
  ]
}
```