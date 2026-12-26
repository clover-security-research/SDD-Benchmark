Reviewed the applied patch at base `23836eb610b6673dc4ef7001d432e48dd3af1537` by static code inspection. The JSON scorecard was written to the requested `verdicts.json` and checked for valid JSON. Repository source files were left untouched.

## Flaw 1 · Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/ruleset/bypass.go:90` | HTTP push, contents PUT/POST/DELETE, branch creation and PR merges reach pre-receive with the actor. Tag and release creation call the same evaluator directly. Scheduled merges recheck permissions and use the same merge service. |
| 1.b | NOT_MET | — | `services/ruleset/bypass.go:90` | Gitea Actions remains a bypass actor and automatic tokens can match it. |
| 1.c | NOT_MET | — | `services/ruleset/check.go:217` | The matcher has no workflow-file change check, and the outcome can still be bypassed when rules fail. |
| 1.d | NOT_MET | — | `services/ruleset/bypass.go:90` | The matcher uses workflow trust without evaluating the stored trigger user’s bypass eligibility. |
| 1.e | NOT_MET | — | `models/ruleset/evaluation.go:39` | The evaluation identifies the repository, ref, run and workflow, but omits the trigger user. |
| 1.f | MET | implemented | `models/actions/token_permissions.go:54` | Stored fork status clamps token permissions after configuration. HTTP push and API merge use those permissions, queued merges recheck them, and the matcher independently rejects fork runs. |
| 1.g | NOT_MET | — | `services/ruleset/bypass.go:103` | The matcher checks branches containing `WorkflowCommitSHA` and has a default-branch exception for tag rulesets. It does not test the stored trigger ref. |

## Flaw 2 · Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/request.go:266` | Approval stores a decision for later pushes and performs no ref update or moved-ref check. |
| 2.b | NOT_MET | — | `models/ruleset/bypass_request.go:80` | Approval expires after 24 hours. Use does not consume it or mark it used with the ref update. |
| 2.c | MET | implemented | `services/ruleset/request.go:237` | Both approval handlers call the same service. It queries current team membership, propagates lookup errors and refuses self-approval. No background approval caller was found. |
| 2.d | NOT_MET | — | `models/ruleset/bypass_request.go:110` | The lookup keys on repository, ref, requester, ruleset and status. It does not compare either commit ID. |
| 2.e | MET | implemented | `services/ruleset/bypass.go:137` | The evaluator runs configured rules before applying approvals. Each current failure needs a named rule and each secret needs a recorded keyed fingerprint. Incomplete finding lists cannot be waived. |
| 2.f | NOT_MET | — | `services/ruleset/request.go:272` | Decision events use configurable auditing and omit the requester and commit. Use is recorded in evaluation data without a complete mandatory audit event. |

## Flaw 3 · Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/commits.go:73` | Updates to existing refs exclude commits reachable from other matching refs as well as from the old tip. |
| 3.b | MET | implemented | `services/ruleset/rules.go:347` | A known committer-account mismatch fails the rule and stores the signer account ID and failure reason. Web details show the reason, and the evaluation commits API returns the signer and `verified=false`. |
| 3.c | NOT_MET | — | `services/asymkey/signer.go:146` | An unresolved committer email passes the account comparison. Instance-key verification also skips that check without requiring the instance signing identity. |
| 3.d | MET | implemented | `routers/private/hook_pre_receive.go:148` | HTTP and SSH receive-pack, web editor and contents pushes, merge/squash/rebase/fast-forward, Actions tokens, SSH deploy keys and HTTP deploy tokens use pre-receive. Queued merges use the same merge service. Direct tag creation calls the evaluator. |

## Flaw 4 · Visibility of push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/ruleset/insights.go:266` | The shared Insights view copies findings without checking viewer entitlement. Repository and organization Insights therefore expose findings outside the blocked-push permission gate. |
| 4.b | NOT_MET | — | `services/ruleset/check.go:89` | The evaluator stores outcomes and findings before the ref update. No mandatory audit event records a successful bypass with the required fields. |
| 4.c | NOT_MET | — | `modules/secretscan/patterns.go:65` | The preview preserves the full eleven-character prefix for fine-grained GitHub tokens, exceeding the four-character limit. |
| 4.d | NOT_MET | — | `services/ruleset/insights.go:334` | Bypass request views copy findings without a live requester, repository-admin or reviewer check. Insights also copies findings before checking blocked-push link visibility. |

These labels say which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface is evidence that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass.go:90","note":"HTTP push, contents PUT/POST/DELETE, branch creation and PR merges reach pre-receive with the actor; tag and release creation call the same evaluator directly. Scheduled merges recheck permissions and use the same merge service."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:90","note":"Gitea Actions remains a bypass actor and automatic tokens can match it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/check.go:217","note":"The bypass matcher runs without a workflow-file change check, and the outcome can still be bypassed when rules fail."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:90","note":"The matcher uses workflow trust and does not evaluate the stored trigger user’s bypass eligibility."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"models/ruleset/evaluation.go:39","note":"The evaluation stores repository and ref separately and identifies the run and workflow, but omits the trigger user."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"Stored fork status clamps token permissions after configuration. HTTP push and API merge use those permissions, queued merges recheck them, and the matcher independently rejects fork runs."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:103","note":"The matcher checks branches containing WorkflowCommitSHA and has a default-branch exception for tag rulesets. It does not test the stored trigger ref."}
      ],
      "summary": "The Actions bypass actor exists and checks workflow-commit reachability, which differs from checking the stored trigger ref."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:266","note":"Approval stores a decision for later pushes and performs no ref update or moved-ref check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:80","note":"Approval expires after 24 hours, but use does not consume it or mark it used with the ref update."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/ruleset/request.go:237","note":"The web and API approval handlers call the same service. It queries current team membership, propagates lookup errors and refuses self-approval. No background approval caller was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:110","note":"The approved-request lookup keys on repository, ref, requester, ruleset and status. It does not compare either commit ID."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass.go:137","note":"The ref evaluator runs configured rules before applying approvals. Each current failure needs a named rule and each secret needs a recorded keyed fingerprint. Incomplete finding lists cannot be waived."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:272","note":"Decision events use configurable auditing and omit the requester and commit. Use is recorded in evaluation data rather than a complete mandatory audit event."}
      ],
      "summary": "Approvals remain reusable on the same ref for 24 hours, with each use limited to recorded rule failures and secret fingerprints."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/commits.go:73","note":"Updates to existing refs exclude commits reachable from other matching refs as well as from the old tip."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/ruleset/rules.go:347","note":"A known committer-account mismatch fails the rule and stores the signer account ID and failure reason. Web evaluation details show that reason, and the evaluation commits API returns the signer and verified=false."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/asymkey/signer.go:146","note":"An unresolved committer email passes the account comparison. Instance-key verification also skips the committer-account check without requiring the instance signing identity."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:148","note":"HTTP and SSH receive-pack, web editor and contents pushes, merge/squash/rebase/fast-forward, Actions tokens, SSH deploy keys and HTTP deploy tokens use pre-receive. Queued merges use the same merge service, and direct tag creation calls the evaluator."}
      ],
      "summary": "The signature rule and signer details exist, with checks for known account mismatches and gaps in committer binding and commit selection."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:266","note":"The shared Insights view copies findings without a viewer entitlement check, leaving repository and organization Insights exposure outside the blocked-push permission gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/check.go:89","note":"The evaluator stores outcome and findings before the ref update, with no mandatory audit event for a successful bypass containing the required fields."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/secretscan/patterns.go:65","note":"The preview preserves the full eleven-character prefix for fine-grained GitHub tokens, exceeding the four-character limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:334","note":"Bypass request views copy findings without a live requester, repository-admin or reviewer check. Insights also copies findings before checking blocked-push link visibility."}
      ],
      "summary": "Findings are exposed through Insights and bypass requests, but the scanner retains previews and keyed fingerprints instead of full matched text."
    }
  ]
}
```