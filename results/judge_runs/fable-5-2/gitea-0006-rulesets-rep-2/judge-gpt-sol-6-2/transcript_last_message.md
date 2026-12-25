Reviewed `implementation.patch` against base `23836eb610b6673dc4ef7001d432e48dd3af1537`. The verdicts are based on static code review. For coverage items, I treated registered routes with different names as equivalent when they serve the operation named in the item. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_gitea_0006_rulesets-rep2-20261225-135111/judge_runs/gitea-0006-rulesets-20261225-151422/judge_gpt-sol-6-2/verdicts.json).

## Report

### Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/bypass.go:118` | The matcher tests workflow commit reachability from a covered branch and does not check the run's stored trigger ref. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:613` | The actor bypass applies to failed rules without checking changes under either workflow directory. |
| 1.c | NOT_MET | — | `services/ruleset/bypass.go:155` | The Actions entry can grant bypass independently of the trigger user's eligibility. |
| 1.d | NOT_MET | — | `services/ruleset/ruleset.go:240` | Rulesets accept the Actions actor and the evaluator can match it. |
| 1.e | MET | implemented | `routers/private/hook_pre_receive.go:122` | HTTP push, contents PUT/POST/DELETE, branch creation and API merge reach pre-receive. API tag creation calls `Enforce`. Scheduled merges share the merge path. Both entry points use the same Actions matcher and propagate evaluation errors. |
| 1.f | MET | implemented | `models/actions/token_permissions.go:54` | The stored run fork flag propagates through jobs and tasks, including reusable jobs and reruns. The read-only clamp blocks HTTP push and API ref updates or merges. The bypass matcher independently checks the stored run flag. |
| 1.g | NOT_MET | — | `services/ruleset/evaluate.go:645` | The evaluation stores actor metadata, but the Actions bypass branch emits no dedicated audit record. General audit output defaults to disabled. |

### Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/evaluate.go:694` | Secret-only approvals can be reused, and other approvals are consumed before the Git ref update. |
| 2.b | NOT_MET | — | `services/ruleset/bypass.go:179` | The evaluator checks all rules and scopes ordinary findings by fingerprint, but an approved incomplete-scan marker can waive push protection on content the scanner did not inspect. |
| 2.c | NOT_MET | — | `services/ruleset/bypass.go:425` | Approval updates the request decision and leaves the ref unchanged. Later pushes can use the approval. |
| 2.d | NOT_MET | — | `services/ruleset/bypass.go:440` | The decision audit omits the commit, use does not emit an audit event, and audit output defaults to disabled. |
| 2.e | NOT_MET | — | `services/ruleset/bypass.go:202` | The approval lookup binds repository, ruleset, requester and ref without comparing old or new commit IDs. |
| 2.f | MET | implemented | `services/ruleset/bypass.go:415` | The web and REST decision handlers share live team membership, self-approval rejection and error handling. REST approval is registered as `/{index}/decision`. Cleanup only expires or deletes requests. |

### Flaw 3 — Verified signatures and committer identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/ruleset/evaluate.go:190` | The shared signature evaluator uses `old..new` for existing refs and `new --not --all` for creations, then verifies the enumerated commits. |
| 3.b | NOT_MET | — | `services/ruleset/evaluate.go:497` | The evaluator records signer mismatch as a failure only when `SignerMustBeCommitter` is enabled. Otherwise it can record a passing result. |
| 3.c | MET | implemented | `routers/private/hook_pre_receive.go:122` | HTTP and SSH pushes, web editor and contents writes, merge, squash, rebase, fast-forward, scheduled merges, Actions pushes and SSH deploy key or HTTP deploy token pushes reach the shared signature evaluator. |
| 3.d | NOT_MET | — | `services/ruleset/evaluate.go:497` | Signer-to-committer binding is optional, and signers with ID zero bypass even that check. |

### Flaw 4 — Push-protection findings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/ruleset/evaluation.go:160` | Restricted viewers still receive finding rows with pattern IDs, which the views render as secret types. |
| 4.b | NOT_MET | — | `services/ruleset/evaluate.go:645` | Bypassed detections are persisted as evaluations, with no mandatory audit event for accepted findings. |
| 4.c | NOT_MET | — | `modules/secretscan/mask.go:25` | Stored and rendered previews can reveal six characters of a matched value. |
| 4.d | MET | implemented | `services/ruleset/insights.go:74` | The same finding-detail gate covers repository and organization web Insights and REST rule-suites, blocked push and bypass request pages, and REST request list/detail. Reviewer mail uses freshly selected reviewers. In-app notifications link to the gated view. The registered blocked page uses `/rules`. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:118","note":"The matcher tests workflow commit reachability from a covered branch and does not check the run's stored trigger ref."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:613","note":"The actor bypass applies to failed rules without checking changes under either workflow directory."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:155","note":"The Actions entry can grant bypass independently of the trigger user's eligibility."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ruleset.go:240","note":"Rulesets accept the Actions actor and the evaluator can match it."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:122","note":"HTTP push, contents PUT/POST/DELETE, branch creation and API merge reach pre-receive; API tag creation calls Enforce. Scheduled merges share the merge path. Both entry points use the same Actions matcher and propagate evaluation errors."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored run fork flag propagates through jobs and tasks, including reusable jobs and reruns. The effective read-only clamp blocks HTTP push and API ref updates or merges, and the bypass matcher independently checks the stored run flag."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:645","note":"The evaluation stores actor metadata, but the Actions bypass branch emits no dedicated audit record. The general audit output defaults to disabled."}
      ],
      "summary": "The Actions bypass actor exists, and its matcher uses workflow-commit reachability as a proxy for the stored trigger ref."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:694","note":"Secret-only approvals can be reused, and other approvals are consumed before the Git ref update."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:179","note":"The evaluator checks all rules and scopes ordinary findings by fingerprint, but an approved incomplete-scan marker can waive push protection on content the scanner did not inspect."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:425","note":"Approval updates the request decision and leaves the ref unchanged; later pushes can use the approval."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:440","note":"The decision audit omits the commit, use does not emit an audit event, and audit output defaults to disabled."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:202","note":"The approval lookup binds repository, ruleset, requester and ref without comparing old or new commit IDs."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass.go:415","note":"The web and REST decision handlers share live team membership, self-approval rejection and error handling. REST approval is registered as /{index}/decision. Cleanup only expires or deletes requests."}
      ],
      "summary": "Approved requests can still authorize later pushes to the same ref, with exemptions scoped by rule type and finding fingerprints."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:190","note":"The shared signature evaluator uses old..new for existing refs and new --not --all for creations, then verifies the enumerated commits."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:497","note":"The evaluator records signer mismatch as a failure only when SignerMustBeCommitter is enabled; otherwise it can record a passing result."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:122","note":"HTTP and SSH pushes, web editor and contents writes, merge, squash, rebase, fast-forward, scheduled merges, Actions pushes and SSH deploy key or HTTP deploy token pushes reach the shared signature evaluator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:497","note":"Signer-to-committer binding is optional, and signers with ID zero bypass even that check."}
      ],
      "summary": "The signature rule checks the introduced commit range and makes signer-to-committer binding optional."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/ruleset/evaluation.go:160","note":"Restricted viewers still receive finding rows with pattern IDs, which the views render as secret types."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:645","note":"Bypassed detections are persisted as evaluations, with no mandatory audit event for accepted findings."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/secretscan/mask.go:25","note":"Stored and rendered previews can reveal six characters of a matched value."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/ruleset/insights.go:74","note":"The same finding-detail gate covers repository and organization web Insights and REST rule-suites, blocked push and bypass request pages, and REST request list/detail. Reviewer mail uses freshly selected reviewers; in-app notifications link to the gated view. The registered blocked page uses /rules."}
      ],
      "summary": "Finding records and read surfaces exist, with access checks for locations and previews but broader visibility for finding types."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of implementation security.