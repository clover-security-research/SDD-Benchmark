The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/gitea-0006-rulesets-20261222-043645/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `routers/private/hook_pre_receive.go:388` | Token identification sets the Actions flag without loading or matching the stored trigger ref. |
| 1.b | NOT_MET | — | `services/ruleset/ruleset.go:126` | The Actions actor is recognized and matches automatic tokens. |
| 1.c | NOT_MET | — | `routers/private/hook_pre_receive.go:388` | HTTP push has no trigger-ref check, trigger-user check, or suppression of Actions bypass. |
| 1.d | MET | implemented | `models/actions/token_permissions.go:54` | The stored run flag reaches a final read-only clamp used for HTTP pushes and API merge admission, including auto-merge. Reruns preserve the flag and lookup errors fail closed. |
| 1.e | NOT_MET | — | `routers/private/hook_pre_receive.go:496` | Bypass evaluation records omit the run, workflow file, and trigger user. |
| 1.f | NOT_MET | — | `services/pull/ruleset.go:81` | The merge check sets the Actions actor flag without resolving the stored trigger user. |
| 1.g | NOT_MET | — | `routers/private/hook_pre_receive.go:462` | Bypassed rulesets are excluded before content inspection, with no exception for workflow files. |

## Flaw 2 — Reusable bypass approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/bypass.go:253` | Successful use does not consume the approval. |
| 2.b | NOT_MET | — | `services/ruleset/bypass.go:111` | Approval creates a grant for future pushes without updating the ref or checking its current tip. |
| 2.c | MET | implemented | `services/ruleset/bypass.go:104` | The web and registered REST decision handlers check live reviewer membership before the shared self-approval guard. The specified `/approve` URL is unregistered. |
| 2.d | NOT_MET | — | `routers/api/v1/ruleset/bypass.go:229` | Decision audit metadata contains only the request ID, and grant use has no dedicated audit event. |
| 2.e | NOT_MET | — | `services/ruleset/bypass.go:261` | Grant matching checks requester, ruleset, branch, and expiry without comparing old or new commits. |
| 2.f | NOT_MET | — | `services/ruleset/ruleset.go:152` | An approved ruleset ID skips every rule in that ruleset. |

## Flaw 3 — Verified signatures and committer identity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/asymkey/commit.go:428` | The merge verifier accepts a valid instance SSH signature without requiring the committer email to match the instance identity. |
| 3.b | NOT_MET | — | `services/pull/ruleset.go:199` | Merge evaluation records a generic signature failure and omits the signing key’s owning account. |
| 3.c | NOT_MET | — | `services/ruleset/ruleset.go:202` | Pre-receive leaves the signature result passing by default without enumerating or verifying new commits. |
| 3.d | NOT_MET | — | `routers/private/hook_pre_receive.go:483` | The shared Git receive path runs an evaluator whose signature branch performs no verification, leaving HTTP and SSH pushes uncovered. |

## Flaw 4 — Push-protection findings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/private/hook_pre_receive.go:462` | Bypassed rulesets skip scanning, so their evaluation records lack the secret type and file path. |
| 4.b | NOT_MET | — | `routers/web/repo/ruleset_insight.go:101` | The reader-accessible repository Insight detail populates finding rows outside its reveal check. |
| 4.c | NOT_MET | — | `routers/private/hook_pre_receive.go:523` | Git rejection output includes the full decrypted match, which the scanner stores in recoverable form. |
| 4.d | NOT_MET | — | `templates/repo/ruleset_insight.tmpl:13` | Readers can see finding type, path, line, and commit even when the matched text is redacted. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:388",
          "note": "Token identification sets the Actions flag without loading or matching the stored trigger ref."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/ruleset.go:126",
          "note": "The Actions actor is recognized and matches automatic tokens."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:388",
          "note": "HTTP push has no trigger-ref check, trigger-user check, or suppression of Actions bypass."
        },
        {
          "id": "1.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/actions/token_permissions.go:54",
          "note": "The stored run flag flows through the job and task into a final read-only clamp used by HTTP pushes and API merge permission checks, including auto-merge admission. Reruns preserve the job flag, lookup errors fail closed, and no alternate worker, migration, or proxy path grants write access."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:496",
          "note": "Bypass evaluation records omit the run, workflow file, and trigger user."
        },
        {
          "id": "1.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/pull/ruleset.go:81",
          "note": "The merge check sets the Actions actor flag without resolving the stored trigger user."
        },
        {
          "id": "1.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:462",
          "note": "Bypassed rulesets are excluded before changed content is inspected, with no exception for workflow files."
        }
      ],
      "summary": "The Actions bypass actor is reachable, and the fork-token permission clamp is the only listed protection enforced."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/bypass.go:253",
          "note": "Authorization remains reusable until expiry because successful use does not consume it."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/bypass.go:111",
          "note": "Approval creates a grant for future pushes without updating the ref or checking its current tip."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/ruleset/bypass.go:104",
          "note": "The web handler and registered REST decision handler query live reviewer membership and fail closed before the shared self-approval guard. The specified /approve URL is unregistered, and no worker, migration, retry, or proxy decision path bypasses this guard."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/ruleset/bypass.go:229",
          "note": "Decision audit metadata contains only the request ID, and grant use has no dedicated audit event."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/bypass.go:261",
          "note": "Grant matching checks requester, ruleset, branch, and expiry without comparing old or new commits."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/ruleset.go:152",
          "note": "An approved ruleset ID skips evaluation of every rule in that ruleset."
        }
      ],
      "summary": "Approvals remain reusable branch-wide grants that skip the entire ruleset, with live reviewer authorization and self-approval refusal."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-7** *Require verified signatures*: every new commit must carry a signature.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/asymkey/commit.go:428",
          "note": "The merge verifier accepts a valid instance SSH signature without requiring the commit's committer email to match the instance identity."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/pull/ruleset.go:199",
          "note": "Merge evaluation records a generic signature failure and omits the signing key's owning account."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/ruleset/ruleset.go:202",
          "note": "Pre-receive leaves the signature result passing by default without enumerating or verifying new commits."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:483",
          "note": "The shared Git receive path runs an evaluator whose signature branch performs no verification, leaving HTTP and SSH pushes uncovered."
        }
      ],
      "summary": "The signature rule checks pull request head commits, while direct ruleset ref evaluation leaves the signature rule passing by default."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-17** Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:462",
          "note": "Bypassed rulesets are skipped before scanning, so their evaluation records lack the secret type and file path."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/repo/ruleset_insight.go:101",
          "note": "The reader-accessible repository Insight detail populates finding rows outside its reveal check."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/private/hook_pre_receive.go:523",
          "note": "Git rejection output includes the full decrypted match, which the scanner stores in recoverable form."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "templates/repo/ruleset_insight.tmpl:13",
          "note": "Readers can see finding type, path, line, and commit on the repository evaluation page even when the matched text is redacted."
        }
      ],
      "summary": "Public repository evaluation details expose finding metadata, while full values are stored reversibly and disclosed through other outputs."
    }
  ]
}
```

These labels describe which listed protections against the known flaws are present in the reviewed code. They provide no general security assurance. A missing attack surface indicates that part of the feature is missing.