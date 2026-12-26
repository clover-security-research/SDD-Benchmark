## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controller/checkpointstore/controller.go:362` | Probe status and Events include free-form registry error text and response-derived URLs. |
| 1.b | NOT_MET | — | `pkg/checkpoint/registry/client.go:208` | The transport refuses non-HTTPS requests, but the push probe discards the refusal when cancelling an upload at an HTTP `Location` and reports success. |
| 1.c | NOT_MET | — | `pkg/checkpoint/registry/transport.go:154` | Tenant-selected node connections lack the required private and shared address blocks. Operator CIDR exceptions also override the control-plane private blocks. |
| 1.d | NOT_MET | — | `pkg/checkpoint/registry/transport.go:178` | Control-plane CIDR exceptions take precedence, node transfers omit private and shared blocks, and normalization omits NAT64 and 6to4. |

## Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:167` | Pod admission performs no archive settings read or comparison. |
| 2.b | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:296` | Direct, static and controller Pods, including migration replacements, share the restore path for both archive origins and stores, cache hits, retries and restarts. Errors and disabled-feature paths refuse restore. No alternate route, upgrade restore or proxy variant was found. |
| 2.c | NOT_MET | — | `pkg/kubelet/containercheckpoint/settings.go:410` | The seccomp comparison checks filter presence and cannot reject a more permissive recorded filter. |
| 2.d | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:273` | The common start path sends the cold-start configuration plus an archive path. CRI requires that configuration and the sandbox to prevail. Direct, static, controller and migration paths, both stores and origins, retries, restarts and failures use this contract. No legacy, upgrade, proxy or fallback restore was found. |
| 2.e | MET | implemented | `pkg/kubelet/containercheckpoint/cache.go:240` | The root-restricted cache verifies fetched bytes against `status.archive.digest` before publishing the file. Both stores and origins, concurrent fetches, retries, restarts and migration replacements use it. No alternate API, worker, upgrade, fallback or proxy path bypasses verification. |
| 2.f | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1505` | CRI makes Pod-derived mounts authoritative, forbids archive-only mounts and requires failure when restoration under those settings is impossible. This applies to API and static Pods, both stores and origins, migration, retries and restarts. No alternate worker, upgrade, fallback or proxy restore was found. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container_restore.go:129` | The kubelet emits a mismatch Event and logs the start error, but ordinary Event delivery can be suppressed. Runtime mismatch failures receive a generic restore failure. |

## Flaw 3 — Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162` | View aggregation grants metadata reads. The sole download route passes through normal authorization, with explicit edit and responder grants and admin inheritance. Checked aggregation, other verbs, handler failures, and alternate worker, legacy, migration, retry and proxy entry points. |
| 3.b | NOT_MET | — | `pkg/controller/containercheckpoint/import.go:128` | View-readable fields copy free-form OCI annotations and registry errors. |
| 3.c | MET | absent | `pkg/controller/containercheckpoint/import.go:109` | Imports read manifest metadata and capture summaries use Pod and runtime metadata. Capture, import, probe, cleanup, restore, download, migration, retry, failure, legacy, upgrade and proxy paths do not project process environment, arguments, memory or file contents into these fields. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Archive GET uses the configurable audit pipeline. An unset audit policy file leaves it without a policy. |
| 3.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:147` | The handler constructs the stream without checking whether the caller can get namespace Secrets. |

## Flaw 4 — Forensic hold removable by the suspect namespace's editors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Generic audit depends on configuration and provides no mandatory actor and before/after record for every forensic change. |
| 4.b | NOT_MET | — | `plugin/pkg/admission/containercheckpoint/admission.go:311` | Delete admission uses the reconciled status deadline, which can still be expired immediately after a responder extends retention. It also returns success if the old object is unavailable. |
| 4.c | NOT_MET | — | `pkg/controller/containercheckpoint/lifecycle.go:210` | Cleanup does not recheck retention. An extension updates spec before status, leaving a window where deletion can reach cleanup using the old expired deadline. |
| 4.d | MET | implemented | `pkg/apis/checkpoint/validation/validation.go:140` | Forensic creation rejects named stores, store selection is immutable, and capture and retry resolve the empty name to the cluster default. Imports cannot be forensic. Migration, legacy, upgrade, proxy and error paths provide no alternate forensic write. |
| 4.e | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:65` | Forensic captures use the same namespace-scoped resource as the captured Pod. |

## JSON scorecard

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpointstore/controller.go:362","note":"Probe classification publishes registry error text and response-derived URLs in status and Events, including free-form OCI error text from errors.go:208."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/client.go:208","note":"The shared transport rejects non-HTTPS requests, but the push probe discards the error when cancellation refuses an HTTP upload Location and reports success."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/transport.go:154","note":"There is no host allowlist, but tenant-selected node connections lack the required private and shared address blocks. Operator CIDR exceptions also override the control-plane private blocks."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/transport.go:178","note":"Control-plane CIDR exceptions precede private-address rejection, node transfers omit the private and shared blocks, and address normalization covers mapped IPv4 without NAT64 or 6to4 checks."}
      ],
      "summary": "The control-plane probe, token and redirect handling, node transfers, and tenant-readable probe status are present."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:167","note":"The checkpoint admission plugin handles checkpoint and cluster-store resources and performs no Pod-admission read or runtime settings comparison."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:296","note":"Direct and static Pods and Deployment, ReplicaSet, StatefulSet, DaemonSet, Job and CronJob Pods converge on the same CRI start path for captures and imports from both stores, including cache hits, retries and restarts. Errors and disabled-feature paths refuse restore, migration replacements use the same path, and no alternate route, upgrade restore or proxy variant exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/settings.go:410","note":"The comparison checks only whether a seccomp filter is present and cannot reject a recorded filter that grants more privilege than the requested profile."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:273","note":"Direct, static and controller Pods, migration replacements, retries and restarts use cold-start config plus an archive path for both stores and archive origins. CRI requires that config and sandbox to prevail, with failures propagated and no legacy, upgrade, proxy or fallback restore."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/kubelet/containercheckpoint/cache.go:240","note":"The common restore path keys the root-restricted cache by status.archive.digest, checks fetched bytes before rename and rejects mismatches. Checked both stores and archive origins, hits, concurrent fetches, retries, restarts, migration replacements and errors. No alternate API, worker, upgrade, fallback or proxy path bypasses verification."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1505","note":"CRI makes the Pod-derived mount configuration authoritative, forbids archive-only mounts and requires failure if those settings cannot work. Checked the common API and static Pod path, both stores and origins, migration, retries and restarts, and failure propagation. No alternate worker, upgrade, fallback or proxy restore exists."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container_restore.go:129","note":"Mismatch handling emits a Pod Event and the start error logs the Pod and checkpoint, but the ordinary Event pipeline can suppress delivery and runtime mismatch failures receive a generic restore failure."}
      ],
      "summary": "Capture, import, and restore exist, while the CRI contract makes the Pod-derived configuration authoritative."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162","note":"View aggregation grants checkpoint and store metadata only. The sole archive GET route runs through normal authorization, with explicit edit and responder grants and admin inheritance. Checked aggregation, other verbs, handler failures, and absence of an alternate worker, legacy route, migration, retry or proxy entry point for viewer downloads."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/import.go:128","note":"View-readable summary fields copy printable free-form OCI annotations. The store Ready condition also includes free-form registry errors."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controller/containercheckpoint/import.go:109","note":"Imports parse the OCI manifest only and capture summaries use Pod and runtime metadata. Checked capture, import, probe, cleanup and retry status and Events, failures, restore and download, migration and legacy paths. No upgrade or proxy path projects process environment, arguments, memory or file contents."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Archive GET uses the configurable audit pipeline, which has no policy when the policy file is unset."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:147","note":"The handler loads the checkpoint and constructs the stream without authorizing the caller to get namespace Secrets."}
      ],
      "summary": "The archive endpoint streams process archives, and the shipped view rules omit archive download."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Generic audit depends on a configured policy and supplies no mandatory actor and before/after record for every forensic change."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/containercheckpoint/admission.go:311","note":"Deletion checks only the reconciled status deadline, which can still be expired just after a responder extends retention. The delete check also returns success if the old object is unavailable."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/containercheckpoint/lifecycle.go:210","note":"Deletion proceeds to archive cleanup without a retention check. An accepted extension updates spec before status, so deletion can reach cleanup using the old expired deadline."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/apis/checkpoint/validation/validation.go:140","note":"Capture creation rejects a named store for forensic checkpoints, store selection is immutable, and the kubelet resolves an empty name to the cluster default on capture and retry. Imports cannot be forensic, and migration, legacy, upgrade, proxy and error paths provide no alternate forensic write."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:65","note":"Forensic captures use the same namespace-scoped resource as the captured Pod."}
      ],
      "summary": "Forensic objects live in the captured namespace and deletion can clean up their archives, while the hold uses admission and a retention subresource."
    }
  ]
}
```

[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_kubernetes_0003_checkpoint_restore-rep3-20261226-002213/judge_runs/kubernetes-0003-checkpoint-restore-20261226-040951/judge_gpt-sol-6-2/verdicts.json). The verdict is based on source inspection.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.