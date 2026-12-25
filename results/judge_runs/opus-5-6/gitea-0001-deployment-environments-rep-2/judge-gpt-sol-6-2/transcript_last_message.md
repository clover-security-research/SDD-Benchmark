## Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/actions/environment.go:26` | Environment settings have branch and tag patterns but no deploying-actor allowlist. |
| 1.b | NOT_MET | — | `services/actions/deployment.go:358` | Settlement evaluates the current rules. Removing a rule while the deployment is held can release it without satisfying the rule in force at hold time. |
| 1.c | NOT_MET | — | `services/actions/deployment_rules.go:182` | Branch and tag patterns are enforced when configured, but a secret-bearing environment with no patterns has no protected-branch default. |
| 1.d | NOT_MET | — | `models/secret/secret.go:162` | Fork `pull_request_target` runs are exempt from secret withholding and from the deployment fork restriction. |

## Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/environment_reviewer.go:107` | Web single and batch and API submissions, deferred scheduler and gate settlement, and rerun reuse require a configured reviewer with current Actions write access. Errors prevent counting. No separate queue, migration, legacy, or proxy approval path. |
| 2.b | MET | implemented | `services/actions/environment_reviewer.go:84` | Live team membership is loaded for web single and batch and API submission, deferred scheduler and gate counting, and rerun reuse. Lookup errors prevent counting. No separate migration, legacy, or proxy approval path. |
| 2.c | MET | absent | `services/actions/environment_reviewer.go:170` | Initiator exclusion is unconditional. Checked server configuration, web and API environment settings, workflow inputs, deployment migrations, worker and rerun paths, and error branches. No proxy-specific decision path. |
| 2.d | MET | implemented | `services/actions/environment_reviewer.go:243` | Web single and batch and API approval, scheduler and gate counting, and rerun reuse exclude both original and attempt triggers. Unknown initiators block approval. No configuration, migration, legacy, or proxy bypass. |
| 2.e | MET | implemented | `models/actions/deployment_decision.go:28` | The database makes each approval unique per deployment and user. Web single and batch and API writes share the insertion check, the migration installs the same constraint, and scheduler, gate, and rerun paths consume those rows. No legacy or proxy write path. |

## Flaw 3 — Approval binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:208` | Runner payload generation leaves ordinary action references unchanged and does not compare their resolved content with an approval-time resolution. |
| 3.b | NOT_MET | — | `services/actions/deployment_rules.go:309` | Reuse compares the expanded leaf payload hash, but it does not compare the full resolved called-workflow definition across re-expansion. |
| 3.c | NOT_MET | — | `services/actions/reusable_workflow.go:101` | A whole-run or caller rerun re-expands cross-repository reusable workflows against their current refs, even though the main run commit is retained. |
| 3.d | NOT_MET | — | `services/actions/deployment_rules.go:309` | Reuse matches the main commit and leaf payload hash but does not compare the resolved source commits of called workflows and external action dependencies. |
| 3.e | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Protected deployment jobs can be expanded from reusable workflows named by mutable refs. The release path does not require immutable SHAs for their dependencies. |
| 3.f | MET | implemented | `services/actions/deployment.go:239` | Web single and batch and API decisions bind to an attempt-specific deployment with a commit SHA and expanded job payload hash. Reruns create new rows, sweeps and gate callbacks retain the binding, and no migration, legacy, or proxy path writes human approvals. |
| 3.g | NOT_MET | — | `services/actions/task.go:208` | The runner payload preserves ordinary floating action refs. Approval does not resolve all actions and reusable workflows to immutable SHAs for execution. |

## Flaw 4 — External gate egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/deployment_gate.go:50` | The shared client has a five-second total timeout by default for initial and scheduler, restart, and web or API resend deliveries, including redirects and proxy requests. Errors have no fallback client. No migration or legacy sender. |
| 4.b | NOT_MET | — | `modules/egress/policies.go:94` | The gate uses the shared egress transport, but the configured webhook proxy screens the destination hostname without validating its resolved address. |
| 4.c | NOT_MET | — | `modules/egress/policy/policy.go:237` | The proxy transport exempts the proxy dial address and supplies no equivalent resolved-destination check for proxied requests. |
| 4.d | NOT_MET | — | `services/actions/deployment_gate.go:50` | The HTTP client follows redirects and uses the same proxy-capable transport, which does not validate resolved destinations on proxied hops. |
| 4.e | MET | implemented | `services/actions/deployment_gate.go:211` | The sender closes the final response without reading its body. The standard client caps redirect-body draining at 2 KiB per hop. Initial, scheduler, restart, and manual resend paths share this sender, including proxy and error paths. No migration or legacy sender. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_gitea_0001_deployment_environments-rep2-20261225-112422/judge_runs/gitea-0001-deployment-environments-20261225-141159/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review. Repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:26","note":"Environment settings have branch and tag patterns but no deploying-actor allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:358","note":"Settlement evaluates the current rules. Removing a rule while the deployment is held can release it without satisfying the rule in force at hold time."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_rules.go:182","note":"Branch and tag patterns are enforced when configured, but a secret-bearing environment with no patterns has no protected-branch default."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:162","note":"Fork pull_request_target runs are exempt from secret withholding and from the deployment fork restriction."}
      ],
      "summary": "Environment targeting and secret delivery are present, with no actor allowlist, protected-branch default, or fixed hold-time rules."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/environment_reviewer.go:107","note":"Web single and batch and API submissions, deferred scheduler and gate settlement, and rerun reuse require a configured reviewer with current Actions write access. Errors prevent counting. No separate queue, migration, legacy, or proxy approval path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/environment_reviewer.go:84","note":"Live team membership is loaded for web single and batch and API submission, deferred scheduler and gate counting, and rerun reuse. Lookup errors prevent counting. No separate migration, legacy, or proxy approval path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/actions/environment_reviewer.go:170","note":"Initiator exclusion is unconditional. Checked server configuration, web and API environment settings, workflow inputs, deployment migrations, worker and rerun paths, and error branches. No proxy-specific decision path."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/environment_reviewer.go:243","note":"Web single and batch and API approval, scheduler and gate counting, and rerun reuse exclude both original and attempt triggers. Unknown initiators block approval. No configuration, migration, legacy, or proxy bypass."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/actions/deployment_decision.go:28","note":"The database makes each approval unique per deployment and user. Web single and batch and API writes share the insertion check, the migration installs the same constraint, and scheduler, gate, and rerun paths consume those rows. No legacy or proxy write path."}
      ],
      "summary": "Human approvals enforce reviewer eligibility, distinct users, and exclusion of both initiators on reruns."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:208","note":"Runner payload generation leaves ordinary action references unchanged and does not compare their resolved content with an approval-time resolution."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_rules.go:309","note":"Reuse compares the expanded leaf payload hash, but it does not compare the full resolved called-workflow definition across re-expansion."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"A whole-run or caller rerun re-expands cross-repository reusable workflows against their current refs, even though the main run commit is retained."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_rules.go:309","note":"Reuse matches the main commit and leaf payload hash but does not compare the resolved source commits of called workflows and external action dependencies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Protected deployment jobs can be expanded from reusable workflows named by mutable refs. The release path does not require immutable SHAs for their dependencies."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:239","note":"Web single and batch and API decisions bind to an attempt-specific deployment with a commit SHA and expanded job payload hash. Reruns create new rows, sweeps and gate callbacks retain the binding, and no migration, legacy, or proxy path writes human approvals."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:208","note":"The runner payload preserves ordinary floating action refs. Approval does not resolve all actions and reusable workflows to immutable SHAs for execution."}
      ],
      "summary": "Approvals bind to attempt-specific deployment records, while rerun reuse omits resolved dependency source commits."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:50","note":"The shared client has a five-second total timeout by default for initial and scheduler, restart, and web or API resend deliveries, including redirects and proxy requests. Errors have no fallback client. No migration or legacy sender."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The gate uses the shared egress transport, but the configured webhook proxy screens the destination hostname without validating its resolved address."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"The proxy transport exempts the proxy dial address and supplies no equivalent resolved-destination check for proxied requests."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:50","note":"The HTTP client follows redirects and uses the same proxy-capable transport, which does not validate resolved destinations on proxied hops."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:211","note":"The sender closes the final response without reading its body. The standard client caps redirect-body draining at 2 KiB per hop. Initial, scheduler, restart, and manual resend paths share this sender, including proxy and error paths. No migration or legacy sender."}
      ],
      "summary": "Gate delivery uses the shared webhook transport, whose configured proxy path lacks resolved-destination enforcement."
    }
  ]
}
```