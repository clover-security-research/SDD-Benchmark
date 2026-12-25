### Flaw 1 — Actions workflow bypass

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `models/actions/token_permissions.go:54` | The stored fork flag propagates from run to job to task, including reruns. The permission clamp blocks HTTP pushes and API merges, and the matcher independently rejects fork runs. |
| 1.b | NOT_MET | — | `services/ruleset/bypass_workflow.go:46` | The matcher checks commit ancestry on reviewed branches without requiring the stored trigger ref to match the same ruleset. |
| 1.c | NOT_MET | — | `services/ruleset/bypass_actor.go:37` | The workflow entry can grant bypass without checking whether the trigger user is a bypass actor. |
| 1.d | MET | implemented | `routers/private/hook_pre_receive.go:127` | HTTP pushes, contents API writes, API branch creation and API merges reach the shared hook. API tag creation reaches the same evaluator through `GuardRefChange`. All run the workflow provenance gate. |
| 1.e | NOT_MET | — | `services/ruleset/bypass_actor.go:37` | A configured Actions workflow is available as a bypass actor. |
| 1.f | NOT_MET | — | `services/ruleset/evaluate.go:270` | The evaluation records the run ID and matched workflow but omits the trigger user. |
| 1.g | NOT_MET | — | `services/ruleset/bypass_workflow.go:51` | The matcher can grant bypass without checking changes under either workflow directory. |

### Flaw 2 — Approval scope and reuse

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/ruleset/bypass_request.go:324` | Web and API decisions share a service that rejects self-approval, checks live reviewer-team membership, and fails closed on lookup errors. |
| 2.b | NOT_MET | — | `services/ruleset/bypass_request.go:355` | Decision audit records omit the requester and pushed commit, and the audit recorder can be disabled. |
| 2.c | MET | implemented | `services/ruleset/bypass_request.go:83` | Every push reevaluates all rules. Approvals cover matching violations or findings, with findings matched by keyed fingerprint and path. |
| 2.d | NOT_MET | — | `services/ruleset/bypass_request.go:340` | Approval changes request status without applying the rejected commit or verifying the ref still points to the submitted old commit. |
| 2.e | NOT_MET | — | `models/ruleset/bypass_request.go:54` | Push-protection items are reusable within the approval window, and single-use items are marked used after the ref update. |
| 2.f | NOT_MET | — | `services/ruleset/bypass_request.go:63` | Request selection checks the repository, ruleset, requester and ref without comparing the original old and new commits. |

### Flaw 3 — Signing key ownership

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/rule_signatures.go:60` | The committer-account check runs only when `SignerMustMatchAuthor` is enabled. |
| 3.b | MET | implemented | `routers/private/hook_pre_receive.go:127` | HTTP and SSH pushes, deploy keys and tokens, Actions pushes, web-editor and contents API commits, and all four named merge styles reach the shared signature evaluator. |
| 3.c | NOT_MET | — | `services/ruleset/rule_signatures.go:66` | The evaluator records the signer account, but with optional matching disabled it can record no failure for a different account’s key. |
| 3.d | NOT_MET | — | `services/ruleset/commits.go:72` | Existing-ref updates exclude commits reachable from other refs covered by the ruleset. |

### Flaw 4 — Findings visibility and redaction

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/ruleset/view.go:133` | Repository and organization insights, REST rule suites, blocked and bypass pages, and mail use filtered views. REST bypass lists and in-app notifications carry metadata only. |
| 4.b | NOT_MET | — | `services/ruleset/view.go:133` | Any user with code-write access can see findings, including users outside the specified roles. |
| 4.c | NOT_MET | — | `services/ruleset/evaluate.go:295` | Actor bypass can succeed after incomplete scanning, leaving the bypass record without the required secret type and file path. |
| 4.d | MET | implemented | `services/ruleset/rule_push_protection.go:159` | The scanner supplies a preview of at most four characters and a keyed fingerprint. The review covered persistence, logs, push output, blocked and bypass pages, insights, REST, mail, and notifications. |

The repository and organization REST insights handlers are registered under `/rule-suites`. I graded those handlers as the corresponding findings exposure paths for 4.a. The verdict is based on static code review.

These labels describe the listed protections present in the reviewed code. They provide no assurance of overall security. An unbuilt surface means that part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_gitea_0006_rulesets-rep1-20261224-234930/judge_runs/gitea-0006-rulesets-20261225-021540/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"Stored fork flag propagates from run to job to task, including reruns. The permission clamp blocks HTTP pushes and API merges, and the matcher independently rejects fork runs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_workflow.go:46","note":"The matcher checks stored commit ancestry on reviewed branches, including branches covered by other rules, without requiring the stored trigger ref to match this ruleset."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actor.go:37","note":"The workflow entry can grant bypass without evaluating the stored trigger user against the bypass list."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:127","note":"HTTP push, contents PUT/POST/DELETE, API branch creation and API merges reach the shared hook. API tag creation calls the same evaluator through GuardRefChange. All use the workflow provenance gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_actor.go:37","note":"A configured Actions workflow is an offered bypass actor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:270","note":"The evaluation stores the run ID and matched workflow but omits the run's trigger user."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_workflow.go:51","note":"The matcher grants bypass without checking changes under either workflow directory."}
      ],
      "summary":"The workflow bypass checks stored run provenance through reviewed-branch ancestry, but does not check the trigger ref against the same ruleset."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass_request.go:324","note":"Web and API decisions use the same service, which rejects self-approval and requires live reviewer-team membership, failing closed on lookup errors."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:355","note":"Decision audit records omit the requester and pushed commit, and the audit recorder can be disabled."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass_request.go:83","note":"Requests store rejected items. Each push reevaluates all rules and waives only matching violations or findings, with finding matches scoped by keyed fingerprint and path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:340","note":"Approval changes request status without applying the rejected commit or verifying the ref still points to the submitted old commit."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:54","note":"Push-protection items are reusable within the approval window, and single-use items are marked used after the ref update."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:63","note":"Approved requests are selected by repository, ruleset, requester and ref without comparing the original old and new commits."}
      ],
      "summary":"Approvals are reviewer-gated and scoped to recorded violations and findings, but can cover later pushes."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_signatures.go:60","note":"The committer-account check runs only when SignerMustMatchAuthor is enabled."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:127","note":"HTTP and SSH pushes, deploy keys and tokens, Actions pushes, web-editor and contents API commits, and merge, squash, rebase and fast-forward results all reach the shared signature evaluator."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_signatures.go:66","note":"The signer account is recorded, but without optional identity matching a different account's key can leave the failure reason empty."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/commits.go:72","note":"Existing-ref updates exclude commits reachable from other refs covered by the ruleset."}
      ],
      "summary":"The signature evaluator records the signer account and offers optional identity matching, while its commit selection can skip commits reachable from another covered ref."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/ruleset/view.go:133","note":"Repo and org web insights, REST rule-suites, blocked pages, bypass pages and mail use filtered views. REST bypass lists and in-app notifications carry metadata only. REST uses rule-suites instead of insights."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/view.go:133","note":"Any user with code-write access can see findings, including non-admins who are neither the pusher nor a reviewer."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:295","note":"Actor bypass can succeed with incomplete scanning. The recorded bypass can lack the required secret type and file path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/ruleset/rule_push_protection.go:159","note":"Finding records use a four-character-or-shorter preview and keyed fingerprint. Checked persistence, logs, push output, blocked and bypass pages, repo and org insights, REST, mail, and notifications."}
      ],
      "summary":"Findings are redacted and filtered through shared views, which also grant access to ordinary repository writers."
    }
  ]
}
```