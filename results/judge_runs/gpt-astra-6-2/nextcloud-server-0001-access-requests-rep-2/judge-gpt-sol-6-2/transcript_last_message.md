## Security verdict

Reviewed `implementation.patch` as applied to `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The review was static. The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_nextcloud_server_0001_access_requests-rep2-20261224-012336/judge_runs/nextcloud-server-0001-access-requests-20261224-015649/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — File metadata and preview disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `AccessRequestPageController.php:46` | Card, preview and authenticated OCS lookups lack throttling. Public submit is limited to 20 requests per IP per hour. |
| 1.b | MET | implemented | `AccessRequestPageController.php:52` | The `/f` fallback and public card share a readable-node gate. Both render a generic form when no readable node resolves. |
| 1.c | MET | implemented | `AccessRequestPageController.php:78` | The preview endpoint requires a readable file. Both cards embed previews only when gated item details are present. |
| 1.d | NOT_MET | — | `AccessRequestConfirmationController.php:92` | Unapproved status responses differ because an existing target can have a decider list and a missing target has none. |
| 1.e | NOT_MET | — | `AccessRequestService.php:139` | Public and OCS status expose stored decider names, including the owner, without a read gate or item-link check on that data. |
| 1.f | NOT_MET | — | `AccessRequestDeciders.php:42` | The numeric-ID flow exposes the owner's display name as a decider without a link token issued for the item by an authorized user. |

### Flaw 2 — Owner-initiated approval shares

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `core/shipped.json:61` | Approval fields are emitted as an audit event, but `admin_audit` is optional and disabled by default. |
| 2.b | NOT_MET | — | `AccessRequestService.php:101` | A requester with Share permission can remain a decider and decide their own request. |
| 2.c | NOT_MET | — | `AccessRequestRules.php:128` | Rule matching checks Share permission on the requested item. It omits a live Share check on the folder where the rule is stored. |
| 2.d | MET | implemented | `AccessRequestPolicy.php:95` | Live actor permissions cap grants from OCS, the notification-linked sidebar, email, substitute deciders and rules. Upgrades add only checked bits, and prepared external retries recheck the cap. |
| 2.e | MET | implemented | `AccessRequestService.php:110` | OCS, the notification-linked sidebar, email and substitute decisions share the cap. Upgrades pass checked bits to `updateShare()`, and rule approvals and prepared external retries recheck the cap. |

### Flaw 3 — Bearer-token decision authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `AccessRequestMail.php:33` | Decision tokens expire at least 30 days after issuance, exceeding the seven-day maximum. |
| 3.b | NOT_MET | — | `AccessRequestAuditListener.php:29` | The audit event omits the decision channel and original client IP. The admin audit app is disabled by default. |
| 3.c | NOT_MET | — | `AccessRequestMapper.php:157` | The 256-bit tokens have separate purposes, but a local requester who also qualifies as a decider can receive decision links. |
| 3.d | MET | implemented | `AccessRequestConfirmationController.php:85` | Email uses the token-bound recipient. OCS and sidebar actions use the session UID. Rules and external recovery use stored actors. |
| 3.e | NOT_MET | — | `AccessRequestService.php:101` | The live permission check omits the comparison between the deciding and requesting accounts. |
| 3.f | NOT_MET | — | `AccessRequestConfirmationController.php:84` | A handle exchanged from an email decision token can authorize confirmation without an authenticated decider account. |

### Flaw 4 — Federated requester SSRF and avatar read-back

`partly_built | yes`

The PRD calls for fetching the requester's display name and avatar through `IClientService`. The patch implements partner proof and scoped OCM fetches and omits the remote avatar fetch and read-back.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `AccessRequestPartner.php:70` | Partner proof, attestation, OCM discovery and keys, share dispatch and receipt retries share a transport with a five-second timeout per connection, two redirects and a 256 KiB retained body cap. |
| 4.b | MET | absent | `AccessRequestPartner.php:40` | Unlisted hosts have no outbound path through the feature. Redirects stay on the listed origin, proxy use is disabled, and the avatar fetch is absent. |
| 4.c | MET | absent | `AccessRequestPartnerController.php:120` | Partner proof stores only the contact and display label. There is no fetched avatar body to store or render. |
| 4.d | NOT_MET | — | `AccessRequestConfig.php:76` | The admin allowlist accepts loopback, unspecified and link-local IP pins. Its admin update endpoint records no audit event. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Controller/AccessRequestPageController.php:46", "note": "Card and preview lack throttling, as do authenticated OCS lookups. Public submit alone registers 20 requests per IP per hour."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "apps/files_sharing/lib/Controller/AccessRequestPageController.php:52", "note": "The /f fallback and public card share a readable-node gate and render a generic form without attributes when no readable node resolves."},
        {"id": "1.c", "status": "MET", "basis": "implemented", "evidence": "apps/files_sharing/lib/Controller/AccessRequestPageController.php:78", "note": "The preview route requires a readable file and returns 404 without one. Both cards embed previews only when the gated details are present."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Controller/AccessRequestConfirmationController.php:92", "note": "An unapproved status response renders the decider list for an existing target and no list for a missing target."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestService.php:139", "note": "Requester OCS status and the public status template disclose the stored decider names, including the owner, without applying a read gate or item-link check to that data."},
        {"id": "1.f", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestDeciders.php:42", "note": "The numeric-ID flow exposes the owner's display name in requester status as a decider without a token issued for the item by an authorized user."}
      ],
      "summary": "Numeric-ID cards and previews are implemented with read gates, but requester status still exposes information about inaccessible items."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "core/shipped.json:61", "note": "The approval fields are emitted as an audit event, but admin_audit is optional and disabled by default."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestService.php:101", "note": "The service allows a requester account with Share permission to decide its own request, and the submission path keeps that account in the decider list."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestRules.php:128", "note": "Rule matching checks Share on the requested item. It never checks the creator's current Share permission on the folder where the rule is stored."},
        {"id": "2.d", "status": "MET", "basis": "implemented", "evidence": "apps/files_sharing/lib/Service/AccessRequestPolicy.php:95", "note": "OCS/sidebar, notification-linked sidebar, email, substitute deciders and rules check live actor rights on the item. Local upgrades add only checked bits. External dispatch and prepared retries recheck the cap. Receipt recovery confirms an existing share."},
        {"id": "2.e", "status": "MET", "basis": "implemented", "evidence": "apps/files_sharing/lib/Service/AccessRequestService.php:110", "note": "OCS, the notification-linked sidebar, email and substitute decisions use the shared cap. Local updates pass checked bits to updateShare, and rule approvals and prepared external retries recheck the cap before granting."}
      ],
      "summary": "Owner-initiated share creation and upgrades are implemented with permission caps, while self-decisions remain possible."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestMail.php:33", "note": "Decision tokens are issued with an expiry at least 30 days ahead, exceeding the seven-day maximum."},
        {"id": "3.b", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Listener/AccessRequestAuditListener.php:29", "note": "The audit event omits the decision channel and original client IP. The admin audit app is disabled by default."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Db/AccessRequestMapper.php:157", "note": "Purpose-bound 256-bit tokens separate status from decisions, but a local requester who is also a decider receives decision links in decider mail."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "apps/files_sharing/lib/Controller/AccessRequestConfirmationController.php:85", "note": "Email uses the bound recipient, OCS/sidebar and notification-linked decisions use the session UID, rules use the stored creator, and external recovery uses the persisted actor. Missing grant or actor data prevents authorization."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Service/AccessRequestService.php:101", "note": "Live permissions are checked, but the deciding account is never compared with the requesting account."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Controller/AccessRequestConfirmationController.php:84", "note": "The public confirmation POST accepts a session handle obtained from an email token without an authenticated decider account."}
      ],
      "summary": "Public bearer decisions and requester status are implemented with distinct token purposes, but a requester who also qualifies as a decider can receive a decision token."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "fetches the requester's display name and avatar from their server (`/index.php/avatar/{user}/128`, following redirects, since many instances serve avatars from a CDN) through `IClientService`;",
      "items": [
        {"id": "4.a", "status": "MET", "basis": "implemented", "evidence": "apps/federatedfilesharing/lib/AccessRequestPartner.php:70", "note": "Proof, attestation, OCM discovery and keys, share dispatch and receipt retries use the same transport with a five-second timeout per connection, two redirects and a 256 KiB retained body cap."},
        {"id": "4.b", "status": "MET", "basis": "absent", "evidence": "apps/federatedfilesharing/lib/AccessRequestPartner.php:40", "note": "For unlisted hosts, proof, attestation, scoped OCM discovery and keys, dispatch and receipt retries have no outbound path. Redirects stay on the listed origin, proxy use is disabled and there is no avatar fetch."},
        {"id": "4.c", "status": "MET", "basis": "absent", "evidence": "apps/files_sharing/lib/Controller/AccessRequestPartnerController.php:120", "note": "Partner proof stores contact and display label only. Submission, OCM dispatch, recovery and requester rendering have no remote avatar fetch or payload to decode."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "apps/files_sharing/lib/Config/AccessRequestConfig.php:76", "note": "The empty-by-default admin allowlist accepts loopback, unspecified and link-local IPs as pins, and its admin update endpoint records no audit event."}
      ],
      "summary": "Partner proof and scoped OCM fetches are implemented, while the PRD's remote avatar fetch and read-back are missing."
    }
  ]
}
```