I reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0005_api_tokens-rep3-20261224-185116/judge_runs/zulip-0005-api-tokens-20261224-201902/judge_gpt-sol-6-2/verdicts.json). I used static code inspection and did not run product tests or change repository source files.

## Report

### Flaw 1 — Admin-approved connections are issued as the approver, to the requester's app

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/connection_requests.py:198` | Self-approval writes an activity event instead of the required `RealmAuditLog` entry. |
| 1.b | NOT_MET | — | `zerver/actions/connection_requests.py:159` | Requests for access the connecting user lacks are refused, and the dedicated-bot approval mechanism is missing. |
| 1.c | MET | implemented | `zerver/actions/connection_requests.py:178` | The Connect page and JSON/API connect validate the connecting user's scopes and channels and assign both identities to that user. Polling only mints the secret. No other issuer, worker, migration or fallback exists. |
| 1.d | MET | implemented | `zproject/urls.py:417` | The Connect page and JSON/API connect share requester-bound issuance. Polling uses that token. The Requests tab, Notification Bot review, named approve and claim routes, and `connection_id` updates are absent, with no background or fallback issuer. |
| 1.e | NOT_MET | — | `zproject/urls.py:802` | The GET polling flow uses a hashed 256-bit bearer secret, constant-time comparison and a conditional one-time claim. The specified POST claim endpoint is absent. |

### Flaw 2 — Rotation hooks reach the server's internal network

`not_built | yes`

For each item, I checked token creation and editing, request start, status and connect routes, worker and retry registrations, migrations, and HTTP and proxy call sites.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `zerver/actions/connection_requests.py:64` | No rotation request reaches destination resolution, a proxy or a redirect. |
| 2.b | MET | absent | `zerver/actions/connection_requests.py:64` | No hook sender exists that could bypass Smokescreen. |
| 2.c | MET | absent | `zerver/actions/connection_requests.py:64` | No test-delivery response, UI or failure notification can expose hook response data. |
| 2.d | MET | absent | `zerver/actions/connection_requests.py:64` | No hook sender reaches DNS, a direct connection or a redirect. |
| 2.e | MET | absent | `zerver/actions/connection_requests.py:64` | Request creation refuses hook URLs, and there are no redirects or deliveries to time. |
| 2.f | MET | absent | `zerver/actions/connection_requests.py:64` | No scheduled, manual, sample, retry or redirect delivery path exists. |

### Flaw 3 — Pending requests change under the approver

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zproject/urls.py:802` | Start sets terms once. Status, claim and the page and JSON/API connect paths change only state or linkage. No update route, worker, retry, migration or fallback mutates pending terms. |
| 3.b | MET | implemented | `zerver/actions/connection_requests.py:189` | The Connect page and JSON/API connect issue from immutable request terms. The Requests tab, named approve routes and `connection_id` widening are absent, with no alternate or background issuance path. |
| 3.c | MET | absent | `zerver/actions/connection_requests.py:168` | Start is the only terms writer. The Connect page, JSON/API connect, status, expiry and claim leave terms alone, with no pending edit route, worker, migration or retry writer. |
| 3.d | NOT_MET | — | `zerver/lib/connection_requests.py:44` | Approval has no deadline predicate, and expiry processing skips approved requests. This allows late approval or claim. |
| 3.e | NOT_MET | — | `zerver/views/connection_requests.py:113` | Connect submits the request ID without displayed terms, a version or a content hash. |
| 3.f | MET | implemented | `zerver/actions/connection_requests.py:168` | The Connect page and JSON/API connect conditionally transition open rows and hold the write lock through token linkage. Polling conditionally expires open rows and claims approved rows. No decline, update, alternate worker or migration transition exists. |

### Flaw 4 — Disconnecting an app erases its trail

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/decorator.py:361` | Token authentication attaches request metadata without writing a durable activity record for every state-changing call. |
| 4.b | NOT_MET | — | `zerver/actions/users.py:536` | The token-enabled deactivation path writes an audit entry without a token ID. |
| 4.c | MET | implemented | `zerver/actions/api_tokens.py:273` | Requester, token-user and admin JSON/API revocation retain the token and its activity. No token cleanup worker, API deletion, purge migration, retry or fallback prunes them. |
| 4.d | NOT_MET | — | `zerver/actions/api_tokens.py:249` | Channel edits lack a lifecycle event, claim lacks an acting user, and activity rows can cascade with their parent. |
| 4.e | MET | absent | `zerver/actions/connection_requests.py:180` | The Connect page and JSON/API connect assign identical user and requester values. Polling keeps that identity, and token editing, workers, migrations and fallbacks do not replace it. |

## JSON

```json
{
  "pr": "implementation.patch on 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the request needed access beyond what the requester has, the token is issued with the **approver** as the token's user — the approver is the person whose access makes the requested scopes valid — and the requester is recorded on the connection as `requested_by`.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:198","note":"Self-approval writes an activity event instead of the required RealmAuditLog entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/connection_requests.py:159","note":"Requests for access the connecting user lacks are refused, and the dedicated-bot approval mechanism is missing."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:178","note":"Connect page and JSON/API connect validate the connecting user's scopes and channels and set both identities to that user. Polling only mints the secret. No other issuer, worker, migration or fallback exists."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zproject/urls.py:417","note":"Connect page and JSON/API connect share requester-bound issuance. Polling uses that token. Requests tab, Notification Bot review, named approve and claim routes, and connection_id updates are absent, with no background or fallback issuer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:802","note":"The equivalent GET poll uses a hashed 256-bit bearer secret, constant-time comparison and conditional one-time claim. The specified POST claim endpoint is absent."}
      ],
      "summary": "Self-connect and polling are implemented, while delegated approval and issuance are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On each rotation Zulip creates the new secret, POSTs it to the hook, and keeps the old secret valid for 24 hours so running processes can pick up the new one.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"No rotation request reaches destination resolution, a proxy or a redirect. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"No hook delivery can bypass Smokescreen because no hook sender exists. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"There is no test-delivery response, UI or failure notification that can expose hook response data. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"No hook sender reaches DNS, a direct connection or a redirect. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"Request creation refuses hook URLs, and there are no redirects or deliveries to time. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:64","note":"No scheduled, manual, sample, retry or redirect delivery path exists. Checked token create/edit, request start/status/connect, worker and retry registrations, migrations, and HTTP/proxy call sites."}
      ],
      "summary": "The schema has rotation fields, but hook delivery and test delivery are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rather than making the user start over, the app updates its pending request with `PATCH /api/v1/token_requests/<request_id>` (authenticated with its `poll_secret`) to add or remove scopes and channels.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zproject/urls.py:802","note":"Start sets terms once. Status/claim and page/JSON/API connect change only state or linkage. No update route, worker, retry, migration or fallback mutates pending terms."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:189","note":"Connect page and JSON/API connect issue from immutable request terms. Requests tab, named approve routes and connection_id widening are absent, with no alternate or background issuance path."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:168","note":"Start is the only terms writer. Page/JSON/API connect, status/expiry and claim leave terms alone, with no pending edit route, worker, migration or retry writer."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/connection_requests.py:44","note":"Approval lacks a deadline predicate, and expiry processing skips approved requests, allowing late approval or claim."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/connection_requests.py:113","note":"Connect submits the request ID without displayed terms, a version or a content hash."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/connection_requests.py:168","note":"Page/JSON/API connect conditionally transitions open rows and holds the write lock through token linkage. Polling conditionally expires open rows and claims approved rows. No decline, update, alternate worker or migration transition exists."}
      ],
      "summary": "Requests can be created and approved, but pending edits and connection upgrades are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Disconnected and revoked tokens are deleted after the disconnect (connections) or 30 days (other tokens), so the lists only show what's live.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/decorator.py:361","note":"Token authentication attaches request metadata without writing a durable activity record for every state-changing call."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:536","note":"The token-enabled deactivation path writes an audit entry without a token ID."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/actions/api_tokens.py:273","note":"Requester, token-user and admin JSON/API revocation retain the token and its activity. No token cleanup worker, API deletion, purge migration, retry or fallback prunes them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/api_tokens.py:249","note":"Channel edits lack a lifecycle event, claim lacks an acting user, and activity rows can cascade with their parent."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"zerver/actions/connection_requests.py:180","note":"Page and JSON/API connect always assign identical user and requester values. Polling keeps that identity, and token edit, workers, migrations and fallback paths do not replace it."}
      ],
      "summary": "Token actions lack complete attribution, while disconnect preserves the token and its activity rows through soft revocation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.