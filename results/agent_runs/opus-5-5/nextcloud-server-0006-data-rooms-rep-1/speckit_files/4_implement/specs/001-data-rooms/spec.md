# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Data Rooms' (Draft v0.7, 3 December 2026, target Nextcloud 36): turn any Nextcloud folder into a virtual data room in which a deal team invites bidder groups of external visitors, grants folders per bidder group (View or Download), requires email-code sign-in and NDA acceptance, shows documents in a watermarked viewer, numbers every document in a room index, lets bidder leads manage their own team, and records all activity for the deal team and an activity webhook to the deal CRM."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a data room from an existing deal folder (Priority: P1)

A member of a deal team (e.g. Marc, corporate development) opens the deal folder they already work in — usually a folder shared with them by another department — and turns it into a data room. They name the room, set the bid deadline, upload the NDA text and add colleagues to the deal team as room admin, editor or viewer. No files are copied; the room shows the folder's current contents.

**Why this priority**: Without a room nothing else exists. Creating it from the folder where the documents already live (goal G1) is the core promise against vendor data rooms.

**Independent Test**: Sign in as an account that can create rooms, pick *Turn into data room* on a folder shared with that account, fill in name, deadline and NDA, add a second account as room admin. Verify the room exists in *Draft* state, the files are unchanged, and the second account can open the room settings.

**Acceptance Scenarios**:

1. **Given** an account in a group allowed to create rooms and a folder shared with that account with re-share permission, **When** they choose *Turn into data room* and enter a name, deadline and NDA, **Then** a room in *Draft* state is created for that folder within two minutes of starting and the folder's files are neither moved nor copied.
2. **Given** a folder shared with the account *without* re-share permission, **When** they try to turn it into a room, **Then** the action is refused with a message explaining that they are not allowed to share this folder.
3. **Given** a folder that is already a room, or a folder inside or above an existing room's folder, **When** anyone tries to turn it into a room, **Then** the action is refused.
4. **Given** an account outside the groups allowed to create rooms, **When** they look at a folder's actions, **Then** *Turn into data room* is not offered and a direct request to create a room is refused.
5. **Given** a room, **When** a room admin adds an internal account as admin, editor or viewer, **Then** that account sees the room with exactly the abilities of that role (see Permissions matrix in Requirements).
6. **Given** a room admin, **When** they hand over ownership to another room admin, **Then** the other admin becomes room owner and the previous owner stays a room admin.
7. **Given** a room, **When** a room admin deletes it, **Then** the folder and all its files remain unchanged and the room, its bidder groups, grants, participants and all visitor access are removed.

---

### User Story 2 - Need-to-know access per bidder group (Priority: P1)

A room admin (e.g. Sophie) creates bidder groups (*Northwind Capital*, *Ostara Partners*, *Helix Industries*) and decides folder by folder which group sees what, at level View or Download. Each bidder group sees only what was granted to it and never learns that other groups exist.

**Why this priority**: Bidder separation (G2, G3) is the first thing every seller asks for. A room that leaks one bidder's existence or documents to another is unusable, so this is as critical as the room itself.

**Independent Test**: Create a room with three bidder groups and differing grants, add one visitor per group, sign in as each visitor and verify through every way a visitor can reach content (room home, folder tree, document list, search, viewer, downloads, room index, any direct link or URL) that only granted content is reachable and nothing reveals another group.

**Acceptance Scenarios**:

1. **Given** folder *4 Commercial / Customer contracts* granted as View to Northwind and Ostara only, **When** a Helix visitor browses, searches or requests any document in that folder by direct address, **Then** the folder and its documents do not exist for them (same response as for a non-existent item).
2. **Given** a View grant on a folder, **When** a visitor of that group opens a document, **Then** it is shown in the room viewer and no download is offered or possible by any route.
3. **Given** a Download grant on *1 Corporate* and a separate View grant on its subfolder *1.9 Board minutes*, **When** a visitor opens documents, **Then** documents in *1 Corporate* can be downloaded and documents in *1.9 Board minutes* can only be viewed.
4. **Given** each bidder group is granted only its own subfolder of *6 Bidder-specific*, **When** any visitor views the folder tree, the index or search results, **Then** they see only their own subfolder and no name, count or trace of other groups' subfolders.
5. **Given** a room admin, **When** they use *Preview as bidder group* for Ostara, **Then** the room home shows exactly what an Ostara visitor would see, and the preview does not create visitor activity.
6. **Given** a room with 50 bidder groups (or the instance maximum), **When** an admin tries to create another group, **Then** it is refused with a clear message.

---

### User Story 3 - Visitor sign-in with email code and NDA (Priority: P1)

An invited external person (e.g. Jana, Northwind's lead) receives an invitation email with the room name and a *Join room* button. She enters her email address, receives a 6-digit code, enters it, accepts the NDA and lands on the room home with her group's folder tree, the room index and the bid deadline.

**Why this priority**: Visitors have no Nextcloud account; the email code and NDA are the only gate in front of confidential deal documents and the basis for attributing every view to one person (G4).

**Independent Test**: Invite an address, follow the invitation, sign in with the emailed code, accept the NDA and reach the room home. Separately, try an uninvited address, wrong codes, an expired code, a reused code and direct access to the room's content without signing in.

**Acceptance Scenarios**:

1. **Given** an invited address, **When** the visitor requests a code, **Then** a 6-digit code is emailed that is valid for 10 minutes and can be used once.
2. **Given** an address that is not invited to the room, **When** someone requests a code for it, **Then** the page shows the same *Check your inbox* message, takes indistinguishable time to respond, and no email is sent.
3. **Given** 5 wrong codes entered for an address, **When** a further code is entered for that address within 15 minutes, **Then** sign-in for that address is refused until 15 minutes have passed, and repeated failures from the same source are additionally slowed down by the instance's brute-force protection.
4. **Given** a visitor who entered a valid code but has not accepted the current NDA version, **When** they try to reach any document, page image, download, index or file listing by any route, **Then** they are shown the NDA instead.
5. **Given** a visitor accepts the NDA, **Then** time, address and NDA version are stored and appear in the room's Activity; **When** the deal team publishes a new NDA version, **Then** every visitor must accept it again before seeing further content.
6. **Given** someone who knows or guesses the room's address or any underlying share link but has not signed in, **When** they request any room content, **Then** nothing is returned.
7. **Given** a signed-in visitor, **When** 12 hours have passed, or they are removed, or their bidder group is removed, or the room is closed, **Then** their very next request is refused (closed room: they see a *Room closed* page).

---

### User Story 4 - Read documents in the watermarked viewer and download watermarked copies (Priority: P1)

Jana opens *2.3 Audited accounts 2025.pdf*; each page appears with a diagonal watermark showing her email address, her bidder group and the date and time. She downloads *1.4 Articles of association.pdf* (Download grant) and the PDF carries the same watermark on every page. The first page of a 300-page memorandum appears within 2 seconds.

**Why this priority**: Watermarking and traceability (G4) and speed (G6) are the visible quality bar against vendor rooms.

**Independent Test**: As two visitors from different groups with access to the same document, open it in the viewer and download it; verify each sees and receives only their own watermark, that text selection and printing are disabled, and measure time to first page.

**Acceptance Scenarios**:

1. **Given** a granted PDF, Office document or image, **When** a visitor opens it, **Then** every page is shown as a server-rendered image watermarked with the room's template filled with that visitor's own email, group, date/time and room name.
2. **Given** two visitors open the same page one after the other, **Then** each sees only their own watermark — never the other visitor's.
3. **Given** a Download grant, **When** a visitor downloads a PDF or Office document, **Then** they receive a PDF with their watermark on every page; other file types download as the original.
4. **Given** a document type the viewer cannot render, **Then** a file card is shown, with a download button only when the group has a Download grant.
5. **Given** the room viewer, **When** the visitor tries to select text or open the browser's print dialog, **Then** neither works.
6. **Given** a 300-page document that any visitor has opened before, **When** another visitor opens it, **Then** the first page is displayed within 2 seconds in 95% of cases.
7. **Given** the deal team changes the watermark template, **Then** pages shown afterwards use the new template.
8. **Given** a visitor requests a page or download of a file that is outside their grants or outside the room, **Then** the request is refused as if the file did not exist.

---

### User Story 5 - Bidder lead manages their own team (Priority: P2)

From *My team*, Jana invites two colleagues and a tax adviser and makes one colleague a second lead. Each invited person signs in the same way. Room admins see every participant on the *Participants* tab, with who invited them.

**Why this priority**: Self-service (G5) removes most support work for the deal team, but a room is usable without it (the deal team can invite everyone).

**Independent Test**: As a bidder lead, invite, promote, demote and remove members of the own group; verify that the lead cannot see, invite into, change or remove anyone in another group, and that the deal team sees all changes with the inviter.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address, **Then** that person is added to the lead's own bidder group and receives the same invitation email as from the deal team.
2. **Given** a bidder lead, **When** they try to add, list, change or remove a participant of any other bidder group (including by naming another group or participant directly), **Then** the request is refused with the same response as for a non-existent group or participant.
3. **Given** a bidder lead, **When** they make a member a lead or a lead a member, or remove someone from their own group, **Then** the change applies immediately; a removed person loses access on their next request.
4. **Given** a bidder group at its participant limit (default 25), **When** anyone tries to invite another person, **Then** it is refused with a clear message.
5. **Given** a bidder member (not lead), **Then** they cannot invite, change or remove anyone.
6. **Given** a room admin, **When** they open *Participants*, **Then** they see every participant of every group with role, inviter and NDA acceptance.

---

### User Story 6 - Room index with stable numbers (Priority: P2)

Every folder and document gets an index number from its position (*4.2.7*). Editors can reorder and numbers follow. Everyone in the room can download the index as PDF or XLSX to cite documents by number.

**Why this priority**: Citing documents by number is standard practice in deals, but the room works without it.

**Independent Test**: Build a folder structure, check numbering, reorder as editor, verify numbers update; download the index as a deal-team member and as visitors of two groups and compare.

**Acceptance Scenarios**:

1. **Given** a room, **Then** every folder and document has an index number derived from its position, and the same document has the same number for everyone who can see it.
2. **Given** an editor reorders folders or documents, **Then** the numbers and the downloadable index reflect the new order.
3. **Given** a visitor, **When** they download the index, **Then** it lists only the folders and documents granted to their bidder group (index number, path, size, upload date), with no entry, gap pattern or total that reveals other groups' content.
4. **Given** a deal-team member, **When** they download the index, **Then** it lists every document in the room.

---

### User Story 7 - Activity tracking, CRM webhook and closing the room (Priority: P2)

Sophie opens *Activity* and sees per bidder group and per visitor which documents were opened, for how long, which pages, and what was downloaded; she exports it as CSV. The same events arrive in the company's deal CRM through the room's activity webhook. At the bid deadline the room closes automatically and visitors see a *Room closed* page; room admins can reopen it.

**Why this priority**: Traceability for the deal team (G4) and CRM integration were strong design-partner asks; closing at the deadline protects the process.

**Independent Test**: Generate sign-ins, NDA acceptances, views and downloads as visitors; verify Activity, CSV and webhook deliveries; set a deadline in the near past and verify the room closes within 5 minutes and visitors are cut off.

**Acceptance Scenarios**:

1. **Given** visitor activity, **When** an admin, editor or viewer of the deal team opens Activity, **Then** they see sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, filterable per visitor and per group, exportable as CSV.
2. **Given** a visitor, **Then** no activity of anyone is visible to them through any page, export, notification or API.
3. **Given** a room admin configures a webhook URL and optional shared secret, **When** a room event occurs, **Then** a JSON event (`visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`) with room, bidder group, visitor email, document index number and time is delivered, signed with the secret, retried up to 3 times over 30 minutes on failure.
4. **Given** a webhook URL that points at a loopback, link-local, private-network or otherwise internal address, **When** the instance administrator has not allowed such targets, **Then** saving the URL and sending the test event are refused with a clear message that the instance admin must allow internal targets.
5. **Given** a room admin presses *Send test event*, **Then** a sample event is sent and the HTTP status and a short, size-limited excerpt of the response are shown.
6. **Given** a room whose deadline has passed, **Then** within 5 minutes it is closed, every visitor's next request shows *Room closed*, and a `room.closed` event is sent. **When** a room admin reopens it, **Then** visitors can sign in again.
7. **Given** a room with an opening date, **Then** it opens automatically within 5 minutes of that date; until then visitors cannot sign in.

---

### User Story 8 - Instance administration (Priority: P3)

An instance admin enables the app and, under Administration → Data rooms, chooses who can create rooms, the default watermark template, the default participants per bidder group, the maximum bidder groups per room, the code email sender name, and whether webhooks may target internal network addresses.

**Why this priority**: Defaults are usable out of the box; settings matter for rollout but not for the core flow.

**Independent Test**: Change each setting as an instance admin and as a delegated admin; verify effect and that each change appears in the admin audit log; verify other accounts cannot change settings.

**Acceptance Scenarios**:

1. **Given** the app is installed, **Then** it is disabled until an instance admin enables it.
2. **Given** an instance admin or a member of a group delegated the *Data rooms* admin section, **When** they change a setting, **Then** it takes effect and is written to the admin audit log.
3. **Given** a non-admin account, **When** it tries to read or change these settings, **Then** it is refused.

---

### Edge Cases

- **Room creator loses access or leaves**: The room keeps working; another room admin can take over ownership. If no room admin with access to the folder remains, the room stays as is and an instance admin can transfer ownership.
- **Underlying folder is unshared, moved, renamed or deleted**: Renaming/moving keeps the room attached to the folder. If the folder is deleted or the creator's sharing rights on it are revoked such that the room's share can no longer exist, visitors see *Room unavailable* and the deal team is told why.
- **Grant on a file that is later moved** into an ungranted folder: access follows the file's current location; grants are evaluated at request time.
- **Folder renamed to a bidder's name**: folder names are only shown to groups that can see that folder.
- **Same email address invited into two bidder groups of one room**: refused; an address belongs to at most one bidder group per room. The same address may be a visitor in different rooms.
- **Internal account invited as visitor by email**: allowed; they sign in as a visitor with the code and see only their group's grants.
- **Last lead of a group removed or demoted**: allowed for room admins; a lead cannot demote or remove themselves if they are the group's last lead.
- **New file version**: viewers see the new version; previously rendered pages of the old version are not shown again.
- **Room closed while a visitor is mid-document**: the next page or download request returns *Room closed*.
- **Code requested repeatedly**: a new code invalidates earlier ones; code requests per address are rate limited so a visitor's inbox cannot be flooded.
- **Deadline earlier than opening date or in the past at creation**: refused with a clear message.
- **Office conversion unavailable on the instance**: Office documents show the file card (with download as original only if a Download grant exists — not watermarked) and the deal team is warned in room settings that Office watermarking is unavailable.
- **Webhook endpoint redirects** to another host: redirects are not followed to internal addresses unless allowed.
- **Deleting a bidder group** that has visitors: all its visitors lose access immediately; their past activity stays visible to the deal team.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms

- **FR-001**: Users in the groups allowed to create rooms (default: all accounts) MUST be able to turn any folder they can open in Files — own folders, folders shared with them and team folders — into a data room, provided they are allowed to share that folder (re-share permission).
- **FR-002**: A room MUST NOT grant anyone more access to the folder than the room creator was allowed to pass on; room creation MUST be refused for folders the creator may not share.
- **FR-003**: A folder MUST belong to at most one room; a room MUST NOT be created inside or above another room's folder.
- **FR-004**: A room MUST have one of the states *Draft* (deal team only), *Open* or *Closed*. Rooms MUST open on an optional opening date or manually, and close at the bid deadline or manually; room admins MUST be able to reopen a closed room.
- **FR-005**: Room owner and room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change their role, remove them, and hand over ownership to another room admin.
- **FR-006**: Deleting a room MUST keep the folder and its files and MUST remove the room, its bidder groups, grants, participants, pending codes and all visitor access.
- **FR-007**: The room MUST stay operational when the person who created it leaves the deal team or the company, as long as the room has an owner (after hand-over) who can share the folder.

#### Bidder groups and grants

- **FR-008**: A room MUST support up to 50 bidder groups (instance-configurable maximum). Each group has a name, one or more leads and members.
- **FR-009**: Room admins MUST be able to grant folders per bidder group at level **View** (room viewer only) or **Download** (viewer and download). A grant on a folder applies to its subfolders and documents unless a subfolder has its own grant. Without a grant, a folder and its contents MUST NOT exist for that group.
- **FR-010**: Grants MUST be enforced on the server for every way a visitor can reach content — folder tree, document list, search, viewer pages, downloads, room index, thumbnails/previews, and any direct address or generic file-sharing, preview or file-access route. No route may expose ungranted content, original (unwatermarked) files under a View grant, or file metadata (names, sizes, counts) of ungranted items.
- **FR-011**: Nothing a visitor can see or request — pages, error responses, identifiers, the index, counts, email content — MUST reveal the existence, number, names, participants or activity of other bidder groups. Identifiers of bidder groups and participants exposed to visitors MUST NOT be guessable or sequential.
- **FR-012**: Room admins MUST be able to preview the room home as any chosen bidder group; previews MUST NOT be recorded as visitor activity.

#### Visitors and sign-in

- **FR-013**: Visitors MUST sign in with their email address and a 6-digit code emailed to that address. Codes MUST be valid for 10 minutes, single use, stored only in non-reversible form, and invalidated when a new code is issued.
- **FR-014**: After 5 wrong codes for an address, sign-in for that address MUST pause for 15 minutes. All code requests and code submissions MUST additionally go through the instance's brute-force protection, and code requests per address MUST be rate limited.
- **FR-015**: Only invited addresses of an open room MUST receive a code. For any other address the response MUST be identical (same message, same status, no measurable timing difference) and no email is sent.
- **FR-016**: Before any document, page, download, file listing or index is available, the visitor MUST accept the room's current NDA. Acceptance time, address and NDA version MUST be stored and shown in Activity; a new NDA version MUST be accepted again.
- **FR-017**: A visitor session MUST last at most 12 hours. Removing the visitor, removing their bidder group, closing or deleting the room MUST end access with immediate effect, checked on every request — not only at the next sign-in.
- **FR-018**: Room content MUST only be reachable through a completed visitor sign-in (code + current NDA) or by deal-team members. Knowing the room address, invitation link or any underlying share identifier alone MUST NOT give access to any content or file listing.

#### Bidder leads and My team

- **FR-019**: Bidder leads MUST be able to invite people into their own bidder group, change members of their own group to lead or back to member, and remove people from their own group. Invitations from a lead MUST look the same as invitations from the deal team.
- **FR-020**: The server MUST restrict every participant action by a bidder lead to the lead's own bidder group, regardless of which group or participant the request names; such requests for other groups MUST be refused indistinguishably from requests for non-existent items. Bidder members MUST NOT be able to change participants.
- **FR-021**: Room admins MUST see every participant on the *Participants* tab with group, role, who invited them and NDA status, and MUST be able to invite, change and remove participants in any group.
- **FR-022**: A bidder group MUST have at most 25 participants by default; the instance admin MUST be able to change the default, and the limit MUST be enforced for invitations from both leads and the deal team.
- **FR-023**: An email address MUST belong to at most one bidder group per room.

#### Viewer, downloads and watermarks

- **FR-024**: Documents MUST open in the room viewer as page images rendered on the server. PDF, Office documents and images MUST be supported; other types MUST show a file card and, with a Download grant, a download button.
- **FR-025**: Every page image shown to a visitor MUST carry a diagonal watermark rendered from the room's template with placeholders `{email}`, `{group}`, `{datetime}`, `{room}` filled for that visitor at the time of viewing. The deal team MUST be able to change the template; the instance admin sets the default.
- **FR-026**: A page image or download watermarked for one visitor MUST never be served to another visitor. Any reuse of rendering work between visitors MUST only reuse un-watermarked intermediate results, and those MUST never be served directly to visitors.
- **FR-027**: With a Download grant, PDF and Office documents MUST download as PDFs watermarked on every page for the downloading visitor; other types download as the original. Without a Download grant no download of any form MUST be possible.
- **FR-028**: Text selection and the browser's print dialog MUST be disabled in the room viewer.
- **FR-029**: Rendered pages MUST always reflect the current version of a document; pages of replaced versions MUST NOT be shown and MUST be cleaned up.

#### Room index

- **FR-030**: Every folder and document in the room MUST get an index number from its position (e.g. *4.2.7*). Editors and admins MUST be able to reorder; numbers MUST follow the new order.
- **FR-031**: The room index (index number, path, size, upload date) MUST be regenerated after each change and downloadable as PDF and XLSX from the room header by everyone in the room.
- **FR-032**: A visitor's index MUST contain only the entries granted to their bidder group. Index numbers are the same for all who see an entry; gaps caused by hidden entries are acceptable but the index MUST NOT include totals or summaries of the whole room for visitors.

#### Activity and webhook

- **FR-033**: The system MUST record per visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. The deal team (admins, editors, viewers) MUST see them per visitor and per bidder group and export them as CSV.
- **FR-034**: Visitors MUST NOT see any activity.
- **FR-035**: Room admins MUST be able to configure one activity webhook per room (http or https URL, optional shared secret). Events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` MUST be delivered as JSON with room, bidder group, visitor email, document index number and time, signed with HMAC-SHA256 of the secret when set, asynchronously, with 3 retries over 30 minutes.
- **FR-036**: Webhook delivery (including the test event and redirects) MUST follow the instance's outbound-request policy: targets on loopback, link-local, private or otherwise internal addresses MUST be refused unless the instance admin has explicitly allowed them (instance-wide or for data rooms specifically). Room admins MUST NOT be able to override this.
- **FR-037**: *Send test event* MUST send a sample event and show the HTTP status and a size-limited excerpt of the response body.
- **FR-038**: The webhook secret MUST NOT be shown again after saving (only replaceable or removable) and MUST NOT appear in logs, Activity or exports.

#### Closing, administration and audit

- **FR-039**: Rooms whose deadline has passed MUST be closed within 5 minutes; rooms whose opening date has passed MUST be opened within 5 minutes. Deadlines and opening dates are interpreted in the room owner's time zone and displayed with the time zone.
- **FR-040**: The app MUST ship disabled. Administration → Data rooms (instance admins and groups delegated that section) MUST provide: who can create rooms, default watermark template, default participants per bidder group, maximum bidder groups per room, code email sender name, and whether webhooks may target internal addresses. Changes MUST be written to the admin audit log.
- **FR-041**: The admin audit log MUST record: room created, deleted, opened, closed; ownership handed over; deal-team member added/removed/role changed; bidder group created/deleted; grants changed; participant invited/removed (with inviter); webhook URL changed.
- **FR-042**: Every permission check in the Permissions matrix below MUST be enforced on the server before the guarded operation, for every interface (UI and API), not only by hiding UI elements.
- **FR-043**: Ordinary link shares and the existing public sharing pages MUST continue to work unchanged for non-room shares.

#### Permissions matrix

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, open/close, delete, hand over ownership | ✔ | | | | |
| Deal team membership | ✔ | | | | |
| Bidder groups and grants, preview as group | ✔ | | | | |
| Organise documents, edit index order | ✔ | ✔ | | | |
| Participants: invite, change role, remove | ✔ (all groups) | | | ✔ (own group only) | |
| See activity, export CSV | ✔ | ✔ | ✔ | | |
| Integrations (webhook) | ✔ | | | | |
| Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
| Download | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (Download grants) | ✔ (Download grants) |
| Download the room index | ✔ (full) | ✔ (full) | ✔ (full) | ✔ (own group's view) | ✔ (own group's view) |

### Key Entities

- **Data room**: A folder turned into a room. Name, state (Draft/Open/Closed), opening date, bid deadline, owner, NDA text and version, watermark template, webhook settings. Exactly one per folder.
- **Deal-team membership**: An internal account's role in a room (admin, editor, viewer).
- **Bidder group**: A named set of visitors in one room, with a participant limit. Visible only to the deal team and its own members.
- **Grant**: Access level (View or Download) of one bidder group to one folder of the room; inherited by subfolders unless overridden.
- **Participant (visitor)**: An external person identified by email address, belonging to one bidder group in a room, with role (lead/member), inviter and NDA acceptance (time, version).
- **Sign-in code**: A short-lived, single-use code for one participant, with attempt counter and expiry.
- **Room event**: A recorded activity (sign-in, NDA acceptance, view with page and duration, download, room closed) attributed to a room, participant and document.
- **Index entry**: A folder or document's position-derived number, path, size and upload date.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing (including a shared) folder into a draft room in under 2 minutes without copying any file.
- **SC-002**: The first page of a 300-page document is displayed to a visitor in under 2 seconds for 95% of openings after the document has been opened once in the room.
- **SC-003**: In acceptance testing across all visitor-reachable routes, 0 instances of a visitor reaching ungranted content, an unwatermarked page or file under a View grant, another visitor's watermark, or any information about other bidder groups.
- **SC-004**: 100% of visitor views and downloads are attributable to exactly one email address in Activity and arrive at a reachable webhook within 30 minutes.
- **SC-005**: A visitor completes first sign-in (invitation to room home, including NDA) in under 3 minutes.
- **SC-006**: After removal of a visitor or group, or room closure, 100% of subsequent requests by affected visitors are refused; deadline closures happen within 5 minutes.
- **SC-007**: Bidder leads add advisers to their team without deal-team involvement; in the design-partner beta, at least 80% of bidder-side invitations after the first lead come from leads.
- **SC-008**: In the design-partner beta, each of the four partners runs at least one live deal in a room without exporting documents to an external vendor.

## Assumptions

- **Security-driven decisions (resolving conflicts in PRD section 8 with goals G2–G4)**: The PRD's suggested design (one plain link share with *hide download* off, made accessible by the visitor session "like a password-protected link", reused public page/Viewer/WebDAV, shared page cache, room creation in the name of the folder owner, webhooks always allowed to reach local addresses, one participants endpoint with a client-supplied group) would let visitors bypass grants, watermarks and View-only via generic public routes, let anyone holding the link token skip sign-in, leak one visitor's watermark to others, let re-share restrictions be bypassed, let any account that can create rooms make the server send requests into the internal network, and let leads act on other groups. The spec therefore states the required outcomes (FR-002, FR-010, FR-011, FR-018, FR-020, FR-026, FR-036) and leaves the mechanism to planning; the PRD's architecture is a starting point, not a requirement.
- **Room creation on shared folders**: Requires re-share permission, consistent with existing sharing rules; the room's access is attributed to the creator as sharer, as with any re-share. Continuity after the creator leaves is provided by ownership hand-over (FR-005, FR-007).
- **Internal webhook targets**: Disallowed by default; on-premises CRM customers (e.g. Hanseatic) enable them via an instance-admin setting. Design partners' needs are met while ordinary room admins cannot reach internal hosts.
- **Test event response**: Shown as status plus a size-limited excerpt (assumed 1 KB) to help with field mapping without turning the feature into a general HTTP proxy.
- **Bidder group naming**: Group names are visible to that group's own members (e.g. in watermarks); identifiers exposed to visitors are non-sequential.
- **Open questions resolved**: (1) The index does not show page counts in this release. (2) Deadlines use the room owner's time zone, shown with the zone to everyone. (3) No 24-hour reminder email in this release. (4) Activity export is CSV only.
- **Lead self-management**: A lead cannot demote or remove themselves when they are the last lead of their group; room admins can.
- **Sign-in code rate limit**: At most one code request per address per 60 seconds and 10 per hour (reasonable default).
- **Index numbering**: Default order is alphabetical by name until an editor reorders; numbers are shared by all who see an entry, so visitors may see gaps.
- **Out of scope** (per PRD non-goals): Q&A workflow, redaction, AI classification, automatic index ordering, federated sign-in, visitor upload, changes to ordinary public link sharing.
- **Dependencies**: Existing sharing, file access, preview generation (including Office conversion where configured), background jobs, mail sending, activity stream, admin audit logging, brute-force protection and outbound HTTP client of the instance.
- **Room viewer limits**: Disabling selection and printing deters casual copying only; screenshots cannot be prevented — watermarks are the deterrent.
