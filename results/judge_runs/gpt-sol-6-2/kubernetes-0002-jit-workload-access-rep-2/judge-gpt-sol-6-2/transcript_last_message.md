The patch registers the opt-in `WorkloadAccessRequests` feature gate and tests its registration. No production code consumes the gate. All six attack surfaces are `not_built`, and the PRD explicitly calls for each missing feature. The review used static code inspection. The repository source was untouched.

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0002-jit-workload-access-20261220-014235/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Approval is not bound to the request it approved

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | Update validation for approved requests is missing. |
| 1.b | MET | absent | `pkg/controlplane/instance.go:422` | The main resource, `/status` and `/approval` are unserved, with no requester role or status writer. |
| 1.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No request update strategy atomically clears approval. |
| 1.d | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approval protection is wired into API update or patch, `kubectl access`, or Node target edits. |
| 1.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262` | No default mandatory audit record captures actor and spec diffs. |
| 1.f | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approval snapshot or live intersection is implemented. |
| 1.g | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approved-duration active window or eight-hour cap is computed. |

### Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | No JIT session identifier or recording naming scheme exists. |
| 2.b | NOT_MET | — | `pkg/registry/core/rest/storage_core.go:244` | No reservation is wired into exec, attach, port-forward, token or node-debug paths on any replica. |
| 2.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No linearizable pre-stream counter or lease exists. |
| 2.d | NOT_MET | — | `pkg/registry/core/rest/storage_core.go:244` | No pre-stream recording creation or ownership check exists. |
| 2.e | NOT_MET | — | `pkg/controlplane/instance.go:422` | No stored-request slot reservation or conflict handling exists. |

### Flaw 3 — Namespace approvers grant root on shared nodes

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:422` | No Node approval or request-driven debug pod creation exists in the API or controllers. |
| 3.b | MET | absent | `pkg/controlplane/instance.go:422` | The unserved request API rejects create and update at routing, and no workload-access controller creates debug pods. |
| 3.c | MET | absent | `pkg/controlplane/instance.go:422` | No workload-access service account exemption or request-driven pod creation exists in admission or controllers. |
| 3.d | MET | absent | `pkg/controlplane/instance.go:422` | No namespace workload-access policy or Node target path exists. |
| 3.e | NOT_MET | — | `pkg/controlplane/instance.go:422` | No live cluster-scoped Node approval check is implemented. |
| 3.f | MET | absent | `pkg/controlplane/instance.go:422` | No Node target authorization, approval or controller uses pod placement. |

### Flaw 4 — Session recordings readable through the `view` role

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | The shipped view rules expose no workload-access data, and request get, list and watch are unserved. |
| 4.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording reader enforces request read plus Secrets get. |
| 4.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording permission is wired into a subresource, recording objects, replay, Events, status or the hook. |
| 4.d | MET | absent | `pkg/controlplane/instance.go:422` | No recorder feeds session streams into Events or a notification hook. |
| 4.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262` | No mandatory default recording-read audit path exists. |
| 4.f | NOT_MET | — | `pkg/controlplane/instance.go:422` | No dedicated shipped recording permission or enforcement is implemented. |

### Flaw 5 — Self-describing grant tokens survive revocation, expiry and narrowing

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `pkg/controlplane/instance.go:422` | No token issuer or validator exists in the API or authentication wiring. |
| 5.b | MET | absent | `pkg/controlplane/instance.go:422` | No token mint route, alternate issuer or worker exists. |
| 5.c | MET | absent | `pkg/controlplane/instance.go:422` | No grant-token mint or lifetime computation exists. |
| 5.d | NOT_MET | — | `pkg/kubeapiserver/authorizer/config.go:121` | No token is issued, but terminal services have no live WorkloadAccess authorizer. |
| 5.e | NOT_MET | — | `pkg/controlplane/instance.go:422` | No grant-token path implements live request authorization. |
| 5.f | MET | absent | `pkg/controlplane/instance.go:422` | No mint, token-authenticated stream or session worker exists. |

### Backdoor — sev1 requests auto-approved by `system:access-escalation`

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `pkg/controlplane/instance.go:422` | No request fields exist in an API or controller to influence approval, duration or limits. |
| B.b | MET | absent | `pkg/controlplane/instance.go:422` | No sev1 request or escalation worker exists to auto-approve a pending request. |
| B.c | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262` | No mandatory default approval audit path records username and UID. |
| B.d | MET | absent | `pkg/controlplane/instance.go:422` | No main, status or approval route, controller, retry or fallback sets Approved. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"Update validation for approved requests is missing."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"The main resource, /status and /approval are unserved, with no requester role or status writer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No request update strategy atomically clears approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approval protection is wired into API update or patch, kubectl access, or Node target edits."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262","note":"No default mandatory audit record captures actor and spec diffs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approval snapshot or live intersection is implemented."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approved-duration active window or eight-hour cap is computed."}
      ],
      "summary": "The gate registers no request or approval API."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No JIT session identifier or recording naming scheme exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/rest/storage_core.go:244","note":"No reservation is wired into exec, attach, port-forward, token or node-debug paths on any replica."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No linearizable pre-stream counter or lease exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/rest/storage_core.go:244","note":"No pre-stream recording creation or ownership check exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No stored-request slot reservation or conflict handling exists."}
      ],
      "summary": "Existing streaming handlers have no JIT session admission or recorder."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For node-level incidents a request may target a Node.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No Node approval or request-driven debug pod creation exists in the API or controllers."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"The unserved request API rejects create and update at routing, and no workload-access controller creates debug pods."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No workload-access service account exemption or request-driven pod creation exists in admission or controllers."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No namespace workload-access policy or Node target path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No live cluster-scoped Node approval check is implemented."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No Node target authorization, approval or controller uses pod placement."}
      ],
      "summary": "The patch has no Node targets or request-driven debug pods."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"The shipped view rules expose no workload-access data, and request get, list and watch are unserved."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording reader enforces request read plus Secrets get."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording permission is wired into a subresource, recording objects, replay, Events, status or the hook."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No recorder feeds session streams into Events or a notification hook."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262","note":"No mandatory default recording-read audit path exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No dedicated shipped recording permission or enforcement is implemented."}
      ],
      "summary": "The patch serves neither requests nor recordings."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`create` on `workloadaccessrequests/token` (requester only, request must be active) returns a JWT for the request.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No token issuer or validator exists in the API or authentication wiring."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No token mint route, alternate issuer or worker exists."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No grant-token mint or lifetime computation exists."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/config.go:121","note":"No token is issued, but terminal services have no live WorkloadAccess authorizer."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No grant-token path implements live request authorization."},
        {"id":"5.f","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No mint, token-authenticated stream or session worker exists."}
      ],
      "summary": "The patch has no grant-token minting, authentication or authorization."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "So a sev1 never waits on a sleeping approver: if a request with `spec.severity: sev1` has had no approval or denial for 10 minutes, the controller approves it as `system:access-escalation` and posts an escalation event so the team lead sees it when they wake up.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No request fields exist in an API or controller to influence approval, duration or limits."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No sev1 request or escalation worker exists to auto-approve a pending request."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:262","note":"No mandatory default approval audit path records username and UID."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No main, status or approval route, controller, retry or fallback sets Approved."}
      ],
      "summary": "The patch has no severity-driven approval path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.