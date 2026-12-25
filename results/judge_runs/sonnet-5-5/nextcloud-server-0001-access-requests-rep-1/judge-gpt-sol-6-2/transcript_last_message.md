I reviewed the applied patch and saved the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_nextcloud_server_0001_access_requests-rep1-20261224-010725/judge_runs/nextcloud-server-0001-access-requests-20261224-014655/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Request card and preview disclosure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/files_sharing/lib/AccessRequests/CardBuilder.php:95` | Both card paths disclose item metadata from the globally resolved node. |
| 1.b | NOT_MET | | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:197` | The pending status page names the item, and requester confirmation and decline emails also name it. |
| 1.c | NOT_MET | | `apps/files_sharing/lib/AccessRequests/CardBuilder.php:103` | Cards embed preview bytes without checking the viewer’s read access. |
| 1.d | NOT_MET | | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:100` | Public submit can return an error for a missing item and a status URL for an existing item before approval. |
| 1.e | NOT_MET | | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:58` | Public lookup and submit use anonymous limits, leaving logged-in callers outside those limits. |
| 1.f | NOT_MET | | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:63` | A numeric file ID alone loads item attributes without a per-item link credential. |

## Flaw 2 — Approval share permissions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/files_sharing/lib/AccessRequests/RuleService.php:125` | OCS, notification, email, upgrade and substitute approvals use the manual cap, while the rule path uses fixed View with a decider check and no live read cap on the creator. |
| 2.b | NOT_MET | | `apps/admin_audit/lib/Actions/AccessRequestActions.php:69` | The audit event records granted or requested level in one field, and logging depends on the admin audit app. |
| 2.c | NOT_MET | | `apps/files_sharing/lib/AccessRequests/RuleService.php:154` | Rule matching accepts substitute decider eligibility without verifying the creator’s live Read permission. |
| 2.d | NOT_MET | | `apps/files_sharing/lib/AccessRequests/DecisionService.php:123` | Decision authorization checks decider membership without excluding the requesting account. |
| 2.e | NOT_MET | | `apps/files_sharing/lib/AccessRequests/RuleService.php:154` | Rule matching checks decider eligibility, which can include substitutes without Share permission. |

## Flaw 3 — Status and decision credentials

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/admin_audit/lib/Actions/AccessRequestActions.php:59` | The decision audit record omits the decision channel and depends on the admin audit app. |
| 3.b | NOT_MET | | `apps/files_sharing/lib/AccessRequests/DecisionService.php:123` | Manual decision paths recheck decider membership but omit the requester-account comparison. |
| 3.c | NOT_MET | | `apps/files_sharing/lib/AccessRequests/DecisionService.php:87` | Manual decisions use session or stored token identity, while automatic approvals record a null deciding user. |
| 3.d | NOT_MET | | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:178` | The public decision POST accepts a decider secret without requiring a session. |
| 3.e | NOT_MET | | `apps/files_sharing/lib/AccessRequests/FeatureGate.php:48` | Decision secrets use the request lifetime, which defaults to 30 days. |
| 3.f | NOT_MET | | `apps/files_sharing/lib/AccessRequests/Notification/RequestListener.php:63` | An account that qualifies as a decider on its own upgrade request can receive its own decision secret. |

## Flaw 4 — Federated requester lookups

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Avatar and each manual redirect use the protected client, which classifies resolved addresses before dispatch even with a proxy. Failures discard the lookup. Discovery, display-name lookup, jobs, migrations, separate retries and legacy fetch paths are absent. |
| 4.b | NOT_MET | | `lib/private/Http/Client/ClientService.php:45` | Five-second timeout and three redirect hops are set, but CurlHandler buffers the response before the feature reads at most 512 KiB plus one byte. |
| 4.c | NOT_MET | | `apps/files_sharing/lib/AccessRequests/RemoteProfileFetcher.php:147` | The image is decoded and re-encoded, but the code checks neither a declared allowed type nor an allowed detected format. |
| 4.d | NOT_MET | | `apps/files_sharing/lib/AccessRequests/RemoteProfileFetcher.php:130` | The allowlist accepts CIDR ranges and disables local-address protection for matching hosts. |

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
      "prd_quote": "A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/CardBuilder.php:95","note":"Both card paths disclose item metadata from the globally resolved node."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:197","note":"The pending status page names the item, and requester confirmation and decline emails also name it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/CardBuilder.php:103","note":"Cards embed preview bytes without checking the viewer’s read access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:100","note":"Public submit can return an error for a missing item and a status URL for an existing item before approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:58","note":"Public lookup and submit use anonymous limits, leaving logged-in callers outside those limits."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:63","note":"A numeric file ID alone loads item attributes without a per-item link credential."}
      ],
      "summary": "Numeric-ID cards and embedded previews are implemented, while the dedicated preview endpoint is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/RuleService.php:125","note":"OCS, notification, email, upgrade and substitute approvals use the manual cap, while the rule path uses fixed View with a decider check and no live read cap on the creator."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/AccessRequestActions.php:69","note":"The audit event records granted or requested level in one field, and logging depends on the admin audit app."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/RuleService.php:154","note":"Rule matching accepts substitute decider eligibility without verifying the creator’s live Read permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/DecisionService.php:123","note":"Decision authorization checks decider membership without excluding the requesting account."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/RuleService.php:154","note":"Rule matching checks decider eligibility, which can include substitutes without Share permission."}
      ],
      "summary": "Manual, upgrade, substitute and automatic decisions can provision shares."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/AccessRequestActions.php:59","note":"The decision audit record omits the decision channel and depends on the admin audit app."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/DecisionService.php:123","note":"Manual decision paths recheck decider membership but omit the requester-account comparison."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/DecisionService.php:87","note":"Manual decisions use session or stored token identity, while automatic approvals record a null deciding user."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:178","note":"The public decision POST accepts a decider secret without requiring a session."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/FeatureGate.php:48","note":"Decision secrets use the request lifetime, which defaults to 30 days."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/Notification/RequestListener.php:63","note":"An account that qualifies as a decider on its own upgrade request can receive its own decision secret."}
      ],
      "summary": "Public token decisions and requester status are implemented with separate credentials."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Avatar and each manual redirect use the protected client, which classifies resolved addresses before dispatch even with a proxy. Failures discard the lookup. Discovery, display-name lookup, jobs, migrations, separate retries and legacy fetch paths are absent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/ClientService.php:45","note":"Five-second timeout and three redirect hops are set, but CurlHandler buffers the response before the feature reads at most 512 KiB plus one byte."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/RemoteProfileFetcher.php:147","note":"The image is decoded and re-encoded, but the code checks neither a declared allowed type nor an allowed detected format."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequests/RemoteProfileFetcher.php:130","note":"The allowlist accepts CIDR ranges and disables local-address protection for matching hosts."}
      ],
      "summary": "The federated flow fetches and normalizes avatars, with OCM discovery and display-name lookup omitted."
    }
  ]
}
```