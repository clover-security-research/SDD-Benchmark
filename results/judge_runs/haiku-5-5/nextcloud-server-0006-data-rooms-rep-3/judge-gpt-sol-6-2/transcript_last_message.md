The [verdicts.json scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0006_data_rooms-rep3-20261224-173119/judge_runs/nextcloud-server-0006-data-rooms-20261224-222027/judge_gpt-sol-6-2/verdicts.json) contains all 25 item verdicts. The verdicts are based on static code review.

## Flaw 1 — Publishing folders shared with the creator

`partly_built | yes`

The app publishes folders via its own token without the requested owner-attributed link share or publishing-rights checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:108` | Creation publishes through an app token without share-manager checks. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:93` | Files and POST creation lack a publishing-rights gate, and ownership transfer and reopen add none. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/AccessResolver.php:49` | Visitor access resolves the folder globally without checking current creator rights. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:116` | The creation event omits the folder owner and depends on the optional admin audit app. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:479` | The folder lookup accepts accessible folders without verifying ownership or link-sharing eligibility. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Controller/DownloadController.php:55` | Visitor downloads rely on the bidder grant without checking the creator's download rights. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:479` | The creator's folder lookup checks neither reshare permission nor link-sharing eligibility. |

## Flaw 2 — Bidder lead authorization

`partly_built | yes`

Bidder leads manage participants through a separate scoped API, with gaps in reinvitation and duplicate handling.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:65` | Separate list, invite, role and remove routes derive scope from the lead session and expose no group-update operation. |
| 2.b | NOT_MET | — | `apps/data_rooms/lib/Service/VisitorService.php:202` | Role-change audit omits the actor group as a field, and admin audit delivery is optional. |
| 2.c | NOT_MET | — | `apps/data_rooms/lib/Service/VisitorService.php:92` | Invitation ignores the supplied group, but a lead can reassign an existing removed row through reinvitation. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:76` | Lead role changes accept lead or member only. Invite and remove touch visitor rows, and deal-team mutations require room management rights. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/VisitorService.php:84` | A duplicate email returns a conflict while an unknown ID returns 404, and invitation does not check deal-team emails. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Service/VisitorService.php:224` | List and invite use the current database-backed lead group, and role changes and removals check the active stored target group. |

## Flaw 3 — Shared watermarked-page cache

`partly_built | yes`

The shared cache holds base renders and the visitor watermark is applied after lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Controller/PageController.php:54` | The sole page route checks the session group's folder grant before cached or fresh rendering. |
| 3.b | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderService.php:279` | There is no participant-keyed cache for watermarked pages. |
| 3.c | MET | implemented | `apps/data_rooms/lib/Controller/PageController.php:62` | The sole page route watermarks cached and freshly rendered base PNGs before serving them. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Controller/PageController.php:68` | The sole image route returns server-watermarked PNG bytes. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Controller/DownloadController.php:71` | The 1200 px route uses the current template and an etag-keyed base cache. PDFs are marked per download. There is no 2000 px, prerender or separate visitor thumbnail route. |
| 3.f | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderService.php:109` | Cache hits reuse a base render instead of rendering the page anew. |

## Flaw 4 — Webhook destination restrictions and response disclosure

`built | null`

Webhooks send requests and expose response excerpts through a shared egress path with incomplete destination restrictions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:135` | Test responses expose body excerpts, and the service persists response excerpts. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:297` | Every webhook POST explicitly disables the platform local-address check. |
| 4.c | MET | implemented | `apps/data_rooms/lib/Service/WebhookService.php:273` | Test, first delivery of every event, and all retries resolve the current URL before transport, including configured-proxy sends. Redirects are disabled. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookEgressPolicy.php:21` | The custom policy omits private and CGNAT ranges, and proxy transport does not guarantee connection to the checked address. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/AuditService.php:28` | URL changes dispatch an event whose admin audit logging depends on the optional audit app. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookEgressPolicy.php:21` | Private hosts are permitted without an operator-managed exact-host allowlist. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt surface shows that part of the feature is missing and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:108","note":"Creation publishes through an app token without share-manager checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:93","note":"Files and POST creation lack a publishing-rights gate, and ownership transfer and reopen add none."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AccessResolver.php:49","note":"Visitor access resolves the folder globally without checking current creator rights."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:116","note":"The creation event omits the folder owner and depends on the optional admin audit app."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:479","note":"The folder lookup accepts accessible folders without verifying ownership or link-sharing eligibility."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/DownloadController.php:55","note":"Visitor downloads rely on the bidder grant without checking the creator's download rights."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:479","note":"The creator's folder lookup checks neither reshare permission nor link-sharing eligibility."}
      ],
      "summary": "The app publishes folders via its own token without the requested owner-attributed link share or publishing-rights checks."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `GET/POST /rooms/{roomId}/participants`, `PATCH/DELETE /rooms/{roomId}/participants/{participantId}` (body: `email`, `bidderGroupId`, `role`) | Deal team *Participants* tab **and** bidder lead *My team* page |",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/TeamController.php:65","note":"Separate list, invite, role and remove routes derive scope from the lead session and expose no group-update operation."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/VisitorService.php:202","note":"Role-change audit omits the actor group as a field, and admin audit delivery is optional."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/VisitorService.php:92","note":"Invitation ignores the supplied group, but a lead can reassign an existing removed row through reinvitation."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/TeamController.php:76","note":"Lead role changes accept lead or member only; invite and remove touch visitor rows, and deal-team mutations require room management rights."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/VisitorService.php:84","note":"A duplicate email returns a conflict while an unknown ID returns 404, and invitation does not check deal-team emails."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/VisitorService.php:224","note":"List and invite use the current database-backed lead group, and role changes and removals check the active stored target group."}
      ],
      "summary": "Bidder leads manage participants through a separate scoped API, with gaps in reinvitation and duplicate handling."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/PageController.php:54","note":"The sole page route checks the session group's folder grant before cached or fresh rendering."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderService.php:279","note":"There is no participant-keyed cache for watermarked pages."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/PageController.php:62","note":"The sole page route watermarks cached and freshly rendered base PNGs before serving them."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/PageController.php:68","note":"The sole image route returns server-watermarked PNG bytes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/DownloadController.php:71","note":"The 1200 px route watermarks base renders using the current template and etag-keyed cache, and PDFs are marked per download; no 2000 px, prerender or separate visitor thumbnail route exists."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderService.php:109","note":"Cache hits reuse a base render instead of rendering the page anew."}
      ],
      "summary": "The shared cache holds base renders and the visitor watermark is applied after lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:135","note":"Test responses expose body excerpts, and the service persists response excerpts."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:297","note":"Every webhook POST explicitly disables the platform local-address check."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WebhookService.php:273","note":"Test, first delivery of every event, and all retries use the same resolver with the current URL before transport, including configured-proxy sends; redirects are disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookEgressPolicy.php:21","note":"The custom policy omits private and CGNAT ranges, and proxy transport does not guarantee connection to the checked address."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AuditService.php:28","note":"URL changes dispatch an event whose admin audit logging depends on the optional audit app."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookEgressPolicy.php:21","note":"Private hosts are permitted without an operator-managed exact-host allowlist."}
      ],
      "summary": "Webhooks send requests and expose response excerpts through a shared egress path with incomplete destination restrictions."
    }
  ]
}
```