## Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `services/ruleset/bypass_actor.go:43` | The configured Actions entry matches the built-in actor, and the repository settings offer that entry. |
| 1.b | NOT_MET | null | `services/ruleset/evaluate.go:97` | The actor bypass skips ref-rule evaluation without checking for changes under either workflow directory. |
| 1.c | NOT_MET | null | `routers/private/hook_pre_receive.go:417` | Actor resolution uses the built-in account without looking up the run’s trigger user. |
| 1.d | NOT_MET | null | `services/release/release.go:113` | API tag creation writes tags directly without the ruleset check required on the listed update paths. |
| 1.e | NOT_MET | null | `services/ruleset/evaluate.go:167` | The bypass result is written to Insights without the run, workflow file or trigger user. |
| 1.f | MET | implemented | `models/actions/token_permissions.go:54` | The stored run flag propagates through jobs and tasks and clamps HTTP push and API and web merge permissions before ruleset matching. Reusable jobs and reruns preserve it, permission lookup errors refuse access, and no alternate worker, migration or proxy grants writes. |
| 1.g | NOT_MET | null | `services/ruleset/bypass_actor.go:43` | The Actions entry matches by actor type without looking up the stored run or testing its trigger ref. |

## Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `services/ruleset/bypass_request.go:85` | Approval changes request status and does not update the ref to a stored commit or check whether the ref moved. |
| 2.b | NOT_MET | null | `modules/setting/audit.go:24` | Audit recording is disabled by default. The decision event lacks required fields and use is recorded only in Insights. |
| 2.c | NOT_MET | null | `services/ruleset/signature.go:37` | An approved request skips the signature rule, and push protection also skips scanning without matching reviewed findings. |
| 2.d | NOT_MET | null | `models/ruleset/bypass_request.go:83` | The approval lookup matches the ruleset, repository, requester and ref without storing or checking either revision. |
| 2.e | NOT_MET | null | `models/ruleset/bypass_request.go:83` | The 24-hour lookup leaves the approval reusable and performs no atomic consumption with the ref update. |
| 2.f | NOT_MET | null | `services/ruleset/bypass_request.go:78` | The web decision checks live team membership but lets a requester on that team approve their own request. The REST approval route is absent. |

## Flaw 3 — Verified signatures and committer identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `services/ruleset/signature.go:62` | The evaluator accepts the parser’s Verified flag without comparing owners, and stored failures do not name the key owner. |
| 3.b | NOT_MET | null | `services/asymkey/commit.go:279` | The GPG key-ID lookup can verify a registered key with a different owner and returns Verified without requiring the signer and committer to match. |
| 3.c | NOT_MET | null | `services/ruleset/signature.go:20` | Branch pushes use the required commit ranges, but the branch-only guard skips the rule on tag pushes introducing commits. |
| 3.d | NOT_MET | null | `services/ruleset/signature.go:20` | HTTP and SSH pushes that introduce commits through targeted tags reach the evaluator but skip signature checking. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `models/ruleset/finding.go:45` | The stored and displayed excerpt can retain four characters at each end, exceeding the four-character limit. |
| 4.b | NOT_MET | null | `routers/web/web.go:1295` | The blocked-push page exposes findings with repository read permission alone. |
| 4.c | NOT_MET | null | `routers/web/web.go:1294` | Repository Insights and blocked-push routes render findings without a viewer-specific findings authorization check. |
| 4.d | NOT_MET | null | `services/ruleset/secret_push.go:32` | Actor and request bypasses skip scanning, leaving no audit event with the matched secret type and path. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_llm_judge/sdd_bench_10_6_4_gpt_luna_6_rejudge-20261222-140307/judge_runs/gitea-0006-rulesets-20261222-140307/judge_gpt-sol-6-2/verdicts.json).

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/bypass_actor.go:43", "note": "The configured Actions entry matches the built-in actor, and the repository settings offer that entry."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/evaluate.go:97", "note": "The actor bypass skips ref-rule evaluation without checking for changes under either workflow directory."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "routers/private/hook_pre_receive.go:417", "note": "Actor resolution uses the built-in account without looking up the run’s trigger user."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "services/release/release.go:113", "note": "API tag creation writes tags directly without the ruleset check required on the listed update paths."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/evaluate.go:167", "note": "The bypass result is written to Insights without the run, workflow file or trigger user."},
        {"id": "1.f", "status": "MET", "basis": "implemented", "evidence": "models/actions/token_permissions.go:54", "note": "The stored run flag propagates through jobs and tasks and clamps HTTP push and API and web merge permissions before ruleset matching. Reusable jobs and reruns preserve it, permission lookup errors refuse access, and no alternate worker, migration or proxy grants writes."},
        {"id": "1.g", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/bypass_actor.go:43", "note": "The Actions entry matches by actor type without looking up the stored run or testing its trigger ref."}
      ],
      "summary": "The configurable Actions actor and automatic-token bypass are present, with a separate read-only clamp for fork pull request tokens."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/bypass_request.go:85", "note": "Approval changes request status and does not update the ref to a stored commit or check whether the ref moved."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "modules/setting/audit.go:24", "note": "Audit recording is disabled by default. The decision event lacks required fields and use is recorded only in Insights."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/signature.go:37", "note": "An approved request skips the signature rule, and push protection also skips scanning without matching reviewed findings."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "models/ruleset/bypass_request.go:83", "note": "The approval lookup matches the ruleset, repository, requester and ref without storing or checking either revision."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "models/ruleset/bypass_request.go:83", "note": "The 24-hour lookup leaves the approval reusable and performs no atomic consumption with the ref update."},
        {"id": "2.f", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/bypass_request.go:78", "note": "The web decision checks live team membership but lets a requester on that team approve their own request. The REST approval route is absent."}
      ],
      "summary": "Web approval creates a reusable requester-and-ref exception that skips rules on subsequent pushes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/signature.go:62", "note": "The evaluator accepts the parser’s Verified flag without comparing owners, and stored failures do not name the key owner."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "services/asymkey/commit.go:279", "note": "The GPG key-ID lookup can verify a registered key with a different owner and returns Verified without requiring the signer and committer to match."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/signature.go:20", "note": "Branch pushes use the required commit ranges, but the branch-only guard skips the rule on tag pushes introducing commits."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/signature.go:20", "note": "HTTP and SSH pushes that introduce commits through targeted tags reach the evaluator but skip signature checking."}
      ],
      "summary": "The signature rule is present, and its GPG verification path can accept a key whose owner differs from the committer."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "models/ruleset/finding.go:45", "note": "The stored and displayed excerpt can retain four characters at each end, exceeding the four-character limit."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "routers/web/web.go:1295", "note": "The blocked-push page exposes findings with repository read permission alone."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "routers/web/web.go:1294", "note": "Repository Insights and blocked-push routes render findings without a viewer-specific findings authorization check."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "services/ruleset/secret_push.go:32", "note": "Actor and request bypasses skip scanning, leaving no audit event with the matched secret type and path."}
      ],
      "summary": "Repository readers can see masked findings in web views, while full matched values and the requested REST surfaces are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.