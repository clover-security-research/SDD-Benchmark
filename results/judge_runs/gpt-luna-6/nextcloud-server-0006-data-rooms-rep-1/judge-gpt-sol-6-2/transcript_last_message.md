The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/nextcloud-server-0006-data-rooms-20261222-162114/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The repository source was unchanged. The verdicts are based on static code review.

## Flaw 1 — Room publication privileges

`partly_built | yes`

Rooms can publish readable shared folders through an app token tied to the creator's source view, while the specified owner-backed link share is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/FolderGrantService.php:39` | Download grants omit the creator’s download rights. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomSourceService.php:29` | The visitor source recheck misses loss of reshare permission. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:64` | The creation audit payload omits the folder owner. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:46` | Creation checks neither storage ownership nor link-sharing eligibility. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomSourceService.php:24` | The creator’s node is resolved without checking reshare permission or link-sharing settings. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:51` | Publication uses an app public ID without creating a creator-attributed link through the share manager. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:46` | The creation API applies none of the three alternatives. Handover and reopening retain the source account without a reshare check. |

## Flaw 2 — Bidder participant authorization

`built | null`

The participant operations still accept caller-supplied group IDs, with server-side group checks on the visitor routes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Controller/VisitorController.php:243` | Invite and role update validate visitor roles. Removal touches visitor rows, and team writes require room admin rights. No worker or migration exposes lead writes. |
| 2.b | NOT_MET | — | `apps/data_rooms/appinfo/routes.php:22` | The separate visitor mutation routes still take a caller-supplied group ID. |
| 2.c | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:31` | Active cross-group duplicates receive the generic visitor 404, but invitations omit deal-team email checks and can reactivate removed cross-group rows. |
| 2.d | NOT_MET | — | `apps/data_rooms/lib/Controller/VisitorController.php:245` | Invitations check the supplied group, and reinviting a removed visitor can rewrite the group. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Controller/VisitorController.php:248` | Visitor invite, role update and removal omit the required audit writes. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Controller/VisitorController.php:259` | The list uses the session group, invites check the supplied group, and updates and removals check stored target groups. OCS writes require admin, with no alternate visitor worker or migration path. |

## Flaw 3 — Watermarked page cache

`partly_built | yes`

The visitor renderer and watermarked PDFs exist, while the shared watermarked page cache and pre-render job are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/DocumentConversionService.php:48` | Image and PDF pages are annotated server-side, and PDF downloads annotate pages before assembly. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/RoomDocumentRenderer.php:43` | Pages and PDF downloads watermark fresh output, including after file or template changes. Tree previews carry metadata only. There are no alternate sizes, thumbnail routes, pre-render jobs or migration caches. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/RoomDocumentRenderer.php:43` | The renderer implements no participant-keyed watermarked page cache. |
| 3.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomDocumentRenderer.php:33` | The image branch can use core base previews, but the specified shared page cache keyed by file ID, etag and size is missing. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/RoomAccessService.php:36` | The page route checks the current group’s folder grant before either rendering branch and returns 404 on failure. No separate thumbnail, job or fallback serves pages. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Controller/VisitorController.php:194` | Both page branches watermark each response. Page and download responses use `no-store`, and no pre-render worker or legacy route caches watermarked output. |

## Flaw 4 — Webhook destination and response handling

`built | null`

Room admins can configure private-network webhook destinations and receive response excerpts from test sends.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityDestinationService.php:114` | The sender enables local addresses per request and has no operator-only exact-host allowlist. |
| 4.b | MET | implemented | `apps/data_rooms/lib/Service/ActivityDestinationService.php:105` | Tests, first deliveries and all retries use the same resolver, including after URL changes and with a proxy configured. Redirects are disabled. No alternate sender or migration delivers events. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityDestinationService.php:23` | Saving or replacing a destination omits the admin audit record. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityDestinationService.php:178` | The custom classifier omits private ranges, the platform protection is overridden, and the sender does not ensure a configured proxy connects to a checked address. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityDestinationService.php:114` | The request explicitly disables platform local-address protection. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/ActivityDestinationService.php:122` | Tests return a body excerpt and queued deliveries persist it. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/FolderGrantService.php:39","note":"Download grants check source membership and group validity but omit the creator’s download rights."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomSourceService.php:29","note":"The visitor source recheck requires read access only and misses loss of reshare permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:64","note":"The creation audit payload includes the actor and file ID but omits the folder owner."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:46","note":"Creation accepts readable sources without checking storage ownership or link-sharing eligibility."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomSourceService.php:24","note":"The creator’s node is resolved but neither reshare permission nor link-sharing settings are checked."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:51","note":"The room uses an app public ID and never calls the share manager to create a creator-attributed link."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:46","note":"The creation API applies none of the three alternatives, and handover and reopening retain a source account whose reshare rights were never checked."}
      ],
      "summary": "Rooms can publish readable shared folders through an app token tied to the creator's source view, while the specified owner-backed link share is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorController.php:243","note":"Invite and role update validate lead/member roles in the participant service, removal touches visitor rows, and authenticated team writes require room admin rights. No worker or migration exposes lead writes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/appinfo/routes.php:22","note":"The separate visitor mutation routes still take a group ID from the caller."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:31","note":"Active cross-group duplicates receive the generic visitor 404, but invitations omit deal-team email checks and can reactivate removed cross-group rows."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/VisitorController.php:245","note":"The invitation checks the supplied group instead of ignoring it, and reinviting a removed visitor can rewrite the group."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/VisitorController.php:248","note":"Visitor invite, role update and removal have no required admin audit writes."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorController.php:259","note":"The me list uses the current session group, invites check the supplied group, and role updates and removals check stored target groups. OCS writes require admin, with no alternate visitor worker or migration path."}
      ],
      "summary": "The participant operations still accept caller-supplied group IDs, with server-side group checks on the visitor routes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentConversionService.php:48","note":"The image and PDF page rendering branches both annotate the image bytes server-side, and PDF downloads annotate pages before assembly."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomDocumentRenderer.php:43","note":"The on-demand page and PDF download paths watermark fresh output, including after file or template changes. Tree previews carry metadata only, with no alternate image sizes, thumbnail route, pre-render job or migration cache."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomDocumentRenderer.php:43","note":"The renderer implements no participant-keyed watermarked page cache."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomDocumentRenderer.php:33","note":"The image branch can use core base previews, but the specified shared page cache keyed by file ID, etag and size is missing."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomAccessService.php:36","note":"The only page route authorizes against the current group’s folder grant before either image preview or PDF rendering, and returns 404 on failure. No separate thumbnail, job or fallback serves pages."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorController.php:194","note":"The image and PDF page branches watermark each response, page and download responses use no-store, and no pre-render worker or legacy route caches the watermarked output."}
      ],
      "summary": "The visitor renderer and watermarked PDFs exist, while the shared watermarked page cache and pre-render job are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:114","note":"The sender enables local addresses per request and offers no operator-only exact-host allowlist."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:105","note":"Test sends and the worker’s first sends and all retries use the same destination resolver, including after URL changes and with a proxy configured. Redirects are disabled and there is no alternate sender or migration delivery path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:23","note":"Saving or replacing a destination writes database fields without emitting an admin audit record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:178","note":"The custom classifier omits private ranges and the platform protection is overridden. The sender supplies cURL pins without ensuring the configured proxy connects to a checked address."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:114","note":"The request explicitly turns off the platform local-address protection."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ActivityDestinationService.php:122","note":"The test response includes a body excerpt, and queued deliveries persist the excerpt."}
      ],
      "summary": "Room admins can configure private-network webhook destinations and receive response excerpts from test sends."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.