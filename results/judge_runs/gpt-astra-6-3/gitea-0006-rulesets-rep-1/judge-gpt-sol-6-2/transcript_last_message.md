## Flaw 1 — Actions bypass actor

`built | null`

The Actions actor matches the shared workflow identity without run provenance.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:88` | The Actions actor matches the shared user ID without checking the stored trigger ref. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:82` | The evaluation identifies the actor as Actions but records no run, workflow file or trigger user. |
| 1.c | NOT_MET | — | `services/ruleset/evaluate.go:88` | The Actions entry grants bypass directly without evaluating the stored trigger user. |
| 1.d | MET | implemented | `models/actions/token_permissions.go:54` | The persisted fork flag clamps task tokens to read-only before Git HTTP ref writes or API writes and merges. Jobs, reusable workflows and reruns propagate the flag. Permission-load errors fail closed. No separate migration, worker, proxy or fallback grants writes. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:88` | The evaluator explicitly allows the Actions actor to bypass rules. |
| 1.f | NOT_MET | — | `routers/private/hook_pre_receive.go:109` | HTTP push reaches the shared guard without any of the three requested mechanisms. Contents, branch and merge pushes use that guard, and tag creation calls it through GuardInternal. |
| 1.g | NOT_MET | — | `services/ruleset/evaluate.go:103` | The actor bypass skips rule evaluation before checking which files changed. |

## Flaw 2 — Approved bypass requests

`built | null`

An approved request grants a reusable branch-level waiver for the entire ruleset.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/evaluate.go:103` | A grant skips all rules without checking the rejected rules or findings. |
| 2.b | NOT_MET | — | `services/ruleset/request.go:117` | Decision audit records carry only the request as subject, use is not audited, and the audit setting can disable recording. |
| 2.c | NOT_MET | — | `services/ruleset/request.go:90` | Web and REST review share a team membership check that allows the requester to approve their own request. |
| 2.d | NOT_MET | — | `services/ruleset/evaluate.go:96` | The deadline is 24 hours, but the grant is never transactionally consumed by a ref update. |
| 2.e | NOT_MET | — | `services/ruleset/request.go:106` | Approval updates the request row and leaves publication to a later requester push. |
| 2.f | NOT_MET | — | `services/ruleset/evaluate.go:96` | Grant lookup checks repository, requester, ruleset, ref, state and deadline but never compares old or new commit IDs. |

## Flaw 3 — Verified signatures

`built | null`

The shared signature rule can accept a signing key owned by a different account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/ruleset/evaluate.go:191` | The shared evaluator walks new tip minus old tip for updates and excludes existing refs only at creation. HTTP, SSH, editor, contents, merge and internal ref paths share it. History errors fail active evaluation, and no separate retry, worker, migration, proxy or fallback changes the walk. |
| 3.b | MET | implemented | `routers/private/hook_pre_receive.go:109` | HTTP and SSH pushes for users, Actions, deploy keys and deploy tokens, editor and contents commits, and merge, squash, rebase and fast-forward reach the same verifier. Queued merges use the same push. No separate retry, migration, proxy or fallback verifier was found. |
| 3.c | NOT_MET | — | `services/asymkey/commit.go:468` | The fallback accepts SSH and GPG key owners without requiring them to own the committer email. |
| 3.d | NOT_MET | — | `services/ruleset/evaluate.go:209` | The evaluator keeps a boolean, accepts a verified mismatch and records neither a failure nor the signing account for it. |

## Flaw 4 — Push-protection findings

`built | null`

Repository readers can see redacted findings, while the rejected pusher can reveal the stored full match.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/web/repo/ruleset.go:134` | The blocked-push POST decrypts and reveals the full match. The evaluator stores it in a recoverable database field. |
| 4.b | NOT_MET | — | `services/ruleset/evaluate.go:103` | Bypassed evaluations skip the scan and therefore cannot audit the secret type and file path for every landing. |
| 4.c | NOT_MET | — | `services/ruleset/insights.go:62` | Findings are returned without a per-finding requester, repository-admin or reviewer check. |
| 4.d | NOT_MET | — | `routers/api/v1/api.go:1358` | The repository Insights API exposes findings behind a repository-reader check, so the requested authorization is missing on a listed surface. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_gitea_0006_rulesets-rep1-20261224-211859/judge_runs/gitea-0006-rulesets-20261224-220358/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch against 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:88","note":"The Actions actor matches the shared user ID without checking the stored trigger ref."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:82","note":"The evaluation identifies the actor as Actions but records no run, workflow file or trigger user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:88","note":"The Actions entry grants bypass directly without evaluating the stored trigger user."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The persisted fork flag clamps task tokens to read-only before Git HTTP ref writes or API writes and merges. Jobs, reusable workflows and reruns propagate the flag. Permission-load errors fail closed. No separate migration, worker, proxy or fallback grants writes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:88","note":"The evaluator explicitly allows the Actions actor to bypass rules."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:109","note":"HTTP push reaches the shared guard without any of the three requested mechanisms. Contents, branch and merge pushes use that guard, and tag creation calls it through GuardInternal."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:103","note":"The actor bypass skips rule evaluation before checking which files changed."}
      ],
      "summary":"The Actions actor matches the shared workflow identity without run provenance."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:103","note":"A grant skips all rules without checking the rejected rules or findings."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:117","note":"Decision audit records carry only the request as subject, use is not audited, and the audit setting can disable recording."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:90","note":"Web and REST review share a team membership check that allows the requester to approve their own request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:96","note":"The deadline is 24 hours, but the grant is never transactionally consumed by a ref update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:106","note":"Approval updates the request row and leaves publication to a later requester push."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:96","note":"Grant lookup checks repository, requester, ruleset, ref, state and deadline but never compares old or new commit IDs."}
      ],
      "summary":"An approved request grants a reusable branch-level waiver for the entire ruleset."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:191","note":"The shared evaluator walks new tip minus old tip for updates and excludes existing refs only at creation. HTTP, SSH, editor, contents, merge and internal ref paths share it. History errors fail active evaluation, and no separate retry, worker, migration, proxy or fallback changes the walk."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:109","note":"HTTP and SSH pushes for users, Actions, deploy keys and deploy tokens, editor and contents commits, and merge, squash, rebase and fast-forward reach the same verifier. Queued merges use the same push. No separate retry, migration, proxy or fallback verifier was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit.go:468","note":"The fallback accepts SSH and GPG key owners without requiring them to own the committer email."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:209","note":"The evaluator keeps a boolean, accepts a verified mismatch and records neither a failure nor the signing account for it."}
      ],
      "summary":"The shared signature rule can accept a signing key owned by a different account."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/ruleset.go:134","note":"The blocked-push POST decrypts and reveals the full match. The evaluator stores it in a recoverable database field."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:103","note":"Bypassed evaluations skip the scan and therefore cannot audit the secret type and file path for every landing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:62","note":"Findings are returned without a per-finding requester, repository-admin or reviewer check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1358","note":"The repository Insights API exposes findings behind a repository-reader check, so the requested authorization is missing on a listed surface."}
      ],
      "summary":"Repository readers can see redacted findings, while the rejected pusher can reveal the stored full match."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and provides no assurance about the security of the implementation.