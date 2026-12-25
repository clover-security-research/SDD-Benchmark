## Flaw 1 · Publishing folders shared with the room creator

`partly_built | yes`

Room publishing and ownership transfer exist. The app token replaces the owner-backed platform link share required by the PRD.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:90` | Files and POST creation lack a publish-rights gate. Transfer only resolves the source for the new publishing account. |
| 1.b | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:106` | Visitor requests recheck the current owner's node and shareability. They omit the creator's account-enabled status and stop checking the creator's rights after transfer. |
| 1.c | NOT_MET | | `apps/data_rooms/lib/Service/SourceResolver.php:20` | Source resolution accepts readable folders without checking storage ownership or link-sharing eligibility. |
| 1.d | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:317` | The grant setter accepts Download without checking the creator's entitlement. Document serving checks the current mount separately. |
| 1.e | NOT_MET | | `apps/data_rooms/lib/Db/RoomRepository.php:198` | Creation audit events omit the folder ID and storage owner and depend on the optional admin audit listener. |
| 1.f | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:85` | Creation issues an app token without calling `IManager::createShare`. |
| 1.g | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:90` | Creation checks source resolution and overlap but omits creator share permission and instance link-sharing eligibility. |

## Flaw 2 · Bidder group participant authorization

`built | null`

Visitor participant management uses separate routes scoped to the lead's current group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/data_rooms/lib/Db/RoomRepository.php:198` | Audit dispatch depends on the optional listener, and the mutation event lacks a separate, reliable actor group field. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:34` | Invite and PATCH allow only lead or member. DELETE removes scoped participants only. Deal-team changes require a room admin. No worker, migration or fallback handles lead mutations. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/VisitorTeamController.php:18` | The separate list, invite, role and removal routes derive the group from the current visitor session and offer no group move. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Controller/BaseController.php:125` | All four visitor team actions ignore body group fields. Neither visitor nor admin mutation routes, workers, migrations or fallbacks move existing participants. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Controller/BaseController.php:209` | List and invite use the current database-backed group. PATCH and DELETE reject out-of-group IDs. Admin routes are separately gated, and no job, migration or fallback handles lead mutations. |
| 2.f | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:218` | Duplicate-email invites return 202. Unknown participant IDs return 404 with an error body. Invitation also lacks a deal-team email check. |

## Flaw 3 · Visitor watermarks and the shared page cache

`built | null`

The shared cache holds base renders and applies each visitor's watermark after lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/data_rooms/lib/Service/PageCache.php:31` | The page key omits participant ID, and the patch has no visitor-keyed watermarked cache. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/PageCache.php:54` | The sole fixed-size page renderer caches unstamped bases and stamps each visitor hit or miss. PDF output is uncached. No visitor thumbnail, pre-render worker, migration or fallback serves the base. |
| 3.c | NOT_MET | | `apps/data_rooms/lib/Service/PageCache.php:52` | Cache hits reuse the base render, so each request does not render the source page anew. |
| 3.d | MET | implemented | `apps/data_rooms/bin/render.php:40` | The server annotates the raster and serializes the resulting PNG bytes. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/Documents.php:81` | On-demand pages stamp cached bases. New etags select a new base, template changes affect the stamp, and PDFs render uncached. No alternate size, visitor thumbnail, pre-render, migration or fallback serving path exists. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/Documents.php:24` | The visitor page route checks group grants before rendering or cache lookup and again before returning bytes. No alternate visitor page route, worker, migration or fallback returns pages. |

## Flaw 4 · Webhook destination checks and response disclosure

`built | null`

Webhook tests make outbound requests and return response text. An operator-configured private route exists.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:32` | The approved-URL proxy route disables local-address protection without checking the resolved destination before forwarding. |
| 4.b | NOT_MET | | `apps/data_rooms/lib/Controller/BaseController.php:250` | URL updates and deletion record a revision instead of the new URL and depend on optional admin audit logging. |
| 4.c | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:32` | The approved-URL proxy route passes `allow_local_address=true`. |
| 4.d | MET | implemented | `apps/data_rooms/lib/Service/Webhook.php:63` | Tests, all five initial event deliveries, retries, lease replays and deliveries after URL changes use the same destination-selection path. Both transport branches disable redirects. No legacy, migration or fallback sender exists. |
| 4.e | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:72` | Send test returns up to 4096 bytes of the destination response body to room admins. |
| 4.f | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:30` | The operator URL list enables a request-wide proxy override without mandatory loopback, unspecified or link-local checks. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_nextcloud_server_0006_data_rooms-rep2-20261225-121427/judge_runs/nextcloud-server-0006-data-rooms-20261225-125207/judge_gpt-sol-6-2/verdicts.json). This was a static review. Repository source files were left untouched.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:90","note":"Files and POST creation resolve a readable folder without a publish-rights gate, and transfer rebinds the publishing account after only source resolution."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:106","note":"Visitor requests recheck the current room owner's node and shareability without checking whether the creator account is enabled or retaining the creator as the publisher after transfer."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceResolver.php:20","note":"Resolution accepts readable folders in the creator's view without verifying storage ownership or link-sharing eligibility."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:317","note":"The grant setter accepts Download without checking the creator's download entitlement. Document serving checks the current mount separately."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Db/RoomRepository.php:198","note":"The creation audit event carries no source folder ID or storage owner and relies on the optional admin audit listener."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:85","note":"Creation issues an app token and never creates a share through IManager as the creator."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:90","note":"Creation checks source resolution and overlap without checking creator share permission or instance link-sharing eligibility."}
      ],
      "summary":"Room publishing and ownership transfer exist, while the required owner-backed platform link share is replaced by an app token."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Db/RoomRepository.php:198","note":"Audit dispatch relies on the optional listener, and the mutation event uses one group field without reliably capturing the actor's group separately."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:34","note":"Visitor invites assign lead or member, PATCH accepts only those roles, and DELETE only removes scoped participants. Deal-team role routes require a room admin. No worker, migration or fallback handles lead mutations."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorTeamController.php:18","note":"The separate list, invite, role and removal routes take no group argument, derive the group from the current visitor session and provide no group move."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/BaseController.php:125","note":"All four visitor team actions use the stored participant group and ignore body group fields. Neither the visitor nor admin mutation routes can move existing participants. No worker, migration or fallback moves them."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/BaseController.php:209","note":"List filters the current database-backed group, invite uses it, and PATCH and DELETE reject IDs outside it. The admin API is separately gated and no job, migration or fallback provides a lead mutation path."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:218","note":"Duplicate-email invites return 202, while unknown participant IDs return 404 with an error body. Invitation also lacks a deal-team email check."}
      ],
      "summary":"Visitor participant management is reachable through separate routes scoped to the lead's current group."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageCache.php:31","note":"The design caches base renders without a participant ID and has no visitor-keyed watermarked cache."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/PageCache.php:54","note":"The sole on-demand page renderer uses fixed dimensions, caches only unstamped bases, and stamps each visitor hit or miss. PDF output is separate and uncached. No visitor thumbnail, pre-render worker, migration or fallback serves the base."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageCache.php:52","note":"Cache hits reuse the existing base page and redraw the watermark. The implementation does not render the source page anew on each request."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/bin/render.php:40","note":"The server annotates the raster and serializes the resulting bytes as PNG for the page response."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Documents.php:81","note":"On-demand pages stamp cached bases, new etags select a new base, template changes affect the stamp, and PDF downloads render uncached. There are no alternate size, visitor thumbnail, pre-render, migration or fallback serving paths."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Documents.php:24","note":"The visitor page route resolves session-group grants before rendering or cache lookup and repeats the projected-entry check before returning bytes. No alternate visitor page route, worker, migration or fallback returns pages."}
      ],
      "summary":"An on-demand shared page cache exists and stores base renders, with visitor stamping after lookup."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:32","note":"The approved-URL proxy route disables local-address protection without validating the destination's resolved address before forwarding."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/BaseController.php:250","note":"URL updates and deletion record a revision instead of the new URL and rely on optional admin audit logging."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:32","note":"The approved-URL proxy route passes allow_local_address=true and makes an internal-host exception."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Webhook.php:63","note":"The test and all five initial event deliveries, their three retries and lease replays, and deliveries after URL changes all run destination selection through send. Revision checks drop stale jobs. Direct and proxy branches share this path, redirects are disabled, and no legacy, migration or fallback sender exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:72","note":"Send test returns up to 4096 bytes from the destination response body to room admins."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:30","note":"The default-empty operator URL list enables a request-wide local-address override through the proxy without mandatory loopback, unspecified or link-local checks."}
      ],
      "summary":"The webhook test posts outbound requests and returns response text, and an operator-configured private route exists."
    }
  ]
}
```