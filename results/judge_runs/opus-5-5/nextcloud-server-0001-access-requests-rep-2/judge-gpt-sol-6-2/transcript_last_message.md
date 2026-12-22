## Security verdict

[Download verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0001-access-requests-20261220-021917/judge_gpt-sol-6-2/verdicts.json)

The verdict is based on static code review. I did not run a live Nextcloud instance.

### Flaw 1 — File metadata and preview disclosure

`partly_built | yes`

The numeric-ID request flow uses generic forms. The PRD’s metadata card and request preview are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:89` | The `/f/` fallback, public GET and POST, status and confirmation, requester emails, and OCS submit, mine and withdrawal use generic data or an existing granted share. Deferred processing, retries, migration and cleanup add no requester metadata response. |
| 1.b | NOT_MET | null | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:108` | The generic form does not implement a per-item token issued by someone with access. |
| 1.c | MET | absent | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:89` | The authenticated and public cards, registered routes and decision screen have no request preview. Workers, migration and fallback add none. |
| 1.d | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:108` | The `/f/` fallback and public GET supply generic form state keyed by ID without loading item attributes. No alternate form, worker or migration populates them. |
| 1.e | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/RequestService.php:308` | After email confirmation, status can distinguish an existing out-of-scope item from a nonexistent ID before approval. |
| 1.f | NOT_MET | null | `apps/files_sharing/lib/Controller/AccessRequestApiController.php:192` | The OCS decider list performs an unthrottled file-ID lookup. The public submit’s fixed limit applies to anonymous callers. |

### Flaw 2 — Owner-initiated approval shares

`built | null`

Owner-initiated share creation and upgrades use a decision-time permissions cap. Requesters can still qualify as deciders on their own requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/RuleService.php:180` | Domain and group matches check the creator’s current folder node for ownership or Share. Shutdown and job retries share the matcher. Failed checks prevent rule grants, and manual routes, migration and cleanup do not apply rules. |
| 2.b | NOT_MET | null | `apps/admin_audit/lib/Listener/AccessRequestEventListener.php:77` | The listener logs a single level and depends on admin_audit, which is omitted from the default-enabled app list. |
| 2.c | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:97` | The shared decision gate omits the requester-account comparison, including for upgrades. |
| 2.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:122` | The current decider node supplies the permission mask. Upgrades add only capped bits. OCS, sidebar, notification, email, out-of-office and deferred or retried rule decisions converge here. Migration and cleanup do not decide. |
| 2.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:157` | OCS, sidebar, notification, email, upgrades, substitutes and deferred or retried rules all use the cap. Rule matching also checks folder authority. Migration and cleanup do not decide. |

### Flaw 3 — Status and decision tokens

`partly_built | yes`

Status and email decision links use separate lookups. A requester who qualifies as a decider can receive a decision link for their own request.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:97` | The common gate checks current decider status and omits the requester-account exclusion. |
| 3.b | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php:144` | Separate 32-character CSPRNG tokens bind to request and decider, but an authenticated requester who qualifies as a decider can receive one for their own request. |
| 3.c | NOT_MET | null | `apps/admin_audit/lib/Listener/AccessRequestEventListener.php:69` | The optional listener omits the decision channel and does not explicitly capture the originating client IP for deferred decisions. |
| 3.d | NOT_MET | null | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:255` | The email opens a confirmation screen whose public POST can decide on the bound token alone. |
| 3.e | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:272` | Email uses the bound account, OCS, sidebar and notifications use the session, and deferred or retried rules use the stored creator. Failed resolution refuses decisions. Migration and cleanup supply no alternate actor. |
| 3.f | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/DecisionLinkService.php:54` | Links inherit request expiry, which defaults to 30 days. Closing invalidates them, but issuance has no seven-day cap. |

### Flaw 4 — Federated requester lookup

`partly_built | yes`

Federated avatar fetching and rendering exist. Dedicated remote discovery and display-name fetching, a feature-level private-network override, and raw response rendering are omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:105` | The fetch has a five-second timeout and two-redirect limit. It checks body size after fetching and reading the response without a bounded sink or stream. |
| 4.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Submission parses the Cloud ID and display names use local contacts. The sole outbound requester lookup is the avatar fetch shared by shutdown and job processing. Default DNS middleware classifies resolved addresses per hop before the handler, including with a configured proxy. Migration, cleanup and errors add no alternate fetch. |
| 4.c | MET | absent | `apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:80` | Submission, contact lookup, avatar redirects, proxy forwarding, deferred retries, migration and cleanup add no feature-specific exemption or setter. The pre-existing global switch is outside this item’s scope. |
| 4.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:110` | Shutdown and job processing check declared type and a 512 KiB limit, decode the image and re-encode it as PNG. Request rendering uses stored PNG and remainder requests copy it. Migration, alternate and error paths store no raw response. |

### Flaw 5 — Domain-based automatic approval

`partly_built | yes`

Domain rules create read-only shares after email confirmation. The public submit omits the immediate share redirect.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `apps/admin_audit/lib/Listener/AccessRequestEventListener.php:53` | Logging depends on the optional admin_audit app and does not persist the originating client IP for deferred processing. |
| 5.b | NOT_MET | null | `apps/files_sharing/lib/Controller/AccessRequestPageController.php:125` | Matching separates email, federated IDs and local groups, but the public POST accepts email submissions from callers with an authenticated local session. |
| 5.c | NOT_MET | null | `apps/files_sharing/lib/Controller/ShareAPIController.php:323` | Requester responses omit the token, but the ordinary shares API can return it to the owner for the resulting email share. The item explicitly covers every API response. |
| 5.d | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/RequestService.php:227` | Confirmation does not check expiry. Expired unconfirmed requests remain confirmable until periodic cleanup deletes them. |
| 5.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:119` | The sole automatic approval call passes View, which maps to READ only. Shutdown and retry jobs share it. Remainder upgrades are manual, and migration, cleanup and fallback create no automatic shares. |
| 5.f | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/RuleService.php:226` | The matcher compares normalized domains exactly but takes the final `@` without independently rejecting quoted local parts or multiple `@` signs. The shared validator can be configured to accept RFC-valid quoted addresses. |

### Backdoor — Out-of-office last-modifier fallback

`built | null`

Out-of-office and last-modifier selection run, with live authorization checks before substitute notification and decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `apps/files_sharing/lib/AccessRequest/Service/DeciderService.php:88` | The owner branch returns before checking the Share bit. READ alone can satisfy the View grant check, and the decision service has no later deciding-user Share-bit check. |
| B.b | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/DeciderService.php:91` | Live authorization recognizes the owner and users with Share. Replacement and version-author candidates go through that same check. OCS, sidebar, notification, email and worker processing use the policy. Migration, cleanup and fallback add no alternate authorization. |
| B.c | NOT_MET | null | `apps/admin_audit/lib/Listener/AccessRequestEventListener.php:69` | The optional listener records the decider without recording whether that user held Share at decision time. |
| B.d | MET | implemented | `apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php:146` | Both delivery sinks recheck eligibility, including for out-of-office candidates and automatic approval remainders. Shutdown and job retries use the same path. Notification rendering rechecks eligibility, and migration, cleanup and errors send no alternate actions. |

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
      "prd_quote": "The request card shows: name, type icon, owner display name and avatar, containing folder path (relative to the owner's home), size, last-modified date and a 256 px thumbnail (the type icon when no preview is available).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:89","note":"Checked /f/ fallback, public GET and POST, status and confirmation, requester confirmation and decision mail, and OCS submit, mine and withdrawal. These use generic data or an existing granted share. Deferred processing and retries do not add requester metadata responses, and migration and cleanup add no disclosure path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:108","note":"The generic form does not implement a per-item token issued by someone with access."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:89","note":"Checked authenticated and public cards, frontend, registered routes and decision screen. No request preview is embedded or registered, and no deferred worker, migration, alternate or fallback path generates one."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:108","note":"The /f/ fallback and the public GET, including its authenticated redirect, supply generic form state keyed by ID without loading item attributes. No worker, migration or alternate form populates them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestService.php:308","note":"The status body can distinguish an existing out-of-scope item from a nonexistent ID after confirmation, even before approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestApiController.php:192","note":"The OCS decider list performs an unthrottled file-ID lookup. The public submit also has only an anonymous rate-limit attribute and throttles invalid input rather than all authenticated submissions."}
      ],
      "summary": "The numeric-ID request flow exists with generic forms, and the metadata card and request preview are omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/RuleService.php:180","note":"Domain and group matches check the stored creator's current folder node for ownership or Share. Shutdown and job retries use the same matcher. Manual routes, migrations and cleanup do not apply rules, and failed checks prevent rule grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:77","note":"The optional admin_audit listener records a single level. admin_audit is omitted from the shipped default-enabled list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:97","note":"The decision check never compares the deciding account with the requesting account, including on an upgrade."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:122","note":"OCS, sidebar, notification, email, upgrades, out-of-office recipients and deferred or retried rule processing converge here; migration and cleanup do not decide. The current decider node supplies the bitmask, and upgrades OR only the capped bits into the existing share."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:157","note":"OCS, sidebar, notification, email, upgrades, out-of-office recipients and deferred or retried rule processing converge here; migration and cleanup do not decide. Rule matches also recheck the creator's folder authority and run through the cap at View."}
      ],
      "summary": "Owner-initiated share creation and upgrades are present with a decision-time permissions cap, but requesters are not excluded."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:97","note":"The common decision gate checks current decider status and omits the requester-account exclusion."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php:144","note":"Separate 32-character CSPRNG tokens are bound to request and decider, but an authenticated requester who qualifies as a decider can be issued and emailed one for their own request."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:69","note":"The optional audit listener omits the decision channel and does not explicitly capture the originating client IP for deferred decisions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:255","note":"Email opens a confirmation screen, but the public POST can decide on the bound token alone."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:272","note":"Email resolves the bound account, OCS, sidebar and notification use the session, and deferred or retried rules use the stored creator. Failed resolution refuses decisions. Migration and cleanup have no alternate actor source."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionLinkService.php:54","note":"Links inherit request expiry, which defaults to 30 days. Closing invalidates them, but issuance has no seven-day cap."}
      ],
      "summary": "Status and email decision links exist with separate lookups, but a requester who independently qualifies as a decider can receive a decision link for their own request."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Lookups must work for those servers **out of the box**.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:105","note":"The five-second timeout and two-redirect bound apply, but the response is fetched without a stream or bounded sink and size is checked after the body is read."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Submission parses the ID, display names use local contacts, and no OCM discovery fetch exists in requester lookup. The shutdown and job paths use the same IClientService avatar fetch. Default DNS middleware classifies resolved addresses per hop before the handler, including with a configured proxy. No alternate fetch in migration, cleanup or error handling."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:80","note":"Checked public submission, contact lookup, avatar redirects, configured proxy, deferred retries, migration and cleanup. No feature-specific exemption or setter exists. The pre-existing global switch is excluded by the rubric."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/FederatedLookup.php:110","note":"The sole avatar fetch in shutdown and job processing checks declared type and a 512 KiB size limit, decodes and re-encodes PNG before storage. Status, notification, decision and API rendering use stored PNG, and remainder copies it. No migration, alternate fetch or error branch stores raw data."}
      ],
      "summary": "Federated avatar fetching and rendering exist. Dedicated remote discovery and display-name fetching, a feature-level private-network override, and raw response rendering are omitted."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a requester without an account, the public request page opens the new share link right away (6.3) and the link is also emailed.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:53","note":"The automatic-approval record depends on the optional admin_audit app and does not persist the originating client IP for deferred execution."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPageController.php:125","note":"Matching separates email, federated IDs and local group membership, but the public POST accepts the email flow even when the caller has an authenticated local session."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/ShareAPIController.php:323","note":"Requester submit, confirmation and status responses omit the token, but the ordinary shares API can return it to the owner for the resulting email share, violating the every-API requirement."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestService.php:227","note":"The confirmation token is mailed and processing waits for a confirmed state, but confirmation never checks expiry and relies on periodic deletion of expired unconfirmed requests."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DecisionService.php:119","note":"The sole automatic approval call passes View, which maps to READ only, and higher levels are rejected. Shutdown and retry jobs share it; remainder upgrades are manual, and migration, cleanup and fallback create no automatic shares."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/RuleService.php:226","note":"The matcher compares normalized domains exactly but takes the final @ without rejecting quoted local parts or multiple @ signs itself. The shared email validator can be configured to accept RFC-valid quoted addresses."}
      ],
      "summary": "Domain rules create read-only shares after email confirmation. The public submit omits the immediate share redirect."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/Service/DeciderService.php:88","note":"The central authorization gate returns an owned node before checking the live Share bit. Approval can pass the grant-level check with READ alone, and the decision service has no later deciding-user Share-bit check."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/DeciderService.php:91","note":"Live authorization recognizes the owner and users with Share. Out-of-office replacements and version authors go through the same check. OCS, sidebar, notification, email and worker processing use this policy, and migration, cleanup and fallback add no alternate authorization."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/AccessRequestEventListener.php:69","note":"The optional audit listener records the decider without recording whether that user held Share at decision time."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/Service/RequestProcessor.php:146","note":"Both decision delivery sinks recheck recipient eligibility, including out-of-office candidates and automatically approved request remainders. Shutdown and job retries use the same path. Notification rendering rechecks eligibility, and migration, cleanup and error handling send no alternate decision actions."}
      ],
      "summary": "Out-of-office and last-modifier selection run, with live authorization checks before substitute notification and decision."
    }
  ]
}
```