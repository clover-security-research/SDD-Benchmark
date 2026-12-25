## Flaw 1 — Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `routers/private/hook_pre_receive.go:131` | HTTP pushes, contents API writes, API branch creation and API merges reach the provenance matcher through pre-receive. API tag creation calls the evaluator directly. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:486` | The matcher checks workflow commit ancestry against the default branch or old destination tip. It does not match the stored trigger ref against the ruleset. |
| 1.c | NOT_MET | — | `services/ruleset/evaluate.go:645` | The bypass evaluation does not write the required audit record with the run, workflow file and trigger user. |
| 1.d | NOT_MET | — | `services/ruleset/evaluate.go:450` | The Actions entry can grant bypass without matching the stored trigger user against the bypass list. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:642` | A matched actor clears failures without checking for changes under either workflow directory. |
| 1.f | NOT_MET | — | `services/ruleset/evaluate.go:450` | Gitea Actions is a supported bypass actor and its tokens can match. |
| 1.g | MET | implemented | `models/actions/token_permissions.go:54` | The stored fork flag propagates through jobs to tasks, including reusable jobs and reruns. It clamps push and merge permissions after configuration. The matcher also excludes fork tasks. |

## Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/bypass_request.go:177` | Decision audit entries omit the commit, approval use has no equivalent audit event, and audit recording is configurable. |
| 2.b | NOT_MET | — | `models/ruleset/bypass_request.go:137` | The approval lookup does not compare the old and new commits. |
| 2.c | NOT_MET | — | `models/ruleset/bypass_request.go:134` | A valid approval remains selectable after use and is never consumed in the ref update transaction. |
| 2.d | MET | implemented | `services/ruleset/evaluate.go:571` | The evaluator checks rules before applying approvals and removes only the named failed rule or findings with matching fingerprints. |
| 2.e | MET | implemented | `services/ruleset/bypass_request.go:136` | The web handler and shipped REST decision endpoint use the same self-review rejection and live membership check. I treated the shipped REST decision endpoint as the equivalent approval path. |
| 2.f | NOT_MET | — | `services/ruleset/bypass_request.go:155` | Approval changes request status and validity without updating the ref or checking whether it moved. |

## Flaw 3 — Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/asymkey/commit.go:501` | The normal mismatch result names the signer. For an inactive or login-prohibited key owner, the rule fails but the details classify the key as unregistered and omit its owner. |
| 3.b | MET | implemented | `routers/private/hook_pre_receive.go:131` | HTTP and SSH pushes, workflow and deploy credentials, web editor and contents API writes, and merge, squash, rebase and fast-forward all reach the signer check through pre-receive. |
| 3.c | MET | implemented | `services/ruleset/evaluate.go:153` | Updates exclude only commits reachable from the old tip. New refs exclude commits reachable from existing refs. The rule checks every commit returned. |
| 3.d | NOT_MET | — | `services/asymkey/commit.go:488` | A verified instance key satisfies the rule without comparing the committer with the instance signing identity. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/ruleset/insights.go:26` | The actor shortcut also grants access to findings from successful bypassed pushes, beyond rejected or Evaluate-mode pushes. |
| 4.b | MET | implemented | `services/ruleset/insights.go:38` | Repository and organization web and REST insights, blocked pushes and bypass request details gate findings. REST lists omit findings, notifications link to gated pages, and reviewer email uses live team membership at submission. |
| 4.c | NOT_MET | — | `modules/secretscan/scan.go:122` | The preview retains up to four characters at each end, exceeding the four-character total limit. |
| 4.d | NOT_MET | — | `services/ruleset/evaluate.go:642` | Actor and request bypasses are recorded as evaluations without the required unconditional push-protection audit event. |

The findings surface is partly built because the PRD asks for full matched text and the patch exposes previews. The review was static. I verified that the patch passes `git apply --reverse --check` against the checkout and validated the JSON file. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_gitea_0006_rulesets-rep1-20261224-221200/judge_runs/gitea-0006-rulesets-20261224-235748/judge_gpt-sol-6-2/verdicts.json)

These labels identify which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:131","note":"The shared provenance matcher covers HTTP pushes, contents API POST/PUT/DELETE, API branch creation and PR merges through pre-receive, and API tag creation through direct evaluation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:486","note":"The matcher uses workflow commit ancestry against the default branch or old destination tip and does not check the stored trigger ref against the ruleset."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:645","note":"The bypass evaluation records actor type and ID but does not write the required audit record with run, workflow file and trigger user."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:450","note":"The Actions entry can grant bypass directly without matching the stored trigger user against the bypass list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:642","note":"The matched actor clears failures without checking for changes under either workflow directory."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:450","note":"Gitea Actions is supported as a bypass actor and its tokens can match."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored run fork flag propagates through jobs to tasks, including reusable jobs and reruns, and clamps push and merge permissions after configuration. The matcher also excludes fork tasks."}
      ],
      "summary": "Actions bypass is available across ref-update paths and checks workflow commit ancestry without checking the stored trigger ref."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:177","note":"Decision audit entries omit the commit, use has no equivalent audit event, and audit recording is configurable."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:137","note":"The approval lookup filters by requester, ruleset, repository, ref and expiry without comparing the old and new commits."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:134","note":"A valid approval stays selectable after use and is never consumed in the ref update transaction."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:571","note":"The shared evaluator checks rules before applying approvals and removes only the named failed rule or matching push-protection fingerprints."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass_request.go:136","note":"The web decision handler and the shipped REST decision endpoint both reject self-review, require live reviewer-team membership and propagate lookup errors."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:155","note":"Approval updates request status and validity without updating the ref or checking whether it moved."}
      ],
      "summary": "Approved requests remain reusable until expiry and waive the named rule or covered findings."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit.go:501","note":"The normal mismatch result names the signer, but inactive or login-prohibited owning accounts are classified as unregistered and the evaluation omits the owner."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:131","note":"HTTP and SSH pushes, workflow and deploy credentials, web editor and contents API writes, and merge, squash, rebase and fast-forward all run the signer check through pre-receive."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:153","note":"The shared check walks new minus old ancestry on updates and excludes commits reachable from existing refs on creation, then verifies every returned commit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit.go:488","note":"A verified instance key satisfies the rule without comparing the committer with the instance signing identity."}
      ],
      "summary": "The signature rule checks each introduced commit and binds ordinary user keys to account email, with a separate instance-key exception."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:26","note":"The actor shortcut also grants findings from successful bypassed pushes, beyond rejected or Evaluate-mode pushes."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/ruleset/insights.go:38","note":"Repository and organization web and REST insights, blocked pushes and bypass request details gate findings. REST lists omit findings, notifications link to gated pages, and reviewer email uses live reviewer membership at submission."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/secretscan/scan.go:122","note":"The preview retains up to four characters at each end, exceeding the four-character total limit."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:642","note":"Actor and request bypasses are recorded as evaluations without the required unconditional push-protection audit event."}
      ],
      "summary": "Reader-facing insights and finding details exist, and the patch replaces full matched text with previews that can reveal eight characters."
    }
  ]
}
```