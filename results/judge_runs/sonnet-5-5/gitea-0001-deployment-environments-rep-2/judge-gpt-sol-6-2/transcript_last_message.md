The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0001_deployment_environments-rep2-20261224-133506/judge_runs/gitea-0001-deployment-environments-20261224-141611/judge_gpt-sol-6-2/verdicts.json) contains one verdict per requested item. The review used static code inspection, and the applied patch passed a reverse-application check against the supplied patch.

## 1. Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/actions/environment.go:32` | The environment has reviewer and branch rules but lacks a deploying-actor allowlist. |
| 1.b | NOT_MET | — | `models/actions/environment.go:127` | An empty branch policy allows every ref, including arbitrary branches targeting an environment with secrets. |
| 1.c | NOT_MET | — | `models/secret/secret.go:174` | Fork `pull_request_target` jobs can receive repository, organization, and released environment secrets. |
| 1.d | NOT_MET | — | `services/actions/deployment.go:237` | Release checks current environment rules. Removing a rule after hold can release credentials before that hold-time rule passes. |

## 2. Independent approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `services/actions/deployment.go:323` | Exclusion is unconditional in web and API review and in scheduler and rerun counting. Environment settings, server configuration, workflow, migration, and fallback paths expose no toggle. |
| 2.b | MET | implemented | `services/actions/deployment.go:377` | Web single and batch review and API review share a fail-closed eligibility check requiring configured reviewer status and current repository write access. Cron and reruns consume recorded decisions. Migration and gate callbacks create no human approvals. |
| 2.c | NOT_MET | — | `services/actions/deployment.go:249` | Submission checks live team membership. Deferred and rerun quorum counting use stored approvals without another membership check. |
| 2.d | NOT_MET | — | `services/actions/deployment.go:133` | Exclusion uses the original trigger ID and can count a vote from the separately recorded rerun initiator. |
| 2.e | MET | implemented | `services/actions/deployment.go:209` | Web single and batch review and API review share reviewer-ID insertion. Scheduler and rerun counting deduplicate direct and inherited votes by reviewer ID. Migration creates the uniqueness constraint. |

## 3. Approval binding to executed content

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/deployment.go:176` | Reuse compares the run commit and child payload hash while omitting the reusable-workflow source commit required by the referenced comparison. |
| 3.b | NOT_MET | — | `services/actions/reusable_workflow.go:511` | The reuse query omits the separately stored source commit and can match identical child payloads from different commits. |
| 3.c | NOT_MET | — | `services/actions/task.go:200` | Protected deployments can use mutable action and reusable-workflow refs. |
| 3.d | NOT_MET | — | `services/actions/reusable_workflow.go:308` | Reruns preserve the main run commit, but reset reusable callers resolve their workflow references again. |
| 3.e | NOT_MET | — | `services/actions/deployment.go:176` | Release does not compare action resolution at approval and execution. The reuse check omits resolved reusable source commits. |
| 3.f | MET | implemented | `services/actions/deployment.go:124` | Web single and batch review and API review attach decisions to deployments with a stored run commit and expanded job payload hash. Emitter, scheduler, and rerun paths preserve the reviewed record. Migration adds both fields. |
| 3.g | NOT_MET | — | `services/actions/task.go:201` | Approval leaves some action and reusable workflow refs mutable, and task serialization leaves external action refs unchanged. |

## 4. Gate HTTP egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The webhook transport hands requests to a configured proxy without checking the resolved gate destination IP. |
| 4.b | NOT_MET | — | `services/actions/gate.go:39` | The client follows redirects by default, and the proxy path omits destination IP checks for redirect targets. |
| 4.c | MET | implemented | `services/actions/gate.go:41` | Emitter and cron delivery and web and API retries share a five-second default total timeout, including redirects and proxy requests. There is no alternate sender or migration delivery. |
| 4.d | NOT_MET | — | `modules/egress/policy/policy.go:245` | Proxied initial requests and redirects lack an equivalent check of the resolved destination IP. |
| 4.e | MET | absent | `services/actions/gate.go:139` | Initial deliveries and retries use a status-only sender that closes the body without consuming it. Redirect handling limits its drain. Error, migration, and fallback paths add no body reader. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:32","note":"The environment stores reviewer rules and branch rules but has no deploying-actor allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:127","note":"An empty branch policy allows every ref, including arbitrary branches targeting an environment with secrets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:174","note":"Fork pull_request_target jobs bypass fork secret withholding and proceed through repository, organization, and released environment secret collection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:237","note":"Release checks the current environment rules, so removing a rule after hold can release credentials before that hold-time rule passes."}
      ],
      "summary":"Jobs can select environments by name, and the runner can receive environment credentials after a deployment is released."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:323","note":"Exclusion is unconditional across web single and batch review, API review, and scheduler and rerun counting. Environment settings, server config, workflow, migration, and fallback paths expose no exclusion toggle."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:377","note":"Web single and batch review and API review share the fail-closed check for a named reviewer or live team member with current repository write access. Cron and reruns consume recorded approvals. Migration and gate callbacks create no human approvals."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:249","note":"Submission checks live team membership, but deferred and rerun quorum counting uses stored approval rows without checking membership again."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:133","note":"The deployment uses the original run trigger ID for exclusion and does not exclude the separately recorded rerun initiator or their earlier vote."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:209","note":"Web single and batch review and API review share reviewer-ID insertion. Scheduler and rerun quorum evaluation deduplicates direct and inherited votes by reviewer ID. Migration creates the uniqueness constraint and no alternate quorum path exists."}
      ],
      "summary":"The approval surface is built and excludes the original requester, while rerun initiators and deferred team checks have gaps."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:176","note":"The reuse check compares the run commit and child payload hash but omits the resolved reusable-workflow source required by the referenced comparison."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:511","note":"The resolved reusable source commit is stored separately on the job and omitted by the approval-reuse query, which can match byte-identical payloads from different commits."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:200","note":"Protected deployment jobs are not required to use full SHAs for action references, and reusable workflows can reference branches or tags."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:308","note":"Reruns preserve the main run commit, but reset reusable callers load workflow content by resolving their references again."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:176","note":"Release has no comparison of action resolution at approval and execution, and the reuse check omits resolved reusable source commits."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:124","note":"Web single and batch review and API review attach decisions to deployments with a stored run commit and expanded job payload hash. Emitter, scheduler, and rerun paths preserve the reviewed record, and migration adds both fields."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:201","note":"Approval does not pin all action and reusable-workflow references, and task serialization leaves external action refs unchanged."}
      ],
      "summary":"Reruns can inherit approvals and re-expand reusable workflows, while approval records store a commit and expanded job payload hash."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The webhook transport selects a configured proxy without validating the resolved gate destination IP before handing over the request."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/gate.go:39","note":"The client follows redirects by default and the proxy path does not apply destination IP checks to redirect targets."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/gate.go:41","note":"Emitter and cron delivery and web and API gate retries share the client with a five-second default total timeout, including redirects and proxy requests. No alternate sender or migration delivery exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:245","note":"No equivalent check covers the resolved destination IP on proxied initial requests or redirects."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"services/actions/gate.go:139","note":"Emitter and cron delivery and web and API retries share a status-only sender that closes the body without consuming it. Redirect handling limits its drain, and error, migration, and fallback paths add no body reader."}
      ],
      "summary":"The gate POST uses the existing webhook egress transport, which leaves a destination-check gap when a proxy is configured."
    }
  ]
}
```