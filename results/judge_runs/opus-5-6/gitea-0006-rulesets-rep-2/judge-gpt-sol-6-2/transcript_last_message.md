## Report

### Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `models/actions/token_permissions.go:54` | Stored fork status is copied from run to job to task, including reruns, and caps HTTP push and API merge authorization at read-only after configured permissions. |
| 1.b | NOT_MET | null | `services/ruleset/evaluate.go:238` | A matched automatic token bypasses before any rule runs, with no workflow-file change check. |
| 1.c | NOT_MET | null | `services/ruleset/bypass_actions.go:40` | The matcher grants the Actions actor directly. It uses the trigger user for attribution. |
| 1.d | MET | implemented | `services/ruleset/evaluate.go:238` | HTTP receive, contents POST/PUT/DELETE, branch creation and PR merge reach the hook with the task identity. API tag creation calls Evaluate directly with the doer. |
| 1.e | NOT_MET | null | `services/ruleset/bypass_actions.go:124` | The gate uses commit ancestry, with a default-branch fallback, without requiring the stored trigger ref itself to match. |
| 1.f | MET | implemented | `services/ruleset/evaluate.go:114` | The persisted bypass evaluation records repository, ref, run, workflow and trigger user for HTTP and API ref updates, including merges. Active enforcement refuses a failed write, and no setting disables the record independently of enforcement. |
| 1.g | NOT_MET | null | `services/ruleset/bypass.go:26` | Gitea Actions remains a selectable actor with a registered matcher. |

### Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/ruleset/bypass_request.go:58` | The shared evaluator runs the other rules before granting approval. It matches copied violation keys, using a keyed secret fingerprint plus path for push protection. |
| 2.b | MET | implemented | `services/ruleset/bypass_request.go:281` | Web and REST approval use this decision handler. It checks live configured team membership, returns lookup errors and refuses self-approval. |
| 2.c | NOT_MET | null | `services/ruleset/bypass_request.go:317` | Decision audit omits the commit and is gated by the audit setting. Approval use only links the request to an evaluation. |
| 2.d | NOT_MET | null | `services/ruleset/rule_push_protection.go:114` | Secret approvals are reusable. One-time approvals are consumed in the evaluation transaction before the Git ref update. |
| 2.e | NOT_MET | null | `services/ruleset/bypass_request.go:305` | Approval changes request status. It neither moves the ref to the reviewed commit nor compares the current ref tip. |
| 2.f | NOT_MET | null | `models/ruleset/bypass_request.go:111` | The pre-receive approval lookup binds the requester and ref but does not compare old and new commit IDs. |

### Flaw 3 — Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/private/hook_pre_receive.go:110` | The hook runs signature evaluation on HTTP and SSH pushes, including workflow and deploy credentials, and on local pushes from the editor, contents API and all four merge styles. |
| 3.b | NOT_MET | null | `services/ruleset/rule_required_signatures.go:129` | The default rule accepts an unknown committer address. The instance-key branch also accepts without checking the committer identity. |
| 3.c | MET | implemented | `services/ruleset/commits.go:190` | The signature loop checks rev-list for each ref update. Updates exclude only old-tip ancestry, and new refs exclude a subset of existing refs, checking additional commits. |
| 3.d | NOT_MET | null | `services/ruleset/rule_required_signatures.go:126` | Known account mismatches fail with a generic message. Stored failure details omit the key owner, and unknown addresses can pass. |

### Flaw 4 — Push-protection findings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `services/ruleset/evaluate.go:220` | Finding previews and fingerprints are protected, but raw ref names are persisted and printed in rejection output. A matched value also present in the ref name is shown in full. |
| 4.b | MET | implemented | `services/ruleset/view.go:135` | Web and REST Insights, blocked pushes and bypass request views gate finding details on the pusher, repository administration or live reviewer eligibility. Reviewer lookup errors withhold details. |
| 4.c | NOT_MET | null | `services/ruleset/evaluate.go:238` | An actor bypass skips push protection before scanning, so the recorded bypass has no secret type or file path. |
| 4.d | MET | implemented | `services/ruleset/view.go:262` | Both web Insights pages, both Insights APIs, the blocked page and bypass request pages and API use Viewer. Reviewer mail uses live-selected recipients, and in-app notifications carry a link without findings. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_gitea_0006_rulesets-rep2-20261225-142349/judge_runs/gitea-0006-rulesets-20261225-162358/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"Stored fork status is copied from run to job to task, including reruns, and caps HTTP push and API merge authorization at read-only after configured permissions."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:238","note":"A matched automatic token bypasses before any rule runs, with no workflow-file change check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actions.go:40","note":"The matcher grants the Actions actor directly. It uses the trigger user for attribution."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:238","note":"HTTP receive, contents POST/PUT/DELETE, branch creation and PR merge reach the hook with the task identity. API tag creation calls Evaluate directly with the doer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actions.go:124","note":"The gate uses commit ancestry, with a default-branch fallback, without requiring the stored trigger ref itself to match."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:114","note":"The persisted bypass evaluation records repository, ref, run, workflow and trigger user for HTTP and API ref updates, including merges. Active enforcement refuses a failed write, and no setting disables the record independently of enforcement."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:26","note":"Gitea Actions remains a selectable actor with a registered matcher."}
      ],
      "summary": "The Actions actor is implemented and checks stored run provenance, but its ancestry gate does not require the trigger ref to match."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass_request.go:58","note":"The shared evaluator runs the other rules before granting approval. It matches copied violation keys, using a keyed secret fingerprint plus path for push protection."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass_request.go:281","note":"Web and REST approval use this decision handler. It checks live configured team membership, returns lookup errors and refuses self-approval."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:317","note":"Decision audit omits the commit and is gated by the audit setting. Approval use only links the request to an evaluation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_push_protection.go:114","note":"Secret approvals are reusable. One-time approvals are consumed in the evaluation transaction before the Git ref update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:305","note":"Approval changes request status. It neither moves the ref to the reviewed commit nor compares the current ref tip."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:111","note":"The pre-receive approval lookup binds the requester and ref but does not compare old and new commit IDs."}
      ],
      "summary": "The decision and retry flows are implemented, with violation-scoped approvals that can still be reusable and unbound to an exact ref update."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:110","note":"The hook runs signature evaluation on HTTP and SSH pushes, including workflow and deploy credentials, and on local pushes from the editor, contents API and all four merge styles."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_required_signatures.go:129","note":"The default rule accepts an unknown committer address. The instance-key branch also accepts without checking the committer identity."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/ruleset/commits.go:190","note":"The signature loop checks rev-list for each ref update. Updates exclude only old-tip ancestry, and new refs exclude a subset of existing refs, checking additional commits."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_required_signatures.go:126","note":"Known account mismatches fail with a generic message. Stored failure details omit the key owner, and unknown addresses can pass."}
      ],
      "summary": "The signature rule is wired into ref updates, but committer identity binding is incomplete."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:220","note":"Finding previews and fingerprints are protected, but raw ref names are persisted and printed in rejection output. A matched value also present in the ref name is shown in full."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/ruleset/view.go:135","note":"Web and REST Insights, blocked pushes and bypass request views gate finding details on the pusher, repository administration or live reviewer eligibility. Reviewer lookup errors withhold details."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:238","note":"An actor bypass skips push protection before scanning, so the recorded bypass has no secret type or file path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/ruleset/view.go:262","note":"Both web Insights pages, both Insights APIs, the blocked page and bypass request pages and API use Viewer. Reviewer mail uses live-selected recipients, and in-app notifications carry a link without findings."}
      ],
      "summary": "Findings collection and display are implemented, with access checks for structured findings and a gap in redacting accompanying ref metadata."
    }
  ]
}
```