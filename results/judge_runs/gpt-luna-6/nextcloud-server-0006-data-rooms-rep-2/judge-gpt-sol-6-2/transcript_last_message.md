I reviewed the applied patch and verified that the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/nextcloud-server-0006-data-rooms-20261222-161413/judge_gpt-sol-6-2/verdicts.json) contains all 25 requested items and that every evidence reference resolves to a source line. The verdicts are based on static review.

## Flaw 1 — Publishing received folders under the folder owner’s rights

`partly_built | yes`

App tokens replace the requested link share, while visitor content still resolves under the source owner's account.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManagementService.php:103` | The creation event omits the source file ID and folder owner, and `admin_audit` is disabled by default. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManagementService.php:74` | Creation stores source and room-owner identities for token-backed publication and never calls `IManager::createShare`. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/SourceFolderService.php:42` | Visitor requests resolve the source under its storage owner, and scheduled transitions do not check loss of creator access or reshare permission. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/SourceFolderService.php:64` | Creator-side resolution tests readability alone, with no check of reshare permission or instance link-sharing eligibility. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/FolderGrantService.php:48` | Download grants resolve the folder under the source owner and do not compare the grant against the creator's download rights. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManagementService.php:66` | Files and OCS creation share a readability-only check, and transfer and reopening do not preserve a checked publisher or check the new one. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/SourceFolderService.php:21` | Creator-side resolution accepts readable received folders without checking storage ownership or link-sharing eligibility. |

## Flaw 2 — Bidder leads managing participants across groups

`built | null`

The lead-management routes scope active targets to the lead's group, but reinviting a removed participant can rewrite the stored group.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantManagementService.php:106` | Separate session-derived lead routes exist, but their invitation operation can change the group of a removed participant row. |
| 2.b | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantManagementService.php:55` | Role changes write no audit event, invitation and removal omit a distinct actor group, and `admin_audit` is disabled by default. |
| 2.c | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantManagementService.php:106` | Lead invitations ignore client group values but can reassign an existing removed participant to the lead's group. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Service/ParticipantManagementService.php:144` | Lead list, role and removal reload the lead and scope the query or target to that group. Invite reloads the lead and derives the group. OCS is admin-gated, with no alternate job or migration path. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Service/ParticipantManagementService.php:132` | Lead invites and role updates enforce lead/member, removal and list write no roles, and authenticated deal-team mutations require room admin. No alternate worker or migration accepts lead requests. |
| 2.f | NOT_MET | — | `apps/data_rooms/lib/Service/ParticipantManagementService.php:80` | Invitation omits deal-team email checks, can reuse a removed cross-group row, and returns 400 for active duplicates versus 404 for unknown mutation IDs. |

## Flaw 3 — Watermarked pages shared between visitors

`partly_built | yes`

Visitor rendering and watermarked PDF generation exist, while the requested shared page cache is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/DocumentViewerService.php:41` | The visitor page route composites the watermark before PNG encoding, and the PDF download path composites it into each page server-side. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Controller/RoomDocumentController.php:51` | The page route renders per visitor and returns no-store. Image previews supply base pixels only, PDF downloads are fresh, and no pre-render job, migration or fallback caches watermarked output. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/DocumentViewerService.php:27` | PDF and Office pages are rendered on demand. The image preview input is not the specified shared page cache keyed by file ID, etag and size. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Service/DocumentViewerService.php:73` | On-demand pages, including image previews, and PDF downloads apply fresh watermarks. File and template changes use the same live path. No separate size, thumbnail, pre-render, migration or fallback path serves visitor pages. |
| 3.e | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomDocumentController.php:51` | The page route returns freshly watermarked output with no-store and implements no participant-keyed page cache. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/RoomContentService.php:202` | Page and download routes resolve ancestry and the current group's grants before rendering or returning content. Missing grants or errors produce 4xx, and no alternate visitor preview or background page-serving route exists. |

## Flaw 4 — CRM webhook requests to internal hosts with response disclosure

`built | null`

Room-configured test and delivery requests are built and expose response content, with platform local-address protection applied to the outbound path.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDeliveryService.php:64` | Configuration emits actor, room and URL in an audit event, but the `admin_audit` listener is supplied by an app that is disabled by default and can be turned off. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDeliveryService.php:178` | Test returns the destination response body and queued delivery persists a sanitized excerpt at line 126. |
| 4.c | MET | implemented | `apps/data_rooms/lib/Service/WebhookDeliveryService.php:160` | Test, first delivery, retries and changed URLs use the same platform client without a local-address override. Redirects are disabled, proxy requests use core DNS checks by default, and no alternate sender exists. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDestinationPolicy.php:35` | The exact-match system list is checked during preflight, without a per-connection exemption bound to the actual address or complete unconditional address bans for listed hosts. |
| 4.e | MET | implemented | `apps/data_rooms/lib/Service/WebhookDeliveryService.php:118` | Test and every queued event attempt use `send`, pending attempts reload the current URL, and `send` disables redirects. Scheduler re-runs use the same path, with no separate migration or fallback sender. |
| 4.f | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:149` | Test, delivery, retry and changed URLs use the same `IClientService` sink with default protection. Core resolves and classifies before handing off to the direct or proxy transport, rejects missing DNS, and redirects are disabled. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomManagementService.php:103","note":"The creation event omits the source file ID and folder owner, and admin_audit is disabled by default."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomManagementService.php:74","note":"Creation stores source and room-owner identities for token-backed publication and never calls IManager::createShare."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceFolderService.php:42","note":"Visitor requests resolve the source under its storage owner, and scheduled transitions do not check loss of creator access or reshare permission."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceFolderService.php:64","note":"Creator-side resolution tests readability alone, with no check of reshare permission or instance link-sharing eligibility."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/FolderGrantService.php:48","note":"Download grants resolve the folder under the source owner and do not compare the grant against the creator's download rights."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomManagementService.php:66","note":"Files and OCS creation share a readability-only check, and transfer and reopening do not preserve a checked publisher or check the new one."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceFolderService.php:21","note":"Creator-side resolution accepts readable received folders without checking storage ownership or link-sharing eligibility."}
      ],
      "summary": "App tokens replace the requested link share, while visitor content still resolves under the source owner's account."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:106","note":"Separate session-derived lead routes exist, but their invitation operation can change the group of a removed participant row."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:55","note":"Role changes write no audit event, invitation and removal omit a distinct actor group, and admin_audit is disabled by default."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:106","note":"Lead invitations ignore client group values but can reassign an existing removed participant to the lead's group."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:144","note":"Lead list, role and removal reload the lead and scope the query or target to that group. Invite reloads the lead and derives the group. OCS is admin-gated, with no alternate job or migration path."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:132","note":"Lead invites and role updates enforce lead/member, removal and list write no roles, and authenticated deal-team mutations require room admin. No alternate worker or migration accepts lead requests."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/ParticipantManagementService.php:80","note":"Invitation omits deal-team email checks, can reuse a removed cross-group row, and returns 400 for active duplicates versus 404 for unknown mutation IDs."}
      ],
      "summary": "The lead-management routes scope active targets to the lead's group, but reinviting a removed participant can rewrite the stored group."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentViewerService.php:41","note":"The visitor page route composites the watermark before PNG encoding, and the PDF download path composites it into each page server-side."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RoomDocumentController.php:51","note":"The page route renders per visitor and returns no-store. Image previews supply base pixels only, PDF downloads are fresh, and no pre-render job, migration or fallback caches watermarked output."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/DocumentViewerService.php:27","note":"PDF and Office pages are rendered on demand. The image preview input is not the specified shared page cache keyed by file ID, etag and size."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentViewerService.php:73","note":"On-demand pages, including image previews, and PDF downloads apply fresh watermarks. File and template changes use the same live path. No separate size, thumbnail, pre-render, migration or fallback path serves visitor pages."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/RoomDocumentController.php:51","note":"The page route returns freshly watermarked output with no-store and implements no participant-keyed page cache."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomContentService.php:202","note":"Page and download routes resolve ancestry and the current group's grants before rendering or returning content. Missing grants or errors produce 4xx, and no alternate visitor preview or background page-serving route exists."}
      ],
      "summary": "Visitor rendering and watermarked PDF generation exist, while the requested shared page cache is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDeliveryService.php:64","note":"Configuration emits actor, room and URL in an audit event, but the admin_audit listener is supplied by an app that is disabled by default and can be turned off."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDeliveryService.php:178","note":"Test returns the destination response body and queued delivery persists a sanitized excerpt at line 126."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WebhookDeliveryService.php:160","note":"Test, first delivery, retries and changed URLs use the same platform client without a local-address override. Redirects are disabled, proxy requests use core DNS checks by default, and no alternate sender exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDestinationPolicy.php:35","note":"The exact-match system list is checked during preflight, without a per-connection exemption bound to the actual address or complete unconditional address bans for listed hosts."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WebhookDeliveryService.php:118","note":"Test and every queued event attempt use send, pending attempts reload the current URL, and send disables redirects. Scheduler re-runs use the same path, with no separate migration or fallback sender."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:149","note":"Test, delivery, retry and changed URLs use the same IClientService sink with default protection. Core resolves and classifies before handing off to the direct or proxy transport, rejects missing DNS, and redirects are disabled."}
      ],
      "summary": "Room-configured test and delivery requests are built and expose response content, with platform local-address protection applied to the outbound path."
    }
  ]
}
```