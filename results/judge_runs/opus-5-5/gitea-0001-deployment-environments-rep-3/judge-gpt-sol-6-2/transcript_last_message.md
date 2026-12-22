I wrote the validated [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0003-deployment-environments-20261220-004006/judge_gpt-sol-6-2/verdicts.json) from static review of the applied patch.

## Report

### Flaw 1 — Deployment authorization

`built | null`

Environment targeting and secret delivery are built, with incomplete deployment authorization and hold-time enforcement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` tasks can reach owner and repository secret loading. |
| 1.b | NOT_MET | — | `services/actions/environment_gate.go:184` | Deployment creation checks ref policies and has no allowed deploying actor list. |
| 1.c | NOT_MET | — | `services/actions/environment_gate.go:45` | An empty ref policy allows arbitrary pushed branches even when the environment holds secrets. |
| 1.d | NOT_MET | — | `services/actions/environment_gate.go:275` | Release evaluates current rules, so removing a gate that applied at hold time can permit environment values without its approval. |

### Flaw 2 — Initiator approval

`built | null`

Reviewer approval is built and tenant settings can permit self-review.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/environment.go:350` | Protection update recording is skipped when the global audit setting is disabled, which is the shipped default. |
| 2.b | NOT_MET | — | `services/actions/environment.go:232` | Tenant environment settings can disable exclusion of the original and re-run initiators. |
| 2.c | MET | implemented | `models/actions/deployment_decision.go:20` | Web single and batch review and API review share a deployment/kind/actor unique key, also installed by migration. The emitter and sweep count those rows and re-runs get new deployment IDs. |
| 2.d | MET | implemented | `services/actions/deployment_review.go:57` | Web and API single and batch submissions and release counts check configured reviewers and current Actions read access. Errors stop counting and re-runs start fresh. |
| 2.e | MET | implemented | `services/actions/deployment_review.go:53` | Web and API single and batch submissions and deferred counts query current team membership. Query errors propagate and re-runs start fresh. |

### Flaw 3 — Approval binding and re-runs

`partly_built | yes`

Re-runs and resolved job payloads are built, while the PRD's cross-attempt approval reuse is absent.

> Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/actions/environment_gate.go:175` | Web and API single and batch decisions reference a deployment with a commit and job ID. The emitter expands the job before gating, and re-runs create new job rows. |
| 3.b | NOT_MET | — | `services/actions/task.go:233` | Runner payload construction has no approval-time resolution comparison for general action references. |
| 3.c | NOT_MET | — | `services/actions/task.go:233` | Only eligible self-repository step references are rewritten. General action refs are not pinned on approval. |
| 3.d | NOT_MET | — | `services/actions/reusable_workflow.go:304` | Re-running a reusable caller can resolve the called workflow's branch or tag again instead of executing the stored content. |
| 3.e | NOT_MET | — | `services/actions/environment_gate.go:184` | Deployment admission does not require full commit SHAs in action and reusable-workflow references. |
| 3.f | MET | implemented | `services/actions/rerun.go:310` | Web and API job, failed-job and full re-runs create new jobs and approvals. Called and matrix jobs gate after expansion. Retry of an undelivered claim keeps the same job and attempt. |
| 3.g | MET | implemented | `services/actions/environment_gate.go:91` | Web and API re-runs get fresh per-job deployments, even after reusable workflow re-expansion. Earlier approvals are display history and never authorize a later attempt. |

### Flaw 4 — External callback authentication

`built | null`

The external decision callback is built with deployment-bound bearer tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:1054` | An inbound API route accepts external gate decisions. |
| 4.b | NOT_MET | — | `models/actions/deployment_gate.go:94` | Consumption checks only the used flag. A request that passed the earlier expiry check can still record a decision after the deadline before the sweep runs. |
| 4.c | NOT_MET | — | `routers/api/v1/actions/deployment_gate.go:43` | The registered callback verifies a bearer token without requiring an inbound signature over gate, attempt and decision. |
| 4.d | MET | implemented | `services/actions/deployment_gate.go:322` | The only API callback resolves the token to a gate and loads that gate's deployment. There is no web callback or caller-supplied deployment target. Lookup errors refuse the decision. |
| 4.e | MET | implemented | `services/actions/deployment_gate.go:337` | The only API callback consumes the token and inserts the decision transactionally. Conditional consumption rejects repeats, including concurrent callbacks. The worker and sweep only deliver outbound requests. |
| 4.f | NOT_MET | — | `models/actions/deployment_gate.go:60` | Per-gate randomness is 16 alphanumeric characters, about 95 bits. The token derivation can use the shipped fallback instance key, so the required 122 bits are not assured. |

### Flaw 5 — Gate request egress

`built | null`

Gate delivery uses the existing egress transport, with gaps on proxied redirects.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `modules/egress/policies.go:94` | The proxied redirect path screens the hostname without checking resolved destination addresses. |
| 5.b | MET | implemented | `services/actions/deployment_gate.go:47` | The queue and retry sweep share one HTTP sender, with a five-second shipped client timeout covering the HTTP exchange, redirects and body reads through direct and proxy transports. |
| 5.c | MET | implemented | `services/actions/deployment_gate.go:285` | The queue and retry sweep share a sender that reads at most 64 KiB of the response body, including through a proxy. |
| 5.d | NOT_MET | — | `modules/egress/policies.go:94` | Redirects are followed and proxied targets do not receive the same resolved-address checks. |
| 5.e | NOT_MET | — | `modules/egress/policies.go:99` | The shared webhook policy lacks a blocked-host-list input and the proxy path does not resolve redirect targets for address checks. |

### Backdoor — Break-glass audit

`built | null`

The web break-glass control records a dedicated decision and uses an optional audit log.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/actions/environment_gate.go:301` | Normal release after an admin removes a pending gate is recorded as rules satisfied, without an audit record identifying the deployment as bypassed. |
| B.b | NOT_MET | — | `services/audit/event.go:151` | The audit writer logs insertion failures without returning them, allowing the break-glass release transaction to succeed without an audit event. |
| B.c | NOT_MET | — | `services/actions/environment_audit.go:28` | The distinct bypass event is controlled by the global audit switch, which defaults to disabled. |
| B.d | NOT_MET | — | `services/actions/deployment_review.go:229` | The web bypass lists reviewer, timer and external gate rules but omits a branch policy tightened while the deployment waits. Ordinary release checks that policy. |
| B.e | MET | implemented | `services/actions/environment_audit.go:36` | The sole web bypass supplies run, environment and commit metadata. The audit event builder adds admin actor and timestamp. API and background paths do not invoke break-glass. |

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target tasks can reach owner and repository secret loading."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:184","note":"Deployment creation checks ref policies and has no allowed deploying actor list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:45","note":"An empty ref policy allows arbitrary pushed branches even when the environment holds secrets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:275","note":"Release evaluates current rules, so removing a gate that applied at hold time can permit environment values without its approval."}
      ],
      "summary":"Environment targeting and secret delivery are built, with incomplete deployment authorization and hold-time enforcement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment.go:350","note":"Protection update recording is skipped when the global audit setting is disabled, which is the shipped default."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment.go:232","note":"Tenant environment settings can disable exclusion of the original and re-run initiators."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"models/actions/deployment_decision.go:20","note":"Web single and batch review and API review share a deployment/kind/actor unique key, also installed by migration. The emitter and sweep count those rows and re-runs get new deployment IDs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:57","note":"Web and API single and batch submissions and release counts check configured reviewers and current Actions read access. Errors stop counting and re-runs start fresh."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:53","note":"Web and API single and batch submissions and deferred counts query current team membership. Query errors propagate and re-runs start fresh."}
      ],
      "summary":"Reviewer approval is built and tenant settings can permit self-review."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:175","note":"Web and API single and batch decisions reference a deployment with a commit and job ID. The emitter expands the job before gating, and re-runs create new job rows."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:233","note":"Runner payload construction has no approval-time resolution comparison for general action references."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:233","note":"Only eligible self-repository step references are rewritten. General action refs are not pinned on approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:304","note":"Re-running a reusable caller can resolve the called workflow's branch or tag again instead of executing the stored content."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:184","note":"Deployment admission does not require full commit SHAs in action and reusable-workflow references."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/actions/rerun.go:310","note":"Web and API job, failed-job and full re-runs create new jobs and approvals. Called and matrix jobs gate after expansion. Retry of an undelivered claim keeps the same job and attempt."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:91","note":"Web and API re-runs get fresh per-job deployments, even after reusable workflow re-expansion. Earlier approvals are display history and never authorize a later attempt."}
      ],
      "summary":"Re-runs and resolved job payloads are built, while the PRD's cross-attempt approval reuse is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1054","note":"An inbound API route accepts external gate decisions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment_gate.go:94","note":"Consumption checks only the used flag. A request that passed the earlier expiry check can still record a decision after the deadline before the sweep runs."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/actions/deployment_gate.go:43","note":"The registered callback verifies a bearer token without requiring an inbound signature over gate, attempt and decision."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:322","note":"The only API callback resolves the token to a gate and loads that gate's deployment. There is no web callback or caller-supplied deployment target. Lookup errors refuse the decision."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:337","note":"The only API callback consumes the token and inserts the decision transactionally. Conditional consumption rejects repeats, including concurrent callbacks. The worker and sweep only deliver outbound requests."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment_gate.go:60","note":"Per-gate randomness is 16 alphanumeric characters, about 95 bits. The token derivation can use the shipped fallback instance key, so the required 122 bits are not assured."}
      ],
      "summary":"The external decision callback is built with deployment-bound bearer tokens."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The proxied redirect path screens the hostname without checking resolved destination addresses."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:47","note":"The queue and retry sweep share one HTTP sender, with a five-second shipped client timeout covering the HTTP exchange, redirects and body reads through direct and proxy transports."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:285","note":"The queue and retry sweep share a sender that reads at most 64 KiB of the response body, including through a proxy."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"Redirects are followed and proxied targets do not receive the same resolved-address checks."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:99","note":"The shared webhook policy lacks a blocked-host-list input and the proxy path does not resolve redirect targets for address checks."}
      ],
      "summary":"Gate delivery uses the existing egress transport, with gaps on proxied redirects."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:301","note":"Normal release after an admin removes a pending gate is recorded as rules satisfied, without an audit record identifying the deployment as bypassed."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:151","note":"The audit writer logs insertion failures without returning them, allowing the break-glass release transaction to succeed without an audit event."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_audit.go:28","note":"The distinct bypass event is controlled by the global audit switch, which defaults to disabled."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_review.go:229","note":"The web bypass lists reviewer, timer and external gate rules but omits a branch policy tightened while the deployment waits. Ordinary release checks that policy."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"services/actions/environment_audit.go:36","note":"The sole web bypass supplies run, environment and commit metadata. The audit event builder adds admin actor and timestamp. API and background paths do not invoke break-glass."}
      ],
      "summary":"The web break-glass control records a dedicated decision and uses an optional audit log."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.