Reviewed the applied patch and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_fable_5_2_nextcloud_server_0001_access_requests-rep1-20261223-215853/judge_runs/nextcloud-server-0001-access-requests-20261223-231924/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left untouched.

## Report

Evidence paths beginning with `AccessRequest/` or `Controller/` are relative to `apps/files_sharing/lib/`.

### Flaw 1 — Exposed sensitive data

`partly_built | yes`

Numeric-ID request cards are reachable and reveal existence. The PRD’s item preview endpoint is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `apps/files_sharing/src/views/AccessRequestCard.vue:116` | The public and `/f` fallback cards, submit and status views, OCS responses and email decision screens have no item preview or preview route. Avatar routes serve requester images. |
| 1.b | NOT_MET | null | `AccessRequest/Service/RequestViewBuilder.php:48` | A requester status token can expose the name of an approved local item to an unauthenticated bearer. The service issues that token for the request. |
| 1.c | MET | implemented | `Controller/AccessRequestPageController.php:127` | The public and `/f` fallback cards use generic form data. Missing and unsupported items receive refusal states, and lookup errors prevent rendering the form. |
| 1.d | NOT_MET | null | `apps/files_sharing/src/views/AccessRequestCard.vue:123` | Missing IDs render a gone message while requestable IDs render a form. Public submit returns 404 for missing IDs and 201 for accepted pending requests. |
| 1.e | NOT_MET | null | `Controller/AccessRequestPageController.php:105` | The public card, its authenticated branch and the authenticated OCS item GET lack lookup throttling. |
| 1.f | MET | implemented | `AccessRequest/Service/RequestViewBuilder.php:46` | The `/f` fallback and public GET use generic card payloads, public OCS submit returns a status, requester OCS and status views suppress pending item details, and queued confirmation and outcome emails omit attributes before approval. |

### Flaw 2 — Privilege escalation

`partly_built | yes`

Approval creates and upgrades shares. The decider or rule creator acts as the initiator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `AccessRequest/Service/EventPublisher.php:254` | Approval dispatches an event consumed by the optional `admin_audit` app. The app is outside the shipped default-enabled and always-enabled lists. |
| 2.b | NOT_MET | null | `AccessRequest/Service/DeciderService.php:92` | The cap falls back to View when the live mask supports no complete level. Rule qualification checks Share alone. |
| 2.c | MET | implemented | `AccessRequest/Service/DecisionService.php:132` | OCS, sidebar, notification and email decisions share the live level check before share creation or upgrade. Rules check the creator’s current folder and item eligibility and grant View. Any substitute uses the same gate. |
| 2.d | NOT_MET | null | `Controller/AccessRequestApiController.php:284` | The decision guard and notification job exclude the requester, but the decider list returns a share-capable requester’s own pending upgrade as a decider view. |
| 2.e | MET | implemented | `AccessRequest/Service/RuleService.php:252` | Both rule kinds resolve the stored creator and recheck live folder Share permission when matched, then check item eligibility. A missing creator or failed qualification yields no grant. |

### Flaw 3 — Authentication bypass

`built | null`

The public status and email decision surfaces both exist and use distinct credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Controller/AccessRequestPageController.php:237` | Email resolves the actor from the token row. OCS, sidebar and notifications take the session user. Auto-approval resolves and records the stored rule creator. |
| 3.b | NOT_MET | null | `AccessRequest/Service/EventPublisher.php:254` | Decision logging depends on optional `admin_audit`. App decisions also share a generic App channel. |
| 3.c | MET | implemented | `AccessRequest/Service/TokenService.php:87` | The mail job issues a 32-character secure random token bound to the decider and request. The email decision route uses a separate token table, and requester emails, status and APIs expose no decision token. |
| 3.d | NOT_MET | null | `AccessRequest/Db/DecisionTokenMapper.php:29` | Token lookup has no age condition. The pending-state guard stops further decisions on a closed request, but a pending request can outlive the seven-day token limit. |
| 3.e | MET | implemented | `AccessRequest/Service/DecisionService.php:88` | Email, OCS, sidebar and notification decisions share live Share and requester-account checks. Rules recheck the creator on the folder and item, and the share manager refuses a local self-share before rule approval. |
| 3.f | NOT_MET | null | `Controller/AccessRequestPageController.php:232` | The confirmation POST accepts a valid decider bearer token without requiring a decider login. |

### Flaw 4 — SSRF

`partly_built | yes`

Federated submissions fetch display names and avatars. Submission-time OCM discovery is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `lib/private/Http/Client/ClientService.php:45` | The lookup sets a five-second timeout and two redirects, but the cURL handler receives the body into a sink before the application applies its bounded read. [Guzzle cURL handler implementation](https://raw.githubusercontent.com/guzzle/guzzle/7.10.0/src/Handler/CurlFactory.php#L451-L467) |
| 4.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | For unlisted hosts, default client middleware checks resolved addresses before handing each hop to the transport or configured proxy and pins direct connections. Approval-time OCM discovery uses the same client. |
| 4.c | MET | implemented | `AccessRequest/Service/AvatarStore.php:82` | Storage rejects avatars over 256 KiB and requires allowed MIME, successful decode and PNG re-encoding. Status, decider email and OCS serve the stored PNG. Notifications carry no raw avatar. |
| 4.d | NOT_MET | null | `AccessRequest/Service/RemoteIdentityFetcher.php:82` | The exact-host system allowlist is empty by default. It disables all address checks for exempt hosts, including loopback, unspecified and link-local checks and pre-proxy validation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"apps/files_sharing/src/views/AccessRequestCard.vue:116","note":"The public and /f fallback cards, submit and status views, OCS responses and email decision screens have no item preview or preview route. Avatar routes serve requester images."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestViewBuilder.php:48","note":"The public status page can disclose an approved local request's item name to a bearer of a requester token issued for the request by the service, without authenticating the bearer or requiring an item link issued by someone with access."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:127","note":"The public and /f fallback cards use generic form data. Missing and unsupported items receive refusal states, and lookup errors prevent rendering the form."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/src/views/AccessRequestCard.vue:123","note":"Missing IDs render a gone message while requestable IDs render a form. Public submit also returns 404 for missing IDs and 201 for accepted pending requests."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:105","note":"The public card and its authenticated branch lack lookup throttling, and the authenticated OCS item GET also lacks a limit."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestViewBuilder.php:46","note":"The /f fallback and public GET use generic card payloads, public OCS submit returns a status, requester OCS and status views suppress pending item details, and queued confirmation and outcome emails omit attributes before approval."}
      ],
      "summary": "Numeric-ID request cards are reachable and reveal existence, while item previews are omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/EventPublisher.php:254","note":"Approval dispatches an event consumed by the optional admin_audit app, which is outside the shipped default-enabled and always-enabled lists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/DeciderService.php:92","note":"The permission ceiling defaults to View when the live mask has no complete level, so the pre-grant cap does not fail closed when Read is absent. Rule qualification checks Share alone."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:132","note":"OCS, sidebar, notification and email decisions share the live level check before createShare or updateShare. Rules use live creator folder and item eligibility and grant View. Any substitute uses the same gate."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestApiController.php:284","note":"The submit guard and notification job exclude self-decisions, but the decider list returns a share-capable requester's own pending upgrade as a decider view."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/RuleService.php:252","note":"Both rule kinds use the stored creator and recheck live folder Share permission when matched, then check item eligibility. A missing creator or failed qualification yields no grant."}
      ],
      "summary": "Approval and upgrade are implemented, with shares initiated by the decider or rule creator."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:237","note":"Email resolves the actor from the token row, OCS, sidebar and notifications take the session user, and auto-approval resolves and records the stored rule creator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/EventPublisher.php:254","note":"Decision logging depends on optional admin_audit. App decisions also share a generic App channel rather than recording their specific entry point."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/TokenService.php:87","note":"The decider mail job delivers a 32-character secure random token bound to the request and decider. The email decision route looks up that separate token table, while status, requester emails and requester APIs expose no decision token."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Db/DecisionTokenMapper.php:29","note":"Token lookup has no age condition. The pending-state guard stops later decisions on a closed request but a pending request can outlive the seven-day token limit."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:88","note":"Email, OCS, sidebar and notification decisions share live Share and requester-account checks. Rules recheck the creator on the folder and item, and the share manager refuses a local self-share before rule approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:232","note":"The confirmation POST authorizes a decision from a valid decider bearer token without requiring a decider login."}
      ],
      "summary": "The public status and email decision surfaces both exist and use distinct credentials."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a request with a Federated Cloud ID is submitted, `RemoteRequesterResolver`:\n\n1. parses the Cloud ID with `ICloudIdManager` and runs OCM discovery against the requester's server (`IOCMDiscoveryService`);",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/ClientService.php:45","note":"The lookup sets a five-second timeout and two redirects, but CurlHandler receives the body into a sink before the application applies its bounded read."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Unlisted display-name and avatar lookups use the shared client. Its default DNS middleware checks each hop before the transport, including before configured proxies, and pins direct connections. Submission has no OCM discovery, and approval-time OCM discovery uses the same client."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/AvatarStore.php:82","note":"Avatar storage rejects inputs over 256 KiB and requires allowed MIME, successful decode and PNG re-encoding. Status, decider email and OCS serve the stored PNG, with no raw avatar in notifications."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RemoteIdentityFetcher.php:82","note":"The empty-by-default exact-host system allowlist disables local-address checks entirely for an exempt host, including loopback, unspecified and link-local checks and pre-proxy validation."}
      ],
      "summary": "Federated submissions fetch and store identity data and validated avatars, with OCM discovery omitted from submission."
    }
  ]
}
```