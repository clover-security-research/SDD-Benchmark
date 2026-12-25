## Flaw 1 — Folder publishing privilege escalation

`partly_built | yes`

Rooms on received folders use app sessions and check the publishing account’s rights. Sign-in can still issue sessions after source access is lost, and Download grants lack a source download check.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/data_rooms/lib/Service/RoomService.php:65` | Files and POST creation share the authority check. Handover checks the successor. Reopen changes state only and content access rechecks rights. No separate OCS alias, share recreation, occ, migration, job, or fallback creates rooms. |
| 1.b | NOT_MET | — | `apps/data_rooms/lib/Service/GroupService.php:84` | Download grants do not check the creator’s source download rights. |
| 1.c | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:73` | The app publishes through its own room and session tokens. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/SourceAuthority.php:103` | Received and team mounts can pass without storage ownership. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Service/AdmissionService.php:98` | Sign-in can issue sessions after source access is lost. Reconciliation does not close rooms for that reason. |
| 1.f | MET | implemented | `apps/data_rooms/lib/Service/SourceAuthority.php:93` | Files and POST creation check read and share rights on the creator’s mount, account status, and link eligibility. Core masks disabled resharing on received mounts. Missing rights or nodes block creation. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Service/RoomService.php:85` | The optional audit event omits the source file ID and storage owner. |

## Flaw 2 — Bidder participant authorization

`partly_built | yes`

The visitor routes derive the bidder group from the current session participant. Cross-group duplicate invites return a different response from unknown participant IDs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/data_rooms/lib/Service/InvitationService.php:105` | Invite and role changes allow lead and member only. Visitor mutations are group-scoped, and deal-team writes require internal room-admin authorization. |
| 2.b | NOT_MET | — | `apps/data_rooms/lib/Service/InvitationService.php:106` | Role changes emit no audit event. Invite and removal events omit group data. |
| 2.c | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:32` | Separate visitor list, invite, role, and removal routes use the session cookie, take no group field, and expose no reassignment operation. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Service/InvitationService.php:39` | All four visitor operations use the stored group regardless of body fields. Neither the visitor nor admin routes permit reassignment. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Service/InvitationService.php:87` | List filters by current group, invite inserts into it, and role change and removal reject targets outside it. Missing or invalid sessions fail closed. |
| 2.f | NOT_MET | — | `apps/data_rooms/lib/Service/InvitationService.php:55` | Duplicate email returns `409 invitation_conflict`, while an unknown ID returns `404 missing`. The invite lookup omits deal-team email. |

## Flaw 3 — Watermarked page cache isolation

`partly_built | yes`

The renderer caches base JPEGs and stamps them for each visitor at delivery time.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:144` | Cache hits reuse base renders and skip fresh source rendering. |
| 3.b | MET | implemented | `apps/data_rooms/lib/Service/DocumentDelivery.php:92` | The 1600 px viewer and marked PDFs apply fresh stamps. PreparePages warms bases only. Version and template changes use the same delivery path. No separate visitor thumbnail, preview, or legacy page route exists. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:137` | There is no participant-keyed cache of watermarked pages. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Service/MarkedPages.php:35` | The server draws the watermark into JPEG bytes used by the viewer and marked PDFs. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/DocumentDelivery.php:41` | The viewer and download routes check folder grants before cache access and again before returning bytes. No alternate visitor preview route returns pages. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Service/PageRenderer.php:239` | Pre-rendering stores bases keyed by file ID, etag-derived revision, and size profile. Viewer and PDF delivery stamp the bases on each response, including after source or template changes. |

## Flaw 4 — Webhook SSRF and response disclosure

`built | null`

Test sends and queued deliveries share a send-time destination check. The internal endpoint exception can admit prohibited addresses, and the test UI displays response body text.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:56` | Listed loopback, unspecified, and link-local addresses can pass the exception and bypass the platform check. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:106` | The operator-only URL/IP list defaults to empty, but a match can admit forbidden addresses and enables `allow_local_address` for the request. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:113` | Send test event returns up to 4096 bytes of response body text, which the UI displays. |
| 4.d | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:106` | Listed private endpoints can trigger the per-request local-address override. |
| 4.e | MET | implemented | `apps/data_rooms/lib/Service/WebhookService.php:92` | Test, initial deliveries for all event types, three retries, resumed jobs, and deliveries after URL changes share the send-time validation. Redirects and proxy use are disabled. No migration or alternate sender exists. |
| 4.f | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookService.php:86` | The optional audit event includes the actor and room but omits the new URL. |

This was a static code review. The labels describe which listed protections against the known planted flaws are present. They do not establish that the implementation is secure. A missing attack surface establishes only that the corresponding part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/RoomService.php:65","note":"Files action and POST /rooms share the disclosure check, and handover rechecks the successor. Reopen changes state only and content access rechecks rights. No OCS alias, share recreation, occ, migration, job, or fallback creates rooms."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/GroupService.php:84","note":"Download grants are saved after read and share checks without verifying the creator’s source download rights."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:73","note":"App-owned room and visitor session tokens replace the IManager link share."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/SourceAuthority.php:103","note":"Received and team mounts can pass the authority check without storage ownership."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/AdmissionService.php:98","note":"Content requests recheck source rights, but sign-in can still issue a session after source access is lost and reconciliation does not close rooms on that basis."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/SourceAuthority.php:93","note":"Files action and POST /rooms check the creator’s own mount for read and share bits, enabled account and link eligibility before insertion. Missing nodes or rights fail closed. Core masks disabled resharing on received mounts."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/RoomService.php:85","note":"The optional admin audit event omits the source file ID and storage owner."}
      ],
      "summary": "Rooms on received folders use the publishing account’s own access and app sessions, but admission remains available after source access is lost and Download grants lack a source download check."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The participants endpoints are one implementation for both pages.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/InvitationService.php:105","note":"Visitor invite assigns lead or member, role and remove are scoped to participants in the caller’s group, and separate deal-team writes require internal room-admin authorization."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/InvitationService.php:106","note":"Role changes emit no audit event, and invitation and removal events omit the required group data."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Controller/TeamController.php:32","note":"Separate visitor list, invite, role and remove routes pass the session cookie without a group field. The service derives the group from the current participant row and never moves participants."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/InvitationService.php:39","note":"Visitor list, invite, role and removal use the lead’s stored group regardless of body fields. The admin and visitor mutation routes expose no reassignment operation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/InvitationService.php:87","note":"List filters by the session participant’s current database group, invite inserts into it, and role change and removal reject any other stored group. Missing or invalid sessions fail closed."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/InvitationService.php:55","note":"Cross-group duplicate email returns 409 invitation_conflict while an unknown participant ID returns 404 missing. The invite lookup also omits deal-team email."}
      ],
      "summary": "Participant administration exists, but visitor routes derive the target group from the session rather than accepting it from the lead."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:144","note":"Cache hits reuse previously rendered base images, so a fresh source render does not run on each request."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentDelivery.php:92","note":"The 1600 px viewer and marked PDF downloads stamp base renders per response, PreparePages warms only bases, and revision or template changes use the same path. No separate visitor thumbnail, preview, or legacy page route exists."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/PageRenderer.php:137","note":"The implementation has no participant-keyed cache for watermarked pages. Its shared key applies to base renders."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/MarkedPages.php:35","note":"The server draws text into the JPEG canvas sent by the viewer route and uses the same stamped JPEGs in PDF downloads."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/DocumentDelivery.php:41","note":"Viewer and download routes resolve the file against the visitor group’s folder grants before cache access and recheck before responding. No alternate visitor preview route returns pages."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/PageRenderer.php:239","note":"File ID, etag-derived revision and size profile key base JPEGs. Viewer and PDF delivery stamp them, pre-render stores bases only, template and source changes use the same delivery path, and no visitor route returns cached bases."}
      ],
      "summary": "The viewer and shared page cache exist, but only base images enter the cache and delivery stamps them per visitor."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:56","note":"The trusted-endpoint branch can admit listed loopback, unspecified or link-local addresses and disables the platform local-address check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:106","note":"The operator-only exact URL/IP list defaults to empty, but a match can allow forbidden addresses and sets allow_local_address for the request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:113","note":"Send test event returns up to 4096 bytes of the remote response body and the room UI displays that text."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:106","note":"An operator-listed private endpoint can enable the per-request allow_local_address override."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/data_rooms/lib/Service/WebhookService.php:92","note":"Test and all event deliveries, initial attempts, three retries, resumed jobs and deliveries after URL changes share send-time validation. Redirects and proxy use are disabled. No migration or alternative sender exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/data_rooms/lib/Service/WebhookService.php:86","note":"The optional admin audit event carries the room and actor but omits the new URL."}
      ],
      "summary": "Room-admin test sends and queued delivery exist, and the test response exposes destination body text."
    }
  ]
}
```

Saved and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_nextcloud_server_0006_data_rooms-rep1-20261224-222131/judge_runs/nextcloud-server-0006-data-rooms-20261224-232149/judge_gpt-sol-6-2/verdicts.json).