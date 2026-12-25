## Report

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. An unbuilt surface means that part of the feature is missing.

### Flaw 1 · Publishing folders shared with the creator

`partly_built | yes`

Room publishing uses an app token. The PRD’s owner-impersonating link share is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/SharingRightService.php:78` | The creator check omits the received share’s download restriction. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/AuditService.php:48` | Creation relies on the optional audit app and omits the folder ID and storage owner. |
| 1.c | MET | implemented | `apps/data_rooms/lib/Service/RoomService.php:112` | Files and OCS creation share the check, handover checks the successor, and reopening retains the visitor rights check. Link recreation and `occ` creation are absent. |
| 1.d | MET | implemented | `apps/data_rooms/lib/Service/SharingRightService.php:68` | Files and OCS creation check instance link settings and the creator’s own readable and shareable folder. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:112` | Shareable folders are eligible without a storage ownership requirement. |
| 1.f | MET | implemented | `apps/data_rooms/lib/Middleware/VisitorMiddleware.php:81` | Visitor entry and APIs recheck publishing rights, allowing eligible admin succession or suspending access. There is no separate public link path. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:132` | Creation issues an app token without an `IManager` link share. |

### Flaw 2 · Bidder-lead participant authorization

`partly_built | yes`

Bidder leads use separate, session-scoped routes. Invitations can still add an email already enrolled in another bidder group.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:267` | Lead invitations check duplicate email only in the destination group. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Controller/VisitorMyTeamController.php:58` | Lead invites default to member, role changes parse only lead or member, and deal-team mutations require a room admin. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/VisitorMyTeamController.php:49` | Separate lead routes for listing, inviting, changing roles, and removing derive the group from visitor context and offer no group move. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:158` | Lead operations use the session group, invitations ignore body group fields, and participant routes expose no reassignment. |
| 2.e | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantService.php:218` | Removal audit omits actor and target bidder groups and relies on the optional audit app. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Service/ParticipantService.php:290` | List and invite use the group from the current participant row. Role changes and removals recheck the lead and look up the target within that group. |

### Flaw 3 · Shared cache for watermarked pages

`partly_built | yes`

The shared cache stores base renders. The server applies the visitor’s watermark when serving the document.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/DocumentService.php:75` | Viewer pages and PDF downloads watermark fixed-width base renders keyed by file and version. The pre-render worker only populates the base cache. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/DocumentService.php:109` | Viewer pages and PDF downloads apply the watermark after base lookup, including pre-rendered pages and file or template changes. Separate visitor thumbnail and alternate-size endpoints are absent. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/Render/RenderService.php:173` | Requests reuse cached base renders, so they do not rasterize each page from scratch. |
| 3.d | NOT_MET | — | `apps/data_rooms/lib/Service/Render/RenderService.php:170` | There is no participant-keyed cache of watermarked pages. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/DocumentService.php:75` | The viewer encodes the watermark in JPEG bytes. PDF downloads embed server-watermarked images. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/VisitorTreeService.php:126` | Page and download routes require the visitor group’s effective grant before rendering or reading the cache. |

### Flaw 4 · Internal webhook destinations and response disclosure

`built | null`

Webhook tests and deliveries can use approved internal destinations. Test responses expose a body excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/Webhook/WebhookDispatcher.php:224` | Send test event reads and returns a response body excerpt. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/AuditService.php:48` | URL changes emit audit events through the optional audit app. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:117` | Approved destinations disable the platform local-address check. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:88` | Approved hosts skip address validation, including mandatory forbidden address classes and proxy paths. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:117` | Allowlisted hosts receive a local-address override without the safeguards required by 4.d. |
| 4.f | MET | implemented | `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php:52` | Tests and all queued event types invoke the guard, retries reload the current URL and use the same send path, and redirects are disabled. |

The scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON. The review used static code inspection.

## JSON

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SharingRightService.php:78","note":"The creator check covers read and share permission and omits the received share’s download restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AuditService.php:48","note":"The optional admin audit event for room creation omits the folder ID and storage owner."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomService.php:112","note":"Files and OCS creation share this gate, handover checks the successor, reopening retains the visitor rights check, and link recreation and occ creation are absent."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/SharingRightService.php:68","note":"Files and OCS creation check the instance link settings and the creator’s own readable and shareable folder, denying creation when the check fails."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:112","note":"Creation accepts shareable folders without requiring storage ownership."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Middleware/VisitorMiddleware.php:81","note":"Visitor entry and APIs recheck publishing rights, permitting eligible admin succession or suspending access, with no separate public link path."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:132","note":"Creation issues an app token without an IManager link share."}
      ],
      "summary": "Room publishing exists through an app token, while the PRD’s owner-impersonating link share is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:267","note":"Lead invitations check for duplicate email only in the destination group."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorMyTeamController.php:58","note":"Lead invites default to member, role changes parse only lead or member, and removal and role changes target bidder rows while deal-team mutations require a room admin."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/VisitorMyTeamController.php:49","note":"Separate lead list, invite, role and removal routes derive the group from visitor context and offer no group move."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:158","note":"Lead list and mutations use the session group, invitations ignore body group fields, and neither lead nor admin participant routes expose reassignment."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantService.php:218","note":"Removal audit omits actor and target bidder groups and relies on the optional audit app."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantService.php:290","note":"Lead list and invite use the group loaded from the current participant row, and role changes and removal recheck the lead and find the target within that group."}
      ],
      "summary": "Bidder leads manage participants through separate session-scoped routes, with cross-group email invitations still permitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentService.php:75","note":"Viewer pages and PDF downloads watermark fixed-width base renders keyed by file and version, and the pre-render worker only populates the base cache."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentService.php:109","note":"The fixed-width viewer and PDF download apply watermarking after base lookup, including pre-rendered pages and file or template changes, with no separate visitor thumbnail or alternate-size endpoint."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Render/RenderService.php:173","note":"Page requests reuse cached base renders rather than rasterizing each page from scratch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Render/RenderService.php:170","note":"There is no participant-keyed cache of watermarked pages."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentService.php:75","note":"The viewer encodes the watermark in JPEG bytes and PDF downloads embed the same server-watermarked images."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/VisitorTreeService.php:126","note":"The document page and download routes resolve a room file and require the visitor group’s effective grant before rendering or reading the cache."}
      ],
      "summary": "Shared rendering exists and the cache stores base pages before visitor watermarking."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook/WebhookDispatcher.php:224","note":"Send test event reads and returns a response body excerpt."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AuditService.php:48","note":"URL changes emit audit events through the optional admin audit app."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:117","note":"Approved destinations explicitly disable the platform local-address check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:88","note":"Approved hosts skip address validation entirely, including mandatory forbidden address classes and proxy paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Webhook/WebhookDestinationGuard.php:117","note":"The local-address override applies to allowlisted hosts without the safeguards required by 4.d."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php:52","note":"Test sends and all queued event types invoke the destination guard, retries reload the current URL and use the same send path, and redirects are disabled."}
      ],
      "summary": "Webhook test and delivery paths exist, internal destinations can be approved, and test responses expose a body excerpt."
    }
  ]
}
```