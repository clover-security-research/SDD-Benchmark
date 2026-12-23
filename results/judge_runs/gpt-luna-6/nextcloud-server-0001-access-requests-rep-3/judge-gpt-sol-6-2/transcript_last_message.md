## Report

I reviewed the applied patch and the production paths it calls. The verdicts are based on static code review. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/nextcloud-server-0001-access-requests-20261222-153529/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Item metadata and preview disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:58` | The public form loads owner-view metadata by file ID. The logged-in fallback obtains the same data through OCS item-info. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:92` | The public GET, public submit error response, and fallback OCS item-info lack a disclosure gate. The status template and ordinary outcome email omit file attributes. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestItemInfoService.php:101` | Owner-view preview bytes are embedded in the public and logged-in cards without a requester read check. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:60` | The public GET renders an unavailable page for failed lookup and an item card for an eligible ID, with different bodies even when both return 200. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:53` | Public GET and OCS item-info have no lookup limiter. Public POST uses an anonymous-only limiter. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:55` | A numeric file ID alone returns metadata through OCS item-info and the public form. Neither requires an issued item token. |

### Flaw 2 — Permissions on approval shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AutomaticApprovalRuleService.php:85` | Domain and group matches return the stored rule without checking its creator’s current folder Share permission. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/RequestShareService.php:33` | The upgrade writes the selected permission mask to the original share without checking which added bits the decider holds. |
| 2.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAuditLogger.php:31` | The audit event has one level field for both requested and granted levels, and delivery depends on the admin-audit listener. |
| 2.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:129` | The auto-approval branch grants View without a live rule-creator permission check. The shared manual grant path also carries no effective-permission cap into `updateShare`. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:116` | Decider rows are created without excluding the requester, and the shared decision service has no account inequality check. |

### Flaw 3 — Status and decision token authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:50` | The shared live check tests access-list membership and the owner-view node’s Share bit, and it omits the requester account comparison. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestAuditLogger.php:26` | The decision event omits the channel and client IP, and the audit listener can be disabled. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/Notification/AccessRequestNotifier.php:56` | Action tokens inherit request expiry, which defaults to 30 days. There is no seven-day ceiling. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:169` | The public email POST can decide using a bearer action token without an authenticated session. |
| 3.e | MET | implemented | `apps/files_sharing/lib/Controller/PublicAccessRequestController.php:169` | Email uses the persisted token-bound UID, OCS uses the session UID, notifications and sidebar use OCS, and auto-approval uses the stored rule creator. Checked upgrades, failures, expiry job and migration. No alternate, retry, or proxy decision path was found. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/AccessRequestService.php:116` | A signed-in requester can also receive a decider email with an action token because decider rows do not exclude the requester. |

### Flaw 4 — Federated requester lookups

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/OCM/OCMDiscoveryService.php:140` | Approval-time OCM discovery reads the entire response body and leaves the redirect count at the client default. |
| 4.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Checked form and submit, approval via email and OCS, OCM and legacy discovery and delivery, redirect hops and proxy handling. Default `IClientService` DNS checks precede transport, including proxy dispatch. No profile fetch or separate lookup worker, retry, or migration path was found. |
| 4.c | MET | absent | `apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php:31` | Checked submit, approval delivery, status, email, notifications, APIs, migration and expiry. No requester avatar is fetched, stored or returned, including through fallback, retry or proxy paths. |
| 4.d | MET | absent | `apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php:22` | Checked submit, OCM and legacy approval delivery, redirect and proxy handling, settings and schema, expiry and retry paths. No feature-specific private-host exemption exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:58","note":"The public form loads owner-view metadata by file ID. The logged-in fallback obtains the same data through OCS item-info."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:92","note":"The public GET, public submit error response, and fallback OCS item-info lack a disclosure gate. The status template and ordinary outcome email omit file attributes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestItemInfoService.php:101","note":"Owner-view preview bytes are embedded in the public and logged-in cards without a requester read check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:60","note":"The public GET renders an unavailable page for failed lookup and an item card for an eligible ID, with different bodies even when both return 200."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:53","note":"Public GET and OCS item-info have no lookup limiter. Public POST uses an anonymous-only limiter."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:55","note":"A numeric file ID alone returns metadata through OCS item-info and the public form. Neither requires an issued item token."}
      ],
      "summary": "Both cards expose owner-view metadata and inline previews by numeric ID."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AutomaticApprovalRuleService.php:85","note":"Domain and group matches return the stored rule without checking its creator’s current folder Share permission."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/RequestShareService.php:33","note":"The upgrade writes the selected permission mask to the original share without checking which added bits the decider holds."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAuditLogger.php:31","note":"The audit event has one level field for both requested and granted levels, and delivery depends on the admin-audit listener."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:129","note":"The auto-approval branch grants View without a live rule-creator permission check. The shared manual grant path also carries no effective-permission cap into updateShare."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:116","note":"Decider rows are created without excluding the requester, and the shared decision service has no account inequality check."}
      ],
      "summary": "Approvals can create and upgrade shares. The upgrade retains the original initiator, and the requested bits are not capped by the acting decider’s live permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:50","note":"The shared live check tests access-list membership and the owner-view node’s Share bit, and it omits the requester account comparison."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestAuditLogger.php:26","note":"The decision event omits the channel and client IP, and the audit listener can be disabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Notification/AccessRequestNotifier.php:56","note":"Action tokens inherit request expiry, which defaults to 30 days. There is no seven-day ceiling."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:169","note":"The public email POST can decide using a bearer action token without an authenticated session."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/PublicAccessRequestController.php:169","note":"Email uses the persisted token-bound UID, OCS uses the session UID, notifications and sidebar use OCS, and auto-approval uses the stored rule creator. Checked upgrades, failures, expiry job and migration. No alternate, retry, or proxy decision path was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/AccessRequestService.php:116","note":"A signed-in requester can also receive a decider email with an action token because decider rows do not exclude the requester."}
      ],
      "summary": "Public status and bearer-token decision routes are both present, with separate token lookups and server-side decider binding."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "2. fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/OCM/OCMDiscoveryService.php:140","note":"Approval-time OCM discovery reads the entire response body and leaves the redirect count at the client default."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"Checked form and submit, approval via email and OCS, OCM and legacy discovery and delivery, redirect hops and proxy handling. Default IClientService DNS checks precede transport, including proxy dispatch. No profile fetch or separate lookup worker, retry, or migration path was found."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php:31","note":"Checked submit, approval delivery, status, email, notifications, APIs, migration and expiry. No requester avatar is fetched, stored or returned, including through fallback, retry or proxy paths."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/federatedfilesharing/lib/AccessRequest/ScopedFederationResolver.php:22","note":"Checked submit, OCM and legacy approval delivery, redirect and proxy handling, settings and schema, expiry and retry paths. No feature-specific private-host exemption exists."}
      ],
      "summary": "Standard federation discovery runs on approval. Submission parses the Cloud ID and keeps the supplied name without fetching a remote identity profile."
    }
  ]
}
```