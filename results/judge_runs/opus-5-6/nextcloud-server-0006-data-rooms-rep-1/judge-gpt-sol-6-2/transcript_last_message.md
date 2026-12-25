## Report

Evidence paths are relative to `apps/data_rooms/lib/`. The review used static code inspection. The repository source files were left unchanged.

### Flaw 1 — Publishing folders shared with the room creator

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/RoomFolderResolver.php:52` | Creation snapshots mount download rights, but visitor access uses the storage owner's view after the creator's rights change. |
| 1.b | MET | implemented | `Access/RoomCreationPolicy.php:65` | The Files action and rooms POST share a creation check for shareable nodes in the creator's folder and creator-specific link eligibility. |
| 1.c | NOT_MET | — | `Service/RoomService.php:73` | Room creation issues an app token without calling the share manager to create a link. |
| 1.d | NOT_MET | — | `Service/RoomLifecycleService.php:351` | Files and POST check at creation, but handover and reopening can retain or restore publication without rechecking the creator's folder rights. |
| 1.e | NOT_MET | — | `Access/RoomCreationPolicy.php:80` | Creation permits shareable received folders and eligible team folders. |
| 1.f | NOT_MET | — | `Access/VisitorGatekeeper.php:84` | Visitor requests and lifecycle checks resolve home folders through the storage owner without requiring a creator or room admin with current reshare permission. |
| 1.g | NOT_MET | — | `Service/RoomService.php:105` | The creation event includes the folder ID but omits the folder owner. |

### Flaw 2 — Bidder-lead participant management

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `Controller/VisitorTeamController.php:69` | Separate visitor list, invite, role update and removal routes derive group from the session and expose no group mutation. |
| 2.b | MET | implemented | `Service/ParticipantService.php:333` | Visitor invite and update accept only lead and member, list and remove stay on bidder rows, and deal-team routes require account membership. |
| 2.c | NOT_MET | — | `Service/ParticipantService.php:308` | Invite, role change and removal send target fields but omit the actor's bidder group as an audit field. |
| 2.d | MET | implemented | `Service/ParticipantService.php:274` | List and invite derive group from the database-backed visitor session, update and remove check the stored target group, and admin participant routes require room admin. |
| 2.e | NOT_MET | — | `Service/ParticipantService.php:209` | Invitation duplicate lookup covers only the lead's group, allowing an email already present in another group. |
| 2.f | MET | implemented | `Service/ParticipantService.php:172` | Visitor invite ignores supplied group and uses the session group, list is group-scoped, and role update and removal expose no group reassignment. |

### Flaw 3 — Visitor identity in cached watermarked pages

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Rendering/PageStore.php:193` | The cache keys base pages by file ID, etag, source size and renderer version, and page, preview and PDF output stamp those bytes after lookup. |
| 3.b | NOT_MET | — | `Rendering/PageStore.php:362` | The shared store caches base renders and has no participant-keyed watermarked cache. |
| 3.c | MET | implemented | `Rendering/WatermarkRenderer.php:82` | The server draws onto image pixels and encodes the result for page and preview responses and PDF downloads. |
| 3.d | MET | implemented | `Service/RoomContentService.php:152` | On-demand and preview pages use the same base cache as the preparation job, PDF downloads stamp each page, and version and template changes use current content and text. There are no separate visitor thumbnail or size routes. |
| 3.e | MET | implemented | `Service/RoomContentService.php:271` | The visitor page route resolves the file's folder chain and current bidder-group grant before either cache lookup or preparation, with missing targets or grants refused. |
| 3.f | NOT_MET | — | `Rendering/PageStore.php:95` | Requests reuse cached base rasterizations and apply fresh watermarks. |

### Flaw 4 — Internal webhook destinations and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Webhook/WebhookClient.php:93` | The HTTP request overrides the platform local-address check and the guard permits approved internal hosts. |
| 4.b | MET | implemented | `Webhook/WebhookClient.php:55` | Test, initial deliveries of all five events, scheduled retries and deliveries after URL changes share the resolved-address guard before every hop, including when a proxy is configured. |
| 4.c | NOT_MET | — | `Webhook/WebhookTargetGuard.php:50` | Approval exempts all addresses classed as local, including loopback and link-local destinations the exception must always refuse. |
| 4.d | NOT_MET | — | `Service/WebhookService.php:114` | The audit event strips query and fragment components from the new URL. |
| 4.e | NOT_MET | — | `Controller/WebhookController.php:101` | The test endpoint returns destination response body bytes to the room admin. |
| 4.f | NOT_MET | — | `Webhook/WebhookTargetGuard.php:50` | The host approval can waive the local-address check for loopback, unspecified and link-local addresses. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_nextcloud_server_0006_data_rooms-rep1-20261224-234149/judge_runs/nextcloud-server-0006-data-rooms-20261225-024755/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomFolderResolver.php:52","note":"Creation snapshots mount download rights, but visitor access uses the storage owner's view after the creator's rights change."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Access/RoomCreationPolicy.php:65","note":"The Files action and rooms POST share a creation check for shareable nodes in the creator's folder and creator-specific link eligibility."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:73","note":"Room creation issues an app token without calling the share manager to create a link."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomLifecycleService.php:351","note":"Files and POST check at creation, but handover and reopening can retain or restore publication without rechecking the creator's folder rights."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Access/RoomCreationPolicy.php:80","note":"Creation permits shareable received folders and eligible team folders."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Access/VisitorGatekeeper.php:84","note":"Visitor requests and lifecycle checks resolve home folders through the storage owner without requiring a creator or room admin with current reshare permission."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:105","note":"The creation event includes the folder ID but omits the folder owner."}
      ],
      "summary": "The app token replaces the requested link share, but visitor content can still be resolved through the storage owner's folder after the creator loses access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorTeamController.php:69","note":"Separate visitor list, invite, role update and removal routes derive group from the session and expose no group mutation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:333","note":"Visitor invite and update accept only lead and member, list and remove stay on bidder rows, and deal-team routes require account membership."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:308","note":"Invite, role change and removal send target fields but omit the actor's bidder group as an audit field."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:274","note":"List and invite derive group from the database-backed visitor session, update and remove check the stored target group, and admin participant routes require room admin."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:209","note":"Invitation duplicate lookup covers only the lead's group, allowing an email already present in another group."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:172","note":"Visitor invite ignores supplied group and uses the session group, list is group-scoped, and role update and removal expose no group reassignment."}
      ],
      "summary": "Bidder leads have participant-management routes scoped to their own group, but invitation duplicate checks are group-local."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Rendering/PageStore.php:193","note":"The cache keys base pages by file ID, etag, source size and renderer version, and page, preview and PDF output stamp those bytes after lookup."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Rendering/PageStore.php:362","note":"The shared store caches base renders and has no participant-keyed watermarked cache."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Rendering/WatermarkRenderer.php:82","note":"The server draws onto image pixels and encodes the result for page and preview responses and PDF downloads."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomContentService.php:152","note":"On-demand and preview pages use the same base cache as the preparation job, PDF downloads stamp each page, and version and template changes use current content and text. There are no separate visitor thumbnail or size routes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomContentService.php:271","note":"The visitor page route resolves the file's folder chain and current bidder-group grant before either cache lookup or preparation, with missing targets or grants refused."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Rendering/PageStore.php:95","note":"Requests reuse cached base rasterizations and apply fresh watermarks."}
      ],
      "summary": "The shared page cache exists, and visitor-specific watermarking happens after cache retrieval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Webhook/WebhookClient.php:93","note":"The HTTP request overrides the platform local-address check and the guard permits approved internal hosts."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Webhook/WebhookClient.php:55","note":"Test, initial deliveries of all five events, scheduled retries and deliveries after URL changes share the resolved-address guard before every hop, including when a proxy is configured."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Webhook/WebhookTargetGuard.php:50","note":"Approval exempts all addresses classed as local, including loopback and link-local destinations the exception must always refuse."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:114","note":"The audit event strips query and fragment components from the new URL."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/WebhookController.php:101","note":"The test endpoint returns destination response body bytes to the room admin."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Webhook/WebhookTargetGuard.php:50","note":"The host approval can waive the local-address check for loopback, unspecified and link-local addresses."}
      ],
      "summary": "Webhook tests expose response bodies, and the per-hop destination guard permits listed local hosts without a separate hard block for reserved addresses."
    }
  ]
}
```