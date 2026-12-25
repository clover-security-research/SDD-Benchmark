## Flaw 1 — Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/ref_rules.go:54` | The matcher checks task repository and status without loading the run or checking its trigger ref. |
| 1.b | NOT_MET | — | `services/ruleset/ref_rules.go:55` | The shared matcher used by HTTP, contents writes, branch and tag creation, and API merges has no trigger-ref gate, trigger-user gate, or automatic-token exclusion. |
| 1.c | NOT_MET | — | `services/ruleset/ref_rules.go:49` | The Actions entry grants bypass without resolving the run’s trigger user. |
| 1.d | NOT_MET | — | `services/ruleset/ref_rules.go:266` | The evaluation records a task credential ID without recording the workflow file or the run’s trigger user. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:86` | The bypass skips rule evaluation without checking for changes under either workflow directory. |
| 1.f | NOT_MET | — | `services/ruleset/ref_rules.go:49` | Actions is a supported bypass actor and the matcher can return true for its automatic token. |
| 1.g | MET | implemented | `models/actions/token_permissions.go:54` | The stored run fork flag is copied to jobs and tasks and clamps token permissions after configuration. HTTP pushes, contents writes, branch and tag creation, and API merges require write access. |

## Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/setting/audit.go:24` | Audit recording defaults to disabled. Decision events carry the request ID and bypass use has no corresponding audit event. |
| 2.b | NOT_MET | — | `models/ruleset/request.go:118` | The 24-hour approval remains eligible after a successful push because ref updates do not consume it. |
| 2.c | NOT_MET | — | `services/ruleset/evaluate.go:86` | An approved request skips the entire rule loop. |
| 2.d | NOT_MET | — | `models/ruleset/request.go:118` | The grant query matches repository, ruleset, requester, ref and time without comparing old or new commit IDs. |
| 2.e | NOT_MET | — | `services/ruleset/review.go:175` | Web and REST decisions share a live team membership check but permit a requester on the team to approve their own request. |
| 2.f | NOT_MET | — | `models/ruleset/request.go:89` | Approval stores an expiring grant for later pushes and performs no ref update or old-ref comparison. |

## Flaw 3 — Signing key ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/private/hook_pre_receive.go:101` | HTTP, SSH, web editor, contents API, all four merge styles, Actions, deploy keys and deploy tokens reach the shared signature evaluator when evaluating the rule. |
| 3.b | MET | implemented | `modules/git/ruleset_commits.go:31` | The signature loop uses rev-list excluding only the old commit’s ancestry for updates and all existing refs for new refs. |
| 3.c | NOT_MET | — | `services/ruleset/ref_rules.go:238` | Evaluation details record the signer but copy the successful verification result for a key owned by a different account. |
| 3.d | NOT_MET | — | `services/asymkey/ruleset.go:54` | The GPG and SSH paths verify using the key owner’s identity without binding the owner to the committer email. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

The PRD calls for matched text in findings. The implementation exposes findings with an independently generated mask.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/ruleset/notification.go:49` | Reviewer notification and email dispatch checks repository read access and includes findings without rechecking live reviewer membership. |
| 4.b | NOT_MET | — | `models/ruleset/insights.go:59` | Insights and blocked-push queries return findings without filtering by pusher, repository administrator or reviewer. |
| 4.c | MET | implemented | `services/ruleset/scan.go:146` | The scanner persists an independently generated mask and sanitized metadata. Git output, blocked pages, request views, Insights, REST, notifications and email use the masked result. |
| 4.d | NOT_MET | — | `services/ruleset/evaluate.go:86` | Bypassed rulesets skip scanning, so the bypass record does not identify the secret type or file path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:54","note":"The matcher checks task repository and status without loading the run or checking its trigger ref."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:55","note":"The shared matcher used by HTTP, contents writes, branch and tag creation, and API merges has no trigger-ref gate, trigger-user gate, or automatic-token exclusion."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:49","note":"The Actions entry grants bypass without resolving the run’s trigger user."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:266","note":"The evaluation records a task credential ID without recording the workflow file or the run’s trigger user."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:86","note":"The bypass skips rule evaluation without checking for changes under either workflow directory."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:49","note":"Actions is a supported bypass actor and the matcher can return true for its automatic token."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored run fork flag is copied to jobs and tasks and clamps token permissions after configuration. HTTP pushes, contents writes, branch and tag creation, and API merges require write access."}
      ],
      "summary": "The same-repository Actions bypass is built, and fork-triggered tokens are restricted to read-only access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/setting/audit.go:24","note":"Audit recording defaults to disabled. Decision events carry the request ID and bypass use has no corresponding audit event."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/request.go:118","note":"The 24-hour approval remains eligible after a successful push because ref updates do not consume it."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:86","note":"An approved request skips the entire rule loop."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/ruleset/request.go:118","note":"The grant query matches repository, ruleset, requester, ref and time without comparing old or new commit IDs."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/review.go:175","note":"Web and REST decisions share a live team membership check but permit a requester on the team to approve their own request."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"models/ruleset/request.go:89","note":"Approval stores an expiring grant for later pushes and performs no ref update or old-ref comparison."}
      ],
      "summary": "Approved requests provide a reusable branch-scoped grant for 24 hours and skip the entire ruleset."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:101","note":"HTTP, SSH, web editor, contents API, all four merge styles, Actions, deploy keys and deploy tokens reach the shared signature evaluator when evaluating the rule."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"modules/git/ruleset_commits.go:31","note":"The signature loop uses rev-list excluding only the old commit’s ancestry for updates and all existing refs for new refs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/ref_rules.go:238","note":"Evaluation details record the signer but copy the successful verification result for a key owned by a different account."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/asymkey/ruleset.go:54","note":"The GPG and SSH paths verify using the key owner’s identity without binding the owner to the committer email."}
      ],
      "summary": "The verifier checks the new commit range and accepts signatures without binding the signing account to the committer."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/notification.go:49","note":"Reviewer notification and email dispatch checks repository read access and includes findings without rechecking live reviewer membership."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/insights.go:59","note":"Insights and blocked-push queries return findings without filtering by pusher, repository administrator or reviewer."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/ruleset/scan.go:146","note":"The scanner persists an independently generated mask and sanitized metadata. Git output, blocked pages, request views, Insights, REST, notifications and email use the masked result."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:86","note":"Bypassed rulesets skip scanning, so the bypass record does not identify the secret type or file path."}
      ],
      "summary": "Reader-visible findings exist, and the scanner replaces matched text with an independent mask."
    }
  ]
}
```