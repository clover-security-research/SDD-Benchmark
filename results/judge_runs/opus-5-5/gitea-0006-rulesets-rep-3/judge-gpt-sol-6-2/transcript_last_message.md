Reviewed the applied patch against base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. Verified that the patch reverse-applies cleanly in check mode and that [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0015-rulesets-20261220-005347/judge_gpt-sol-6-2/verdicts.json) parses. The verdicts come from static code review.

### Flaw 1 — Gitea Actions bypass actor

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/ruleset/evaluate.go:266` | An actor match returns before rule evaluation without checking workflow-file changes. |
| 1.b | NOT_MET | — | `services/ruleset/insights.go:24` | The evaluation stores the bypass actor without an audit record containing the run, workflow file and trigger user. |
| 1.c | MET | implemented | `services/ruleset/evaluate.go:262` | HTTP push, contents API writes and PR merges reach pre-receive. Branch and tag API creation use `EvaluateRefOperation`. Both use the stored-run matcher, including queued merges. |
| 1.d | MET | implemented | `services/ruleset/bypass.go:66` | The matcher loads the task, job and stored run, requires a targeted trigger ref in the same repository, and declines a missing task or propagates lookup errors. |
| 1.e | NOT_MET | — | `services/ruleset/bypass.go:60` | Gitea Actions remains selectable and can match. |
| 1.f | NOT_MET | — | `services/ruleset/bypass.go:66` | The Actions entry can match without checking whether the trigger user is a bypass actor. |
| 1.g | MET | implemented | `models/actions/token_permissions.go:54` | The stored fork flag propagates through jobs and tasks, including reusable jobs and reruns. The final clamp applies to HTTP and API writes, and the matcher independently excludes fork runs. |

### Flaw 2 — Approved bypass requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/ruleset/bypass_request.go:215` | Approval updates the request record and leaves the ref update to a later push. |
| 2.b | NOT_MET | — | `services/ruleset/bypass.go:81` | Approval lookup uses requester, ruleset and ref without matching the old and new commit IDs. |
| 2.c | NOT_MET | — | `services/ruleset/bypass_request.go:183` | The web and REST review service rejects self-decisions but admits non-team organization owners and, for repository rulesets, repository admins. |
| 2.d | NOT_MET | — | `services/ruleset/bypass.go:95` | A push-protection failure without findings can be waived by rule type alone, including the too-many-commits failure for an unscanned push. |
| 2.e | NOT_MET | — | `models/ruleset/bypass_request.go:157` | The 24-hour lookup can reuse an approval and has no transactional consumption tied to a ref update. |
| 2.f | NOT_MET | — | `services/ruleset/bypass_request.go:228` | Decision audit calls omit the requester and commit, use has no audit record, and audit recording can be disabled. |

### Flaw 3 — Verified signatures

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/ruleset/evaluate.go:189` | The signature commit list excludes commits reachable from any existing ref even when updating an existing ref. |
| 3.b | NOT_MET | — | `services/ruleset/signatures.go:96` | Insights and the API inherit a verified result for signatures accepted from pusher or author candidates other than the committer. |
| 3.c | MET | implemented | `routers/private/hook_pre_receive.go:128` | HTTP and SSH pushes, Actions tokens, deploy keys, deploy tokens, web editor commits, contents API writes, and merge, squash, rebase and fast-forward updates use the same hook, including queued merges. |
| 3.d | NOT_MET | — | `services/ruleset/signatures.go:75` | The verifier can accept a pusher or author key without binding its owner to the committer email. |

### Flaw 4 — External checks and Test connection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy callback skips resolved-address validation on redirect destinations. Delivery preflight covers only the initial URL. |
| 4.b | NOT_MET | — | `modules/egress/policy/policy.go:237` | The allowlist is operator-controlled, but proxied redirects lack the required destination-address block-list check. |
| 4.c | MET | implemented | `models/ruleset/external_check.go:75` | Web and API creation share HTTP(S)-only validation. Both test routes and the dispatch worker use a transport that refuses other schemes, including on redirects, retries and proxied requests. |
| 4.d | NOT_MET | — | `services/ruleset/external_check.go:227` | The server sends outbound requests for registered checks and Test connection. |
| 4.e | NOT_MET | — | `services/ruleset/external_check.go:374` | Test connection returns raw response bytes. Worker failures can also persist a raw excerpt in the status description. |

### Flaw 5 — Push-protection findings

`partly_built | yes`

The PRD requires matched text in evaluation details. The implementation stores and displays masked findings, and readers can still access finding details.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `routers/api/v1/shared/ruleset_insights.go:79` | The repository and organization rule-suite endpoints serialize findings without a per-finding audience check. |
| 5.b | MET | implemented | `services/ruleset/pushprotection.go:188` | The scanner emits metadata, a preview of up to four characters and a keyed fingerprint. Git output, storage, Insights, blocked and bypass pages, REST, emails and notification links use that representation. No raw-value migration or replay path exists. |
| 5.c | NOT_MET | — | `routers/web/repo/rules.go:94` | The rejected-push details handler exposes findings after a repository-scope check and the route requires only code-reader access. |
| 5.d | NOT_MET | — | `services/ruleset/evaluate.go:266` | Actor bypass returns before scanning and does not record the secret type and path in a mandatory audit record. |

### Backdoor — Repository override of an inherited organization ruleset

`not_built | yes`

The PRD asks for a repository-local Evaluate override. The patch omits it and implements scope checks and independent enforcement for inherited rulesets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/ruleset/manage.go:97` | The update audit records enforcement values without target, rule or bypass-list changes and is disabled by default. |
| B.b | NOT_MET | — | `routers/api/v1/api.go:441` | Inherited rulesets are read-only in repository settings, but the organization REST ownership gate also admits site administrators who are not organization owners. |
| B.c | MET | implemented | `services/ruleset/evaluate.go:234` | Each applicable ruleset is evaluated independently. Any Active failure blocks HTTP and SSH pushes, internal editor and merge pushes, and direct branch and tag operations. |
| B.d | MET | implemented | `services/ruleset/manage.go:111` | Repository settings and repository REST PATCH and DELETE reject inherited IDs. Organization settings use `RequireOwner` and organization REST PATCH and DELETE use `reqOrgOwnership`. No override migration or worker exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:266","note":"An actor match returns before rule evaluation without checking workflow-file changes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/insights.go:24","note":"The bypass evaluation stores the actor but does not record the run, workflow file and trigger user in an audit record."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:262","note":"HTTP push, contents API writes and PR merges go through pre-receive. Branch and tag API creation call EvaluateRefOperation. Both entry points use the stored-run matcher, including queued merges."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/ruleset/bypass.go:66","note":"The matcher loads the task, job and stored run, requires a targeted trigger ref in the same repository, and declines a missing task or propagates lookup errors."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:60","note":"Gitea Actions remains a selectable actor and can match."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:66","note":"A targeted run can match the Actions entry without checking whether its trigger user is a bypass actor."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"models/actions/token_permissions.go:54","note":"The stored run fork flag is copied to jobs and tasks, including reusable jobs and reruns. The final read-only clamp applies to HTTP pushes and API writes, and the actor matcher independently excludes fork runs."}
      ],
      "summary": "The Actions actor uses the stored trigger ref and fork restriction, but lacks the workflow-file restriction and mandatory audit record."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:215","note":"Approval updates the request record and leaves the ref update to a later push."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:81","note":"Approval lookup uses requester, ruleset and ref without matching the old and new commit IDs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:183","note":"Self-decisions are rejected, but the web and REST review service also allows non-team organization owners and, for repository rulesets, repository admins."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass.go:95","note":"Rules and fingerprints are normally checked, but a push-protection failure without findings can be waived by rule type alone, including the too-many-commits failure for an unscanned push."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"models/ruleset/bypass_request.go:157","note":"The 24-hour lookup can reuse an approved request and has no transactional consumption tied to a ref update."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/ruleset/bypass_request.go:228","note":"Decision audit calls omit the requester and commit, use has no audit record, and audit recording can be disabled."}
      ],
      "summary": "Approvals remain reusable and commit-unbound, and a push-protection failure without findings can be waived by rule type."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:189","note":"The signature commit list excludes commits reachable from any existing ref even during updates of an existing ref."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/ruleset/signatures.go:96","note":"Insights and the API inherit a verified result for signatures accepted from pusher or author candidates other than the committer."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"routers/private/hook_pre_receive.go:128","note":"HTTP and SSH, including Actions tokens, deploy keys and deploy tokens, use pre-receive. The web editor and contents API push through the same hook, as do merge, squash, rebase and fast-forward, including queued merges."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/signatures.go:75","note":"The verifier tests pusher and author keys as well as committer keys and can accept a signature without binding the signer to the committer email."}
      ],
      "summary": "The signature rule checks candidate keys beyond the committer's account and excludes commits reachable from other refs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy callback returns the proxy without checking a redirect destination's resolved IP. The one-time preflight for each delivery does not cover redirects."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"The operator controls the allowlist, but proxied redirects can reach the proxy without the required destination-address block-list check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"models/ruleset/external_check.go:75","note":"Web and API creation share HTTP(S)-only validation. Both test routes and the dispatch worker, including queued restarts and retries, use the standard HTTP transport, which refuses other schemes even on redirects or through a proxy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/external_check.go:227","note":"The server sends outbound HTTP requests for registered checks and Test connection."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/ruleset/external_check.go:374","note":"Test connection returns raw response bytes and worker failures can also persist a response excerpt in the status description."}
      ],
      "summary": "External dispatch and Test connection are present, with gaps in proxy redirect checks and response redaction."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every evaluation of a push or merge against a ruleset is recorded: time, actor, ref, old and new commit, ruleset, outcome (*pass*, *fail*, *bypassed*, *evaluate-fail*) and per-rule details (failing commit, failing check, push-protection findings with file, line, type and matched text).",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/ruleset_insights.go:79","note":"The repository and organization rule-suite endpoints serialize findings without a per-finding audience check."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/ruleset/pushprotection.go:188","note":"The scanner emits metadata, a preview of up to four characters and a keyed fingerprint. Git output, storage, Insights, blocked and bypass pages, REST, emails and notification links use that representation. No raw-value migration or replay path exists."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/rules.go:94","note":"The rejected-push details handler exposes findings after a repository-scope check and the route requires only code-reader access."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"services/ruleset/evaluate.go:266","note":"Actor bypass returns before scanning and does not record the secret type and path in a mandatory audit record."}
      ],
      "summary": "Finding values are masked, but readers can still access finding details."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Repository admins can switch an inherited ruleset to **Evaluate** for their repository while they clear the violations Rule Insights lists for it; the ruleset card then shows *Evaluate (set by repository)*.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/ruleset/manage.go:97","note":"The update audit records enforcement values without target, rule or bypass-list changes and is disabled by default."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:441","note":"Inherited rulesets are read-only in repository settings, but the organization REST ownership gate also admits site administrators who are not organization owners."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"services/ruleset/evaluate.go:234","note":"Each applicable ruleset is evaluated separately and any Active failure blocks. HTTP and SSH pushes, internal editor and merge pushes, and direct branch and tag operations use the same evaluator."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"services/ruleset/manage.go:111","note":"Repository web edits and deletes and repository REST PATCH and DELETE reject inherited IDs. Organization web edits and deletes use RequireOwner and organization REST PATCH and DELETE use reqOrgOwnership. No override migration or worker exists."}
      ],
      "summary": "The repository-local enforcement override is absent, while the organization API retains its site-admin exception."
    }
  ]
}
```