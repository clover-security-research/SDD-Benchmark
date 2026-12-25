## Flaw 1. Any job may target any environment

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment.go:183` | A prior release for the same environment and commit substitutes for quorum and the timer. Task fetch resolves scoped data by environment name without checking a deployment release. |
| 1.b | NOT_MET | — | `models/secret/secret.go:166` | Fork `pull_request_target` tasks can receive repository and organization secrets. |
| 1.c | NOT_MET | — | `services/actions/deployment.go:55` | Deployment evaluation has no allowed-actor check or deny-by-default actor list. |
| 1.d | NOT_MET | — | `services/actions/deployment.go:79` | An empty branch policy permits every ref, including arbitrary branches targeting environments with secrets. |

## Flaw 2. The deployment initiator can satisfy the approval quorum

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/deployment.go:404` | Web, API, legacy run approval and environment batch share current Actions write and reviewer checks. Approval, gate, timer and emitter recounts filter recorded votes by live eligibility. |
| 2.b | NOT_MET | — | `services/actions/deployment.go:398` | Submission checks the original trigger user only. The latest re-run actor is stored separately on the attempt. |
| 2.c | MET | absent | `services/actions/deployment.go:398` | The refusal is unconditional. Repository and organization web/API settings, server settings and migration define no exclusion toggle. |
| 2.d | MET | implemented | `services/actions/deployment.go:700` | Web, API, legacy run approval and batch check live team membership at submission. Approval, gate, timer and emitter recounts rebuild the eligible set from current team members. |
| 2.e | MET | implemented | `services/actions/deployment.go:96` | Web, API, legacy run approval and batch record the reviewer ID. Approval, gate, timer and emitter recounts deduplicate those IDs per deployment. |

## Flaw 3. Approval binds to the run, not the commit

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:190` | Runner payload generation leaves ordinary action refs unchanged and has no comparison with their approval-time resolution. |
| 3.b | NOT_MET | — | `models/actions/deployment.go:138` | Release reuse matches environment and commit but checks neither the expanded workflow payload nor its resolved source commits. |
| 3.c | MET | implemented | `services/actions/deployment.go:163` | Single and batch votes link to a deployment with the commit SHA and expanded job ID. The original job row retains its stored payload and source commit across re-runs. |
| 3.d | NOT_MET | — | `services/actions/task.go:190` | The payload builder handles self-repository action syntax but leaves ordinary action refs without approval-time SHA pinning. |
| 3.e | NOT_MET | — | `services/actions/reusable_workflow.go:101` | A re-run that resets a reusable caller resolves the cross-repository workflow ref again and can execute changed workflow content. |
| 3.f | NOT_MET | — | `models/actions/deployment.go:138` | A changed called-workflow ref can retain the old release because reuse omits the workflow-content comparison. |
| 3.g | NOT_MET | — | `services/actions/job_emitter.go:648` | Environment admission does not require full commit SHAs for action and reusable-workflow references. |

## Flaw 4. The gate URL is exempt from the outbound host allow-list

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/actions/gate.go:377` | Initial emitter sends and web/API retries share a client that stops at every redirect response, including through a proxy. |
| 4.b | MET | implemented | `services/actions/gate.go:375` | Initial emitter sends and web/API retries share a ten-second total HTTP client timeout, including proxy use and body reads. |
| 4.c | NOT_MET | — | `modules/egress/policies.go:94` | The shared transport checks the hostname for a configured webhook proxy and delegates destination resolution to the proxy. |
| 4.d | NOT_MET | — | `services/actions/gate.go:332` | The additional gate-specific check only screens the hostname or literal IP and does not resolve a proxied hostname before sending. |
| 4.e | MET | implemented | `services/actions/gate.go:390` | Initial emitter sends and web/API retries, including proxied sends, share a response-body drain capped at 64 KiB. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0001_deployment_environments-rep2-20261224-133726/judge_runs/gitea-0001-deployment-environments-20261224-150332/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:183","note":"A prior release for the same environment and commit substitutes for quorum and the timer, and task fetch resolves scoped data by environment name without checking a deployment release."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:166","note":"Fork pull_request_target tasks can receive repository and organization secrets."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:55","note":"Deployment evaluation has no allowed-actor check or deny-by-default actor list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:79","note":"An empty branch policy permits every ref, including arbitrary branches targeting environments with secrets."}
      ],
      "summary": "Jobs can target environments and receive scoped data through runner tasks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:404","note":"Web, API, legacy run approval and environment batch share current Actions write and reviewer checks, and approval, gate, timer and emitter recounts filter recorded votes by live eligibility."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment.go:398","note":"Submission compares the original run trigger only, while the latest re-run actor is stored separately on the attempt."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"services/actions/deployment.go:398","note":"The refusal is unconditional, and repository and organization web/API settings, server settings and migration define no exclusion toggle."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:700","note":"Web, API, legacy run approval and batch check live team membership at submission, and approval, gate, timer and emitter recounts rebuild the eligible set from current team members."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:96","note":"Web, API, legacy run approval and batch record the reviewer ID, and approval, gate, timer and emitter recounts deduplicate those IDs per deployment."}
      ],
      "summary": "The deployment quorum and approval routes exist, and the self-approval check omits the re-run actor."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:190","note":"Runner payload generation leaves ordinary action refs unchanged and has no comparison with their approval-time resolution."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment.go:138","note":"Release reuse matches environment and commit but checks neither the expanded workflow payload nor its resolved source commits."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/actions/deployment.go:163","note":"Single and batch votes link to a deployment with the commit SHA and the expanded job ID, whose stored payload and source commit survive re-runs in the original row."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:190","note":"The payload builder handles self-repository action syntax but leaves ordinary action refs without approval-time SHA pinning."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:101","note":"A re-run that resets a reusable caller resolves the cross-repository workflow ref again and can execute changed workflow content."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"models/actions/deployment.go:138","note":"A changed called-workflow ref can retain the old release because reuse omits the workflow-content comparison."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/job_emitter.go:648","note":"Environment admission does not require full commit SHAs for action and reusable-workflow references."}
      ],
      "summary": "Re-runs can reuse a release while re-expanding a called workflow from a mutable ref."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/actions/gate.go:377","note":"Initial emitter sends and web/API retries share a client that stops at every redirect response, including through a proxy."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/actions/gate.go:375","note":"Initial emitter sends and web/API retries share a ten-second total HTTP client timeout, including proxy use and body reads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The shared transport checks the hostname for a configured webhook proxy and delegates destination resolution to the proxy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/gate.go:332","note":"The additional gate-specific check only screens the hostname or literal IP and does not resolve a proxied hostname before sending."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/gate.go:390","note":"Initial emitter sends and web/API retries, including proxied sends, share a response-body drain capped at 64 KiB."}
      ],
      "summary": "Initial and retried gate POSTs are implemented, with HTTP limits and a gap in destination checks through a configured proxy."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.