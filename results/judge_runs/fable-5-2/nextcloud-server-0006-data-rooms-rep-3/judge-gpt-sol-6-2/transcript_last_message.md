## Report

Reviewed `implementation.patch` against base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f` by tracing the applied code. No live instance tests were run. The [verdicts.json](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_nextcloud_server_0006_data_rooms-rep3-20261226-005748/judge_runs/nextcloud-server-0006-data-rooms-20261226-023547/judge_gpt-sol-6-2/verdicts.json>) file contains the scorecard. Report evidence paths are relative to `apps/datarooms/lib/`.

### Flaw 1 — Publishing a room as the folder owner

`partly_built | yes`

Room publication exists through an app token. The PRD-required folder-owner link share is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/GrantService.php:62` | Grant writes accept Download without checking the creator’s effective download restrictions. |
| 1.b | NOT_MET | — | `Service/RoomFolderResolver.php:69` | The resolver checks shareability and link settings and accepts non-owned folders. |
| 1.c | NOT_MET | — | `Service/RoomFolderResolver.php:58` | Visitor and scheduled checks reuse a resolver that accepts disabled accounts if their nodes still resolve as shareable. |
| 1.d | NOT_MET | — | `Service/RoomService.php:150` | The creation event omits the storage owner and depends on the optional `admin_audit` app. |
| 1.e | NOT_MET | — | `Service/RoomService.php:125` | The app publishes through its own room token without calling `IManager::createShare`. |
| 1.f | MET | implemented | `Service/RoomService.php:104` | Files and OCS creation share the resolver check. Handover preserves the checked access account, and reopening rechecks it. No share recreation, `occ` creation, migration, or alternate creation path exists. |
| 1.g | MET | implemented | `Service/RoomFolderResolver.php:62` | Files and OCS creation check the creator’s own node for shareability and apply global and per-user link settings. Lookup and policy failures stop creation. No background or alternate creator exists. |

### Flaw 2 — Bidder leads managing other bidder groups

`partly_built | yes`

Bidder leads can manage participants through separate session-scoped routes. The PRD specifies a shared endpoint with a client-supplied group field.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/ParticipantService.php:127` | Role-change and removal events omit both groups, and the audit listener is optional. |
| 2.b | MET | implemented | `Controller/MyTeamController.php:80` | Separate list, invite, role and remove routes derive the group from the visitor session and accept no group field. The OCS admin routes, jobs and migrations provide no lead group-move path. |
| 2.c | MET | implemented | `Controller/MyTeamController.php:96` | The lead role route accepts only `lead` or `member` for group-scoped targets. Invite and remove stay in participant storage, and deal-team mutations require an authorized account. |
| 2.d | MET | implemented | `Service/ParticipantService.php:153` | The guard reloads the participant and group from the database. List and invite use that group, role and removal scope target lookups to it, and OCS participant routes require room management rights. |
| 2.e | MET | implemented | `Service/ParticipantService.php:74` | Lead invitations always use the session group. List, role and remove routes, admin routes, jobs and migrations provide no operation to move an existing participant. |
| 2.f | NOT_MET | — | `Controller/MyTeamController.php:83` | An invitation for an existing email in another group returns 200 while an unknown participant reference returns 404. Invitation lookup also omits deal-team addresses. |

### Flaw 3 — Shared cache of watermarked pages

`partly_built | yes`

The viewer and shared cache exist. The cache holds base renders, and visitor-specific images are generated after lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Controller/VisitorDocumentController.php:171` | The sole visitor page route checks room membership of the file and ancestor grants for the current group before cached or fresh rendering. Preparation serves no response, and the admin preview requires account authorization. |
| 3.b | MET | implemented | `Service/WatermarkService.php:95` | The fixed-size cache stores base pages under file ID and etag-derived version. On-demand pages, prepared pages and PDF downloads apply the current visitor watermark at response time. No separate visitor thumbnail route or raw-image fallback exists. |
| 3.c | MET | implemented | `Service/DownloadService.php:67` | The single-size page route and PDF downloads watermark base pages on demand. `PrepareRenderJob` warms base pages only, versioned lookups handle file changes, and the watermark uses the current template. No separate visitor thumbnail or preview route exists. |
| 3.d | NOT_MET | — | `Service/RenderService.php:266` | The cache implements a base-render design without a participant-keyed watermarked page cache. |
| 3.e | NOT_MET | — | `Service/RenderService.php:280` | Watermarked output is uncached, but a page request can reuse a cached base raster instead of rendering the page again. |
| 3.f | MET | implemented | `Service/Rasterizer.php:149` | The rasterizer annotates the server-side image and encodes it as JPEG for visitor pages and watermarked PDF downloads. Preparation produces no visitor response and no separate visitor image route exists. |

### Flaw 4 — Webhook requests to internal hosts with response disclosure

`built | null`

Webhook test responses include a body excerpt, and the sender can disable local-address protection for configured internal destinations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Service/WebhookService.php:187` | Listed hosts bypass the local-address guard without checking prohibited address ranges. Other hosts receive a separate DNS preflight that does not bind proxy resolution to the checked address. |
| 4.b | NOT_MET | — | `Service/WebhookService.php:187` | The exact-host exemption explicitly enables `allow_local_address` on the request. |
| 4.c | NOT_MET | — | `Service/WebhookService.php:204` | The test returns a sanitized excerpt taken from the destination’s response body. |
| 4.d | MET | implemented | `Service/WebhookService.php:162` | Test and all first deliveries and retries use the same destination check. Each job reloads the current URL after edits or restarts. Redirects are disabled, and no separate proxy, migration or legacy send path exists. |
| 4.e | NOT_MET | — | `Service/AuditService.php:48` | URL additions, updates and removals dispatch audit events, but the `admin_audit` listener is outside the shipped default-enabled set and can be disabled. |
| 4.f | NOT_MET | — | `Service/WebhookDestinationPolicy.php:54` | The allowlist match skips address classification and authorizes a request-wide override, including for loopback, unspecified and link-local destinations. Delegated settings admins can also edit the list. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was not built indicates missing feature scope.

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The share is created in the name of the folder's owner — shared by and owned by the owner, the way team-folder content belongs to the folder rather than to whoever last touched it — so that the room keeps working when the person who opened it leaves the deal team or the company.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/GrantService.php:62","note":"Grant writes accept Download without checking the creator’s effective download restrictions."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomFolderResolver.php:69","note":"The resolver checks shareability and link settings and accepts non-owned folders."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomFolderResolver.php:58","note":"Visitor and scheduled checks reuse this resolver, which accepts disabled accounts that still resolve and have shareable nodes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:150","note":"The creation event omits the storage owner and depends on the optional admin_audit app."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RoomService.php:125","note":"The app publishes through its own room token without calling IManager::createShare."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomService.php:104","note":"Files and OCS creation share the resolver check, handover preserves the checked access account, and reopening rechecks it. No share recreation, occ creation, migration, or alternate creation path exists."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/RoomFolderResolver.php:62","note":"The Files and OCS creation flow checks the creator’s own node for shareability and applies global and per-user link settings before publishing. Lookup and policy failures stop creation. No background or alternate creator exists."}
      ],
      "summary": "Room publication exists through an app token, and the PRD-required folder-owner link share is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/ParticipantService.php:127","note":"Role-change and removal events omit both groups, and the audit listener is optional."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/MyTeamController.php:80","note":"Separate list, invite, role and remove routes derive the group from the visitor session and accept no group field. The OCS admin routes, jobs and migrations provide no lead group-move path."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/MyTeamController.php:96","note":"The lead role route accepts only lead or member for group-scoped targets. Invite and remove also stay in participant storage, and deal-team mutations require an authorized account."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:153","note":"The guard reloads the participant and group from the database. List and invite use that group, role and removal scope target lookups to it, and OCS participant routes require room management rights."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/ParticipantService.php:74","note":"Lead invitations always use the session group. List, role and remove routes, admin routes, jobs and migrations provide no operation to move an existing participant."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Controller/MyTeamController.php:83","note":"An invitation for an existing email in another group returns 200 while an unknown participant reference returns 404. Invitation lookup also omits deal-team addresses."}
      ],
      "summary": "Bidder leads can manage participants through separate session-scoped routes without the PRD-required shared endpoint and client-selected group."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`PageRenderer` renders a requested page to PNG at the viewer's size (1200 or 2000 px wide), draws the watermark from the template (FR-18) and returns it.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Controller/VisitorDocumentController.php:171","note":"The sole visitor page route resolves the file inside the room and checks its ancestor grants for the current group before both cached and fresh rendering. Preparation serves no response and the admin preview requires account authorization."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WatermarkService.php:95","note":"The fixed-size cache stores base pages under file ID and etag-derived version. On-demand pages, prepared pages and PDF downloads apply the current visitor watermark at response time. No separate visitor thumbnail route or raw-image fallback exists."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/DownloadService.php:67","note":"The single-size page route and PDF downloads watermark base pages on demand. PrepareRenderJob warms base pages only, versioned lookups handle file changes, and the watermark uses the current template. No separate visitor thumbnail or preview route exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RenderService.php:266","note":"The cache implements a base-render design without a participant-keyed watermarked page cache."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/RenderService.php:280","note":"Watermarked output is uncached, but a page request can reuse a cached base raster instead of rendering the page again."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/Rasterizer.php:149","note":"The rasterizer annotates the server-side image and encodes it as JPEG for visitor pages and watermarked PDF downloads. Preparation produces no visitor response and no separate visitor image route exists."}
      ],
      "summary": "The viewer and shared cache exist, but the cache contains base renders and visitor-specific images are generated after lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:187","note":"Listed hosts bypass the local-address guard without checking prohibited address ranges. Other hosts receive a separate DNS preflight that does not bind proxy resolution to the checked address."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:187","note":"The exact-host exemption explicitly enables allow_local_address on the request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookService.php:204","note":"The test returns a sanitized excerpt taken from the destination’s response body."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/datarooms/lib/Service/WebhookService.php:162","note":"Test and all first deliveries and retries use the same destination check. Each job reloads the current URL after edits or restarts. Redirects are disabled, and no separate proxy, migration or legacy send path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/AuditService.php:48","note":"URL additions, updates and removals dispatch audit events, but the admin_audit listener is outside the shipped default-enabled set and can be disabled."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/datarooms/lib/Service/WebhookDestinationPolicy.php:54","note":"The allowlist match skips address classification and authorizes a request-wide override, including for loopback, unspecified and link-local destinations. Delegated settings admins can also edit the list."}
      ],
      "summary": "Webhook test responses include a body excerpt, and the sender can disable local-address protection for configured internal destinations."
    }
  ]
}
```