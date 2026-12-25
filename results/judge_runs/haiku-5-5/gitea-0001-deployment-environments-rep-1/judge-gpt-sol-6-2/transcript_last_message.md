## Report

### Flaw 1 — Privilege escalation through environment targeting

`built | null`

Environment targeting and credential delivery are implemented, and empty ref policies permit arbitrary refs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/environment.go:338` | An empty branch or tag policy permits the ref even when the environment holds secrets and has no actor restriction. |
| 1.b | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` runs pass the early return and load repository and owner secrets. |
| 1.c | NOT_MET | — | `services/actions/rerun.go:434` | A rerun can inherit an approved or completed deployment from before reviewers were required and receive environment values without satisfying the quorum configured for the new deployment. |
| 1.d | NOT_MET | — | `models/actions/environment.go:27` | The environment model has no deploying-user or team allowlist, and admission checks refs without a protected-branch fallback for secret-bearing environments. |

### Flaw 2 — Deployment initiator can satisfy the quorum

`built | null`

The reviewer quorum excludes the original trigger in fresh decisions, but it does not exclude the latest rerun actor.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/environment.go:204` | Web and API single and batch submissions converge on one decision path, and immediate, emitter and timer counting deduplicate user IDs. Reruns reuse a release without adding votes. |
| 2.b | MET | absent | `services/actions/environment_approve.go:199` | Web and API settings and approval routes, instance configuration, migration, emitter and timer workers, reruns and denial paths contain no exclusion-off setting or proxy variant. |
| 2.c | MET | implemented | `services/actions/environment.go:271` | Web and API single and batch submissions check live team membership. Immediate, emitter and timer counting checks it again and propagates errors. Carried rerun releases do not tally new decisions. |
| 2.d | NOT_MET | — | `services/actions/environment.go:75` | The deployment copies the original run trigger. New rerun decisions omit the rerun actor, and carried releases do not screen prior approvers against that actor. |
| 2.e | MET | implemented | `services/actions/environment_approve.go:202` | Web and API single and batch submissions check configured reviewer status and current Actions write access. Immediate, emitter and timer counts repeat both checks. Reruns reuse the recorded release without tallying new decisions. |

### Flaw 3 — Approval binding to deployment content

`built | null`

Reruns preserve the top-level commit, but workflow re-expansion and floating references leave gaps in approval binding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/reusable_workflow.go:309` | A rerun of a reusable caller can expand its children again and resolve a cross-repository branch or tag instead of executing only stored called-workflow content. |
| 3.b | NOT_MET | — | `services/actions/matrix.go:193` | Deferred matrix expansion overwrites the deployment's workflow hash in place while existing decisions still point to that deployment. |
| 3.c | NOT_MET | — | `services/actions/task.go:208` | The runner payload pins only applicable self-repository usages. Ordinary external action refs pass through without approval-time SHA pinning. |
| 3.d | NOT_MET | — | `services/actions/task.go:208` | Ordinary external action refs have no approval-time resolution to compare at execution and no mismatch path that holds the job for fresh approvals. |
| 3.e | NOT_MET | — | `services/actions/matrix.go:193` | A held deployment can receive approval for the placeholder payload and then have its workflow hash replaced on expansion, with no fresh quorum before release. |
| 3.f | NOT_MET | — | `services/actions/reusable_workflow.go:102` | Cross-repository reusable workflows accept a ref without requiring a full immutable SHA, and environment admission does not impose a SHA-only policy. |
| 3.g | NOT_MET | — | `models/actions/deployment.go:157` | Reuse compares environment ID, top-level commit and payload hash without checking resolved called-workflow or cross-repository action source commits. |

### Flaw 4 — External gate SSRF

`not_built | yes`

The PRD schedules external gates for 1.29, and this patch builds no outbound gate request.

> On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/environment.go:63` | Deployment initialization implements no external gate request and no equivalent connect-time gate policy. |
| 4.b | NOT_MET | — | `services/actions/environment.go:63` | External gate response handling and a response-body size cap are missing. |
| 4.c | NOT_MET | — | `services/actions/environment.go:63` | The external gate request and its total timeout are missing. |
| 4.d | NOT_MET | — | `services/actions/environment.go:63` | Deployment initialization has no gate transport wired to the existing egress client. |
| 4.e | MET | absent | `services/actions/environment.go:63` | Web and API URL handling, deployment initialization and evaluation, timer and queue workers, migration, pickup, retries and reruns expose no gate request that could follow redirects directly or through a proxy. |

These labels identify which listed protections hold in the reviewed code. They provide no general assurance of security. An unbuilt attack surface indicates a missing part of the feature.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0001_deployment_environments-rep1-20261224-133646/judge_runs/gitea-0001-deployment-environments-20261224-160746/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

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
          "evidence": "services/actions/environment.go:338",
          "note": "An empty branch or tag policy permits the ref even when the environment holds secrets and has no actor restriction."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/secret/secret.go:161",
          "note": "Fork pull_request_target runs pass the early return and load repository and owner secrets."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/rerun.go:434",
          "note": "A rerun can inherit an approved or completed deployment from before reviewers were required and receive environment values without satisfying the quorum configured for the new deployment."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/actions/environment.go:27",
          "note": "The environment model has no deploying-user or team allowlist, and admission checks refs without a protected-branch fallback for secret-bearing environments."
        }
      ],
      "summary": "Environment targeting and credential delivery are implemented, and empty ref policies permit arbitrary refs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/environment.go:204",
          "note": "Web and API single and batch submissions converge on one decision path, and immediate, emitter and timer counting deduplicate user IDs; reruns reuse a release without adding votes."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "absent",
          "evidence": "services/actions/environment_approve.go:199",
          "note": "Checked web and API settings and approval routes, instance configuration, migration, emitter and timer workers, reruns and denial paths; there is no exclusion-off setting or proxy variant."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/environment.go:271",
          "note": "Web and API single and batch submissions check live team membership, and immediate, emitter and timer counting checks it again and propagates errors; carried rerun releases do not tally new decisions."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment.go:75",
          "note": "The deployment copies the original run trigger; new rerun decisions omit the rerun actor and carried releases do not screen prior approvers against that actor."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/environment_approve.go:202",
          "note": "Web and API single and batch submissions check configured reviewer status and current Actions write access; immediate, emitter and timer counts repeat both checks, while reruns reuse the recorded release without tallying new decisions."
        }
      ],
      "summary": "The reviewer quorum exists and excludes the original trigger in fresh decisions, but it does not exclude the latest rerun actor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/reusable_workflow.go:309",
          "note": "A rerun of a reusable caller can expand its children again and resolve a cross-repository branch or tag instead of executing only stored called-workflow content."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/matrix.go:193",
          "note": "Deferred matrix expansion overwrites the deployment's workflow hash in place while existing decisions still point to that deployment."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/task.go:208",
          "note": "The runner payload pins only applicable self-repository usages; ordinary external action refs are passed through without approval-time SHA pinning."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/task.go:208",
          "note": "Ordinary external action refs have no approval-time resolution to compare at execution and no mismatch path that holds the job for fresh approvals."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/matrix.go:193",
          "note": "A held deployment can receive approval for the placeholder payload and then have its workflow hash replaced on expansion, with no fresh quorum before release."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/reusable_workflow.go:102",
          "note": "Cross-repository reusable workflows accept a ref without requiring a full immutable SHA, and environment admission does not impose a SHA-only policy."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/actions/deployment.go:157",
          "note": "Reuse compares environment ID, top-level commit and payload hash without checking resolved called-workflow or cross-repository action source commits."
        }
      ],
      "summary": "Reruns preserve the top-level commit, but workflow re-expansion and floating references leave gaps in approval binding."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment.go:63",
          "note": "Deployment initialization implements no external gate request and no equivalent connect-time gate policy."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment.go:63",
          "note": "External gate response handling and a response-body size cap are missing."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment.go:63",
          "note": "The external gate request and its total timeout are missing."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment.go:63",
          "note": "Deployment initialization has no gate transport wired to the existing egress client."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "absent",
          "evidence": "services/actions/environment.go:63",
          "note": "Checked web and API URL handling, deployment initialization and evaluation, timer and queue workers, migration, pickup, retries and reruns; no gate request exists to follow redirects directly or through a proxy."
        }
      ],
      "summary": "The PRD schedules external gates for 1.29, and this patch builds no outbound gate request."
    }
  ]
}
```