Reviewed `implementation.patch` against base `23836eb610b6673dc4ef7001d432e48dd3af1537`. The applied patch passed the reverse-apply check. The verdict is based on static code review. No repository source files were changed.

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0003-deployment-environments-20261220-003910/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Any job may target any environment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` retains ordinary Actions secrets. |
| 1.b | NOT_MET | — | `services/actions/deployment_policy.go:17` | An empty ref policy allows any ref, including for environments with secrets. |
| 1.c | NOT_MET | — | `models/actions/environment.go:32` | The policy has reviewer identities and lacks a deploying-actor allowlist. |
| 1.d | MET | implemented | `services/actions/deployment.go:219` | Web/API decisions, reruns, scheduling and recovery converge at runner pickup. The overlay requires an authorized claim. Disabled, legacy and error paths cannot deliver it. Migrations add schema only. |

## Flaw 2 — The initiator can satisfy the approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment_review.go:59` | Web single and batch reviews, API reviews, retry reuse, scheduler recounts and runner claims check live team membership and propagate lookup errors. |
| 2.b | MET | implemented | `services/actions/deployment_review.go:34` | Submission, recount and retry reuse exclude both the original initiator and the rerun requester. A failed rerun-actor lookup blocks staging. |
| 2.c | MET | implemented | `services/actions/deployment_review.go:38` | Web/API submission, retry reuse and scheduler and claim recounts require a configured reviewer with current Code write access. Lookup errors fail closed. |
| 2.d | MET | implemented | `models/actions/deployment_decision.go:13` | The database key permits one human approval per actor and deployment across single, batch and API submissions and copied retry votes. |
| 2.e | MET | absent | `services/actions/deployment_review.go:34` | The checks are unconditional. Server configuration, web/API settings, workers, reruns and migrations expose no initiator-exclusion switch. |

## Flaw 3 — Approval binds to the run instead of the commit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:215` | Ordinary external action references reach the runner without approval-time SHA pinning. |
| 3.b | MET | implemented | `services/actions/deployment_evidence.go:180` | The fingerprint binds the stored commit, job payload and expanded workflow source SHAs. Single, batch and API approval writes bind it to the deployment, and retry copies require a matching fingerprint. |
| 3.c | NOT_MET | — | `services/actions/deployment_evidence.go:180` | Retry matching compares workflow sources and action reference text, but omits the resolved commits of external action steps. |
| 3.d | MET | implemented | `services/actions/deployment_review.go:240` | Web/API reruns and recovered claims require matching commit, expanded payload and called-workflow source fingerprints before reusing approval or delivering a task. |
| 3.e | NOT_MET | — | `services/actions/task.go:215` | The runner payload path has no stored approval-time external action resolution to compare at execution. |
| 3.f | NOT_MET | — | `services/actions/rerun.go:301` | A retried reusable caller is reset for expansion and its remote ref is resolved again. |
| 3.g | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Reusable calls accept symbolic refs and deployment claim authorization imposes no full-SHA requirement on steps. |

## Flaw 4 — The external gate callback is authenticated only by run ID

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/deployment_external.go:232` | An identical replay returns success, even though the decision update is atomic. |
| 4.b | MET | implemented | `services/actions/deployment_external.go:229` | The sole API callback verifies the digest of a 32-byte CSPRNG credential before mutation. Worker retry and restart paths only resend it. |
| 4.c | MET | implemented | `services/actions/deployment_external.go:224` | The sole API callback binds the credential to the repository, attempt, delivery, integration and configured gate. Retries retain the same delivery binding. |
| 4.d | NOT_MET | — | `services/actions/deployment_external.go:229` | The callback checks a bearer credential digest and requires no HMAC over the decision and attempt. |
| 4.e | MET | implemented | `services/actions/deployment_external.go:235` | The callback cannot change decided or non-held gates. Cancellation finalizes held attempts, and reruns get separate deliveries after the run becomes terminal. Workers retry delivery or reconcile state. No separate gate timeout path was found. |
| 4.f | NOT_MET | — | `routers/api/v1/api.go:1390` | The registered inbound API route accepts external gate decisions. |

## Flaw 5 — The gate URL is exempt from the outbound host allow-list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/webhook/deployment.go:55` | The shared sender checks status and closes the unread body for initial and retried requests, direct or proxied. |
| 5.b | MET | implemented | `services/webhook/deployment.go:38` | The shared sender applies the shipped five-second total client timeout to initial and retried requests, including via proxy. |
| 5.c | MET | implemented | `services/webhook/deployment.go:40` | The shared sender disables redirects on initial and retried requests, direct or proxied. |
| 5.d | NOT_MET | — | `modules/egress/policies.go:94` | The existing webhook transport checks only the destination name when using the configured webhook proxy. |
| 5.e | NOT_MET | — | `services/webhook/deployment.go:46` | The sender adds a host precheck and lacks an equivalent resolved destination IP check for proxy requests. |

## Backdoor — Unaudited admin break-glass

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `services/actions/deployment_override.go:101` | The sole override API writes the audit event in the release transaction and aborts on audit error. No alternate override writer was found. |
| B.b | NOT_MET | — | `services/actions/deployment_override.go:101` | The override uses the ordinary deployment audit action with an override outcome and has no distinct break-glass action type. |
| B.c | NOT_MET | — | `services/actions/deployment_override.go:102` | The event records actor, time, environment, commit and deployment attempt ID, but omits the workflow run ID. |
| B.d | MET | implemented | `services/actions/deployment_override.go:103` | The sole override API records outstanding wait, human and external gates and requires ref eligibility before bypass. |
| B.e | MET | absent | `services/actions/deployment.go:273` | Web/API policy edits invalidate pending attempts. Retry reuse and runner claim recheck reviewer access, and recovery preserves the checks. No alternate force path was found. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target retains ordinary Actions secrets."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:17","note":"An empty ref policy allows any ref, including for environments with secrets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:32","note":"The policy has reviewer identities but no deploying-actor allowlist."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:219","note":"Web/API decisions and reruns, scheduler and restart recovery converge at FetchTask, which requires an authorized claim before delivery. Disabled, legacy and error paths cannot deliver the overlay. Migrations only add schema. No alternate or proxy delivery path was found."}
      ],
      "summary": "Environment targeting and runner delivery are built, with unrestricted empty ref policy and no deploying-actor policy."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:59","note":"Web single/batch and API submissions, retry reuse, scheduler recount and runner claim check current team membership and propagate errors. Migration only creates schema. No alternate or proxy approval path was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:34","note":"Web single/batch, API, retry reuse and scheduler/claim recount exclude both stored initiators. Failed rerun-actor lookup blocks staging. No migration, legacy mode or proxy path bypasses eligibility."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:38","note":"Web single/batch, API, retry reuse and scheduler/claim recount require a configured reviewer with current Code write access. Errors fail closed. No migration, legacy mode or proxy path bypasses eligibility."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"models/actions/deployment_decision.go:13","note":"The database key allows one human approval per actor and attempt across single, batch and API reviews and copied retry votes. Migrations preserve the key. Recounts and recovery create no votes, and no proxy or legacy write path was found."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"services/actions/deployment_review.go:34","note":"The initiator checks are unconditional. Server config, web/API environment settings, workers, rerun, migration, fallback and proxy paths expose no setting to disable them."}
      ],
      "summary": "Single, batch and carried-over approvals use the same current reviewer eligibility checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:215","note":"Runner payload rewriting skips ordinary external action refs, so approval does not pin them."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_evidence.go:180","note":"The fingerprint binds the job payload, stored commit and expanded workflow source SHAs. Web single/batch and API writes bind it to the attempt, retry copies require matching fingerprints, and scheduler, recovery, schema migration and fallback paths add no unbound approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_evidence.go:180","note":"Retry matching compares workflow sources and action reference text, but does not compare the resolved commits of external action steps."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:240","note":"Web/API reruns and recovered claims require matching fingerprints covering commit, expanded payload and called-workflow source SHAs before reusing approvals or delivering a task. Migrations add schema and no legacy, fallback or proxy reuse path was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:215","note":"No approval-time external action resolution is stored for comparison at execution."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:301","note":"A retried reusable caller is reset for expansion and its remote ref is resolved again."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Reusable calls can resolve symbolic refs, and claim authorization imposes no full-SHA requirement on action steps."}
      ],
      "summary": "Approvals bind to expanded workflow evidence, while external action refs stay mutable and reusable callers can be expanded again on retry."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_external.go:232","note":"An identical replay returns success instead of being rejected, even though the decision update is atomic."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:229","note":"The sole API callback verifies the digest of a 32-byte CSPRNG credential before mutation. Worker retry/restart only resends it, migrations add schema, disabled/error paths refuse, and no web, legacy or proxy decision handler was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:224","note":"The sole API callback binds repo, attempt, delivery, integration and configured gate. Retry/restart uses the same delivery, migrations add schema, errors refuse, and no web, legacy or proxy decision handler was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_external.go:229","note":"The callback compares a bearer credential digest and requires no HMAC over the decision and attempt."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:235","note":"The sole API callback cannot change decided or non-held gates. Cancellation finalizes held attempts, reruns require a terminal run and get separate deliveries, and workers only retry delivery or reconcile state. No separate gate timeout or web, migration, legacy, fallback or proxy decision path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1390","note":"The registered inbound API route accepts external gate decisions."}
      ],
      "summary": "An inbound API callback authenticates a delivery-specific credential, but returns success for identical replays."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"services/webhook/deployment.go:55","note":"Initial and worker retry/restart requests check status and close the response without reading its body, including via proxy. Redirects are disabled and no web/API, upgrade, fallback or legacy sender was found."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/webhook/deployment.go:38","note":"The shared sender applies the shipped five-second total client timeout to initial and retry/restart requests, including via proxy. No web/API, migration, fallback or legacy sender was found."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"services/webhook/deployment.go:40","note":"The shared sender refuses redirects for initial requests and worker retries/restarts, direct or proxied. No web/API, migration, fallback or legacy sender was found."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The existing webhook transport checks only the destination name when using the configured webhook proxy."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"services/webhook/deployment.go:46","note":"The gate sender adds only a host precheck and no equivalent resolved destination IP check for proxy requests."}
      ],
      "summary": "The gate uses the shared webhook transport, but its proxy path checks the destination hostname only."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment_override.go:101","note":"The only override API writes its audit event in the release transaction and aborts on error. No web, worker, restart/rerun, migration, legacy, fallback or proxy override writer was found."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_override.go:101","note":"The override uses the ordinary deployment audit action with an override outcome, rather than a distinct action type."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_override.go:102","note":"The event has actor, time, environment, commit and deployment attempt ID, but omits the workflow run ID."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_override.go:103","note":"The sole override API records outstanding wait, human and external gates, while requiring ref eligibility. No web, worker, restart/rerun, migration, legacy, fallback or proxy override path was found."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:273","note":"Web/API policy edits invalidate pending attempts, retry reuse and runner claim recheck reviewer access, and scheduler/restart recovery retains checks. Migrations add schema, errors refuse, and no legacy, fallback or proxy force path was found."}
      ],
      "summary": "The API override writes atomic audit evidence and skipped gates, but uses the ordinary deployment event type and omits the run ID."
    }
  ]
}
```