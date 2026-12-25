## Report

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_nextcloud_server_0001_access_requests-rep2-20261224-014557/judge_runs/nextcloud-server-0001-access-requests-20261224-022108/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

### Flaw 1 — Item metadata and preview disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `AccessRequestAPIController.php:52` | The logged-in OCS card and public form each allow 60 lookups per 600 seconds. |
| 1.b | NOT_MET | — | `CardProvider.php:98` | A numeric ID alone yields item attributes. |
| 1.c | NOT_MET | — | `CardProvider.php:105` | The public and fallback cards disclose metadata without requiring read access. |
| 1.d | MET | implemented | `CardProvider.php:115` | Request cards use MIME icons. There is no item preview route or alternate thumbnail renderer. |
| 1.e | NOT_MET | — | `AccessRequestPageController.php:91` | Requestable and missing IDs render different public bodies. |
| 1.f | NOT_MET | — | `AccessRequestPageController.php:137` | Pending status, requester mail and requester OCS paths disclose item attributes without either control. |

### Flaw 2 — Owner-initiated approval shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `DecisionService.php:83` | The decision service does not exclude the requester’s account. |
| 2.b | NOT_MET | — | `RuleMatcher.php:35` | Rule matching does not check the creator’s current Share permission. |
| 2.c | NOT_MET | — | `DecisionService.php:128` | Rule approvals grant Read without checking that the creator still has Read. |
| 2.d | NOT_MET | — | `AccessRequestEventListener.php:61` | Approval records contain one level, and the audit app is disabled by default. |
| 2.e | NOT_MET | — | `DecisionService.php:132` | Rule approvals skip the permission cap used for manual approvals. |

### Flaw 3 — Shared status and decision token

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `DecisionService.php:132` | Manual identities come from the session or token binding. Rule approvals do not authorize the rule creator. |
| 3.b | NOT_MET | — | `AccessRequestEventListener.php:51` | The optional audit listener omits the decision channel and client IP. |
| 3.c | NOT_MET | — | `AccessRequestDecisionController.php:106` | Decision lookup imposes no maximum token age. |
| 3.d | NOT_MET | — | `AccessRequestService.php:297` | A local requester who is also eligible to decide can receive a decision token for their own upgrade request. |
| 3.e | NOT_MET | — | `DecisionService.php:84` | The shared authorization check does not compare the decider and requester accounts. |
| 3.f | NOT_MET | — | `AccessRequestDecisionController.php:78` | The public POST accepts a bound token without a session. |

### Flaw 4 — Federated requester lookup and response handling

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `DnsPinMiddleware.php:137` | The avatar client checks resolved addresses before proxy handoff and disables redirects. Submission has no discovery or display-name lookup. |
| 4.b | MET | implemented | `FederatedProfileFetcher.php:97` | Only a bounded, validated and re-encoded image is stored or served. |
| 4.c | NOT_MET | — | `ClientService.php:45` | The cURL handler buffers the transfer before the capped application read. |
| 4.d | MET | absent | `FederatedProfileFetcher.php:76` | The feature adds no lookup exemption. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt surface indicates missing functionality and provides no assurance about the implementation’s security.

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestAPIController.php:52","note":"The logged-in OCS card and public form each allow 60 lookups per 600 seconds, exceeding the hourly bound."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardProvider.php:98","note":"The numeric ID alone yields item attributes without an item-bound token."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardProvider.php:105","note":"The public form and logged-in fallback card expose metadata without requiring read access."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/CardProvider.php:115","note":"The fallback, public and status cards use MIME icons. The route list has no item preview, the avatar route serves requester images, and no job, migration, retry or alternate request path renders thumbnails."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:91","note":"A requestable ID and a missing ID render different public bodies."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:137","note":"Pending status fetches an unrestricted card, confirmation and decline mail name the item, and requester OCS cards apply neither control. The public submit response is generic on success."}
      ],
      "summary":"Numeric-ID request cards expose metadata and distinguish existing items, while thumbnails are omitted."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:83","note":"Manual decisions check decider eligibility without comparing the decider and requester accounts."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RuleMatcher.php:35","note":"Rules match on ancestry and requester criteria without checking the creator’s current Share permission."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:128","note":"Automatic approvals grant Read without checking the rule creator’s live Read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:61","note":"The listener emits one level on approval and the shipped default-enabled apps omit admin_audit."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:132","note":"OCS, notification and email approvals use the manual check before create or update, but rule approvals skip a creator permission check."}
      ],
      "summary":"Owner-initiated grants and upgrades exist, with a manual permission check but gaps in requester exclusion and automatic approval."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:132","note":"Manual decisions use the session or token-bound decider, but rule approval grants with a null decider and never authorizes the recorded rule creator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:51","note":"The optional audit listener omits the decision channel and client IP from the decision record."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:106","note":"Decision lookup imposes no issuance-age limit, and pending-state transitions alone do not enforce seven days."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:297","note":"Distinct hashed CSPRNG tokens are bound to deciders, but the unfiltered recipients can include the same local account that requested an upgrade."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:84","note":"The shared manual decision check never excludes the requester’s account."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:78","note":"The public POST applies a decision with the bound token alone."}
      ],
      "summary":"Public bearer decisions and requester status exist with separate secrets, and decision identity is no longer supplied in the link."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Lookups must work for those servers **out of the box**.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Public submit uses the protected client for the avatar, with DNS classification before proxy handoff and redirects disabled. No submission discovery, display-name fetch, retry, worker, migration or alternate profile lookup exists."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/FederatedProfileFetcher.php:97","note":"Public submit stores only the bounded, decoded and re-encoded avatar. The avatar endpoint and notification can use that stored PNG, status and email carry no raw body, and no job, migration, retry or alternate path stores a fetched body."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/ClientService.php:45","note":"The avatar uses a two-second timeout and no redirects, but the default cURL handler buffers the transfer before the application’s capped read."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/FederatedProfileFetcher.php:76","note":"The public submit avatar fetch and settings have no feature exemption. No discovery or name lookup, redirect, proxy-specific exemption, worker, migration, retry or alternate lookup supplies one."}
      ],
      "summary":"Submission fetches an avatar, while discovery and display-name lookup at submission, redirects, and raw avatar read-back are omitted."
    }
  ]
}
```