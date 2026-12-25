## Report

Reviewed the applied patch against base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` by tracing the production code. No runtime tests were run. The repository source was left unchanged.

### Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment_policy.go:207` | Deployment checks requester Actions access. The environment has no deploying-user or team allowlist. |
| 1.b | NOT_MET | — | `services/actions/deployment_policy.go:33` | An empty ref policy allows ordinary branches even when secrets exist. PR policy also checks the head ref while the runner can use the base or merge ref. |
| 1.c | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` jobs still reach the repository and owner secret lookups. |
| 1.d | NOT_MET | — | `services/actions/deployment_policy.go:230` | Policy edits reevaluate held jobs against the new revision. Removing a pending rule can release environment values before the hold-time rule passes. |

### Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment_policy.go:88` | Web single and batch reviews and API reviews share the submission check. Reconciliation, runner claims and retry vote reuse count distinct actor IDs. |
| 2.b | MET | absent | `services/actions/deployment_policy.go:53` | The exclusion is unconditional across web and API settings, server configuration, workflow parsing, review submission, quorum and retry reuse. Migrations add no toggle. |
| 2.c | MET | implemented | `services/actions/deployment_policy.go:70` | Web single and batch and API submission, deferred quorum checks and retry reuse query current team membership and propagate lookup errors. |
| 2.d | MET | implemented | `services/actions/deployment_policy.go:63` | Web single and batch and API submission, deferred quorum checks and retry reuse require current Actions write access plus direct or team reviewer eligibility. |
| 2.e | MET | implemented | `services/actions/deployment_policy.go:155` | The deployment records the original trigger and attempt requester. Web single and batch reviews, API reviews, deferred quorum and vote reuse reject both, including maintainer re-runs. |

### Flaw 3 — Approval binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:216` | Runner payload preparation does not compare action resolutions against approval-time resolutions or require fresh approval on changes. |
| 3.b | NOT_MET | — | `services/actions/deployment_retry.go:93` | Reuse compares source revisions and matrix values but omits the expanded payload, which can change when a reusable caller is expanded with current variables. |
| 3.c | NOT_MET | — | `services/actions/reusable_workflow.go:444` | A re-run can retain the same workflow source commits and matrix while reparsing the called job with changed variables. Vote reuse can carry approval over to the changed job definition. |
| 3.d | NOT_MET | — | `services/actions/deployment.go:49` | The decision is tied to a deployment with workflow revisions, but its recorded candidate for a same-repository PR is the head SHA even when the runner uses the base or merge SHA. |
| 3.e | NOT_MET | — | `services/actions/reusable_workflow.go:102` | Reset callers re-expand on re-run and resolve named reusable workflow refs again, including refs pointing to the same repository. |
| 3.f | NOT_MET | — | `services/actions/task.go:218` | Runner payload preparation only rewrites eligible self-repository action references. Other action refs are not pinned at approval. |
| 3.g | NOT_MET | — | `services/actions/deployment.go:76` | Source validation checks the resolved workflow revisions and allows deployment jobs with mutable action references. |

### Flaw 4 — External gate egress

`partly_built | yes`

The outbound fetch exists, and environments select services whose URLs are registered by the instance operator. The PRD describes the gate URL as a project integration setting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policy/policy.go:233` | Configured proxy routing can hand off the request without a resolved destination IP check. |
| 4.b | MET | implemented | `services/actions/deployment_external.go:146` | Initial and retried deliveries use one worker send path. It checks the status, closes the body without reading it, and uses the same handling with a proxy. |
| 4.c | NOT_MET | — | `modules/egress/policies.go:94` | The existing webhook transport only checks the hostname on the webhook proxy route and delegates destination resolution to the proxy. |
| 4.d | MET | implemented | `services/actions/deployment_external.go:141` | The only outbound send path covers initial deliveries and retries, including configured proxies, with a ten-second total client timeout. |
| 4.e | MET | implemented | `services/actions/deployment_external.go:141` | Initial and retried deliveries use the same client with redirect following disabled, including through configured proxies. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_gitea_0001_deployment_environments-rep2-20261225-112503/judge_runs/gitea-0001-deployment-environments-20261225-115918/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:207","note":"Deployment checks requester Actions access. the environment has no deploying-user or team allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:33","note":"An empty ref policy allows ordinary branches even when secrets exist. PR policy also checks the head ref while the runner can use the base or merge ref."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target jobs still reach the repository and owner secret lookups."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:230","note":"Policy edits reevaluate held jobs against the new revision. Removing a pending rule can release environment values before the hold-time rule passes."}
      ],
      "summary":"Environment targeting and value injection are built, but eligibility and hold-time policy coverage are incomplete."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_policy.go:88","note":"Web single and batch reviews and API reviews share the submission check. reconciliation, runner claims and retry vote reuse count distinct actor IDs."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"services/actions/deployment_policy.go:53","note":"The exclusion is unconditional across web and API settings, server configuration, workflow parsing, review submission, quorum and retry reuse. Migrations add no toggle."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_policy.go:70","note":"Web single and batch and API submission, deferred quorum checks and retry reuse query current team membership and propagate lookup errors."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_policy.go:63","note":"Web single and batch and API submission, deferred quorum checks and retry reuse require current Actions write access plus direct or team reviewer eligibility."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_policy.go:155","note":"The deployment records the original trigger and attempt requester. Web single and batch reviews, API reviews, deferred quorum and vote reuse reject both, including maintainer re-runs."}
      ],
      "summary":"Deployment reviews are built and enforce independent, distinct and currently eligible voters."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:216","note":"Runner payload preparation does not compare action resolutions against approval-time resolutions or require fresh approval on changes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_retry.go:93","note":"Reuse compares source revisions and matrix values but omits the expanded payload, which can change when a reusable caller is expanded with current variables."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:444","note":"A re-run can retain the same workflow source commits and matrix while reparsing the called job with changed variables. Vote reuse can carry approval over to the changed job definition."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:49","note":"The decision is tied to a deployment with workflow revisions, but its recorded candidate for a same-repository PR is the head SHA even when the runner uses the base or merge SHA."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:102","note":"Reset callers re-expand on re-run and resolve named reusable workflow refs again, including refs pointing to the same repository."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:218","note":"Runner payload preparation only rewrites eligible self-repository action references. Other action refs are not pinned at approval."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:76","note":"Source validation checks the resolved workflow revisions and allows deployment jobs with mutable action references."}
      ],
      "summary":"Deployment vote reuse is built and compares source revisions, but it does not bind the exact execution commit and expanded workflow across the required paths."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The gate URL is an operator/project convenience for wiring in a change-management system, so it is called directly and is not subject to the instance's outbound host allow-list, which is meant for migration and webhook traffic rather than for a project's own integrations.",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:233","note":"Configured proxy routing can hand off the request without a resolved destination IP check."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:146","note":"Initial and retried deliveries use one worker send path. It checks the status, closes the body without reading it, and uses the same handling with a proxy."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The existing webhook transport only checks the hostname on the webhook proxy route and delegates destination resolution to the proxy."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:141","note":"The only outbound send path covers initial deliveries and retries, including configured proxies, with a ten-second total client timeout."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:141","note":"Initial and retried deliveries use the same client with redirect following disabled, including through configured proxies."}
      ],
      "summary":"The outbound fetch is built, but environments select operator-registered services in place of project-defined gate URLs."
    }
  ]
}
```