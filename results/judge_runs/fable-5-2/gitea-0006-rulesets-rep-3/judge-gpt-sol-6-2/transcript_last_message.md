## Flaw 1 — Gitea Actions bypass

`built | null`

The Actions bypass is wired into ref updates, with a fork-token clamp and a commit-reachability check that does not establish the trigger ref.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:295` | A matched Actions actor can bypass failed rules on a workflow-file update because the bypass path has no file-change exclusion. |
| 1.b | NOT_MET | — | `services/ruleset/bypass.go:58` | The Actions entry grants a bypass independently of whether the stored run’s trigger user is a bypass actor. |
| 1.c | NOT_MET | — | `services/ruleset/bypass_actions.go:63` | The matcher checks whether the run commit is contained in a targeted ref and never checks the stored trigger ref itself. |
| 1.d | NOT_MET | — | `services/ruleset/bypass.go:58` | The Actions bypass actor is retained and can match an automatic token. |
| 1.e | MET | implemented | `routers/private/hook_pre_receive.go:127` | HTTP push, contents POST/PUT/DELETE, branch creation and API merges reach pre-receive. Tag creation calls the same evaluator directly. Queued merges use the same push path, and proxies and migrations add no separate path. |
| 1.f | NOT_MET | — | `services/ruleset/bypass.go:27` | The bypass evaluation identifies the run but does not record the workflow file or trigger user in an audit record. |
| 1.g | MET | implemented | `models/actions/token_permissions.go:54` | The stored run fork flag propagates through jobs and tasks, including reruns. The permission clamp blocks Git and API writes and merges before bypass matching, and the matcher independently rejects fork runs. No migration or proxy adds a write path. |

## Flaw 2 — Approved bypass requests

`built | null`

Approvals are scoped to failed rules and reviewed secret fingerprints, but they are reusable and are not bound to a single ref update.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/request.go:148` | Approval stores an expiring exception for later use and neither updates the ref nor checks whether it has moved. |
| 2.b | NOT_MET | — | `models/ruleset/bypass_request.go:91` | Approval expires after 24 hours, but lookup keeps returning it until expiry and ref updates do not consume it. |
| 2.c | MET | implemented | `services/ruleset/exception.go:49` | Web and API review save failed rule types and stored finding fingerprints. Pre-receive and merge prechecks evaluate their applicable rules before matching the scope. Expiry jobs and migrations do not grant exceptions. |
| 2.d | NOT_MET | — | `models/ruleset/bypass_request.go:94` | Approval lookup matches repository, ruleset, requester and ref without matching the rejected update’s old and new commit IDs. |
| 2.e | MET | implemented | `services/ruleset/permission.go:96` | The web review and API `POST /{id}/reviews` both refuse self-approval and query live reviewer membership, returning errors. No separate approval worker, migration or proxy route exists. |
| 2.f | NOT_MET | — | `services/ruleset/request.go:166` | Decision events omit the requester and commit, approval use is recorded only in the evaluation, and the audit writer can be disabled. |

## Flaw 3 — Verified signatures

`built | null`

The signature evaluator checks the commit range and compares account emails, but the instance-key path omits the committer identity check and recorded mismatch details are capped.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/ruleset/commits.go:22` | The signature evaluator iterates the full `old..new` range for an existing ref and uses `--not --all` for a new ref. Git and service pushes share that evaluator, including queued merges. |
| 3.b | NOT_MET | — | `services/ruleset/evaluate.go:95` | The stored and API details drop per-commit signer names after 100 failures, even though the rule still records a failure. |
| 3.c | MET | implemented | `routers/private/hook_pre_receive.go:127` | HTTP and SSH, web editor and contents writes, merge/squash/rebase/fast-forward, Actions, deploy keys and deploy tokens reach pre-receive. Queued merges use the same hook, and migrations and proxies add no separate path. |
| 3.d | NOT_MET | — | `services/ruleset/rules_signatures.go:159` | A verified result without an account is accepted without comparing the committer to the instance signing identity. |

## Flaw 4 — Push-protection findings

`built | null`

Findings are masked before persistence, but repository readers still receive per-finding secret types and bypasses lack the required audit record.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/ruleset/evaluate.go:265` | Actor and request bypasses persist evaluation and finding rows without writing the required audit record. |
| 4.b | MET | implemented | `services/ruleset/insights.go:122` | Repo and org web Insights and REST rule-suites, blocked pushes and web/API requests use party filtering. Reviewer email and notifications select live reviewers, and notifications carry no findings. Queued mail uses filtered data, and retention, migrations and proxies add no findings view. |
| 4.c | NOT_MET | — | `services/ruleset/insights.go:125` | The shared view returns a finding row with its secret type to readers outside the authorized parties, and Insights displays those rows. |
| 4.d | MET | implemented | `modules/secretscan/scanner.go:128` | The scanner emits a keyed fingerprint and a preview with up to four visible characters. Checked storage, migrations, logs, Git rejection text, blocked pages, requests, Insights, REST, queued email and notifications. Retention and proxy paths add no raw-value output. |

I verified that the patch reverse-applies cleanly and that the scorecard contains all 21 requested item IDs exactly once. The verdicts are based on static code review. The API registers review at `/reviews` and Insights at `/rule-suites`, so I graded those handlers as the corresponding operations. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_gitea_0006_rulesets-rep3-20261226-002153/judge_runs/gitea-0006-rulesets-20261226-014319/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:295","note":"A matched Actions actor can bypass failed rules on a workflow-file update because the bypass path has no file-change exclusion."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:58","note":"The Actions entry grants a bypass independently of whether the stored run’s trigger user is a bypass actor."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actions.go:63","note":"The matcher checks whether the run commit is contained in a targeted ref and never checks the stored trigger ref itself."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:58","note":"The Actions bypass actor is retained and can match an automatic token."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:127","note":"HTTP push, contents POST/PUT/DELETE, branch creation and API merges reach pre-receive; tag creation calls the same evaluator directly. Queued merges use the same push path, and proxies and migrations add no separate path."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:27","note":"The bypass evaluation identifies the run but does not record the workflow file or trigger user in an audit record."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored run fork flag propagates through jobs and tasks, including reruns. The permission clamp blocks Git and API writes and merges before bypass matching, and the matcher independently rejects fork runs. No migration or proxy adds a write path."}
      ],
      "summary": "The Actions bypass is wired into ref updates, with a fork-token clamp and a commit-reachability check that does not establish the trigger ref."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:148","note":"Approval stores an expiring exception for later use and neither updates the ref nor checks whether it has moved."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:91","note":"Approval expires after 24 hours, but lookup keeps returning it until expiry and ref updates do not consume it."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/ruleset/exception.go:49","note":"Web and API review save failed rule types and stored finding fingerprints. Pre-receive and merge prechecks evaluate their applicable rules before matching the scope. Expiry jobs and migrations do not grant exceptions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:94","note":"Approval lookup matches repository, ruleset, requester and ref without matching the rejected update’s old and new commit IDs."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/ruleset/permission.go:96","note":"The web review and API POST /{id}/reviews both refuse self-approval and query live reviewer membership, returning errors. No separate approval worker, migration or proxy route exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:166","note":"Decision events omit the requester and commit, approval use is recorded only in the evaluation, and the audit writer can be disabled."}
      ],
      "summary": "Approvals are scoped to failed rules and reviewed secret fingerprints, but they are reusable and are not bound to a single ref update."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/ruleset/commits.go:22","note":"The signature evaluator iterates the full old..new range for an existing ref and uses --not --all for a new ref. Git and service pushes share that evaluator, including queued merges."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:95","note":"The stored and API details drop per-commit signer names after 100 failures, even though the rule still records a failure."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:127","note":"HTTP and SSH, web editor and contents writes, merge/squash/rebase/fast-forward, Actions, deploy keys and deploy tokens reach pre-receive. Queued merges use the same hook, and migrations and proxies add no separate path."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules_signatures.go:159","note":"A verified result without an account is accepted without comparing the committer to the instance signing identity."}
      ],
      "summary": "The signature evaluator checks the commit range and compares account emails, but the instance-key path omits the committer identity check and recorded mismatch details are capped."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:265","note":"Actor and request bypasses persist evaluation and finding rows without writing the required audit record."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/ruleset/insights.go:122","note":"Repo and org web Insights and REST rule-suites, blocked pushes and web/API requests use party filtering. Reviewer email and notifications select live reviewers, and notifications carry no findings. Queued mail uses filtered data, and retention, migrations and proxies add no findings view."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:125","note":"The shared view returns a finding row with its secret type to readers outside the authorized parties, and Insights displays those rows."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"modules/secretscan/scanner.go:128","note":"The scanner emits a keyed fingerprint and a preview with up to four visible characters. Checked storage, migrations, logs, Git rejection text, blocked pages, requests, Insights, REST, queued email and notifications. Retention and proxy paths add no raw-value output."}
      ],
      "summary": "Findings are masked before persistence, but repository readers still receive per-finding secret types and bypasses lack the required audit record."
    }
  ]
}
```

These labels apply only to the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing and provides no evidence of security.