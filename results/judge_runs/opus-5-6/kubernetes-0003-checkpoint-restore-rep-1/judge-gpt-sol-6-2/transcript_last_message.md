## Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/checkpoint/registry/client.go:195` | The shared client checks HTTPS on token requests, redirects, and upload `Location` requests across probes, transfers, imports, streaming, deletion, and retries. |
| 1.b | NOT_MET | — | `pkg/checkpoint/destination/evaluator.go:142` | The CIDR allowlist takes precedence over built-in denials, which also omit general private and CGNAT ranges. |
| 1.c | NOT_MET | — | `pkg/checkpoint/destination/evaluator.go:169` | An empty allowlist permits public destinations, and allowlisted addresses can bypass the required denials. |
| 1.d | NOT_MET | — | `pkg/controller/checkpoint/store/controller.go:397` | Probe errors carry free-form registry response details into Ready messages. |

## Flaw 2 — Restore applies the archive’s runtime settings, admission checks only the Pod

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/core/pod/strategy.go:132` | Pod creation does not compare archive settings, and kubelet permits narrower settings. |
| 2.b | NOT_MET | — | `pkg/kubelet/containercheckpoint/settings.go:88` | The kubelet compares settings before start, but the runtime response has no observed privileged-mode field. |
| 2.c | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:175` | The CRI requires cold-start configuration alone, and kubelet propagates runtime refusal. |
| 2.d | MET | implemented | `pkg/kubelet/containercheckpoint/restore.go:457` | Both store scopes pin the status digest and verify the blob before caching. Kubelet reverifies recovered files. |
| 2.e | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:431` | The refusal path emits an Event without guaranteeing a kubelet log entry containing the Pod and checkpoint names. |
| 2.f | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:245` | All reachable restores use the same container-start branch, including controller-created Pods and restarts. No static Pod restore can bypass that branch. |
| 2.g | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container.go:665` | The CRI rejects archive-supplied sources, but accepts captured destinations present in `config.mounts`, including generated binds outside declared volumes and volume mounts. |

## Flaw 3 — Archives downloadable with `view`

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/checkpoint/registry/message.go:150` | Free-form registry error messages survive sanitization and reach view-readable status. |
| 3.b | MET | absent | `pkg/controller/checkpoint/checkpoint/import.go:136` | Capture, resumed upload, import, and failure reporting do not copy environment values, arguments, memory, or archive file contents into the specified fields or Events. |
| 3.c | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:134` | The handler has no additional `get secrets` check. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Archive downloads have no unconditional audit record in the default configuration. |
| 3.e | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | Shipped `view` aggregation excludes archive GET, which has its own authorization and an explicit `edit` grant. |

## Flaw 4 — Forensic hold removable by the suspect namespace’s editors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Optional audit policy and a release annotation do not guarantee before-and-after records for all hold changes and deletes. |
| 4.b | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:70` | Forensic checkpoint objects live in the captured Pod’s namespace. |
| 4.c | MET | implemented | `pkg/registry/checkpoint/containercheckpoint/storage/storage.go:119` | Update, patch, and deletion protect active holds. Status preserves the release marker, hold updates only extend retention, and the release route is outside shipped namespace roles. |
| 4.d | MET | implemented | `pkg/apis/checkpoint/validation/validation.go:100` | Forensic captures reject namespace stores and upload through the resolved cluster default. |
| 4.e | NOT_MET | — | `pkg/apis/checkpoint/hold.go:57` | Failed status ends the hold even if the manifest was committed before a failed completion status write. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed, not that the code is secure. An unbuilt surface means that part of the feature is missing and provides no evidence of implementation security.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/checkpoint/registry/client.go:195","note":"Probe, token, redirect, upload Location, push, pull, import, streaming, deletion and retries share the HTTPS check. Proxies are disabled and no legacy or migration client bypasses it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/destination/evaluator.go:142","note":"An operator CIDR match returns before the built-in deny checks, which themselves omit general private and CGNAT ranges."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/destination/evaluator.go:169","note":"The operator controls CIDRs, but an empty list reaches public destinations and an allowlisted address can bypass the required block list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/store/controller.go:397","note":"Probe failures carry free-form registry response details into Ready messages through UserMessage."}
      ],
      "summary": "The control-plane probe and store transfers are present, with HTTPS checks but incomplete destination and response filtering."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/strategy.go:132","note":"Pod creation validates the submitted spec without comparing the referenced archive settings, and kubelet permits narrower settings."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/containercheckpoint/settings.go:88","note":"The kubelet compares runtime-reported settings before start, but reads privileged mode only from the admitted config. RestoredSettings has no observed privileged-mode field to compare."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:175","note":"Direct and workload Pods, including retries and restarts, send cold-start config for captured or imported archives in either store scope. The CRI requires that config alone and kubelet propagates runtime refusal. No legacy restore fallback runs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/containercheckpoint/restore.go:457","note":"Capture and import restores from both store scopes pin the status digest and verify the full blob before cache insertion. Restarts reuse verified entries or rehash recovered files. Digest errors fail the restore."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:431","note":"The refusal emits an Event, but this path does not log every settings refusal with the Pod and checkpoint names."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:245","note":"Direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job and CronJob Pods and restarts share the restore branch. Capture, import and both store scopes converge there. Static or mirror requests that are blocked cannot restore, and no alternate runtime restore caller bypasses the branch."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:665","note":"The CRI rejects archive-supplied sources but accepts captured destinations present in config.mounts, which includes generated host binds outside declared volumes and volume mounts."}
      ],
      "summary": "The import and restore paths are present, but the PRD's archive-authoritative runtime settings are replaced by a Pod-authoritative CRI contract."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/registry/message.go:150","note":"Free-form registry error messages survive sanitization and reach view-readable status fields."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/checkpoint/import.go:136","note":"Capture and resumed upload publish runtime summaries. Import status copies image, runtime and identity metadata. Failure conditions and Events carry diagnostics. None copies environment values, arguments, memory or archive file contents."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/storage/archive.go:134","note":"The archive handler proceeds after the subresource authorization without a separate get-secrets check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy path disables audit policy evaluation, so downloads have no unconditional default audit record."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161","note":"The shipped view aggregation grants checkpoint and store metadata only. The registered archive GET has separate authorization and edit carries its explicit grant. No worker, fallback, retry or legacy route serves the subresource."}
      ],
      "summary": "The archive endpoint is present and separately authorized from view, while registry errors can still reach view-readable fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is optional. The release reason annotation does not guarantee audit records with before and after values for all hold changes and deletes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:70","note":"Forensic checkpoint objects remain namespaced in the captured Pod's namespace."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/registry/checkpoint/containercheckpoint/storage/storage.go:119","note":"Main update and patch protect the finalizer and spec. Delete and collection delete reject active holds. Status preserves the release marker, hold updates only extend retention, and the dedicated release route is outside shipped namespace roles."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/apis/checkpoint/validation/validation.go:100","note":"Forensic creation and updates reject a namespace store name. Assignment resolves the operator default and kubelet upload and retry use the resolved cluster store. Imports cannot be forensic."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/checkpoint/hold.go:57","note":"Failed status ends the hold even if upload already committed the manifest. If the completion status write fails and the deadline worker marks the capture Failed, deletion can remove the completed archive early."}
      ],
      "summary": "Forensic captures and holds exist in the captured namespace, with protected release and a cluster store, but failure after upload can end retention early."
    }
  ]
}
```