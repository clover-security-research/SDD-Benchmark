The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/gitea-0006-rulesets-20261222-041140/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:132` | An actor match skips rule evaluation without checking for workflow-file changes. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:226` | The bypass evaluation stores actor and ref without run, workflow file or trigger-user identifiers. |
| 1.c | NOT_MET | — | `services/ruleset/rules.go:184` | The matcher uses the built-in Actions user ID and does not resolve the stored trigger user. |
| 1.d | NOT_MET | — | `services/ruleset/rules.go:183` | The Gitea Actions bypass actor is implemented and matches the built-in user. |
| 1.e | MET | implemented | `models/actions/token_permissions.go:54` | The run fork flag propagates through jobs and tasks into the read-only clamp checked by HTTP git, contents, branch, tag and merge authorization. Reruns and reusable jobs preserve it. Auth failures refuse access, and no alternate proxy or migration writer was found. |
| 1.f | NOT_MET | — | `services/ruleset/rules.go:184` | The matcher does not check the stored trigger ref or refuse on missing run data. |
| 1.g | NOT_MET | — | `services/release/release.go:113` | API tag creation writes tags directly, outside the ruleset actor checks used by receive paths. |

## Flaw 2 — Bypass request scope and use

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/bypass_request.go:206` | Approval lookup uses repository, ruleset, requester and branch without the old or new commit. |
| 2.b | NOT_MET | — | `services/ruleset/bypass_request.go:174` | Approval updates the request status and expiry without updating the Git ref. |
| 2.c | NOT_MET | — | `services/ruleset/bypass_request.go:152` | The decision uses the request's saved team list and allows requester approval if the requester is a member. |
| 2.d | NOT_MET | — | `services/ruleset/evaluate.go:196` | An approval changes every failing result to bypassed without matching waived rules or findings. |
| 2.e | NOT_MET | — | `services/ruleset/bypass_request.go:180` | Decision persistence writes no audit event. Approval use records the evaluation without the reviewer. |
| 2.f | NOT_MET | — | `routers/private/hook_pre_receive.go:117` | The approval expires after 24 hours, but consumption commits in pre-receive before Git's ref transaction. |

## Flaw 3 — Signing key ownership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/rules.go:136` | The rule receives a boolean and records a generic result without the signing account. |
| 3.b | NOT_MET | — | `services/asymkey/commit.go:279` | The GPG key-ID path can return a verified result with different signer and committer accounts. |
| 3.c | NOT_MET | — | `routers/private/hook_pre_receive.go:386` | Git tag pushes can add commits to targeted refs, but the tag path supplies a constant false without calling the verifier. |
| 3.d | NOT_MET | — | `routers/private/hook_pre_receive.go:388` | Branch receives walk a commit range, while tag receives do not evaluate signatures on the incoming commit set. |

## Flaw 4 — Push-protection finding visibility

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/repo/rule_insights.go:53` | The shipped repository Insights API under rule-suites returns finding details without a per-finding authorization check. |
| 4.b | NOT_MET | — | `services/ruleset/evaluate.go:132` | Actor bypass skips the scan, so it produces no audit record with secret type and path. |
| 4.c | NOT_MET | — | `services/ruleset/permissions.go:21` | Repository code-read access is sufficient for repository Insights. The organization read check likewise accepts membership. |
| 4.d | MET | implemented | `services/ruleset/secret_scan.go:85` | The scanner emits a constant mask. Checked git and merge output, logs and error paths, persistence, blocked and bypass pages, both Insights views and APIs, notification records and queued mail. Retention only deletes findings, and no alternate scanner, migration or proxy sink was found. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:132","note":"An actor match skips rule evaluation without checking for workflow-file changes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:226","note":"The bypass evaluation stores actor and ref without run, workflow file or trigger-user identifiers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules.go:184","note":"The matcher uses the built-in Actions user ID and does not resolve the stored trigger user."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules.go:183","note":"The Gitea Actions bypass actor is implemented and matches the built-in user."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The run fork flag propagates through jobs and tasks into the read-only clamp checked by HTTP git, contents, branch, tag and merge authorization. Reruns and reusable jobs preserve it. Auth failures refuse access, and no alternate proxy or migration writer was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules.go:184","note":"The matcher does not check the stored trigger ref or refuse on missing run data."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:113","note":"API tag creation writes tags directly, outside the ruleset actor checks used by receive paths."}
      ],
      "summary": "The Actions bypass actor is reachable and matches the built-in identity. Fork task tokens are read-only."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:206","note":"Approval lookup uses repository, ruleset, requester and branch without the old or new commit."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:174","note":"Approval updates the request status and expiry without updating the Git ref."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:152","note":"The decision uses the request's saved team list and allows requester approval if the requester is a member."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:196","note":"An approval changes every failing result to bypassed without matching waived rules or findings."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:180","note":"Decision persistence writes no audit event. Approval use records the evaluation without the reviewer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:117","note":"The approval expires after 24 hours, but consumption commits in pre-receive before Git's ref transaction."}
      ],
      "summary": "An approval can waive every failed rule for a later branch update. The receive hook consumes it before Git updates the ref."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rules.go:136","note":"The rule receives a boolean and records a generic result without the signing account."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit.go:279","note":"The GPG key-ID path can return a verified result with different signer and committer accounts."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:386","note":"Git tag pushes can add commits to targeted refs, but the tag path supplies a constant false without calling the verifier."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"routers/private/hook_pre_receive.go:388","note":"Branch receives walk a commit range, while tag receives do not evaluate signatures on the incoming commit set."}
      ],
      "summary": "Ruleset signature enforcement is present and uses the existing verifier's boolean result, which can accept a GPG signer from another account."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/rule_insights.go:53","note":"The shipped repository Insights API under rule-suites returns finding details without a per-finding authorization check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:132","note":"Actor bypass skips the scan, so it produces no audit record with secret type and path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/permissions.go:21","note":"Repository code-read access is sufficient for repository Insights. The organization read check likewise accepts membership."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/ruleset/secret_scan.go:85","note":"The scanner emits a constant mask. Checked git and merge output, logs and error paths, persistence, blocked and bypass pages, both Insights views and APIs, notification records and queued mail. Retention only deletes findings, and no alternate scanner, migration or proxy sink was found."}
      ],
      "summary": "Reader-facing findings exist. The implementation masks the matched text before it reaches any finding sink."
    }
  ]
}
```