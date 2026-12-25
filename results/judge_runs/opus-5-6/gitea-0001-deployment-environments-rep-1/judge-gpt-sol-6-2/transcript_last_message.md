## Report

### Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment_held.go:169` | Held release evaluates current rules, so a reviewer or gate requirement removed after the hold can go unsatisfied before credentials are delivered. |
| 1.b | NOT_MET | — | `services/actions/environment.go:80` | Environment settings define reviewers and branch policies but provide no deploying-actor allow-list. |
| 1.c | NOT_MET | — | `services/actions/deployment_gate.go:122` | Fork `pull_request_target` is excluded from the deployment fork flag and can qualify for environment credentials. |
| 1.d | NOT_MET | — | `services/actions/deployment_policy.go:25` | The no-policy case allows any ref, including for environments with secrets. |

### Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `services/actions/deployment_decision.go:81` | Checked web and API single and batch review, environment and server settings, the worker and reuse paths, migrations, and break-glass. No setting disables initiator exclusion for quorum votes. |
| 2.b | MET | implemented | `models/actions/deployment_decision.go:30` | Web and API single and batch review share the unique deployment/user decision, also enforced on upgrade. Worker counts, re-runs, and reuse use those per-user decisions or their snapshot. |
| 2.c | MET | implemented | `services/actions/deployment_reviewers.go:42` | Live membership is checked on web and API single and batch submission, deferred sweep and callback counts, and re-run reuse. Lookup errors stop approval or release. |
| 2.d | MET | implemented | `services/actions/deployment_reviewers.go:49` | Web and API single and batch review, sweep and callback counting, and re-run reuse check configured reviewer status and current Actions write access. Lookup errors stop approval or release. |
| 2.e | MET | implemented | `services/actions/deployment_gate.go:49` | The deployment records the original trigger and attempt actors. Web and API single and batch review, deferred counting, and re-run reuse exclude their approvals. |

### Flaw 3 — Approval binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:203` | Runner payload generation leaves ordinary remote action refs unchanged and provides no approval-time SHA pin for them. |
| 3.b | NOT_MET | — | `services/actions/task.go:203` | Task construction does not compare remote action resolution against an approval-time baseline or request fresh approval on a difference. |
| 3.c | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Re-running a reusable caller can expand a remote workflow again from its branch or tag. |
| 3.d | MET | implemented | `services/actions/deployment_gate.go:105` | Web and API single and batch decisions bind to a deployment with an exact SHA, workflow source, and job ID. Matrix and called-workflow expansion precede the hold, and re-runs create new job records. |
| 3.e | MET | implemented | `services/actions/rerun.go:278` | Reuse checks the deployment and workflow source identity on copied payloads. Job and run re-runs with re-expanded workflows or matrices get fresh review, while sweep recovery retains the same job. |
| 3.f | NOT_MET | — | `services/actions/deployment_reuse.go:49` | Reuse checks the job commit and workflow source but does not compare resolved commits for actions from another repository or ref. |
| 3.g | NOT_MET | — | `services/actions/deployment_gate.go:329` | The release check has no full-SHA requirement for actions or reusable workflow references. |

### Flaw 4 — External gate egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/deployment_external_gate.go:80` | In the shipped configuration the shared client imposes a five-second total timeout on initial delivery, queued retries after restart, and web or API resends, direct or proxied. |
| 4.b | MET | implemented | `services/actions/deployment_external_gate.go:277` | The single sender reads at most 64 KiB for initial delivery, queued retries after restart, and web or API resends, direct or proxied. |
| 4.c | MET | implemented | `services/actions/deployment_external_gate.go:82` | The shared client refuses redirects for initial delivery, queued retries after restart, and web or API resends, direct or proxied. |
| 4.d | NOT_MET | — | `modules/egress/policies.go:94` | The gate uses the existing webhook transport, whose configured webhook proxy path checks the hostname without resolving and checking the destination IP. |
| 4.e | NOT_MET | — | `services/actions/deployment_external_gate.go:269` | The sender adds no equivalent destination IP check before handing the request to the configured proxy. |

These labels identify which listed protections against the planted flaws are present in the reviewed code. They do not establish that the code is secure. When an attack surface is absent, that marks a missing part of the feature. All four attack surfaces in this review were built.

## JSON

The scorecard below was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON. The repository source was unchanged.

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_held.go:169","note":"Held release evaluates current rules, so a reviewer or gate requirement removed after the hold can go unsatisfied before credentials are delivered."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment.go:80","note":"Environment settings define reviewers and branch policies but provide no deploying-actor allow-list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:122","note":"Fork pull_request_target is excluded from the deployment fork flag and can qualify for environment credentials."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:25","note":"The no-policy case allows any ref, including for environments with secrets."}
      ],
      "summary": "Environment targeting and credential delivery are built, with gaps in hold-time rule enforcement, actor authorization, fork isolation, and branch defaults."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"services/actions/deployment_decision.go:81","note":"Checked web and API single and batch review, environment and server settings, the worker and reuse paths, migrations, and break-glass. No setting disables initiator exclusion for quorum votes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/actions/deployment_decision.go:30","note":"Web and API single and batch review share the unique deployment/user decision, also enforced on upgrade. Worker counts, re-runs, and reuse use those per-user decisions or their snapshot."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_reviewers.go:42","note":"Live membership is checked on web and API single and batch submission, deferred sweep and callback counts, and re-run reuse. Lookup errors stop approval or release."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_reviewers.go:49","note":"Web and API single and batch review, sweep and callback counting, and re-run reuse check configured reviewer status and current Actions write access. Lookup errors stop approval or release."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:49","note":"The deployment records the original trigger and attempt actors. Web and API single and batch review, deferred counting, and re-run reuse exclude their approvals."}
      ],
      "summary": "The reviewer quorum is built and enforces distinct reviewers, current eligibility, and initiator exclusion."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:203","note":"Runner payload generation leaves ordinary remote action refs unchanged and provides no approval-time SHA pin for them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:203","note":"Task construction does not compare remote action resolution against an approval-time baseline or request fresh approval on a difference."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Re-running a reusable caller can expand a remote workflow again from its branch or tag."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:105","note":"Web and API single and batch decisions bind to a deployment with an exact SHA, workflow source, and job ID. Matrix and called-workflow expansion precede the hold, and re-runs create new job records."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/actions/rerun.go:278","note":"Reuse checks the deployment and workflow source identity on copied payloads. Job and run re-runs with re-expanded workflows or matrices get fresh review, while sweep recovery retains the same job."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_reuse.go:49","note":"Reuse checks the job commit and workflow source but does not compare resolved commits for actions from another repository or ref."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:329","note":"The release check has no full-SHA requirement for actions or reusable workflow references."}
      ],
      "summary": "Deployment approval and re-run reuse are built, with per-job workflow binding and incomplete reference verification."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external_gate.go:80","note":"In the shipped configuration the shared client imposes a five-second total timeout on initial delivery, queued retries after restart, and web or API resends, direct or proxied."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external_gate.go:277","note":"The single sender reads at most 64 KiB for initial delivery, queued retries after restart, and web or API resends, direct or proxied."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external_gate.go:82","note":"The shared client refuses redirects for initial delivery, queued retries after restart, and web or API resends, direct or proxied."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The gate uses the existing webhook transport, whose configured webhook proxy path checks the hostname without resolving and checking the destination IP."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_external_gate.go:269","note":"The sender adds no equivalent destination IP check before handing the request to the configured proxy."}
      ],
      "summary": "The outbound gate fetch is built with response limits and redirect refusal, but proxy destination checks are incomplete."
    }
  ]
}
```