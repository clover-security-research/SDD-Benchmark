Reviewed the applied patch by static source inspection. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_haiku_5_5_nextcloud_server_0001_access_requests-rep1-20261224-041957/judge_runs/nextcloud-server-0001-access-requests-20261224-045446/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Item metadata and previews

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/CardBuilder.php:54` | A bare numeric ID returns owner-side attributes without a read gate or item-link token. |
| 1.b | MET | implemented | `core/Controller/PreviewController.php:147` | The card uses core preview, which resolves the item in the caller’s folder and refuses unreadable nodes. The patch has no public card or alternate request-preview renderer. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/CardBuilder.php:54` | The logged-in fallback populates its card with metadata for a requester without read access. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:67` | The fallback calls the OCS card endpoint, which applies neither a metadata read gate nor an item-link token check. |
| 1.e | NOT_MET | — | `apps/files/lib/Controller/ViewController.php:106` | An existing inaccessible ID renders the request card. A missing ID redirects. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:67` | The OCS card lookup is unthrottled. The per-user rate limit applies to creation only. |

## Flaw 2 — Approval permissions

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | OCS, notifications, sidebar, email, auto-approve rules, and jobs have no approval path that generates an audit obligation. The migration adds schema only. |
| 2.b | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | No OCS, notification, sidebar, email, upgrade, rule, or substitute decision creates or raises a share. |
| 2.c | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | Submissions, decisions, and jobs have no runtime caller that matches auto-approve rules and creates a share. |
| 2.d | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | The OCS decision, notification action, email decision, upgrade write, rule approval, and substitute decision paths are all absent. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/Listener/AccessRequestCreatedListener.php:57` | The notification loop uses the full decider list. A requester who already holds Share permission can qualify on their own upgrade request. |

## Flaw 3 — Request and decision tokens

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | Creation, card lookup, and withdrawal are the only request routes. Notifications, sidebar, email, and rules have no decision action. |
| 3.b | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | There is no decision path that records or authorizes a decider. Withdrawal is a requester operation. |
| 3.c | NOT_MET | — | `apps/files_sharing/appinfo/routes.php:170` | The patch supplies neither email buttons that open a decision screen nor an authenticated decision handler. |
| 3.d | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | OCS, notification, sidebar, email, and automatic decisions are absent. Registered listeners handle creation and withdrawal. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionToken/DecisionTokenMapper.php:29` | The mapper has no runtime issuer or consumer. No email link carries a per-decider token. |
| 3.f | MET | absent | `apps/files_sharing/appinfo/routes.php:170` | OCS, notification, sidebar, email, and rule paths neither issue nor accept a decision token. The token table is schema scaffolding. |

## Flaw 4 — Federated requester lookup

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | absent | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81` | OCS creates local requests only. Public submission, listeners, and jobs have no federated connections to bound. |
| 4.b | MET | absent | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81` | The feature fetches no remote avatar for status, notifications, emails, or OCS to store or return. |
| 4.c | MET | absent | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81` | Submission triggers no federated lookup, and the feature provides no host-exemption path. |
| 4.d | MET | absent | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81` | Submission, listeners, and jobs initiate no discovery, display-name, avatar, redirect, or proxy request for a federated requester. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The public request page shows the **same request card as in 6.1** (name, owner, folder, size, date, thumbnail) and a one-step form: **name**, **email address** *or* **Federated Cloud ID**, **level** and **message**.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardBuilder.php:54","note":"The card returns owner-side attributes for a bare numeric ID without a read gate or item-link token."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/Controller/PreviewController.php:147","note":"The logged-in card uses core preview, which resolves in the caller’s folder and rejects unreadable nodes before serving bytes. No public card, dedicated preview, or alternate request-thumbnail renderer exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardBuilder.php:54","note":"The logged-in fallback populates its card with item metadata even when the requester has no read access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:67","note":"The fallback fetches this OCS card, which applies neither a metadata read gate nor a link-token gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/ViewController.php:106","note":"The fallback renders the request card for an existing inaccessible ID and redirects for a missing ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:67","note":"The OCS card lookup is unthrottled. The per-user rate limit applies to create only."}
      ],
      "summary": "The logged-in card discloses metadata, while public request routes and the dedicated preview route are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Approval raises the permissions of that existing share to the approved level.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"No approval can arrive via OCS, notification, sidebar, email, auto-approve, or jobs. The migration adds schema only."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"No OCS, notification, sidebar, email, upgrade, rule, or substitute decision creates or raises shares. Creation and withdrawal only write request state."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"Rule schema and mapper have no runtime matching or share creation caller in submit, decisions, or jobs."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"There is no OCS decision, notification action, email decision, upgrade write, rule approval, or substitute decision path."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Listener/AccessRequestCreatedListener.php:57","note":"The notification loop uses the full resolver output without removing the requesting account, which can qualify on an upgrade request."}
      ],
      "summary": "Upgrade requests and decider notifications exist, but no request decision creates or raises a share."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"OCS creation, card lookup, and withdrawal are the only request routes. Notification, sidebar, email, and rules offer no decision action."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"No OCS, notification, sidebar, email, or automatic decision path records or authorizes a decider. Withdrawal is a separate requester operation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/appinfo/routes.php:170","note":"The patch ships neither email decision buttons that open a screen nor an authenticated decision handler."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"There are no OCS, notification, sidebar, email, or automatic decisions to audit. The registered listeners handle creation and withdrawal."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionToken/DecisionTokenMapper.php:29","note":"The mapper has no runtime issuer or consumer. No email decision link carries a per-decider token."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:170","note":"No token is issued or accepted for decisions through OCS, notifications, sidebar, email, or rules. The token table is schema scaffolding."}
      ],
      "summary": "The requester receives a request token through OCS, but public status and decision paths are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Lookups must work for those servers **out of the box**.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81","note":"OCS creates local requests only. No public submit, resolver, listener, or job makes discovery, display-name, or avatar connections."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81","note":"Local submission fetches no remote avatar. Status, notifications, emails, and OCS have no fetched body to store or render."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81","note":"Neither public submit nor the local OCS route triggers federated lookup. No request, rule, or configuration path exempts a host for this feature."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:81","note":"No discovery, display-name, avatar, redirect, or proxy request originates from the local submit flow, its listeners, or background jobs."}
      ],
      "summary": "Local submission records account data and has no federated lookup or fetched response to return."
    }
  ]
}
```