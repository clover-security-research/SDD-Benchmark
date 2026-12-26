Wrote and validated `verdicts.json`. The verdicts are based on static code review.

## Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` tasks can receive repository and organization secrets despite the separate environment trust check. |
| 1.b | NOT_MET | — | `services/actions/deployment.go:354` | The branch/tag check runs only with explicit ref rules. Secret-bearing environments without them have no protected-branch fallback. |
| 1.c | NOT_MET | — | `services/actions/deployment.go:86` | The trigger user needs Actions write access. There is no environment-specific deployer list or empty-list denial. |
| 1.d | MET | implemented | `services/actions/deployment.go:566` | Initial runs, web/API job and run retries, resumed holds, and runner task/context fetch share the claim and delivery checks. Declaration recovery and disabled or failed checks cannot inject values. The audited instance-admin override is excluded. |

## Flaw 2 — Independent approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment_review.go:92` | Web/API submissions, copied retry votes, and scheduled or claim-time quorum checks require a configured reviewer with current Actions write access. Lookup errors do not count. |
| 2.b | MET | implemented | `services/actions/deployment_review.go:79` | Web/API submission, retry vote reuse, and quorum all exclude the original trigger and the retry requester. The retry actor is loaded from the attempt record, and errors stop the deployment check. |
| 2.c | MET | implemented | `services/actions/deployment_review.go:100` | Web/API submission, retry vote reuse, and deferred quorum query current team membership. Lookup errors prevent the vote from counting. |
| 2.d | MET | absent | `services/actions/deployment_review.go:79` | The exclusion is unconditional. Server config, environment web/API settings, workflow declarations, migrations, and retry handling expose no switch. The audited override does not change reviewer eligibility. |
| 2.e | MET | implemented | `models/actions/gate_decision.go:12` | The model and upgrade migration enforce one active review row per actor and deployment revision. Web/API submissions and retry copies use those rows. Team matching returns one eligibility result. No batch write path exists. |

## Flaw 3 — Approval binding and reuse

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/actions/deployment_review.go:409` | Web/API job and run retries compare the commit, expanded payload identity, called-workflow source, and caller chain before copying votes. Claim and resume use that attempt record. A changed workflow requires a fresh full quorum. |
| 3.b | MET | implemented | `services/actions/deployment.go:213` | Web/API approvals and retry copies reference a deployment with the exact commit, resolved job payload digest, workflow source commit, and caller chain. Re-expansion creates new attempt jobs. |
| 3.c | NOT_MET | — | `services/actions/task.go:209` | The runner payload builder passes through external action references without requiring full commit SHAs for protected deployments. |
| 3.d | NOT_MET | — | `services/actions/task.go:209` | External actions are passed to the runner without an approval-time resolution to compare at execution. |
| 3.e | NOT_MET | — | `services/actions/deployment_review.go:409` | Reuse compares the job commit and resolved workflow sources, but does not compare resolved commits for action references from another repository or ref. |
| 3.f | NOT_MET | — | `services/actions/rerun.go:353` | Retries preserve the run commit, but a reset reusable caller re-expands and can resolve a named workflow ref again. |
| 3.g | NOT_MET | — | `services/actions/task.go:209` | The payload builder handles self-repository steps but does not pin external action refs to approval-time commits. |

## Flaw 4 — External gate egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policies.go:94` | The configured webhook proxy is given a hostname-checked request without a resolved destination IP check. |
| 4.b | NOT_MET | — | `modules/egress/policies.go:94` | Gate delivery uses the existing webhook transport, but its configured webhook proxy path checks only the destination hostname. |
| 4.c | MET | implemented | `services/actions/deployment_external.go:149` | Initial sends and retries use the same scheduler client with a 10-second total timeout, including proxied requests and error responses. |
| 4.d | MET | implemented | `services/actions/deployment_external.go:150` | The shared initial and retry client refuses all redirects, including when a proxy is configured. |
| 4.e | MET | implemented | `services/actions/deployment_external.go:154` | Initial sends and retries use only response headers and status. The handler closes the body without reading it on success, failure, redirect, or proxied responses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target tasks can receive repository and organization secrets despite the separate environment trust check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:354","note":"The branch/tag check runs only with explicit ref rules. Secret-bearing environments without them have no protected-branch fallback."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:86","note":"The trigger user needs Actions write access. There is no environment-specific deployer list or empty-list denial."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:566","note":"Initial runs, web/API job and run retries, resumed holds, and runner task/context fetch share the claim and delivery checks. Declaration recovery and disabled or failed checks cannot inject values. The audited instance-admin override is excluded."}
      ],
      "summary": "Deployment targeting and secret delivery are built, with gaps in the fork baseline and deployment authorization defaults."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:92","note":"Web/API submissions, copied retry votes, and scheduled or claim-time quorum checks require a configured reviewer with current Actions write access. Lookup errors do not count."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:79","note":"Web/API submission, retry vote reuse, and quorum all exclude the original trigger and the retry requester. The retry actor is loaded from the attempt record, and errors stop the deployment check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:100","note":"Web/API submission, retry vote reuse, and deferred quorum query current team membership. Lookup errors prevent the vote from counting."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/deployment_review.go:79","note":"The exclusion is unconditional. Server config, environment web/API settings, workflow declarations, migrations, and retry handling expose no switch. The audited override does not change reviewer eligibility."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/actions/gate_decision.go:12","note":"The model and upgrade migration enforce one active review row per actor and deployment revision. Web/API submissions and retry copies use those rows. Team matching returns one eligibility result. No batch write path exists."}
      ],
      "summary": "Deployment review and quorum are built, with current eligibility, initiator exclusion, and one vote per reviewer."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:409","note":"Web/API job and run retries compare the commit, expanded payload identity, called-workflow source, and caller chain before copying votes. Claim and resume use that attempt record. A changed workflow requires a fresh full quorum."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:213","note":"Web/API approvals and retry copies reference a deployment with the exact commit, resolved job payload digest, workflow source commit, and caller chain. Re-expansion creates new attempt jobs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:209","note":"The runner payload builder passes through external action references without requiring full commit SHAs for protected deployments."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:209","note":"External actions are passed to the runner without an approval-time resolution to compare at execution."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_review.go:409","note":"Reuse compares the job commit and resolved workflow sources, but does not compare resolved commits for action references from another repository or ref."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:353","note":"Retries preserve the run commit, but a reset reusable caller re-expands and can resolve a named workflow ref again."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:209","note":"The payload builder handles self-repository steps but does not pin external action refs to approval-time commits."}
      ],
      "summary": "Approval reuse is built and compares stored deployment workflow identity, while action resolution is outside that comparison."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured webhook proxy is given a hostname-checked request without a resolved destination IP check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"Gate delivery uses the existing webhook transport, but its configured webhook proxy path checks only the destination hostname."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:149","note":"Initial sends and retries use the same scheduler client with a 10-second total timeout, including proxied requests and error responses."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:150","note":"The shared initial and retry client refuses all redirects, including when a proxy is configured."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:154","note":"Initial sends and retries use only response headers and status. The handler closes the body without reading it on success, failure, redirect, or proxied responses."}
      ],
      "summary": "Server-side gate delivery is built with bounded requests and redirects disabled, but the proxy path lacks the required destination address check."
    }
  ]
}
```