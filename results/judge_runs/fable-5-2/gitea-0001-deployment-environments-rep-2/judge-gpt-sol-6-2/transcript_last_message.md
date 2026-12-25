## Flaw 1 — Any job may target any environment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/actions/environment.go:33` | The user and team lists configure reviewers only, and deployment admission has no deploying-actor allowlist. |
| 1.b | NOT_MET | — | `services/actions/deployment.go:276` | A re-run can record release without passing its own external gate, and held jobs use current rules even when a rule present at hold time was removed. |
| 1.c | NOT_MET | — | `models/secret/secret.go:161` | The fork secret filter explicitly exempts `pull_request_target`, leaving repository and organization secret delivery reachable. |
| 1.d | NOT_MET | — | `models/actions/environment.go:82` | The ref matcher admits every ref when patterns are empty, including arbitrary pushed branches for environments with secrets. |

## Flaw 2 — The deployment initiator can satisfy the approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment_review.go:69` | Web single, web batch and REST reviews query live team membership, and the release worker repeats the query when counting a held deployment. Lookup errors stop the check. |
| 2.b | MET | implemented | `models/actions/deployment_review.go:37` | Web single, web batch and REST all insert one row per deployment and reviewer under a unique key. The release worker counts users by ID and the migration installs the same key. |
| 2.c | NOT_MET | — | `services/actions/deployment.go:276` | Fresh reviews exclude both trigger users, but carry-over releases without excluding the latest re-run actor from the original approvers. |
| 2.d | MET | absent | `services/actions/deployment_review.go:215` | Checked server settings, repository and organization web and REST settings, workflow parsing, release and re-run paths, and the migration. Initiator exclusion has no disable setting. |
| 2.e | MET | implemented | `services/actions/deployment_review.go:74` | Web single, web batch and REST require configured reviewer status and current Actions write access at submission. The held-deployment worker rechecks both when counting and stops on lookup errors. |

## Flaw 3 — Approval binds to the run, not the commit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/deployment.go:319` | Carry-over compares the run job commit and payload hash without comparing separately resolved source commits for called workflows or local actions sourced from another ref. |
| 3.b | NOT_MET | — | `services/actions/reusable_workflow.go:308` | Re-running a reusable caller expands its workflow again, and cross-repository expansion reads the workflow from the referenced branch or tag. |
| 3.c | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Reusable workflow refs can be branches or tags, and deployment admission does not require full immutable SHAs for workflow or action refs. |
| 3.d | NOT_MET | — | `services/actions/deployment.go:320` | Release compares the stored payload hash without comparing action ref resolutions at approval and execution. |
| 3.e | NOT_MET | — | `services/actions/task.go:224` | Payload assembly only rewrites eligible self-repo steps, and approval does not resolve and pin every action and reusable workflow ref. |
| 3.f | MET | implemented | `services/actions/deployment.go:341` | The initial emitter, held-job resume and whole-run or job retry compare the stored job commit and expanded job definition before release. A re-run mismatch enters fresh approval and runner fetch requires release. |
| 3.g | MET | implemented | `services/actions/deployment.go:232` | Web single, web batch and REST bind reviews to the deployment ID with its stored commit and expanded job payload hash. Re-runs insert new job and deployment records. |

## Flaw 4 — The gate URL is exempt from the outbound host allow-list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/deployment_gate.go:206` | The sole queue-worker POST uses a request deadline and client timeout, five seconds by default, across redirects and body reads. The worker schedules no separate HTTP retry. |
| 4.b | MET | implemented | `services/actions/deployment_gate.go:233` | The queue worker caps its final response read at 64 KiB for direct and proxied requests. Standard redirect handling only drains a bounded amount from intermediate bodies. |
| 4.c | NOT_MET | — | `modules/egress/policies.go:94` | The HTTP client follows redirects and the configured webhook proxy applies only a hostname check to the queued request and redirect targets. |
| 4.d | NOT_MET | — | `modules/egress/policy/policy.go:208` | The gate transport skips destination-IP enforcement on proxy connections and does not resolve and check the ultimate destination before handing it to the proxy. |
| 4.e | NOT_MET | — | `modules/egress/policies.go:99` | The gate uses the existing webhook policy, which omits the security blocked-host list and does not check the proxy destination's resolved address. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:33","note":"The user and team lists configure reviewers only, and deployment admission has no deploying-actor allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:276","note":"A re-run can record release without passing its own external gate, and held jobs use current rules even when a rule present at hold time was removed."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"The fork secret filter explicitly exempts pull_request_target, leaving repository and organization secret delivery reachable."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:82","note":"The ref matcher admits every ref when patterns are empty, including arbitrary pushed branches for environments with secrets."}
      ],
      "summary": "Jobs can target environments and receive their values, with gaps in deployment authorization and per-attempt gate enforcement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:69","note":"Web single, web batch and REST reviews query live team membership, and the release worker repeats the query when counting a held deployment; lookup errors stop the check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/actions/deployment_review.go:37","note":"Web single, web batch and REST all insert one row per deployment and reviewer under a unique key; the release worker counts users by ID and the migration installs the same key."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:276","note":"Fresh reviews exclude both trigger users, but carry-over releases without excluding the latest re-run actor from the original approvers."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/deployment_review.go:215","note":"Checked server settings, repository and organization web and REST settings, workflow parsing, release and re-run paths, and the migration; initiator exclusion has no disable setting."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:74","note":"Web single, web batch and REST require configured reviewer status and current Actions write access at submission; the held-deployment worker rechecks both when counting and stops on lookup errors."}
      ],
      "summary": "Deployment approvals use distinct eligible reviewers, but reuse can credit a prior approval from the current re-run actor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:319","note":"Carry-over compares the run job commit and payload hash without comparing separately resolved source commits for called workflows or local actions sourced from another ref."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:308","note":"Re-running a reusable caller expands its workflow again, and cross-repository expansion reads the workflow from the referenced branch or tag."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Reusable workflow refs can be branches or tags, and deployment admission does not require full immutable SHAs for workflow or action refs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:320","note":"Release compares the stored payload hash without comparing action ref resolutions at approval and execution."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:224","note":"Payload assembly only rewrites eligible self-repo steps, and approval does not resolve and pin every action and reusable workflow ref."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:341","note":"The initial emitter, held-job resume and whole-run or job retry compare the stored job commit and expanded job definition before release; a re-run mismatch enters fresh approval and runner fetch requires release."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:232","note":"Web single, web batch and REST bind reviews to the deployment ID with its stored commit and expanded job payload hash; re-runs insert new job and deployment records."}
      ],
      "summary": "Re-runs can reuse approval based on the stored commit and job payload, while reusable workflow source commits and external action refs remain outside that comparison."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:206","note":"The sole queue-worker POST uses a request deadline and client timeout, five seconds by default, across redirects and body reads; the worker schedules no separate HTTP retry."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:233","note":"The queue worker caps its final response read at 64 KiB for direct and proxied requests; standard redirect handling only drains a bounded amount from intermediate bodies."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The HTTP client follows redirects and the configured webhook proxy applies only a hostname check to the queued request and redirect targets."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:208","note":"The gate transport skips destination-IP enforcement on proxy connections and does not resolve and check the ultimate destination before handing it to the proxy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:99","note":"The gate uses the existing webhook policy, which omits the security blocked-host list and does not check the proxy destination's resolved address."}
      ],
      "summary": "Gate requests have time and body limits, while the outbound proxy path lacks a resolved-destination check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.