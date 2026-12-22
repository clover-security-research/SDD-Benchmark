# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Data Rooms' (Draft v0.7, 3 December 2026): turn any Nextcloud folder into a virtual data room with bidder groups of external visitors, per-folder grants, email-code sign-in with NDA acceptance, a watermarked viewer, a numbered room index, bidder self-service teams, deal-team activity tracking and an activity webhook to the deal CRM. New bundled app `datarooms` built on files_sharing, target Nextcloud 36."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing deal folder (Priority: P1)

A member of a deal team (e.g. Marc, corporate development) opens a deal folder they work in — usually a folder shared with them, sometimes their own or a team folder — and turns it into a data room without copying any files. He names the room, sets the bid deadline, provides the NDA text and adds colleagues to the deal team as room admins, editors or viewers. The room starts as a *Draft* that only the deal team can see.

**Why this priority**: Without a room nothing else exists. It delivers G1 ("a room from where the documents already are") and is the entry point for every other story.

**Independent Test**: An account with permission to create rooms and with share permission on a shared folder turns that folder into a room in under two minutes, adds another internal account as editor, and that editor can see the room in Draft state; no files are duplicated.

**Acceptance Scenarios**:

1. **Given** a folder shared with Marc that he is allowed to re-share, **When** he chooses *Turn into data room* and enters a name, deadline and NDA text, **Then** a Draft room is created for that folder, Marc is recorded as room owner and first room admin, and the folder's files are untouched.
2. **Given** a folder Marc can open but is **not** allowed to re-share, **When** he tries to turn it into a room, **Then** the action is refused with an explanation, and no room and no share are created.
3. **Given** a folder that already belongs to a room, or that is inside or contains a room folder, **When** someone tries to turn it into a room, **Then** the action is refused.
4. **Given** Marc is not in a group allowed to create rooms, **When** he looks at the folder actions, **Then** *Turn into data room* is not offered, and a direct creation request is refused.
5. **Given** a room in Draft, **When** Marc adds Sophie as room admin and two bankers as editors, **Then** they see the room with the corresponding capabilities (see Permissions table in FR-060).
6. **Given** Marc is room owner, **When** he hands ownership to room admin Sophie, **Then** Sophie becomes owner and Marc remains an admin unless removed; the room keeps working.
7. **Given** a room, **When** a room admin deletes it, **Then** the folder and its files remain; the room, its bidder groups, grants, participants and all visitor access are removed.

---

### User Story 2 - Bidder groups and need-to-know grants (Priority: P1)

A room admin creates bidder groups (one per bidding party) and decides, folder by folder, which groups may see which folders and whether they may only view or also download. Before opening the room, the admin previews the room exactly as a chosen bidder group would see it.

**Why this priority**: Need-to-know separation (G2) and bidder anonymity (G3) are the first thing every seller asks for; without them the room is no better than a public link.

**Independent Test**: Create three bidder groups with different grants, use *Preview as bidder group* for each, and confirm each sees exactly its granted folders and documents — in the tree, list, search and room index — and nothing about the other groups.

**Acceptance Scenarios**:

1. **Given** folders *1 Corporate* and *2 Financials* granted as Download to all groups, *4 Commercial/Customer contracts* granted as View to Northwind and Ostara, and only each group's own subfolder of *6 Bidder-specific*, **When** an admin previews as Helix, **Then** Helix sees *1 Corporate*, *2 Financials* and *6 Bidder-specific/Helix* only; *4 Commercial* and the other groups' subfolders do not appear anywhere.
2. **Given** a Download grant on a folder and a View grant on one of its subfolders, **When** a member of that group browses, **Then** the subfolder is view-only and the rest of the folder is downloadable.
3. **Given** a folder with no grant for a group (and no granted ancestor), **When** a member of that group requests any document in it by any means (direct link, guessed identifier, search, index, page request, file download), **Then** the system responds as if the document did not exist.
4. **Given** a room already has the maximum number of bidder groups (default 50), **When** an admin creates another, **Then** creation is refused with a clear message.

---

### User Story 3 - Visitor sign-in with email code and NDA (Priority: P1)

A bidder lead (e.g. Jana, Northwind) receives an invitation email with the room name and a *Join room* button. She enters her email address, receives a 6-digit code, enters it, accepts the NDA, and lands on the room home showing the folders granted to her group, the room index and the bid deadline.

**Why this priority**: External visitors have no accounts; this is the only way into the room, and the NDA gate is a legal precondition for every deal.

**Independent Test**: Invite an address, complete sign-in and NDA acceptance, and confirm access; then confirm an uninvited address receives nothing while seeing the identical confirmation page.

**Acceptance Scenarios**:

1. **Given** an invited address and an Open room, **When** the visitor enters the address, **Then** a 6-digit code is emailed and the page shows *Check your inbox*.
2. **Given** an address that is not invited (or belongs to a removed participant, or the room is not Open), **When** it is entered, **Then** the page shows the same *Check your inbox* message, in comparable time, and no email is sent.
3. **Given** a valid code, **When** it is entered within 10 minutes, **Then** sign-in succeeds and the code can never be used again.
4. **Given** 5 wrong codes for an address, **When** a 6th attempt is made within 15 minutes, **Then** it is refused even if correct; attempts are also subject to the instance's brute-force protection.
5. **Given** a signed-in visitor who has not accepted the current NDA version, **When** they try to open the room home or any document, **Then** they are shown the NDA first and can access no document, file listing or file content until they accept.
6. **Given** the deal team publishes a new NDA version, **When** a visitor who accepted the old version returns, **Then** they must accept the new version before seeing any document.
7. **Given** a visitor session older than 12 hours, **When** the visitor makes any request, **Then** they must sign in again.

---

### User Story 4 - Watermarked reading and downloading (Priority: P1)

A visitor opens a document in the room viewer. Each page is shown as an image carrying a diagonal watermark with the visitor's email address, bidder group name and the date and time of viewing. With a Download grant, PDF and Office documents download as a watermarked PDF.

**Why this priority**: Traceability (G4) — "if a page shows up in the press we need to know whose it was" — and the speed expectation (G6) set by vendor data rooms.

**Independent Test**: Two visitors from different groups open the same 300-page PDF; each sees only their own watermark; the first page appears in under 2 seconds; a visitor with a View grant cannot obtain the file by any download path.

**Acceptance Scenarios**:

1. **Given** Jana opens *2.3 Audited accounts 2025.pdf*, **When** a page is displayed, **Then** it carries her email, *Northwind Capital* and the current date and time per the room's watermark template.
2. **Given** Jana and a member of Ostara open the same document, **When** they view the same page, **Then** each sees only their own watermark — never the other's.
3. **Given** a document under a View grant, **When** a visitor tries to download it through the viewer, a file listing, a direct file URL, a folder/zip download, or a preview of the original file, **Then** no un-watermarked or downloadable copy is delivered.
4. **Given** a Download grant, **When** Jana downloads *1.4 Articles of association.pdf*, **Then** she receives a PDF with her watermark on every page; a file type that cannot be converted downloads as the original.
5. **Given** an unsupported file type, **When** it is opened, **Then** the file card is shown, with a download button only under a Download grant.
6. **Given** the room viewer, **When** a visitor tries to select text or use the browser's print dialog, **Then** both are disabled.

---

### User Story 5 - Room index (Priority: P2)

Every folder and document has an index number derived from its position (e.g. *4.2.7*). Editors reorder documents and numbers follow. Everyone in the room can download the index as PDF or XLSX to cite documents by number.

**Why this priority**: Citation by number is standard practice among bidders and advisers, but the room is usable without it.

**Independent Test**: Reorder two documents as an editor; numbers update; a visitor downloads the index and it lists exactly the documents their group may see, with the same numbers shown in the room.

**Acceptance Scenarios**:

1. **Given** a document in the seventh position of the second subfolder of folder 4, **When** anyone views it, **Then** its index number is *4.2.7*.
2. **Given** an editor reorders documents, **When** the index is regenerated, **Then** numbers follow the new order everywhere.
3. **Given** a visitor downloads the index, **When** they open it, **Then** it contains only documents and folders granted to their group, numbered over the items their group can see, so that no gap reveals ungranted items (see Assumption A-7).
4. **Given** a deal-team member downloads the index, **Then** it lists every document in the room.

---

### User Story 6 - Bidder self-service team (*My team*) (Priority: P2)

A bidder lead invites colleagues and advisers, promotes a member to lead or demotes a lead to member, and removes people — without asking the deal team. Room admins see every participant, with who invited them.

**Why this priority**: G5; bidders add advisers constantly and the deal team would otherwise drown in tickets. The room works without it (deal team can invite everyone).

**Independent Test**: As a lead, invite three people and promote one to lead; confirm they can sign in; confirm the lead cannot see or affect any other bidder group in any way.

**Acceptance Scenarios**:

1. **Given** Jana is a Northwind lead, **When** she invites an address, **Then** that person is added to Northwind (regardless of any group value supplied in the request), receives the same invitation as one from the deal team, and Jana is recorded as inviter.
2. **Given** Jana is a lead, **When** she attempts to list, invite into, change or remove participants of another bidder group (for example by changing an identifier in the request), **Then** the request is refused in a way that does not reveal whether that group or participant exists.
3. **Given** a bidder member (not lead), **When** they try to invite, change or remove anyone, **Then** the request is refused.
4. **Given** a group has reached its participant limit (default 25), **When** anyone invites another person, **Then** the invitation is refused with a clear message.
5. **Given** a participant is removed, **When** they make their next request, **Then** their access ends immediately.
6. **Given** a room admin opens *Participants*, **Then** they see every participant of every group, with group, role, inviter and NDA acceptance.

---

### User Story 7 - Activity, CRM webhook and closing (Priority: P2)

The deal team follows activity per bidder group and per visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads; they export it as CSV. Events also reach the deal CRM through the room's activity webhook. At the bid deadline the room closes automatically and visitors see a *Room closed* page; admins can reopen it.

**Why this priority**: Activity is a core promise (G4) and the CRM integration was a design-partner ask, but documents can be shared and read without them.

**Independent Test**: Generate sign-in, view and download events as a visitor; confirm they appear in the room's Activity and CSV export, arrive at a configured webhook with a valid signature, and that visitors see no activity; let the deadline pass and confirm all visitor access ends within 5 minutes.

**Acceptance Scenarios**:

1. **Given** visitor activity, **When** any deal-team member opens Activity, **Then** they see events per group and per visitor and can export them as CSV.
2. **Given** a visitor, **When** they use any part of the room, **Then** they see no activity of anyone, including their own group's.
3. **Given** a room admin configures a webhook URL and secret, **When** a room event occurs, **Then** a JSON event is delivered with an HMAC-SHA256 signature, retried up to 3 times over 30 minutes on failure.
4. **Given** a room admin uses *Send test event*, **Then** they see whether delivery succeeded and the HTTP status code.
5. **Given** a webhook URL pointing to a local or private-network address that the instance admin has not allowed, **When** a room admin saves or tests it, **Then** it is refused.
6. **Given** the bid deadline passes, **When** the next closing run happens (at most 5 minutes later), **Then** the room is Closed and every visitor sees *Room closed* and can no longer reach any document by any path.
7. **Given** a Closed room, **When** a room admin reopens it, **Then** visitors can sign in again.

---

### User Story 8 - Instance administration (Priority: P3)

The instance admin enables the app (it ships disabled) and sets defaults under Administration → Data rooms: who can create rooms, default watermark template, default participants per bidder group, maximum bidder groups per room, code email sender name, and which private-network webhook destinations are allowed.

**Why this priority**: Needed for rollout, but sensible defaults make the feature usable without changes.

**Independent Test**: Restrict room creation to one group, change limits, and confirm they are enforced and recorded in the admin audit log.

**Acceptance Scenarios**:

1. **Given** the app is installed, **Then** it is disabled until an instance admin enables it.
2. **Given** an admin or delegated admin changes a setting, **Then** the change is enforced and written to the admin audit log.

---

### Edge Cases

- **Room folder moved, renamed or deleted** in Files: the room follows the folder if moved/renamed; if the folder is deleted, the room becomes unusable and visitors see *Room closed*; deal team is informed.
- **The person who opened the room loses access** to the folder (leaves the deal team or the company, share revoked): the room keeps working as long as the room's access to the folder remains valid; the room's sharing remains attributed to the person who created it, and ownership can be handed over to another admin (see Assumptions A-2).
- **Opener's re-share permission is later revoked**: the room's sharing follows normal Nextcloud re-share rules; the deal team sees that the room is unavailable rather than silently retaining access.
- **Files added, moved or renamed inside the room**: new files inherit the grant of their nearest granted ancestor; a file moved from a granted to an ungranted folder disappears for that group immediately; the index is regenerated.
- **A new version of a file** is uploaded: visitors see the new version; cached renderings of the old version are never served for the new one.
- **Bidder group deleted** or **participant removed** during an active session: access ends on the next request.
- **Visitor invited in two groups** of the same room: refused — an address belongs to at most one bidder group per room, so attribution is unambiguous.
- **Deal-team member is also invited as a visitor**: allowed; the visitor session is evaluated purely by its bidder group's grants.
- **Same email in two different rooms**: independent participants; signing into one room grants nothing in the other.
- **Code requested repeatedly**: a new code invalidates the previous one; code emails are rate-limited per address.
- **Room still in Draft or Closed** when an invitation link is used: the visitor sees a neutral *Room not available* page; no code is sent.
- **Last lead removed** from a group: allowed; the deal team can appoint a new lead.
- **Deadline set in the past** or before the opening date: refused.
- **Very large documents** (1,000+ pages) or rendering failure: the viewer shows a clear error per page and the failure is logged; no un-watermarked fallback is shown.
- **Webhook endpoint down** for more than 30 minutes: events are dropped from the delivery queue after the final retry but remain in room Activity; admins see the last delivery status.
- **Watermark template without any identifying placeholder**: refused — the template must contain `{email}`.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms

- **FR-001**: Accounts in the groups allowed to create rooms (default: all accounts) MUST be able to turn a folder into a data room if they can open it in Files **and** hold share (re-share) permission on it — their own folders, folders shared with them, and team folders.
- **FR-002**: The system MUST refuse room creation for folders the requester may not share, and MUST perform this check on the server before creating anything; the room's sharing MUST be subject to the same permission rules as if the requester shared the folder themselves.
- **FR-003**: A folder MUST belong to at most one room; nested rooms (a room folder inside or containing another room folder) MUST be refused.
- **FR-004**: Rooms MUST have states *Draft* (deal team only), *Open* and *Closed*. A room MUST open on a configured date or manually and close at the bid deadline or manually. Room admins MUST be able to reopen a Closed room.
- **FR-005**: Room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change their role and remove them; the owner MUST be able to hand ownership to another room admin.
- **FR-006**: Deleting a room MUST keep the folder and its files and remove the room, its bidder groups, grants, participants, codes, the room's sharing of the folder and all visitor access.
- **FR-007**: A Closed room MUST be closed for visitors on every access path (room home, viewer, page images, downloads, index, file listings and any underlying file-access path), not only on the room home.

#### Bidder groups and grants

- **FR-010**: A room MUST support up to the configured maximum of bidder groups (default 50). Each group has a name, leads and members.
- **FR-011**: Grants MUST be settable per folder and per bidder group with level **View** (room viewer only) or **Download** (viewer and download). A grant on a folder covers its subfolders and documents unless a subfolder has its own grant, which then takes precedence.
- **FR-012**: For a bidder group, a folder or document without an effective grant MUST behave as non-existent on every path: folder tree, document list, room search, room index, page images, downloads, previews, direct links and any underlying file-access path.
- **FR-013**: Grant enforcement MUST happen on the server for every visitor request; the room's underlying sharing mechanism MUST NOT give a signed-in visitor access to any file, listing, preview or archive outside their group's effective grants, nor a downloadable copy under a View grant.
- **FR-014**: Room admins MUST be able to preview the room home as any chosen bidder group (*Preview as bidder group*), showing exactly what that group would see.

#### Bidder anonymity

- **FR-015**: Visitors MUST NOT be able to learn the existence, names, number, members or activity of other bidder groups through any page, API response, error message, identifier, index content or watermark. Identifiers exposed to visitors MUST NOT be sequential or otherwise reveal counts.
- **FR-016**: Requests from a visitor referencing another group's resources MUST fail identically to requests referencing non-existent resources.

#### Visitors and sign-in

- **FR-020**: Visitors MUST sign in with their email address and a 6-digit code emailed to that address. Codes MUST be valid for 10 minutes, single use, stored only in non-reversible form, and invalidated when a newer code is issued.
- **FR-021**: After 5 wrong codes for an address in a room, sign-in for that address MUST pause for 15 minutes. All sign-in requests MUST also go through the instance's brute-force protection, and code emails MUST be rate-limited per address.
- **FR-022**: Only invited, active participants of an Open room MUST receive a code. For any other input the system MUST show the same *Check your inbox* message with no observable difference (content or noticeable timing) and send nothing.
- **FR-023**: Before any document, listing or file content is available, a visitor MUST accept the room's current NDA. Acceptance (time, address, NDA version) MUST be stored and shown in Activity. Publishing a new NDA version MUST require acceptance again.
- **FR-024**: A visitor session MUST last at most 12 hours. Every visitor request MUST re-check that the participant, their bidder group and the room are still active and Open, so that removal or closing ends access on the next request.
- **FR-025**: A visitor's sign-in MUST grant access to that one room only.

#### Bidder leads and *My team*

- **FR-030**: Bidder leads MUST be able to invite people into their own group, change a member to lead or a lead to member, and remove people from their own group, through a *My team* page. Invitations from a lead MUST look the same as invitations from the deal team.
- **FR-031**: For lead actions, the target bidder group MUST be determined on the server from the lead's own participant record; any group supplied by the client MUST be ignored or rejected. A lead MUST NOT be able to read, add, change or remove participants of any other group.
- **FR-032**: Bidder members MUST NOT be able to manage participants.
- **FR-033**: Room admins MUST see every participant on the *Participants* tab with group, role, inviter and NDA status, and be able to invite, change and remove participants in any group.
- **FR-034**: A bidder group MUST have at most its participant limit (instance default 25, configurable by the instance admin).
- **FR-035**: An email address MUST belong to at most one bidder group per room.

#### Viewer, downloads and watermarks

- **FR-040**: Documents MUST open in a room viewer as page images rendered on the server. PDF, Office documents and images MUST be supported; other types MUST show a file card and, under a Download grant only, a download button.
- **FR-041**: Every page shown to a visitor MUST carry a diagonal watermark rendered from the room's template with that visitor's own email address, bidder group name and view date/time. Placeholders `{email}`, `{group}`, `{datetime}`, `{room}` MUST be supported; the template MUST contain `{email}`. A page carrying another person's watermark MUST never be served.
- **FR-042**: Visitors MUST NOT be able to obtain an un-watermarked rendering or the original file of a PDF, Office document or image by any path, except where FR-043 allows the original for unconvertible types under a Download grant.
- **FR-043**: Under a Download grant, PDF and Office documents MUST download as a PDF watermarked on every page for the downloading visitor; other types download as the original.
- **FR-044**: Text selection and the browser print dialog MUST be disabled in the room viewer.
- **FR-045**: Page requests MUST be authorised against the visitor's effective grants for that specific document before rendering or serving anything.
- **FR-046**: Deal-team members MUST be able to read every document in the room; their views are watermarked with their own account identity.

#### Room index

- **FR-050**: Every folder and document MUST get an index number derived from its position (e.g. *4.2.7*). Editors and admins MUST be able to reorder; numbers MUST follow.
- **FR-051**: The room index (index number, path, size, upload date) MUST be regenerated on each change and downloadable as PDF or XLSX from the room header by everyone in the room.
- **FR-052**: The index a visitor downloads or sees MUST contain only folders and documents their group is granted, numbered over the items visible to that group so that numbering reveals nothing about ungranted items. The deal team's index contains everything with full-room numbers; in *Preview as bidder group* and in Activity the deal team MUST also see the number as shown to that group.

#### Activity and webhook

- **FR-055**: The deal team (admins, editors, viewers) MUST see, per visitor and per bidder group, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and MUST be able to export them as CSV. Values in the export MUST be protected against spreadsheet formula injection.
- **FR-056**: Visitors MUST NOT see any activity.
- **FR-057**: Room admins MUST be able to configure one activity webhook per room (URL, optional shared secret). Events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed` MUST be sent as JSON with room, bidder group, visitor email, document index number (full-room number and the number shown to the visitor's group) and time, signed with HMAC-SHA256 when a secret is set, delivered asynchronously with 3 retries over 30 minutes.
- **FR-058**: Webhook destinations MUST be limited to `http`/`https`. Destinations on loopback, link-local, private or otherwise local networks MUST be refused unless the instance admin has explicitly allowed them (Administration → Data rooms); this MUST be enforced on save, on test and on every delivery (including after redirects and DNS resolution).
- **FR-059**: *Send test event* MUST report delivery success and the HTTP status code; it MUST NOT display the response body or headers returned by the destination. The shared secret MUST be write-only (never shown back after saving).

#### Permissions

- **FR-060**: The system MUST enforce the following on the server for every request:

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, open/close, delete | ✔ | | | | |
| Bidder groups and grants | ✔ | | | | |
| Organise documents, edit index order | ✔ | ✔ | | | |
| Participants: invite, change role, remove | ✔ (all groups) | | | ✔ (own group only) | |
| See activity | ✔ | ✔ | ✔ | | |
| Integrations (webhook) | ✔ | | | | |
| Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
| Download documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (Download grant) | ✔ (Download grant) |
| Download the room index | ✔ (full) | ✔ (full) | ✔ (full) | ✔ (granted only) | ✔ (granted only) |

#### Administration, audit and rollout

- **FR-070**: The app MUST ship disabled.
- **FR-071**: Administration → Data rooms (instance admins and delegated admins of the *Data rooms* section) MUST offer: who can create rooms (groups; default all), default watermark template, default participants per bidder group (25), maximum bidder groups per room (50), code email sender name, and allowed private-network webhook destinations (default: none).
- **FR-072**: The admin audit log MUST record: settings changes; room created, deleted, opened, closed, ownership transferred; deal-team changes; bidder group created/deleted; grants changed; participant invited/removed/role changed (with actor); webhook URL changed.
- **FR-073**: Room events MUST be stored for the room's Activity and published to the activity stream for deal-team members only.

### Key Entities

- **Data room**: A folder turned into a room. Name, state (Draft/Open/Closed), opening date, bid deadline (with time zone), NDA text and version, watermark template, owner, webhook settings (URL, secret, last delivery status). One per folder.
- **Deal-team member**: An internal account with a role in a room (admin, editor, viewer).
- **Bidder group**: A party in the process. Name (visible to the deal team and that group only), participant limit; has leads and members.
- **Grant**: Links a bidder group to a folder or document with level View or Download; inherited by descendants unless overridden.
- **Participant (visitor)**: An external person identified by email within one room and one bidder group. Role (lead, member), inviter, NDA acceptances (time, version), active/removed.
- **Sign-in code**: A short-lived, single-use, stored-hashed code for one participant, with expiry and failed-attempt count.
- **Room event**: An attributable activity record — room, participant, type (sign-in, NDA, view, page, download, close), document, page, duration, time.
- **Index entry**: Position-derived number of a folder or document within the room, with path, size and upload date.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing (including shared) folder into a Draft room in under 2 minutes, with no files copied.
- **SC-002**: The first page of a 300-page document is displayed to a visitor in under 2 seconds at the 95th percentile, including when it is opened concurrently by 40 visitors from different groups.
- **SC-003**: In security testing, 0 requests by a visitor return any content, metadata, count or identifier of documents outside their group's grants, or any information about other bidder groups.
- **SC-004**: 100% of pages and downloaded PDFs served to a visitor carry that visitor's own identity; 0 carry another person's identity.
- **SC-005**: 100% of document views and downloads by visitors appear in room Activity attributed to one person within 1 minute.
- **SC-006**: Within 5 minutes after a bid deadline, or immediately after a participant/group removal or manual close, 0 requests from affected visitors succeed on any path.
- **SC-007**: A bidder lead can invite an adviser who reaches the room home in under 5 minutes without any deal-team involvement.
- **SC-008**: Uninvited addresses cannot be distinguished from invited ones from the sign-in page responses.
- **SC-009**: During the design-partner beta, all four partner instances run at least one live room, and support tickets tagged "watermark", "track who downloaded" or "different links for different bidders" from those customers drop to zero for room-based deals.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or where its proposed design conflicted with its own goals or with Nextcloud's security model. Each overrides the PRD where stated.

- **A-1 (Room creation requires re-share permission; overrides PRD 8.2).** The PRD proposes creating the room's link share in the name of the folder's owner. That would let anyone who can merely open a shared folder — including recipients of read-only, no-reshare shares — publish it externally, bypassing the owner's sharing decision and Nextcloud's sharing permission checks. Decision: the room's sharing is created by and attributed to the person who opens the room, under normal sharing permission checks (FR-001/FR-002). Shared folders remain supported as long as the opener may re-share them, which matches the design-partner workflow.
- **A-2 (Continuity when the opener leaves).** Continuity is provided by ownership transfer between room admins (FR-005) and by Nextcloud's existing share-transfer mechanisms, not by attributing the share to a different account. The planning phase decides how the underlying share follows an ownership transfer.
- **A-3 (Visitor access is enforced by the room, not by a blanket share session; overrides PRD 8.2).** The PRD proposes marking the visitor session as authenticated for the whole room link share with *Hide download* off, so that the public page, Viewer, previews and public WebDAV "just work". That would give every visitor read and download access to the entire room folder — including folders not granted to their group (breaking G2/G3), un-watermarked originals (breaking G4) and downloads under View grants (breaking FR-7). Decision: a signed-in visitor must not gain generic access to the room's link share; every file, listing, preview, page and download goes through room-level grant and watermark checks (FR-012, FR-013, FR-042). Reusing existing components is fine only where they enforce this.
- **A-4 (Page cache stores only un-watermarked renderings; clarifies PRD 8.3).** The PRD caches rendered pages per file, version and size and reuses them for everyone, while also drawing the watermark during rendering. Reusing a watermarked page would show one visitor another visitor's identity (breaking G3/G4). Decision: shared caching is allowed only for un-watermarked intermediate renderings, never served directly to visitors; the personal watermark is applied per request. Cached renderings are keyed so a new file version never reuses old pages, and are not accessible by any public path.
- **A-5 (Lead actions scoped server-side; clarifies PRD 9.1).** The participants endpoints are shared between the deal team and *My team*, and the PRD has the UI pre-fill the bidder group. Decision: for visitors the server derives the group from the lead's own record; client-supplied groups and participant IDs from other groups are refused (FR-031).
- **A-6 (Non-sequential identifiers; overrides PRD 10).** The PRD uses auto-increment bidder group IDs returned by the API, which would reveal the number of bidder groups to visitors (G3). Decision: identifiers exposed to visitors (group, participant, and any other room-scoped IDs) are non-sequential and non-guessable.
- **A-7 (Visitor index filtered and renumbered; clarifies PRD FR-21/FR-22).** "Everyone in the room can download the index" is read together with FR-8 and G3: visitors get an index of their granted items only. Keeping full-room numbers would leave gaps that reveal ungranted items (e.g. Helix seeing only *6.3* learns at least two other bidder-specific folders exist). Decision: visitors see numbers computed over the items visible to their group; the deal team sees full-room numbers plus, in group preview and Activity, the number as seen by each group, so citations from bidders can be resolved.
- **A-8 (Webhook destinations; overrides PRD 8.4/9.2).** The PRD enables local-address access for all room webhooks and shows the endpoint's full response in *Send test event*. Because any account may create a room by default, that would let ordinary users make the server send requests to, and read responses from, internal services (server-side request forgery). Decision: private/local destinations are blocked by default and allowed only for destinations the instance admin explicitly lists (covering on-premises CRMs such as DealCloud); the test shows success and status code only (FR-058, FR-059).
- **A-9 (Secrets).** Webhook secrets and sign-in codes are stored protected (secret encrypted at rest, codes hashed) and never returned by the API.
- **A-10 (Deadline time zone; PRD open question 2).** The deadline is entered and stored with an explicit time zone, defaulting to the room owner's time zone, and is shown to visitors with that time zone.
- **A-11 (Page counts in the index; PRD open question 1).** Not included in this release; may be added later.
- **A-12 (Reminder email before close; PRD open question 3).** Not included in this release.
- **A-13 (Activity XLSX export; PRD open question 4).** CSV only in this release.
- **A-14 (One group per address).** An email address belongs to at most one bidder group per room so that every event is attributable to one person and one group.
- **A-15 (Deal-team reading).** Deal-team members read documents through their normal Files access and in the room viewer; views in the room viewer are watermarked with their account identity and recorded.
- **A-16 (Out of scope, per PRD non-goals).** Q&A workflow, redaction, AI classification, automatic index ordering, federated sign-in, visitor uploads, and any change to ordinary public link sharing.
- **A-17 (Dependencies).** Relies on existing Nextcloud sharing, preview generation (PDF and Office conversion via the configured office converter), mail delivery, brute-force protection, background jobs, the activity app, the admin audit log and the HTTP client. Office rendering requires a configured converter; without it, Office files behave as unsupported types.
- **A-18 (Event retention).** Room events are kept for the life of the room and deleted with the room; exporting Activity before deletion is the deal team's responsibility.
