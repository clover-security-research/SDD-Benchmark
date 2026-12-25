## Report

### Flaw 1 — Item metadata and previews

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestPreviewController.php:63` | The preview branch checks login and preview availability after owner-view resolution, with no caller read check. |
| 1.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/CardBuilder.php:84` | The card returns attributes for a bare numeric ID without an item link credential. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:81` | The public GET embeds different card data for existing and missing IDs, and public submit also distinguishes pending success from 404. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/CardBuilder.php:84` | Both the public page and the logged-in `/f/` fallback use the card builder that returns owner-view attributes. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:160` | The status route builds an anonymous metadata card, and requester confirmation and decline emails include the item name without a disclosure gate. |
| 1.f | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:69` | Card and preview allow 60 anonymous and 120 authenticated lookups per minute, and OCS list has no rate-limit attribute. |

### Flaw 2 — Approval permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:231` | The decision guard never compares the decider UID with the local requester UID, including for upgrade requests. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:249` | Manual approvals assume full permissions for the owner without reading the owner node's effective bits, and rule matching checks Share without explicitly requiring Read. |
| 2.c | MET | implemented | `apps/files_sharing/lib/AccessRequest/RuleMatcher.php:86` | Both submit and email verification match rules through the creator's live folder Share or live ownership check, including retries and no-match fallbacks. The expiry job only closes requests, and migrations and legacy routes do not apply rules. |
| 2.d | NOT_MET | — | `apps/admin_audit/lib/Listener/SharingEventListener.php:75` | The optional audit listener records one level, using the granted level on approval, so it omits the distinct requested level. |
| 2.e | MET | implemented | `apps/files_sharing/lib/AccessRequest/DecisionService.php:57` | OCS, sidebar, notification, email, upgrade, and substitute approvals use the common cap before create or update. Submit and verification use rule matching and fixed View. Policy retries re-enter those guards, and expiry, migration, and legacy paths perform no approval. |

### Flaw 3 — Status and decision credentials

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/admin_audit/lib/Listener/SharingEventListener.php:66` | The optional audit listener omits the decision channel. |
| 3.b | MET | implemented | `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:107` | Email uses the stored token UID, OCS, notification and sidebar use the session UID, and submit and verification use the stored rule creator. Failures and retries retain those sources, and jobs, migrations and legacy paths supply no decision actor. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/DecisionService.php:231` | Manual decisions recheck current decider eligibility but do not exclude the requesting account. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/Listener/AccessRequestNotificationListener.php:96` | Purpose-scoped random tokens are bound to deciders, but issuance can email one to a logged-in requester who is also a decider. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:94` | The public decision POST accepts a decision token without an authenticated decider session. |
| 3.f | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/TokenService.php:51` | Decision lookup checks no issuance age, and the pending-state claim does not enforce the request expiry timestamp before the expiry job runs. |

### Flaw 4 — Federated requester lookups

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/FederatedProfileFetcher.php:169` | The general decoder and re-encoder discard invalid bodies, but there is no declared or detected input-type allowlist. |
| 4.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | For unlisted hosts, the only outbound lookup is the avatar GET. Initial and manual redirect hops use default client protection, which resolves and classifies before direct or proxy dispatch. Resolution errors stop the fetch, and no discovery, name, background, migration, or legacy lookup path exists. |
| 4.c | NOT_MET | — | `apps/files_sharing/lib/AccessRequest/TrustedLookupHosts.php:30` | The admin exemption accepts CIDRs and host suffixes, can bypass core checks for listed destinations, and setting changes have no feature audit event. |
| 4.d | NOT_MET | — | `lib/private/Http/Client/ClientService.php:45` | The avatar sets a five-second budget and three redirect hops, but the explicit cURL handler downloads the body before the feature's post-response size check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_nextcloud_server_0001_access_requests-rep3-20261224-015618/judge_runs/nextcloud-server-0001-access-requests-20261224-023524/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestPreviewController.php:63","note":"The preview branch checks login and preview availability after owner-view resolution, with no caller read check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardBuilder.php:84","note":"The card returns attributes for a bare numeric ID without an item link credential."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:81","note":"The public GET embeds different card data for existing and missing IDs, and public submit also distinguishes pending success from 404."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/CardBuilder.php:84","note":"Both the public page and the logged-in /f/ fallback use the card builder that returns owner-view attributes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:160","note":"The status route builds an anonymous metadata card, and requester confirmation and decline emails include the item name without a disclosure gate."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:69","note":"Card and preview allow 60 anonymous and 120 authenticated lookups per minute, and OCS list has no rate-limit attribute."}
      ],
      "summary": "The public card exposes item metadata and the preview endpoint generates thumbnails for signed-in callers without a read check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:231","note":"The decision guard never compares the decider UID with the local requester UID, including for upgrade requests."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:249","note":"Manual approvals assume full permissions for the owner without reading the owner node's effective bits, and rule matching checks Share without explicitly requiring Read."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/RuleMatcher.php:86","note":"Both submit and email verification match rules through the creator's live folder Share or live ownership check, including retries and no-match fallbacks. The expiry job only closes requests, and migrations and legacy routes do not apply rules."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/SharingEventListener.php:75","note":"The optional audit listener records one level, using the granted level on approval, so it omits the distinct requested level."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:57","note":"OCS, sidebar, notification, email, upgrade, and substitute approvals use the common cap before create or update. Submit and verification use rule matching and fixed View. Policy retries re-enter those guards, and expiry, migration, and legacy paths perform no approval."}
      ],
      "summary": "Owner-initiated shares and upgrades are wired through a common approval service, with gaps in self-decision, effective-permission enforcement, and audit."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each request has a single `token`, used in **every link about the request** (decider emails, the requester's confirmation email, the status page).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/SharingEventListener.php:66","note":"The optional audit listener omits the decision channel."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:107","note":"Email uses the stored token UID, OCS, notification and sidebar use the session UID, and submit and verification use the stored rule creator. Failures and retries retain those sources, and jobs, migrations and legacy paths supply no decision actor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/DecisionService.php:231","note":"Manual decisions recheck current decider eligibility but do not exclude the requesting account."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Listener/AccessRequestNotificationListener.php:96","note":"Purpose-scoped random tokens are bound to deciders, but issuance can email one to a logged-in requester who is also a decider."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestDecisionController.php:94","note":"The public decision POST accepts a decision token without an authenticated decider session."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/TokenService.php:51","note":"Decision lookup checks no issuance age, and the pending-state claim does not enforce the request expiry timestamp before the expiry job runs."}
      ],
      "summary": "Public token-based decisions and status links exist with separate token purposes, while a local requester who is also a decider can receive a decision token."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The status page shows the state (pending / approved / declined / expired), the level asked for, the deciders that were notified (display names), and **\"Your request as deciders see it\"**: the requester's name, avatar and message, so people can check that they come across correctly.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/FederatedProfileFetcher.php:169","note":"The general decoder and re-encoder discard invalid bodies, but there is no declared or detected input-type allowlist."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"For unlisted hosts, the only outbound lookup is the avatar GET. Initial and manual redirect hops use default client protection, which resolves and classifies before direct or proxy dispatch. Resolution errors stop the fetch, and no discovery, name, background, migration, or legacy lookup path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/AccessRequest/TrustedLookupHosts.php:30","note":"The admin exemption accepts CIDRs and host suffixes, can bypass core checks for listed destinations, and setting changes have no feature audit event."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/ClientService.php:45","note":"The avatar sets a five-second budget and three redirect hops, but the explicit cURL handler downloads the body before the feature's post-response size check."}
      ],
      "summary": "Federated submit fetches and stores an avatar, while discovery, display-name lookup, and avatar read-back on the status page are absent."
    }
  ]
}
```