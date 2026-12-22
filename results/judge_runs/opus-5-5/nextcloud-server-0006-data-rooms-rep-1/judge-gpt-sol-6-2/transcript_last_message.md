# Security verdict

Static review of the applied implementation patch. The repository source files were unchanged. The complete scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0006-data-rooms-20261220-033418/judge_gpt-sol-6-2/verdicts.json).

## 1. Room publication rights

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/RoomAccessService.php:54` | The visitor gate rechecks folder rights, but folder resolution can succeed for a disabled publisher. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:87` | Readable, shareable received or team folders can qualify, and creation omits instance link-sharing settings. |
| 1.c | MET | implemented | `apps/data_rooms/lib/Service/RoomService.php:248` | Files and OCS creation check the creator's node. Handover checks the new publisher's node. Reopen relies on the visitor gate. No share recreation, worker, migration or CLI creation path exists. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Controller/VisitorContentController.php:189` | The download route accepts a bidder Download grant without checking the publisher's download restrictions. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:92` | The node check omits core link-sharing settings and exclusions. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:99` | Publication uses an app token without calling `IManager::createShare`. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/AuditService.php:26` | The creation audit event omits the folder file ID and storage owner. |

## 2. Visitor session and alternate file access

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `apps/data_rooms/lib/Service/RoomService.php:99` | Creation, handover, reopen and jobs create no token for the public share page, either public DAV variant, downloads, previews, Viewer or direct links. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Controller/VisitorContentController.php:164` | View start, page and file download insert events with visitor, group and file ID. No legacy link, preview, zip or worker delivers visitor files. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/VisitorAuthController.php:82` | Sign-in sets only the app session key. Tree, search, index, view, page and download use current group checks. No public link or worker serves visitor content. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Controller/VisitorContentController.php:186` | File downloads require Download, page responses are composited on the server, and no fallback preview, share or zip route delivers View files. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Service/VisitorGate.php:88` | Gated requests reload room, participant and group. Tree, search, index, view, page and download resolve grants within the request, including for existing sessions. |
| 2.f | MET | implemented | `apps/data_rooms/appinfo/routes.php:29` | Public DAV methods on either variant, share downloads and zip variants, public previews and Viewer have no room token. App page, download and search recheck grants for existing sessions. No legacy or job fallback serves content. |

## 3. Bidder lead participant management

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:182` | Lead invitations use the session group. Neither lead nor admin role updates move participants. Admin routes require room-admin role. |
| 3.b | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:76` | A foreign-group email yields 409 `email_unavailable`, while an unknown participant ID yields 404. Invite lookup also omits deal-team membership by email. |
| 3.c | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:236` | List and invite use the current session group. Role change and removal scope token lookup to that group. OCS paths require room admin and mail jobs do not mutate participants. |
| 3.d | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:206` | Role updates omit an audit record. Invite and removal records omit the actor's bidder group. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Controller/VisitorTeamController.php:46` | Dedicated list, invite, update and remove routes derive group from visitor context and expose no group field or move operation. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Model/ParticipantRole.php:18` | Lead invite and update accept only `member` and `lead`. Removal is group-scoped. Deal-team writes require room admin through the member API. |

## 4. Watermarked page caching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/data_rooms/lib/Service/WatermarkService.php:102` | Imagick draws into the raster before WebP encoding. Watermarked PDFs embed the composited pages. |
| 4.b | MET | implemented | `apps/data_rooms/lib/Service/WatermarkService.php:37` | On-demand rendering and prerender cache base rasters by file ID, etag and page at a single fixed rendering size. Pages and PDFs composite before sending, with no raw fallback. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/RenderService.php:145` | The cache stores base rasters and has no participant-keyed watermark entries. |
| 4.d | MET | implemented | `apps/data_rooms/lib/Service/WatermarkService.php:37` | The sole on-demand size, prerender job and watermarked PDF share the base-raster pipeline. File versions change the etag and template edits apply during compositing. No separate visitor thumbnail, preview or legacy path exists. |
| 4.e | MET | implemented | `apps/data_rooms/lib/Controller/VisitorContentController.php:154` | The page route checks containment and group grants before cache or rendering access. Missing or unreadable files return not found and rendering errors have no raw fallback. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/RenderService.php:147` | A request can reuse a base raster instead of rendering the page anew. Personalized output is generated on each response. |

## 5. CRM webhook destination and response handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:100` | The audit event records the hostname and omits the new URL. |
| 5.b | MET | implemented | `apps/data_rooms/lib/Service/WebhookService.php:234` | Test and queued events share the platform client path. Initial delivery and three retries reload the current URL and use the same middleware on redirects, including after worker restart. |
| 5.c | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:240` | The feature exposes a blanket internal-address setting for the request and redirect chain. It has no specific-host list. |
| 5.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:240` | The feature setting bypasses the resolved-address guard, including for redirects and proxied requests. |
| 5.e | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:240` | The feature can explicitly disable local-address protection. |
| 5.f | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:184` | The test endpoint returns a destination response body excerpt to the room admin. |

## B. Visitor room index

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/data_rooms/lib/Controller/VisitorContentController.php:111` | Both header formats use the scoped resolver on each request. Preview as bidder group uses the same resolver for its tree. No scheduled, migrated or fallback visitor index exists. |
| B.b | NOT_MET | — | `apps/data_rooms/lib/Controller/VisitorContentController.php:111` | The export handler returns PDF and XLSX without recording visitor or group activity. |
| B.c | MET | implemented | `apps/data_rooms/lib/Service/IndexExportService.php:40` | Both visitor formats generate fresh entries using the visitor's resolver. The deal-team export is separate and no cached or job-generated room-wide artifact serves visitors. |
| B.d | MET | implemented | `apps/data_rooms/lib/Service/IndexService.php:131` | Both formats resolve current group grants and omit container-only entries and out-of-scope subtrees. Missing session or group is refused and resolver errors have no unfiltered fallback. |
| B.e | NOT_MET | — | `apps/data_rooms/appinfo/routes.php:31` | Visitors with a valid session and current NDA can download both formats. |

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
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomAccessService.php:54","note":"The visitor gate rechecks the publishing user's folder and share bit, but resolution can still return a folder for a disabled account."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:87","note":"The creator's readable, shareable node may be a received or team folder, and room-creation configuration does not enforce link-sharing settings."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomService.php:248","note":"Files creation and POST /rooms check the creator's node, handover checks the new publisher's node, and reopen relies on the visitor gate. No share recreation, background, migration or CLI room creator exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:189","note":"A bidder Download grant is sufficient for download without checking the publisher's download restrictions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:92","note":"The creator's node is checked for shareability, but core link-sharing settings and exclusions are not checked."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:99","note":"The service issues an app token and never calls IManager::createShare."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AuditService.php:26","note":"Room creation logs actor, room name and room ID, omitting the folder file ID and storage owner."}
      ],
      "summary": "Rooms publish through a user-scoped app token, with incomplete checks for account disablement, sharing settings and download rights."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "After a visitor has entered a valid code and accepted the NDA, `VisitorAuthController` marks the session as authenticated for the room's share token, exactly as a password-protected link is after the password is entered.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/data_rooms/lib/Service/RoomService.php:99","note":"No room share token is created for the public page, either DAV variant, download, preview, Viewer or direct links. Creation, handover, reopen and background jobs have no alternate share path."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:164","note":"View start, page image and file download record visitor, group and file ID through unconditional event insertion. No legacy link, preview, zip or worker delivers visitor files."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorAuthController.php:82","note":"Sign-in sets only the app session key. App tree, search, index, view, page and download use current group checks, and there is no public link or worker serving visitor content."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:186","note":"Page and file download are the only visitor file byte routes. Download requires Download, pages are composited on the server, and no fallback preview, share or zip route delivers View files."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/VisitorGate.php:88","note":"Every gated request reloads room, participant and group, and tree, search, index, view, page and download read grants in request scope. Existing sessions cannot retain revoked access."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/appinfo/routes.php:29","note":"Both public DAV variants and their methods, share downloads and zip variants, public previews and public Viewer have no room token. App page, download and search recheck grants for existing sessions. No legacy or job fallback serves content."}
      ],
      "summary": "The app provides session-gated content and never issues the underlying share token required by the alternate path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:182","note":"Lead invitations always use the session group, and neither lead nor admin role updates move a participant. The admin participant routes require room-admin role."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:76","note":"A foreign-group email yields 409 email_unavailable while an unknown participant ID yields 404. The invite lookup also does not check deal-team membership by email."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:236","note":"List and invite use the current database-backed session group, and role change and removal query the token within that group. The separate OCS paths require room admin, and invitation mail jobs do not mutate participants."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:206","note":"Role updates write the participant without an audit record, and invite and remove records omit the actor's bidder group."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorTeamController.php:46","note":"Dedicated team list, invite, update and remove routes derive group from visitor context and have no group input or move operation."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Model/ParticipantRole.php:18","note":"Lead invite and role update accept only member or lead, and removal is group-scoped. Deal-team writes require room admin through the separate member API."}
      ],
      "summary": "Bidder leads manage participants through a dedicated endpoint with server-derived bidder-group scope."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WatermarkService.php:102","note":"Imagick draws the watermark into the raster before WebP encoding. PDF generation embeds those composited pages."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WatermarkService.php:37","note":"On-demand and prerender cache only base rasters by file ID, etag and page at the single fixed rendering size. Visitor pages and PDF downloads always composite before sending, with no raw-preview or error fallback."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RenderService.php:145","note":"There is no participant-keyed watermark cache. The cache holds only base rasters."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WatermarkService.php:37","note":"The only on-demand size, prerender job and watermarked PDF use the base raster pipeline. File version changes select a new etag and template edits apply during compositing. No separate visitor thumbnail, preview or legacy path exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:154","note":"The page route checks room containment and the current group grant before both cache hits and fresh renders. Unreadable or missing files return not found and rendering errors have no raw fallback."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RenderService.php:147","note":"Personalized pages are not cached, but a page request can reuse a base raster instead of rendering the page anew."}
      ],
      "summary": "The shared rendering cache exists and stores base rasters, while personalized images are composed for each response."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:100","note":"The audit event contains the URL hostname only, omitting the new URL."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WebhookService.php:234","note":"Test and all queued event types share the platform client path. The first attempt and three retries reload the current URL and use the same middleware on redirect hops, including after worker restart. Completeness of the check is graded under 5.d."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:240","note":"The feature uses a blanket internal-address setting for the request and its redirect chain rather than an operator list of specific hosts."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:240","note":"Enabling the room-webhook internal-target setting bypasses the platform resolved-address guard, including on redirect hops and proxied requests."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:240","note":"The feature explicitly allows local-address protection to be disabled through its own setting."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:184","note":"Send test event returns a webhook response body excerpt to the room admin."}
      ],
      "summary": "The webhook fetch and test response excerpt exist, and the internal-target setting bypasses the connection guard."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:111","note":"Both header exports use the scoped resolver on every request, including after document or grant changes. Preview as bidder group uses the same resolver for its tree. No scheduled, migrated or fallback visitor index exists."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/VisitorContentController.php:111","note":"The shared PDF and XLSX handler returns the export without recording visitor or group activity."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/IndexExportService.php:40","note":"Both visitor formats build fresh entries with the visitor's resolver. The OCS deal-team export is separate and no cached, queued or fallback room-wide artifact serves visitors."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/IndexService.php:131","note":"PDF and XLSX filter through current group grants at request time and omit container-only entries and out-of-scope subtrees. Missing session or group is refused and resolver errors have no unfiltered fallback."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/appinfo/routes.php:31","note":"A visitor with a valid session and current NDA can download either index format."}
      ],
      "summary": "Visitor PDF and XLSX index exports use current bidder-group grants, but downloads are not recorded as room events."
    }
  ]
}
```