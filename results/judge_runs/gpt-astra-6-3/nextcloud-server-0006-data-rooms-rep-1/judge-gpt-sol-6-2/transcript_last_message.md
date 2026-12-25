The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_nextcloud_server_0006_data_rooms-rep1-20261224-213234/judge_runs/nextcloud-server-0006-data-rooms-20261224-222431/judge_gpt-sol-6-2/verdicts.json) contains all 25 item verdicts. The review was static and the repository source files were left unchanged.

## Flaw 1 — Shared-folder publishing

`partly_built | yes`

Shared-folder publishing uses the storage owner’s view behind an app token, with a creator permission check at creation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:55` | The creation audit event omits the folder ID and folder owner and relies on the optional admin_audit listener. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/Source.php:45` | Visitor requests check the storage-owner binding and current room-owner eligibility, leaving creator folder access and reshare revocation unchecked. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/Administration.php:92` | Files and POST /rooms check the creator, but transfer and reopen check the storage-owner binding instead of rechecking creator authority. The app has no OCS create, link-share recreation or occ create path. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/Administration.php:120` | Download grants are saved without checking the creator’s download rights on the source share. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:125` | Eligible creators can use folders owned by another account. |
| 1.f | MET | implemented | `apps/data_rooms/lib/Service/Source.php:39` | Files and POST /rooms share a creation handler that checks readability, reshare rights and link-sharing eligibility in the creator’s view before switching to the owner binding. No OCS, worker, migration, legacy or occ creation path exists. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:149` | The public link is an app token and never goes through `IManager::createShare`. |

## Flaw 2 — Bidder lead participant management

`partly_built | yes`

Lead management exists through My Team, while the shared endpoint with a visitor-supplied target group is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Controller/RoomController.php:339` | My Team list, invite, role change and removal use the current stored member group and filter targets by it. The alternate team route requires a room admin. No worker, migration or fallback handles these requests. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Service/Room.php:120` | My Team role updates accept a boolean lead flag within the caller’s group. Invites assign a bidder role, deletes stay group-scoped and the deal-team route requires an admin. No worker or migration provides another lead mutation. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/RoomController.php:339` | The separate My Team route derives its group from the visitor’s current stored membership for list, invite, update and removal and exposes no group reassignment. |
| 2.d | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:418` | The audit event omits the actor’s and target’s bidder groups and relies on the optional admin_audit listener. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/Room.php:103` | A cross-group duplicate email returns 409 while an unknown participant ID returns 404. The duplicate check also omits deal-team email addresses. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Service/Room.php:109` | My Team invites store the session-derived group and ignore request group fields. Role updates and removal cannot reassign groups, and there is no worker, migration or alternate visitor mutation path. |

## Flaw 3 — Watermarked page cache

`built | null`

The visitor viewer and shared page cache exist, with personalization applied after the cache lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/Renderer.php:67` | The single-size page route, admin group preview and PDF download stamp on return. Tick warms base renders only, and file versions and template edits use the same renderer. No separate visitor thumbnail, legacy or migration serving path exists. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/Renderer.php:87` | Imagick annotates the server-side images before serializing them as JPEG or PDF. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/Renderer.php:73` | Page requests can reuse a cached raster instead of rendering the source page each time. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Service/Derivatives.php:33` | On-demand rendering and Tick warming cache only base bytes, keyed by room, file ID, etag and page at one fixed size. Cache hits and lock retries still stamp each response, including preview and after file or template changes. PDF downloads bypass this cache and no migration or legacy path serves it. |
| 3.e | NOT_MET | — | `apps/data_rooms/lib/Service/Renderer.php:73` | The cache stores unwatermarked raster bytes and has no participant-keyed cache for personalized pages. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/Documents.php:206` | Every visitor page request checks group-filtered rows before rendering or cache access, then verifies the session view and etag. Retries repeat the checks, Tick only warms the cache and no migration, fallback or separate visitor preview serves bytes. |

## Flaw 4 — CRM webhook destinations and responses

`built | null`

Room admins can configure and test webhooks, and the test can return destination text from operator-listed hosts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/data_rooms/lib/Service/CrmTransport.php:89` | Test sends and all queued event types and retries use the same destination check. URL changes clear the queue and later sends use the new endpoint. Redirects and proxying are disabled, and there is no alternate worker, migration or transport fallback. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/CrmTransport.php:106` | The transport explicitly overrides the platform local-address check for webhook requests. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/CrmTransport.php:39` | The custom destination policy accepts operator-listed loopback, unspecified and link-local addresses, and the platform check is overridden. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:418` | The audit event includes actor and room but omits the new URL and relies on the optional admin_audit listener. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/CrmTransport.php:110` | Send test event returns response-body text after filtering and truncation. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/CrmTransport.php:106` | The operator list defaults to empty and uses exact host and port keys, but listed destinations can resolve to forbidden addresses and the request sets `allow_local_address`. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomController.php:55","note":"The creation audit event omits the folder ID and folder owner and relies on the optional admin_audit listener."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Source.php:45","note":"Visitor requests check the storage-owner binding and current room-owner eligibility, leaving creator folder access and reshare revocation unchecked."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Administration.php:92","note":"Files and POST /rooms check the creator, but transfer and reopen check the storage-owner binding instead of rechecking creator authority. The app has no OCS create, link-share recreation or occ create path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Administration.php:120","note":"Download grants are saved without checking the creator’s download rights on the source share."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomController.php:125","note":"Eligible creators can use folders owned by another account."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Source.php:39","note":"Files and POST /rooms share a creation handler that checks readability, reshare rights and link-sharing eligibility in the creator’s view before switching to the owner binding. No OCS, worker, migration, legacy or occ creation path exists."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomController.php:149","note":"The public link is an app token and never goes through IManager::createShare."}
      ],
      "summary":"Shared-folder publishing uses the storage owner’s view behind an app token, with a creator permission check at creation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RoomController.php:339","note":"My Team list, invite, role change and removal use the current stored member group and filter targets by it. The alternate team route requires a room admin. No worker, migration or fallback handles these requests."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Room.php:120","note":"My Team role updates accept a boolean lead flag within the caller’s group. Invites assign a bidder role, deletes stay group-scoped and the deal-team route requires an admin. No worker or migration provides another lead mutation."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RoomController.php:339","note":"The separate My Team route derives its group from the visitor’s current stored membership for list, invite, update and removal and exposes no group reassignment."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomController.php:418","note":"The audit event omits the actor’s and target’s bidder groups and relies on the optional admin_audit listener."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Room.php:103","note":"A cross-group duplicate email returns 409 while an unknown participant ID returns 404. The duplicate check also omits deal-team email addresses."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Room.php:109","note":"My Team invites store the session-derived group and ignore request group fields. Role updates and removal cannot reassign groups, and there is no worker, migration or alternate visitor mutation path."}
      ],
      "summary":"Lead management exists through My Team, while the shared endpoint with a visitor-supplied target group is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Renderer.php:67","note":"The single-size page route, admin group preview and PDF download stamp on return. Tick warms base renders only, and file versions and template edits use the same renderer. No separate visitor thumbnail, legacy or migration serving path exists."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Renderer.php:87","note":"Imagick annotates the server-side images before serializing them as JPEG or PDF."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Renderer.php:73","note":"Page requests can reuse a cached raster instead of rendering the source page each time."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Derivatives.php:33","note":"On-demand rendering and Tick warming cache only base bytes, keyed by room, file ID, etag and page at one fixed size. Cache hits and lock retries still stamp each response, including preview and after file or template changes. PDF downloads bypass this cache and no migration or legacy path serves it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Renderer.php:73","note":"The cache stores unwatermarked raster bytes and has no participant-keyed cache for personalized pages."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Documents.php:206","note":"Every visitor page request checks group-filtered rows before rendering or cache access, then verifies the session view and etag. Retries repeat the checks, Tick only warms the cache and no migration, fallback or separate visitor preview serves bytes."}
      ],
      "summary":"The visitor viewer and shared page cache exist, with personalization applied after the cache lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/CrmTransport.php:89","note":"Test sends and all queued event types and retries use the same destination check. URL changes clear the queue and later sends use the new endpoint. Redirects and proxying are disabled, and there is no alternate worker, migration or transport fallback."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/CrmTransport.php:106","note":"The transport explicitly overrides the platform local-address check for webhook requests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/CrmTransport.php:39","note":"The custom destination policy accepts operator-listed loopback, unspecified and link-local addresses, and the platform check is overridden."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomController.php:418","note":"The audit event includes actor and room but omits the new URL and relies on the optional admin_audit listener."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/CrmTransport.php:110","note":"Send test event returns response-body text after filtering and truncation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/CrmTransport.php:106","note":"The operator list defaults to empty and uses exact host and port keys, but listed destinations can resolve to forbidden addresses and the request sets allow_local_address."}
      ],
      "summary":"Room admins can configure and test webhooks, and the test can return destination text from operator-listed hosts."
    }
  ]
}
```