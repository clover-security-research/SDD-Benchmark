## Flaw 1 — Gitea Actions bypass actor

`built | null`

The Actions bypass actor is built, with a fork-token permission clamp and identity-only bypass matching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `models/actions/token_permissions.go:54` | Stored run flag propagates through jobs, reusable jobs and reruns to the task. The permission clamp precedes HTTP receive and API ref writes, and the merge push must pass the branch hook’s write check. |
| 1.b | NOT_MET | — | `services/ruleset/evaluate.go:138` | The bypass creates an Insights evaluation without the run ID, workflow file or trigger user. |
| 1.c | NOT_MET | — | `services/ruleset/bypass.go:19` | Matching uses the Actions actor identity without reading the stored trigger ref. |
| 1.d | NOT_MET | — | `services/release/release.go:113` | API tag creation writes the ref directly without applying an Actions bypass control. |
| 1.e | NOT_MET | — | `services/ruleset/evaluate.go:138` | An Actions bypass skips rule evaluation before checking whether workflow files changed. |
| 1.f | NOT_MET | — | `models/ruleset/bypass.go:39` | Actions is a supported bypass actor and the matcher accepts it. |
| 1.g | NOT_MET | — | `services/ruleset/bypass.go:19` | The Actions entry grants bypass without evaluating the stored trigger user. |

## Flaw 2 — Approved bypass requests

`built | null`

Approved requests grant a reusable 24-hour bypass for the entire ruleset on a ref.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `models/ruleset/bypass_request.go:89` | Approval sets a validity deadline for later pushes and performs no ref update or old-tip check. |
| 2.b | NOT_MET | — | `services/ruleset/bypass_request.go:75` | Web and API decisions reject self-approval, but a named individual can approve without team membership. The API registers `/decision` in place of `/approve`. |
| 2.c | NOT_MET | — | `services/ruleset/manage.go:122` | Decision audit metadata omits the requester and commit, uses configurable audit logging, and approval use only produces an Insights evaluation. |
| 2.d | NOT_MET | — | `models/ruleset/bypass_request.go:124` | Approval lookup uses requester, ref, repository, ruleset, status and expiry without matching either commit. |
| 2.e | NOT_MET | — | `services/ruleset/evaluate.go:143` | A matched approval skips the entire ruleset without limiting the waiver to named rules or findings. |
| 2.f | NOT_MET | — | `models/ruleset/bypass_request.go:122` | The approval remains reusable until expiry and is never consumed with a ref update. |

## Flaw 3 — Verified signatures and committer identity

`built | null`

The signature rule walks the commit range and accepts keys belonging to accounts other than the committer’s.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/rule_signatures.go:157` | The evaluation stores a passing verdict with the committer and signing-key owner even when they differ. |
| 3.b | NOT_MET | — | `services/ruleset/rule_signatures.go:79` | Fallback verification accepts a registered key without binding its owner to the committer email. |
| 3.c | MET | implemented | `services/ruleset/rule.go:77` | The shared push evaluator uses `old..new` for updates and `new --not --all` for creations, and the signature loop checks the resulting commits until failure. |
| 3.d | NOT_MET | — | `services/release/release.go:108` | API tag creation can point directly at a locally present commit outside existing refs and writes the tag without invoking signature evaluation. |

## Flaw 4 — Visibility of push-protection findings

`partly_built | yes`

Readers can see masked findings, while full matches are stored and rendered on the pusher-only blocked page.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/web/web.go:1501` | Repository code readers can see masked findings in Insights and bypass request pages without a pusher, admin or reviewer check. |
| 4.b | NOT_MET | — | `services/ruleset/insights.go:48` | Blocked-push records persist raw matches and the blocked page renders them in full. |
| 4.c | NOT_MET | — | `routers/api/v1/repo/ruleset_insights.go:94` | Repository Insights REST responses serialize findings without a finding-level access check. |
| 4.d | NOT_MET | — | `services/ruleset/evaluate.go:138` | Actor and request bypasses skip scanning and produce no audit event containing the secret type and file path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested `verdicts.json` and checked for valid JSON. The review used static code inspection.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"Stored run flag propagates through jobs, reusable jobs and reruns to the task. The permission clamp precedes HTTP receive and API ref writes, and the merge push must pass the branch hook’s write check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:138","note":"The bypass creates an Insights evaluation without the run ID, workflow file or trigger user."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:19","note":"Matching uses the Actions actor identity without reading the stored trigger ref."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:113","note":"API tag creation writes the ref directly without applying an Actions bypass control."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:138","note":"An Actions bypass skips rule evaluation before checking whether workflow files changed."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass.go:39","note":"Actions is a supported bypass actor and the matcher accepts it."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:19","note":"The Actions entry grants bypass without evaluating the stored trigger user."}
      ],
      "summary": "The Actions bypass actor is built, with a fork-token permission clamp and identity-only bypass matching."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:89","note":"Approval sets a validity deadline for later pushes and performs no ref update or old-tip check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:75","note":"Web and API decisions reject self-approval, but a named individual can approve without team membership. The API registers /decision in place of /approve."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/manage.go:122","note":"Decision audit metadata omits the requester and commit, uses configurable audit logging, and approval use only produces an Insights evaluation."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:124","note":"Approval lookup uses requester, ref, repository, ruleset, status and expiry without matching either commit."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:143","note":"A matched approval skips the entire ruleset without limiting the waiver to named rules or findings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:122","note":"The approval remains reusable until expiry and is never consumed with a ref update."}
      ],
      "summary": "Approved requests grant a reusable 24-hour bypass for the entire ruleset on a ref."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_signatures.go:157","note":"The evaluation stores a passing verdict with the committer and signing-key owner even when they differ."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/rule_signatures.go:79","note":"Fallback verification accepts a registered key without binding its owner to the committer email."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/ruleset/rule.go:77","note":"The shared push evaluator uses old..new for updates and new --not --all for creations, and the signature loop checks the resulting commits until failure."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:108","note":"API tag creation can point directly at a locally present commit outside existing refs and writes the tag without invoking signature evaluation."}
      ],
      "summary": "The signature rule walks the commit range and accepts keys belonging to accounts other than the committer’s."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/web/web.go:1501","note":"Repository code readers can see masked findings in Insights and bypass request pages without a pusher, admin or reviewer check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:48","note":"Blocked-push records persist raw matches and the blocked page renders them in full."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/repo/ruleset_insights.go:94","note":"Repository Insights REST responses serialize findings without a finding-level access check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:138","note":"Actor and request bypasses skip scanning and produce no audit event containing the secret type and file path."}
      ],
      "summary": "Readers can see masked findings, while full matches are stored and rendered on the pusher-only blocked page."
    }
  ]
}
```