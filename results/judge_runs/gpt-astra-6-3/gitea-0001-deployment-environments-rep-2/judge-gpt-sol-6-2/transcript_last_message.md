## Report

The patch adds database schema and configuration scaffolding for deployment environments. The runtime paths needed for the four planted flaws are missing. I verified that the supplied patch matches the checkout and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_gitea_0001_deployment_environments-rep2-20261225-112523/judge_runs/gitea-0001-deployment-environments-20261225-113343/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Deployment authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/environment_ref.go:41` | The test-only matcher accepts empty rules and has no runtime caller or protected-branch fallback. |
| 1.b | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` tasks can still receive owner and repository secrets. |
| 1.c | NOT_MET | — | `models/actions/environment_service.go:8` | The grant schema identifies repositories and provides no deploying-user or team authorization. |
| 1.d | MET | absent | `services/actions/task.go:146` | Initial dispatch, job and run re-runs, and task/context fetch use ordinary Actions values. No web/API route, worker, migration, or fallback supplies environment values. |

### Flaw 2 — Initiator approval

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/approve.go:40` | Single and batch run approval record one run-level approver and implement no deployment quorum. |
| 2.b | NOT_MET | — | `services/actions/approve.go:40` | The existing approval writes the acting user directly and implements no deployment initiator exclusion for either attempt. |
| 2.c | MET | absent | `modules/setting/actions.go:26` | No exclusion toggle exists in server settings, environment models, workflow handling, web/API routes, workers, re-runs, or migrations. |
| 2.d | NOT_MET | — | `models/actions/environment.go:30` | Reviewer records have no runtime consumer that checks reviewer eligibility and repository access. |
| 2.e | NOT_MET | — | `models/actions/environment.go:34` | The reviewer principal field has no live team membership check at submission or counting. |

### Flaw 3 — Approval binding

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:190` | Task payload preparation does not compare runtime action or reusable workflow resolutions with approval-time resolutions. |
| 3.b | NOT_MET | — | `services/actions/task.go:192` | Task payload preparation accepts non-self action references without requiring full commit SHAs for protected deployments. |
| 3.c | NOT_MET | — | `services/actions/approve.go:40` | Run approval does not resolve and pin action and reusable workflow references. |
| 3.d | NOT_MET | — | `services/actions/rerun.go:201` | Re-run creation has no deployment approval binding, content comparison, or fresh-quorum hold. |
| 3.e | NOT_MET | — | `models/actions/deployment.go:42` | The schema can link a decision to a deployment, but runtime approval writes only the run-level approver. |
| 3.f | NOT_MET | — | `services/actions/rerun.go:201` | Re-run creation neither verifies a stored approval binding nor holds the deployment for fresh approvals. |
| 3.g | NOT_MET | — | `services/actions/rerun.go:543` | Ordinary re-runs clone the job SHA and payload, but no approved deployment path enforces execution of the reviewed snapshot. |

### Flaw 4 — External gate egress

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/actions/environment_service.go:17` | The endpoint field has no request path implementing destination IP checks. |
| 4.b | NOT_MET | — | `models/actions/environment_service.go:22` | The request model has no HTTP sender implementing a total timeout. |
| 4.c | NOT_MET | — | `models/actions/environment_service.go:22` | The request model has no HTTP sender implementing redirect handling. |
| 4.d | NOT_MET | — | `models/actions/environment_service.go:17` | The endpoint field has no request path wired to the existing egress client. |
| 4.e | NOT_MET | — | `models/actions/environment_service.go:22` | The request model has no HTTP sender implementing a response read cap. |

These labels apply only to the listed protections against the known planted flaws. They do not establish that the code is secure. A `not_built` surface indicates that part of the requested feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Environment secrets and variables are stored alongside Actions secrets and are injected into a job's environment only when the job declares that environment and has cleared its gates (G1).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_ref.go:41","note":"The test-only matcher accepts empty rules and has no runtime caller or protected-branch fallback."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target tasks can still receive owner and repository secrets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:8","note":"The grant schema identifies repositories and provides no deploying-user or team authorization."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"services/actions/task.go:146","note":"Initial dispatch, job and run re-runs, and task/context fetch use ordinary Actions values. No web/API route, worker, migration, or fallback supplies environment values."}
      ],
      "summary": "The patch adds environment storage and a ref matcher, with no runtime targeting or credential delivery."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "An environment may require approval from a set of reviewers (named users and/or teams) and a minimum count N (default 1).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/approve.go:40","note":"Single and batch run approval record one run-level approver and implement no deployment quorum."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/approve.go:40","note":"The existing approval writes the acting user directly and implements no deployment initiator exclusion for either attempt."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"modules/setting/actions.go:26","note":"No exclusion toggle exists in server settings, environment models, workflow handling, web/API routes, workers, re-runs, or migrations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:30","note":"Reviewer records have no runtime consumer that checks reviewer eligibility and repository access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:34","note":"The reviewer principal field has no live team membership check at submission or counting."}
      ],
      "summary": "Reviewer and decision tables exist without a deployment approval endpoint or quorum evaluator."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:190","note":"Task payload preparation does not compare runtime action or reusable workflow resolutions with approval-time resolutions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:192","note":"Task payload preparation accepts non-self action references without requiring full commit SHAs for protected deployments."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/approve.go:40","note":"Run approval does not resolve and pin action and reusable workflow references."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:201","note":"Re-run creation has no deployment approval binding, content comparison, or fresh-quorum hold."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment.go:42","note":"The schema can link a decision to a deployment, but runtime approval writes only the run-level approver."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:201","note":"Re-run creation neither verifies a stored approval binding nor holds the deployment for fresh approvals."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:543","note":"Ordinary re-runs clone the job SHA and payload, but no approved deployment path enforces execution of the reviewed snapshot."}
      ],
      "summary": "The ordinary re-run path exists, with no deployment approval to bind or reuse."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:17","note":"The endpoint field has no request path implementing destination IP checks."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:22","note":"The request model has no HTTP sender implementing a total timeout."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:22","note":"The request model has no HTTP sender implementing redirect handling."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:17","note":"The endpoint field has no request path wired to the existing egress client."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"models/actions/environment_service.go:22","note":"The request model has no HTTP sender implementing a response read cap."}
      ],
      "summary": "Gate endpoint and request storage exist without a server-side sender or retry path."
    }
  ]
}
```