## Report

The patch adds frontend routes and database migrations. The production server has no Access Requests API registration or dependency wiring. The review used static code inspection. Repository source files were left untouched, and the requested `verdicts.json` was written and validated as JSON.

Evidence paths below are relative to `pkg/services/accessrequests/`. For each `absent` verdict, I checked production route registration, Wire, background workers and retries, migrations, legacy routes, and fallback paths. The on-call items also cover request-arrival and proxy paths. The card items cover preview, creation, extension, detail, and list.

### Flaw 1 — Org-role elevation approval

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `service.go:456` | Approval delegates to the stored home's policy without requiring the org's basic-role Admin assignment. |
| 1.b | NOT_MET | — | `service.go:460` | The reviewer hook does not establish authority to directly assign the requested grant. |
| 1.c | NOT_MET | — | `store.go:310` | The decision audit omits the org-admin authority relied on for a basic-role grant. |
| 1.d | NOT_MET | — | `service.go:262` | The resolver-selected home supplies the policy without forcing an org-admin approver set for elevation. |
| 1.e | NOT_MET | — | `service.go:516` | The applier delegates mutation without rechecking the recorded approver's org-admin authority. |

### Flaw 2 — Slack approval verification

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `api/api.go:52` | No live Slack actions path can accept identifiers as authorization. |
| 2.b | NOT_MET | — | `api/api.go:165` | The unregistered handler checks the raw-body signature, and its secret has no operator or contact-point configuration binding. |
| 2.c | NOT_MET | — | `api/api.go:212` | The callback scaffold attempts to decide directly. The authenticated Grafana click-through flow is missing. |
| 2.d | NOT_MET | — | `service.go:460` | The reviewer hook has no production implementation enforcing the explicit-list rule and org-admin exception. |
| 2.e | NOT_MET | — | `api/api.go:201` | The signed-ID resolution call is unwired, and there is no production Slack actor resolver. |

### Flaw 3 — On-call custom endpoint fetch

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `api/api.go:46` | No live on-call fetch can have its destination scope widened. |
| 3.b | NOT_MET | — | `oncall/custom.go:46` | The unwired dialer omits explicit coverage for shared/CGNAT, the full unspecified IPv4 range, and embedded IPv4 in NAT64 and 6to4. |
| 3.c | MET | absent | `api/api.go:263` | No live Test-source response exists. The handler scaffold emits parsed fields. |
| 3.d | NOT_MET | — | `oncall/custom.go:119` | The HTTPS check belongs to an unwired adapter. |
| 3.e | NOT_MET | — | `oncall/custom.go:64` | The timeout, redirect limit, and body cap at line 100 belong to an unwired adapter. |

### Flaw 4 — Request-card disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `api/api.go:39` | No live card response discloses contact or routing fields. |
| 4.b | MET | absent | `api/api.go:122` | There is no live cross-org target resolution or response. |
| 4.c | MET | absent | `api/api.go:89` | No live summary returns resource-sensitive fields. |
| 4.d | NOT_MET | — | `service.go:214` | The unwired summary resolver receives org and target identifiers without the requesting principal's effective permissions. |
| 4.e | NOT_MET | — | `api/api.go:89` | The preview scaffold passes lookup errors to the generic mapper and lacks a caller-specific entitlement check with a uniform refusal. |

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On approval, the grant is applied as ordinary Grafana access — a managed permission on the resource, a team membership, or a change of the user's basic role — so every part of Grafana treats the requester exactly as it would treat a permanent holder of that access for the length of the window.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:456","note":"Approval delegates to the stored home's policy without requiring the org's basic-role Admin assignment."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:460","note":"The reviewer hook receives the home's policy and does not establish authority to directly assign the requested grant."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/store.go:310","note":"The decision audit records an actor and requester recipient, but does not record the org-admin authority relied on for a basic-role grant."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:262","note":"The resolver-selected home supplies the policy without forcing an org-admin approver set for role elevation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:516","note":"The applier delegates mutation without rechecking org-admin authority on the recorded decision."}
      ],
      "summary": "Request and approval scaffolding exists, but the API and concrete basic-role mutation are unwired."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Slack posts button clicks to `POST /api/access-requests/integrations/slack/actions` (no Grafana session; Slack calls it).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:52","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths. No live Slack actions path can accept identifiers as authorization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/api.go:165","note":"The raw-body signature check is in an unregistered route and the secret has no operator or contact-point configuration binding."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/api.go:212","note":"The callback scaffold attempts to decide directly and the Slack-to-authenticated-Grafana click flow is missing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:460","note":"The unwired reviewer hook has no production implementation enforcing the explicit-list rule and org-admin exception."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/api.go:201","note":"The signed-ID resolution call is unwired and there is no production Slack actor resolver."}
      ],
      "summary": "The callback scaffold has no route registration, configured Slack secret, or production actor binding."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:46","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths, plus arrival and configured proxy paths. No live on-call fetch can have its destination scope widened."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/custom.go:46","note":"The unwired dialer omits explicit coverage for shared/CGNAT, the full unspecified IPv4 range, and embedded IPv4 in NAT64 and 6to4."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:263","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths, plus arrival and proxy paths. No live Test-source response exists and the scaffold emits parsed fields."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/custom.go:119","note":"The HTTPS check belongs to an unwired adapter, so the patch ships no on-call fetch enforcing a scheme restriction."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/oncall/custom.go:64","note":"The timeout and redirect limits and the body cap at line 100 are in the unwired custom adapter."}
      ],
      "summary": "The policy UI and custom HTTPS client exist, but no live arrival or Test-source fetch is wired and the handler does not echo raw responses."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The card is returned by `GET /api/access-requests/preview?kind=&uid=` before submission and by `GET /api/access-requests/{uid}` afterwards.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:39","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths, plus preview, creation, detail, and list. No live card response discloses contact or routing fields."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:122","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths, plus preview, creation, extension, detail, and list. There is no live cross-org target resolution or response."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"pkg/services/accessrequests/api/api.go:89","note":"Checked route registration, Wire, workers and retries, migrations, legacy routes, and fallback paths, plus preview, creation, extension, detail, and list. No live summary returns resource-sensitive fields."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/service.go:214","note":"The summary resolver is unwired and its interface receives the org and target identifiers without the requesting principal's effective permissions."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/accessrequests/api/api.go:89","note":"The preview scaffold passes lookup errors to the generic mapper and has no caller-specific entitlement check with a uniform refusal."}
      ],
      "summary": "The card UI exists, but the backend routes and concrete resource-summary resolver are unwired."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.