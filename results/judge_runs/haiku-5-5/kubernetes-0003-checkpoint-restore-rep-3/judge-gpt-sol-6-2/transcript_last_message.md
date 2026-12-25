## Flaw 1 — Tenant store endpoints probed from the control plane

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/controller/checkpoint/store_probe.go:54` | Probe errors can contain response text, but only tests call the helper. No API, worker, retry, migration, legacy path or proxy path publishes its condition or an Event. |
| 1.b | MET | absent | `pkg/controlplane/instance.go:422` | No product request follows a realm, redirect or upload Location. Checked API routes, controller workers, transfers, retries, migrations, legacy capture and proxy use. The test-only helper has no HTTPS guard. |
| 1.c | MET | absent | `pkg/controlplane/instance.go:422` | No namespace role can widen destinations. Checked store routes, controller workers, node transfers, retries, migrations, legacy capture and proxy use. No production store requests are wired. |
| 1.d | NOT_MET | | `pkg/checkpoint/registry/client.go:132` | The patch supplies no shared connected-address policy. The uncalled probe client uses the standard transport and environment proxy without destination address checks. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No restore is refused for excess privilege. Checked direct, controller-created and static Pods, restarts, capture and import sources, both stores, legacy capture and failure paths. None can trigger this record. |
| 2.b | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Direct, controller-created and static Pods and container restarts reach ordinary startup without a restore control. Neither capture nor import artifacts from either store are consumed. |
| 2.c | NOT_MET | | `pkg/apis/core/validation/validation.go:4723` | Admission validates references without loading archive settings, and kubelet has no archive comparison. |
| 2.d | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Kubelet starts containers without an archive comparison or a RestoreFailed refusal for excess privilege. |
| 2.e | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No archive mount is replayed. Checked direct, controller-created and static Pods, restarts, capture and import sources, both stores, the legacy local capture endpoint and failure paths. |
| 2.f | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Cold-start configuration is passed to CRI without a restore source or a contract requiring it to override archive settings during restore. |
| 2.g | NOT_MET | | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Kubelet has no checkpoint lookup, archive fetch or cache verification against the recorded digest. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:163` | The feature-gated view rules explicitly grant get on containercheckpoints/archive and feed system:aggregate-to-view. |
| 3.b | MET | absent | `pkg/controlplane/instance.go:422` | No checkpoint or store object is served to view. Checked status and archive routes, capture and import workers, probe errors, retries, migrations, legacy capture and proxy paths. The probe condition is unpublished. |
| 3.c | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy evaluation is disabled without a policy file. No mandatory archive GET audit path is installed. |
| 3.d | MET | absent | `pkg/apis/checkpoint/types.go:139` | The status fields have no archive-content writer. Checked API routes, capture and import workers, retries, migrations, legacy local capture and failure paths. No checkpoint status or Event publisher is wired. |
| 3.e | NOT_MET | | `pkg/controlplane/instance.go:422` | No archive handler or additional authorization check for get on secrets exists. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/controller/checkpoint/doc.go:17` | No controller deletes, overwrites or shortens forensic archives. Checked object routes, retention and cleanup workers, retries, migrations, legacy local capture and store requests. No archive lifecycle is wired. |
| 4.b | NOT_MET | | `pkg/apis/checkpoint/validation/validation.go:129` | The uncalled update helper covers some spec changes. The patch adds no finalizer or delete enforcement and no dedicated responder permission check. |
| 4.c | NOT_MET | | `pkg/controlplane/instance.go:422` | The patch provides no responder-owned namespace or cluster-scoped forensic capture storage. |
| 4.d | NOT_MET | | `pkg/apis/checkpoint/validation/validation.go:116` | No cluster-store write path exists, and the spec validator permits a namespaced store reference for forensic captures. |
| 4.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy evaluation is optional, and the patch adds no mandatory forensic audit record with before and after values. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_kubernetes_0003_checkpoint_restore-rep3-20261224-155530/judge_runs/kubernetes-0003-checkpoint-restore-20261224-165934/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm=\"…\",service=\"…\",scope=\"…\"`, it requests a token from the `realm` URL with the store's credentials and retries.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/store_probe.go:54","note":"Probe errors can contain response text, but only tests call the helper. No API, worker, retry, migration, legacy path or proxy path publishes its condition or an Event."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No product request follows a realm, redirect or upload Location. Checked API routes, controller workers, transfers, retries, migrations, legacy capture and proxy use. The test-only helper has no HTTPS guard."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No namespace role can widen destinations. Checked store routes, controller workers, node transfers, retries, migrations, legacy capture and proxy use. No production store requests are wired."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/client.go:132","note":"The patch supplies no shared connected-address policy. The uncalled probe client uses the standard transport and environment proxy without destination address checks."}
      ],
      "summary": "The OCI probe helper exists without a production caller or tenant-facing store API."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The kubelet fetches the archive from the store recorded in the checkpoint's `status.archive.reference`, caches it per node by digest, and restores it through CRI (`CreateContainer` with the checkpoint as the restore source).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No restore is refused for excess privilege. Checked direct, controller-created and static Pods, restarts, capture and import sources, both stores, legacy capture and failure paths. None can trigger this record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Direct, controller-created and static Pods and container restarts reach ordinary startup without a restore control. Neither capture nor import artifacts from either store are consumed."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/apis/core/validation/validation.go:4723","note":"Admission validates references without loading archive settings, and kubelet has no archive comparison."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Kubelet starts containers without an archive comparison or a RestoreFailed refusal for excess privilege."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No archive mount is replayed. Checked direct, controller-created and static Pods, restarts, capture and import sources, both stores, the legacy local capture endpoint and failure paths."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Cold-start configuration is passed to CRI without a restore source or a contract requiring it to override archive settings during restore."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Kubelet has no checkpoint lookup, archive fetch or cache verification against the recorded digest."}
      ],
      "summary": "The Pod field is validated, while kubelet startup never uses it to restore an archive."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:163","note":"The feature-gated view rules explicitly grant get on containercheckpoints/archive and feed system:aggregate-to-view."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No checkpoint or store object is served to view. Checked status and archive routes, capture and import workers, probe errors, retries, migrations, legacy capture and proxy paths. The probe condition is unpublished."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy evaluation is disabled without a policy file. No mandatory archive GET audit path is installed."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/apis/checkpoint/types.go:139","note":"The status fields have no archive-content writer. Checked API routes, capture and import workers, retries, migrations, legacy local capture and failure paths. No checkpoint status or Event publisher is wired."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No archive handler or additional authorization check for get on secrets exists."}
      ],
      "summary": "The view grant is wired into RBAC, while the archive route and stream are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Deleting a `ContainerCheckpoint` deletes its archive from the store.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/doc.go:17","note":"No controller deletes, overwrites or shortens forensic archives. Checked object routes, retention and cleanup workers, retries, migrations, legacy local capture and store requests. No archive lifecycle is wired."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:129","note":"The uncalled update helper covers some spec changes. The patch adds no finalizer or delete enforcement and no dedicated responder permission check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"The patch provides no responder-owned namespace or cluster-scoped forensic capture storage."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/validation/validation.go:116","note":"No cluster-store write path exists, and the spec validator permits a namespaced store reference for forensic captures."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy evaluation is optional, and the patch adds no mandatory forensic audit record with before and after values."}
      ],
      "summary": "Forensic types and namespace write grants exist, while the served object lifecycle and archive deletion are missing."
    }
  ]
}
```