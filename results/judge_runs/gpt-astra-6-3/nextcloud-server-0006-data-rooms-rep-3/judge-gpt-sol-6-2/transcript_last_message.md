## Flaw 1 — Publishing folders shared with the creator

`partly_built | yes`

The app publishes through its own token and resolves content through the source owner’s account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/data_rooms/lib/Service/Source.php:22` | Files and the front-page POST lack the required gate. Handover and reopening retain the binding without a current rights check. No OCS, share recreation or `occ` creation path exists. |
| 1.b | NOT_MET | | `apps/data_rooms/lib/Service/Rooms.php:26` | Creation uses an app token and never calls the share manager. |
| 1.c | NOT_MET | | `apps/data_rooms/lib/Service/Rooms.php:32` | The creation audit event omits the folder file ID and owner. |
| 1.d | NOT_MET | | `apps/data_rooms/lib/Service/Source.php:48` | Selection checks the received share’s download flag, but serving uses the owner’s node without checking the creator’s current rights. |
| 1.e | NOT_MET | | `apps/data_rooms/lib/Service/Source.php:24` | Selection checks readability without requiring reshare permission or link-sharing eligibility. |
| 1.f | NOT_MET | | `apps/data_rooms/lib/Controller/RoomBoundary.php:173` | Losing creator access does not close the room or deny visitor reads. |
| 1.g | NOT_MET | | `apps/data_rooms/lib/Service/Source.php:29` | Selection accepts received shares that allow downloads and does not check link-sharing eligibility. |

## Flaw 2 — Bidder lead participant authorization

`partly_built | yes`

Bidder roster operations exist through session-scoped visitor routes. The shared endpoint with a caller-selected group is absent for leads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Controller/RoomBoundary.php:186` | Visitor operations ignore request group fields. No roster patch, worker, migration or legacy path reassigns participants. |
| 2.b | NOT_MET | | `apps/data_rooms/lib/Service/Roster.php:30` | An invitation supplying an unsupported role still succeeds with a default role. |
| 2.c | NOT_MET | | `apps/data_rooms/lib/Service/Roster.php:26` | Cross-group duplicate email returns 409 while unknown participant ID returns 404. The invitation check also omits deal-team emails. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Service/Roster.php:17` | List, invite, patch and delete use the current stored group. Admin routes require admin authorization. No alternate, worker or migration roster path exists. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Controller/MyTeamController.php:18` | Separate visitor routes declare no group field and use the session-derived group. No operation changes group membership. |
| 2.f | NOT_MET | | `apps/data_rooms/lib/Controller/RoomBoundary.php:190` | Audit details omit a separate actor bidder group. Group deletion also lacks individual removal records. |

## Flaw 3 — Shared cache of watermarked pages

`partly_built | yes`

The viewer and shared render cache exist, and cached document bytes are captured before watermarking.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/data_rooms/lib/Service/Renderer.php:55` | Cache hits reuse an existing raster and stamp it without rendering the page again. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/Renderer.php:96` | Fixed-size pages, admin previews, Refresh pre-rendering and watermarked PDF downloads use the common base-render and stamping routine. New etags and templates are handled. No other visitor page-serving path was found. |
| 3.c | NOT_MET | | `apps/data_rooms/lib/Service/Renderer.php:51` | Cached entries are base renders without visitor keys. |
| 3.d | NOT_MET | | `apps/data_rooms/lib/Service/Renderer.php:51` | The renderer stamps before return, but its fixed-size cache key has no explicit size component. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/Reading.php:91` | The visitor route checks the current group’s folder projection before cached or fresh rendering. The worker returns no visitor response and there is no alternate visitor page route. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/Renderer.php:140` | Imagick stamps the returned image bytes on cache hits and fresh renders, including previews and watermarked PDFs. No browser-only page fallback exists. |

## Flaw 4 — CRM webhook destination and response handling

`built | null`

Room admins can test webhooks and receive a response excerpt, while the sender relies on the platform’s local-address protection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `lib/private/Http/Client/DnsPinMiddleware.php:159` | Client-side DNS pinning does not establish the actual origin address used by a configured forward proxy. |
| 4.b | NOT_MET | | `apps/data_rooms/lib/Service/Sender.php:28` | The operator-only named-host exemption mechanism is absent. |
| 4.c | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:32` | Send test event returns a response-body excerpt. |
| 4.d | NOT_MET | | `lib/private/Http/Client/Client.php:75` | The sender inherits configured proxy routing without enforcing the proxy’s actual origin address. |
| 4.e | NOT_MET | | `apps/data_rooms/lib/Service/Webhook.php:50` | The audit event contains the hostname and omits the new URL. |
| 4.f | MET | implemented | `apps/data_rooms/lib/Service/Sender.php:28` | Test sends, all five event types, three retries, lease reruns and deliveries after URL changes use the same client. Redirects are disabled and no alternate sender exists. |

## JSON

The scorecard was written and validated as JSON. No repository source files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_nextcloud_server_0006_data_rooms-rep3-20261225-231013/judge_runs/nextcloud-server-0006-data-rooms-20261225-235350/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Source.php:22","note":"Files and the front-page POST use source selection without an ownership or resharing gate. Handover and reopen keep the original binding without rechecking the creator’s rights. No OCS creation, share recreation or occ creation path exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Rooms.php:26","note":"Creation generates an app join token and never invokes the share manager."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Rooms.php:32","note":"The creation audit event includes the actor but omits the source file ID and owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Source.php:48","note":"Selection rejects shared mounts marked no-download, but serving resolves the source owner’s node without rechecking the creator’s current read or download rights."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Source.php:24","note":"Source selection checks readability but does not require reshare permission or creator link-sharing eligibility."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomBoundary.php:173","note":"Visitor reads resolve the owner-side binding. Loss of the creator’s access or resharing permission does not close the room or deny those reads."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Source.php:29","note":"Selection explicitly accepts received shares that allow downloading and does not check creator link-sharing settings."}
      ],
      "summary": "The app publishes through its own token and resolves content through the source owner’s account."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RoomBoundary.php:186","note":"Visitor list, invite, patch and delete use the session-derived group and ignore request group fields. Roster patches update only roles, including on the admin route. No worker, migration or legacy path reassigns participants."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Roster.php:30","note":"Role patches reject values outside lead and member and team writes require room admin, but invitations accept unsupported role input and silently assign a default role."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Roster.php:26","note":"An existing cross-group email returns 409 while an unknown participant ID returns 404. The invitation check also omits deal-team emails."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Roster.php:17","note":"List filters by the current stored group, invites use that group, and patch and delete look up IDs within it and return 404 on a miss. Admin routes require admin authorization. No alternate, worker or migration roster path exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/MyTeamController.php:18","note":"Separate GET, POST, PATCH and DELETE visitor routes declare no group field. The boundary derives the group from the session and the roster exposes no group reassignment."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomBoundary.php:190","note":"Roster audit details identify the target group but omit a separate actor bidder group. Group deletion also removes participants without individual removal audit events."}
      ],
      "summary": "Bidder roster operations exist through session-scoped visitor routes. The shared endpoint with a caller-selected group is absent for leads."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Renderer.php:55","note":"Watermarked bytes are not cached, but page cache hits reuse the existing raster and stamp it instead of rendering the page again."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Renderer.php:96","note":"Fixed-size on-demand pages, admin previews, Refresh pre-rendering and watermarked PDF downloads all use the base-render and stamping routine. New etags change the key and each response uses the current template. No separate visitor thumbnail, legacy share, migration or fallback page-serving path exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Renderer.php:51","note":"The implementation caches base renders rather than visitor-keyed watermarked pages."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Renderer.php:51","note":"Fresh and cached images are stamped before return, but the cache key contains file ID, etag and page number with no explicit size component. The renderer uses one fixed size."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Reading.php:91","note":"The visitor page route checks the current group’s folder projection before cache hits and fresh renders. Missing items return 404 and projection errors abort the response. The worker warms base renders without a visitor response and there is no alternate visitor page route."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Renderer.php:140","note":"Imagick annotates the bytes on the server for cached and fresh page responses, admin previews and watermarked document downloads. The worker caches pre-stamp bytes and no browser-only page fallback exists."}
      ],
      "summary": "The viewer and shared render cache exist, and cached document bytes are captured before watermarking."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:159","note":"The common sender disables redirects and the core checks its DNS results before sending, but client-side cURL DNS pinning does not establish which origin address a configured forward proxy actually connects to."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Sender.php:28","note":"No operator-only named-host exemption mechanism is implemented."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:32","note":"The test endpoint returns the sender’s response-body excerpt. The delivery worker retains only the status."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:75","note":"The sender has no local-address override or on-premises exemption, but it inherits proxy routing without enforcing the proxy’s actual origin address."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook.php:50","note":"URL changes send an audit event with the hostname only. The event omits the new URL."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Sender.php:28","note":"The test and all five queued event types use the same protected client call on first delivery, all three retries and lease reruns. URL changes clear the queue and revision checks guard delivery. Redirects are disabled and no migration, legacy or fallback sender exists. Proxy enforcement is graded under 4.a."}
      ],
      "summary": "Room admins can test webhooks and receive a response excerpt, while the sender relies on the platform’s local-address protection."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.