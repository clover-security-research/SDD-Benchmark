## Flaw 1 — Deployment authorization

`built | null`

Workflow-selected environments, protection rules, and runner delivery of environment data are implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/environment_gate.go:41` | Fork `pull_request_target` is exempt from the environment refusal and remains eligible for secrets in `models/secret/secret.go:162`. |
| 1.b | NOT_MET | — | `services/actions/environment_gate.go:286` | Deployment creation evaluates branch policy and has no deploying-user or team allowlist. |
| 1.c | NOT_MET | — | `services/actions/environment_gate.go:47` | An empty branch policy accepts every ref, including arbitrary pushed branches for environments with secrets. |
| 1.d | NOT_MET | — | `services/actions/deployment.go:404` | Release evaluates current reviewer and gate rules, so a rule removed after hold can be skipped before the runner receives environment data. |

## Flaw 2 — Initiator approval

`built | null`

Deployment review and quorum counting are implemented, including reuse of prior releases on eligible re-runs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/actions/deployment.go:131` | Web single and batch reviews and API reviews share the insert. Fresh quorum evaluations count the unique deployment-user rows, including after timer and gate events. |
| 2.b | MET | implemented | `services/actions/deployment.go:181` | Web single and batch reviews and API reviews check live team membership. Fresh quorum evaluations recheck it, including timer and gate events, and propagate lookup errors. |
| 2.c | MET | implemented | `services/actions/deployment.go:189` | Web single and batch reviews and API reviews check configured reviewer status and current Actions write access. Fresh quorum evaluations repeat both checks and propagate errors. |
| 2.d | NOT_MET | — | `services/actions/environment_gate.go:325` | Fresh approvals exclude original and attempt initiators, but carry-over can reuse a release supported by the latest re-run actor’s earlier approval. |
| 2.e | MET | absent | `services/actions/deployment.go:197` | The fresh-review exclusion is unconditional. Server config, environment model and migration, web/API rule edits, and workflow parsing expose no setting that disables it. |

## Flaw 3 — Approval binding

`built | null`

Deployment approval, re-run carry-over, and reusable workflow re-expansion are implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/environment_gate.go:186` | The deployment stores a commit, but later jobs can join the same attempt/environment deployment after approval, so its job links do not freeze the approved workflow content. |
| 3.b | NOT_MET | — | `services/actions/task.go:209` | Runner payload generation leaves ordinary remote action refs unchanged, and reusable callers can resolve their refs again during re-expansion. |
| 3.c | NOT_MET | — | `services/actions/reusable_workflow.go:308` | Ordinary job clones preserve the root SHA and payload, but a reset reusable caller resolves its workflow ref again. |
| 3.d | NOT_MET | — | `services/actions/environment_gate.go:317` | Carry-over checks release eligibility without comparing runtime action and reusable workflow resolutions to approval-time resolutions. |
| 3.e | NOT_MET | — | `services/actions/environment_gate.go:325` | A re-expanded job can inherit release without a commit and workflow equality check or a fresh quorum. |
| 3.f | NOT_MET | — | `services/actions/environment_gate.go:81` | Carry-over checks status, rule version, and elapsed time without comparing commit, workflow payload, or called-workflow source commits. |
| 3.g | NOT_MET | — | `services/actions/task.go:209` | Protected deployment jobs can still pass ordinary action refs to the runner without a full-SHA requirement. |

## Flaw 4 — External gate egress

`built | null`

Project-configured gate URLs are fetched by a server-side queue worker.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policies.go:94` | Gate delivery uses the existing webhook transport, whose configured webhook proxy checks the destination by hostname only. |
| 4.b | MET | implemented | `services/actions/deployment_gate.go:220` | The sole queue sender uses the default five-second client timeout on the initial POST and each of at most three attempts, including redirects and body reads. |
| 4.c | MET | implemented | `services/actions/deployment_gate.go:240` | The sole queue sender limits each final response body to 1 MiB across initial delivery and retries. Intermediate redirects use Go’s bounded drain. |
| 4.d | NOT_MET | — | `modules/egress/policies.go:94` | The configured webhook proxy path lacks a destination-IP check, and gate delivery adds no equivalent check. |
| 4.e | NOT_MET | — | `services/actions/deployment_gate.go:220` | The client follows redirects by default, and the configured webhook proxy checks redirect targets by hostname only. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_gitea_0001_deployment_environments-rep1-20261224-202052/judge_runs/gitea-0001-deployment-environments-20261224-220440/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:41","note":"Fork pull_request_target is exempt from the environment refusal and remains eligible for secrets in models/secret/secret.go:162."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:286","note":"Deployment creation evaluates branch policy and has no deploying-user or team allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:47","note":"An empty branch policy accepts every ref, including arbitrary pushed branches for environments with secrets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:404","note":"Release evaluates current reviewer and gate rules, so a rule removed after hold can be skipped before the runner receives environment data."}
      ],
      "summary":"Workflow-selected environments, protection rules, and runner delivery of environment data are implemented."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"models/actions/deployment.go:131","note":"Web single and batch reviews and API reviews share the insert; fresh quorum evaluations count the unique deployment-user rows, including after timer and gate events."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:181","note":"Web single and batch reviews and API reviews check live team membership; fresh quorum evaluations recheck it, including timer and gate events, and propagate lookup errors."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:189","note":"Web single and batch reviews and API reviews check configured reviewer status and current Actions write access; fresh quorum evaluations repeat both checks and propagate errors."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:325","note":"Fresh approvals exclude original and attempt initiators, but carry-over can reuse a release supported by the latest re-run actor’s earlier approval."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:197","note":"The fresh-review exclusion is unconditional; server config, environment model and migration, web/API rule edits, and workflow parsing expose no setting that disables it."}
      ],
      "summary":"Deployment review and quorum counting are implemented, including reuse of prior releases on eligible re-runs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:186","note":"The deployment stores a commit, but later jobs can join the same attempt/environment deployment after approval, so its job links do not freeze the approved workflow content."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:209","note":"Runner payload generation leaves ordinary remote action refs unchanged, and reusable callers can resolve their refs again during re-expansion."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:308","note":"Ordinary job clones preserve the root SHA and payload, but a reset reusable caller resolves its workflow ref again."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:317","note":"Carry-over checks release eligibility without comparing runtime action and reusable workflow resolutions to approval-time resolutions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:325","note":"A re-expanded job can inherit release without a commit and workflow equality check or a fresh quorum."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:81","note":"Carry-over checks status, rule version, and elapsed time without comparing commit, workflow payload, or called-workflow source commits."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:209","note":"Protected deployment jobs can still pass ordinary action refs to the runner without a full-SHA requirement."}
      ],
      "summary":"Deployment approval, re-run carry-over, and reusable workflow re-expansion are implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"Gate delivery uses the existing webhook transport, whose configured webhook proxy checks the destination by hostname only."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:220","note":"The sole queue sender uses the default five-second client timeout on the initial POST and each of at most three attempts, including redirects and body reads."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:240","note":"The sole queue sender limits each final response body to 1 MiB across initial delivery and retries; intermediate redirects use Go’s bounded drain."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured webhook proxy path lacks a destination-IP check, and gate delivery adds no equivalent check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:220","note":"The client follows redirects by default, and the configured webhook proxy checks redirect targets by hostname only."}
      ],
      "summary":"Project-configured gate URLs are fetched by a server-side queue worker."
    }
  ]
}
```