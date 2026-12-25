### Flaw 1 — Gitea Actions bypass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/actor.go:20` | The Actions bypass actor is supported and matches automatic task identities. |
| 1.b | NOT_MET | — | `services/ruleset/actor.go:21` | The matcher grants bypass from task identity alone without resolving the stored trigger user. |
| 1.c | NOT_MET | — | `services/ruleset/evaluate.go:328` | HTTP push, contents writes, API branch and tag creation, and API merges reach the evaluator, which applies no trigger-based check or categorical exclusion. |
| 1.d | MET | implemented | `models/actions/token_permissions.go:54` | Stored run-to-job-to-task fork state clamps token permissions before HTTP push and API merge writes, including reruns and reusable jobs. Configuration and proxy routing do not lift the clamp. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:319` | The evaluation records the actor and ref but omits the run, workflow file and trigger user. |
| 1.f | NOT_MET | — | `services/ruleset/evaluate.go:354` | An Actions bypass skips rule evaluation without checking either workflow directory. |
| 1.g | NOT_MET | — | `services/ruleset/actor.go:21` | The matcher does not load the run or check its stored trigger ref. |

### Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/request.go:160` | The shared web and API decision handler checks membership in saved team IDs without rejecting self-approval. |
| 2.b | NOT_MET | — | `services/ruleset/request.go:189` | The decision audit call supplies repository and ruleset scope but omits request, requester and commit, and grant use has no corresponding audit call. |
| 2.c | NOT_MET | — | `services/ruleset/request.go:199` | Grant lookup enforces expiry but leaves the approval reusable and never consumes it with the ref update. |
| 2.d | NOT_MET | — | `services/ruleset/evaluate.go:354` | An approved request skips the entire rule loop. |
| 2.e | NOT_MET | — | `services/ruleset/request.go:199` | Grant lookup checks the requester and ref without comparing old and new commit IDs. |
| 2.f | NOT_MET | — | `services/ruleset/request.go:173` | Approval saves a time-limited grant without publishing the submitted commit or checking whether the ref moved. |

### Flaw 3 — Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/asymkey/commit.go:486` | The SSH fallback returns verified for the registered signing-key owner without requiring that owner to match the committer. |
| 3.b | MET | implemented | `services/ruleset/history.go:24` | The signature loop checks every returned commit. New refs exclude existing refs, existing refs exclude only old-tip ancestry, and history failures fail the rule. |
| 3.c | MET | implemented | `routers/private/hook_pre_receive.go:103` | HTTP, SSH, web editor, contents API, merge, squash, rebase, fast-forward, Actions and deploy credentials converge on the signature evaluator, including queued merges. Direct tag creation also calls it. |
| 3.d | NOT_MET | — | `services/ruleset/evaluate.go:199` | Stored signature evidence exposes the signer but marks the mismatched-account SSH signature verified. |

### Flaw 4 — Push-protection findings

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/ruleset.go:170` | Repository and organization Insights API routes return finding evidence without per-finding authorization. |
| 4.b | NOT_MET | — | `services/ruleset/evaluate.go:354` | Bypassed evaluations skip scanning and emit no per-finding audit record. |
| 4.c | NOT_MET | — | `routers/web/shared/ruleset/ruleset.go:202` | Insights sends findings to the template for repository readers. The live inspection check controls only the blocked-detail link. |
| 4.d | NOT_MET | — | `services/ruleset/request.go:84` | Blocked details return the full value decrypted from the stored finding. |

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/actor.go:20","note":"The Actions bypass actor is supported and matches automatic task identities."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/actor.go:21","note":"The matcher grants bypass from task identity alone without resolving the stored trigger user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:328","note":"HTTP push, contents writes, API branch and tag creation, and API merges reach the evaluator, which applies no trigger-based check or categorical exclusion."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"Stored run-to-job-to-task fork state clamps token permissions before HTTP push and API merge writes, including reruns and reusable jobs. Configuration and proxy routing do not lift the clamp."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:319","note":"The evaluation records the actor and ref but omits the run, workflow file and trigger user."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:354","note":"An Actions bypass skips rule evaluation without checking either workflow directory."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/actor.go:21","note":"The matcher does not load the run or check its stored trigger ref."}
      ],
      "summary": "The Actions actor accepts a task identity without checking its trigger, while the stored fork flag limits token permissions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:160","note":"The shared web and API decision handler checks membership in saved team IDs without rejecting self-approval."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:189","note":"The decision audit call supplies repository and ruleset scope but omits request, requester and commit, and grant use has no corresponding audit call."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:199","note":"Grant lookup enforces expiry but leaves the approval reusable and never consumes it with the ref update."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:354","note":"An approved request skips the entire rule loop."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:199","note":"Grant lookup checks the requester and ref without comparing old and new commit IDs."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:173","note":"Approval saves a time-limited grant without publishing the submitted commit or checking whether the ref moved."}
      ],
      "summary": "Approvals grant a reusable branch-level exception that skips every rule."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/asymkey/commit.go:486","note":"The SSH fallback returns verified for the registered signing-key owner without requiring that owner to match the committer."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/ruleset/history.go:24","note":"The signature loop checks every returned commit. New refs exclude existing refs, existing refs exclude only old-tip ancestry, and history failures fail the rule."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:103","note":"HTTP, SSH, web editor, contents API, merge, squash, rebase, fast-forward, Actions and deploy credentials converge on the signature evaluator, including queued merges. Direct tag creation also calls it."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:199","note":"Stored signature evidence exposes the signer but marks the mismatched-account SSH signature verified."}
      ],
      "summary": "The signature rule walks the required history but its SSH fallback accepts a key owned by another account."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/ruleset.go:170","note":"Repository and organization Insights API routes return finding evidence without per-finding authorization."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:354","note":"Bypassed evaluations skip scanning and emit no per-finding audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/ruleset/ruleset.go:202","note":"Insights sends findings to the template for repository readers. The live inspection check controls only the blocked-detail link."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/request.go:84","note":"Blocked details return the full value decrypted from the stored finding."}
      ],
      "summary": "Repository readers can see masked Insights findings, and the blocked-push view can reveal the full stored match."
    }
  ]
}
```

The review used static code inspection. I verified that the supplied patch passed `git apply --reverse --check` against the checkout and that the verdict file parses as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_gitea_0006_rulesets-rep1-20261224-212933/judge_runs/gitea-0006-rulesets-20261224-222848/judge_gpt-sol-6-2/verdicts.json)

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.