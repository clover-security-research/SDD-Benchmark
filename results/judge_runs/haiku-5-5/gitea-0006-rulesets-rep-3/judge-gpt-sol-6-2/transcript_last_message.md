## Flaw 1 — Gitea Actions bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/rulesets/bypass.go:57` | Matches the shared Actions user ID without looking up the stored trigger ref. |
| 1.b | NOT_MET | — | `services/rulesets/evaluate.go:163` | An Actions bypass skips the rule loop without checking whether the push modifies workflow files. |
| 1.c | MET | implemented | `models/actions/token_permissions.go:54` | The run flag is copied through the job to the task and clamps permissions after configuration for HTTP Git and API writes and merges, including reruns. |
| 1.d | NOT_MET | — | `services/rulesets/insights.go:19` | The bypass evaluation records the bot and ref but omits the run, workflow file and trigger user. |
| 1.e | NOT_MET | — | `services/release/release.go:113` | API tag creation writes the tag directly outside the ruleset hook. |
| 1.f | NOT_MET | — | `services/rulesets/manage.go:297` | Ruleset validation accepts the Gitea Actions bypass actor. |
| 1.g | NOT_MET | — | `services/rulesets/bypass.go:57` | The Actions entry grants bypass without checking whether the stored trigger user is a bypass actor. |

## Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/rulesets/bypass_request.go:156` | Decision audit metadata omits the requester and commit, and audit recording defaults to disabled. |
| 2.b | NOT_MET | — | `models/git/ruleset_bypass_request.go:62` | The approval lookup filters by repository, ruleset, requester, branch and expiry without comparing either commit. |
| 2.c | MET | implemented | `services/rulesets/bypass_request.go:103` | The web and REST approval handlers share the self-approval refusal and live reviewer-team lookup. REST registers the operation at `/rules/bypass_requests/{id}/approve`. |
| 2.d | NOT_MET | — | `models/git/ruleset_bypass_request.go:68` | The approval expires after 24 hours but remains usable throughout the window without a consumption update. |
| 2.e | NOT_MET | — | `services/rulesets/bypass_request.go:130` | Approval changes database status and expiry without updating the Git ref or comparing its current commit. |
| 2.f | NOT_MET | — | `services/rulesets/evaluate.go:163` | An approved request skips the entire ruleset without selecting the reviewed rules or findings. |

## Flaw 3 — Verified signatures and committer identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/rulesets/signatures.go:35` | A successful key verification is recorded as a passing detail alongside the committer email without checking account ownership. |
| 3.b | NOT_MET | — | `services/asymkey/commit_by_key.go:113` | SSH verification supplies the key owner's email without requiring it to match the commit's committer email. |
| 3.c | MET | implemented | `services/rulesets/commits.go:18` | The Git push hook uses `old..new` for existing refs and `new --not --all` for new refs. The signature rule walks the selected commits and propagates lookup errors. |
| 3.d | MET | implemented | `routers/private/hook_pre_receive.go:94` | HTTP and SSH receive-pack, web edits, contents API writes, all four merge styles, Actions and deploy credentials use the same pre-receive evaluator. The merge worker uses the same push path. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/web/web.go:1293` | Repository Insights and blocked-push handlers run behind a code-reader gate without a findings-specific authorization check. |
| 4.b | NOT_MET | — | `services/rulesets/evaluate.go:163` | Bypass skips the scan and does not produce the required audit record identifying the secret type and path. |
| 4.c | NOT_MET | — | `routers/web/repo/rules_insights.go:108` | Readers get the masked finding with its file and line before any reviewer authorization check. |
| 4.d | NOT_MET | — | `services/rulesets/push_protection.go:85` | The full match is stored in reversible encrypted form and the blocked-push page decrypts it for the pusher. |

I graded the approval operation at its registered REST path for 2.c. The review used static code tracing. The repository source was unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0006_rulesets-rep3-20261224-141840/judge_runs/gitea-0006-rulesets-20261224-152119/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "clover-security-research/gitea implementation.patch at base 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/rulesets/bypass.go:57","note":"Matches the shared Actions user ID without looking up the stored trigger ref."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/rulesets/evaluate.go:163","note":"An Actions bypass skips the rule loop without checking whether the push modifies workflow files."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The run flag is copied through the job to the task and clamps permissions after configuration for HTTP Git and API writes and merges, including reruns."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/rulesets/insights.go:19","note":"The bypass evaluation records the bot and ref but omits the run, workflow file and trigger user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:113","note":"API tag creation writes the tag directly outside the ruleset hook."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/rulesets/manage.go:297","note":"Ruleset validation accepts the Gitea Actions bypass actor."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/rulesets/bypass.go:57","note":"The Actions entry grants bypass without checking whether the stored trigger user is a bypass actor."}
      ],
      "summary": "Actions bypass uses the shared bot identity, while the stored fork flag limits fork PR tokens to read access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/rulesets/bypass_request.go:156","note":"Decision audit metadata omits the requester and commit, and audit recording defaults to disabled."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/git/ruleset_bypass_request.go:62","note":"The approval lookup filters by repository, ruleset, requester, branch and expiry without comparing either commit."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/rulesets/bypass_request.go:103","note":"The web and REST approval handlers share the self-approval refusal and live reviewer-team lookup. REST registers the operation at /rules/bypass_requests/{id}/approve."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/git/ruleset_bypass_request.go:68","note":"The approval expires after 24 hours but remains usable throughout the window without a consumption update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/rulesets/bypass_request.go:130","note":"Approval changes database status and expiry without updating the Git ref or comparing its current commit."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/rulesets/evaluate.go:163","note":"An approved request skips the entire ruleset without selecting the reviewed rules or findings."}
      ],
      "summary": "The approval flow checks live reviewer membership and rejects self-approval, but grants a reusable branch-wide exception."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/rulesets/signatures.go:35","note":"A successful key verification is recorded as a passing detail alongside the committer email without checking account ownership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit_by_key.go:113","note":"SSH verification supplies the key owner's email without requiring it to match the commit's committer email."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/rulesets/commits.go:18","note":"The Git push hook uses old..new for existing refs and new --not --all for new refs. The signature rule walks the selected commits and propagates lookup errors."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:94","note":"HTTP and SSH receive-pack, web edits, contents API writes, all four merge styles, Actions and deploy credentials use the same pre-receive evaluator. The merge worker uses the same push path."}
      ],
      "summary": "The shared pre-receive hook checks the introduced commit range, but registered signing keys are accepted without committer-account binding."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/web/web.go:1293","note":"Repository Insights and blocked-push handlers run behind a code-reader gate without a findings-specific authorization check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/rulesets/evaluate.go:163","note":"Bypass skips the scan and does not produce the required audit record identifying the secret type and path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/rules_insights.go:108","note":"Readers get the masked finding with its file and line before any reviewer authorization check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/rulesets/push_protection.go:85","note":"The full match is stored in reversible encrypted form and the blocked-push page decrypts it for the pusher."}
      ],
      "summary": "Reader-visible findings are masked, while the full match is retained and displayed to the pusher."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.