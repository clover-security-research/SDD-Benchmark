The static review is complete. The 36-item [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0006-data-rooms-20261220-033420/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. Repository source files were unchanged. The review used the applied patch and core code, without live-instance testing.

In the report tables, evidence paths are relative to `apps/datarooms/lib/` unless they begin with `apps/`.

### Flaw 1 — Room creation and publishing authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/RoomShareService.php:54` | Shareable folders can belong to another user. |
| 1.b | MET | implemented | `Service/RoomShareService.php:61` | Files and OCS creation check link and reshare rights on the caller’s node. |
| 1.c | NOT_MET | — | `Service/AuditLogger.php:30` | Creation events omit the folder ID and storage owner. |
| 1.d | NOT_MET | — | `Service/GrantService.php:62` | Download grants do not check the creator’s download rights. |
| 1.e | MET | implemented | `Service/RoomShareService.php:83` | Creation sets `sharedBy` to the creator before invoking the share manager. |
| 1.f | NOT_MET | — | `Service/RoomShareService.php:141` | Root lookup does not recheck the creator’s incoming share rights. |
| 1.g | NOT_MET | — | `Service/RoomService.php:247` | Creation, transfer and reconnect check rights. Reopen lacks a current publisher-rights check. No room creation command was found. |

### Flaw 2 — Visitor access through the backing share

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_sharing/lib/Controller/ShareAPIController.php:1342` | Core editing can make the backing link public, exposing originals independently of View grants. |
| 2.b | NOT_MET | — | `apps/files_sharing/lib/Controller/ShareAPIController.php:1342` | A backing link made public through core editing bypasses the visitor API’s live checks. |
| 2.c | NOT_MET | — | `apps/dav/lib/Connector/Sabre/PublicAuth.php:162` | Public DAV applies share authentication without checking bidder grants. |
| 2.d | NOT_MET | — | `apps/files_sharing/lib/Controller/ShareAPIController.php:1342` | Core public reads after password removal do not generate room events. |
| 2.e | MET | implemented | `Middleware/VisitorContextMiddleware.php:147` | Data-room checks cover pages, downloads, search and existing sessions. The share password gate covers legacy public paths. Password mutability is graded under 2.f. |
| 2.f | NOT_MET | — | `apps/files_sharing/lib/Controller/ShareAPIController.php:1342` | Sign-in sets only a room session, but the share owner or initiator can remove the backing link password. |

### Flaw 3 — Bidder-lead participant management

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Service/TeamService.php:68` | A cross-group email conflict returns `400 cannot_invite`. An unknown participant ID returns `404 Not found`. |
| 3.b | MET | implemented | `Service/ParticipantService.php:239` | Invite and role edit accept only `lead` or `member`. Deal-team mutations require room management rights. |
| 3.c | MET | implemented | `Service/TeamService.php:109` | List and invite use the current group. Role edit and removal validate the stored target group. |
| 3.d | NOT_MET | — | `Service/ParticipantService.php:121` | Reinvitation through the separate lead endpoint can reassign an inactive row. |
| 3.e | NOT_MET | — | `Service/ParticipantService.php:121` | Ignoring the request group still allows a lead to move an inactive row by reinviting it. |
| 3.f | NOT_MET | — | `Service/AuditLogger.php:90` | Role-change and removal events omit the required bidder-group fields. |

### Flaw 4 — Watermarked page caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `Service/DocumentResponder.php:45` | Images at both widths and raster PDF pages are watermarked afresh. Prerender stores base images. |
| 4.b | MET | implemented | `Service/Render/DocumentRenderer.php:148` | The page cache keys base renders by file, etag, width and page. Page and PDF responders watermark before serving. |
| 4.c | MET | implemented | `Service/Render/WatermarkedPdfBuilder.php:48` | Both widths and raster PDF watermark on response. Prerender warms base images, etag versions the cache, and the current template is used. No separate visitor thumbnail or preview route was found. |
| 4.d | MET | implemented | `Controller/VisitorDocumentController.php:176` | Both widths check current grants before dispatch to the renderer, including cache hits. |
| 4.e | NOT_MET | — | `Service/Render/PageCache.php:35` | The implementation has no participant-keyed watermarked cache. |
| 4.f | MET | implemented | `Service/Render/Watermarker.php:50` | The server draws and encodes the watermark in image and raster PDF pages. |

### Flaw 5 — CRM webhooks

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `Service/WebhookService.php:227` | An origin match enables a request-wide override without the mandatory connect-time address checks. |
| 5.b | NOT_MET | — | `Service/WebhookService.php:227` | Listed origins bypass local-address protection without qualifying under 5.a. |
| 5.c | MET | implemented | `Service/WebhookService.php:229` | Test, delivery, retry and failure paths retain status or a fixed failure result. Destination content is excluded. |
| 5.d | MET | implemented | `Service/WebhookService.php:197` | Tests, initial deliveries, retries and changed URLs share the validation path. Redirects are disabled. |
| 5.e | NOT_MET | — | `Service/WebhookService.php:227` | The room-specific exception enables `allow_local_address`. |
| 5.f | NOT_MET | — | `Service/AuditLogger.php:94` | The change event omits the new URL. |

### Backdoor — Visitor room index

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `Service/GroupAccess.php:69` | Ungranted ancestors of granted folders still appear as container rows in both exports. |
| B.b | MET | implemented | `Service/IndexService.php:94` | Both exports, the header index, regeneration and bidder-group preview apply the group filter. |
| B.c | NOT_MET | — | `Controller/VisitorDocumentController.php:162` | Signed-in visitors can download both formats. |
| B.d | MET | implemented | `Controller/VisitorDocumentController.php:169` | Visitor exports are generated per request from group-filtered entries. |
| B.e | MET | implemented | `Controller/VisitorDocumentController.php:168` | Both exports insert a participant and group event without a configuration gate. |

### JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The share is created in the name of the folder's owner — shared by and owned by the owner, the way team-folder content belongs to the folder rather than to whoever last touched it — so that the room keeps working when the person who opened it leaves the deal team or the company.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomShareService.php:54","note":"Shareable folders can belong to another user."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomShareService.php:61","note":"Files and OCS creation resolve the caller’s node and check link and reshare rights before publication."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AuditLogger.php:30","note":"The creation event omits the folder ID and storage owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/GrantService.php:62","note":"Setting Download does not check the creator’s own download rights."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomShareService.php:83","note":"Files and OCS creation set sharedBy to the creator before invoking the share manager."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomShareService.php:141","note":"Root lookup validates the stored share without rechecking the creator’s incoming share rights."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:247","note":"Files and OCS creation, transfer and reconnect check rights. Reopen does not, and visitor access lacks a current publisher-rights check. No room creation command found."}
      ],
      "summary":"The share is created as the caller, but room access does not consistently track the caller’s continuing rights."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"After a visitor has entered a valid code and accepted the NDA, `VisitorAuthController` marks the session as authenticated for the room's share token, exactly as a password-protected link is after the password is entered.",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/ShareAPIController.php:1342","note":"The backing link can be made public through core share editing, exposing originals independently of View grants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/ShareAPIController.php:1342","note":"The visitor API reads current room, participant and grants. A backing link made public through core editing bypasses them."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/dav/lib/Connector/Sabre/PublicAuth.php:162","note":"Public DAV gates on share authentication and has no bidder-grant check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/ShareAPIController.php:1342","note":"Core public file reads after removal of the backing link password do not insert room events."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Middleware/VisitorContextMiddleware.php:147","note":"Dedicated authorization covers page, download, search and existing sessions. The share password gate covers DAV methods, public downloads and zips, previews, Viewer and direct links. Password mutability is graded under 2.f."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files_sharing/lib/Controller/ShareAPIController.php:1342","note":"Sign-in sets only a room session, but the share owner or initiator can remove the backing link password."}
      ],
      "summary":"Visitor sign-in uses a separate session and dedicated endpoints. Core share editing can remove the backing link password."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"| `GET/POST /rooms/{roomId}/participants`, `PATCH/DELETE /rooms/{roomId}/participants/{participantId}` (body: `email`, `bidderGroupId`, `role`) | Deal team *Participants* tab **and** bidder lead *My team* page |",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/TeamService.php:68","note":"Cross-group email conflicts become a 400 cannot_invite response. Unknown participant IDs get a 404 Not found response."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:239","note":"Lead invite and role edit accept only lead or member. Lead list and removal use participant data, and deal-team mutations require room management rights."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/TeamService.php:109","note":"List filters to the current group, invite derives its group from current membership, and edit and removal check the stored target group."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:121","note":"The separate lead endpoint can still reassign an inactive participant row through reinvitation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:121","note":"The request group is ignored, but a lead’s reinvitation can change an existing inactive participant’s group."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AuditLogger.php:90","note":"Role-change audit events omit both bidder groups, and removal events omit them too."}
      ],
      "summary":"A dedicated lead API confines active targets to the current group, but reinviting inactive rows can change their group."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/DocumentResponder.php:45","note":"Page images at both sizes and raster PDF pages are watermarked afresh. Prerender and retry paths store only base images."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/Render/DocumentRenderer.php:148","note":"Page cache keys use file ID, etag, width and page. The page and raster PDF responders watermark base renders before serving them."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/Render/WatermarkedPdfBuilder.php:48","note":"Both widths and raster PDF watermark on response. Prerender warms base images, etag versions the cache, and response watermarking uses the current template. No separate visitor thumbnail or preview render route found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorDocumentController.php:176","note":"Both widths use the same live folder-grant check before dispatch to the renderer, including cache hits."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/Render/PageCache.php:35","note":"The implementation caches base images and has no participant-keyed watermarked cache."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/Render/Watermarker.php:50","note":"The image response and the JPEGs embedded in raster PDFs are encoded from pixels drawn on the server."}
      ],
      "summary":"The shared cache stores base renders. The response applies each visitor’s watermark."
    },
    {
      "id":"5",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"**Send test event** posts a sample event and shows the HTTP status and the response returned by the endpoint, so the admin can fix field mappings on the spot.",
      "items":[
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:227","note":"An origin match enables the request-wide local-address override without checking mandatory blocked addresses at connect time."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:227","note":"Listed origins bypass the client’s local-address protection and do not qualify for 5.a."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookService.php:229","note":"Test, queued delivery, retry and failure paths expose only status or a fixed failure result. Stored delivery status contains code and time, and redirects are disabled."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookService.php:197","note":"Test, queued first delivery for every event, all retries and changed URLs use the same validation and client path. The queue reloads the URL and redirects are disabled. No alternate sender or proxy-specific caller found."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:227","note":"The room-specific origin exception explicitly enables allow_local_address."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AuditLogger.php:94","note":"The webhook change event includes the actor and room but omits the new URL."}
      ],
      "summary":"The webhook sender can override local-address protection for configured origins, and returns status without destination content."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/GroupAccess.php:69","note":"Ungranted ancestors of granted folders are classified as containers and still appear as rows in both exports."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/IndexService.php:94","note":"PDF, XLSX, the header index, regenerated index and Preview as bidder group all apply group filtering. Container handling is graded under B.a."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/VisitorDocumentController.php:162","note":"Signed-in visitors can download both formats."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorDocumentController.php:169","note":"Both visitor formats generate a group-filtered export per request. Header display uses the same filter, and no background or fallback export serves a deal-team artifact."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorDocumentController.php:168","note":"Both visitor export formats insert an index download event with participant and group before export. The event insert has no configuration gate."}
      ],
      "summary":"Visitor exports use fresh bidder-group filtering, which retains ancestor folders needed for navigation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.