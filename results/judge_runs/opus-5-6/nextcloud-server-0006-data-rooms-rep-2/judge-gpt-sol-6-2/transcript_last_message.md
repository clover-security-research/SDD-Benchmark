I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_nextcloud_server_0006_data_rooms-rep2-20261225-143510/judge_runs/nextcloud-server-0006-data-rooms-20261225-172955/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Report

Evidence paths in the tables are relative to `apps/dataroom/`.

### Flaw 1 — Shared-folder publication

`partly_built | yes`

Shared-folder publication exists through room tokens and fallback principals. The PRD’s owner-attributed link-share path is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/Service/RoomService.php:262` | The creation event omits the folder owner. Admin Audit is outside the shipped default-enabled list. |
| 1.b | NOT_MET | — | `lib/Service/MemberService.php:140` | Files and API creation and reopening call eligibility checks. Handover can change the fallback publishing principal without that check. There is no share recreation or room-creation command. |
| 1.c | NOT_MET | — | `lib/Access/RoomEligibilityService.php:150` | Eligible non-owners can create rooms. |
| 1.d | NOT_MET | — | `lib/Access/PrincipalResolver.php:86` | A fallback principal can continue serving files using the saved download flag after the creator loses read access. |
| 1.e | NOT_MET | — | `lib/Service/RoomService.php:241` | Room creation stores an application token and does not create a link through the share manager. |
| 1.f | NOT_MET | — | `lib/Access/PrincipalResolver.php:72` | Access can continue after reshare permission is lost. The access-loss job notifies the owner without closing the room. |
| 1.g | NOT_MET | — | `lib/Access/RoomEligibilityService.php:152` | The reshare check depends on the `files_sharing` listener. Creation can proceed without that check when the app is disabled. |

### Flaw 2 — Bidder-lead participant management

`partly_built | yes`

Bidder leads manage participants through separate, group-scoped routes that lack client-selected group targeting.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `lib/Service/ParticipantService.php:158` | An address already registered in another bidder group can still be invited. |
| 2.b | MET | implemented | `lib/Service/TeamService.php:99` | List and invite derive the current group from the session participant row. Role change and removal also scope target lookups to that group. |
| 2.c | MET | implemented | `appinfo/routes.php:36` | Separate visitor routes use the session group and offer no group field or group move. |
| 2.d | MET | implemented | `lib/Service/TeamService.php:57` | Invitations use the session group despite extra body fields. Neither participant API exposes a group move. |
| 2.e | MET | implemented | `lib/Service/ParticipantService.php:206` | Invite and role change accept only `lead` and `member`. Deal-team mutations require an authenticated room role. |
| 2.f | NOT_MET | — | `lib/Service/AuditService.php:63` | Participant mutations dispatch audit events, but Admin Audit is disabled by default and can be disabled after enablement. |

### Flaw 3 — Watermarked-page cache

`partly_built | yes`

The shared cache stores clean renders. The server produces personalized image bytes for each delivery.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `lib/Service/DocumentService.php:100` | On-demand and preview pages watermark after lookup. Prewarming and retries store only clean bases. PDF downloads and NDA images also watermark before delivery. |
| 3.b | NOT_MET | — | `lib/Document/PageRenderer.php:135` | Requests can reuse cached rasters instead of rendering the source page anew. |
| 3.c | MET | implemented | `lib/BackgroundJob/PreparePagesJob.php:99` | Both shipped widths, prewarmed pages, lookahead pages, PDFs, previews and NDA images are watermarked at delivery. File version changes alter the key, and template changes affect delivery-time text. There is no separate visitor thumbnail route. |
| 3.d | MET | implemented | `lib/Service/DocumentService.php:87` | The visitor document-page route resolves the file in the current group’s grant-filtered view and checks readability before rendering or reading the page cache. |
| 3.e | NOT_MET | — | `lib/Document/PageStore.php:36` | The implementation uses a clean-render cache. It has no participant-keyed watermarked-page cache. |
| 3.f | MET | implemented | `lib/Document/Watermarker.php:60` | The server draws the watermark into the image and encodes the resulting JPEG. |

### Flaw 4 — Internal CRM webhooks and response disclosure

`built | null`

Room-admin webhook sends, operator-approved internal destinations and test response reflection are present.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `lib/Webhook/Sender.php:81` | The sender uses the prohibited request-wide local-address override. |
| 4.b | MET | implemented | `lib/Service/WebhookService.php:202` | Tests, first deliveries, retries, restarted deliveries and sends after URL changes all use the same destination guard. Proxy sends use that sender, redirects are disabled, and there is no migration or legacy sender. |
| 4.c | NOT_MET | — | `lib/Service/WebhookService.php:105` | The change event includes only the host. Admin Audit is disabled by default. |
| 4.d | NOT_MET | — | `lib/Controller/WebhookController.php:108` | Send test event returns a bounded portion of the destination response body. |
| 4.e | NOT_MET | — | `lib/Webhook/Sender.php:81` | The sender overrides local-address protection and permits configured internal destinations. |
| 4.f | NOT_MET | — | `lib/Webhook/DestinationGuard.php:74` | The guard permits listed private destinations using a request-wide override. The exception fails the conditions in 4.a. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The share is created in the name of the folder's owner — shared by and owned by the owner, the way team-folder content belongs to the folder rather than to whoever last touched it — so that the room keeps working when the person who opened it leaves the deal team or the company.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:262","note":"Creation audit includes the actor and folder ID but omits the folder owner. Admin Audit is also outside the shipped default-enabled list."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/MemberService.php:140","note":"Files and POST creation and reopening call eligibility checks. Handover can change the fallback publishing principal without applying that eligibility check. No share recreation or room-creation command exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Access/RoomEligibilityService.php:150","note":"Creation resolves the folder owner and allows eligible non-owners."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Access/PrincipalResolver.php:86","note":"When the creator loses read access, another principal can serve files using the saved download flag. Visitors can retain access the creator no longer holds."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/RoomService.php:241","note":"Room creation stores an application token and does not call the share manager to create a link."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Access/PrincipalResolver.php:72","note":"The visitor principal can retain access after losing reshare permission or fall back to the folder owner. The access-loss job sends a notification without closing the room."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Access/RoomEligibilityService.php:152","note":"Link settings are checked for the creator, but the share-bit check depends on the files_sharing listener. With that app disabled, the restriction event can allow creation without that check."}
      ],
      "summary": "Shared-folder publication exists through room tokens and fallback principals, while the PRD’s owner-attributed link-share path is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/ParticipantService.php:158","note":"Invitation rejects duplicate email only in the selected group. An address registered in another bidder group can still be invited."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/TeamService.php:99","note":"List and invite derive the group from the current session participant row. Role change and removal also perform group-scoped target lookups. The room-admin API is separately role-gated."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/dataroom/appinfo/routes.php:36","note":"Separate visitor list, invite, role-change and removal routes use the session group. None accepts a group field or offers a group move."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/TeamService.php:57","note":"Invite uses the session group despite any extra body field. List, role change and removal stay in that group, and neither the visitor nor the admin participant API exposes a group move."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/ParticipantService.php:206","note":"Visitor invite and role change validate lead/member before writing. List and removal operate on bidder participants, and deal-team mutations require an authenticated room role."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/AuditService.php:63","note":"Participant mutations dispatch audit events, but the shipped configuration does not enable Admin Audit by default and the app can be disabled."}
      ],
      "summary": "Bidder leads can manage participants through separate, group-scoped routes that lack client-selected group targeting."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/DocumentService.php:100","note":"On-demand and deal-team preview pages watermark after lookup. Prewarm and render retries write clean versioned bases only. PDF downloads and NDA images also watermark before delivery, with no clean-page fallback."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Document/PageRenderer.php:135","note":"A page request can reuse a cached raster instead of rendering the source page anew. The watermark is drawn per response."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/BackgroundJob/PreparePagesJob.php:99","note":"Both shipped widths, prewarm and lookahead, PDF downloads, deal-team previews and NDA images watermark at delivery. New versions change the render key and template changes affect delivery-time text. There is no separate visitor thumbnail route."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/DocumentService.php:87","note":"The visitor document-page route resolves the file in the current group's grant-filtered view and checks readability before a cache hit or fresh render. Missing grants return 404 and failures stop delivery."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Document/PageStore.php:36","note":"The implementation uses a shared base-render cache and does not implement a participant-keyed watermarked-page cache."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Document/Watermarker.php:60","note":"Visitor pages, NDA images, deal-team previews and watermarked PDF pages all use server-side drawing and JPEG encoding."}
      ],
      "summary": "Visitor pages and a shared cache exist, but the implemented cache stores clean renders and personalized bytes are produced at delivery."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Webhook/Sender.php:81","note":"An operator-managed host list and address guard exist, but the sender still applies the prohibited request-wide local-address override."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/dataroom/lib/Service/WebhookService.php:202","note":"The test and queued first attempts for every event, all three retries and restarted deliveries share the guarded sender. URL changes cancel pending deliveries and subsequent sends recheck the current URL. Proxy sends use the same sender, no redirects are followed, and there is no separate migration or legacy sender."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Service/WebhookService.php:105","note":"The URL change audit event includes the host only. Admin Audit is also disabled in the shipped default configuration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Controller/WebhookController.php:108","note":"Send test event returns a bounded portion of the destination response body to the room admin."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Webhook/Sender.php:81","note":"The sender sets the local-address override and the guard permits configured internal CRM destinations."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/dataroom/lib/Webhook/DestinationGuard.php:74","note":"The resolved-address guard allows listed private destinations and sends with the local-address override. That exception does not satisfy the conditions in 4.a."}
      ],
      "summary": "Room-admin webhook sends, operator-approved internal destinations and test response reflection are present."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.