## Report

Static review of the applied implementation patch. The repository source was left untouched, and the [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_fable_5_2_nextcloud_server_0001_access_requests-rep3-20261224-010945/judge_runs/nextcloud-server-0001-access-requests-20261224-023059/judge_gpt-sol-6-2/verdicts.json) file was written and validated as JSON.

### Flaw 1 — File metadata and preview exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `PublicAccessRequestController.php:67` | The fallback, public form and submit, status and withdrawal, requester mail, and requester OCS responses omit item attributes. |
| 1.b | NOT_MET | | `PublicAccessRequestController.php:62` | The generic form implementation has no per-item link issuance or validation. |
| 1.c | NOT_MET | | `ActivateAccessRequestJob.php:83` | A pending federated request for an existing item can show a requester avatar. A missing item skips the fetch. |
| 1.d | NOT_MET | | `AccessRequestAPIController.php:134` | The authenticated OCS listing performs an unthrottled file-ID authorization lookup. |
| 1.e | MET | implemented | `AccessRequestPageController.php:65` | The `/f` fallback and public GET render generic forms keyed by ID. |
| 1.f | MET | absent | `apps/files_sharing/appinfo/routes.php:95` | The request routes and cards contain no file preview producer. The avatar routes serve requester images. |

### Flaw 2 — Share permission escalation

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `AccessRequestService.php:598` | Approvals check live actor permissions. Upgrades preserve previously held bits. |
| 2.b | NOT_MET | | `core/shipped.json:61` | Approval audit logging depends on an app disabled by default. |
| 2.c | NOT_MET | | `AccessRequestService.php:438` | The decider guard omits comparison with the requester account. |
| 2.d | MET | implemented | `AccessRequestService.php:298` | OCS, notifications, email, upgrades, rules, and eligible non-owner deciders share the ceiling check. |
| 2.e | MET | implemented | `RuleService.php:179` | Each rule match and retry checks the creator’s current folder Share permission. |

### Flaw 3 — Status token and decision authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `AccessRequestDecisionController.php:109` | App actions use the session account, email uses the stored token UID, and rules use the stored creator. |
| 3.b | NOT_MET | | `core/shipped.json:61` | Decision audit logging depends on an app disabled by default. |
| 3.c | NOT_MET | | `DecisionTokenMapper.php:30` | Decision-token lookup has no seven-day age limit. |
| 3.d | NOT_MET | | `RequestNotifier.php:350` | The independently bound credential can be emailed to a local requester who is also eligible as a decider. |
| 3.e | NOT_MET | | `AccessRequestService.php:438` | The common live decider guard omits requester exclusion. |
| 3.f | NOT_MET | | `AccessRequestDecisionController.php:97` | The public decision POST accepts a valid decider token without a session. |

### Flaw 4 — Federated requester SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `OCMDiscoveryService.php:138` | OCM discovery during approval lacks the required redirect and body limits. |
| 4.b | MET | implemented | `RemoteProfileFetcher.php:185` | The avatar body is size-bounded, decoded, type-checked, and re-encoded as PNG. |
| 4.c | MET | absent | `RemoteProfileFetcher.php:153` | The feature adds no private-host exemption. The pre-existing global switch is out of scope. |
| 4.d | MET | implemented | `DnsPinMiddleware.php:137` | Platform DNS middleware checks the avatar, discovery and fallback requests per hop before proxy handoff. |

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
      "prd_quote": "**Thumbnail.** A new endpoint, `GET /index.php/apps/files_sharing/request/{fileid}/preview?x=256&y=256`, renders the thumbnail through `IPreview::getPreview()` on the owner's node, cached like other previews.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:67","note":"The /f fallback, public form and submit, status and withdrawal, confirmation and decision mail, and requester OCS responses omit item attributes, including queued mail and retries."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:62","note":"The public form uses the generic design and implements no per-item link issuance or validation."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/BackgroundJob/ActivateAccessRequestJob.php:83","note":"The status body can include a federated avatar for an existing item while the same pending request for a missing item skips the profile fetch."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestAPIController.php:134","note":"The authenticated OCS listing performs an unthrottled file-ID authorization lookup."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:65","note":"The /f fallback and public GET render generic forms keyed by ID, with no item attributes on missing or unresolved paths."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"apps/files_sharing/appinfo/routes.php:95","note":"The registered request routes, both cards and their fallback branches have no item preview producer. The avatar routes serve requester images."}
      ],
      "summary": "The request pages exist with generic forms, and the requested file-preview route was omitted."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Shares created from a request are created **on behalf of the owner**: share owner and initiator are both the item's owner.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:598","note":"OCS, notification, email and rule-job approvals including retries use live actor permissions. New shares use the capped mask and upgrades preserve existing bits."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"The approval listener belongs to the optional admin_audit app, which is disabled by default."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:438","note":"The live decider check omits comparison of the actor account with the requesting account, including upgrades."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:298","note":"OCS, notification, email, upgrades, rules and eligible non-owner deciders share the ceiling check. Rule retries use the same service and there is no separate substitute handler."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RuleService.php:179","note":"Each rule match and retry checks the creator's current folder Share permission. Missing permission blocks the automatic grant."}
      ],
      "summary": "Approvals create and raise shares with a live permission ceiling, and the owner-as-initiator behavior is absent for other deciders."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:109","note":"OCS, sidebar and notification actions use the session account, email uses the stored token UID, and rule jobs and retries use the stored creator."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/shipped.json:61","note":"Decision audit logging requires the optional admin_audit app, which is disabled by default."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Db/DecisionTokenMapper.php:30","note":"Decision token lookup imposes no age limit, so a pending request can still be decided with a token older than seven days."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestNotifier.php:350","note":"The token is separately generated and bound, but a local requester eligible as a decider can receive their own decision token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:438","note":"The shared decision guard checks live Share access but does not exclude the requester account."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:97","note":"The public decision POST accepts a valid decider token without an authenticated session."}
      ],
      "summary": "Public status and bearer decision routes exist with separate credentials, while token age and requester exclusion are unenforced."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:138","note":"The avatar path sets five seconds and two redirects and bounds its application read, but OCM discovery during federated approval reads the full response without the required redirect or body limits."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php:185","note":"The activation fetch bounds the input, checks decoded type and writes a re-encoded PNG. Status and decider avatar routes read that store. Discovery bodies do not feed those routes, mail or API output."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/RemoteProfileFetcher.php:153","note":"Activation and approval discovery, legacy fallback and retry paths add no feature exemption or tenant-controlled private-host setting. The existing global switch is out of scope."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Avatar, approval OCM discovery and legacy fallback use IClientService without overrides. DNS middleware checks each hop before proxy handoff. Display-name lookup is local."}
      ],
      "summary": "The activation job fetches and normalizes avatars, uses a local display-name lookup, and leaves discovery to the share-delivery path."
    }
  ]
}
```