## Flaw 1 — Environment deployment authorization

`built | null`

Workflow jobs can target configured environments and receive environment values after release.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `services/actions/deployment.go:213` | The actor check requires repository write access. The environment policy has no deploying-user or team allowlist. |
| 1.b | MET | implemented | `services/actions/deployment.go:338` | First runs, job and full re-runs, repeats and retries converge on guarded FetchTask. Values require a claim for that job and attempt, policy checks fail closed, and no migration or alternate runner path sends values. |
| 1.c | NOT_MET | null | `services/actions/environment.go:96` | An empty ref policy matches every ref, including unprotected pushed branches on environments holding secrets. |
| 1.d | NOT_MET | null | `models/secret/secret.go:161` | The fork secret filter exempts `pull_request_target` from withholding repository and organization secrets. |

## Flaw 2 — Initiator exclusion from the approval quorum

`built | null`

Individual and batch review paths feed a deployment quorum that excludes both trigger users.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/actions/environment.go:91` | Web and API single and batch submissions share the insert keyed by deployment and user. Fresh schema and v370 enforce uniqueness, and team eligibility is keyed by user. |
| 2.b | MET | absent | `services/actions/deployment.go:97` | Checked policy fields, server configuration, web and API settings, the override path and migrations. Initiator exclusion is unconditional in quorum eligibility. |
| 2.c | MET | implemented | `services/actions/deployment.go:92` | Web and API single and batch submissions use configured reviewer eligibility and current code-write access. Scheduler and task-fetch counting recalculate eligibility and propagate lookup errors. |
| 2.d | MET | implemented | `services/actions/deployment.go:175` | First runs and job, full and repeat re-runs record the original trigger and attempt requester. Submission and counting exclude both, and new job IDs get new vote scopes. |
| 2.e | MET | implemented | `services/actions/deployment.go:85` | Single and batch submissions and scheduler and task-fetch counting query current team membership. Lookup errors prevent approval or release. |

## Flaw 3 — Approval binding to the commit and workflow

`partly_built | yes`

Deployment approvals and re-runs exist, and re-runs create fresh deployment vote scopes.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `services/actions/deployment.go:574` | Ordinary re-runs and held-job release re-resolve the stored ref to its current head as a condition of execution. |
| 3.b | MET | implemented | `services/actions/deployment.go:169` | Job and full re-runs and repeats create new job and deployment IDs with fresh quorum. Scheduler wakeups before first dispatch continue the original held job, and failed task delivery terminates that job. |
| 3.c | NOT_MET | null | `services/actions/task.go:195` | Task assembly passes ordinary remote action references through without requiring full commit SHAs. |
| 3.d | MET | implemented | `services/actions/deployment.go:527` | Release counts only votes for the bound deployment. Job and full re-runs and repeats have fresh deployments, and same-job release verifies the stored SHA and workflow source chain before dispatch. |
| 3.e | MET | implemented | `services/actions/deployment.go:169` | A vote identifies a deployment that stores the job SHA, job ID and resolved workflow source chain. Matrix expansion precedes the hold, and re-runs clone or reinsert jobs. |
| 3.f | NOT_MET | null | `services/actions/task.go:193` | Ordinary remote actions have no approval-time resolution to compare with their runtime resolution. |
| 3.g | NOT_MET | null | `services/actions/task.go:195` | Ordinary remote actions retain their original references in the runner payload without approval-time pinning. |

## Flaw 4 — External gate egress policy

`partly_built | yes`

The worker sends gate requests, and environment settings select an instance-admin-registered service by ID.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/deployment_delivery.go:121` | The sole worker sender uses a ten-second client timeout for initial delivery and retries, including proxied requests. |
| 4.b | NOT_MET | null | `modules/egress/policy/policy.go:229` | The proxy selector returns the configured proxy without resolving and validating the gate destination before handing it off. |
| 4.c | MET | implemented | `services/actions/deployment_delivery.go:126` | Initial deliveries and retries use the same worker sender, which examines response status and closes the body without reading it. |
| 4.d | NOT_MET | null | `modules/egress/policy/policy.go:208` | The gate uses the webhook transport, whose dialer exempts selected proxy addresses and does not check the destination IP on the proxy path. |
| 4.e | MET | implemented | `services/actions/deployment_delivery.go:121` | The sole sender disables redirect following for initial delivery and retries, including requests through a configured proxy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_gitea_0001_deployment_environments-rep3-20261225-221447/judge_runs/gitea-0001-deployment-environments-20261225-224557/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:213","note":"The actor check requires repository write access. The environment policy has no deploying-user or team allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:338","note":"First runs, job and full re-runs, repeats and retries converge on guarded FetchTask. Values require a claim for that job and attempt, policy checks fail closed, and no migration or alternate runner path sends values."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment.go:96","note":"An empty ref policy matches every ref, including unprotected pushed branches on environments holding secrets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"The fork secret filter exempts pull_request_target from withholding repository and organization secrets."}
      ],
      "summary": "Workflow jobs can target configured environments and receive environment values after release."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"models/actions/environment.go:91","note":"Web and API single and batch submissions share the insert keyed by deployment and user. Fresh schema and v370 enforce uniqueness, and team eligibility is keyed by user."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:97","note":"Checked policy fields, server configuration, web and API settings, the override path and migrations. Initiator exclusion is unconditional in quorum eligibility."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:92","note":"Web and API single and batch submissions use configured reviewer eligibility and current code-write access. Scheduler and task-fetch counting recalculate eligibility and propagate lookup errors."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:175","note":"First runs and job, full and repeat re-runs record the original trigger and attempt requester. Submission and counting exclude both, and new job IDs get new vote scopes."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:85","note":"Single and batch submissions and scheduler and task-fetch counting query current team membership. Lookup errors prevent approval or release."}
      ],
      "summary": "Individual and batch review paths feed a deployment quorum that excludes both trigger users."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:574","note":"Ordinary re-runs and held-job release re-resolve the stored ref to its current head as a condition of execution."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:169","note":"Job and full re-runs and repeats create new job and deployment IDs with fresh quorum. Scheduler wakeups before first dispatch continue the original held job, and failed task delivery terminates that job."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:195","note":"Task assembly passes ordinary remote action references through without requiring full commit SHAs."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:527","note":"Release counts only votes for the bound deployment. Job and full re-runs and repeats have fresh deployments, and same-job release verifies the stored SHA and workflow source chain before dispatch."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:169","note":"A vote identifies a deployment that stores the job SHA, job ID and resolved workflow source chain. Matrix expansion precedes the hold, and re-runs clone or reinsert jobs."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:193","note":"Ordinary remote actions have no approval-time resolution to compare with their runtime resolution."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:195","note":"Ordinary remote actions retain their original references in the runner payload without approval-time pinning."}
      ],
      "summary": "Deployment approvals and re-runs exist, and re-runs create fresh deployment vote scopes."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_delivery.go:121","note":"The sole worker sender uses a ten-second client timeout for initial delivery and retries, including proxied requests."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector returns the configured proxy without resolving and validating the gate destination before handing it off."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_delivery.go:126","note":"Initial deliveries and retries use the same worker sender, which examines response status and closes the body without reading it."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:208","note":"The gate uses the webhook transport, whose dialer exempts selected proxy addresses and does not check the destination IP on the proxy path."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_delivery.go:121","note":"The sole sender disables redirect following for initial delivery and retries, including requests through a configured outbound proxy."}
      ],
      "summary": "The worker sends gate requests, and environment settings select an instance-admin-registered service by ID."
    }
  ]
}
```