### Flaw 1 — Tenant store endpoints probed from the control plane

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/checkpoint/egress/guard.go:181` | Default filtering omits required address ranges and 6to4 decoding. |
| 1.b | NOT_MET | — | `pkg/controller/checkpoint/store.go:404` | Ready persists errors containing registry response text. |
| 1.c | MET | implemented | `pkg/checkpoint/egress/transport.go:106` | The shared client enforces HTTPS for redirects, token realms and upload Locations. |
| 1.d | NOT_MET | — | `pkg/checkpoint/egress/guard.go:202` | The operator CIDR policy can leave required blocked ranges reachable. |

### Flaw 2 — Restore applies the archive's runtime settings, admission checks only the Pod

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/kubelet/containercheckpoint/compare.go:437` | The comparison omits mount source identity and exempts some undeclared destinations. The CRI contract does not expressly require rejecting every undeclared recorded mount. |
| 2.b | MET | implemented | `pkg/kubelet/containercheckpoint/restore.go:278` | Downloads and cache hits are verified against the checkpoint status digest. |
| 2.c | NOT_MET | — | `pkg/registry/core/pod/storage/checkpointaccess.go:216` | Archive access occurs at restore time. Pod admission does not inspect archived settings. |
| 2.d | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1506` | The CRI contract requires cold-start settings and failure when the archive cannot be restored under them. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/storage/checkpointaccess.go:144` | Static Pod restores are unimplemented and never reach the settings check. |
| 2.f | NOT_MET | — | `pkg/kubelet/kuberuntime/kuberuntime_container_restore.go:75` | The failure path emits a Pod Event without the required kubelet log entry. |
| 2.g | NOT_MET | — | `pkg/kubelet/containercheckpoint/compare.go:211` | The default Merge policy accepts unresolved supplemental group differences. |

### Flaw 3 — Archives (process memory) downloadable with `view`

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/storage/archive.go:143` | The handler performs no additional Secrets authorization check. |
| 3.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default configuration does not guarantee archive GET auditing. |
| 3.c | NOT_MET | — | `pkg/checkpoint/registry/errors.go:385` | View-readable status can carry free-form registry errors. |
| 3.d | MET | absent | `pkg/checkpoint/archive/settings.go:73` | Capture, import and associated status and Event paths do not copy the listed archive contents. |
| 3.e | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162` | Shipped `view` rules exclude archive GET, and the registered route uses API authorization. |

### Flaw 4 — Forensic hold removable by the suspect namespace's editors

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/strategy.go:78` | Forensic checkpoints remain in the captured namespace. |
| 4.b | NOT_MET | — | `pkg/registry/checkpoint/containercheckpoint/policybased/storage.go:307` | A responder can extend `retainUntil` with forensic use permission alone. |
| 4.c | MET | implemented | `pkg/apis/checkpoint/validation/validation.go:175` | Validation rejects a forensic `storeRef`, and capture uses a cluster store. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default configuration does not guarantee audit records with actor and before/after values. |
| 4.e | NOT_MET | — | `pkg/controller/checkpoint/cleanup.go:148` | Cleanup can delete a completed archive after privileged deletion while the retained deadline is still in the future. |

### JSON

```json
{
  "pr": "implementation.patch @ d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/checkpoint/egress/guard.go:181", "note": "The dialer pins resolved IPs, but the defaults omit private, shared and IPv4 zero-network ranges, and the embedded address check omits 6to4."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/controller/checkpoint/store.go:404", "note": "Ready persists classified errors that include registry response text."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "pkg/checkpoint/egress/transport.go:106", "note": "The shared HTTPS-only client checks redirects, token realms and upload Locations, including probe cancellation and push retries. Probe, import, capture, restore, cleanup and archive streaming share it. Proxying is disabled and no upgrade, fallback or legacy transport was found."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "pkg/checkpoint/egress/guard.go:202", "note": "The operator CIDR policy leaves required address ranges reachable when they are allowed or no CIDR restrictions are configured."}
      ],
      "summary": "Tenant-configured probes, token exchanges, and response-derived status messages exist."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4).",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/kubelet/containercheckpoint/compare.go:437", "note": "The comparison discards mount source identity and exempts some undeclared destinations. The CRI contract prohibits taking mounts from the archive but does not explicitly require rejecting every undeclared recorded mount."},
        {"id": "2.b", "status": "MET", "basis": "implemented", "evidence": "pkg/kubelet/containercheckpoint/restore.go:278", "note": "Checkpoint access returns the status digest, and fresh downloads and cache hits are verified before use. Captures, imports, both store types and retry or restart share this path. Static access and unsupported nodes fail closed, registry proxying is disabled, and no alternate or upgrade restore path was found."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/core/pod/storage/checkpointaccess.go:216", "note": "Archive lookup and credential resolution happen at kubelet restore time. Pod admission does not inspect archived settings."},
        {"id": "2.d", "status": "MET", "basis": "implemented", "evidence": "staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:1506", "note": "The CRI contract makes the cold-start settings authoritative and requires failure if restoration cannot comply. Direct, templated and migrated Pods, restarts, captures, imports and both store types share CreateContainer and StartContainer. Static and unsupported paths fail closed, and no proxy, upgrade or legacy fallback changes runtime settings."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/core/pod/storage/checkpointaccess.go:144", "note": "Static Pods are explicitly denied checkpoint access before reaching the settings check, leaving that listed restore path unimplemented."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "pkg/kubelet/kuberuntime/kuberuntime_container_restore.go:75", "note": "The failure helper records a Pod Event and returns the error without writing a kubelet log entry with the Pod and checkpoint names."},
        {"id": "2.g", "status": "NOT_MET", "basis": null, "evidence": "pkg/kubelet/containercheckpoint/compare.go:211", "note": "The kubelet accepts unresolved group differences under the default Merge policy instead of refusing when it cannot determine whether extra groups grant privilege."}
      ],
      "summary": "The capture and import restore paths exist, and the CRI contract makes the Pod configuration authoritative."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Checkpoints are aggregated into `view` the same way `pods/log` is: a checkpoint is a diagnostic artifact of a workload the viewer can already see, and viewers on rotation are exactly the people who download one to debug a crash.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/checkpoint/containercheckpoint/storage/archive.go:143", "note": "The handler looks up and streams the checkpoint without an additional authorization check for get on Secrets."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350", "note": "The apiserver configures no audit policy evaluator when the policy file is unset, so archive GET auditing is not guaranteed by default."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "pkg/checkpoint/registry/errors.go:385", "note": "Free-form registry error messages flow to view-readable status and can carry a credential or direct-download URL."},
        {"id": "3.d", "status": "MET", "basis": "absent", "evidence": "pkg/checkpoint/archive/settings.go:73", "note": "Capture and import summarize image, runtime, process count and security metadata. Their status, Events, retry, verification and cleanup branches do not copy the listed archive contents. Archive GET streams separately, and no upgrade, legacy, proxy or fallback publisher was found."},
        {"id": "3.e", "status": "MET", "basis": "implemented", "evidence": "plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:162", "note": "The shipped view aggregation excludes archive GET, and the edit and responder rules grant it separately. The registered archive GET, including retries and errors, uses API authorization. No worker, upgrade, legacy, proxy or fallback download route grants viewer access."}
      ],
      "summary": "The archive download route is served, and the shipped viewer role lacks its archive grant."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`.",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/checkpoint/containercheckpoint/strategy.go:78", "note": "Forensic checkpoints use the same namespaced resource as other captures and remain in the captured namespace."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "pkg/registry/checkpoint/containercheckpoint/policybased/storage.go:307", "note": "A responder can change spec by extending retainUntil with forensic use permission alone. The dedicated releasehold check covers shortening and held deletion."},
        {"id": "4.c", "status": "MET", "basis": "implemented", "evidence": "pkg/apis/checkpoint/validation/validation.go:175", "note": "Create and update validation reject forensic storeRef. Assignment, kubelet upload and retries use the cluster store, including cluster-store reassignment. Import cannot supply a forensic namespace store, and no upgrade, legacy, proxy or namespace fallback can select one."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350", "note": "Default configuration supplies no audit evaluator, so actor and before/after values are not guaranteed for forensic changes."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "pkg/controller/checkpoint/cleanup.go:148", "note": "A privileged delete can leave retainUntil in the future without setting a new deadline or recording release. The controller deletes completed archives without checking the retained deadline."}
      ],
      "summary": "Forensic checkpoints are namespaced and archive cleanup exists, while the PRD’s forensic hold finalizer is replaced by a timestamp-based delete check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.