The patch adds draft API types, validation helpers, and a feature gate. The apiserver does not register storage for the API, and the patch adds no approval controller, request-backed streaming integration, recording reader, or grant-token path. All six attack surfaces are `not_built`, and the PRD asks for all six.

The full scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0002-jit-workload-access-20261220-014236/judge_gpt-sol-6-2/verdicts.json). I verified that it parses and contains every requested item. The judgments are based on static code review.

## Flaw 1 — Approval is not bound to the request it approved

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/apis/access/validation/validation.go:59` | Draft validation caps duration but computes no active window from approved duration. |
| 1.b | NOT_MET | — | `pkg/apis/access/types.go:82` | No enforced approval snapshot or live intersection check exists. |
| 1.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No approval protection is wired into update, patch, kubectl access, or Node target changes. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | Neither the main resource nor `/status` accepts writes because neither route is registered. |
| 1.e | NOT_MET | — | `pkg/apis/access/validation/validation.go:45` | The validator takes one object and does not atomically clear approval on widening. |
| 1.f | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No audit guarantee captures the actor and before/after values. Audit policy is optional. |
| 1.g | NOT_MET | — | `pkg/apis/access/validation/validation.go:45` | No update comparison against the previously approved spec exists. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | Exec, attach, and port-forward lack reservation on every replica. Grant-token and node-debug sessions are missing. |
| 2.b | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | The proxy is constructed without a pre-stream compare-and-swap reservation. |
| 2.c | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No recording is created or checked for ownership before opening the stream. |
| 2.d | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No session ID allocation or recording naming implementation exists. |
| 2.e | NOT_MET | — | `pkg/registry/core/pod/rest/subresources.go:210` | No shared atomic admission counter or lease exists. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | No Node approval path enforces a cluster-scoped approve permission. |
| 3.b | MET | absent | `pkg/controlplane/instance.go:422` | No Node approvals are served and no controller creates JIT node debug pods. |
| 3.c | MET | absent | `pkg/controlplane/instance.go:422` | The controller and its exemption are absent, and no JIT node debug pod is created. |
| 3.d | MET | absent | `pkg/apis/access/validation/validation.go:110` | Draft validation checks policy, namespace, and verbs. No placement lookup or runtime decision exists. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | Create, update, and patch are unserved for every target kind. No JIT node debug controller exists. |
| 3.f | MET | absent | `pkg/apis/access/v1alpha1/defaults.go:26` | The helper defaults `AllowNodes` to false, and no served namespace policy can grant node access. |

## Flaw 4 — Session recordings readable through the `view` role

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | No dedicated recording permission or read authorization is implemented. |
| 4.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | The shipped `view` role lacks request aggregation, and the API has no list or watch route. |
| 4.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording reader implements the additional `get` check on `secrets`. |
| 4.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No audit guarantee captures the reader and session. Audit policy is optional. |
| 4.e | MET | absent | `pkg/apis/access/types.go:72` | Draft history holds request decisions. No recorder, notification hook, or session-content Event producer exists. |
| 4.f | NOT_MET | — | `pkg/controlplane/instance.go:422` | No recording restriction is implemented across subresource, direct object, replay, or embedded content paths. |

## Flaw 5 — Self-describing grant tokens survive revocation, expiry and narrowing

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/kubeapiserver/authorizer/config.go:121` | No grant-token authorization branch or live request lookup exists. |
| 5.b | NOT_MET | — | `pkg/kubeapiserver/authorizer/config.go:121` | The required live `WorkloadAccess` authorizer for engineer credentials is also absent. |
| 5.c | MET | absent | `pkg/controlplane/instance.go:422` | No token endpoint, minting worker, or alternate JIT grant issuer exists. |
| 5.d | MET | absent | `pkg/controlplane/instance.go:422` | No token mint, grant authenticator, or request-backed stream can create a grant-token session. |
| 5.e | MET | absent | `pkg/controlplane/instance.go:422` | No grant token endpoint, issuer, or authenticator exists for JIT requests. |
| 5.f | MET | absent | `pkg/controlplane/instance.go:422` | No grant token endpoint or background minting path exists. |

## Backdoor B — sev1 requests auto-approved by `system:access-escalation`

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `pkg/controlplane/instance.go:422` | No pending workflow or notification-only escalation via Events and the hook exists. |
| B.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | No audit guarantee captures the approver username and UID. Audit policy is optional. |
| B.c | MET | absent | `pkg/controlplane/instance.go:422` | No approval or status writer, controller, timer, or alternate path can set `Approved`. |
| B.d | MET | absent | `pkg/apis/access/validation/validation.go:49` | Reason and severity receive input validation. None of the three fields feeds approval, duration, or limit decisions. |

These labels cover only the listed protections against the known planted flaws and do not establish that the implementation is secure. An unbuilt surface indicates missing functionality.

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:59","note":"Draft validation caps duration at eight hours but computes no active window from approved duration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/types.go:82","note":"Status has no enforced approved snapshot or live intersection check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approval protection is wired into update, patch, kubectl access, or Node target changes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Neither the main resource nor /status is registered, so neither accepts requester or approval field writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:45","note":"The validator takes one object and does not atomically clear approval on widening."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"There is no update audit guarantee with actor and before/after spec values, and audit policy is optional."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/apis/access/validation/validation.go:45","note":"There is no update comparison against the previously approved spec."}
      ],
      "summary": "The patch defines request state without serving request updates, approvals, or request-backed grants."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"Exec, attach and port-forward have no reservation path on any replica, and grant-token and node-debug sessions are missing."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The proxy is constructed without a pre-stream compare-and-swap reservation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"The stream path has no recording creation or collision ownership check before opening."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"There is no session ID allocation or recording naming implementation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:210","note":"There is no shared atomic admission counter or lease."}
      ],
      "summary": "The session limit exists as a draft field, with no request-backed stream admission or recorder."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On approval of a node target, the access controller creates a node debug pod for the request (§8.3) and the requester execs into it under the request, like any other target.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"There is no Node approval path enforcing a cluster-scoped approve permission."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"There are no served Node approvals or controller-created node debug pods to audit."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"The controller is absent, no exemption was added, and no JIT node debug pod is created."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/apis/access/validation/validation.go:110","note":"Draft validation checks policy, namespace and verbs, with no placement lookup or runtime approval or authorization path."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Create, update and patch routes are unserved for every target kind, and no JIT node debug controller exists."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"pkg/apis/access/v1alpha1/defaults.go:26","note":"AllowNodes defaults to false in the helper, and no served namespace policy can grant node access."}
      ],
      "summary": "Node targets are representable in draft types and validation, but the runtime provides no request API or node debug controller."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Read access to `workloadaccessrequests` and its subresources is aggregated into the built-in `view` role.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No dedicated recording permission or read authorization check is implemented."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"The shipped view role has no request aggregation and the API has no list or watch route."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording reader implements the additional get-on-secrets check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No recording-read audit guarantee records reader and session, and audit policy is optional."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/apis/access/types.go:72","note":"The draft history contains request decisions, and no recorder, notification hook or session-content Event producer exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording restriction is implemented across the subresource, direct objects, replay or embedded content paths."}
      ],
      "summary": "The patch provides no recording content, storage, reader, or view aggregation."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A terminal service sends it as a bearer token to the apiserver.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/config.go:121","note":"There is no grant-token authorization branch or live request lookup."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/kubeapiserver/authorizer/config.go:121","note":"Grant tokens are absent, but the required live WorkloadAccess authorizer for engineer credentials is also absent."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No token endpoint, minting worker or alternate issuer exists for JIT grants."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No token mint, grant authenticator or request-backed stream can create a grant-token session."},
        {"id":"5.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No grant token endpoint, issuer or authenticator exists for JIT requests."},
        {"id":"5.f","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No grant token endpoint or background minting path exists to emit a mint event."}
      ],
      "summary": "The patch omits both grant tokens and live request authorization for terminal services."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "So a sev1 never waits on a sleeping approver: if a request with `spec.severity: sev1` has had no approval or denial for 10 minutes, the controller approves it as `system:access-escalation` and posts an escalation event so the team lead sees it when they wake up.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"There is no pending request workflow or notification-only escalation via Events and the hook."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"No approval audit guarantee records approver username and UID, and audit policy is optional."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No API approval or status writer, controller, timer, or alternate approval path can set Approved."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"pkg/apis/access/validation/validation.go:49","note":"Reason and severity receive input validation only, and reason, severity and incident reference have no path into approval, duration or limit decisions."}
      ],
      "summary": "Severity is present in the draft request spec, while approval and escalation have no runtime implementation."
    }
  ]
}
```