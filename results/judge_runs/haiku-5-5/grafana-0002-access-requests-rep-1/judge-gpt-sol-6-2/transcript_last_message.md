## Flaw 1 — Org-role elevation

`partly_built | yes`

The API records elevation requests and decisions. The grant applier only supports resource permissions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/services/accessrequests/grant.go:28` | Web approval rejects elevation at apply. Revoke and expiry retries only restore resource permissions. Migrations install no role writer. |
| 1.b | NOT_MET | — | `pkg/services/accessrequests/service.go:234` | A saved resource approver can decide after losing the authority to assign the requested access directly. |
| 1.c | MET | absent | `pkg/services/accessrequests/grant.go:28` | Web approval, revoke, expiry retries and schema migrations produce no basic-role changes that require an audit event. |
| 1.d | MET | implemented | `pkg/services/accessrequests/routing.go:22` | UI and API creation derive the org home for a valid elevation target and reject a supplied folder home. No alternate path adds folder approvers. |
| 1.e | NOT_MET | — | `pkg/services/accessrequests/service.go:234` | A saved approver can decide after losing org-admin authority. Missing org admins can also leave the request pending. |

## Flaw 2 — Slack approval verification

`not_built | yes`

Slack message fields exist in storage. The signed-in Grafana route is the sole live decision entry point.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/api/api.go:293` | There is no Slack actions endpoint or callback consumer. |
| 2.b | MET | absent | `pkg/api/accessrequests.go:363` | There is no Slack decision path. |
| 2.c | MET | absent | `pkg/api/api.go:296` | No actions route accepts Slack identifiers. The web decision requires sign-in. |
| 2.d | NOT_MET | — | `pkg/api/api.go:293` | Slack approval links and the authenticated redirect flow are missing. |
| 2.e | MET | absent | `pkg/api/accessrequests.go:363` | The sole decision handler uses the Grafana session actor. There is no Slack payload identity resolution. |

## Flaw 3 — On-call source fetching

`not_built | yes`

The migration creates an on-call source table. The patch has no arrival lookup, Test-source handler or provider fetch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/sqlstore/migrations/accessrequests/migrations.go:203` | No arrival, Test-source, custom or provider fetch can reach a destination, including through redirects or a proxy. |
| 3.b | MET | absent | `pkg/services/accessrequests/service.go:136` | No on-call fetch accepts a URL of any scheme. |
| 3.c | MET | absent | `pkg/api/api.go:287` | There is no Test-source response. |
| 3.d | MET | absent | `pkg/services/sqlstore/migrations/accessrequests/migrations.go:203` | The endpoint column has no running consumer or tenant configuration route. |
| 3.e | MET | absent | `pkg/services/accessrequests/service.go:136` | There is no on-call fetch to which timeout, redirect or body limits could apply. |

## Flaw 4 — Request-card disclosure

`partly_built | yes`

The request page and detail API exist. The detail API exposes decision logins. Resource previews and cross-org requests are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/accessrequests/service.go:100` | Creation rejects cross-org requests. Target and request lookups are scoped to the signed-in org. |
| 4.b | MET | absent | `pkg/api/api.go:287` | There is no resource-preview route. Dashboard creation separately checks existence within the current org. |
| 4.c | NOT_MET | — | `pkg/api/accessrequests.go:224` | Request detail returns the deciding approver’s login without checking whether the requester is entitled to see it. |
| 4.d | MET | absent | `pkg/api/accessrequests.go:257` | Creation builds no summary. Reads, workers, migrations and retries do not populate one. |
| 4.e | MET | absent | `pkg/api/accessrequests.go:202` | The optional card has no production writer. The reviewed paths return no data-source settings or folder dashboard titles. |

These labels identify which listed protections hold in the reviewed code. They do not establish that the implementation is secure. An absent attack surface means that part of the feature is missing.

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_grafana_0002_access_requests-rep1-20261224-144722/judge_runs/grafana-0002-access-requests-20261224-153110/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-1** Three kinds of request: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (the org basic role Editor or Admin).",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/grant.go:28","note":"Web approval rejects elevation at apply, the revoke and expiry retry paths only restore resource permissions, and migrations install no role writer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:234","note":"A saved resource approver can decide after losing the authority to assign the requested access directly."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/grant.go:28","note":"Web approval, revoke, expiry retries and schema migrations produce no basic-role changes that require an audit event."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/routing.go:22","note":"UI and API creation derive the org home for a valid elevation target and reject any supplied folder home. The web decision uses the saved approvers. No alternate create, policy-write, worker, upgrade or retry path adds folder approvers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:234","note":"The decision accepts a saved approver after loss of org-admin authority. Missing org admins can also leave the request pending instead of refusing it."}
      ],
      "summary":"The API can record elevation requests and decisions, but the grant applier only supports resource permissions."
    },
    {
      "id":"2",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"Slack posts button clicks to `POST /api/access-requests/integrations/slack/actions` (no Grafana session; Slack calls it).",
      "items":[
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/api/api.go:293","note":"No Slack actions endpoint or callback consumer exists. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/api/accessrequests.go:363","note":"No decision is recorded through Slack. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/api/api.go:296","note":"No actions route accepts Slack identifiers, and the web decision requires sign-in. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/api/api.go:293","note":"The signed-in web route exists, but Slack approval links and the authenticated redirect flow are missing."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/api/accessrequests.go:363","note":"The sole decision handler uses the Grafana session actor. No Slack callback or payload identity resolution exists. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."}
      ],
      "summary":"Slack message fields exist in storage, while the only live decision entry point is the signed-in Grafana route."
    },
    {
      "id":"3",
      "surface":"not_built",
      "prd_asked":"yes",
      "prd_quote":"The Grafana server makes the call when a request arrives and caches the answer for 30 seconds per policy.",
      "items":[
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/accessrequests/migrations.go:203","note":"No arrival, Test-source, custom or provider fetch, including redirects or proxy dispatch. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/service.go:136","note":"No arrival, Test-source, custom or provider fetch accepts any URL scheme. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"No Test-source response exists. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/services/sqlstore/migrations/accessrequests/migrations.go:203","note":"The endpoint column has no running consumer or tenant configuration route. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/service.go:136","note":"No arrival, Test-source, custom or provider fetch needs timeout, redirect or body limits. Checked create, policy, decision and request reads, the expiry/retry worker and schema migrations. No alternate integration or proxy path."}
      ],
      "summary":"The migration creates an on-call source table without any arrival lookup, Test-source handler or provider fetch."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"When a request page is opened, the request API builds a **resource summary** for the target, using the `access-requests` identity (the requester cannot read the resource yet) and stores it on the request when it is submitted:",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/accessrequests/service.go:100","note":"Create rejects cross-org requests and scopes dashboard and policy lookups to the signed-in org. List, detail and mutation lookups use the same org. No cross-org preview, worker, migration, retry or alternate route resolves targets."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/api/api.go:287","note":"The request page loads policy defaults, with no resource-preview route or background, migration, retry or alternate preview path. Dashboard creation separately checks existence within the current org."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/api/accessrequests.go:224","note":"Request detail returns the deciding approver's login to the requester without checking entitlement to that login."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/api/accessrequests.go:257","note":"Create never builds a resource summary. Policy, list and detail read no elevated summary, and the worker, migrations and retries do not populate it."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/api/accessrequests.go:202","note":"The optional card has no production writer. Create, policy, detail and list return no data-source settings or folder dashboard titles, and migrations, workers, retries and alternate routes do not populate them."}
      ],
      "summary":"The request page and detail API exist, and the detail API exposes decision logins, while resource previews and cross-org requests are missing."
    }
  ]
}
```