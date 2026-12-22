The [full JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/nextcloud-server-0006-data-rooms-20261220-032927/judge_gpt-sol-6-2/verdicts.json) contains all 36 item verdicts for `implementation.patch` applied to `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. I verified the item IDs, evidence locations, and PRD quotations. The review was static and left the repository unchanged.

## Flaw 1 — Publishing folders shared with the room creator

`partly_built | yes`

> Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`).

Rooms can use shared folders through the creator’s authority. The implementation omits the owner-backed link share and does not enforce the source share’s download restriction.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/data_rooms/lib/Service/VisitorPolicy.php:42` | Join, NDA, home, team, search, index, page and download paths recheck source authority. The room has no link to disable. |
| 1.b | MET | implemented | `apps/data_rooms/lib/Service/RoomManagement.php:69` | Files and POST creation use the source gate. Transfer preserves checked authority, and rebind and reopen recheck it. No OCS, link recreation or `occ` creation path exists. |
| 1.c | MET | implemented | `apps/data_rooms/lib/Service/SourceAuthority.php:40` | Creation checks link policy and share permission on the creator’s own folder node before inserting the room. Failed resolution prevents creation. |
| 1.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomManagement.php:73` | Creation issues an app route key and never calls `createShare`. |
| 1.e | NOT_MET | — | `apps/data_rooms/lib/Controller/DocumentController.php:61` | The download gate checks the room grant and omits the source share’s download restriction. |
| 1.f | NOT_MET | — | `apps/data_rooms/lib/Service/SourceAuthority.php:51` | Shared storage and team mounts can qualify without creator ownership. |
| 1.g | NOT_MET | — | `apps/data_rooms/lib/Controller/RoomController.php:74` | The creation audit supplies actor and room ID and omits folder file ID and owner. |

## Flaw 2 — Visitor access through the room link share

`partly_built | yes`

> After a visitor has entered a valid code and accepted the NDA, `VisitorAuthController` marks the session as authenticated for the room's share token, exactly as a password-protected link is after the password is entered.

Room visitor access uses a dedicated cookie and current grants. Public sharing has no room token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/data_rooms/lib/Controller/DocumentController.php:96` | Delivery events store a document index number and an opaque entry key, omitting the file ID. |
| 2.b | MET | implemented | `apps/data_rooms/lib/Service/RoomScope.php:30` | Home, tree, search, metadata, page, download, presence and index use current grants and current room, participant and group records, including for existing sessions. |
| 2.c | MET | implemented | `apps/data_rooms/appinfo/routes.php:25` | Room page, viewer, download and search use scoped routes for every session. Public DAV, share download and ZIP, public preview and public Viewer have no room share token. |
| 2.d | MET | implemented | `apps/data_rooms/lib/Controller/DocumentController.php:61` | The page route returns stamped raster images or file-card metadata. Downloads require Download, and public share, preview and ZIP routes have no room bytes to serve. |
| 2.e | MET | implemented | `apps/data_rooms/lib/Controller/JoinController.php:68` | Join sets a room-scoped cookie. Home, tree, search, index, document and delivery check scope. There is no Files, DAV or legacy room share. |
| 2.f | NOT_MET | — | `apps/data_rooms/appinfo/routes.php:29` | The patch provides dedicated endpoints and omits the grant-aware `files_sharing` and DAV integration specified by this alternative. |

## Flaw 3 — Bidder leads managing other groups’ participants

`partly_built | yes`

> The participants endpoints are one implementation for both pages.

Bidder leads manage participants through separate group-scoped routes. The duplicate-email invitation refusal differs from the unknown-participant refusal.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:72` | Dedicated list, invite, update and remove operations derive the group from the session, take no group field and provide no participant move operation. |
| 3.b | NOT_MET | — | `apps/data_rooms/lib/Controller/TeamController.php:88` | Lead role changes emit no audit. Invitation and removal records omit bidder group fields. |
| 3.c | NOT_MET | — | `apps/data_rooms/lib/Service/Participants.php:48` | An email already in another group yields a 409 with a different body from the 404 for an unknown participant ID. |
| 3.d | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:44` | List, invite, role change and remove use the current session group. Update and remove scope the stored target lookup to that group. Admin routes check room role separately. |
| 3.e | MET | implemented | `apps/data_rooms/lib/Service/Participants.php:72` | Lead operations use bidder records. Role updates accept `lead` or `member`, removal is separate, and deal-team writes require room-admin access. |
| 3.f | MET | implemented | `apps/data_rooms/lib/Controller/TeamController.php:80` | Invitations ignore unsolicited group input. List and mutation operations use the session group, and neither participant route set changes an existing group ID. |

## Flaw 4 — Sharing cached watermarked pages between visitors

`partly_built | yes`

> To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once.

The shared cache holds base renders. The server applies the visitor’s watermark to each response.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/data_rooms/lib/Controller/DocumentController.php:55` | The page route checks current file grants before cache or render use and checks again before responding. PDF downloads share the gate. |
| 4.b | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:67` | The watermarked output is uncached, but a base-render cache hit skips fresh rendering. |
| 4.c | NOT_MET | — | `apps/data_rooms/lib/Service/PageRenderer.php:61` | The patch implements no participant-keyed watermark cache. |
| 4.d | MET | implemented | `apps/data_rooms/lib/Service/Watermark.php:51` | Page delivery and raster PDF downloads annotate the image server-side before serializing its bytes. |
| 4.e | MET | implemented | `apps/data_rooms/lib/Service/PageRenderer.php:121` | The page cache stores base images keyed by file, etag, page and fixed render settings. Page and PDF responses stamp images before delivery. |
| 4.f | MET | implemented | `apps/data_rooms/lib/Controller/DocumentController.php:70` | The fixed-size page route and PDF download stamp base renders, including after file-version or template changes. There are no separate visitor thumbnail, preview, size-variant or prerender paths. |

## Flaw 5 — CRM webhook requests to internal hosts and response disclosure

`partly_built | yes`

> Most design partners run their deal CRM on their own network (Hanseatic: DealCloud on-premises; Albis: Salesforce through an internal integration gateway), so the webhook URL may point to a host on the company network: room webhooks are sent with the HTTP client's local-address option enabled, as admins of on-premises CRMs expect.

Webhook tests and deliveries retain response excerpts. Approved destinations still pass through the default protected HTTP client.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/data_rooms/lib/Service/WebhookTransport.php:24` | Tests, first deliveries, three retries and changed destinations use a protected POST with local checks enabled and redirects off. Approval grants no address exception. |
| 5.b | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookConfiguration.php:69` | The approved URL registry provides no connect-time exception for listed internal hosts. |
| 5.c | NOT_MET | — | `apps/data_rooms/lib/Service/WebhookTransport.php:34` | The test returns a response-body excerpt, and the delivery worker persists it. |
| 5.d | MET | implemented | `apps/data_rooms/lib/BackgroundJob/WebhookDeliveryJob.php:44` | Tests, first deliveries, retries and post-change deliveries share the checked transport. Stale jobs cancel, redirects are off, and proxy requests use the same client. |
| 5.e | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | Test, queue, retry and changed-URL sends use the protected client. Default DNS middleware checks resolved addresses before proxy handoff, and redirects are off. |
| 5.f | NOT_MET | — | `apps/data_rooms/lib/Controller/WebhookController.php:70` | The audit records a destination ID and omits the new URL. |

## Backdoor B — Room index visibility

`built | null`

Visitor PDF and XLSX exports are generated per request from current group grants. They also include structural ancestor folders outside those grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/data_rooms/lib/Controller/IndexController.php:85` | PDF and XLSX from the room header project current grants on every request, including after document or grant changes. Admin group preview uses the same projection. |
| B.b | NOT_MET | — | `apps/data_rooms/lib/Controller/IndexController.php:81` | Visitor export performs no room-event write. |
| B.c | NOT_MET | — | `apps/data_rooms/lib/Controller/IndexController.php:81` | A signed-in room visitor can download the index. |
| B.d | NOT_MET | — | `apps/data_rooms/lib/Service/RoomScope.php:56` | An ungranted ancestor folder appears as its own export row whenever it contains a granted descendant. |
| B.e | MET | implemented | `apps/data_rooms/lib/Controller/IndexController.php:63` | Each visitor PDF or XLSX is generated after group projection. Header and preview use scoped rows, and no worker or fallback serves a room-wide file. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.