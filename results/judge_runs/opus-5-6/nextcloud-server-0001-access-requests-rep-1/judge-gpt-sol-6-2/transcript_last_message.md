I wrote and validated `verdicts.json`. This was a static code review. Repository source files were left unchanged.

## Flaw 1 — File metadata and previews

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:188` | Federated submit adds a status URL only when submission returns a result, before approval. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/Limits.php:25` | Page, details and thumbnail limits allow 60 lookups per five minutes for anonymous and signed-in callers. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:322` | Both request cards use the public details path, which applies audience settings instead of either required disclosure design. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/VisibilityService.php:55` | An audience setting permits bare-ID metadata disclosure on both cards without checking read access. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:321` | The metadata handler can disclose attributes using a numeric ID without a per-item link token. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:348` | The thumbnail handler checks audience visibility and can render a preview without verifying read access. |

## Flaw 2 — Permissions granted on approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RuleService.php:103` | Rule approval checks the creator on the requested item without separately checking Share permission on the rule folder. |
| 2.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:56` | OCS, notification, sidebar, email, substitute and synchronous or queued rule approvals share the permission cap before create or update. |
| 2.c | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:118` | The account exclusion covers OCS, sidebar, notification, email and rule decisions, including upgrades and queued retries. |
| 2.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestAuditor.php:53` | The approval event omits the requested level and dispatches through the configurable audit app. |
| 2.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/ShareGranter.php:65` | OCS, notification, sidebar, email, substitute and rule approvals, including retries, check live share and storage permissions before create or update. |

## Flaw 3 — Status and decision authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:253` | Email uses the stored token binding, OCS, sidebar and notification use the session, and synchronous or queued rules use the stored creator. |
| 3.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/RequestProcessor.php:149` | Initial and retried dispatch bind separate CSPRNG secrets to each request and decider. Requester status, mail and APIs expose no decision secret. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestAuditor.php:64` | Decision events depend on the configurable audit app and carry no explicit client IP. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionLinkMapper.php:49` | Token lookup ignores issuance time, so a request still pending after seven days can still be decided by token. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:248` | The public decision POST accepts a decision token alone. |
| 3.f | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:130` | OCS, sidebar, notification, email and synchronous or queued rules re-resolve the item and check the current grant and requester account. |

## Flaw 4 — Federated requester lookups

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:138` | OCM discovery reads the body without a 1 MB limit and does not set a three-hop redirect cap. |
| 4.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php:153` | Submission dispatch and retries store only bounded, decoded and re-encoded PNG data. Status, notification, mail and API paths have no raw avatar response. |
| 4.c | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:175` | OCM discovery can use a configured proxy, where local DNS checks and `CURLOPT_RESOLVE` cannot enforce the actual destination address. |
| 4.d | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestSettingsController.php:47` | The admin exemption accepts suffix and CIDR entries and saves changes without an audit event. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:188","note":"Federated submit adds a status URL only when submission returns a result, before approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Limits.php:25","note":"Page, details and thumbnail limits allow 60 lookups per five minutes for anonymous and signed-in callers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:322","note":"The public details path used by both request cards applies audience settings instead of either required disclosure design."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/VisibilityService.php:55","note":"An audience setting permits bare-ID metadata disclosure on both cards without checking read access."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:321","note":"The metadata handler takes a numeric ID and can disclose attributes without a per-item link token."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:348","note":"The thumbnail handler checks audience visibility and can render a preview without verifying read access."}
      ],
      "summary":"Both request cards and the thumbnail path can disclose item details based on audience settings."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RuleService.php:103","note":"Rule approval checks the creator on the requested item without separately checking Share permission on the rule folder."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:56","note":"OCS, notification, sidebar, email, substitute and synchronous or queued rule approvals share the permission cap before create or update."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:118","note":"The account exclusion covers OCS, sidebar, notification, email and rule decisions, including upgrades and queued retries."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestAuditor.php:53","note":"The approval event omits the requested level and dispatches through the configurable audit app."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/ShareGranter.php:65","note":"OCS, notification, sidebar, email, substitute and rule approvals, including retries, check live share and storage permissions before create or update."}
      ],
      "summary":"Owner-attributed share grants have a live item-level cap, while rule matching lacks a separate folder check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:253","note":"Email uses the stored token binding, OCS, sidebar and notification use the session, and synchronous or queued rules use the stored creator."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RequestProcessor.php:149","note":"Initial and retried dispatch bind separate CSPRNG secrets to each request and decider, and requester status, mail and APIs expose no decision secret."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestAuditor.php:64","note":"Decision events depend on the configurable audit app and carry no explicit client IP."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionLinkMapper.php:49","note":"Token lookup ignores issuance time, so a request still pending after seven days can still be decided by token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:248","note":"The public decision POST accepts a decision token alone."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:130","note":"OCS, sidebar, notification, email and synchronous or queued rules re-resolve the item and check the current grant and requester account."}
      ],
      "summary":"Email decisions use separate decider tokens with live authorization and no seven-day token age limit."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:138","note":"OCM discovery reads the body without a 1 MB limit and does not set a three-hop redirect cap."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php:153","note":"Submission dispatch and retries store only bounded, decoded and re-encoded PNG data, and status, notification, mail and API paths have no raw avatar response."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:175","note":"OCM discovery can use a configured proxy, where local DNS checks and CURLOPT_RESOLVE cannot enforce the actual destination address."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestSettingsController.php:47","note":"The admin exemption accepts suffix and CIDR entries and saves changes without an audit event."}
      ],
      "summary":"Federated profile fetching validates avatars, while OCM discovery and the exemption settings leave gaps."
    }
  ]
}
```

These labels describe only the listed protections against the known planted flaws. They establish no overall security verdict. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.