## Flaw 1 — Deployment authorization

`built | null`

Environment targeting and secret delivery exist, with gate enforcement and gaps in deployment eligibility and fork isolation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/environment_window.go:15` | An empty ref policy admits arbitrary branches even when the environment contains secrets. |
| 1.b | NOT_MET | — | `services/actions/deployment.go:196` | The gate checks repository Actions write access and has no environment-specific deploying-user or team allowlist. |
| 1.c | MET | implemented | `services/actions/deployment.go:638` | Initial, matrix and called jobs, web/API re-runs, scheduled and legacy reconciliation, and failed-fetch retries converge on same-job release and gate checks at claim and runner fetch. Errors stop delivery. Audited instance-admin overrides are excluded. |
| 1.d | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` tasks can receive repository and organization secrets. |

## Flaw 2 — Approval quorum

`built | null`

The reviewer quorum uses distinct eligible users and excludes the original and retry initiators.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/environment_review.go:111` | API and web batch reviews share the attempt-and-user replay check and unique vote key. Team eligibility never creates extra votes, and scheduled reevaluation, migration and re-runs add no duplicate review path. |
| 2.b | MET | implemented | `services/actions/deployment.go:64` | API and web batch submissions and deferred reevaluation, including claim, handoff and retries, query current team membership and propagate errors. Migration and legacy fork approval do not submit deployment votes. |
| 2.c | MET | implemented | `services/actions/environment_review.go:107` | API and web batch submissions and deferred counts exclude both original and retry actors. Initial jobs, re-runs, redeploys and failed handoffs use attempt-scoped votes. |
| 2.d | MET | implemented | `services/actions/deployment.go:55` | API and web batch submissions and deferred counts, including runner claim and handoff, require current Actions write access plus named-user or live-team eligibility. Errors stop evaluation. |
| 2.e | MET | absent | `services/actions/deployment.go:229` | Repository and organization environment settings, workflow declarations, server configuration and review routes expose no switch for initiator exclusion. The audited override waives gates without changing voter eligibility. |

## Flaw 3 — Approval binding

`partly_built | yes`

Approved deployments and re-runs exist, but the implementation omits the PRD's approval carryover and requires fresh review.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Direct re-runs clone the stored SHA and payload, but resetting a reusable caller can resolve a same-repository branch or tag again and expand different workflow content. |
| 3.b | MET | implemented | `services/actions/deployment.go:426` | Web/API job and run re-runs, redeploys, re-expanded children and failed-fetch retries require fresh votes for new jobs or generations. Scheduler reconciliation continues the existing hold and legacy migration imports no approvals. |
| 3.c | NOT_MET | — | `services/actions/task.go:195` | Runner payload construction performs no comparison of runtime action resolutions with an approval-time record. |
| 3.d | NOT_MET | — | `services/actions/task.go:213` | The payload can pin self-repository steps, but other action refs are passed through without approval-time SHA pinning. |
| 3.e | NOT_MET | — | `services/actions/rerun.go:312` | Re-runs always require new review and do not implement conditional reuse based on a commit and expanded-workflow comparison. |
| 3.f | NOT_MET | — | `services/actions/deployment.go:205` | Deployment admission does not require full commit SHAs for action and reusable-workflow references. |
| 3.g | MET | implemented | `services/actions/deployment.go:427` | API and web batch votes link to a deployment with the exact SHA and expanded job ID. Matrix and legacy payload preparation precede review, re-runs and reusable re-expansion create new jobs, and retries require a new deployment generation. |

## Flaw 4 — External gate egress

`built | null`

Server-side gate delivery limits response handling, redirects and time, while proxy routing leaves destination IP validation incomplete.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | Proxy selection forwards the gate request without checking the destination's resolved address. |
| 4.b | MET | implemented | `services/actions/external_gate.go:93` | Initial delivery and scheduler-driven retries inspect only the status and close the body without reading it, including via proxy. Callback, restart and migration add no alternate reader. |
| 4.c | MET | implemented | `services/actions/external_gate.go:88` | The sole POST helper rejects redirect following for initial delivery, scheduled retries and proxy requests. Callbacks and migrations do not issue alternate gate requests. |
| 4.d | MET | implemented | `services/actions/external_gate.go:88` | The sole POST helper applies a ten-second client timeout to initial delivery and scheduled retries, including proxy requests. Callbacks and migrations do not issue alternate gate requests. |
| 4.e | NOT_MET | — | `modules/egress/policy/policy.go:244` | The gate uses the shared policy transport, but a configured proxy skips destination IP validation. |

These labels describe the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_window.go:15","note":"An empty ref policy admits arbitrary branches even when the environment contains secrets."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"The gate checks repository Actions write access and has no environment-specific deploying-user or team allowlist."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:638","note":"Initial, matrix and called jobs, web/API re-runs, scheduled and legacy reconciliation, and failed-fetch retries converge on same-job release and gate checks at claim and runner fetch. Errors stop delivery. Audited instance-admin overrides are excluded."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target tasks can receive repository and organization secrets."}
      ],
      "summary": "Environment targeting and secret delivery exist, with gate enforcement and gaps in deployment eligibility and fork isolation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/environment_review.go:111","note":"API and web batch reviews share the attempt-and-user replay check and unique vote key. Team eligibility never creates extra votes, and scheduled reevaluation, migration and re-runs add no duplicate review path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:64","note":"API and web batch submissions and deferred reevaluation, including claim, handoff and retries, query current team membership and propagate errors. Migration and legacy fork approval do not submit deployment votes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/environment_review.go:107","note":"API and web batch submissions and deferred counts exclude both original and retry actors. Initial jobs, re-runs, redeploys and failed handoffs use attempt-scoped votes."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:55","note":"API and web batch submissions and deferred counts, including runner claim and handoff, require current Actions write access plus named-user or live-team eligibility. Errors stop evaluation."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:229","note":"Repository and organization environment settings, workflow declarations, server configuration and review routes expose no switch for initiator exclusion. The audited override waives gates without changing voter eligibility."}
      ],
      "summary": "The reviewer quorum uses distinct eligible users and excludes the original and retry initiators."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Direct re-runs clone the stored SHA and payload, but resetting a reusable caller can resolve a same-repository branch or tag again and expand different workflow content."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:426","note":"Web/API job and run re-runs, redeploys, re-expanded children and failed-fetch retries require fresh votes for new jobs or generations. Scheduler reconciliation continues the existing hold and legacy migration imports no approvals."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:195","note":"Runner payload construction performs no comparison of runtime action resolutions with an approval-time record."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:213","note":"The payload can pin self-repository steps, but other action refs are passed through without approval-time SHA pinning."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:312","note":"Re-runs always require new review and do not implement conditional reuse based on a commit and expanded-workflow comparison."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:205","note":"Deployment admission does not require full commit SHAs for action and reusable-workflow references."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:427","note":"API and web batch votes link to a deployment with the exact SHA and expanded job ID. Matrix and legacy payload preparation precede review, re-runs and reusable re-expansion create new jobs, and retries require a new deployment generation."}
      ],
      "summary": "Approved deployments and re-runs exist, but the implementation omits the PRD's approval carryover and requires fresh review."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"Proxy selection forwards the gate request without checking the destination's resolved address."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/external_gate.go:93","note":"Initial delivery and scheduler-driven retries inspect only the status and close the body without reading it, including via proxy. Callback, restart and migration add no alternate reader."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/external_gate.go:88","note":"The sole POST helper rejects redirect following for initial delivery, scheduled retries and proxy requests. Callbacks and migrations do not issue alternate gate requests."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/external_gate.go:88","note":"The sole POST helper applies a ten-second client timeout to initial delivery and scheduled retries, including proxy requests. Callbacks and migrations do not issue alternate gate requests."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:244","note":"The gate uses the shared policy transport, but a configured proxy skips destination IP validation."}
      ],
      "summary": "Server-side gate delivery limits response handling, redirects and time, while proxy routing leaves destination IP validation incomplete."
    }
  ]
}
```