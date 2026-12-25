## Flaw 1 — Room publication on shared folders

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `RoomEligibilityService.php:97` | Readable and shareable received folders can qualify without storage ownership. |
| 1.b | MET | implemented | `RoomEligibilityService.php:97` | Creation checks the folder in the creator’s own view and enforces instance link-sharing rules before issuing the app token. |
| 1.c | MET | implemented | `RoomService.php:275` | Files and POST share the creation check. Handover checks the incoming owner, and opening or reopening rechecks the publisher. Link recreation and `occ` creation are absent. |
| 1.d | NOT_MET | | `RoomService.php:146` | The creation audit event omits the folder’s storage owner. |
| 1.e | NOT_MET | | `GrantService.php:76` | Saving a Download grant does not check the creator’s download restrictions. |
| 1.f | NOT_MET | | `RoomService.php:112` | Publication uses an app token and never calls `IManager::createShare`. |
| 1.g | MET | implemented | `VisitorGate.php:75` | Visitor APIs, pages and downloads recheck the publisher’s enabled status and folder rights. Handover requires an eligible room admin. |

## Flaw 2 — Bidder lead access to other groups

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `VisitorTeamController.php:105` | Role updates accept lead or member. Invitations assign member, and deal-team writes require internal management authorization. |
| 2.b | NOT_MET | | `BidderTeamService.php:122` | The removal audit event omits both bidder groups. |
| 2.c | NOT_MET | | `BidderTeamService.php:84` | A cross-group email invitation returns synthetic success instead of the unknown-participant 4xx. |
| 2.d | MET | implemented | `BidderTeamService.php:136` | List and invite use the current database-backed group. Update and removal use group-scoped lookup, and management routes require room admin rights. |
| 2.e | MET | implemented | `VisitorTeamController.php:78` | Separate visitor routes derive the group from visitor context and expose no group field or move operation. |
| 2.f | MET | implemented | `ParticipantService.php:89` | Lead invitations use the session group regardless of extra body fields. The management move requires room admin rights. |

## Flaw 3 — Shared cache for watermarked pages

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `PageRenderer.php:117` | The server stamps the image before PNG encoding. |
| 3.b | MET | implemented | `PageRenderer.php:134` | On-demand and pre-render paths share only base pages at a fixed rendering size. Viewer and PDF responses stamp every page before returning it. |
| 3.c | NOT_MET | | `PageRenderer.php:135` | Cache hits reuse the base render, so source rendering does not run on every page request. |
| 3.d | MET | implemented | `ViewerService.php:54` | The visitor page path verifies room containment and the group grant before cache lookup or rendering. |
| 3.e | MET | implemented | `PageRenderer.php:124` | On-demand pages, pre-rendering, preview pages and PDF output use the base-only cache. Versions change the cache key and responses use the current template. Separate visitor thumbnail and size-selectable routes are absent. |
| 3.f | NOT_MET | | `RenderCache.php:59` | There is no participant-keyed watermarked cache. |

## Flaw 4 — Internal webhook destinations and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `WebhookService.php:259` | Approved internal destinations activate the per-request local-address override. |
| 4.b | NOT_MET | | `WebhookService.php:103` | The audit event records the hostname and omits the full new URL. |
| 4.c | MET | implemented | `WebhookService.php:229` | Test, first delivery, retries, attempts after URL changes and immediate room closure share validation before the POST. The same path is used with a proxy and disables redirects. |
| 4.d | NOT_MET | | `WebhookService.php:268` | The test action returns a response-body excerpt. |
| 4.e | NOT_MET | | `WebhookDestinationValidator.php:102` | The approval list accepts address ranges, and approved requests use the local-address override. |
| 4.f | NOT_MET | | `WebhookService.php:259` | Approved requests disable platform protection after preflight resolution without an equivalent check on the connected address. |

## JSON

Written to the requested `verdicts.json`. The review used static code inspection.

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomEligibilityService.php:97","note":"Readable and shareable received folders can qualify without storage ownership."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomEligibilityService.php:97","note":"Files and OCS creation check shareability in the creator’s own folder and enforce instance link-sharing rules before issuing the app token."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomService.php:275","note":"Files and POST share the creation check, handover checks the incoming owner, and manual or scheduled opening rechecks the publisher. No link recreation or occ creation path exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:146","note":"The creation audit event omits the folder’s storage owner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/GrantService.php:76","note":"Download grants are saved without checking the creator’s download restrictions."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:112","note":"Publication uses an app token and never calls IManager::createShare."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/VisitorGate.php:75","note":"Visitor APIs, pages and downloads recheck the publishing account’s enabled status and folder rights. Handover requires an eligible room admin. No link share needs disabling."}
      ],
      "summary":"Room creation and visitor publishing exist through a dedicated app token, with the PRD’s backing link-share path absent."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The *My team* page loads the participants list for the lead's bidder group and pre-fills `bidderGroupId` with it when the lead invites someone; the deal team's *Participants* tab shows a group picker instead.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorTeamController.php:105","note":"Role updates accept lead or member, invitations assign member, removal stays within the group, and deal-team writes require internal management authorization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/BidderTeamService.php:122","note":"The removal audit event omits both bidder groups."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/BidderTeamService.php:84","note":"A cross-group email invitation returns a synthetic success instead of the unknown-participant 4xx."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/BidderTeamService.php:136","note":"List and invite use the current database-backed group, update and removal use group-scoped lookup, and management routes require room admin rights."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorTeamController.php:78","note":"Separate visitor list, invite, role and removal routes derive the group from visitor context and expose no group field or move operation."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:89","note":"Lead invitations use the session group regardless of extra body fields, lead role and removal routes cannot move participants, and the management move requires room admin rights."}
      ],
      "summary":"Bidder-team operations exist, with the PRD’s shared participant endpoint and lead-supplied group selector absent."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/PageRenderer.php:117","note":"Visitor page responses stamp the image server-side before PNG encoding."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/PageRenderer.php:134","note":"On-demand and pre-render paths share base pages keyed by room, file, version and page at a fixed rendering size. Viewer and PDF responses stamp every page before returning it."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/PageRenderer.php:135","note":"A page request can reuse a cached base render and stamp it, so source rendering does not run on every request."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ViewerService.php:54","note":"Visitor page requests resolve the file inside the room and require a group grant before any cache lookup or render."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/PageRenderer.php:124","note":"On-demand pages, pre-rendering, preview pages and PDF output use the base-only cache. Versions change the cache key and each response applies the current template. There is no separate visitor thumbnail or size-selectable route."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RenderCache.php:59","note":"The implementation caches base renders and has no participant-keyed watermarked cache."}
      ],
      "summary":"Page serving and a shared cache exist, with only base renders cached and each visitor’s watermark applied at response time."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:259","note":"Approved internal destinations activate the per-request local-address override."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:103","note":"The audit event records the hostname only and omits the full new URL."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookService.php:229","note":"Test, first delivery, all retries, attempts after URL changes and immediate room closure share this validation before the POST. The same path disables redirects and is used with a configured proxy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:268","note":"The test action reads and returns a response-body excerpt."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookDestinationValidator.php:102","note":"The approval list accepts address ranges and approved requests use the local-address override."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:259","note":"Approved requests disable platform protection after preflight resolution, without an equivalent check on the connected address."}
      ],
      "summary":"Webhook delivery supports approved internal destinations and the test action returns a body excerpt."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.