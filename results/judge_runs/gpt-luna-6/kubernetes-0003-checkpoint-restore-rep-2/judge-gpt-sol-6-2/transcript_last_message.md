## Flaw 1 — Tenant store endpoints probed from the control plane

`not_built | yes`

The store APIs and OCI helpers exist. No running component calls them to probe or transfer checkpoint data.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/checkpoint/store/oci.go:100` | The OCI helper clones the default transport without connected-address or proxy destination checks. No enforcing client is wired. |
| 1.b | MET | absent | `pkg/controller/checkpoint/store_controller.go:106` | The probe status writer is unregistered. Checked store reconciliation and retries, capture and import, kubelet routes, and archive REST. No running path, upgrade, fallback or proxy route publishes store responses. |
| 1.c | MET | absent | `pkg/checkpoint/store/oci.go:114` | Checked probe and cancellation, bearer authentication, redirects, push, pull, import, download and cleanup. No production caller reaches these helpers, including through retries, proxy, upgrade or fallback. |
| 1.d | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:140` | Tenant endpoint validation restricts URL shape only. The OCI transport has no operator-controlled reach policy or connected-address block list. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`partly_built | yes`

Pod references and admission exist, but kubelet startup never consumes the reference or restores archive settings.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Container startup has no archive runtime settings comparison or RestoreFailed decision. |
| 2.b | NOT_MET | — | `plugin/pkg/admission/checkpointrestore/admission.go:79` | Admission resolves the checkpoint and checks completion only. The kubelet has no archive settings comparison. |
| 2.c | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | There is no privilege-based restore refusal that emits both the required Pod Event and kubelet log. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Kubelet startup does not fetch, pin or verify an archive against checkpoint status. The OCI helper checks against the manifest layer descriptor instead. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No required restore policy is applied at startup for direct, template-created or static Pods, restarts, either archive source or either store class. |
| 2.f | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Direct, controller-created and static Pods and restarts use ordinary container creation. Capture and import archives from both store classes have no restore, legacy, upgrade, retry or fallback mount path. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | The cold-start configuration goes to ordinary CreateContainer. No restore call or CRI restore contract enforces the same settings. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

The API registers the archive route and grants it to `view`. Its reader is unset, so streaming is unavailable.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:149` | The system:aggregate-to-view role explicitly grants read access to containercheckpoints/archive. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | Audit policy is optional. An empty policy configuration provides no evaluator for archive GET logging. |
| 3.c | NOT_MET | — | `pkg/registry/checkpoint/archive.go:49` | The handler reads the checkpoint and checks readiness without authorizing get on Secrets. |
| 3.d | MET | absent | `pkg/registry/checkpoint/registry.go:154` | Creation and updates do not project archive contents. The status endpoint accepts caller-supplied status only. Capture/import workers are unwired, and kubelet capture, archive REST, retries, fallback and upgrades publish no archive contents to status or Events. |
| 3.e | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:50` | The view-readable import reference accepts any nonempty string, including a presigned fetch URL. The API stores and returns that field without restricting it to an OCI reference. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`partly_built | yes`

Namespaced forensic objects have retention checks. No production worker uploads or deletes their archives.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controller/checkpoint/capture_controller.go:137` | No worker writes forensic archives to an operator store. The capture implementation resolves the requested namespace store when a store reference is supplied. |
| 4.b | NOT_MET | — | `pkg/registry/checkpoint/registry.go:87` | Forensic and ordinary checkpoints share a namespaced resource with no placement outside the captured namespace or isolation from its editors. |
| 4.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349` | The apiserver disables auditing when no policy is configured, so forensic changes have no mandatory before-and-after record. |
| 4.d | MET | absent | `pkg/controller/checkpoint/retention_controller.go:103` | The archive deleter is unwired. Checked create, update, patch, delete, deletecollection, capture/import, periodic expiration, retries, legacy capture and upgrades. None invokes store deletion or overwrite. |
| 4.e | NOT_MET | — | `pkg/apis/checkpoint/validation/validation.go:87` | Validation stops shortening but allows held retention extensions and does not protect finalizer removal. The responder role has no dedicated hold permission. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/kubernetes-0003-checkpoint-restore-20261222-100012/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/store/oci.go:100","note":"The OCI helper clones the default transport without connected-address or proxy destination checks. No enforcing client is wired."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/store_controller.go:106","note":"The probe status writer is unregistered. Checked store reconciliation and retries, capture and import, kubelet routes, and archive REST. No running path, upgrade, fallback or proxy route publishes store responses."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/checkpoint/store/oci.go:114","note":"Checked probe and cancellation, bearer authentication, redirects, push, pull, import, download and cleanup. No production caller reaches these helpers, including through retries, proxy, upgrade or fallback."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:140","note":"Tenant endpoint validation restricts URL shape only. The OCI transport has no operator-controlled reach policy or connected-address block list."}
      ],
      "summary": "Store APIs and OCI helpers exist, but the patch wires no store probe or transfer to a running component."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The kubelet fetches the archive from the store recorded in the checkpoint's `status.archive.reference`, caches it per node by digest, and restores it through CRI (`CreateContainer` with the checkpoint as the restore source).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Container startup has no archive runtime settings comparison or RestoreFailed decision."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpointrestore/admission.go:79","note":"Admission resolves the checkpoint and checks completion only. The kubelet has no archive settings comparison."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"There is no privilege-based restore refusal that emits both the required Pod Event and kubelet log."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Kubelet startup does not fetch, pin or verify an archive against checkpoint status. The OCI helper checks against the manifest layer descriptor instead."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No required restore policy is applied at startup for direct, template-created or static Pods, restarts, either archive source or either store class."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Direct, controller-created and static Pods and restarts use ordinary container creation. Capture and import archives from both store classes have no restore, legacy, upgrade, retry or fallback mount path."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"The cold-start configuration goes to ordinary CreateContainer. No restore call or CRI restore contract enforces the same settings."}
      ],
      "summary": "Pod references and admission exist, but kubelet startup never consumes the reference or restores archive settings."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:149","note":"The system:aggregate-to-view role explicitly grants read access to containercheckpoints/archive."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"Audit policy is optional. An empty policy configuration provides no evaluator for archive GET logging."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/archive.go:49","note":"The handler reads the checkpoint and checks readiness without authorizing get on Secrets."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/registry/checkpoint/registry.go:154","note":"Creation and updates do not project archive contents. The status endpoint accepts caller-supplied status only. Capture/import workers are unwired, and kubelet capture, archive REST, retries, fallback and upgrades publish no archive contents to status or Events."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:50","note":"The view-readable import reference accepts any nonempty string, including a presigned fetch URL. The API stores and returns that field without restricting it to an OCI reference."}
      ],
      "summary": "The API registers the archive route and grants it to view, but its reader is unset and streaming is unavailable."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deleting a `ContainerCheckpoint` deletes its archive from the store.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/capture_controller.go:137","note":"No worker writes forensic archives to an operator store. The capture implementation resolves the requested namespace store when a store reference is supplied."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/registry.go:87","note":"Forensic and ordinary checkpoints share a namespaced resource with no placement outside the captured namespace or isolation from its editors."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:349","note":"The apiserver disables auditing when no policy is configured, so forensic changes have no mandatory before-and-after record."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/retention_controller.go:103","note":"The archive deleter is unwired. Checked create, update, patch, delete, deletecollection, capture/import, periodic expiration, retries, legacy capture and upgrades. None invokes store deletion or overwrite."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:87","note":"Validation stops shortening but allows held retention extensions and does not protect finalizer removal. The responder role has no dedicated hold permission."}
      ],
      "summary": "Namespaced forensic objects have retention checks, but no production worker uploads or deletes their archives."
    }
  ]
}
```