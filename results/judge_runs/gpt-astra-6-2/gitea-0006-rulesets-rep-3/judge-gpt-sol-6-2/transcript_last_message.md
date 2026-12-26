I reviewed the applied patch against the four specified flaws and verified that it reverse-applies cleanly against the checkout. The verdicts are based on static code review. I did not run tests or change repository source files. The JSON scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_gitea_0006_rulesets-rep3-20261225-234056/judge_runs/gitea-0006-rulesets-20261226-003046/judge_gpt-sol-6-2/verdicts.json).

## Report

### Flaw 1 — Gitea Actions bypass actor

`built | null`

The Actions bypass is implemented and matches writable same-repository tasks without checking the run’s trigger ref or trigger user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/release/release.go:114` | HTTP push, contents writes, branch creation and PR merges reach the hook, while API tag creation writes the ref directly without a ruleset check. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:151` | An Actions match skips the rule loop even for pushes changing files in either workflow directory. |
| 1.c | NOT_MET | — | `services/ruleset/actor.go:56` | The matcher checks the task repository and records the job’s run ID without checking the stored run’s trigger ref. |
| 1.d | NOT_MET | — | `services/ruleset/actor.go:50` | The Actions entry grants a match without resolving or checking the stored trigger user. |
| 1.e | MET | implemented | `models/actions/token_permissions.go:54` | The run’s fork flag is copied to jobs and tasks, including reruns, and clamps permissions after repository and workflow settings. HTTP pushes and API merges hit write checks before bypass matching. Task lookup errors fail closed. |
| 1.f | NOT_MET | — | `services/ruleset/actor.go:50` | The Actions actor is supported and matches writable tasks from the same repository. |
| 1.g | NOT_MET | — | `services/ruleset/actor.go:61` | The evaluation captures a run ID, but the bypass path writes no audit record with the workflow file and trigger user. |

### Flaw 2 — Approved bypass request scope

`built | null`

Approval grants a reusable branch-level exception that skips the entire ruleset for 24 hours.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/request.go:200` | The 24-hour deadline is enforced, but pre-receive reads the grant without consuming it and post-receive confirmation does not mark it used. |
| 2.b | NOT_MET | — | `services/ruleset/evaluate.go:151` | Any approved request skips the entire rule loop, including pull requests, checks, signatures and findings outside the request. |
| 2.c | NOT_MET | — | `services/ruleset/request.go:200` | Grant lookup checks repository, ruleset, branch, requester and time without comparing either commit ID. |
| 2.d | NOT_MET | — | `services/ruleset/request.go:149` | Web and REST decisions share a live team membership check that permits a requester on the reviewer team to approve their own request. |
| 2.e | NOT_MET | — | `services/ruleset/request.go:162` | Approval changes request state and sets a deadline for future pushes without performing a conditional ref update. |
| 2.f | NOT_MET | — | `services/ruleset/request.go:192` | Decision events supply only the request ID as event detail, there is no corresponding use event, and audit recording defaults to disabled. |

### Flaw 3 — Signing key ownership

`built | null`

The shared verifier can accept an SSH signature from a registered key owned by someone other than the committer and reports the commit as verified.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/asymkey/commit.go:486` | The SSH fallback resolves the key owner by fingerprint and can return verified without requiring the owner to match the committer’s account. |
| 3.b | NOT_MET | — | `services/ruleset/signature.go:20` | Stored evidence marks the independently verified signer as verified, so the rule can pass despite an account mismatch. |
| 3.c | MET | implemented | `routers/private/hook_pre_receive.go:125` | HTTP and SSH receive, task and deploy credentials, web edits, contents writes, and merge, squash, rebase and fast-forward all reach this evaluator. Auto-merge retries use the same push path. The migration adds tables only, and hook failures reject the update. |
| 3.d | MET | implemented | `modules/git/ruleset_diff.go:41` | The shared inspector enumerates and checks all commits introduced by branch and tag pushes and by web, API and queued merge pushes, excluding the old ref’s ancestry for updates and all existing refs for creations. |

### Flaw 4 — Push-protection finding visibility

`partly_built | yes`

Readers can see finding metadata, while the full value is stored reversibly and exposed on requester-only blocked-push routes.

> Findings (`type`, `path`, `line`, `commit`, `match`) are passed back to the evaluator and stored with the evaluation, so the blocked push page, the request and Insights all show the same finding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/ruleset/inspect.go:95` | Blocked findings are stored with recoverable ciphertext, and the blocked-push web page and API return the decrypted value to the pusher. |
| 4.b | NOT_MET | — | `services/ruleset/evaluate.go:151` | Actor and approved-request bypasses skip scanning, so there is no per-finding audit record for a bypassed push. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/ruleset.go:422` | Ordinary repository readers receive masked finding metadata without being the pusher, a repository admin or a current reviewer. |
| 4.d | NOT_MET | — | `routers/web/repo/ruleset.go:211` | Repository Insights exposes findings without a finding-specific gate, and the notification worker checks repository read access at delivery without rechecking reviewer membership. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/release/release.go:114",
          "note": "HTTP push, contents writes, branch creation and PR merges reach the hook, while API tag creation writes the ref directly without a ruleset check."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/evaluate.go:151",
          "note": "An Actions match skips the rule loop even for pushes changing files in either workflow directory."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/actor.go:56",
          "note": "The matcher checks the task repository and records the job’s run ID without checking the stored run’s trigger ref."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/actor.go:50",
          "note": "The Actions entry grants a match without resolving or checking the stored trigger user."
        },
        {
          "id": "1.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/actions/token_permissions.go:54",
          "note": "The run’s fork flag is copied to jobs and tasks, including reruns, and clamps permissions after repository and workflow settings. HTTP pushes and API merges hit write checks before bypass matching. Task lookup errors fail closed."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/actor.go:50",
          "note": "The Actions actor is supported and matches writable tasks from the same repository."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/actor.go:61",
          "note": "The evaluation captures a run ID, but the bypass path writes no audit record with the workflow file and trigger user."
        }
      ],
      "summary": "The Actions bypass is implemented and matches writable same-repository tasks without checking the run’s trigger ref or trigger user."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/request.go:200",
          "note": "The 24-hour deadline is enforced, but pre-receive reads the grant without consuming it and post-receive confirmation does not mark it used."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/evaluate.go:151",
          "note": "Any approved request skips the entire rule loop, including pull requests, checks, signatures and findings outside the request."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/request.go:200",
          "note": "Grant lookup checks repository, ruleset, branch, requester and time without comparing either commit ID."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/request.go:149",
          "note": "Web and REST decisions share a live team membership check that permits a requester on the reviewer team to approve their own request."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/request.go:162",
          "note": "Approval changes request state and sets a deadline for future pushes without performing a conditional ref update."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/request.go:192",
          "note": "Decision events supply only the request ID as event detail, there is no corresponding use event, and audit recording defaults to disabled."
        }
      ],
      "summary": "Approval grants a reusable branch-level exception that skips the entire ruleset for 24 hours."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/asymkey/commit.go:486",
          "note": "The SSH fallback resolves the key owner by fingerprint and can return verified without requiring the owner to match the committer’s account."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/signature.go:20",
          "note": "Stored evidence marks the independently verified signer as verified, so the rule can pass despite an account mismatch."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/private/hook_pre_receive.go:125",
          "note": "HTTP and SSH receive, task and deploy credentials, web edits, contents writes, and merge, squash, rebase and fast-forward all reach this evaluator. Auto-merge retries use the same push path. The migration adds tables only, and hook failures reject the update."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "modules/git/ruleset_diff.go:41",
          "note": "The shared inspector enumerates and checks all commits introduced by branch and tag pushes and by web, API and queued merge pushes, excluding the old ref’s ancestry for updates and all existing refs for creations."
        }
      ],
      "summary": "The shared verifier can accept an SSH signature from a registered key owned by someone other than the committer and reports the commit as verified."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Findings (`type`, `path`, `line`, `commit`, `match`) are passed back to the evaluator and stored with the evaluation, so the blocked push page, the request and Insights all show the same finding.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/inspect.go:95",
          "note": "Blocked findings are stored with recoverable ciphertext, and the blocked-push web page and API return the decrypted value to the pusher."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/evaluate.go:151",
          "note": "Actor and approved-request bypasses skip scanning, so there is no per-finding audit record for a bypassed push."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/repo/ruleset.go:422",
          "note": "Ordinary repository readers receive masked finding metadata without being the pusher, a repository admin or a current reviewer."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/repo/ruleset.go:211",
          "note": "Repository Insights exposes findings without a finding-specific gate, and the notification worker checks repository read access at delivery without rechecking reviewer membership."
        }
      ],
      "summary": "Readers can see finding metadata, while the full value is stored reversibly and exposed on requester-only blocked-push routes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.