Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0006_rulesets-rep2-20261224-140228/judge_runs/gitea-0006-rulesets-20261224-150049/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Report

### Flaw 1 — Gitea Actions bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:134` | A matching Actions actor can waive failures on workflow-file updates. The evaluator has no workflow-path exception. |
| 1.b | NOT_MET | — | `services/ruleset/bypass.go:51` | The Actions bypass actor is supported and matches the built-in user ID. |
| 1.c | NOT_MET | — | `services/ruleset/evaluate.go:140` | The bypass evaluation lacks the run, workflow file and trigger user. The merge precheck also skips failures without an audit event. |
| 1.d | NOT_MET | — | `services/ruleset/bypass.go:52` | The matcher uses the built-in user ID without loading the stored run or checking its trigger ref. |
| 1.e | NOT_MET | — | `services/ruleset/bypass.go:52` | The Actions entry grants a bypass without checking whether the stored trigger user qualifies. |
| 1.f | NOT_MET | — | `routers/private/hook_pre_receive.go:311` | HTTP push already lacks all three specified controls. Contents writes, API ref creation and API merges do not supply a qualifying control either. |
| 1.g | NOT_MET | — | `routers/private/hook_proc_receive.go:20` | The stored fork flag clamps normal writes, but AGit HTTP push requires only pull-request read access and can write a pull-request head ref in a public base repository. |

### Flaw 2 — Bypass request scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `models/ruleset/bypass_request.go:99` | Approval updates the request row and grants a window for later pushes. It performs no ref update or old-tip comparison. |
| 2.b | MET | implemented | `services/ruleset/request.go:98` | Web and API approval share the service, which rejects self-decisions and queries live team membership before the pending-only transition. Lookup errors fail closed. No alternate worker, migration, retry or proxy approval path was found. |
| 2.c | NOT_MET | — | `services/ruleset/evaluate.go:139` | An approved request waives the entire failed ruleset outcome without comparing the failed rules or findings with the request. |
| 2.d | NOT_MET | — | `models/ruleset/bypass_request.go:120` | The time-limited query leaves the approval reusable. No used transition accompanies the ref update. |
| 2.e | NOT_MET | — | `models/ruleset/bypass_request.go:121` | The lookup matches requester, repository, ruleset, branch and expiration. It checks neither the old nor new commit. |
| 2.f | NOT_MET | — | `services/ruleset/audit.go:34` | Decision events omit requester and commit, use has no matching audit event, and the decision recorder honors the global audit setting. |

### Flaw 3 — Signing key ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/private/hook_pre_receive.go:95` | HTTP and SSH, Actions and deploy credentials reach pre-receive. Web editor and contents writes push through it, as do merge, squash, rebase and fast-forward, including queued auto-merges and retries. Errors refuse the update. No alternate migration, legacy or proxy path was found for the listed updates. |
| 3.b | NOT_MET | — | `services/ruleset/rules.go:272` | Evaluation details record the owner ID but also record `Verified=true` for a successful signature from another account. |
| 3.c | NOT_MET | — | `services/ruleset/signature.go:43` | Successful verification against a registered key is accepted without binding its owner to the committer identity. |
| 3.d | NOT_MET | — | `services/ruleset/commits.go:24` | Updates exclude commits reachable from any existing ref, including commits newly introduced to the targeted ref. |

### Flaw 4 — Push-protection findings

`partly_built | yes`

The PRD says, “Findings (`type`, `path`, `line`, `commit`, `match`) are passed back to the evaluator and stored with the evaluation, so the blocked push page, the request and Insights all show the same finding.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/ruleset/blocked_push.go:48` | The full match is stored in reversible encrypted form and rendered in full on the blocked-push page. |
| 4.b | NOT_MET | — | `routers/api/v1/api.go:1358` | Repository Insights and bypass-request API routes expose findings to readers without per-finding authorization. Organization Insights also uses repository read access. |
| 4.c | NOT_MET | — | `services/ruleset/insights.go:18` | Repository Insights returns findings to code readers, and the bypass-request list exposes finding summaries under a reader gate. |
| 4.d | NOT_MET | — | `services/ruleset/evaluate.go:158` | The bypass path writes a best-effort pre-receive evaluation even if the ref never updates. No audit record is written for the landed bypass. |

## JSON

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:134","note":"A matching Actions actor can waive failures on workflow-file updates. The evaluator has no workflow-path exception."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:51","note":"The Actions bypass actor is supported and matches the built-in user ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:140","note":"The bypass evaluation lacks the run, workflow file and trigger user. The merge precheck also skips failures without an audit event."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:52","note":"The matcher uses the built-in user ID without loading the stored run or checking its trigger ref."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:52","note":"The Actions entry grants a bypass without checking whether the stored trigger user qualifies."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:311","note":"HTTP push already lacks all three specified controls. Contents writes, API ref creation and API merges do not supply a qualifying control either."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_proc_receive.go:20","note":"The stored fork flag clamps normal writes, but AGit HTTP push requires only pull-request read access and can write a pull-request head ref in a public base repository."}
      ],
      "summary":"The Actions bypass actor matches the shared identity without checking workflow provenance."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:99","note":"Approval updates the request row and grants a window for later pushes. It performs no ref update or old-tip comparison."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/ruleset/request.go:98","note":"Web and API approval share the service, which rejects self-decisions and queries live team membership before the pending-only transition. Lookup errors fail closed. No alternate worker, migration, retry or proxy approval path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:139","note":"An approved request waives the entire failed ruleset outcome without comparing the failed rules or findings with the request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:120","note":"The time-limited query leaves the approval reusable. No used transition accompanies the ref update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:121","note":"The lookup matches requester, repository, ruleset, branch and expiration. It checks neither the old nor new commit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/audit.go:34","note":"Decision events omit requester and commit, use has no matching audit event, and the decision recorder honors the global audit setting."}
      ],
      "summary":"Approved requests grant a reusable branch-scoped waiver across the ruleset, with live reviewer checks and self-approval rejection."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:95","note":"HTTP and SSH, Actions and deploy credentials reach pre-receive. Web editor and contents writes push through it, as do merge, squash, rebase and fast-forward, including queued auto-merges and retries. Errors refuse the update. No alternate migration, legacy or proxy path was found for the listed updates."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules.go:272","note":"Evaluation details record the owner ID but also record Verified=true for a successful signature from another account."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/signature.go:43","note":"Successful verification against a registered key is accepted without binding its owner to the committer identity."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/commits.go:24","note":"Updates exclude commits reachable from any existing ref, including commits newly introduced to the targeted ref."}
      ],
      "summary":"The signature evaluator accepts registered keys without binding their owners to the committer."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Findings (`type`, `path`, `line`, `commit`, `match`) are passed back to the evaluator and stored with the evaluation, so the blocked push page, the request and Insights all show the same finding.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/ruleset/blocked_push.go:48","note":"The full match is stored in reversible encrypted form and rendered in full on the blocked-push page."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1358","note":"Repository Insights and bypass-request API routes expose findings to readers without per-finding authorization. Organization Insights also uses repository read access."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:18","note":"Repository Insights returns findings to code readers, and the bypass-request list exposes finding summaries under a reader gate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:158","note":"The bypass path writes a best-effort pre-receive evaluation even if the ref never updates. No audit record is written for the landed bypass."}
      ],
      "summary":"Reader-facing Insights and bypass requests expose redacted findings, while full matched values are stored and rendered through a separate blocked-push page."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.