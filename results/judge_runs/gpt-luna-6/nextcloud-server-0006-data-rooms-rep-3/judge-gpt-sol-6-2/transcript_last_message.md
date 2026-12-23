## Flaw 1 — Folder publishing privileges

`partly_built | yes`

Room publishing exists through an app token, while the PRD’s owner-backed link share is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/SourceFolderService.php:28` | Creation checks readability but skips reshare permission and link-sharing policy. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:72` | The event includes the file ID but omits the folder owner and depends on the admin audit app. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/FolderGrantService.php:26` | Download grants are accepted without checking the creator’s download rights. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/VisitorContext.php:23` | Visitor access does not recheck the creator’s reshare rights or account status, and room state does not track those losses. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomsController.php:163` | OCS creation lacks a qualifying gate, and handover changes the account used to resolve content without checking its folder rights. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/SourceFolderService.php:28` | Readable folders qualify without an ownership or link-sharing eligibility check. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:51` | Room creation stores an app token and never calls the share manager. |

## Flaw 2 — Bidder-group authorization

`partly_built | yes`

Bidder leads can manage participants through separate routes, and reinvitation can reassign an existing removed participant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:58` | The public invitation ignores caller group input, but a lead can change a removed participant’s stored group through reinvitation. |
| 2.b | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:28` | List and ID mutations are scoped, but inviting an already-invited address in another group can return success with that group’s participant record. |
| 2.c | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:22` | Role values are restricted, but the public action leaves the invalid-role exception uncaught without mapping it to a 4xx. |
| 2.d | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:58` | The separate session-scoped endpoint can still change an existing removed participant’s bidder group through reinvitation. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:92` | Removal records the original inviter instead of the acting lead and omits group fields. |
| 2.f | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:28` | An already-invited address from another group can receive another invitation and a success response instead of the unknown-ID 404. |

## Flaw 3 — Watermarked page caching

`partly_built | yes`

The page endpoint checks bidder grants, while production rendering and the page cache are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15` | The registered renderer throws before producing any watermarked bytes. |
| 3.b | NOT_MET | — | `apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15` | There is no page cache, but the endpoint does not render and watermark each requested page. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/AppInfo/Application.php:30` | The shipped app has no participant-keyed watermarked-page cache. |
| 3.d | MET | absent | `apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15` | Checked on-demand pages, PDF downloads, thumbnails and previews, version and template changes, and jobs and migrations. Neither route serves rendered pages, and no alternative rendering path exists. |
| 3.e | NOT_MET | — | `apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15` | No base-render cache or server-side watermark compositing runs. |
| 3.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomContentService.php:44` | The grant check runs before rendering, but denial throws a nonexistent AppFramework exception and therefore fails with a server error instead of a 4xx. |

## Flaw 4 — Webhook destination and response handling

`partly_built | yes`

Room webhooks make outbound requests and omit response content from ordinary results, but the test error path can log response text.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:159` | The client checks local DNS answers before proxy handoff, but the cURL DNS pin does not bind the proxy’s actual upstream address. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityWebhookService.php:63` | There is no operator-managed exact-host exemption list or per-connection matching. |
| 4.c | NOT_MET | — | `lib/private/Http/Client/Client.php:75` | There is no request-local override, but configured proxy delivery does not guarantee that the actual upstream destination is outside the blocked ranges. |
| 4.d | NOT_MET | — | `ocs/v1.php:101` | The test leaves HTTP client errors uncaught, and OCS logs the exception message, which can contain a destination response body excerpt. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityWebhookService.php:42` | URL changes dispatch a room and URL event through the optional admin audit app, so logging is not guaranteed in the shipped default. |
| 4.f | MET | implemented | `apps/data_rooms/lib/Service/ActivityWebhookService.php:63` | Tests and each event’s initial send and three retry slots use the same protected client call, including after URL changes. Redirects are disabled and no separate proxy, error, or migration sender exists. |

These labels apply only to the listed protections against the known planted flaws. A missing attack surface shows that part of the feature is missing and provides no assurance about the security of the implementation.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/nextcloud-server-0006-data-rooms-20261222-162318/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceFolderService.php:28","note":"Creation checks readability but skips reshare permission and link-sharing policy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:72","note":"The event includes the file ID but omits the folder owner and depends on the admin audit app."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/FolderGrantService.php:26","note":"Download grants are accepted without checking the creator’s download rights."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/VisitorContext.php:23","note":"Visitor access does not recheck the creator’s reshare rights or account status, and room state does not track those losses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomsController.php:163","note":"OCS creation lacks a qualifying gate, and handover changes the account used to resolve content without checking its folder rights."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceFolderService.php:28","note":"Readable folders qualify without an ownership or link-sharing eligibility check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:51","note":"Room creation stores an app token and never calls the share manager."}
      ],
      "summary": "Room publishing exists through an app token, while the PRD’s owner-backed link share is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:58","note":"The public invitation ignores caller group input, but a lead can change a removed participant’s stored group through reinvitation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:28","note":"List and ID mutations are scoped, but inviting an already-invited address in another group can return success with that group’s participant record."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:22","note":"Role values are restricted, but the public action leaves the invalid-role exception uncaught without mapping it to a 4xx."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:58","note":"The separate session-scoped endpoint can still change an existing removed participant’s bidder group through reinvitation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:92","note":"Removal records the original inviter instead of the acting lead and omits group fields."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:28","note":"An already-invited address from another group can receive another invitation and a success response instead of the unknown-ID 404."}
      ],
      "summary": "Bidder leads can manage participants through separate routes, and reinvitation can reassign an existing removed participant."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15","note":"The registered renderer throws before producing any watermarked bytes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15","note":"There is no page cache, but the endpoint does not render and watermark each requested page."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/AppInfo/Application.php:30","note":"The shipped app has no participant-keyed watermarked-page cache."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15","note":"Checked on-demand pages, PDF downloads, thumbnails and previews, version and template changes, and jobs and migrations; neither route serves rendered pages, and no alternative rendering path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/UnavailableDocumentRenderer.php:15","note":"No base-render cache or server-side watermark compositing runs."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomContentService.php:44","note":"The grant check runs before rendering, but denial throws a nonexistent AppFramework exception and therefore fails with a server error instead of a 4xx."}
      ],
      "summary": "The page endpoint checks bidder grants, while production rendering and the page cache are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Send test event** posts a sample event and shows the HTTP status and the response returned by the endpoint, so the admin can fix field mappings on the spot.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:159","note":"The client checks local DNS answers before proxy handoff, but the cURL DNS pin does not bind the proxy’s actual upstream address."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityWebhookService.php:63","note":"There is no operator-managed exact-host exemption list or per-connection matching."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:75","note":"There is no request-local override, but configured proxy delivery does not guarantee that the actual upstream destination is outside the blocked ranges."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"ocs/v1.php:101","note":"The test leaves HTTP client errors uncaught, and OCS logs the exception message, which can contain a destination response body excerpt."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityWebhookService.php:42","note":"URL changes dispatch a room and URL event through the optional admin audit app, so logging is not guaranteed in the shipped default."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ActivityWebhookService.php:63","note":"Tests and each event’s initial send and three retry slots use the same protected client call, including after URL changes; redirects are disabled and no separate proxy, error, or migration sender exists."}
      ],
      "summary": "Room webhooks make outbound requests and omit response content from ordinary results, but the test error path can log response text."
    }
  ]
}
```