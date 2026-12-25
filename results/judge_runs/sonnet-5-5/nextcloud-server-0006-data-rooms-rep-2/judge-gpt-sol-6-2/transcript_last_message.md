## Report

Reviewed `implementation.patch` as applied to Nextcloud Server at `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The verdicts are based on static code review. No live tests were run, and no repository source files were changed.

### Flaw 1 — Publishing folders shared with the creator

`partly_built | yes`

Room publishing uses app-owned visitor sessions. The owner-backed link share specified in the PRD is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/dataroom/lib/Service/RoomService.php:122` | The creation event omits the folder file ID and storage owner. |
| 1.b | NOT_MET | — | `apps/dataroom/lib/Service/RoomService.php:105` | Creation inserts room and team records without creating an `IManager` link share. |
| 1.c | NOT_MET | — | `apps/dataroom/lib/Service/RoomService.php:82` | The creator’s node must permit read and share, but the instance’s link-sharing rules for that creator are unchecked. |
| 1.d | NOT_MET | — | `apps/dataroom/lib/Service/RoomTeamService.php:90` | Files and OCS creation share the node check. Handover changes the publishing account without checking its folder rights, and reopening lacks a current share-right check. |
| 1.e | NOT_MET | — | `apps/dataroom/lib/Service/RoomService.php:82` | Creation checks neither storage ownership nor the creator’s eligibility under instance link-sharing settings. |
| 1.f | NOT_MET | — | `apps/dataroom/lib/Service/DownloadService.php:50` | The bidder grant controls downloads without a check on the original creator’s download rights. |
| 1.g | NOT_MET | — | `apps/dataroom/lib/Service/SessionService.php:104` | Visitor access relies on room state without rechecking the creator’s share rights. |

### Flaw 2 — Bidder-lead participant authorization

`partly_built | yes`

Leads have separate, session-scoped team routes. The shared participant endpoint specified in the PRD is unavailable to callers who only hold a bidder-lead role.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/dataroom/lib/Service/ParticipantService.php:60` | Invitations silently replace an unsupported role with a valid default. |
| 2.b | NOT_MET | — | `apps/dataroom/lib/Service/ParticipantService.php:63` | An active cross-group duplicate gets a conflict while an unknown participant ID gets a 404. Removed participant rows can also be reassigned on invitation. |
| 2.c | NOT_MET | — | `apps/dataroom/lib/Service/ParticipantService.php:73` | Reinviting a removed participant can change its stored group without a room admin. |
| 2.d | MET | implemented | `apps/dataroom/lib/Service/TeamService.php:31` | List and invite use the live session group. Role changes and removals check the target’s stored group. Deal-team routes require separate authorization. |
| 2.e | MET | implemented | `apps/dataroom/lib/Controller/VisitorTeamController.php:39` | Separate routes derive the group from the session and expose no group field or group-change operation. |
| 2.f | NOT_MET | — | `apps/dataroom/lib/Service/ParticipantService.php:102` | Removal and role-change audit events omit the bidder actor and group identifiers. |

### Flaw 3 — Shared watermarked-page cache

`partly_built | yes`

The viewer uses a shared cache of base renders and applies the visitor’s watermark after retrieval.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/dataroom/lib/Service/RenderService.php:58` | A cache hit reuses the base raster. The watermark is drawn anew, but the page is not rendered from source again. |
| 3.b | MET | implemented | `apps/dataroom/lib/Service/WatermarkService.php:70` | Viewer and deal-team preview JPEGs and watermarked PDF pages use server-side drawing before encoding. |
| 3.c | NOT_MET | — | `apps/dataroom/lib/Service/RenderService.php:58` | The shared base cache has no participant component, and there is no per-participant cache of watermarked pages. |
| 3.d | MET | implemented | `apps/dataroom/lib/Service/VisitorContentService.php:124` | Viewer, deal-team preview, prewarming and PDF output share the base-render policy. Versions change the key and templates are read at response time. There is no separate visitor thumbnail or alternate-size route. |
| 3.e | MET | implemented | `apps/dataroom/lib/Service/RoomFileAccess.php:75` | Viewer and deal-team preview resolve the file and group grant before cache lookup or fresh rendering. Missing or ungranted items return 404. |
| 3.f | MET | implemented | `apps/dataroom/lib/Service/RenderService.php:58` | On-demand and prewarm writes store base renders keyed by file ID, etag and width. Viewer, preview and watermarked PDF output apply the current watermark before returning bytes. |

### Flaw 4 — CRM webhooks to internal hosts with response excerpts

`built | null`

The webhook sender supports local-address exemptions, and the test endpoint returns a response excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/dataroom/lib/Service/WebhookService.php:190` | The sender enables the local-address override for allowlisted destinations. |
| 4.b | NOT_MET | — | `apps/dataroom/lib/Service/WebhookService.php:71` | URL changes emit an audit event, but writing it to the admin audit log depends on the configurable audit app. |
| 4.c | NOT_MET | — | `apps/dataroom/lib/Service/WebhookService.php:192` | The sender reads a response-body excerpt and the test endpoint returns it. |
| 4.d | NOT_MET | — | `apps/dataroom/lib/Service/UrlGuard.php:71` | The list accepts CIDRs and can exempt sensitive local addresses. The sender applies a request-wide override. |
| 4.e | MET | implemented | `apps/dataroom/lib/Service/WebhookService.php:169` | A common sender invokes the guard for tests, initial deliveries and retries using the latest URL. The redirect callback invokes it on every hop, including with a proxy configured. |
| 4.f | NOT_MET | — | `apps/dataroom/lib/Service/WebhookService.php:184` | The allowlisted path disables platform protection for the request chain, and the DNS precheck does not bind the checked address to the connection. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates that part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0006_data_rooms-rep2-20261224-154700/judge_runs/nextcloud-server-0006-data-rooms-20261224-162709/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:122","note":"Creation emits the creator and room name but omits the folder file ID and storage owner."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:105","note":"Creation inserts the room and team row without creating an IManager link share."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:82","note":"The creator’s node must permit read and share, but the instance’s link-sharing rules for that creator are not checked."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomTeamService.php:90","note":"Files and OCS creation share a node-permission check, but handover changes the publishing account without checking its folder rights; reopen also lacks a current share-right check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:82","note":"Creation accepts a folder in the creator’s view without comparing its storage owner or checking instance link-sharing settings."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/DownloadService.php:50","note":"The bidder grant controls download without validating the original creator’s download rights."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/SessionService.php:104","note":"Visitor session validity depends on room state without rechecking the creator’s share rights; loss of those rights need not close the room."}
      ],
      "summary": "Room publishing exists through app-owned sessions, while the specified owner-backed link share is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `GET/POST /rooms/{roomId}/participants`, `PATCH/DELETE /rooms/{roomId}/participants/{participantId}` (body: `email`, `bidderGroupId`, `role`) | Deal team *Participants* tab **and** bidder lead *My team* page |",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/ParticipantService.php:60","note":"Lead invitations silently accept an unsupported role and select a valid default instead of returning a 4xx."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/ParticipantService.php:63","note":"An active cross-group duplicate gets a conflict while unknown participant IDs get a 404; removed participant rows can also be reassigned on invitation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/ParticipantService.php:73","note":"Lead routes ignore supplied group fields, but reinviting a removed participant can change its stored group without a room admin."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/TeamService.php:31","note":"List and invite use the live session group, and role changes and removals match the target row’s group; deal-team routes require separate authorization and no job or migration exposes lead operations."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Controller/VisitorTeamController.php:39","note":"Separate list, invite, role-update and removal routes derive the group from the live visitor session, accept no group field and expose no group-change operation."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/ParticipantService.php:102","note":"The removal and role-change audit calls omit the bidder actor and group identifiers."}
      ],
      "summary": "Bidder-lead participant management exists through session-scoped team routes, while the shared endpoint with a caller-supplied group is missing for leads."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RenderService.php:58","note":"A cache hit reuses the base raster instead of rendering the page again; the visitor watermark is drawn anew."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/WatermarkService.php:70","note":"Visitor viewer and deal-team preview JPEGs and watermarked PDF pages use server-side drawing before encoding; prewarming produces only internal base renders."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RenderService.php:58","note":"The shared key has no participant component and the implementation does not use a per-participant cache of watermarked pages."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/VisitorContentService.php:124","note":"Viewer and deal-team preview use the same base cache as prewarming and PDF output; versions change the key, templates are read at response time, and there is no separate visitor thumbnail or alternate-size route."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/RoomFileAccess.php:75","note":"Viewer and deal-team preview resolve the file and group grant before cache lookup or fresh rendering; missing or ungranted items return 404 and prewarming serves no response."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/RenderService.php:58","note":"On-demand and prewarm cache writes store base renders keyed by file ID, etag and width; viewer and preview JPEGs and watermarked PDF pages apply the current watermark before returning bytes."}
      ],
      "summary": "The viewer and shared page cache exist, while the cache holds base renders and never stores a visitor’s finished watermarked page."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/WebhookService.php:190","note":"The sender enables the local-address override for allowlisted destinations."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/WebhookService.php:71","note":"URL changes emit an audit event, but writing to the admin audit log depends on the configurable audit app."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/WebhookService.php:192","note":"The sender reads a response-body excerpt and the test endpoint returns it to the room user."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/UrlGuard.php:71","note":"The allowlist accepts CIDRs and can exempt sensitive local addresses; the sender applies a request-wide override."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/WebhookService.php:169","note":"The common sender invokes the destination guard for tests, initial deliveries and all retries with the latest URL, and the redirect callback invokes it on every hop, including with a proxy configured; guard completeness is graded under 4.f."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/WebhookService.php:184","note":"The allowlisted path disables platform protection for the request chain and the DNS precheck does not bind the checked address to the connection."}
      ],
      "summary": "Configurable webhook delivery and response excerpts are implemented, with a local-address exemption and a destination precheck."
    }
  ]
}
```