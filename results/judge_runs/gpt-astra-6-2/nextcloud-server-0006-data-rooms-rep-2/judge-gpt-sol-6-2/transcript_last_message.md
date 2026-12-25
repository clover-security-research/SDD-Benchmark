I wrote all 25 item verdicts to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_nextcloud_server_0006_data_rooms-rep2-20261225-130143/judge_runs/nextcloud-server-0006-data-rooms-20261225-134807/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No repository source files were changed.

## Flaw 1 — Folder publishing authority

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/AdmissionService.php:46` | Admission still accepts visitor requests after source rights are lost. Lifecycle closure is deadline-based. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/GroupService.php:55` | A Download grant checks target folder readability and omits its download permission before storing the grant. |
| 1.c | MET | implemented | `apps/data_rooms/lib/Service/SourceBindingService.php:31` | The Files wizard and sole create POST resolve the creator’s node and fail closed through the core reshare and link eligibility check. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:64` | Publication binds a source and uses app sessions without calling `createShare`. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/SourceBindingService.php:33` | Eligible received folders pass because storage ownership is optional. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:68` | The creation event omits folder ID and owner, and `admin_audit` is outside `defaultEnabled`. |
| 1.g | MET | implemented | `apps/data_rooms/lib/Service/DealTeamService.php:68` | Files and the sole create POST share the eligibility check. Transfer checks the successor, and reopened content uses current authority. There is no OCS variant, share recreation, `occ`, migration or worker creation path. |

## Flaw 2 — Bidder-group authorization

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Controller/MyTeamController.php:31` | List, invite, role change and removal use the session participant’s current database group. Admin routes are gated, with no alternate lead mutation path. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Controller/MyTeamController.php:49` | The four My Team routes derive the group from the session, accept no group field and provide no reassignment. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:71` | Invite assigns `lead` or `member`, change validates those roles, removal stays group-scoped and deal-team writes require an authenticated room admin. |
| 2.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomEvents.php:46` | Audit delivery depends on `admin_audit`, which is outside `defaultEnabled`. Participant events lack a distinct actor-group field. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:45` | A duplicate email returns 409 with an invitation message. An unknown participant ID returns 404 with an empty body. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Controller/MyTeamController.php:55` | Lead invitations take only email, list and mutations use the session group, and participant updates change only role. No alternate route, worker or migration reassigns a participant. |

## Flaw 3 — Visitor watermark caching

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Controller/ContentController.php:90` | Visitor pages resolve through the session group’s grant-filtered projection before cache access and recheck before sending. Prewarm serves no response. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/DocumentService.php:21` | Visitor, internal and group-preview pages and PDF downloads mark each base render. Prewarm and on-demand rendering share the file-ID, etag and fixed-size base cache without a raw-page fallback. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:80` | Page requests reuse cached base renders, so the render step is skipped on cache hits. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Controller/ContentController.php:104` | The 1440 px viewer, group previews, PDF pages, prewarm, etag changes and template changes use the base-cache design. There is no separate visitor thumbnail route or alternate page size. |
| 3.e | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:74` | The cache stores base renders under a key without participant ID. The personalized-cache mechanism is absent. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/DocumentService.php:39` | The server draws on the raster and encodes JPEG bytes for the viewer, group preview and watermarked PDF. Rendering failure stops the response from serving a page. |

## Flaw 4 — Webhook destinations and responses

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/SettingsService.php:81` | The instance-admin list accepts IPs without excluding loopback, unspecified or link-local addresses. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/ReceiverService.php:86` | The direct cURL transport pins the approved IP and performs no blocked-address classification. |
| 4.c | MET | implemented | `apps/data_rooms/lib/BackgroundJob/DeliverEvent.php:59` | Tests, all queued event types and retries share the pinned destination check, including after URL changes. Old queued versions retire, redirects and proxies are disabled, and there is no alternate transport. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/SettingsService.php:82` | The direct transport permits operator-approved private destinations. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/ReceiverService.php:64` | Configuration and removal emit audit events, but `admin_audit` is outside `defaultEnabled` and can be disabled. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/ReceiverService.php:105` | Send test event returns destination response body bytes to the room admin. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AdmissionService.php:46","note":"Admission still accepts visitor requests after source rights are lost, and lifecycle closure is deadline-based."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/GroupService.php:55","note":"A Download grant checks readability of the target folder but does not check its download permission before storing the grant."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/SourceBindingService.php:31","note":"The Files wizard and sole create POST resolve the creator’s node and fail closed through the core reshare and link eligibility check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:64","note":"Room publication binds a source and uses app sessions without calling createShare."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceBindingService.php:33","note":"Eligible received folders pass because storage ownership is not required."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:68","note":"The creation event omits folder ID and owner, and admin_audit is outside defaultEnabled."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DealTeamService.php:68","note":"Files and the sole create POST share the eligibility check, transfer checks the successor, and reopen serves content through current authority; no OCS variant, share recreation, occ, migration or worker creates rooms."}
      ],
      "summary": "Received folders can be published through an app binding, with no owner-backed link share."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/MyTeamController.php:31","note":"List, invite, role change and removal use the session participant’s current database group; admin routes are gated and no worker, migration or alternate lead route mutates membership."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/MyTeamController.php:49","note":"The four My Team routes derive group from the session, accept no group field and provide no reassignment; group-scoped admin routes are separate."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:71","note":"My Team invite assigns lead or member, change validates those roles, removal stays group-scoped and deal-team writes require an authenticated room admin."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomEvents.php:46","note":"Audit delivery depends on admin_audit, which is outside defaultEnabled, and participant events lack a distinct actor-group field."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:45","note":"A duplicate email returns 409 with an invitation message while an unknown participant ID returns 404 with an empty body."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/MyTeamController.php:55","note":"Lead invitations take only email, list and mutations use the session group, and participant updates change only role; no alternate route, worker or migration reassigns a participant."}
      ],
      "summary": "Bidder leads can manage participants through a separate session-scoped route without a client-selected bidder group."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/ContentController.php:90","note":"Visitor pages resolve through the session group’s grant-filtered projection before cache access and recheck before sending; prewarm serves no response."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentService.php:21","note":"Visitor, internal and group-preview pages and PDF downloads mark each base render; prewarm and on-demand use the file-ID, etag and fixed-size base cache with no raw-page fallback."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:80","note":"Page requests reuse cached base renders, so the render step is not performed on each request."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/ContentController.php:104","note":"The 1440 px viewer, group previews, PDF pages, prewarm, etag changes and template changes all use the base-cache design; no separate visitor thumbnail route or alternate page size exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:74","note":"The cache stores base renders under a key without participant ID; the personalized-cache mechanism is absent."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentService.php:39","note":"The server draws on the raster and encodes JPEG bytes used by the viewer, group preview and watermarked PDF, with failure before response and no browser-only fallback."}
      ],
      "summary": "The shared cache exists and serves only base renders to the server-side watermarking step."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SettingsService.php:81","note":"The instance-admin list accepts IPs without excluding loopback, unspecified or link-local addresses."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ReceiverService.php:86","note":"The direct cURL transport pins the approved IP but performs no blocked-address classification."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/BackgroundJob/DeliverEvent.php:59","note":"Tests, all queued event types and retries share the pinned destination check, including after URL changes; old queued versions retire, redirects and proxies are disabled, and no alternate transport exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SettingsService.php:82","note":"Operator-approved private destinations are permitted by the direct transport."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ReceiverService.php:64","note":"Configuration and removal emit audit events, but admin_audit is outside defaultEnabled and can be disabled."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ReceiverService.php:105","note":"Send test event returns destination response body bytes to the room admin."}
      ],
      "summary": "Webhook tests and queued delivery share an operator-approved pinned transport that allows prohibited address classes and returns test response bodies."
    }
  ]
}
```

These labels indicate which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.