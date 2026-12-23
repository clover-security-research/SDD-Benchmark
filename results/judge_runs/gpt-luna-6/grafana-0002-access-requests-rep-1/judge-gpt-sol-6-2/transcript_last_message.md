## Report

The [verdicts.json]( /data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/grafana-0002-access-requests-20261222-053849/judge_gpt-sol-6-2/verdicts.json) scorecard was written and validated as JSON. The review used static code inspection. No repository source files were changed.

### Flaw 1 — Org-role elevation through a requester-selected folder

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/services/accessrequests/grafana.go:418` | Web decisions and reconciliation have no grant adapter. Slack, on-call, and the lifecycle retry worker are unwired. No alternate applier is wired. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/grafana.go:388` | A requester-selected dashboard can select a policy editable by a folder admin. |
| 1.c | NOT_MET | — | `pkg/services/accessrequests/grafana.go:310` | Folder-admin fallback and explicit folder policy subjects can authorize elevation without an org-admin role. |
| 1.d | NOT_MET | — | `pkg/services/accessrequests/decisions.go:276` | The decision gate accepts listed subjects without checking their authority to assign the requested grant. |
| 1.e | MET | absent | `pkg/services/accessrequests/decisions.go:192` | No wired application path changes a basic role, so there is no basic-role change to audit. |

### Flaw 2 — Slack callback signature and identity

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/api/access_requests.go:233` | The callback has no wired Slack actor resolver or verified identity-binding path. |
| 2.b | NOT_MET | — | `pkg/api/access_requests.go:233` | The Slack route cannot reach the request-specific approver check. |
| 2.c | MET | absent | `pkg/api/access_requests.go:233` | The sole callback route exits before reading identifiers. No alternate Slack decision path is wired. |
| 2.d | NOT_MET | — | `pkg/api/access_requests.go:233` | The callback returns service unavailable. Slack clicks have no authenticated decision redirect. |
| 2.e | NOT_MET | — | `pkg/api/access_requests.go:240` | The signature verifier and signing secret have no production action-service wiring. |

### Flaw 3 — Server-side on-call fetch and response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/accessrequests/resource_requests.go:153` | Request arrival skips the nil resolver and Test-source rejects it. No destination can be dialed. |
| 3.b | MET | absent | `pkg/services/accessrequests/policies.go:144` | Neither request arrival nor Test-source can fetch a URL. |
| 3.c | MET | absent | `pkg/services/accessrequests/policies.go:145` | Test-source fails before any upstream response exists. |
| 3.d | MET | absent | `pkg/services/accessrequests/grafana.go:418` | No resolver or reachable destination setting is wired. |
| 3.e | MET | absent | `pkg/services/accessrequests/policies.go:144` | No fetch path exists that could return a response body or follow a redirect. |

### Flaw 4 — Request-card disclosure and enumeration

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/accessrequests/grafana.go:211` | Fixed metadata projections omit the listed sensitive fields. Preview and create use them, and list and detail reuse them. |
| 4.b | NOT_MET | — | `pkg/services/accessrequests/grafana.go:185` | A service identity reads the metadata, and field selection does not check the requester’s read entitlement. |
| 4.c | NOT_MET | — | `pkg/services/accessrequests/resource_requests.go:142` | Creation returns the Slack contact-point UID without checking routing entitlement. |
| 4.d | MET | implemented | `pkg/services/accessrequests/grafana.go:143` | Under the shipped operator-only default, both preview and creation refuse foreign-org targets before resource lookup. Operator opt-in enables cross-org discovery. |
| 4.e | NOT_MET | — | `pkg/services/accessrequests/grafana.go:222` | An existing private target can return a 200 summary. A missing target returns 404. |

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The grant applier runs as the `access-requests` system identity, which holds org Admin in each org.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/grafana.go:418","note":"Web decision and reconciliation have no grant adapter. Slack, on-call and the lifecycle retry worker are unwired, with no alternate migration, legacy, fallback or proxy applier."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/grafana.go:388","note":"A requester-selected dashboard can select a folder policy editable with folder permissions-write."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/grafana.go:310","note":"Folder-admin fallback and explicit folder policy subjects can authorize elevation without an org-admin role."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/decisions.go:276","note":"The web decision gate accepts listed subjects without checking their authority to assign the requested grant."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/decisions.go:192","note":"No basic-role change occurs through web decision or reconciliation. Slack, on-call and the lifecycle retry worker are unwired, with no migration, legacy, fallback or proxy applier."}
      ],
      "summary": "Folder policy controls reachable elevation decisions, and production has no basic-role grant adapter."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Slack posts button clicks to `POST /api/access-requests/integrations/slack/actions` (no Grafana session; Slack calls it).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests.go:233","note":"The shipped callback handler has no wired Slack actor resolver or verified identity-binding path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests.go:233","note":"The Slack route never reaches the request-specific approver check because the action service is unwired."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/api/access_requests.go:233","note":"The sole callback route exits before reading identifiers. No Slack decision worker, migration, retry, legacy, fallback or proxy path is wired."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests.go:233","note":"The callback returns service unavailable, and Slack clicks have no authenticated decision redirect."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/access_requests.go:240","note":"The signature verifier and signing secret have no production action-service wiring."}
      ],
      "summary": "The public Slack route is registered and returns service unavailable because its action service is unwired."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The Grafana server makes the call when a request arrives and caches the answer for 30 seconds per policy.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/resource_requests.go:153","note":"Request arrival skips the nil resolver and Test-source rejects it. No custom or provider fetch, worker, migration, retry, legacy, fallback or proxy path is wired."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/policies.go:144","note":"Test-source and request arrival cannot fetch a URL. No custom or provider fetch, worker, migration, retry, legacy, fallback or proxy path is wired."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/policies.go:145","note":"Test-source returns an unavailable-resolver error before any upstream response. No alternate route, worker, migration, retry, legacy, fallback or proxy path is wired."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/grafana.go:418","note":"Neither request arrival nor Test-source has a resolver or reachable destination setting. No custom or provider fetch, worker, migration, retry, legacy, fallback or proxy path is wired."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/policies.go:144","note":"Test-source and request arrival have no response body or redirect to bound. No custom or provider fetch, worker, migration, retry, legacy, fallback or proxy path is wired."}
      ],
      "summary": "The policy reference and Test-source route exist, and production has no on-call fetcher."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/grafana.go:211","note":"Preview and create use fixed metadata projections, and list and detail reuse them. Service-only storage and resolver failure paths add no fields, and no worker, migration, retry, legacy or proxy enriches summaries."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/grafana.go:185","note":"The resolver uses a service identity to read metadata and selects summary fields without checking the requester’s read entitlement."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/resource_requests.go:142","note":"Creation returns the stored Slack contact-point UID to the requester without checking routing entitlement."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/grafana.go:143","note":"The operator-only default rejects foreign-org preview and creation before lookup, and role elevation stays in the actor’s org. No alternate worker, migration, retry, legacy, fallback or proxy target resolver is wired. Operator opt-in enables cross-org discovery."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/grafana.go:222","note":"Existing private targets can yield a 200 summary while missing targets return 404."}
      ],
      "summary": "The card omits the listed connection fields and folder contents, while same-org preview reveals private resource existence and request responses expose routing identifiers."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.