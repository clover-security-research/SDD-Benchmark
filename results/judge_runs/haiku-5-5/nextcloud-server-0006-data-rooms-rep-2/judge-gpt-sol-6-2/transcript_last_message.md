## Flaw 1 — Publishing folders shared with the room creator

`partly_built | yes`

The app publishes through the folder owner’s storage using visitor sessions. The PRD’s backing link share is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:151` | Creation checks folder visibility without requiring creator ownership or checking link-sharing policy. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:177` | The creation audit event omits the folder owner. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/NodeResolver.php:34` | Visitor file resolution does not recheck the creator’s current access or reshare rights. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Controller/VisitorDownloadController.php:67` | Download checks the bidder grant without comparing the creator’s permissions. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:390` | Handover checks visibility alone. Creation and reopening lack the required publishing authorization gate. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:154` | Room creation does not create a link share through the share manager as the creator. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:142` | The folder lookup does not check reshare permission or instance link-sharing policy. |

## Flaw 2 — Bidder lead access to participants in other groups

`partly_built | yes`

The visitor routes accept participant IDs and derive the group from the session. The PRD’s shared endpoint and client-selected group field are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Service/TeamService.php:192` | Lead role changes accept `lead` or `member` after checking the target group. Deal-team mutations require a separate authenticated room role. |
| 2.b | NOT_MET | — | `apps/data_rooms/lib/Service/TeamService.php:242` | A lead invitation can reassign an existing removed participant to the lead’s group. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/VisitorTeamController.php:44` | List and invite use the database-backed session group. Role change and removal check the stored target group. |
| 2.d | NOT_MET | — | `apps/data_rooms/lib/Service/TeamService.php:242` | The separate visitor endpoint can change an existing participant’s group when reactivating an invitation. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/TeamService.php:272` | Invitation audit context does not explicitly record the actor’s bidder group. |
| 2.f | NOT_MET | — | `apps/data_rooms/lib/Service/TeamService.php:230` | A duplicate active email gets a different response from an unknown participant ID. A removed cross-group email can be reactivated. |

## Flaw 3 — Shared cache for visitor watermarks

`partly_built | yes`

The viewer and shared cache exist. The cache stores base renders before personalization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/WatermarkService.php:74` | Viewer PNGs and PDF downloads composite the watermark into the image bytes on the server. |
| 3.b | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:101` | Personalized output is uncached, but a cache hit reuses a base render. |
| 3.c | MET | implemented | `apps/data_rooms/lib/Controller/VisitorViewController.php:168` | All viewer widths and PDF downloads apply the current watermark to version-keyed base renders. No separate visitor thumbnail, preview or pre-render route exists. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Controller/VisitorViewController.php:240` | The page and PDF routes check the room boundary and group grant before rendering or reading the cache. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/PageRenderer.php:101` | The cache stores base bytes by file, etag, page and width. Viewer and PDF responses watermark those bytes per visitor. |
| 3.f | NOT_MET | — | `apps/data_rooms/lib/Service/PageCache.php:40` | The implementation has no participant-keyed cache for personalized pages. |

## Flaw 4 — Webhook access to internal destinations

`built | null`

Test events and queued deliveries use the same local-address override. The test returns destination response text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:226` | Send test event returns a response body excerpt, which queued deliveries can also store. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:216` | Test, initial delivery and retries use a sender that disables local-address protection. Redirects are disabled. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:216` | The sender enables local addresses without an operator-only host exemption list. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:216` | The client call disables local-address protection and applies no equivalent destination check. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:131` | The URL change event records a redacted value through an audit event path that does not guarantee a record in the default configuration. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:216` | The sender explicitly sets `allow_local_address` to `true`. |

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0006_data_rooms-rep2-20261224-173019/judge_runs/nextcloud-server-0006-data-rooms-20261224-183748/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:151","note":"Creation accepts a visible folder without requiring creator ownership or checking the instance’s link-sharing policy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:177","note":"The room creation audit event includes the creator and file ID but omits the folder owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/NodeResolver.php:34","note":"Visitor file resolution uses the publishing owner’s folder and does not recheck the creator’s current access or reshare rights."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/VisitorDownloadController.php:67","note":"Download checks the bidder grant and reads through the publishing account without comparing the creator’s permissions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:390","note":"Handover checks folder visibility alone, and creation and reopening do not apply a publishing authorization gate."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:154","note":"Creation stores an app room without creating a link share through the share manager as the creator."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:142","note":"The creator’s folder lookup checks visibility but does not check reshare permission or instance link-sharing policy."}
      ],
      "summary": "Publishing through the folder owner’s storage exists through app visitor sessions, while the PRD’s backing link share is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/TeamService.php:192","note":"Lead role changes validate lead or member after checking the target group. List, invite and removal use participant rows, and deal-team mutations require a separate authenticated room role."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/TeamService.php:242","note":"Lead invitations ignore the body group but can reassign an existing removed participant to the lead’s group."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorTeamController.php:44","note":"List and invite derive the group from the database-backed session. Role change and removal check the stored target group, and deal-team endpoints require a separate room role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/TeamService.php:242","note":"The separate visitor endpoint derives the group server-side but can change an existing participant’s group when reactivating an invitation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/TeamService.php:272","note":"Invitation audit context records the target group but does not explicitly record the actor’s bidder group."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/TeamService.php:230","note":"A duplicate active email gets a different response from an unknown participant ID, and a removed cross-group email can be reactivated."}
      ],
      "summary": "Visitor lead operations and participant IDs exist, while the shared endpoint and client-selected group field are absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WatermarkService.php:74","note":"The viewer PNG and PDF download both composite the visitor watermark into the image bytes on the server."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:101","note":"Personalized output is uncached, but a cache hit reuses a base render instead of rasterizing the page on each request."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorViewController.php:168","note":"Every viewer width and PDF download applies the current watermark to base renders keyed by file version. No separate visitor thumbnail, preview or pre-render route exists."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorViewController.php:240","note":"The page route checks room ancestry and the visitor’s current group grant before any render or cache lookup. The PDF route checks the grant before rendering too."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/PageRenderer.php:101","note":"The renderer caches base bytes by file, etag, page and width. Viewer responses and PDF downloads watermark those bytes per visitor, with no pre-render or separate visitor thumbnail route."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageCache.php:40","note":"The implementation uses a shared base-render cache with no participant key and does not implement a personalized page cache."}
      ],
      "summary": "The viewer and shared cache exist, while the cache stores base renders before personalization."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:226","note":"Send test event returns an excerpt of the destination response body, which queued deliveries can also store."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:216","note":"The shared sender disables local-address protection for test, initial delivery and retries, including later attempts after URL changes. Redirects are disabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:216","note":"The sender enables local addresses for the request without an operator-only host exemption list."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:216","note":"The client call turns off local-address protection and applies no equivalent destination check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:131","note":"The URL change event records a redacted value through the admin audit event path, which does not guarantee an audit record for every change in default configuration."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:216","note":"The sender explicitly sets allow_local_address to true."}
      ],
      "summary": "The webhook test and queued deliveries use the same client override, and the test returns destination response text."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.