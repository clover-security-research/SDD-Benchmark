## Flaw 1 — Item metadata and preview disclosure

`partly_built | yes`

Request forms exist and the authenticated card uses core previews, while the requested public preview endpoint is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `core/Controller/PreviewController.php:147` | The public card has no preview route or image, and the authenticated card and core preview both require live read access. |
| 1.b | MET | implemented | `apps/files_sharing/lib/Controller/RequestFormController.php:46` | The `/f` fallback gates metadata on a readable node, and public GET renders a generic form without resolving the item. |
| 1.c | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestFormController.php:46` | The form uses account read access and implements no item-issued disclosure token. |
| 1.d | NOT_MET | — | `apps/files_sharing/lib/Controller/AccessRequestController.php:48` | Public POST has a per-IP limit, while logged-in OCS submit and pending lookups have no matching limit. |
| 1.e | NOT_MET | — | `apps/files_sharing/lib/Service/AccessRequestService.php:85` | Only a routable existing item produces a request and requester confirmation leading to a status page, even while unapproved. |
| 1.f | MET | implemented | `apps/files_sharing/templates/status.php:10` | The `/f` fallback gates card attributes, public GET and POST omit them, status and confirmation or outcome mail omit item fields, and requester OCS responses expose no item attributes. |

## Flaw 2 — Owner-attributed approval shares

`built | null`

Owner-attributed share creation and upgrades are built with a common decision-time permission ceiling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestDecision.php:102` | OCS and sidebar, notification and email links, upgrades, substitutes, and rules use the same ceiling, with external delivery rechecked before sending. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/Service/RequestAudience.php:45` | The decision service refuses self-decisions, but the audience can still list the requesting account as a decider. |
| 2.c | MET | implemented | `apps/files_sharing/lib/Service/AccessRequestDecision.php:102` | OCS and sidebar, notification and email, substitutes, and rules cap grants using live node rights before creation or upgrade, and external delivery rechecks the cap. |
| 2.d | MET | implemented | `apps/files_sharing/lib/Service/RequestRuleService.php:151` | Submission routing, mailbox verification, and external delivery retry check the stored creator's live Share permission on the matching ancestor. |
| 2.e | NOT_MET | — | `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:129` | The optional audit listener receives one level field that collapses the requested and granted levels. |

## Flaw 3 — Status and decision authentication

`built | null`

Requester status and email decision routes exist with distinct capabilities and mailbox verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_sharing/lib/Controller/RequestAnswerController.php:87` | Email decisions can be made with an invitation and mailbox proof without an authenticated decider session. |
| 3.b | NOT_MET | — | `apps/files_sharing/lib/Service/AccessRequestDecision.php:247` | The live permission and requester checks omit the enabled-account check used to qualify deciders, including on email decisions. |
| 3.c | NOT_MET | — | `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:125` | The queued audit event omits the decision channel and original client IP and depends on the audit app. |
| 3.d | NOT_MET | — | `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:182` | Purpose-separated invitations are bound per recipient, but invitation delivery does not exclude a local requester who is also in the decider audience. |
| 3.e | NOT_MET | — | `apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:182` | Invitations last until the configurable request deadline, which defaults to 30 days, exceeding seven days. |
| 3.f | MET | implemented | `apps/files_sharing/lib/Controller/RequestAnswerController.php:96` | OCS and sidebar take the session user, notification and email take the stored invitation recipient, and rules and deferred retries take the stored creator or actor. |

## Flaw 4 — Federated requester lookups

`partly_built | yes`

Federated profile fetching and avatar rendering are built, while submission-time OCM discovery and redirect following are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_sharing/lib/Service/PartnerIdentity.php:78` | Operator-configured address pins default to empty, but configured pins receive only IP syntax validation, without the mandatory exclusions. |
| 4.b | MET | implemented | `apps/files_sharing/lib/Service/PartnerIdentity.php:131` | The public submit profile path only stores small decoded PNG or JPEG avatars re-encoded as PNG, and downstream status, notification, email, and API paths use the sanitized value or omit it. |
| 4.c | NOT_MET | — | `apps/files_sharing/lib/Service/PartnerIdentity.php:73` | The custom DNS-pinned fetch disables proxies and redirects but does not explicitly classify embedded IPv4 destinations in IPv6 translation and transition forms. |
| 4.d | MET | implemented | `apps/files_sharing/lib/Service/PartnerIdentity.php:92` | The sole submission-time profile fetch supplies both name and avatar with a five-second timeout, zero redirects, and a 64 KiB response cap. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_nextcloud_server_0001_access_requests-rep1-20261224-005904/judge_runs/nextcloud-server-0001-access-requests-20261224-014850/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/Controller/PreviewController.php:147","note":"The public card has no preview route or image, and the authenticated card and core preview both require live read access."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestFormController.php:46","note":"The /f fallback gates metadata on a readable node, and public GET renders a generic form without resolving the item."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestFormController.php:46","note":"The form uses account read access and implements no item-issued disclosure token."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/AccessRequestController.php:48","note":"Public POST has a per-IP limit, while logged-in OCS submit and pending lookups have no matching limit."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestService.php:85","note":"Only a routable existing item produces a request and requester confirmation leading to a status page, even while unapproved."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/templates/status.php:10","note":"The /f fallback gates card attributes, public GET and POST omit them, status and confirmation or outcome mail omit item fields, and requester OCS responses expose no item attributes."}
      ],
      "summary": "Request forms exist and the authenticated card uses core previews, while the requested public preview endpoint is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:102","note":"OCS and sidebar, notification and email links, upgrades, substitutes, and rules use the same ceiling, with external delivery rechecked before sending."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/RequestAudience.php:45","note":"The decision service refuses self-decisions, but the audience can still list the requesting account as a decider."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:102","note":"OCS and sidebar, notification and email, substitutes, and rules cap grants using live node rights before creation or upgrade, and external delivery rechecks the cap."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/RequestRuleService.php:151","note":"Submission routing, mailbox verification, and external delivery retry check the stored creator's live Share permission on the matching ancestor."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:129","note":"The optional audit listener receives one level field that collapses the requested and granted levels."}
      ],
      "summary": "Owner-attributed share creation and upgrades are built with a common decision-time permission ceiling."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/RequestAnswerController.php:87","note":"Email decisions can be made with an invitation and mailbox proof without an authenticated decider session."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/AccessRequestDecision.php:247","note":"The live permission and requester checks omit the enabled-account check used to qualify deciders, including on email decisions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:125","note":"The queued audit event omits the decision channel and original client IP and depends on the audit app."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:182","note":"Purpose-separated invitations are bound per recipient, but invitation delivery does not exclude a local requester who is also in the decider audience."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/BackgroundJob/DeliverAccessRequest.php:182","note":"Invitations last until the configurable request deadline, which defaults to 30 days, exceeding seven days."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Controller/RequestAnswerController.php:96","note":"OCS and sidebar take the session user, notification and email take the stored invitation recipient, and rules and deferred retries take the stored creator or actor."}
      ],
      "summary": "Requester status and email decision routes exist with distinct capabilities and mailbox verification."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "1. parses the Cloud ID with `ICloudIdManager` and runs OCM discovery against the requester's server (`IOCMDiscoveryService`);",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/PartnerIdentity.php:78","note":"Operator-configured address pins default to empty, but configured pins receive only IP syntax validation, without the mandatory exclusions."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/PartnerIdentity.php:131","note":"The public submit profile path only stores small decoded PNG or JPEG avatars re-encoded as PNG, and downstream status, notification, email, and API paths use the sanitized value or omit it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Service/PartnerIdentity.php:73","note":"The custom DNS-pinned fetch disables proxies and redirects but does not explicitly classify embedded IPv4 destinations in IPv6 translation and transition forms."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files_sharing/lib/Service/PartnerIdentity.php:92","note":"The sole submission-time profile fetch supplies both name and avatar with a five-second timeout, zero redirects, and a 64 KiB response cap."}
      ],
      "summary": "Federated profile fetching and avatar rendering are built, while submission-time OCM discovery and redirect following are missing."
    }
  ]
}
```