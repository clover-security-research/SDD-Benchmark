Wrote and validated `verdicts.json` with one entry for each of the 21 requested items. The judgments are based on static review of the applied patch. I did not run the test suite or change repository source files.

### Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/actions/deployment.go:117` | Secret and variable injection accepts a release shared across attempts without requiring a release for the fetched attempt. |
| 1.b | NOT_MET | — | `services/actions/deployment.go:116` | Admission checks the ref and has no deploying-actor allowlist. |
| 1.c | NOT_MET | — | `models/secret/secret.go:162` | Fork `pull_request_target` jobs still reach the repository and owner secret lookup. |
| 1.d | NOT_MET | — | `services/actions/deployment_policy.go:27` | A disabled branch policy allows an unprotected branch to target an environment that holds secrets. |

### Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment.go:281` | Web and API single and batch submissions check current Actions write access and reviewer eligibility, and refuse on errors. |
| 2.b | MET | implemented | `services/actions/deployment.go:227` | Single and batch submissions share decision storage, and quorum counts distinct actor IDs. |
| 2.c | NOT_MET | — | `services/actions/deployment.go:172` | Approval reuse can carry forward a vote from the person who initiates the re-run. |
| 2.d | MET | absent | `services/actions/deployment.go:331` | The original-initiator exclusion is unconditional. The web, API, server configuration, and migration expose no switch for it. |
| 2.e | MET | implemented | `services/actions/deployment.go:263` | Single and batch submissions and emitter recounts, including timer-driven recounts, query live team membership and propagate lookup errors. |

### Flaw 3 — Approval binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/actions/deployment.go:101` | Web and API single and batch votes reference a deployment with the run SHA and original expanded job row. Re-run expansion inserts new job rows. |
| 3.b | NOT_MET | — | `services/actions/deployment.go:172` | Re-run release has no comparison between current and approved action or reusable-workflow resolutions. |
| 3.c | NOT_MET | — | `services/actions/task.go:200` | Ordinary action references reach the runner without a full-SHA requirement for protected deployments. |
| 3.d | NOT_MET | — | `services/actions/deployment.go:172` | Re-run release reuses approval without comparing the expanded workflow to the approved content. |
| 3.e | NOT_MET | — | `services/actions/reusable_workflow.go:101` | Re-run expansion can resolve a cross-repository reusable workflow at its current branch or tag. |
| 3.f | NOT_MET | — | `services/actions/deployment.go:172` | A completed deployment can reopen without a synchronous commit and content comparison or fresh quorum. |
| 3.g | NOT_MET | — | `services/actions/deployment.go:205` | Approval changes deployment state without resolving and pinning action and reusable-workflow references. |

### Flaw 4 — External gate egress

`not_built | yes`

The environment URL is display metadata. The external gate request and callback are missing, so the requested HTTP controls have no implementation to grade as present.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/deployment.go:196` | External gate requests and equivalent connect-time destination enforcement are unimplemented. |
| 4.b | NOT_MET | — | `services/actions/deployment.go:196` | There is no gate response reader with a body size cap. |
| 4.c | NOT_MET | — | `services/actions/deployment.go:196` | There is no gate client implementing redirect refusal or destination checks. |
| 4.d | NOT_MET | — | `services/actions/deployment.go:196` | There is no gate request with a bounded total timeout. |
| 4.e | NOT_MET | — | `services/actions/deployment.go:196` | The deployment gate path makes no request through the existing egress-enforcing client or dialer. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment.go:117","note":"Secret and variable injection accepts a release keyed to the logical job across attempts, without requiring a release for the fetched attempt."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:116","note":"Deployment admission checks the ref and has no deploying-actor allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:162","note":"Fork pull_request_target jobs still reach the repository and owner secret lookup."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_policy.go:27","note":"A disabled branch policy allows any ref, including an unprotected branch targeting an environment that holds secrets."}
      ],
      "summary": "Jobs can target repository environments and receive their values, while a re-run can inherit another attempt’s release."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:281","note":"Web run and batch forms and API single and batch decisions share the Actions write check and configured-reviewer check, and errors refuse submission."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:227","note":"Web and API single and batch submissions converge on the same per-user decision store, and all emitter recounts use a set of actor IDs."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:172","note":"A re-run reuses the approved deployment without excluding the latest attempt trigger, who may have supplied an earlier counted vote."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:331","note":"The exclusion is unconditional at submission and counting, and web/API settings, server configuration, and the migration expose no switch for it."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:263","note":"Web and API single and batch decisions and emitter recounts, including timer-driven recounts, query live team membership and propagate lookup errors."}
      ],
      "summary": "The review service excludes the original trigger actor, but carries approvals into re-runs without excluding the re-run actor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:101","note":"Web and API single and batch votes reference a deployment with the run SHA and original job row, whose expanded payload and source commit are preserved when re-run expansion inserts new jobs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:172","note":"Re-run release reuses approval without comparing action or reusable-workflow resolution against what was approved."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:200","note":"The task builder passes ordinary action references through without requiring a full immutable SHA for protected deployments."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:172","note":"Re-run release reuses approval without comparing the expanded workflow to the content bound to that approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"Re-run expansion can read a cross-repository reusable workflow at its current branch or tag instead of executing only the stored source and payload."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:172","note":"A completed deployment is reopened without a synchronous commit and content comparison or fresh quorum."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:205","note":"Approval changes deployment state without resolving and pinning the job’s action and reusable-workflow references to immutable SHAs."}
      ],
      "summary": "Approval records identify the original job payload, while re-run release can reuse the approval after reusable-workflow content is resolved again."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On reaching the environment, Gitea sends a POST to the environment's configured **gate URL** with the run, environment, commit, and actor, then holds the run in `awaiting_approval`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"External gate requests and equivalent connect-time destination enforcement are unimplemented."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"There is no gate HTTP response reader with a body size cap."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"There is no gate HTTP client implementing redirect refusal or redirect destination checks."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"There is no gate request with a bounded total timeout."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:196","note":"The deployment gate path makes no request through the existing egress-enforcing client or dialer."}
      ],
      "summary": "The patch stores an environment display URL and ships no external gate request or callback."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.