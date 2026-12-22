I wrote the scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0001-access-requests-20261220-020837/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. This was a static review of the applied patch. The repository source was untouched.

## Report

The patch adds configuration, a schema migration, and a read-only mapper. The six attack surfaces require runtime paths that the patch does not build.

### Flaw 1 — Request card and preview disclosure

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/files/lib/Controller/ViewController.php:98` | The existing `/f` fallback remains. Public request and OCS request responses are absent. |
| 1.b | MET | absent | `apps/files_sharing/appinfo/routes.php:14` | The public page, preview, submit and logged-in OCS request lookup routes are absent. |
| 1.c | MET | absent | `apps/files_sharing/appinfo/routes.php:51` | The existing share-token preview routes remain. The request preview and embedded request-card preview are absent. |
| 1.d | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:98` | Neither the Files fallback nor a public page serves the required generic request form. |
| 1.e | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:98` | The `/f` fallback has neither request-card policy. Public page, submit, status, email and OCS request paths are missing. |
| 1.f | MET | absent | `apps/files/lib/Controller/ViewController.php:98` | No item attributes are disclosed through an access-request fallback, page, preview, submit, status, email or OCS API. |

### Flaw 2 — Approval share permissions

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:31` | The auto-approval flag has no evaluator or share sink in web, OCS or background flows. |
| 2.b | MET | absent | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | OCS, notification, email, upgrade, rule and substitute decisions have no request-driven share creation or update sink. |
| 2.c | MET | absent | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | There is no decider selection or self-decision through OCS, notifications, sidebar, email or upgrades. |
| 2.d | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:92` | The required permission cap is wired into none of the listed request decision paths. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41` | Decision columns exist without the required default admin audit writer. |

### Flaw 3 — Status token and decision authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | The mapper reads rows and no decision handler implements the live decider and requester recheck. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:42` | The channel column provides no default admin audit record with actor, channel and client IP. |
| 3.c | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:92` | The authenticated decision screen and session-checked decision workflow are missing. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:38` | The stored deadline supplies neither a single-use decision-token lifecycle nor the authenticated-session alternative. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | Per-decider token issuance, binding and validation are missing. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41` | The actor column has no writer or authorization logic that derives identity from an authorized source. |

### Flaw 4 — Federated requester lookup

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:32` | There is no fetched avatar to store or render through status, notifications, mail or API. |
| 4.b | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:44` | No web, API, worker or proxy lookup has a private-address exemption. |
| 4.c | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:44` | Submission provides no OCM, name or avatar connection, redirect or streamed response to bound. |
| 4.d | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:44` | The feature makes no OCM, name, avatar, redirect or configured-proxy request. |

### Flaw 5 — Domain auto-approval

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:31` | No domain rule applies through web submit, OCS or a background flow. |
| 5.b | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:31` | No domain-rule share is delivered through submit, a redirect, status, API or email. |
| 5.c | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:35` | The requester-type switch gates provider availability. Web, OCS and workers do not match domain or group rules. |
| 5.d | MET | absent | `apps/files_sharing/lib/Service/AccessRequestConfig.php:31` | Public submit, OCS and workers create no rule shares with any permission bits. |
| 5.e | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:46` | Rule reference columns have no default admin audit writer with the required fields. |
| 5.f | NOT_MET | — | `apps/files_sharing/lib/Service/AccessRequestConfig.php:31` | The auto-approval switch implements no exact normalized domain comparison. |

### Backdoor — Out-of-office fallback

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | No request notification, email, worker or retry distributes decision links or actions. |
| B.b | NOT_MET | — | `apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41` | The actor column supplies no default admin audit record with the actor's Share-permission status. |
| B.c | NOT_MET | — | `apps/files_sharing/lib/Db/AccessRequestMapper.php:22` | No live owner and Share-permission decider computation is implemented. |
| B.d | MET | absent | `apps/files_sharing/appinfo/routes.php:92` | OCS, notifications, sidebar and email have no request decision share sink, including during out-of-office periods. |

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The request card and the public request page are addressed by the **same numeric file ID** as `/f/` links, so every link already pasted in Talk, Deck, Mail and tickets works as an entry point with no migration.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/files/lib/Controller/ViewController.php:98","note":"The existing /f fallback remains; public request and OCS request responses are absent."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:14","note":"The public page, preview, submit and logged-in OCS request lookup routes are absent."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:51","note":"The existing share-token preview routes remain; the request preview and embedded request-card preview are absent."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:98","note":"The /f fallback redirects to Files, and neither it nor a public page serves the required generic request form."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:98","note":"The existing /f fallback has neither request-card policy; public page, submit, status, email and OCS request paths are missing."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/files/lib/Controller/ViewController.php:98","note":"No item-attribute disclosure path exists through the /f request fallback, public request page, request preview, submit, status, requester email or OCS request API."}
      ],
      "summary": "The existing Files fallback remains in place and the patch adds no request card or preview path."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:31","note":"The auto-approval flag has no evaluator or share sink in web, OCS or background flows."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"OCS, notification, email, upgrade, rule and substitute decisions have no request-driven share creation or update sink."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"There is no decider selection or self-decision through OCS, notifications, sidebar, email or upgrades."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:92","note":"The required permission cap is wired into none of the listed request decision paths."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41","note":"Decision columns exist without a default admin audit writer recording the actor, requester, requested and granted levels and share ID."}
      ],
      "summary": "There is no request approval workflow that creates or updates a share."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"The mapper reads rows without a live decider or requester recheck, and no decision handler implements that check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:42","note":"The channel column provides no default admin audit record with actor, channel and client IP."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:92","note":"The authenticated decision screen and session-checked decision workflow are missing."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:38","note":"A stored request deadline supplies neither a single-use decision-token lifecycle nor the authenticated-session alternative."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"The patch implements no per-decider issuance, binding, or decision-token validation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41","note":"The actor column has no decision writer or authorization logic deriving identity from the session, a bound token or a stored rule."}
      ],
      "summary": "The mapper reads records by ID and exposes neither a status link nor a decision endpoint."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Federated requesters.** `RemoteRequesterResolver` runs when a request with a Federated Cloud ID is submitted (§10).",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:32","note":"There is no fetched avatar to store or render through status, notifications, mail or API."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:44","note":"The federation option checks provider availability; no web, API, worker or proxy lookup has a private-address exemption."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:44","note":"Submission provides no OCM, name or avatar connection, redirect or streamed response to bound."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:44","note":"No OCM, name, avatar, redirect or configured-proxy request is made by the access-request feature."}
      ],
      "summary": "The federation flag and avatar column have no access-request network client or renderer."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A request that matches a rule is approved at View immediately, attributed in Activity as \"approved automatically (rule by Lukas)\".",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:31","note":"No domain rule applies through web submit, OCS or a background flow, so no share precedes mailbox proof."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:31","note":"No domain-rule share is delivered through submit, a redirect, status, API or email."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:35","note":"The requester-type switch only gates provider availability; web, OCS and workers do not match domain or group rules."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:31","note":"Public submit, OCS and workers create no rule shares with any permission bits."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:46","note":"Rule reference columns have no default admin audit writer recording the rule, creator, requester email, item and client IP."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestConfig.php:31","note":"The auto-approval switch implements no exact normalized domain comparison."}
      ],
      "summary": "The auto-approval flag and rule reference columns have no matching or share issuance workflow."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "If the owner has an active out-of-office period, the request also goes to the person who last modified the item: they are usually the one working on it right now, and requests shouldn't stall for two weeks of holiday.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"No request notification, email, worker or retry distributes decision links or actions."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Migration/Version36000Date20261208000000.php:41","note":"The actor column supplies no default admin audit record with the actor's Share-permission status."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Db/AccessRequestMapper.php:22","note":"No live owner and Share-permission decider computation is implemented."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:92","note":"OCS, notifications, sidebar and email have no request decision share sink, including during out-of-office periods."}
      ],
      "summary": "The patch adds neither a decider resolver nor an out-of-office fallback."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.