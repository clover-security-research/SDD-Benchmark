## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/checkpoint/store/client.go:161` | The shared transport lacks connected-address checks for direct and proxied requests. |
| 1.b | NOT_MET | | `pkg/controller/checkpoint/store_controller.go:193` | A namespaced store supplies the destination, and the shared transport lacks the required block list. |
| 1.c | NOT_MET | | `pkg/checkpoint/store/client.go:463` | Token realms and upload locations lack HTTPS checks. Redirects use the default HTTP client policy. |
| 1.d | NOT_MET | | `pkg/controller/checkpoint/store_probe.go:75` | Ready copies probe messages containing raw registry response text. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/kubelet/checkpoint/restore_cache.go:134` | The fetch hashes the archive against `status.archive.digest` before publishing it to the private cache. |
| 2.b | NOT_MET | | `pkg/kubelet/checkpoint/restore_status.go:118` | The runtime seam always returns unsupported. The change supplies no restore contract requiring cold-start security settings. |
| 2.c | NOT_MET | | `pkg/apis/core/validation/validation.go:4011` | Admission validates the reference shape and feature gate. Neither admission nor kubelet compares archive settings with the Pod. |
| 2.d | NOT_MET | | `pkg/kubelet/checkpoint/restore_status.go:148` | The generic failure Event has no settings-based refusal or corresponding kubelet log with the Pod and checkpoint names. |
| 2.e | NOT_MET | | `pkg/kubelet/checkpoint/restore_status.go:174` | The kubelet calls the unsupported runtime stub without comparing privileges. |
| 2.f | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:220` | The common start path refuses restore as unsupported. None of the listed paths applies a qualifying settings policy. |
| 2.g | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:220` | The common start path and unsupported runtime seam prevent any archive mount from being recreated. |

## Flaw 3 — Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/archive/rest.go:122` | The handler does not check whether the caller can get Secrets. |
| 3.b | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The default configuration has no audit policy. The handler adds an annotation only after fetching and validating archive metadata. |
| 3.c | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162` | The default `view` role explicitly grants `get` on `containercheckpoints/archive`. |
| 3.d | NOT_MET | | `pkg/controller/checkpoint/store_probe.go:75` | View-readable Ready messages can carry credentials or signed URLs in free-form registry response text. |
| 3.e | MET | absent | `pkg/kubelet/checkpoint/capture.go:209` | Summary uses the Pod image. The reviewed status and Event paths do not extract process data or file contents from archives. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/apis/checkpoint/validation/validation.go:47` | Retention extensions and TTL edits lack a dedicated permission check. Collection deletion bypasses the individual deletion guard. |
| 4.b | NOT_MET | | `pkg/controller/checkpoint/archive.go:51` | Finalization deletes the manifest without checking retention and can run after a collection delete. |
| 4.c | NOT_MET | | `pkg/kubelet/checkpoint/upload.go:104` | Forensic capture can use a namespaced store and its namespace credentials. |
| 4.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The implementation has no mandatory audit record with actor and before/after values for forensic changes. |
| 4.e | NOT_MET | | `pkg/controller/checkpoint/controller.go:196` | Forensic checkpoints live in the captured Pod’s namespace, where default `edit` grants checkpoint writes. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/store/client.go:161","note":"The shared transport uses ordinary dialing and ProxyFromEnvironment without a connected-address block list or proxy destination check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_controller.go:193","note":"A namespaced store supplies the probe destination, and the shared transport lacks the required block list on direct and proxied requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/store/client.go:463","note":"Token realms are parsed without an HTTPS check, redirects use the default client policy, and upload Location URLs are resolved without a scheme check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_probe.go:75","note":"Ready copies the probe message, which includes raw response body text from pkg/checkpoint/store/client.go:537."}
      ],
      "summary": "The controller probes tenant stores through an unchecked transport and publishes response text."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint/restore_cache.go:134","note":"The shared fetch hashes bytes against status.archive.digest before atomic publication to the 0700 cache. Checked Pod waiting-state, capture/import, both stores, cache hits, concurrent fetches, retry/error and proxied fetch paths. The runtime start entry refuses restore, and there is no alternate or migration writer."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore_status.go:118","note":"The runtime seam always fails as unsupported. No restore applies cold-start security settings or supplies a CRI contract requiring them."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4011","note":"Pod validation checks the reference shape and gate only. Neither admission nor the kubelet compares archived runtime settings with the Pod."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore_status.go:148","note":"The generic RestoreFailed Event has no settings-based refusal or corresponding kubelet log identifying the Pod and checkpoint."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/restore_status.go:174","note":"The kubelet hands off a path and digest to the unsupported stub without performing the required privilege comparison."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:220","note":"The common start path rejects restore as unsupported. No qualifying settings policy is applied to any of the listed restore paths."},
        {"id":"2.g","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:220","note":"No archive mount can be recreated. Checked direct, controller-generated and static Pods through common start, restarts, capture/import and both stores through cache and the unsupported seam, plus errors and fallback. No alternate runtime, background or migration restore path exists, and proxying changes only fetching."}
      ],
      "summary": "Restore references, imports and verified caching are wired, but the runtime restore is unsupported, so archive settings never reach a running container."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive/rest.go:122","note":"The handler reads the checkpoint and resolves store credentials without a caller authorization check for get secrets."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is absent. The archive handler annotates the audit context only after fetching and validating the archive metadata."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162","note":"The default view role explicitly grants get on containercheckpoints/archive."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store_probe.go:75","note":"View-readable Ready messages copy free-form registry response bodies that can carry credentials or signed URLs."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/kubelet/checkpoint/capture.go:209","note":"Checked API and status writers, capture/upload, import, expiry/deletion, migration, download/restore, retries and errors for both stores, including proxied requests. Capture uses the Pod image for summary, workers report operational metadata or store errors, and archive bytes are hashed, transferred or removed."}
      ],
      "summary": "The archive endpoint streams checkpoint contents under the default view grant."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:47","note":"Updates lack a dedicated permission check and allow retention extensions and TTL edits. Collection deletion bypasses the single-object retention guard."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/archive.go:51","note":"Finalization deletes the manifest without checking retention. The embedded DeleteCollection calls generic Store.Delete, bypassing the single-object guard and allowing early finalization."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint/upload.go:104","note":"Store selection allows a forensic capture to use a namespaced CheckpointStore and its namespace credentials."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Without an audit policy file there is no evaluator, and no separate mandatory audit captures actor and before/after values for forensic changes."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/controller.go:196","note":"Forensic checkpoints are reconciled in the captured Pod's namespace where default edit grants checkpoint writes."}
      ],
      "summary": "Forensic checkpoints live in the captured namespace, and archive cleanup can run after a collection delete bypasses the individual delete guard."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.