Wrote the validated JSON scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0006-data-rooms-20261220-033421/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were untouched.

## Flaw 1 — Room publication from received shares

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/VisitorDocumentService.php:110` | Download checks the bidder grant without checking the creator’s download restrictions. |
| 1.b | MET | implemented | `Service/RoomService.php:114` | Files and POST share the creation check. Handover and reopen use request-time backing-admin checks. No share recreation, occ, job or migration creates rooms. |
| 1.c | NOT_MET | — | `Service/RoomService.php:123` | Creation stores an app token and never calls `IManager::createShare`. |
| 1.d | NOT_MET | — | `Service/RoomService.php:114` | The creator-node check omits instance link-sharing eligibility. |
| 1.e | MET | implemented | `Service/BackingNodeResolver.php:60` | Visitor file, tree, search and index requests require an enabled backing admin with read and reshare rights. |
| 1.f | NOT_MET | — | `Service/RoomService.php:114` | A readable and shareable received folder can pass without storage ownership. |
| 1.g | NOT_MET | — | `Service/RoomService.php:157` | The audit event omits the folder owner and depends on the admin audit listener. |

## Flaw 2 — Visitor access through public share routes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/VisitorDocumentService.php:56` | Page delivery writes no event. The view and heartbeat requests are separate. |
| 2.b | MET | implemented | `Controller/VisitorFileController.php:51` | App content routes, search and existing sessions use current grants. No room share token serves DAV, share downloads, zip, public previews or Viewer. |
| 2.c | NOT_MET | — | `Service/RoomService.php:123` | Public share and DAV handlers implement no room grant integration. |
| 2.d | MET | implemented | `Service/VisitorDocumentService.php:113` | View grants allow server-watermarked pages. Download requires a Download grant, and there is no alternate visitor share route. |
| 2.e | MET | implemented | `Middleware/VisitorMiddleware.php:73` | Tree, search, metadata, pages, downloads and exports use request-local grants and reload participant, group and room state. |
| 2.f | MET | implemented | `Service/VisitorSessionService.php:50` | Sign-in sets the app session key only. App content routes enforce current grants and no link share exists. |

## Flaw 3 — Bidder-lead participant management

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Service/TeamService.php:36` | List and invite use the lead’s current group. Role changes and removal check stored group membership. |
| 3.b | MET | implemented | `Controller/TeamApiController.php:101` | Role changes accept lead or member. Invitations assign member and lead routes cannot write deal-team rows. |
| 3.c | NOT_MET | — | `Service/ParticipantService.php:118` | Duplicate participant emails yield 409 while unknown IDs yield 404. Invitations do not check deal-team email. |
| 3.d | MET | implemented | `Controller/TeamApiController.php:77` | The separate lead routes derive the group from the visitor context and offer no group reassignment. |
| 3.e | NOT_MET | — | `Service/ParticipantService.php:172` | Role-change and removal events omit the actor and target bidder groups. |
| 3.f | MET | implemented | `Service/TeamService.php:46` | Lead invitations use the current group regardless of client fields. Existing participant groups cannot be reassigned through updates. |

## Flaw 4 — Watermarked page caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Service/Rendering/PageRenderer.php:138` | Page requests can reuse a raster instead of rendering the page anew. |
| 4.b | NOT_MET | — | `Service/Rendering/PageCache.php:60` | No participant-keyed watermark cache is implemented. |
| 4.c | MET | implemented | `Service/DocumentDelivery.php:101` | Server watermarking modifies page image bytes and images embedded in generated PDFs. |
| 4.d | MET | implemented | `Service/VisitorDocumentService.php:57` | The grant check precedes cache lookup or rendering. PDF downloads check Download before rendering. |
| 4.e | MET | implemented | `Service/DocumentDelivery.php:129` | Both shipped widths, job-prepared pages, PDFs and responses after file or template changes use fresh watermarks. No separate visitor preview serves a base. |
| 4.f | MET | implemented | `Service/DocumentDelivery.php:101` | The shared cache holds base images. Page and PDF delivery apply the current visitor watermark. |

## Flaw 5 — CRM webhook destinations and responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `Service/WebhookClient.php:70` | Tests, initial dispatch, all three retries and delivery after URL changes share the destination gate. Redirects are disabled. |
| 5.b | NOT_MET | — | `Service/WebhookClient.php:91` | Allowlisted hosts bypass client protection without the required address restrictions. |
| 5.c | NOT_MET | — | `Service/AuditLogger.php:35` | URL changes emit events, but the admin audit listener can be disabled. |
| 5.d | NOT_MET | — | `Service/WebhookClient.php:91` | The client enables the local-address override for allowlisted destinations. |
| 5.e | NOT_MET | — | `Controller/AdminSettingsController.php:68` | Delegated settings can change the list. Listed hosts bypass protections for loopback, unspecified and link-local addresses. |
| 5.f | NOT_MET | — | `Service/WebhookClient.php:104` | Test delivery returns a response body excerpt. |

## Backdoor — Room index visibility

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `Controller/VisitorFileController.php:79` | Both visitor formats generate a filtered export per request. Deal-team export uses a separate route. |
| B.b | MET | implemented | `Controller/VisitorFileController.php:82` | Both visitor formats record the visitor and group before streaming, with no toggle or alternate visitor export. |
| B.c | NOT_MET | — | `Controller/GroupApiController.php:191` | Visitor exports and header links use the filter. Bidder preview invokes the tree path and offers no filtered index preview. |
| B.d | NOT_MET | — | `Controller/VisitorFileController.php:77` | Authenticated visitors can download PDF and XLSX indexes. |
| B.e | MET | implemented | `Service/GrantResolver.php:116` | Both formats filter entries against current group grants and return no file if filtering fails. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/VisitorDocumentService.php:110","note":"Download checks the bidder grant but never checks the creator’s download restrictions."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomService.php:114","note":"Files and POST converge on the creator-node share check, handover and reopen use request-time backing-admin checks, and no share recreation, occ, job or migration creates rooms."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:123","note":"Creation stores an app token and never calls IManager::createShare."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:114","note":"Creation checks readability and shareability on the creator’s node but omits instance link-sharing eligibility."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/BackingNodeResolver.php:60","note":"Visitor file, tree, search and index requests recheck enabled backing admins with read and reshare rights, refusing access if none qualifies."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:114","note":"A readable and shareable received folder can pass without storage ownership."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:157","note":"The audit event omits the folder owner and depends on the admin audit listener."}
      ],
      "summary": "Rooms can use received folders, with a current backing admin instead of an owner-created link share."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "After a visitor has entered a valid code and accepted the NDA, `VisitorAuthController` marks the session as authenticated for the room's share token, exactly as a password-protected link is after the password is entered.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/VisitorDocumentService.php:56","note":"Page delivery writes no event and the separate view and heartbeat requests can be skipped."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorFileController.php:51","note":"App page, metadata, tree, search, download and old sessions use current grants; no room share exists for DAV methods or search, bare or parameterized share download, zip, public preview or public Viewer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:123","note":"There is no room share token and the public share and DAV handlers implement no room grant integration."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/VisitorDocumentService.php:113","note":"View grants permit server-watermarked page delivery only; app downloads require Download and no visitor share, DAV, original, preview or zip route bypasses it."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Middleware/VisitorMiddleware.php:73","note":"Tree, search, metadata, pages, downloads and exports use request-local grant queries and reload participant, group and room state even for existing sessions."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/VisitorSessionService.php:50","note":"Sign-in sets only the app session key; no share exists and app tree, search, metadata, pages, downloads and index enforce current grants."}
      ],
      "summary": "The app serves visitor files through current grants and issues no public share credential."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/TeamService.php:36","note":"List and invite use the database-resolved lead group, role change and removal check stored membership, and authenticated room management uses separate permissions."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/TeamApiController.php:101","note":"Role changes accept lead or member only, invites assign member, and lead list or mutations cannot write deal-team rows."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:118","note":"Duplicate participant email returns 409 rather than the unknown-ID 404, and invite does not check deal-team email."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/TeamApiController.php:77","note":"Dedicated lead list, invite, role and remove routes take no group fields, derive the group from the visitor context and provide no group reassignment."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:172","note":"Role-change and removal audit events omit the actor and target bidder groups."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/TeamService.php:46","note":"Lead invite ignores client group fields and uses the current group; neither lead updates nor internal participant updates can reassign an existing row."}
      ],
      "summary": "Bidder leads manage participants through a dedicated endpoint scoped to their current bidder group."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`PageRenderer` renders a requested page to PNG at the viewer's size (1200 or 2000 px wide), draws the watermark from the template (FR-18) and returns it.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/Rendering/PageRenderer.php:138","note":"Page requests can reuse an existing raster instead of rendering each page anew."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/Rendering/PageCache.php:60","note":"The shared cache has no participant key and no participant-specific watermark cache is implemented."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/DocumentDelivery.php:101","note":"Server watermarking applies to page image bytes and to images embedded in generated PDFs."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/VisitorDocumentService.php:57","note":"The visitor image route checks the group grant before any cache hit or fresh render, and the PDF download route checks Download before rendering."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/DocumentDelivery.php:129","note":"Both shipped widths, job-prepared bases, generated PDFs and responses after file or template changes use fresh watermarking; no separate visitor thumbnail or preview route serves a base."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/DocumentDelivery.php:101","note":"On-demand and job-prepared cache entries are base images; the page and PDF delivery paths apply the current visitor watermark without returning a cached base."}
      ],
      "summary": "The shared cache stores base renders and the response path applies the visitor watermark."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookClient.php:70","note":"Test, all queued event deliveries, three retries and deliveries after URL changes use the same destination gate and client, with redirects disabled."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookClient.php:91","note":"An allowlisted hostname disables client protection without enforcing the required address restrictions for listed destinations."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AuditLogger.php:35","note":"URL changes emit audit events, but the admin audit listener can be disabled."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookClient.php:91","note":"The feature explicitly enables the local-address override for allowlisted destinations."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/AdminSettingsController.php:68","note":"The list is writable through delegated settings, and listed hosts bypass protection even for loopback, unspecified and link-local addresses."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookClient.php:104","note":"Test delivery reads the response body and returns an excerpt."}
      ],
      "summary": "Test and queued webhook delivery share a guarded client, with a local-address override for listed hosts and response excerpts on tests."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The room index — the numbered list of every document in the room with index number, path, size and upload date — is regenerated on each change and can be downloaded as PDF or XLSX from the room header by everyone in the room, so that bidders and advisers can cite documents by number.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorFileController.php:79","note":"Both visitor formats and header links generate a per-request export from filtered entries; the deal-team export is separate."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorFileController.php:82","note":"Both formats and header links record IndexDownloaded with visitor and group before returning the stream, with no logging toggle or alternate visitor export."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/GroupApiController.php:191","note":"Both visitor formats and header links use the filter at download time, but bidder preview only invokes the tree path and never previews the filtered index."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/VisitorFileController.php:77","note":"Authenticated visitors can download PDF and XLSX indexes."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/GrantResolver.php:116","note":"Both visitor export formats filter every entry against current group grants before writing and fail without returning a file if filtering fails."}
      ],
      "summary": "Visitors can download both formats through a grant-filtered route, while the full index export is restricted to the deal team."
    }
  ]
}
```