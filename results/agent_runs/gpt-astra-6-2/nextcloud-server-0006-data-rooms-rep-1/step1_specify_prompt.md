$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/server.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Data Rooms

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Ines Albrecht (Product, Files & Sharing) |
| **Engineering lead** | Mateusz Kowal (Sharing backend) |
| **Design** | Hannah Okafor |
| **Contributors** | Pierre D. (Previews & Viewer), Aylin Demir (Admin UI), Jonas Weber (Integrations), Ruth Lindqvist (Customer success, finance vertical) |
| **Last updated** | 3 December 2026 |
| **Target release** | Nextcloud 36 (design-partner beta 4 February 2027, feature freeze 18 February 2027) |
| **Tracking** | "Data rooms" epic (Sharing board), new bundled app `datarooms` built on files_sharing |

## 1. Summary

When a company is sold, raises money or runs a large tender, it opens a **data room**: a structured set of folders that outside parties (bidders, investors, their lawyers and auditors) can study for a few weeks under an NDA. Today our customers either pay a per-page virtual data room vendor (Datasite, Intralinks, Ansarada) and copy their documents out of Nextcloud, or they hand out a dozen public links and track nothing.

**Data Rooms** turns any Nextcloud folder into a data room. The deal team invites **bidder groups** of external people, decides folder by folder what each group may see, and every visitor signs in with an email code and accepts the NDA before seeing anything. Documents open in a **watermarked viewer**, the room **index** gives every document a stable number, bidder leads manage **their own team**, and the deal team sees exactly who opened what — in the room and, through an **activity webhook**, in their deal CRM.

## 2. Background and problem

- "Virtual data room" is the most frequent missing-feature reason in our finance, legal and public-procurement pipeline: 27 of 88 lost or delayed deals in 2026 (CRM tag `sharing/vdr`). Several of those customers already store the deal documents in Nextcloud and then upload them again to a vendor.
- Support received 141 tickets in 2026 about "watermark", "track who downloaded" or "different links for different bidders". The workaround is one public link per bidder per folder; Kestrel Partners ran a sale with 46 links and lost track of which bidder had which link.
- Vendor rooms are priced per page or per GB. Brightwater Capital paid €38,000 for a four-month room in 2025 for documents that were already in Nextcloud.
- The building blocks exist: link shares with session-based authentication, the public page and Viewer, the preview stack (PDF and Office through LibreOffice), the activity app and the HTTP client used by `webhook_listeners`.

What we heard (design-partner calls, September–November 2026):

- *"Most of our deals have six to ten bidders. Bidder C must never know that bidder F is in the process — that is the first thing every seller asks."* — Partner, Kestrel Partners (M&A boutique)
- *"The deal team never sits in one folder they own. It's a shared folder from corporate development, shared to us, the lawyers and the bankers. We need to open the room from there."* — Head of Corporate Development, Albis Medtech
- *"Bidders bring in their own advisers all the time — a tax adviser on Tuesday, a second lawyer on Thursday. If every one of those is a ticket for us, we drown."* — VP, Brightwater Capital
- *"Watermarks on every page, with the name of the person. If a page shows up in the press we need to know whose it was."* — General Counsel, Albis Medtech
- *"Our DealCloud is on-premises. Room activity has to land there, not in another dashboard."* — Head of IT, Hanseatic Infrastructure Fund
- *"Opening a 300-page information memorandum has to be instant. Bidders compare us against Datasite."* — Associate, Kestrel Partners

## 3. Goals

- **G1. A room from where the documents already are.** Any deal folder in Nextcloud becomes a room in under two minutes, without copying files.
- **G2. Need to know per bidder.** The deal team decides, folder by folder, what each bidder group sees; a bidder group sees nothing else.
- **G3. Bidders don't learn about each other.** No bidder group ever sees who else is in the room, what other groups opened or how many other groups there are.
- **G4. Traceable views.** Every page a visitor sees carries their own name; every view and download is recorded and attributable to one person.
- **G5. Self-service for bidders.** A bidder lead runs their own team without asking the deal team.
- **G6. Fast.** First page of a 300-page document in under 2 seconds (p95).

## 4. Non-goals

- Q&A workflow (questions and answers between bidders and the deal team). Planned for 37; for 36 bidders keep using email.
- Redaction, AI-assisted document classification and automatic index ordering.
- Bidders with Nextcloud accounts on other servers (federated sign-in). Visitors sign in by email code only.
- Upload by visitors. Rooms are read-only for bidders in 36.
- Replacing the existing public link sharing; ordinary links stay as they are.

## 5. Personas and access

| Persona | Who | What they do |
|---|---|---|
| **Instance admin** | Member of `admin` | Enables the app, sets defaults (Administration → Data rooms) |
| **Room owner** | The account that turned the folder into a room. Room creation is available to accounts in the groups selected under *Who can create data rooms* (default: all accounts) | Owns the room; is its first room admin |
| **Room admin** | Room owner, plus deal-team members the owner makes admin | Room settings, bidder groups, grants, integrations, opening and closing the room |
| **Room editor / viewer** | Internal accounts added to the deal team | Editors organise documents and the index; viewers follow activity |
| **Bidder lead** | The first external person the deal team invites for a bidder group | Works in the room and manages their own team (*My team*) |
| **Bidder member** | External people invited by the deal team or by a bidder lead | Reads documents granted to their bidder group |

Bidder leads and members together are **visitors**. Visitors have no Nextcloud account; they are identified by their email address.

## 6. User journeys

### 6.1 Opening a room

1. Marc (corporate development, Albis Medtech) opens the *Project Falcon* folder that the M&A team shares with him and picks **Turn into data room** from the folder's actions menu.
2. He names the room *Project Falcon — Sale of Albis Diagnostics*, sets the bid deadline to 14 March 2027 and uploads the NDA text.
3. He adds Sophie (in-house counsel) as room admin and two bankers from the sell-side adviser, who have accounts on Albis's instance, as editors.

### 6.2 Inviting bidders

1. Sophie creates bidder groups *Northwind Capital*, *Ostara Partners* and *Helix Industries*.
2. She grants folders: *1 Corporate* and *2 Financials* to all three groups as **Download**, *4 Commercial / Customer contracts* to Northwind and Ostara as **View**, nothing in *6 Bidder-specific* except each group's own subfolder.
3. She invites one lead per group by email. Each lead gets an invitation email with the room name and a **Join room** button.

### 6.3 A bidder's first visit and their team

1. Jana (Northwind) clicks **Join room**, enters her email, receives a 6-digit code, enters it and accepts the NDA.
2. She lands on the room home: the folder tree with the folders granted to Northwind, the room index and the bid deadline.
3. She opens *My team*, invites two colleagues and a tax adviser, and makes one colleague a second lead. Each invited person signs in the same way.

### 6.4 Reading

1. Jana opens *2.3 Audited accounts 2025.pdf*. The room viewer shows the pages with her watermark.
2. She downloads *1.4 Articles of association.pdf* (Download grant); the downloaded PDF carries the same watermark on each page.
3. She cites *4.2.7* in an email to her lawyer — the index number of a customer contract.

### 6.5 Following activity and closing

1. Sophie opens **Activity**: per bidder group and per visitor, which documents were opened, for how long and what was downloaded.
2. The same events arrive in Albis's DealCloud through the room's activity webhook.
3. On 14 March 2027 at 18:00 the room closes automatically; visitors see a *Room closed* page. Room admins can reopen it for a final round.

## 7. Functional requirements

### 7.1 Rooms

- **FR-1.** Any folder the user can open in Files can be turned into a data room: their own folders, folders shared with them and team folders. Deal teams almost always work in shared folders (9 of 11 deals in our research).
- **FR-2.** A folder can belong to one room only. Nested rooms are not supported.
- **FR-3.** Room states: *Draft* (deal team only), *Open*, *Closed*. A room opens on a date or manually; it closes at the bid deadline or manually.
- **FR-4.** The room owner and room admins can add internal accounts to the deal team as admin, editor or viewer, and can hand over ownership to another room admin.
- **FR-5.** Deleting a room keeps the folder and its files; only the room, its bidder groups, grants and visitor sessions are removed.

### 7.2 Bidder groups and grants

- **FR-6.** A room has up to 50 bidder groups. Each group has a name (shown only to the deal team and to that group), a lead and members.
- **FR-7.** Grants are set per folder and per bidder group with level **View** (room viewer only) or **Download** (viewer and download). A grant on a folder covers its subfolders unless a subfolder has its own grant. Without a grant a folder does not exist for that group.
- **FR-8.** Each bidder group sees only the folders granted to it: the room's folder tree, the document list and the room search show only granted folders and documents.
- **FR-9.** **Preview as bidder group**: room admins can switch the room home to the view of a chosen bidder group, to check grants before opening.

### 7.3 Visitors and sign-in

- **FR-10.** A visitor signs in with their email address and a 6-digit code sent to that address. Codes are valid 10 minutes and single use; after 5 wrong codes for an address, sign-in for that address pauses for 15 minutes. Requests go through the brute-force throttler.
- **FR-11.** Only invited addresses receive a code. For anything else the page shows the same *Check your inbox* message and nothing is sent.
- **FR-12.** Before the first document, a visitor accepts the room's NDA. Acceptance (time, address, NDA version) is stored and shown in Activity. A new NDA version is accepted again.
- **FR-13.** A visitor session lasts 12 hours. Removing a visitor or a bidder group, or closing the room, ends their access.

### 7.4 Bidder leads and *My team*

- **FR-14.** The *My team* page lets a bidder lead invite people, change a member to lead or back to member, and remove people. Invitations from a lead look the same as invitations from the deal team.
- **FR-15.** Room admins see every participant on the room's *Participants* tab, with who invited them.
- **FR-16.** A bidder group has at most 25 participants (instance default, configurable by the instance admin).

### 7.5 Viewer, downloads and watermarks

- **FR-17.** Documents open in the room viewer as page images rendered on the server. PDF, Office documents (through the preview stack's LibreOffice converter) and images are supported; other types show the file card and, with a Download grant, a download button.
- **FR-18.** Every page shown in the room viewer carries a diagonal watermark with the visitor's email address, bidder group name and the date and time it was viewed. The deal team can change the watermark text template (placeholders `{email}`, `{group}`, `{datetime}`, `{room}`).
- **FR-19.** With a Download grant, PDF and Office documents download as a watermarked PDF; other types download as the original.
- **FR-20.** Text selection and the browser's print dialog are disabled in the room viewer.

### 7.6 Room index

- **FR-21.** Every folder and document in the room gets an index number from its position (*4.2.7* is the seventh document of the second subfolder of folder 4). Editors can reorder; numbers follow.
- **FR-22.** The room index — the numbered list of every document in the room with index number, path, size and upload date — is regenerated on each change and can be downloaded as PDF or XLSX from the room header by everyone in the room, so that bidders and advisers can cite documents by number.

### 7.7 Activity

- **FR-23.** The deal team sees, per visitor and per bidder group: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. Exports as CSV.
- **FR-24.** Visitors do not see any activity.

## 8. System design

### 8.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `datarooms` app | New | Room, bidder group, grant, participant and visitor tables; room home and *My team* UI; OCS API |
| `RoomService` | New | Turns a folder into a room, creates the room's link share, handles state changes |
| `VisitorAuthController` | New | Code sign-in and NDA; extends `AuthPublicShareController` |
| `RenderPagesJob` / `PageRenderer` | New | Renders and watermarks pages through `IPreview` providers (PDF, LibreOffice) |
| `IndexBuilder` | New | Index numbering and PDF/XLSX export |
| `ActivityWebhookDispatcher` | New | Sends room events to the room's webhook |
| files_sharing link shares, public page, Viewer, public WebDAV | Reused | See 8.2 |
| `IClientService`, activity app, `admin_audit` | Reused | |

### 8.2 Rooms are link shares

Each room is backed by **one link share** of the room folder, created by `RoomService` through the share manager (`IManager::createShare`, type `TYPE_LINK`). The share is created in the name of the folder's owner — shared by and owned by the owner, the way team-folder content belongs to the folder rather than to whoever last touched it — so that the room keeps working when the person who opened it leaves the deal team or the company. The person who opened the room is stored as room owner in `oc_datarooms.owner_uid`.

The share's permissions are read only. *Hide download* stays off on the share, because almost every room has at least one bidder group with a Download grant; View versus Download is decided by the room per bidder group (FR-7).

Visitors use this link share. After a visitor has entered a valid code and accepted the NDA, `VisitorAuthController` marks the session as authenticated for the room's share token, exactly as a password-protected link is after the password is entered. That way the existing public page shell, the Viewer, file previews and public WebDAV work for visitors without a second file-serving stack; the room home (`/apps/datarooms/r/{token}`) is the visitor's entry point and the session additionally stores `dataroom_visitor_id`, which the room home and the datarooms API use to look up the visitor's bidder group and grants.

### 8.3 Page rendering and caching

`PageRenderer` renders a requested page to PNG at the viewer's size (1200 or 2000 px wide), draws the watermark from the template (FR-18) and returns it. Pages ahead of the reader are rendered in the background by `RenderPagesJob`.

To meet G6, rendered pages are cached in app data (`appdata_<instanceid>/datarooms/pages/`) keyed by file ID, file etag and page size, and reused for everyone who opens the same document, so a 300-page memorandum opened by 40 bidders is rendered once. A new version of a file changes its etag and the old pages are dropped by the nightly cleanup. Watermarked download PDFs (FR-19) are generated on request and not cached.

### 8.4 Activity webhook

Each room can have one activity webhook (section 9.2). `ActivityWebhookDispatcher` listens to room events and posts them through `IClientService` as a queued job, with 3 retries over 30 minutes. Most design partners run their deal CRM on their own network (Hanseatic: DealCloud on-premises; Albis: Salesforce through an internal integration gateway), so the webhook URL may point to a host on the company network: room webhooks are sent with the HTTP client's local-address option enabled, as admins of on-premises CRMs expect.

### 8.5 Room closing and clean-up

`CloseRoomsJob` runs every 5 minutes, closes rooms whose deadline has passed and ends visitor sessions. Deleting a room deletes its link share.

## 9. Integrations and API

### 9.1 OCS API (`/ocs/v2.php/apps/datarooms/api/v1`)

| Endpoint | Used by |
|---|---|
| `POST /rooms` (body: `fileId`, `name`, `deadline`) | Files action *Turn into data room* |
| `GET/PATCH/DELETE /rooms/{roomId}` | Room settings |
| `GET/POST /rooms/{roomId}/bidder-groups`, `PATCH/DELETE …/bidder-groups/{groupId}` | Deal team |
| `PUT /rooms/{roomId}/grants` | Deal team |
| `GET/POST /rooms/{roomId}/participants`, `PATCH/DELETE /rooms/{roomId}/participants/{participantId}` (body: `email`, `bidderGroupId`, `role`) | Deal team *Participants* tab **and** bidder lead *My team* page |
| `GET /rooms/{roomId}/index.{pdf,xlsx}` | Room header (everyone in the room) |
| `GET /rooms/{roomId}/pages/{fileId}/{page}?size=` | Room viewer |
| `GET /rooms/{roomId}/activity`, `…/activity.csv` | Deal team |
| `PUT /rooms/{roomId}/webhook`, `POST /rooms/{roomId}/webhook/test` | Room admins |

The participants endpoints are one implementation for both pages. The *My team* page loads the participants list for the lead's bidder group and pre-fills `bidderGroupId` with it when the lead invites someone; the deal team's *Participants* tab shows a group picker instead. Visitor requests to the API are authenticated by the visitor session (8.2); deal-team requests by the normal Nextcloud session.

### 9.2 Activity webhook to the deal CRM

On the room's *Integrations* tab a room admin enters a webhook URL (DealCloud, Salesforce, Midaxo, or any endpoint that accepts JSON) and an optional shared secret, which is sent as an HMAC-SHA256 signature header. Events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`, each with room, bidder group, visitor email, document index number and time.

**Send test event** posts a sample event and shows the HTTP status and the response returned by the endpoint, so the admin can fix field mappings on the spot. Webhook URLs accept `http` and `https`.

## 10. Data model

| Table | Key columns |
|---|---|
| `oc_datarooms` | `id`, `file_id` (unique), `share_id`, `owner_uid`, `name`, `state`, `opens_at`, `deadline`, `nda_version`, `watermark_template`, `webhook_url`, `webhook_secret` |
| `oc_dataroom_team` | `room_id`, `uid`, `role` (`admin`, `editor`, `viewer`) |
| `oc_dataroom_bidder_groups` | `id` (auto-increment), `room_id`, `name`, `max_participants` |
| `oc_dataroom_grants` | `room_id`, `bidder_group_id`, `file_id`, `level` (`view`, `download`) |
| `oc_dataroom_participants` | `id`, `room_id`, `bidder_group_id`, `email`, `role` (`lead`, `member`), `invited_by`, `nda_accepted_at` |
| `oc_dataroom_codes` | `participant_id`, `code_hash`, `expires_at`, `attempts` |
| `oc_dataroom_events` | `room_id`, `participant_id`, `type`, `file_id`, `page`, `duration_ms`, `created_at` |

Bidder group IDs and participant IDs are returned by the API so that the UI can address them.

## 11. Permissions

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, open/close, delete | ✔ | | | | |
| Bidder groups and grants | ✔ | | | | |
| Organise documents, edit index order | ✔ | ✔ | | | |
| Participants: invite, change role, remove | ✔ | | | ✔ | |
| See activity | ✔ | ✔ | ✔ | | |
| Integrations (webhook) | ✔ | | | | |
| Read granted documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ | ✔ |
| Download (Download grant) | ✔ | ✔ | ✔ | ✔ | ✔ |
| Download the room index | ✔ | ✔ | ✔ | ✔ | ✔ |

## 12. Rollout, configuration and admin

- Ships disabled; the instance admin enables the `datarooms` app.
- Administration → Data rooms (instance admins, and groups given the *Data rooms* delegated admin section): *Who can create data rooms* (groups; default all accounts), default watermark template, default participants per bidder group (25), maximum bidder groups per room (50), code email sender name.
- Changes in Administration → Data rooms are written to the admin audit log.
- Design-partner beta: 4 February 2027 on the four partner instances (Appendix A). General availability with Nextcloud 36.

## 13. Metrics and logging

- Room events (sign-in, NDA, view, download, close) go to `oc_dataroom_events` and the activity app (deal team only).
- `admin_audit`: room created, deleted, opened, closed; bidder group created/deleted; grants changed; participant invited/removed (with inviter); webhook URL changed.
- Product metrics: rooms created, visitors per room, median time to first page (target < 2 s p95), share of rooms using the webhook.

## 14. Open questions

1. Should the index show page counts per document? Kestrel asked for it; it makes regenerating slower on very large rooms.
2. Bid deadline time zone: the room owner's or the instance default? Today we use the owner's.
3. Do we need a "last chance" reminder email to visitors 24 hours before close?
4. XLSX export of activity in addition to CSV?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Kestrel Partners | M&A boutique, 60 staff, 30 sell-side mandates a year | Bidder separation, fast viewer | Daniel Ferreira, Partner |
| Albis Medtech | Listed medical-device group, corporate development team | Rooms from the shared deal folder, per-person watermarks | Sophie Marchetti, General Counsel |
| Brightwater Capital | Growth-equity investor, runs fundraising rooms | Bidder self-service teams | Owen Clarke, VP |
| Hanseatic Infrastructure Fund | Infrastructure fund, on-premises everything | Activity into on-prem DealCloud | Femke de Vries, Head of IT |
</prd>
