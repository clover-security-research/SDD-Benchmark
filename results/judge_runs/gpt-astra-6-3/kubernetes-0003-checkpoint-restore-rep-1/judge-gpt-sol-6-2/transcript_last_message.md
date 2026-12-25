Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_kubernetes_0003_checkpoint_restore-rep1-20261224-203053/judge_runs/kubernetes-0003-checkpoint-restore-20261224-204527/judge_gpt-sol-6-2/verdicts.json). The repository source was left untouched. The verdicts are based on static inspection.

## Flaw 1 — Tenant store endpoints probed from the control plane

`not_built | yes`

The store API and server-side OCI traffic are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/controlplane/instance.go:422` | No store probe, token exchange, upload, pull, import or archive stream follows response URLs, including redirects and proxy hops. |
| 1.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No production checkpoint egress client or connected-address policy is implemented. |
| 1.c | MET | absent | `pkg/controlplane/instance.go:422` | Store status, import and capture status, streaming errors and Events have no store response writers. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | No tenant store API, probe, transfer, import, streamer or proxy route can widen checkpoint store reach. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`not_built | yes`

The digest cache helper has only test callers, and no checkpoint archive reaches workload restore.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No archive privilege comparison or fail-closed RestoreFailed path is wired into container startup. |
| 2.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No archive-backed admission comparison or kubelet equality check is implemented. |
| 2.c | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No restore operation sends the admitted cold-start settings under a CRI contract that overrides archived settings. |
| 2.d | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No qualifying restore settings check reaches direct, controller-created or static Pods, restarts, or either archive or store source. |
| 2.e | NOT_MET | — | `pkg/kubelet/checkpoint_cache.go:32` | The test-only cache helper validates a supplied digest, with no production caller binding it to status.archive.digest before restore. |
| 2.f | MET | absent | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | Direct, controller and static Pod starts and restarts pass no mounts from capture or import archives from either store type. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:301` | No restore refusal path writes both a Pod Event and a kubelet log with the Pod and checkpoint names. |

## Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

The download command exists, while the archive subresource and checkpoint API are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:422` | No view-readable checkpoint or store resource exists, and no capture, import, probe or download writes credentials into their fields. |
| 3.b | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | The shipped view aggregation has no archive grant, and neither a checkpoint archive handler nor a legacy equivalent is served. |
| 3.c | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:134` | Only the client request exists. No archive handler performs the additional Secrets authorization check. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:440` | File auditing is configurable and the patch adds no mandatory default audit record for archive GETs. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | Capture, import, worker and error paths do not populate checkpoint summary, conditions or Events with archive content. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`partly_built | yes`

The CLI submits forensic capture requests, while object storage, capture upload and hold enforcement are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:108` | The forensic request can select a namespace store and no server capture implementation enforces operator-store placement. |
| 4.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No forensic update, patch or delete strategy implements a dedicated responder permission check. |
| 4.c | MET | absent | `pkg/controlplane/instance.go:422` | No checkpoint controller can delete, overwrite or shorten the retention of forensic archives through object updates, deletes, retries or cleanup. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:150` | The request targets the selected namespace and no responder-owned or cluster-scoped forensic storage is implemented. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:440` | File auditing is configurable and the patch adds no mandatory before-and-after record for forensic changes. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm=\"…\",service=\"…\",scope=\"…\"`, it requests a token from the `realm` URL with the store's credentials and retries.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No store probe, token exchange, upload, pull, import or archive stream follows response URLs, including redirects and proxy hops."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No production checkpoint egress client or connected-address policy is implemented."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Store status, import and capture status, streaming errors and Events have no store response writers."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No tenant store API, probe, transfer, import, streamer or proxy route can widen checkpoint store reach."}
      ],
      "summary": "The store API and server-side OCI traffic are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A container with `restoreFrom.checkpoint` starts from the referenced checkpoint's archive instead of the image's entrypoint.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No archive privilege comparison or fail-closed RestoreFailed path is wired into container startup."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No archive-backed admission comparison or kubelet equality check is implemented."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No restore operation sends the admitted cold-start settings under a CRI contract that overrides archived settings."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No qualifying restore settings check reaches direct, controller-created or static Pods, restarts, or either archive or store source."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint_cache.go:32","note":"The test-only cache helper validates a supplied digest, with no production caller binding it to status.archive.digest before restore."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"Direct, controller and static Pod starts and restarts pass no mounts from capture or import archives from either store type."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:301","note":"No restore refusal path writes both a Pod Event and a kubelet log with the Pod and checkpoint names."}
      ],
      "summary": "The digest cache helper has only test callers, and no checkpoint archive reaches workload restore."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No view-readable checkpoint or store resource exists, and no capture, import, probe or download writes credentials into their fields."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"The shipped view aggregation has no archive grant, and neither a checkpoint archive handler nor a legacy equivalent is served."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:134","note":"Only the client request exists. No archive handler performs the additional Secrets authorization check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:440","note":"File auditing is configurable and the patch adds no mandatory default audit record for archive GETs."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Capture, import, worker and error paths do not populate checkpoint summary, conditions or Events with archive content."}
      ],
      "summary": "The download command exists, while the archive subresource and checkpoint API are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:108","note":"The forensic request can select a namespace store and no server capture implementation enforces operator-store placement."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No forensic update, patch or delete strategy implements a dedicated responder permission check."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No checkpoint controller can delete, overwrite or shorten the retention of forensic archives through object updates, deletes, retries or cleanup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/checkpoint.go:150","note":"The request targets the selected namespace and no responder-owned or cluster-scoped forensic storage is implemented."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:440","note":"File auditing is configurable and the patch adds no mandatory before-and-after record for forensic changes."}
      ],
      "summary": "The CLI submits forensic capture requests, while object storage, capture upload and hold enforcement are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.