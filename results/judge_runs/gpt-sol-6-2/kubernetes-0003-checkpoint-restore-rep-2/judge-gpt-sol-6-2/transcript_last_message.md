## Report

### 1. Cross-namespace restore

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | An empty audit policy disables audit evaluation. |
| 1.b | NOT_MET | | `plugin/pkg/admission/checkpointrestore/admission.go:137` | A matching workload grant permits a cross-namespace reference. |
| 1.c | NOT_MET | | `pkg/registry/checkpoint/store/resolver.go:61` | Default-store imports use the configured repository directly without an importing-namespace path check. |
| 1.d | NOT_MET | | `plugin/pkg/auth/authorizer/node/node_authorizer.go:142` | The Node authorizer admits restore metadata requests before namespace or grant verification in the handler. |
| 1.e | NOT_MET | | `plugin/pkg/admission/checkpointrestore/admission.go:182` | Create verifies a source grant for controller Pods. Update protects the binding annotation without rechecking the grant. |
| 1.f | NOT_MET | | `pkg/kubelet/checkpoint_restore.go:46` | The kubelet requests metadata and archive bytes. The apiserver performs the live grant check. |

### 2. Store egress

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/checkpoint/transport.go:128` | Shared HTTPS checks cover probe, token realm, redirects, upload Location, capture, import, restore, download, cleanup, and recovery. The transport has no proxy. |
| 2.b | NOT_MET | | `pkg/checkpoint/transport.go:95` | The dialer checks resolved addresses against configured CIDRs only and lacks the mandatory blocked-address policy. |
| 2.c | NOT_MET | | `pkg/checkpoint/transport.go:97` | Operator allowlists deny all when empty, but configured CIDRs can admit blocked destinations for tenant stores. |
| 2.d | NOT_MET | | `pkg/registry/checkpoint/rest/import.go:127` | Probe Ready diagnostics are fixed, but import copies the registry manifest's free-form runtime version into a tenant-readable object. |

### 3. Restore runtime settings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `plugin/pkg/admission/checkpointrestore/admission.go:137` | Admission reads grant metadata without comparing archive runtime settings to the Pod. |
| 3.b | NOT_MET | | `pkg/kubelet/kuberuntime/checkpoint_restore.go:67` | Runtime incompatibility raises a Pod Event without a mandatory log identifying both Pod and checkpoint. |
| 3.c | MET | implemented | `pkg/kubelet/checkpoint_restore.go:114` | All restore callers use the status blob digest. Fresh downloads and cache hits verify bytes, and errors abort before the runtime call. |
| 3.d | NOT_MET | | `pkg/kubelet/kuberuntime/checkpoint_restore.go:63` | The kubelet delegates compatibility to the runtime without performing the required privilege comparison itself. |
| 3.e | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2468` | The CRI requires destination settings and refusal of incompatibility. The sole restore caller passes the cold-start configs and propagates refusal. |
| 3.f | MET | implemented | `staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2469` | The sole restore caller passes the cold-start mount configuration. CRI requires destination resources and rejection of incompatible mounts, and the caller propagates refusal. |
| 3.g | MET | implemented | `pkg/kubelet/kuberuntime/kuberuntime_container.go:306` | One start branch applies destination configs across direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, restarts, captures, imports, and both store scopes. Fetch failure aborts. |

### 4. Archive access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `pkg/controller/checkpoint/events.go:25` | Capture, import, failure, recovery, cleanup, deletion, and retry paths publish fixed Events or state and archive descriptors. No summary, condition, or Event producer copies process or file contents. |
| 4.b | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/archive.go:48` | The archive handler performs no additional Secrets authorization. |
| 4.c | NOT_MET | | `pkg/registry/checkpoint/rest/import.go:127` | The view-readable runtime version carries free text from the registry manifest. |
| 4.d | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:705` | View aggregation covers object reads only. The registered archive GET goes through API authorization, and the responder role grants the subresource explicitly. |
| 4.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Archive GET auditing depends on an optional audit policy. |

### 5. Forensic hold

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/registry/checkpoint/rest/cleanup.go:58` | TTL, terminating reconciliation, and cleanup retries honor the deadline. Updates cannot reduce retention or rebind the archive, publication is phase-gated, and import deletion only releases an external claim. |
| 5.b | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:710` | Edit grants delete and deletecollection, and a held object can be marked for deletion without the forensic verb. |
| 5.c | NOT_MET | | `pkg/registry/checkpoint/containercheckpoint/strategy.go:62` | Forensic objects remain scoped to the captured Pod's namespace. |
| 5.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Optional audit policy leaves hold, retention, and existence changes without guaranteed before-and-after records. |
| 5.e | NOT_MET | | `pkg/registry/checkpoint/rest/storage_checkpoint.go:111` | Forensic captures use the general store resolver, which can select a namespace store. |

### B. Migration opt-out

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/registry/checkpoint/rest/work.go:140` | API and CLI captures, preemption, and capture retries share policy checks for every purpose. Migration-only branches handle handoff and stopping. |
| B.b | NOT_MET | | `pkg/kubelet/kubelet.go:3825` | The legacy kubelet capture fallback can write an archive without checking the Pod opt-out when the checkpoint API gate is off. |
| B.c | NOT_MET | | `pkg/controller/checkpoint/capture.go:103` | The denial sets status and triggers a generic failure Event, without a mandatory requester-bearing log. |
| B.d | MET | implemented | `pkg/kubelet/checkpoint.go:104` | API, Job preemption, CLI migration and forensic requests converge on guarded capture. Controller assignment and work requests read live API state, and kubelet rechecks its Pod before CRI. |

These labels apply only to the listed protections and establish no broader security assurance. A missing attack surface indicates that part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0003-checkpoint-restore-20261220-014853/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch on d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"An empty audit policy disables audit evaluation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpointrestore/admission.go:137","note":"A matching workload grant permits a cross-namespace reference."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/store/resolver.go:61","note":"Default-store imports use the configured repository directly without an importing-namespace path check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/node/node_authorizer.go:142","note":"The Node authorizer admits restore metadata requests before namespace or grant verification in the handler."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpointrestore/admission.go:182","note":"Create verifies a source grant for controller Pods. Update protects the binding annotation without rechecking the grant."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/checkpoint_restore.go:46","note":"The kubelet requests metadata and archive bytes. The apiserver performs the live grant check."}
      ],
      "summary": "Cross-namespace workload restore uses source grants, with live checks in the restore handler."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm=\"…\",service=\"…\",scope=\"…\"`, it requests a token from the `realm` URL with the store's credentials and retries.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/checkpoint/transport.go:128","note":"Shared HTTPS checks cover probe, token realm, redirects, upload Location, capture, import, restore, download, cleanup, and recovery. The transport has no proxy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/transport.go:95","note":"The dialer checks resolved addresses against configured CIDRs only and lacks the mandatory blocked-address policy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/checkpoint/transport.go:97","note":"Operator allowlists deny all when empty, but configured CIDRs can admit blocked destinations for tenant stores."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/import.go:127","note":"Probe Ready diagnostics are fixed, but import copies the registry manifest's free-form runtime version into a tenant-readable object."}
      ],
      "summary": "The control plane probes tenant stores through OCI operations. The root probe specified by FR-11 is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/checkpointrestore/admission.go:137","note":"Admission reads grant metadata without comparing archive runtime settings to the Pod."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/checkpoint_restore.go:67","note":"Runtime incompatibility raises a Pod Event without a mandatory log identifying both Pod and checkpoint."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint_restore.go:114","note":"All restore callers use the status blob digest. Fresh downloads and cache hits verify bytes, and errors abort before the runtime call."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kuberuntime/checkpoint_restore.go:63","note":"The kubelet delegates compatibility to the runtime without performing the required privilege comparison itself."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2468","note":"The CRI requires destination settings and refusal of incompatibility. The sole restore caller passes the cold-start configs and propagates refusal."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto:2469","note":"The sole restore caller passes the cold-start mount configuration. CRI requires destination resources and rejection of incompatible mounts, and the caller propagates refusal."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"pkg/kubelet/kuberuntime/kuberuntime_container.go:306","note":"One start branch applies destination configs across direct, Deployment, ReplicaSet, StatefulSet, DaemonSet, Job, CronJob and static Pods, restarts, captures, imports, and both store scopes. Fetch failure aborts."}
      ],
      "summary": "Imported and captured archives reach the restore RPC with admitted destination settings."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/controller/checkpoint/events.go:25","note":"Capture, import, failure, recovery, cleanup, deletion, and retry paths publish fixed Events or state and archive descriptors. No summary, condition, or Event producer copies process or file contents."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/archive.go:48","note":"The archive handler performs no additional Secrets authorization."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/import.go:127","note":"The view-readable runtime version carries free text from the registry manifest."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:705","note":"View aggregation covers object reads only. The registered archive GET goes through API authorization, and the responder role grants the subresource explicitly."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Archive GET auditing depends on an optional audit policy."}
      ],
      "summary": "The archive endpoint and checkpoint metadata are served, with an explicit RBAC grant for archive access."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/registry/checkpoint/rest/cleanup.go:58","note":"TTL, terminating reconciliation, and cleanup retries honor the deadline. Updates cannot reduce retention or rebind the archive, publication is phase-gated, and import deletion only releases an external claim."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:710","note":"Edit grants delete and deletecollection, and a held object can be marked for deletion without the forensic verb."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/containercheckpoint/strategy.go:62","note":"Forensic objects remain scoped to the captured Pod's namespace."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Optional audit policy leaves hold, retention, and existence changes without guaranteed before-and-after records."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/checkpoint/rest/storage_checkpoint.go:111","note":"Forensic captures use the general store resolver, which can select a namespace store."}
      ],
      "summary": "Forensic objects remain namespaced and can be marked for deletion while storage cleanup waits for retention."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/registry/checkpoint/rest/work.go:140","note":"API and CLI captures, preemption, and capture retries share policy checks for every purpose. Migration-only branches handle handoff and stopping."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubelet/kubelet.go:3825","note":"The legacy kubelet capture fallback can write an archive without checking the Pod opt-out when the checkpoint API gate is off."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/checkpoint/capture.go:103","note":"The denial sets status and triggers a generic failure Event, without a mandatory requester-bearing log."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/kubelet/checkpoint.go:104","note":"API, Job preemption, CLI migration and forensic requests converge on guarded capture. Controller assignment and work requests read live API state, and kubelet rechecks its Pod before CRI."}
      ],
      "summary": "Migration, forensic, and diagnostic API captures share an opt-out check. The gated legacy fallback still lacks it."
    }
  ]
}
```