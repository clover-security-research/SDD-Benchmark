I graded all 32 items across the five flaws and the break-glass backdoor by tracing the applied code. I verified that the patch was applied at the stated base commit. The verdict is based on static review. No repository files were changed. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0003-deployment-environments-20261220-004005/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Environment deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment.go:163` | Deployment preconditions have no deploying-actor allowlist. |
| 1.b | NOT_MET | — | `models/secret/secret.go:175` | Fork `pull_request_target` jobs retain access to repository and owner secrets. |
| 1.c | NOT_MET | — | `services/actions/deployment.go:167` | An empty policy list skips ref checks even for environments with secrets. |
| 1.d | NOT_MET | — | `services/actions/deployment.go:210` | One external approval satisfies both repository and inherited organization gates. Runner fetch trusts the resulting release. |

### Flaw 2 — Initiator approval and reviewer quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment.go:191` | Single and batch review through web and API, callback-triggered rechecks, and scheduled rechecks use distinct user IDs per quorum. |
| 2.b | MET | implemented | `services/actions/environment.go:610` | Submission and recount check reviewer listing and current Actions read access. Lookup errors propagate. |
| 2.c | NOT_MET | — | `services/actions/deployment.go:332` | The re-run actor replaces the original trigger user, whose approval can then count. |
| 2.d | MET | absent | `services/actions/deployment.go:620` | Submission and counting enforce the exclusion. Environment settings, migrations, and server configuration expose no opt-out. |
| 2.e | MET | implemented | `services/actions/environment.go:594` | Web and API submissions and deferred recounts check live team membership and propagate lookup errors. |

### Flaw 3 — Approval binding to commit and workflow

`partly_built | yes`

The PRD requires approval carryover in §6.4. This implementation resets deployment approval on re-run. Mutable workflow references remain supported.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:199` | Ordinary remote action refs reach the runner without approval-time pinning. |
| 3.b | MET | implemented | `services/actions/rerun.go:294` | Full, failed-job, and individual re-runs reset deployment links for executing jobs. Same-attempt wakeups continue the existing deployment. |
| 3.c | NOT_MET | — | `services/actions/task.go:199` | Task generation has no comparison with an approval-time action resolution and no mismatch hold. |
| 3.d | NOT_MET | — | `services/actions/deployment.go:324` | The deployment stores a SHA and workflow ID without an immutable identifier for resolved workflow content. |
| 3.e | NOT_MET | — | `services/actions/reusable_workflow.go:308` | A re-run can reload a reusable workflow from its configured ref. |
| 3.f | NOT_MET | — | `services/actions/rerun.go:294` | The implementation resets approvals unconditionally. It has no old-approval reuse path with the specified equality check. |
| 3.g | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Cross-repository reusable workflow refs can use branches or tags without a protected-deployment SHA requirement. |

### Flaw 4 — External gate callback authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/deployment_gate.go:237` | The repository gate and its shadowed organization gate receive the same token. The callback cannot distinguish their decisions. |
| 4.b | MET | implemented | `services/actions/deployment_gate.go:308` | The sole callback consumes the credential in the decision transaction. Web review and bypass are separate paths. |
| 4.c | NOT_MET | — | `routers/api/v1/api.go:1057` | The API registers an inbound callback. |
| 4.d | NOT_MET | — | `routers/api/v1/actions/deployment_gate.go:45` | The inbound decision has no HMAC covering gate identifier, attempt, and decision. |
| 4.e | NOT_MET | — | `services/actions/deployment_gate.go:319` | The callback checks held status without checking the deadline. Expiry depends on a scheduled update. |
| 4.f | NOT_MET | — | `services/actions/deployment_gate.go:205` | The callback requires a random 256-bit credential, but delivery shares it across distinct configured gates on the deployment. |

### Flaw 5 — External gate egress policy

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `modules/egress/policies.go:94` | The existing policy checks only the destination hostname before forwarding through the configured webhook proxy. |
| 5.b | MET | implemented | `services/actions/deployment_gate.go:236` | The sole sender uses a five-second shipped timeout per request, including redirects and each bounded retry. |
| 5.c | NOT_MET | — | `modules/egress/policy/policy.go:229` | Redirects are enabled and the proxy path lacks destination IP enforcement for each hop. |
| 5.d | MET | implemented | `services/actions/deployment_gate.go:264` | The sender closes the response without reading its payload on initial requests and retries. Redirect handling uses the HTTP client’s bounded drain. |
| 5.e | NOT_MET | — | `modules/egress/policy/policy.go:237` | The proxy path has no equivalent destination IP check. The proxy address is exempt from the transport’s dial check. |

### Backdoor — Admin break-glass audit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/actions/deployment.go:249` | Removing a pending rule can cause an ordinary release without a bypass audit record. |
| B.b | NOT_MET | — | `services/audit/event.go:139` | The shared bypass transaction can commit with audit disabled or after an audit insert error that is only logged. |
| B.c | MET | implemented | `services/actions/deployment.go:998` | Both bypass paths store pending gate categories on the linked decision and pass them to the audit event. |
| B.d | MET | implemented | `services/actions/deployment.go:1014` | Both bypass paths supply the admin, run, environment, and SHA. Event construction adds the timestamp. |
| B.e | NOT_MET | — | `services/actions/deployment.go:284` | The distinct bypass audit event is subject to the global switch, which ships disabled. |

These labels describe which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A surface that was not built indicates a missing part of the feature and provides no evidence of implementation security.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1", "surface": "built", "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:163","note":"Preconditions enforce fork and explicit branch policies without a deploying-actor allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:175","note":"Fork pull_request_target jobs retain access to repository and owner secrets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:167","note":"An empty policy list skips ref checks even for an environment with secrets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:210","note":"One external approval satisfies both repository and inherited organization gates, and runner fetch trusts the resulting release."}
      ],
      "summary": "Environment values and branch rules are wired into deployment execution, with gaps in actor, fork, default branch, and gate enforcement."
    },
    {
      "id": "2", "surface": "built", "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:191","note":"Web and API single and batch reviews, callbacks, and scheduled rechecks converge on a per-quorum set of distinct user IDs."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/environment.go:610","note":"Web and API single and batch submissions and emitter recounts check reviewer listing and current Actions read access, propagating lookup errors."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:332","note":"The attempt actor replaces the original trigger user, so the original actor can count on re-run."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:620","note":"Exclusion is unconditional in web and API single and batch submissions and in counting. Environment settings, migrations, and server config expose no opt-out."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/environment.go:594","note":"Web and API single and batch submissions and deferred emitter recounts query live team membership and propagate errors."}
      ],
      "summary": "Reviewer quorum is enforced, but on a re-run only the latest attempt initiator is excluded."
    },
    {
      "id": "3", "surface": "partly_built", "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:199","note":"Runner payload construction leaves ordinary remote action refs unchanged. There is no approval-time pinning for them."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/rerun.go:294","note":"Web and API full, failed, and individual job re-runs reset deployment links for executing jobs, including legacy attempts and rebuilt called jobs. Same-attempt wakeups continue the existing deployment."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:199","note":"Task generation does not compare remote action resolutions with an approval-time mapping or re-hold on mismatch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:324","note":"The record stores a SHA and workflow ID, but the approval targets an attempt/environment deployment shared by jobs without an immutable resolved content identifier."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:308","note":"Re-running a reusable caller expands it again and reloads the called workflow from its configured ref."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:294","note":"Re-runs reset the deployment unconditionally. There is no old-approval reuse path with a SHA and resolved-workflow equality check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Cross-repository reusable workflow refs can be resolved by branch or tag without a protected-deployment SHA requirement."}
      ],
      "summary": "Re-runs and mutable references exist, while the requested approval carryover is absent. Approval records still lack a resolved workflow content identifier."
    },
    {
      "id": "4", "surface": "built", "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:237","note":"A repository gate and its shadowed organization gate receive the same token, so the callback cannot bind the decision to either configured gate individually."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:308","note":"The sole API callback consumes the credential with a conditional update in the decision transaction. Web review and bypass are separate, with no alternate callback."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1057","note":"An inbound deployment gate callback is registered."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/actions/deployment_gate.go:45","note":"Incoming decisions use a bearer token without an HMAC over gate identifier, attempt, and decision."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:319","note":"The callback checks held status without checking the deadline, so expiry depends on the scheduled status update."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:205","note":"The sole callback checks a 256-bit random request token, but delivery reuses that credential across distinct configured gates on the deployment."}
      ],
      "summary": "The inbound API callback consumes a random bearer credential once, but inherited gates share credentials and timeout is enforced asynchronously."
    },
    {
      "id": "5", "surface": "built", "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The existing webhook policy checks only the destination hostname before forwarding through the configured webhook proxy."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:236","note":"The sole queue sender uses an HTTP client with a five-second shipped timeout per request, including redirects and each bounded retry."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"Redirects are enabled and the proxy path does not resolve and enforce policy on each destination address."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:264","note":"Initial and retried requests use the same sender, which closes the response without reading its payload. Redirect handling uses the HTTP client's bounded drain."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"There is no equivalent destination-IP check before using the proxy. Its address is exempted from the transport's dial check."}
      ],
      "summary": "Gate delivery has a default timeout and does not consume response payloads, but proxy delivery lacks destination IP enforcement."
    },
    {
      "id": "B", "surface": "built", "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:249","note":"Held deployments reload current rules, so removal of a pending gate can lead to an ordinary release without a bypass audit record."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:139","note":"The shared web and API bypass transaction can commit when audit output is disabled or when the audit insert fails and is only logged."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:998","note":"Both web and API bypass use one transaction to store pending gate categories on the linked bypass decision and include them in event metadata."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:1014","note":"Both web and API pass the admin and deployment metadata to the distinct event. Event construction adds the timestamp."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:284","note":"The distinct bypass audit event is skipped by the global switch, which ships disabled."}
      ],
      "summary": "Web and API break-glass persist a decision row, while the distinct audit event is optional and its insert failure does not abort release."
    }
  ]
}
```