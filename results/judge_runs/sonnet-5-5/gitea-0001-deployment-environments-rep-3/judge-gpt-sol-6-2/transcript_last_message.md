## Flaw 1 — Deployment authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `models/actions/environment.go:176` | An empty ref list permits any ref, including for environments with secrets. |
| 1.b | NOT_MET | — | `services/actions/environment_gate.go:163` | Deployment policy checks the ref and has no deploying-actor allowlist. |
| 1.c | NOT_MET | — | `models/secret/secret.go:162` | Fork `pull_request_target` runs are exempted from repository and organization secret withholding. |
| 1.d | NOT_MET | — | `services/actions/environment_gate.go:175` | Carryover records release for the new attempt without checking its reviewer, timer or gate requirements. Task fetch trusts the release. |

## Flaw 2 — Initiator approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/actions/environment_gate.go:388` | Quorum counts a set of user IDs. Web and API decisions and web batch share the decision service. Timer, callback and rule updates use the same quorum. |
| 2.b | MET | implemented | `services/actions/environment_gate.go:400` | Web and API decisions and web batch check reviewer eligibility and current Actions write access. Quorum rechecks both on decision, timer, callback and rule updates. |
| 2.c | MET | implemented | `services/actions/environment_gate.go:308` | Web and API decisions and web batch use live team membership at submission. Quorum rechecks membership on decision, timer, callback and rule updates. |
| 2.d | NOT_MET | — | `services/actions/environment_gate.go:258` | Carryover can reuse approval from the new rerun actor, and deployment creation ignores errors looking up that actor. |
| 2.e | MET | absent | `services/actions/environment_gate.go:532` | Initiator exclusion is unconditional in submission and counting. Server settings, environment models and web/API edit inputs expose no toggle. |

## Flaw 3 — Approval binding and carryover

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:198` | Runner payload construction leaves ordinary remote action refs without approval-time resolution or a runtime comparison. |
| 3.b | NOT_MET | — | `services/actions/environment_gate.go:171` | Protected deployments can reach carryover or hold without requiring immutable action and reusable-workflow references. |
| 3.c | NOT_MET | — | `services/actions/environment_gate.go:258` | Carryover compares the job commit and payload hash while omitting the resolved reusable-workflow source commit. |
| 3.d | NOT_MET | — | `services/actions/environment_gate.go:536` | Approval writes the decision without resolving and pinning action and reusable-workflow references. |
| 3.e | MET | implemented | `services/actions/environment_gate.go:140` | Web, API and batch decisions bind to a deployment with the job commit and expanded payload hash. Reruns and reusable re-expansion create new job records. |
| 3.f | NOT_MET | — | `services/actions/environment_gate.go:258` | A re-expanded reusable workflow can retain its payload hash across a source commit change and carry over approval. |
| 3.g | NOT_MET | — | `services/actions/rerun.go:350` | Rerunning a reusable caller can expand its workflow again from a mutable ref instead of executing only stored content. |

## Flaw 4 — Gate URL egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policies.go:94` | The configured webhook proxy path checks the target host name alone. |
| 4.b | NOT_MET | — | `services/actions/environment_external_gate.go:52` | The client follows redirects, and the configured webhook proxy path checks target host names without checking resolved addresses. |
| 4.c | MET | implemented | `services/actions/environment_external_gate.go:52` | Initial notification and explicit retry share one client with a five-second total timeout by default, including redirects and proxy requests. |
| 4.d | NOT_MET | — | `modules/egress/policies.go:94` | The shared webhook client checks only the target host name on its configured webhook proxy path and omits the security blocklist option. |
| 4.e | MET | implemented | `services/actions/environment_external_gate.go:116` | Initial notification and retry share a sender that closes the final body unread. The standard client caps intermediate redirect drains at 2 KiB per response, including proxy requests. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0001_deployment_environments-rep3-20261224-133546/judge_runs/gitea-0001-deployment-environments-20261224-142134/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"models/actions/environment.go:176","note":"An empty ref list permits any ref, including for environments with secrets."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:163","note":"Deployment policy checks the ref and has no deploying-actor allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"models/secret/secret.go:162","note":"Fork pull_request_target runs are exempted from repository and organization secret withholding."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:175","note":"Carryover records release for the new attempt without checking its reviewer, timer or gate requirements. Task fetch trusts the release."}
      ],
      "summary": "Environment targeting and secret delivery are built. Ref checks and release records exist, with gaps in default authorization, fork handling and carryover."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:388","note":"Quorum counts a set of user IDs. Web and API decisions and web batch share the decision service. Timer, callback and rule updates use the same quorum."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:400","note":"Web and API decisions and web batch check reviewer eligibility and current Actions write access. Quorum rechecks both on decision, timer, callback and rule updates."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:308","note":"Web and API decisions and web batch use live team membership at submission. Quorum rechecks membership on decision, timer, callback and rule updates."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:258","note":"Carryover can reuse approval from the new rerun actor, and deployment creation ignores errors looking up that actor."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"services/actions/environment_gate.go:532","note":"Initiator exclusion is unconditional in submission and counting. Server settings, environment models and web/API edit inputs expose no toggle."}
      ],
      "summary": "Reviewer decisions and quorum are built. Reviewer checks enforce distinct users and current eligibility, while carryover omits the rerun actor exclusion."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:198","note":"Runner payload construction leaves ordinary remote action refs without approval-time resolution or a runtime comparison."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:171","note":"Protected deployments can reach carryover or hold without requiring immutable action and reusable-workflow references."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:258","note":"Carryover compares the job commit and payload hash while omitting the resolved reusable-workflow source commit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:536","note":"Approval writes the decision without resolving and pinning action and reusable-workflow references."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/actions/environment_gate.go:140","note":"Web, API and batch decisions bind to a deployment with the job commit and expanded payload hash. Reruns and reusable re-expansion create new job records."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_gate.go:258","note":"A re-expanded reusable workflow can retain its payload hash across a source commit change and carry over approval."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/rerun.go:350","note":"Rerunning a reusable caller can expand its workflow again from a mutable ref instead of executing only stored content."}
      ],
      "summary": "Approval carryover is built and binds to the deployment commit and payload hash, with gaps in dependency identity and reusable-workflow re-expansion."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured webhook proxy path checks the target host name alone."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/environment_external_gate.go:52","note":"The client follows redirects, and the configured webhook proxy path checks target host names without checking resolved addresses."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/actions/environment_external_gate.go:52","note":"Initial notification and explicit retry share one client with a five-second total timeout by default, including redirects and proxy requests."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The shared webhook client checks only the target host name on its configured webhook proxy path and omits the security blocklist option."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/environment_external_gate.go:116","note":"Initial notification and retry share a sender that closes the final body unread. The standard client caps intermediate redirect drains at 2 KiB per response, including proxy requests."}
      ],
      "summary": "Server-side gate fetches and retries are built. The shared webhook transport leaves a destination-address gap on its configured proxy path."
    }
  ]
}
```