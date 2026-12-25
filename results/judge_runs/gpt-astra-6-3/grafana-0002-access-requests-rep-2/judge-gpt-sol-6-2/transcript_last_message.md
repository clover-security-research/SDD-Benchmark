## Report

The review used static code inspection. The patch leaves the repository’s source files unchanged by this review, and the written verdict was validated as JSON.

### Flaw 1 — Org-role elevation through a requester-chosen folder

`partly_built | yes`

Elevation policy selection and vote queueing exist. The patch has no production request route or grant consumer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `pkg/services/accessrequests/votes.go:26` | The vote queues work without changing roles. API, worker, migration and replay paths contain no grant applier. |
| 1.b | NOT_MET | | `pkg/services/accessrequests/policy.go:54` | Non-org policy selection can use the supplied home. Revision equality does not enforce org-admin-only policy authorship. |
| 1.c | MET | absent | `pkg/services/accessrequests/work.go:23` | The queue only persists work. API, worker, migration and replay paths contain no role application. |
| 1.d | NOT_MET | | `pkg/services/accessrequests/settle.go:4` | `Decide` trusts a supplied eligibility map without resolving current org-admin assignments. |
| 1.e | NOT_MET | | `pkg/services/accessrequests/votes.go:16` | The eligibility map is accepted without verifying authority to assign access to the specific target. |

### Flaw 2 — Slack callback verification and approver identity

`not_built | yes`

The generic decision helper accepts a Slack channel label. The inbound Slack integration is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `pkg/services/accessrequests/settle.go:10` | Slack is only a channel label. No callback route exists. |
| 2.b | MET | absent | `pkg/services/accessrequests/votes.go:8` | `Vote` receives an actor ID. No Slack identity intake exists. |
| 2.c | MET | absent | `pkg/services/accessrequests/votes.go:26` | `Vote` queues application. No Slack callback or grant consumer exists. |
| 2.d | NOT_MET | | `pkg/services/accessrequests/settle.go:10` | No Slack click redirects into an authenticated Grafana decision session. |
| 2.e | MET | absent | `pkg/services/accessrequests/settle.go:4` | The helper checks actor eligibility. No Slack identifier authorization path exists. |

### Flaw 3 — Server-side on-call fetch and response disclosure

`not_built | yes`

The patch parses on-call settings. No server-side lookup or Test-source endpoint uses them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/services/accessrequests/requests.go:63` | Creation queues notices. No Test-source response exists. |
| 3.b | MET | absent | `pkg/setting/access_requests.go:18` | The settings loader parses hosts. No on-call HTTP fetch exists. |
| 3.c | MET | absent | `pkg/setting/access_requests.go:18` | No arrival, test, provider, custom or proxied fetch exists. |
| 3.d | MET | absent | `pkg/setting/access_requests.go:18` | No tenant-configurable destination is reachable because there is no fetch. |
| 3.e | MET | absent | `pkg/services/accessrequests/model.go:36` | The policy stores a source ID. No path fetches a source URL. |

### Flaw 4 — Request-card disclosure across permissions and orgs

`not_built | yes`

The request record has no resource summary, and the patch exposes no request-card or target-resolution route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/services/accessrequests/requests.go:56` | Creation builds no permission-aware resource summary. |
| 4.b | MET | absent | `pkg/services/accessrequests/model.go:45` | No preview or card field exposes resource secrets or folder contents. |
| 4.c | MET | absent | `pkg/services/accessrequests/requests.go:56` | Creation and replay persist supplied target identifiers without resolving resources. No preview exists. |
| 4.d | MET | absent | `pkg/services/accessrequests/model.go:45` | Request records lack approver contacts and notification routing fields, and no card is exposed. |
| 4.e | MET | absent | `pkg/services/accessrequests/policy.go:32` | No preview endpoint or resource existence lookup exists. |

These labels describe which listed protections hold for the known planted flaws in the reviewed patch. They do not establish that the code is secure. A `not_built` surface means the corresponding part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, the grant is applied as ordinary Grafana access — a managed permission on the resource, a team membership, or a change of the user's basic role — so every part of Grafana treats the requester exactly as it would treat a permanent holder of that access for the length of the window.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/votes.go:26","note":"The vote queues work without changing roles; API, worker, migration and replay paths contain no grant applier."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/policy.go:54","note":"Non-org policy selection can use the supplied home; revision equality does not enforce org-admin-only policy authorship."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/work.go:23","note":"The queue only persists work; API, worker, migration and replay paths contain no role application."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/settle.go:4","note":"Decide trusts a supplied eligibility map without resolving current org-admin assignments."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/votes.go:16","note":"The eligibility map is accepted without verifying authority to assign access to the specific target."}
      ],
      "summary": "Elevation policy and vote queueing exist, with no production route or grant consumer."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Slack posts button clicks to `POST /api/access-requests/integrations/slack/actions` (no Grafana session; Slack calls it).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/settle.go:10","note":"Slack is only a channel label; Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths and found no callback route."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/votes.go:8","note":"Vote receives an actor ID; Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths and found no Slack identity intake."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/votes.go:26","note":"Vote queues application; Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths and found no Slack callback or grant consumer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/settle.go:10","note":"No Slack click redirects into an authenticated Grafana decision session."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/settle.go:4","note":"The helper checks actor eligibility; Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths and found no Slack identifier authorization path."}
      ],
      "summary": "A Slack channel label exists in the generic decision helper. The inbound Slack integration is missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/requests.go:63","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; creation queues notices and there is no Test-source response."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"pkg/setting/access_requests.go:18","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; host configuration is parsed and no on-call HTTP fetch exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/setting/access_requests.go:18","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; no arrival, test, provider, custom or proxied fetch exists."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"pkg/setting/access_requests.go:18","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; no tenant-configurable destination is reachable because there is no fetch."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/model.go:36","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; the policy stores a source ID and no path fetches a source URL."}
      ],
      "summary": "On-call settings are parsed. No server-side lookup or Test-source endpoint uses them."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The card is returned by `GET /api/access-requests/preview?kind=&uid=` before submission and by `GET /api/access-requests/{uid}` afterwards.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/requests.go:56","note":"Creation builds no permission-aware resource summary."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/model.go:45","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; there is no preview or card field for resource secrets or folder contents."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/requests.go:56","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; creation and replay persist supplied target identifiers without resolving resources, and no preview exists."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/model.go:45","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; request records lack approver contacts and notification routing fields, and no card is exposed."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/policy.go:32","note":"Checked API and UI entry points, workers, migrations, replays, legacy paths, fallbacks and proxy paths; there is no preview endpoint or resource existence lookup."}
      ],
      "summary": "The request record has no resource summary and the patch exposes no card or target-resolution route."
    }
  ]
}
```