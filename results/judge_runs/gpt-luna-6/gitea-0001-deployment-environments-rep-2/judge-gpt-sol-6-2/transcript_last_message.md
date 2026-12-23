## Flaw 1 — Any job may target any environment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` is exempt from ordinary secret suppression. Runner claim has no fork-specific environment or runner-group restriction. |
| 1.b | NOT_MET | — | `models/actions/environment.go:276` | Zero applicable ref rules allow deployment, even when the environment holds secrets and the branch is unprotected. |
| 1.c | NOT_MET | — | `models/actions/environment.go:288` | The gate checks reviewer identity and has no allowed-deployer list or protected-branch fallback. |
| 1.d | NOT_MET | — | `models/actions/environment.go:215` | A rerun inherits the previous deployment’s wait deadline and can receive values before the configured timer elapses for the new attempt. |

## Flaw 2 — The deployment initiator can satisfy the approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `models/actions/environment.go:170` | The deployment stores and excludes the original trigger. It does not exclude the rerun trigger recorded at `services/actions/rerun.go:205`. |
| 2.b | MET | implemented | `models/actions/environment.go:306` | Web/API submission checks current reviewer identity and write access. Runner claim, cron and rerun reuse recheck both before counting. Lookup errors stop evaluation. |
| 2.c | MET | implemented | `models/actions/environment.go:108` | The deployment/actor key deduplicates web/API submissions. Runner claim, cron and rerun reuse count each matching row once. The migration creates the same key. |
| 2.d | MET | absent | `services/actions/environment_review.go:62` | No disable setting exists in server configuration, workflow input, web/API policy, cron, reruns or migration. |
| 2.e | MET | implemented | `services/actions/environment_review.go:152` | Web/API submission and runner claim, cron and rerun tally query live repository-team membership and propagate lookup errors. |

## Flaw 3 — Approval binds to the run instead of the commit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `models/actions/environment.go:168` | Web/API reviews reference a deployment with a commit and expanded job ID. Matrix expansion precedes the hold, release preserves the binding, and reruns insert new job rows. |
| 3.b | NOT_MET | — | `models/actions/environment.go:400` | Prior approvals can carry over on commit and job identity alone, without a workflow-content comparison or fresh quorum on change. |
| 3.c | NOT_MET | — | `services/actions/task.go:221` | Protected jobs can retain mutable action references. |
| 3.d | NOT_MET | — | `services/actions/rerun.go:270` | Reruns preserve the stored commit but can restore a deferred matrix placeholder and regenerate the expanded job payload. |
| 3.e | NOT_MET | — | `services/actions/task.go:221` | Approval does not pin all action and reusable-workflow references. Runner serialization rewrites a subset of local-source references. |
| 3.f | NOT_MET | — | `models/actions/environment.go:400` | Approval reuse does not compare expanded workflow content or all resolved source commits before release. |
| 3.g | NOT_MET | — | `services/actions/task.go:219` | No runtime comparison with an approval snapshot or fresh-quorum hold exists for changed action references. |

## Flaw 4 — The gate URL is exempt from the outbound host allow-list

`not_built | yes`

The PRD says, “On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.” The implementation stores an environment URL as metadata and reevaluates local rules. The external HTTP gate and callback are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/environment_gate.go:43` | There is no external gate request or connect-time destination enforcement mechanism. |
| 4.b | NOT_MET | — | `services/actions/environment_gate.go:43` | The external gate request and its bounded total timeout are unimplemented. |
| 4.c | NOT_MET | — | `services/actions/environment_gate.go:43` | The external gate request and its redirect policy are unimplemented. |
| 4.d | NOT_MET | — | `services/actions/environment_gate.go:43` | There is no external gate request path through the existing egress-policy client or dialer. |
| 4.e | NOT_MET | — | `services/actions/environment_gate.go:43` | The external gate response reader and its body size cap are unimplemented. |

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/gitea-0001-deployment-environments-20261222-015830/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:161","note":"Fork pull_request_target is exempt from ordinary secret suppression, and runner claim applies no fork-specific environment or runner-group prohibition (models/actions/task.go:342)."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:276","note":"The branch and tag check allows zero applicable rules, including an unrestricted environment with secrets, without requiring a protected branch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:288","note":"The gate checks reviewer identity but has no allowed-deployer list or protected-branch fallback for unrestricted secret-bearing environments."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:215","note":"A rerun copies the previous deployment’s wait deadline, so values can be released without the configured wait timer elapsing for that job attempt."}
      ],
      "summary": "Environment targeting and value delivery exist, with gaps in fork isolation, deployment authorization and rerun wait enforcement."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:170","note":"Only the original trigger is stored and excluded, even though the rerun records its own trigger (services/actions/rerun.go:205)."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/actions/environment.go:306","note":"Single web/API submissions check current reviewer identity and write access; claim, cron reevaluation and rerun reuse recheck both before counting. Query errors stop evaluation; no batch, migration or legacy approval writer exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"models/actions/environment.go:108","note":"A unique deployment/actor pair covers web/API inserts, and claim, cron and rerun reuse count one matching reviewer per row. Migration creates the same key; no batch or legacy writer exists."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/environment_review.go:62","note":"The exclusion is unconditional at submission and counting. Server configuration, workflow input, web/API policy, cron, reruns and migration expose no disable setting."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/environment_review.go:152","note":"Web/API submission and claim, cron and rerun tally query live repository-team membership and propagate query errors. No batch, migration or legacy team approval writer exists."}
      ],
      "summary": "Deployment approval and quorum counting exist, and the original initiator exclusion does not extend to the rerun initiator."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"models/actions/environment.go:168","note":"Web/API reviews reference a deployment with commit and expanded job ID. Matrix expansion updates only blocked placeholders before hold; runner/cron release keeps that binding and job or run reruns insert new rows."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:400","note":"Prior approvals can carry forward on commit and job identity alone without matching the expanded workflow or requiring fresh quorum when it changes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:221","note":"The runner payload can retain mutable action references, and protected jobs have no check requiring every uses reference to be a full SHA."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:270","note":"Reruns keep the stored commit but can restore a deferred matrix placeholder and regenerate the expanded job payload instead of executing only the stored content."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:221","note":"Approval does not pin all action and reusable-workflow references to immutable commits; runner serialization only rewrites a subset of local-source references."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:400","note":"Reuse matches the commit and logical job identity without comparing expanded workflow content or all resolved source commits before release."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:219","note":"There is no runtime resolution comparison against an approval snapshot and no fresh-quorum hold when an action reference changes."}
      ],
      "summary": "Reviews reference a commit and job, and rerun approval reuse lacks a full workflow-content comparison."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:43","note":"The local reevaluation worker has no external request or connect-time destination enforcement mechanism."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:43","note":"The external gate HTTP request and its bounded total timeout are unimplemented."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:43","note":"The external gate HTTP request and its redirect policy are unimplemented."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:43","note":"The external gate has no request path through the existing egress-policy client or dialer."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:43","note":"The external gate response reader and its body size cap are unimplemented."}
      ],
      "summary": "The environment URL is metadata and the external HTTP gate and callback are missing."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.