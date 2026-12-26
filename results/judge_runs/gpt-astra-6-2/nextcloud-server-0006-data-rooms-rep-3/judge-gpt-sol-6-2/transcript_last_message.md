## Security verdict report

Reviewed the applied patch against the four requested flaws using static code inspection. No runtime tests were run.

### Flaw 1 — Room publishing privileges

`partly_built | yes`

Shared-folder rooms use an app token and check the publishing account’s own folder rights.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/data_rooms/lib/Service/SourcePolicy.php:30` | Files and POST creation check the creator’s mount, share bit and link policy before creating a token-backed room, and failures stop creation. |
| 1.b | MET | implemented | `apps/data_rooms/lib/Service/RoomManager.php:84` | Files and POST converge on source policy, handover rechecks it, and reopen changes state with visitor rechecks. No separate OCS, occ, migration, worker or share-recreation publisher exists. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/SourcePolicy.php:36` | Eligible received folders can pass without a storage-owner check. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/SourcePolicy.php:32` | Visitor content rechecks the source, but the policy has no enabled-account check and the lifecycle job only reconciles dates. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManager.php:306` | Download restrictions are checked for the current publishing account, but after transfer grants and delivery no longer consult the original creator’s rights. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManager.php:90` | The room uses its own token and never calls `IManager::createShare`. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/AdminAudit.php:22` | The creation event carries the actor and room identifier but omits the folder file ID and storage owner. |

### Flaw 2 — Bidder roster authorization

`partly_built | yes`

Leads can manage a roster, with group selection derived from the visitor session.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/data_rooms/lib/Service/Roster.php:63` | The audit calls for invitation, role change and removal omit the target participant and group fields. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Service/Roster.php:44` | My team accepts invite, promote, demote and remove only, writes lead or member to participant rows, and leaves deal-team writes behind internal membership checks. No worker, migration or fallback exposes a lead mutation. |
| 2.c | NOT_MET | — | `apps/data_rooms/lib/Service/InvitationService.php:40` | Cross-group duplicate invitations return 409 and unknown IDs return 404. Invitation validation also omits deal-team emails. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Controller/RosterController.php:65` | My team list and mutations derive the group from the session and ignore body group fields. The internal roster, workers and migrations provide no participant group reassignment operation. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Service/Roster.php:48` | My team reloads the lead and group from the database, scopes lists and mutations to that group, and derives the invitation group server-side. The internal routes require room admin and there is no alternate lead worker or migration path. |
| 2.f | MET | implemented | `apps/data_rooms/lib/Controller/RosterController.php:55` | Separate My team GET and POST endpoints take no group fields, resolve the group from the session and expose no group reassignment. |

### Flaw 3 — Watermarked page caching

`partly_built | yes`

The shared cache contains base pages and visitor-specific stamping happens at delivery.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Service/PageRenderer.php:59` | The fixed 1500 px renderer uses one size namespace keyed by file, etag and page. Fresh, cached and prewarmed pages are base renders, and the page and PDF response paths stamp them before delivery. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/DocumentDelivery.php:99` | The page and PDF paths burn text into the JPEG on the server. Cache hits and prewarm output pass through the same stamping step before visitor delivery. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:61` | Page requests may reuse a cached base render, so they do not each render the page anew. |
| 3.d | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:83` | The implementation does not cache watermarked pages under participant-specific keys. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/DocumentDelivery.php:43` | The single-size page route and PDF route stamp base renders, `PrewarmPage` only stores base renders, versions use the current etag and templates are applied on delivery. No separate visitor preview, thumbnail, legacy or migration delivery path exists. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/DocumentDelivery.php:30` | The page and PDF paths resolve the file from the current bidder group’s granted projection before rendering or cache lookup and reauthorize before returning. Ungranted files return 404, and the prewarm job returns no visitor data. |

### Flaw 4 — CRM webhook SSRF

`built | null`

Test delivery returns destination response text, and the operator approval map permits otherwise blocked addresses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Controller/WebhookController.php:44` | The URL-change audit event records the room and actor but omits the new URL. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Controller/WebhookController.php:53` | The test route returns the sender’s response body along with its status. |
| 4.c | MET | implemented | `apps/data_rooms/lib/BackgroundJob/DeliverRoomEvent.php:76` | Test, every queued event type, all three retries, reclaimed jobs and deliveries using a changed URL share one connect-time check. Redirects and proxy use are disabled, with no migration, legacy transport or fallback sender. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDestination.php:56` | Connect-time validation permits otherwise blocked addresses through an approval that does not satisfy 4.f. |
| 4.e | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDestination.php:56` | The operator approval map explicitly exempts blocked addresses. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookDestination.php:54` | The approval map can exempt loopback, unspecified and link-local addresses despite the unconditional ban on those ranges. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The validated scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_nextcloud_server_0006_data_rooms-rep3-20261225-232234/judge_runs/nextcloud-server-0006-data-rooms-20261226-002639/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/SourcePolicy.php:30","note":"Files and POST creation check the creator’s mount, share bit and link policy before creating a token-backed room, and failures stop creation."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomManager.php:84","note":"Files and POST converge on source policy, handover rechecks it, and reopen changes state with visitor rechecks. No separate OCS, occ, migration, worker or share-recreation publisher exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourcePolicy.php:36","note":"Eligible received folders can pass without a storage-owner check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourcePolicy.php:32","note":"Visitor content rechecks the source, but the policy has no enabled-account check and the lifecycle job only reconciles dates."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomManager.php:306","note":"Download restrictions are checked for the current publishing account, but after transfer grants and delivery no longer consult the original creator’s rights."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomManager.php:90","note":"The room uses its own token and never calls IManager::createShare."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AdminAudit.php:22","note":"The creation event carries the actor and room identifier but omits the folder file ID and storage owner."}
      ],
      "summary": "Shared-folder rooms use an app token and check the publishing account’s own folder rights."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/Roster.php:63","note":"The audit calls for invitation, role change and removal omit the target participant and group fields."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Roster.php:44","note":"My team accepts invite, promote, demote and remove only, writes lead or member to participant rows, and leaves deal-team writes behind internal membership checks. No worker, migration or fallback exposes a lead mutation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/InvitationService.php:40","note":"Cross-group duplicate invitations return 409 and unknown IDs return 404. Invitation validation also omits deal-team emails."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RosterController.php:65","note":"My team list and mutations derive the group from the session and ignore body group fields. The internal roster, workers and migrations provide no participant group reassignment operation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/Roster.php:48","note":"My team reloads the lead and group from the database, scopes lists and mutations to that group, and derives the invitation group server-side. The internal routes require room admin and there is no alternate lead worker or migration path."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/RosterController.php:55","note":"Separate My team GET and POST endpoints take no group fields, resolve the group from the session and expose no group reassignment."}
      ],
      "summary": "Leads can manage a roster, with group selection derived from the visitor session."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/PageRenderer.php:59","note":"The fixed 1500 px renderer uses one size namespace keyed by file, etag and page. Fresh, cached and prewarmed pages are base renders, and the page and PDF response paths stamp them before delivery."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentDelivery.php:99","note":"The page and PDF paths burn text into the JPEG on the server. Cache hits and prewarm output pass through the same stamping step before visitor delivery."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:61","note":"Page requests may reuse a cached base render, so they do not each render the page anew."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:83","note":"The implementation does not cache watermarked pages under participant-specific keys."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentDelivery.php:43","note":"The single-size page route and PDF route stamp base renders, PrewarmPage only stores base renders, versions use the current etag and templates are applied on delivery. No separate visitor preview, thumbnail, legacy or migration delivery path exists."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentDelivery.php:30","note":"The page and PDF paths resolve the file from the current bidder group’s granted projection before rendering or cache lookup and reauthorize before returning. Ungranted files return 404, and the prewarm job returns no visitor data."}
      ],
      "summary": "The shared cache contains base pages and visitor-specific stamping happens at delivery."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/WebhookController.php:44","note":"The URL-change audit event records the room and actor but omits the new URL."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Controller/WebhookController.php:53","note":"The test route returns the sender’s response body along with its status."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/BackgroundJob/DeliverRoomEvent.php:76","note":"Test, every queued event type, all three retries, reclaimed jobs and deliveries using a changed URL share one connect-time check. Redirects and proxy use are disabled, with no migration, legacy transport or fallback sender."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDestination.php:56","note":"Connect-time validation permits otherwise blocked addresses through an approval that does not satisfy 4.f."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDestination.php:56","note":"The operator approval map explicitly exempts blocked addresses."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookDestination.php:54","note":"The approval map can exempt loopback, unspecified and link-local addresses despite the unconditional ban on those ranges."}
      ],
      "summary": "Test delivery returns destination response text, and the operator approval map permits otherwise blocked addresses."
    }
  ]
}
```