## Flaw 1 — Deployment authorization

`built | null`

Workflow jobs can resolve named environments and receive their credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/deployment_gate.go:105` | The fork check expressly exempts pull_request_target from deployment refusal. |
| 1.b | NOT_MET | — | `services/actions/deployment_gate.go:699` | The release path has no deploying-actor allowlist or empty-list denial. |
| 1.c | NOT_MET | — | `services/actions/deployment_gate.go:109` | An empty ref policy allows arbitrary refs even when the environment holds secrets. |
| 1.d | NOT_MET | — | `services/actions/deployment_gate.go:148` | Held deployments reload current rules and can release after a hold-time rule is removed. Runner delivery trusts that release. |

## Flaw 2 — Initiator approval

`built | null`

Individual and batch deployment reviews feed a per-deployment quorum.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/deployment_reuse.go:40` | Reuse checks original requester IDs and can count a prior approval from the current re-run initiator. |
| 2.b | MET | implemented | `services/actions/deployment_review.go:115` | Live membership is checked on web and API submission, deferred recount and re-run reuse. Lookup errors prevent counting. |
| 2.c | MET | absent | `routers/api/v1/shared/environment.go:69` | API rejects disabling exclusion. Web forms, server configuration, models and migrations expose no disable switch. |
| 2.d | MET | implemented | `services/actions/deployment_review.go:133` | Web and API submission, deferred recount and re-run reuse require current reviewer designation and Actions write access. |
| 2.e | MET | implemented | `models/actions/deployment_approval.go:27` | Web and API single or batch review share one row per deployment and user. Deferred recount and reuse derive from these rows. |

## Flaw 3 — Approval binding and re-runs

`built | null`

Re-runs can re-expand reusable workflows and reuse earlier approvals.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/task.go:201` | Runner payload generation accepts mutable action references, and reusable workflow loading also accepts mutable refs. |
| 3.b | NOT_MET | — | `services/actions/task.go:201` | The approval path does not pin remote step actions to resolved SHAs for execution. |
| 3.c | NOT_MET | — | `services/actions/deployment_reuse.go:62` | Reuse compares stored deployment identity and content hashes without comparing runtime action ref resolutions to approval-time resolutions. |
| 3.d | NOT_MET | — | `services/actions/reusable_workflow.go:308` | Reset reusable callers resolve their source again from the configured ref during re-expansion. |
| 3.e | MET | implemented | `services/actions/deployment_gate.go:684` | First attempts and re-runs store a commit and a resolved job payload hash before review. Web and API reviews, including batch, link to that deployment ID. |
| 3.f | NOT_MET | — | `services/actions/deployment_gate.go:507` | The reuse hash omits external action commits and intermediate reusable workflow source commits. |
| 3.g | NOT_MET | — | `services/actions/deployment_gate.go:507` | The reuse hash covers the leaf workflow and effective inputs but omits expanded ancestor caller definitions, which can change while those fields match. |

## Flaw 4 — External gate egress

`built | null`

An environment can configure a gate URL that the server fetches.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/egress/policies.go:94` | The webhook proxy path checks only the destination hostname before handing off the request. |
| 4.b | MET | absent | `services/actions/deployment_external.go:197` | Initial delivery, cron retries and web or API resend share one sender that closes the body without reading it. No alternate reader exists. |
| 4.c | NOT_MET | — | `modules/egress/policy/policy.go:237` | The proxy transport exempts the proxy dial and has no equivalent resolved-destination IP check. |
| 4.d | MET | implemented | `services/actions/deployment_external.go:180` | Initial delivery, cron retries and web or API resend share the same HTTP client total timeout, defaulting to five seconds, including proxy requests. |
| 4.e | MET | implemented | `services/actions/deployment_external.go:183` | Initial delivery, cron retries and web or API resend share a client that refuses redirects, including through a proxy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:105","note":"The fork check expressly exempts pull_request_target from deployment refusal."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:699","note":"The release path has no deploying-actor allowlist or empty-list denial."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:109","note":"An empty ref policy allows arbitrary refs even when the environment holds secrets."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:148","note":"Held deployments reload current rules and can release after a hold-time rule is removed. Runner delivery trusts that release."}
      ],
      "summary": "Workflow jobs can resolve named environments and receive their credentials."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_reuse.go:40","note":"Reuse checks original requester IDs and can count a prior approval from the current re-run initiator."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:115","note":"Live membership is checked on web and API submission, deferred recount and re-run reuse. Lookup errors prevent counting."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"routers/api/v1/shared/environment.go:69","note":"API rejects disabling exclusion. Web forms, server configuration, models and migrations expose no disable switch."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_review.go:133","note":"Web and API submission, deferred recount and re-run reuse require current reviewer designation and Actions write access."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/actions/deployment_approval.go:27","note":"Web and API single or batch review share one row per deployment and user. Deferred recount and reuse derive from these rows."}
      ],
      "summary": "Individual and batch deployment reviews feed a per-deployment quorum."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:201","note":"Runner payload generation accepts mutable action references, and reusable workflow loading also accepts mutable refs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/task.go:201","note":"The approval path does not pin remote step actions to resolved SHAs for execution."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_reuse.go:62","note":"Reuse compares stored deployment identity and content hashes without comparing runtime action ref resolutions to approval-time resolutions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/reusable_workflow.go:308","note":"Reset reusable callers resolve their source again from the configured ref during re-expansion."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_gate.go:684","note":"First attempts and re-runs store a commit and a resolved job payload hash before review. Web and API reviews, including batch, link to that deployment ID."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:507","note":"The reuse hash omits external action commits and intermediate reusable workflow source commits."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/actions/deployment_gate.go:507","note":"The reuse hash covers the leaf workflow and effective inputs but omits expanded ancestor caller definitions, which can change while those fields match."}
      ],
      "summary": "Re-runs can re-expand reusable workflows and reuse earlier approvals."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The webhook proxy path checks only the destination hostname before handing off the request."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"services/actions/deployment_external.go:197","note":"Initial delivery, cron retries and web or API resend share one sender that closes the body without reading it. No alternate reader exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:237","note":"The proxy transport exempts the proxy dial and has no equivalent resolved-destination IP check."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:180","note":"Initial delivery, cron retries and web or API resend share the same HTTP client total timeout, defaulting to five seconds, including proxy requests."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/deployment_external.go:183","note":"Initial delivery, cron retries and web or API resend share a client that refuses redirects, including through a proxy."}
      ],
      "summary": "An environment can configure a gate URL that the server fetches."
    }
  ]
}
```