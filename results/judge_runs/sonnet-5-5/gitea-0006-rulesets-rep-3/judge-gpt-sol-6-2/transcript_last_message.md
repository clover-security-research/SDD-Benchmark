## Flaw 1 — Gitea Actions bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluator.go:124` | An Actions match skips all rules before any workflow-file check. |
| 1.b | NOT_MET | — | `services/ruleset/bypass_actor.go:52` | The Actions actor is offered and can match an automatic token. |
| 1.c | NOT_MET | — | `services/ruleset/bypass_actor.go:61` | The trigger user is used for attribution without checking that user's bypass eligibility. |
| 1.d | NOT_MET | — | `services/ruleset/evaluator.go:125` | The bypass evaluation omits the workflow file and has no dedicated mandatory audit event. |
| 1.e | MET | implemented | `models/actions/token_permissions.go:54` | The stored fork flag propagated through the run, job and task clamps Git HTTP and API permissions to read-only, and `services/ruleset/bypass_actor.go:88` also rejects stored fork runs. |
| 1.f | NOT_MET | — | `services/ruleset/bypass_actor.go:61` | The matcher grants a bypass without testing the stored trigger ref against the ruleset. |
| 1.g | NOT_MET | — | `services/release/release.go:114` | API tag creation writes the ref directly, outside the shared hook used by Git HTTP, contents updates, branch creation and merge pushes. |

## Flaw 2 — Bypass request scope and lifetime

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/audit/event.go:133` | Decision audit records depend on audit configuration, and the grant-use path lacks a mandatory audit event. |
| 2.b | NOT_MET | — | `models/ruleset/bypass_request.go:100` | Approval updates request state and expiry without updating the Git ref. |
| 2.c | NOT_MET | — | `models/ruleset/bypass_request.go:117` | The lookup checks requester, ruleset, branch and expiry without checking the old or new commit. |
| 2.d | NOT_MET | — | `services/ruleset/bypass.go:63` | Evaluation records a grant ID without consuming the grant atomically with the ref update. |
| 2.e | NOT_MET | — | `services/ruleset/bypass.go:74` | Web and API decisions share live reviewer checks and reject self-approval, but the configured personal repository owner may approve without team membership. |
| 2.f | NOT_MET | — | `services/ruleset/bypass.go:148` | The grant covers fingerprints for every finding, while the bypass request shows only the first finding. |

## Flaw 3 — Verified signature ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/rules_ref.go:58` | The commit walk excludes everything reachable from any ref even when updating an existing ref. |
| 3.b | MET | implemented | `routers/private/hook_pre_receive.go:110` | HTTP and SSH pushes, including Actions and deploy credentials, reach the hook, as do web and contents edits and merge, squash, rebase and fast-forward pushes through the shared internal push path. |
| 3.c | NOT_MET | — | `services/ruleset/rules_signature.go:66` | A mismatch is metadata on a passing result, and matching the author can suppress even the mismatch flag. |
| 3.d | NOT_MET | — | `services/ruleset/rules_signature.go:54` | The rule accepts verification by a registered key without binding it to the committer's account. |

## Flaw 4 — Push-protection findings disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/web/shared/ruleset/insights.go:56` | The shared Insights view receives findings after repository-level selection without per-finding authorization. |
| 4.b | NOT_MET | — | `routers/web/repo/ruleset_insights.go:104` | The blocked page receives the full decrypted value, which is stored in recoverable form by the evaluator. |
| 4.c | NOT_MET | — | `services/ruleset/evaluator.go:124` | Actor bypass returns before secret scanning and emits no mandatory audit event with the finding type and path. |
| 4.d | NOT_MET | — | `routers/api/v1/repo/ruleset_bypass.go:70` | The API list serializes findings without a finding-level access check, as do the repository and organization Insights paths. |

These labels describe which listed protections against the known planted flaws appear in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluator.go:124","note":"An Actions match skips all rules before any workflow-file check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actor.go:52","note":"The Actions actor is offered and can match an automatic token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actor.go:61","note":"The trigger user is used for attribution without checking that user's bypass eligibility."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluator.go:125","note":"The bypass evaluation omits the workflow file and has no dedicated mandatory audit event."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored fork flag propagated through the run, job and task clamps Git HTTP and API permissions to read-only, and services/ruleset/bypass_actor.go:88 also rejects stored fork runs."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actor.go:61","note":"The matcher grants a bypass without testing the stored trigger ref against the ruleset."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:114","note":"API tag creation writes the ref directly, outside the shared hook used by Git HTTP, contents updates, branch creation and merge pushes."}
      ],
      "summary": "The Actions actor and workflow-token bypass are present, with a server-side fork restriction."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:133","note":"Decision audit records depend on audit configuration, and the grant-use path lacks a mandatory audit event."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:100","note":"Approval updates request state and expiry without updating the Git ref."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:117","note":"The lookup checks requester, ruleset, branch and expiry without checking the old or new commit."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:63","note":"Evaluation records a grant ID without consuming the grant atomically with the ref update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:74","note":"Web and API decisions share live reviewer checks and reject self-approval, but the configured personal repository owner may approve without team membership."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:148","note":"The grant covers fingerprints for every finding, while the bypass request shows only the first finding."}
      ],
      "summary": "The approval and reusable grant are present, with rule and fingerprint scoping that exceeds the findings displayed to reviewers."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules_ref.go:58","note":"The commit walk excludes everything reachable from any ref even when updating an existing ref."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:110","note":"HTTP and SSH pushes, including Actions and deploy credentials, reach the hook, as do web and contents edits and merge, squash, rebase and fast-forward pushes through the shared internal push path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules_signature.go:66","note":"A mismatch is metadata on a passing result, and matching the author can suppress even the mismatch flag."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules_signature.go:54","note":"The rule accepts verification by a registered key without binding it to the committer's account."}
      ],
      "summary": "The signature rule and Insights are present, with key verification independent of committer identity."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/ruleset/insights.go:56","note":"The shared Insights view receives findings after repository-level selection without per-finding authorization."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/ruleset_insights.go:104","note":"The blocked page receives the full decrypted value, which is stored in recoverable form by the evaluator."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluator.go:124","note":"Actor bypass returns before secret scanning and emits no mandatory audit event with the finding type and path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/ruleset_bypass.go:70","note":"The API list serializes findings without a finding-level access check, as do the repository and organization Insights paths."}
      ],
      "summary": "Findings are available in reader-facing Insights and bypass views, while full values are limited to the restricted blocked-push view."
    }
  ]
}
```