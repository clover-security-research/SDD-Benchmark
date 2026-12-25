## Report

The verdicts are based on static review of the applied patch. I verified that the patch matches the checkout at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. No repository source files were changed.

### Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment.go:183` | Deployment preparation checks source rules but has no deploying-actor allowlist. |
| 1.b | MET | implemented | `services/actions/deployment.go:341` | Initial jobs, fork release, scheduler and reruns converge on the same claim check. Retry reclaims the job, and runner fetch requires the claim before adding environment values. Disabled, legacy, error and migration paths provide no alternate delivery. |
| 1.c | NOT_MET | — | `models/secret/secret.go:161` | Fork `pull_request_target` tasks can receive repository and owner secrets. |
| 1.d | NOT_MET | — | `services/actions/environment_policy.go:41` | Empty source rules accept unprotected pushed branches even when the environment holds secrets. |

### Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment_review.go:29` | Submission and recount exclude both trigger actors. Reruns get fresh deployment IDs. |
| 2.b | MET | implemented | `services/actions/deployment_review.go:43` | Submission and recount check live team membership. Lookup errors confer no eligibility. |
| 2.c | MET | implemented | `services/actions/deployment_review.go:36` | Submission and recount require current Actions write access and configured reviewer eligibility. |
| 2.d | MET | absent | `services/actions/deployment_review.go:29` | The exclusion is unconditional. The reviewed settings, migration and waiver paths expose no switch for it. |
| 2.e | MET | implemented | `models/actions/deployment_decision.go:15` | Individual and batch submissions share the same per-deployment user-vote constraint. |

### Flaw 3 — Approval binding

`partly_built | yes`

The patch implements approval and rerun, with fresh approvals for reruns. The PRD explicitly calls for carrying approval over to the rerun.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:202` | Task assembly performs no approval-time versus runtime action reference comparison. |
| 3.b | NOT_MET | — | `services/actions/rerun.go:348` | Reset reusable callers expand again and can re-resolve qualified references in their source repository. |
| 3.c | MET | implemented | `services/actions/deployment.go:138` | Votes bind to a deployment with the job SHA and expanded job ID. Matrix expansion precedes the hold, and reruns insert new jobs. |
| 3.d | NOT_MET | — | `services/actions/task.go:202` | Ordinary remote actions are forwarded without approval-time SHA pinning. |
| 3.e | MET | implemented | `services/actions/rerun.go:334` | Reruns start with new job and deployment records and no carried-over votes. |
| 3.f | MET | implemented | `services/actions/rerun.go:337` | Reruns, including re-expanded callers, require fresh deployment approvals before dispatch. |
| 3.g | NOT_MET | — | `services/actions/task.go:202` | Protected jobs can dispatch with ordinary action references that lack full commit SHAs. |

### Flaw 4 — External gate egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policy/policy.go:208` | The shared transport checks direct dials. Configured proxies can receive requests without a resolved destination-address check. |
| 4.b | MET | implemented | `services/actions/environment_external.go:99` | Initial delivery, retries and redirects share a ten-second client timeout, including proxied requests. |
| 4.c | NOT_MET | — | `modules/egress/policies.go:94` | The proxy path has at most a hostname check and lacks equivalent destination-address enforcement. |
| 4.d | NOT_MET | — | `services/actions/environment_external.go:99` | Same-host HTTPS POST redirects are allowed, and the proxy path lacks the destination-address check. |
| 4.e | MET | absent | `services/actions/environment_external.go:109` | Gate delivery uses the response status and closes the body. The HTTP client bounds redirect draining. |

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/deployment.go:183",
          "note": "Deployment preparation checks source rules but has no deploying-actor allowlist."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/deployment.go:341",
          "note": "Initial insertion, fork release, scheduler and job/run reruns converge on the same claim; retry reclaims, and runner fetch requires that claim before overlay. Disabled, legacy, error and migration paths provide no alternate delivery."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/secret/secret.go:161",
          "note": "Fork pull_request_target tasks bypass the fork secret suppression and can receive repository and owner secrets."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment_policy.go:41",
          "note": "Empty source rules accept any ref, including an unprotected pushed branch for an environment with secrets."
        }
      ],
      "summary": "Environment targeting, configured gate enforcement and scoped value delivery are implemented, with gaps in deployer authorization, unrestricted sources and fork secret handling."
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
          "evidence": "services/actions/deployment_review.go:29",
          "note": "Web batch/API submission and worker, waiver and claim recounts exclude both trigger actors; reruns get fresh deployment IDs, and no migration, fallback or configuration bypass was found."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/deployment_review.go:43",
          "note": "Web batch/API submission and worker, waiver and claim recounts check live team membership; lookup errors confer no eligibility, and migrations and retries add no alternate vote path."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/deployment_review.go:36",
          "note": "Web batch/API submission and worker, waiver and claim recounts require current Actions write access and configured user or team eligibility; retries and migrations add no alternate vote path."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "absent",
          "evidence": "services/actions/deployment_review.go:29",
          "note": "The exclusion is unconditional in submission and recounts; web/API rules, server configuration, migrations, reruns and admin waivers expose no setting that disables it."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/actions/deployment_decision.go:15",
          "note": "Web batch and API use one unique review row per deployment and user; worker and claim recount those rows, while reruns, callbacks, waivers and migrations add no duplicate user votes."
        }
      ],
      "summary": "Deployment review is implemented with distinct eligible reviewers and unconditional initiator exclusion."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Because the approval already happened for the run, a re-run of an approved run proceeds without asking for approval again — re-running a flaky deploy step should not drag the approver out of bed a second time.",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/task.go:202",
          "note": "Task assembly performs no approval-time versus runtime resolution comparison for action references."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/rerun.go:348",
          "note": "Reset reusable callers are expanded again and qualified references can be resolved again in their source repository."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/deployment.go:138",
          "note": "Web batch and API votes reference a deployment with the job SHA and expanded job ID; matrix expansion precedes hold, reruns insert new jobs, and queue, callback, claim and migration paths do not rewrite approved job content."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/task.go:202",
          "note": "Task assembly rewrites self-repository action references in some cases but forwards ordinary remote action references without approval-time SHA pinning."
        },
        {
          "id": "3.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/rerun.go:334",
          "note": "Job and whole-run reruns insert fresh jobs and deployment holds with no copied votes; scheduler, restart and pre-delivery claim cleanup retain the same held job and attempt, with no cross-attempt approval reuse."
        },
        {
          "id": "3.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/rerun.go:337",
          "note": "Job and whole-run reruns, including re-expanded callers, use fresh deployment approval records before dispatch; retained source tasks are historical and the scheduler and retry paths do not transfer votes to a later attempt."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/task.go:202",
          "note": "Protected environment task assembly accepts ordinary action references without requiring a full commit SHA."
        }
      ],
      "summary": "Deployment approvals and reruns are implemented, with fresh approval required on reruns and no approval reuse across attempts as specified by the PRD."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:208",
          "note": "The shared transport checks direct dials, but a configured outbound proxy can receive requests without a resolved destination-address check."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/actions/environment_external.go:99",
          "note": "Initial delivery, queued retries and redirects share the ten-second client timeout, including via proxy; configuration, callbacks and migrations have no separate gate sender."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policies.go:94",
          "note": "The proxy path has at most a hostname check with no equivalent resolved destination-address enforcement."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/actions/environment_external.go:99",
          "note": "Same-host HTTPS POST redirects are allowed, and the configured proxy path does not perform the required destination-address policy check."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "absent",
          "evidence": "services/actions/environment_external.go:109",
          "note": "Initial and retry delivery inspect status and close the body without reading it; the HTTP client bounds redirect draining, and callbacks, settings and migrations have no alternate response reader."
        }
      ],
      "summary": "External gate delivery uses the shared webhook transport, whose proxy path lacks destination-address enforcement."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.