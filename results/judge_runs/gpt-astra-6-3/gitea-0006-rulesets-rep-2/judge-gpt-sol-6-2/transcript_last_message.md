## Flaw 1 — Actions bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:43` | The bypass evaluation omits the workflow file and trigger user. |
| 1.b | NOT_MET | — | `services/ruleset/credential.go:25` | The Actions selector matches a running automatic-token task in the repository. |
| 1.c | NOT_MET | — | `services/ruleset/evaluate.go:44` | Actor matching can skip every rule before any check of changed workflow files. |
| 1.d | NOT_MET | — | `services/ruleset/credential.go:30` | Matching checks task repository and status without loading the run’s trigger ref. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:163` | The Actions selector grants bypass directly. User and team selectors use the pusher. |
| 1.f | NOT_MET | — | `routers/private/hook_pre_receive.go:101` | The stored fork flag clamps write permission, but HTTP receive reaches bypass matching before the branch and tag write checks. |
| 1.g | NOT_MET | — | `services/ruleset/credential.go:25` | HTTP push, contents changes, branch and tag creation, and PR merges reach credential matching. It applies none of the three qualifying Actions controls. |

## Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/evaluate.go:174` | Approval remains reusable during its 24-hour window. |
| 2.b | NOT_MET | — | `services/ruleset/evaluate.go:45` | Approval takes the actor bypass path and skips all rules and findings checks. |
| 2.c | NOT_MET | — | `services/ruleset/evaluate.go:174` | Matching never compares the old or new commit in the stored evaluation. |
| 2.d | NOT_MET | — | `services/ruleset/policy.go:140` | The shared web and API decision service checks live reviewer membership but allows self-approval. |
| 2.e | NOT_MET | — | `services/ruleset/policy.go:155` | Decision audit data omits the ruleset, requester, reviewer and commit. Recording can be disabled. |
| 2.f | NOT_MET | — | `services/ruleset/policy.go:143` | Approval changes request status and deadline without updating the ref or checking whether it has moved. |

## Flaw 3 — Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/scan.go:128` | Stored and API details carry the signer ID but record the signing result as verified without failing a committer mismatch. |
| 3.b | NOT_MET | — | `services/asymkey/ruleset.go:43` | The SSH and GPG paths use the key owner as the verification identity without binding that owner to the committer email. |
| 3.c | MET | implemented | `services/ruleset/scan.go:98` | The evaluator visits new-minus-old on updates and new-minus-all-refs on creation across the hook, direct-ref and merge paths. |
| 3.d | MET | implemented | `routers/private/hook_pre_receive.go:101` | HTTP, SSH, web edits, contents API, merge, squash, rebase, fast-forward, Actions and deploy credentials reach the signature evaluator. Auto-merge reuses the merge push. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/ruleset/scan.go:225` | The scanner retains a constant mask for persistence, logs, push output, blocked-push details, Insights, request views, the API, email and notifications. Migration, cleanup and worker paths have no raw finding value to carry. |
| 4.b | NOT_MET | — | `routers/api/v1/repo/ruleset.go:526` | Repository and organization Insights serialize finding rows without finding-specific authorization. The request API also returns evidence. |
| 4.c | NOT_MET | — | `services/ruleset/evaluate.go:79` | Bypassed policies skip detection, so publication tracking lacks the secret type and file path required for the audit record. |
| 4.d | NOT_MET | — | `routers/api/v1/api.go:1356` | Repository read access is enough to retrieve findings through Insights. |

The verdict comes from static code review. I verified that the supplied patch reverse-applies cleanly against the checkout at the specified base commit and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_gitea_0006_rulesets-rep2-20261225-122529/judge_runs/gitea-0006-rulesets-20261225-130426/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch on 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:43","note":"The bypass evaluation records the actor and credential but omits the workflow file and trigger user."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/credential.go:25","note":"The Actions selector matches a running automatic-token task in the repository."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:44","note":"Actor matching can skip every rule before any check of changed workflow files."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/credential.go:30","note":"Matching checks task repository and status without loading the run's trigger ref."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:163","note":"Matching grants the Actions selector directly and uses the pusher for user and team selectors."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:101","note":"The stored fork flag clamps token write permission, but HTTP receive reaches bypass matching before the branch and tag write checks."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/credential.go:25","note":"HTTP push, contents changes, branch and tag creation and PR merges reach credential matching, which applies none of the three qualifying Actions controls."}
      ],
      "summary": "The Actions bypass actor recognizes running tasks in the repository without checking their stored trigger ref or trigger user."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:174","note":"The grant lookup leaves the approval reusable during its 24-hour window."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:45","note":"An approved request takes the same path as an actor bypass and skips all rules and findings checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:174","note":"The request carries the original evaluation, but grant matching never compares its old or new commit."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/policy.go:140","note":"The shared web and API decision service rechecks live reviewer membership but allows an eligible requester to approve their own request."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/policy.go:155","note":"Decision audit data omits the required ruleset, requester, reviewer and commit fields, and recording can be disabled."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/policy.go:143","note":"Approval updates request status and deadline without updating the ref or checking whether the ref has moved."}
      ],
      "summary": "An approved request remains a reusable, ruleset-wide exception for the requester and branch until its deadline."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/scan.go:128","note":"Stored and API details carry the signer ID but record the signing result as verified without failing a committer mismatch."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/asymkey/ruleset.go:43","note":"The SSH and GPG paths accept a registered key using its owner as the verification identity without binding that owner to the committer email."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/ruleset/scan.go:98","note":"The shared evaluator visits new-minus-old on updates and new-minus-all-refs on creation, including hook, direct-ref and merge paths, with no alternate tip-only or retry evaluator."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:101","note":"HTTP, SSH, web edits, contents API, merge, squash, rebase, fast-forward, Actions and deploy credentials reach the signature evaluator; auto-merge reuses the merge push, with no alternate worker or fallback writer for these paths."}
      ],
      "summary": "The rule checks incoming commit history through ref-update paths, but registered keys can verify commits that name another committer."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/ruleset/scan.go:225","note":"The scanner retains a constant mask for DB and logs, push output, blocked-push details, repo/org Insights, request web/API, email and notifications; migration and cleanup handle stored data and worker retries and proxies do not receive raw findings."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/ruleset.go:526","note":"Repository and organization Insights serialize finding rows without a finding-specific authorization check, and request GET similarly returns evidence."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:79","note":"Bypassed policies skip detection, so publication tracking lacks the secret type and file path required for an audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1356","note":"A repository reader can retrieve findings through Insights without a pusher, admin or bypass-reviewer check."}
      ],
      "summary": "Push-protection findings remain visible to repository readers, while the scanner discards the matched text before recording the finding."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.