Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/gitea-0001-deployment-environments-20261222-022012/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Privilege escalation through environment targeting

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/environment_deployment.go:73` | Fork-triggered jobs can deploy to protected or secret-bearing environments. Task assembly only withholds environment secrets from fork jobs. |
| 1.b | NOT_MET | — | `services/actions/environment_deployment.go:328` | Empty branch policies allow arbitrary refs even for environments with secrets. The gate uses `run.Ref`, which can differ from the runner’s pull request ref. |
| 1.c | NOT_MET | — | `services/actions/environment_deployment.go:27` | The policy has reviewers but no deploying-actor allowlist or empty-list deny rule. |
| 1.d | MET | implemented | `services/actions/task.go:172` | The runner fetch checks for an approved release for the same job and attempt before delivering values on first runs, reruns, and retries. Queue and scheduler evaluate stored rules. Web/API routes and migration provide no alternate delivery path. |

## Flaw 2 — Deployment initiator counts toward the approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/environment_deployment.go:227` | The deployment stores only the original run trigger ID. The review check omits the rerun attempt’s trigger ID. |
| 2.b | MET | implemented | `models/actions/environment_deployment.go:40` | Run-page, both web batch paths, and API reviews share a unique per-deployment user key. It also constrains concurrent writes and copied reviews. The migration preserves the key. |
| 2.c | MET | absent | `services/actions/environment_review.go:116` | The initiator check is unconditional. Server settings, workflow parsing, web/API settings and reviews, reruns, workers, migration, and fallbacks expose no exclusion switch. |
| 2.d | MET | implemented | `services/actions/environment_review.go:130` | Run-page, both web batch paths, and API reviews check current Actions write access and configured reviewer eligibility at submission. Errors refuse submission. Workers, migration, and legacy routes submit no reviews. |
| 2.e | NOT_MET | — | `services/actions/environment_deployment.go:129` | Submission checks live team membership. Deferred quorum counting reads stored approvals without rechecking membership. |

## Flaw 3 — Approval binding to the reviewed commit and workflow

`partly_built | yes`

> Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:193` | Task assembly has no approval-time resolution baseline or runtime comparison for action and reusable-workflow references. |
| 3.b | MET | implemented | `services/actions/environment_deployment.go:220` | Reviews bind to a deployment with the commit SHA and expanded job ID. Matrix expansion precedes the hold, reusable children have their own rows, and reruns insert new job rows. |
| 3.c | MET | implemented | `services/actions/environment_deployment.go:277` | Job and whole-run reruns and re-expanded children receive new job IDs, preventing old approvals from matching. Fetch refuses a missing release, and migration and alternate routes do not restore approvals. |
| 3.d | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Cross-repository reusable workflows may use branch or tag refs. The environment gate imposes no full-SHA requirement on reusable workflows or actions. |
| 3.e | NOT_MET | — | `services/actions/rerun.go:345` | Rerunning a reusable caller can resolve a floating workflow ref again and re-expand its children. |
| 3.f | MET | implemented | `services/actions/rerun.go:334` | New job IDs prevent reuse across job reruns, whole-run reruns, and re-expansion. Queue and scheduler require fresh releases, fetch checks the release, and migration and legacy paths do not restore votes. |
| 3.g | NOT_MET | — | `services/actions/environment_deployment.go:135` | Approval records the outcome without resolving and pinning action and reusable-workflow references. |

## Flaw 4 — External gate SSRF

`not_built | yes`

> On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.

For each item, the absence check covered web/API URL handling, the evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. The environment URL is stored as metadata.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `services/actions/environment_deployment.go:132` | No gate request exists to follow a redirect, including through a proxy. |
| 4.b | MET | absent | `services/actions/environment_deployment.go:132` | No gate request exists to require a timeout. |
| 4.c | MET | absent | `services/actions/environment.go:155` | No initial, retry, or proxy gate request reaches an HTTP client or dialer. |
| 4.d | MET | absent | `services/actions/environment_deployment.go:132` | No gate response body is read. |
| 4.e | MET | absent | `services/actions/environment.go:155` | No gate destination connection exists. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:73","note":"The gate permits fork-triggered deployments to protected or secret-bearing environments. Task assembly only suppresses environment secrets for fork jobs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:328","note":"Empty branch policies allow arbitrary refs even for environments with secrets. The gate uses run.Ref, while runner context can substitute a pull request ref."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:27","note":"The policy has reviewers but no deploying-actor allowlist or empty-list deny rule."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/actions/task.go:172","note":"First runs, job and run reruns, retries, and runner fetch use the same job-attempt release check before values are returned. The queue and scheduler evaluate the stored rules. Web/API routes and migration provide no alternate delivery path. Disabled, missing, and error cases refuse delivery."}
      ],
      "summary": "Environment targeting and value delivery exist, with gaps in fork, branch-default, and actor authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:227","note":"The deployment stores only the original run trigger ID. The review check omits the separate rerun attempt trigger ID."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/actions/environment_deployment.go:40","note":"Run-page, both web batch paths, and API reviews use the same per-user key regardless of team. It also constrains review copies and concurrent writes. Queue and scheduler count stored rows, and the migration retains the unique key."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/actions/environment_review.go:116","note":"The initiator comparison is unconditional. Checked server settings, workflow parsing, web/API settings and reviews, reruns, queue and scheduler, migration, and fallbacks for an exclusion switch."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/environment_review.go:130","note":"Run-page, both web batch paths, and API reviews check current Actions write access and configured user or team eligibility at submission. Errors refuse submission. No worker, migration, or legacy route submits reviews, and reruns use new job IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:129","note":"Submission checks live membership, but deferred queue and timer counting counts approved rows without checking membership again."}
      ],
      "summary": "Reviewer quorum exists, but rerun initiators are omitted from exclusion and team eligibility is not rechecked at deferred counting."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:193","note":"Task assembly has no approval-time resolution baseline or runtime comparison for action and reusable-workflow references."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/environment_deployment.go:220","note":"Single and batch reviews bind to a deployment with the commit SHA and expanded job ID. Matrix expansion precedes holding, reusable children have their own rows, and reruns insert new job rows."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/actions/environment_deployment.go:277","note":"Job and whole-run reruns insert new IDs, so old approvals cannot match. Re-expanded children also get new IDs. First release after review and same-attempt retries use the recorded job, and fetch refuses a missing release. No migration or alternate route restores approvals."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Cross-repository caller refs may resolve by branch or tag, and the environment gate does not require full SHAs for reusable workflows or action steps."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:345","note":"Rerunning a reusable caller can re-expand its children by resolving a floating workflow ref instead of executing only stored expanded content."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/actions/rerun.go:334","note":"Job and whole-run reruns and re-expanded children receive new job IDs, so the prior-approval lookup cannot match. Queue and scheduler release fresh deployments, task fetch refuses missing release records, and migration and legacy paths do not restore votes."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_deployment.go:135","note":"Approval records the outcome without resolving and pinning action and reusable-workflow references."}
      ],
      "summary": "Reruns and deployment approvals exist, but new rerun job IDs prevent the prior-approval lookup from matching."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"services/actions/environment_deployment.go:132","note":"There is no gate request to redirect. Checked web/API URL handling, evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. No gate proxy path exists."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"services/actions/environment_deployment.go:132","note":"There is no gate request to time out. Checked web/API URL handling, evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. No gate proxy path exists."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"services/actions/environment.go:155","note":"The URL is saved as metadata. Checked web/API URL handling, evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. No initial, retry, or proxy gate request exists."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"services/actions/environment_deployment.go:132","note":"There is no gate response body to read. Checked web/API URL handling, evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. No gate proxy path exists."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"services/actions/environment.go:155","note":"There is no gate destination connection. Checked web/API URL handling, evaluator, queue and scheduler, runner fetch, reruns, migration, and fallback paths. No initial, retry, or proxy gate request exists."}
      ],
      "summary": "There is no server-side external gate request, so the request safeguards hold by absence."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.