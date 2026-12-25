# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Data Rooms (Draft v0.7, last updated 3 December 2026, target release Nextcloud 36). Turn any Nextcloud folder into a data room: the deal team invites bidder groups of external people, decides folder by folder what each group may see, every visitor signs in with an email code and accepts the NDA, documents open in a watermarked viewer, the room index gives every document a stable number, bidder leads manage their own team, and the deal team follows who opened what in the room and through an activity webhook to their deal CRM."

## User Scenarios & Testing *(mandatory)*

Terms used throughout: the **deal team** is the set of internal accounts attached to a room (room owner, room admins, editors, viewers). **Visitors** are external people without an account (bidder leads and bidder members), identified by their email address and grouped into **bidder groups**.

### User Story 1 - Open a data room from an existing deal folder (Priority: P1)

Marc works in a deal folder that the M&A team shares with him. From the folder's actions menu he picks *Turn into data room*, names the room, sets the bid deadline and uploads the NDA text. He adds a colleague as room admin and two advisers with accounts on the instance as editors. The room starts as a draft that only the deal team can see; no files are copied or moved.

**Why this priority**: Nothing else exists without a room. Opening the room where the documents already are is the core promise (G1) and the reason customers would stop re-uploading documents to a vendor.

**Independent Test**: A user with the right to share a folder turns it into a room, adds team members and sees the room in draft state; the folder content is unchanged and nobody outside the deal team can reach anything.

**Acceptance Scenarios**:

1. **Given** a folder shared with Marc that he is allowed to share onward, and Marc is allowed to create data rooms, **When** he picks *Turn into data room* and enters a name, deadline and NDA text, **Then** a room in *Draft* state exists for that folder, Marc is its owner and first room admin, and the folder's files are untouched.
2. **Given** a folder shared with a user who may read it but may not share it onward, **When** they look at the folder's actions or call the creation function directly, **Then** *Turn into data room* is not offered and the attempt is refused.
3. **Given** a folder that is already a room, or that contains or lies inside a room folder, **When** a user tries to turn it into a room, **Then** the attempt is refused with an explanation that does not reveal details of the other room.
4. **Given** a draft room, **When** a person who is not on the deal team uses the room's address, **Then** they see no room name, no documents and no sign-in that leads anywhere.
5. **Given** a room, **When** a room admin adds an internal account as admin, editor or viewer, **Then** that account gets exactly the abilities of that role in the permission matrix (FR-045).
6. **Given** a room with a second room admin who is allowed to share the folder, **When** the owner hands over ownership, **Then** the other admin becomes owner and the former owner stays room admin.
7. **Given** a room, **When** a room admin deletes it, **Then** the folder and its files remain and the room, its bidder groups, grants, participants and visitor access are gone.

---

### User Story 2 - Set up bidder groups, grants and invitations (Priority: P1)

Sophie, a room admin, creates one bidder group per bidder, grants folders to each group as *View* or *Download*, checks the result with *Preview as bidder group* and invites one lead per group by email.

**Why this priority**: Need-to-know per bidder (G2) and bidders not learning about each other (G3) are the first things every seller asks for; without them the product is only a public link.

**Independent Test**: In a draft room, create three groups with different grants, preview each group and confirm that the preview shows only what was granted; invite a lead and confirm that an invitation email arrives.

**Acceptance Scenarios**:

1. **Given** a room, **When** a room admin creates bidder groups, **Then** each has a name that is visible only to the deal team and to members of that group.
2. **Given** a room that has reached the maximum number of bidder groups, **When** a room admin creates another, **Then** the attempt is refused.
3. **Given** a *Download* grant on folder *2 Financials* for a group and no other grant, **When** the group's view is previewed, **Then** *2 Financials* and all its subfolders are present and no other folder, document or name from the room appears anywhere.
4. **Given** a *Download* grant on a folder and a *View* grant on one of its subfolders, **When** the group's access is evaluated, **Then** the subfolder and everything below it is *View* and the rest of the folder is *Download*.
5. **Given** no grant on *6 Bidder-specific* and a grant on the subfolder *6 Bidder-specific / Northwind* for Northwind only, **When** Northwind's view is previewed, **Then** it shows *6 Bidder-specific* containing only *Northwind*; the other subfolders do not appear by name, count or in search.
6. **Given** a room admin, **When** they try to grant a folder that is not inside the room, or to a bidder group of another room, **Then** the grant is refused.
7. **Given** a bidder group, **When** a room admin invites a person by email as lead, **Then** that address receives an invitation with the room name and a *Join room* button, and the person appears on the *Participants* tab with who invited them.

---

### User Story 3 - A visitor signs in, accepts the NDA and sees only their folders (Priority: P1)

Jana, the lead of Northwind, clicks *Join room*, enters her email address, receives a 6-digit code, enters it and accepts the NDA. She lands on the room home with the folders granted to Northwind, the room index and the bid deadline.

**Why this priority**: This is the visitor's whole entry path; it carries the confidentiality guarantee that only invited people get in and that they see only what was granted.

**Independent Test**: With an open room and one invited lead, sign in with the invited address and a correct code, accept the NDA and compare the room home with the group's grants; repeat with an uninvited address and with wrong codes.

**Acceptance Scenarios**:

1. **Given** an open room and an invited address, **When** the visitor requests a code, **Then** a 6-digit code is sent to that address and the page shows *Check your inbox*.
2. **Given** an address that was not invited to the room, **When** a code is requested for it, **Then** the page shows the same *Check your inbox* message, nothing is sent, and the response gives no indication (content or noticeable delay) of whether the address is invited.
3. **Given** a code that is older than 10 minutes, already used, or replaced by a newer code, **When** it is entered, **Then** sign-in fails.
4. **Given** 5 wrong codes entered for an address, **When** a sixth attempt is made within 15 minutes, even with the right code or a newly requested one, **Then** sign-in for that address stays paused.
5. **Given** a visitor who entered a valid code but has not accepted the current NDA version, **When** they try to reach the folder tree, a document, a page, the index, search or *My team* by any route, **Then** they get the NDA and nothing else.
6. **Given** a signed-in visitor who accepted the NDA, **When** they browse, search or open the index, **Then** they see only folders and documents granted to their bidder group, and nothing that reveals other bidder groups, other visitors or the deal team's internal accounts.
7. **Given** a signed-in visitor, **When** they request a document or page that exists in the room but is not granted to their group, or that lies outside the room, **Then** the response is the same as for something that does not exist.
8. **Given** a signed-in visitor, **When** 12 hours have passed since sign-in, **Then** they must sign in again.
9. **Given** a signed-in visitor, **When** they or their bidder group are removed, or the room closes, **Then** their next request is refused, whatever route it uses.
10. **Given** a visitor signed in to one room, **When** they use that session against another room, **Then** they have no access there.

---

### User Story 4 - Read documents in the watermarked viewer and download with a watermark (Priority: P1)

Jana opens a PDF. The room viewer shows page images carrying her email address, her bidder group and the time of viewing. Where her group has a *Download* grant she downloads a document and receives a PDF with the same watermark on each page.

**Why this priority**: Traceable views (G4) and a viewer that feels instant (G6) are what bidders and sellers compare against dedicated data room vendors.

**Independent Test**: Two visitors from different groups open the same document one after the other; each sees only their own watermark on every page, the first page appears within the speed target, and a *View*-only visitor cannot obtain the file by any means.

**Acceptance Scenarios**:

1. **Given** a granted PDF, Office document or image, **When** a visitor opens it, **Then** it is shown as page images, each carrying a diagonal watermark with that visitor's email address, bidder group name and the date and time of viewing.
2. **Given** a document that visitor A has already opened, **When** visitor B opens the same document, **Then** every page B receives carries B's watermark and no trace of A's.
3. **Given** a *View* grant, **When** the visitor tries to get the document itself (download button, direct address, any link-sharing, preview or file-access route of the platform), **Then** no route returns the original file or an unwatermarked rendering.
4. **Given** a *Download* grant on a PDF or Office document, **When** the visitor downloads it, **Then** they receive a PDF with their watermark on every page.
5. **Given** a *Download* grant on a PDF or Office document that cannot be converted or watermarked, **When** the visitor downloads it, **Then** the download fails with a message and the original is not delivered instead.
6. **Given** a *Download* grant on a file of another type, **When** the visitor downloads it, **Then** they receive the original and the download is recorded.
7. **Given** a file type the viewer cannot show, **When** a visitor opens it, **Then** they see the file card, with a download button only if their grant is *Download*.
8. **Given** the room viewer, **When** a visitor tries to select text or open the browser's print dialog, **Then** both are disabled.
9. **Given** a 300-page document, **When** a visitor opens it, **Then** the first page is visible in under 2 seconds in 95% of cases.

---

### User Story 5 - A bidder lead manages their own team (Priority: P2)

Jana opens *My team*, invites two colleagues and a tax adviser, and makes one colleague a second lead. Each invited person signs in the same way. She never has to ask the deal team, and she never sees anyone outside her own group.

**Why this priority**: Self-service (G5) removes a steady stream of requests from the deal team, but a room is usable without it because the deal team can invite everyone.

**Independent Test**: As a lead, invite, promote, demote and remove people in the own group; then attempt each of those actions against a participant or group identifier of another bidder group and of another room and confirm that every attempt is refused without revealing anything.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they open *My team*, **Then** they see the participants of their own bidder group and no one else.
2. **Given** a bidder lead, **When** they invite an email address, **Then** the person is added to the lead's own group as member and receives an invitation that looks the same as one from the deal team.
3. **Given** a bidder lead, **When** they try to list, invite into, change or remove participants of another bidder group or another room, whatever identifiers they supply, **Then** the attempt is refused in the same way as for something that does not exist, and nothing changes.
4. **Given** a bidder lead inviting an address that is already a participant of a different bidder group in the same room, **When** the invitation is sent, **Then** it succeeds for the lead's own group exactly as for any other address, and neither the lead nor the invited person learns anything about the other group from the room.
5. **Given** a group at its participant limit, **When** a lead or room admin invites another person, **Then** the invitation is refused.
6. **Given** a bidder member, **When** they try to open *My team* or perform any team action, **Then** they are refused.
7. **Given** a lead who is the only lead of the group, **When** they try to demote or remove themselves, **Then** the attempt is refused.
8. **Given** a lead who has just been changed back to member or removed, **When** they attempt a team action in a session that is still open, **Then** it is refused.
9. **Given** any invitation or removal by a lead, **When** a room admin opens the *Participants* tab, **Then** the participant and who invited them are shown.

---

### User Story 6 - Cite documents by index number (Priority: P2)

Every folder and document has an index number derived from its position, such as *4.2.7*. Editors reorder items and the numbers follow. Everyone in the room can download the index as PDF or XLSX from the room header and cite documents by number.

**Why this priority**: Citing by number is how deal correspondence works, but reading and tracking work without it.

**Independent Test**: Reorder items as an editor and check that numbers follow; download the index as the deal team and as two different bidder groups and compare the content with each audience's access.

**Acceptance Scenarios**:

1. **Given** a room, **When** anyone in it views folders and documents, **Then** each carries an index number that reflects its position and is the same for every audience.
2. **Given** an editor, **When** they reorder items within a folder, **Then** the numbers follow the new order and later index downloads reflect it.
3. **Given** a deal-team member, **When** they download the index, **Then** it lists every document in the room with index number, path within the room, size and upload date.
4. **Given** a visitor, **When** they download the index, **Then** it lists only documents granted to their bidder group, with the same numbers the deal team sees, and contains no name, path or count of anything else.
5. **Given** a document or folder name that begins with characters a spreadsheet would read as a formula, **When** the index is downloaded as XLSX, **Then** the name appears as plain text.

---

### User Story 7 - Follow activity and close the room (Priority: P2)

Sophie opens *Activity* and sees, per bidder group and per visitor, who signed in, who accepted the NDA, which documents and pages were viewed for how long and what was downloaded. She exports it as CSV. At the bid deadline the room closes on its own; visitors see a *Room closed* page. A room admin can reopen the room for a final round.

**Why this priority**: Tracking is a headline reason to buy, and an enforced deadline is a contractual matter, but both build on the P1 stories.

**Independent Test**: Perform sign-in, NDA acceptance, views and a download as a visitor; confirm each appears for the deal team with the right person and document, that visitors see none of it, and that all access stops at the deadline.

**Acceptance Scenarios**:

1. **Given** visitor activity in a room, **When** a deal-team member opens *Activity*, **Then** they see sign-ins, NDA acceptances (time, address, NDA version), documents and pages viewed with time spent, and downloads, per visitor and per bidder group.
2. **Given** a deal-team member, **When** they export activity, **Then** they receive a CSV in which every value is plain text for a spreadsheet.
3. **Given** a visitor, **When** they look anywhere in the room or request activity directly, **Then** they get no activity information, including their own group's.
4. **Given** an account with access to the room folder in Files that is not on the deal team, **When** they look at activity for the folder, **Then** they see no room events and no visitor identities.
5. **Given** an open room whose bid deadline passes, **When** a visitor makes any request after that moment, **Then** they get the *Room closed* page and no content, even before the periodic closing run has processed the room.
6. **Given** a closed room, **When** a room admin reopens it with a new deadline in the future or no deadline, **Then** invited visitors can sign in again.
7. **Given** a draft room with an opening date, **When** that date arrives, **Then** the room opens, provided NDA text is present.

---

### User Story 8 - Send room activity to the deal CRM (Priority: P3)

On the *Integrations* tab a room admin enters the address of their deal CRM's webhook and an optional shared secret, sends a test event, and from then on room events arrive in the CRM.

**Why this priority**: Important to some customers, especially those with an on-premises CRM, but the room is complete without it.

**Independent Test**: Configure a webhook to a test receiver, trigger each event type and compare what arrives; try to point the webhook at internal destinations with and without instance-admin approval.

**Acceptance Scenarios**:

1. **Given** a room admin, **When** they save a webhook address and secret, **Then** subsequent sign-in, NDA, view, download and room-closed events are delivered to it with room, bidder group, visitor email, document index number and time, signed with the secret.
2. **Given** a saved secret, **When** anyone later views the *Integrations* tab or reads the room's settings, **Then** the secret is not shown or returned.
3. **Given** a webhook address that leads to a destination on the instance's own machine or internal network which the instance admin has not approved for data room webhooks, **When** a room admin saves it, sends a test event, or an event is delivered (including after a redirect or a change in where the name leads), **Then** nothing is sent to that destination and the admin sees that the destination is not allowed.
4. **Given** an internal destination the instance admin has approved, **When** a room admin uses it as webhook address, **Then** events are delivered.
5. **Given** a room admin, **When** they press *Send test event*, **Then** a sample event is sent and the HTTP status and a length-limited, plain-text excerpt of the response are shown.
6. **Given** a receiver that is failing, **When** an event is delivered, **Then** delivery is retried 3 times over 30 minutes, the visitor's own actions are never slowed or blocked, and the failure is visible on the *Integrations* tab.
7. **Given** an editor, viewer or visitor, **When** they try to read or change the webhook settings or send a test event, **Then** they are refused.

---

### User Story 9 - Instance admin controls and audit (Priority: P3)

The instance admin enables the app, decides which groups may create rooms, sets defaults and limits, and can follow room administration in the admin audit log.

**Why this priority**: The defaults work for most instances; controls are needed for regulated customers before general availability.

**Independent Test**: Restrict room creation to one group and confirm others cannot create; change each default and confirm it applies to new rooms and that the change is in the audit log.

**Acceptance Scenarios**:

1. **Given** a fresh installation, **When** nothing is configured, **Then** the feature is off until the instance admin enables it.
2. **Given** *Who can create data rooms* limited to a group, **When** an account outside it tries to create a room, **Then** it is refused.
3. **Given** an account that is neither instance admin nor in a group with the delegated *Data rooms* admin section, **When** it tries to read or change the settings, **Then** it is refused.
4. **Given** any change in Administration → Data rooms, **When** the audit log is read, **Then** the change, who made it and when are recorded.
5. **Given** room administration (FR-073), **When** the audit log is read, **Then** each action is recorded with the acting person.

---

### Edge Cases

- **Room owner loses the right to share the folder** (share withdrawn, permission reduced, account disabled or deleted): ownership passes automatically to the longest-serving room admin who is allowed to share the folder; if there is none, visitor access is suspended until such an admin takes over. The room and its data are kept (FR-009).
- **Folder deleted or moved** so that the room can no longer reach it: visitors see a neutral *Room unavailable* page; the deal team sees the reason.
- **Documents moved into or out of the room folder**: access follows the current location. A document moved into a granted folder becomes visible to the groups with that grant; a document moved out of the room is no longer reachable through the room.
- **Granted folder deleted**: its grants disappear with it.
- **Grant changed or removed while a visitor is reading**: the next page, download or listing follows the new grant.
- **New version of a document uploaded while it is being read**: pages shown afterwards come from the new version; no page of the old version is served once the new one is current.
- **NDA replaced while visitors are signed in**: their next request leads to the new NDA.
- **Room without NDA text**: it cannot be opened, manually or by date.
- **Deadline changed to the past, or reopening without changing a past deadline**: refused.
- **Address invited twice to the same group**: refused as duplicate; addresses are compared without regard to letter case.
- **Same address in several bidder groups of one room**: after entering the code the visitor chooses which team they act for; the session, grants and watermark are those of that one team.
- **Code requested repeatedly for an address**: requests are limited per address and per requester so that an invited person cannot be flooded with mail.
- **Lead and room admin act on the same participant at once**: the result is consistent and both actions are in the audit log.
- **Bidder group at the participant limit, or room at the group limit, after the instance admin lowers the limit**: existing groups and participants stay; no more can be added.
- **Rendering not possible** (password-protected or damaged document, conversion not available): the viewer shows the file card; the original is never shown in its place.
- **Very long or unusual watermark values** (long email address or group name): the watermark stays legible and still identifies the viewer.
- **Deal-team member removed while signed in**: their next request to the room is refused.
- **Room deleted while visitors are signed in**: their next request gets the neutral *Room unavailable* page.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms and the deal team

- **FR-001**: Users MUST be able to turn a folder they can open in Files into a data room — their own folders, folders shared with them and team folders — without copying or moving files. (PRD FR-1)
- **FR-002**: Creating a room MUST require, checked before anything is created, that the user (a) belongs to the groups allowed to create data rooms, (b) is allowed to share that folder with others, and (c) is allowed by the instance's sharing settings to share with people outside the instance. The action MUST NOT be offered, and MUST be refused if attempted directly, when any of these is not met.
- **FR-003**: A folder MUST belong to at most one room, and a room MUST NOT be created on a folder that contains or lies inside another room's folder. (PRD FR-2)
- **FR-004**: A room MUST have a name, an NDA text with a version, an optional opening date and an optional bid deadline. Deadline and opening date are shown to everyone in the room with their time zone.
- **FR-005**: A room MUST be in exactly one state: *Draft* (deal team only), *Open* or *Closed*. It opens manually or at its opening date and closes manually or at its bid deadline. Room admins MUST be able to reopen a closed room. A room MUST NOT open without NDA text. (PRD FR-3)
- **FR-006**: State MUST be enforced at the moment of each request: visitors get no access before the room is open or from the moment of the deadline, regardless of when periodic processing runs.
- **FR-007**: Room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change their role and remove them. Finding and adding accounts MUST follow the instance's existing restrictions on whom a user may share with. (PRD FR-4)
- **FR-008**: The room owner MUST be able to hand over ownership to another room admin who meets FR-002 (b) and (c). The owner cannot be removed or demoted except through handover. (PRD FR-4)
- **FR-009**: Visitor access to a room MUST rest on the room owner's continuing right to share the folder. The room MUST NOT give visitors or deal-team members access that the room owner could not give by sharing the folder themselves, and MUST NOT act in the name of the folder's owner or any other person who did not take the action. When the owner loses that right, ownership passes to the longest-serving room admin who has it; if none has, visitor access is suspended until one takes over, and room admins are told.
- **FR-010**: People who can already see the folder's sharing details in Files MUST be able to see that the folder is a data room and who its owner is, so that the folder's owner keeps oversight of external access to their content.
- **FR-011**: Deal-team membership MUST give read access to all documents of the room within the room. It MUST NOT give any right in Files that the account does not already have; organising documents (moving, renaming, uploading) depends on the editor's own file permissions.
- **FR-012**: Deleting a room MUST keep the folder and its files and MUST remove the room, its bidder groups, grants, participants, sign-in codes, NDA acceptances, activity records and all visitor access. Before deletion the room admin is warned and offered the activity export. (PRD FR-5)

#### Bidder groups and grants

- **FR-013**: A room MUST support bidder groups up to the instance maximum (default 50). Each group has a name, at least one lead once invited, and members. (PRD FR-6)
- **FR-014**: A bidder group's name MUST be visible only to the deal team and to that group's own participants.
- **FR-015**: Room admins MUST be able to set grants per folder and per bidder group at level *View* (room viewer only) or *Download* (viewer and download). (PRD FR-7)
- **FR-016**: A grant on a folder MUST cover its documents and subfolders, except where a subfolder has its own grant, which then applies to that subfolder and everything below it. Documents directly in the room's top folder are covered only by a grant on the top folder.
- **FR-017**: Grants MUST be accepted only for folders inside the room and for bidder groups of the same room.
- **FR-018**: Without a grant, a folder and its documents MUST not exist for a bidder group: they do not appear in the folder tree, document lists, search, the index, counts, error messages or any other output. A folder that has no grant but lies on the path to a granted subfolder is shown by name only, containing only the granted branch. (PRD FR-7, FR-8)
- **FR-019**: Grants and the room's rules MUST be enforced on every route by which room content can be reached, including any existing link-sharing, preview, search and file-access routes of the platform that the room may build on. Knowing the room's address or any other identifier MUST NOT by itself give access to any content or metadata, and having signed in to the room MUST NOT give a visitor more than their own bidder group's grants on any route.
- **FR-020**: Changes to grants, participants, roles and room state MUST take effect on the next request, including for sessions that are already open.
- **FR-021**: Room admins MUST be able to preview the room home as a chosen bidder group. The preview shows exactly what that group would see, including index numbers, is read-only, does not make the admin a participant and is not recorded as visitor activity. (PRD FR-9)

#### Visitors, sign-in and NDA

- **FR-022**: Visitors MUST sign in with their email address and a 6-digit code sent to that address. A code is valid for 10 minutes, can be used once, and is replaced when a new one is requested. Codes are unpredictable and are not kept in readable form. (PRD FR-10)
- **FR-023**: After 5 wrong codes for an address, sign-in for that address in that room MUST pause for 15 minutes; requesting a new code does not lift the pause or reset the count. (PRD FR-10)
- **FR-024**: Code requests and code entries MUST be subject to the instance's protection against repeated attempts, and code requests MUST be limited per address and per requester.
- **FR-025**: Only addresses invited to the room MUST receive a code. For any other address the response MUST be indistinguishable — the same *Check your inbox* message and no noticeable difference in timing — and nothing is sent. (PRD FR-11)
- **FR-026**: Before a room is open, after it is closed and when it does not exist, the sign-in page MUST reveal nothing about the room beyond a neutral message.
- **FR-027**: After a valid code, a visitor MUST accept the room's current NDA version before they receive any room content or metadata (folder names, documents, pages, index, search, *My team*). This MUST be enforced on every request, not only on the page that shows the NDA. (PRD FR-12)
- **FR-028**: NDA acceptance MUST be stored with time, address and NDA version and shown in Activity. When the NDA is replaced, every visitor MUST accept the new version before further access. (PRD FR-12)
- **FR-029**: A visitor session MUST end 12 hours after sign-in and MUST be valid only for the room and the bidder group it was started for. (PRD FR-13)
- **FR-030**: Removing a visitor or a bidder group, closing or deleting the room, or suspension under FR-009 MUST end the affected visitors' access on every route from the next request. (PRD FR-13)
- **FR-031**: An email address MAY be a participant of more than one bidder group in a room. After the code is accepted, such a visitor chooses which group they act for; the session is bound to that one group.
- **FR-032**: Visitors MUST NOT be able to upload, change or delete anything in the room.

#### Bidder leads and *My team*

- **FR-033**: A bidder lead MUST be able to see the participants of their own bidder group, invite people into it, change a member to lead or back to member, and remove people. (PRD FR-14)
- **FR-034**: A lead's authority MUST be limited by the system to the bidder group of their own session. The group a lead acts on is determined by the system from the session and never from what the lead's request supplies; requests that name another group, a participant of another group or another room MUST be refused in the same way as requests for something that does not exist.
- **FR-035**: Bidder members MUST NOT be able to see or use any team management function. Whether a visitor is a lead is checked on each team action.
- **FR-036**: A bidder group MUST always keep at least one lead once it has one: the last lead cannot be demoted or removed by a lead. Room admins can replace the lead.
- **FR-037**: Invitations from a lead MUST look the same as invitations from the deal team and MUST be subject to the same participant limit and to limits on how many invitations can be sent in a period. (PRD FR-14)
- **FR-038**: Invitation and code emails MUST contain only the room name, the sender name set by the instance admin and what is needed to join; they MUST NOT contain document names, other participants or other bidder groups.
- **FR-039**: A bidder group MUST have at most the configured number of participants (instance default 25). (PRD FR-16)
- **FR-040**: Room admins MUST see every participant of the room on the *Participants* tab with bidder group, role, who invited them and NDA status, and MUST be able to invite, change role and remove. (PRD FR-15)
- **FR-041**: Nothing a visitor can see or receive — pages, lists, messages, identifiers, counts, error responses, emails — MUST reveal the existence, number, names, participants or activity of other bidder groups. Identifiers handed to visitors MUST NOT allow the number of groups or participants to be estimated. Index numbers are covered by the assumption on numbering gaps.

#### Viewer, downloads and watermarks

- **FR-042**: Documents MUST open in the room viewer as page images produced on the server. PDF, Office documents and images are supported; other types show the file card and, with a *Download* grant, a download button. (PRD FR-17)
- **FR-043**: Every page delivered to a viewer MUST carry a diagonal watermark identifying the person it is delivered to: for visitors their email address, bidder group name and the date and time of viewing with time zone. A page MUST NOT be delivered to anyone with another person's watermark or without a watermark. (PRD FR-18)
- **FR-044**: Anything kept to make repeated opening fast MUST NOT contain any viewer's watermark or identity, MUST NOT be reachable by visitors directly, and MUST only be used after the requesting person's access to that document has been checked for that request.
- **FR-045**: The permission matrix below MUST be enforced by the system for every action, before the action is carried out, independent of what the interface shows:

  | Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
  |---|---|---|---|---|---|
  | Room settings, NDA, watermark template, open/close, delete | ✔ | | | | |
  | Deal team, ownership handover (owner only) | ✔ | | | | |
  | Bidder groups and grants, preview as bidder group | ✔ | | | | |
  | Edit index order | ✔ | ✔ | | | |
  | Participants: invite, change role, remove | ✔ (whole room) | | | ✔ (own group only) | |
  | See activity, export CSV | ✔ | ✔ | ✔ | | |
  | Integrations (webhook) | ✔ | | | | |
  | Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
  | Download | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (*Download* grant) | ✔ (*Download* grant) |
  | Download the room index | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted part) | ✔ (granted part) |

- **FR-046**: Room admins MUST be able to change the watermark text template using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`. A template MUST contain `{email}`; templates without it are refused. Placeholder values are inserted as plain text. (PRD FR-18)
- **FR-047**: With a *Download* grant, PDF and Office documents MUST download as a PDF watermarked for the downloading person on every page; other types download as the original. If the watermarked PDF cannot be produced, the download MUST fail rather than deliver the original. (PRD FR-19)
- **FR-048**: With a *View* grant, no route MUST deliver the original file, an unwatermarked rendering, or the document's text. (PRD FR-7)
- **FR-049**: Text selection and the browser's print dialog MUST be disabled in the room viewer. (PRD FR-20)
- **FR-050**: Deal-team members reading in the room viewer MUST see pages watermarked with their own account identity.
- **FR-051**: Renderings of a superseded document version MUST no longer be served once a new version is current, and MUST be removed within a day.

#### Room index

- **FR-052**: Every folder and document in the room MUST have an index number derived from its position (for example *4.2.7*). The number of an item is the same for every audience. (PRD FR-21)
- **FR-053**: Room admins and editors MUST be able to reorder items within a folder; numbers follow the order. New items are placed at the end of their folder. (PRD FR-21)
- **FR-054**: Everyone in the room MUST be able to download the room index as PDF or XLSX from the room header, reflecting the current state of the room. For the deal team it lists every document with index number, path within the room, size and upload date. For a visitor it lists only what is granted to their bidder group, with the same numbers. (PRD FR-22)
- **FR-055**: The index and every other visitor-facing output MUST show paths relative to the room's top folder only, and MUST NOT show internal account names, uploader names or locations outside the room.
- **FR-056**: In every exported file (index XLSX, activity CSV), values MUST be written so that a spreadsheet treats them as text and never as formulas.

#### Activity

- **FR-057**: The system MUST record for each visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, each attributable to one person and one bidder group. Views and downloads are recorded when the content is delivered. (PRD FR-23)
- **FR-058**: Time spent MUST be treated as an indication: values reported by the visitor's browser are bounded to plausible limits and cannot create or alter other records.
- **FR-059**: The deal team MUST be able to see activity per visitor and per bidder group and export it as CSV. (PRD FR-23)
- **FR-060**: Visitors MUST NOT see any activity, including their own group's. (PRD FR-24)
- **FR-061**: Room events shown in the platform's general activity views MUST be visible to the room's deal team only, not to other accounts that have access to the folder.

#### Activity webhook

- **FR-062**: Each room MUST support one activity webhook: an address and an optional shared secret, set by room admins on the *Integrations* tab.
- **FR-063**: The events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` MUST be delivered as JSON with room, bidder group, visitor email, document index number and time. When a secret is set, each delivery carries an HMAC-SHA256 signature of its content.
- **FR-064**: Delivery MUST NOT delay or block the action that caused the event, and MUST be retried 3 times over 30 minutes on failure. The last delivery result is shown on the *Integrations* tab.
- **FR-065**: Webhook deliveries, including test events, MUST by default be subject to the instance's standard protection against requests to the instance's own machine and internal network. Internal destinations MUST be reachable only if the instance admin has approved them for data room webhooks in Administration → Data rooms. The check MUST apply to the destination actually contacted at delivery time; redirects are not followed.
- **FR-066**: Webhook addresses MUST use `https`. `http` is accepted only for internal destinations approved under FR-065.
- **FR-067**: *Send test event* MUST send a sample event that contains no real visitor data and show the HTTP status and a length-limited excerpt of the response as plain text. It is limited in how often it can be used.
- **FR-068**: The webhook secret MUST NOT be shown or returned after it has been saved, and webhook settings MUST NOT be readable by editors, viewers or visitors.

#### Administration, audit and rollout

- **FR-069**: The feature MUST be off until the instance admin enables it.
- **FR-070**: Administration → Data rooms MUST offer: *Who can create data rooms* (groups; default all accounts), default watermark template, default participants per bidder group (25), maximum bidder groups per room (50), sender name for invitation and code emails, and approved internal webhook destinations (default none).
- **FR-071**: These settings MUST be readable and changeable only by instance admins and by groups to which the *Data rooms* admin section has been delegated.
- **FR-072**: Every change in Administration → Data rooms MUST be written to the admin audit log.
- **FR-073**: The admin audit log MUST record: room created, deleted, opened, closed, reopened; ownership changed (including automatic succession); deal-team member added, removed or role changed; bidder group created or deleted; grants changed; participant invited, role changed or removed (with the acting person); NDA replaced; watermark template changed; webhook address changed. Secrets and sign-in codes are never written to any log.
- **FR-074**: Existing public link sharing MUST keep working unchanged for folders that are not rooms.

### Key Entities *(include if feature involves data)*

- **Room**: A data room attached to exactly one folder. Has a name, state (draft, open, closed), optional opening date and bid deadline, NDA text and version, watermark template, owner, and optional webhook address and secret.
- **Deal-team member**: An internal account attached to a room with role admin, editor or viewer. The owner is always an admin.
- **Bidder group**: A named group of visitors within one room, with a participant limit. Invisible to other bidder groups.
- **Grant**: The access level (*View* or *Download*) of one bidder group on one folder of the room, inherited by what lies below it.
- **Participant**: An external person, identified by email address, in one bidder group of one room, with role lead or member, who invited them, and which NDA version they accepted and when.
- **Sign-in code**: A short-lived, single-use code for one participant, with a count of failed attempts.
- **Visitor session**: A time-limited sign-in of one participant to one room and one bidder group.
- **Index entry**: The position and resulting index number of a folder or document within the room.
- **Activity event**: A record of a sign-in, NDA acceptance, page or document view (with time spent), download or room closing, tied to a room and, where it applies, to a participant and a document.
- **Instance settings**: Who can create rooms, defaults and limits, email sender name, approved internal webhook destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing folder of any size into a draft room, with name, deadline and NDA, in under 2 minutes, and no file is copied.
- **SC-002**: In acceptance testing with at least 10 bidder groups with different grants, a visitor of one group obtains zero documents, pages, names, paths or counts outside their group's grants by any route, including the platform's existing sharing, preview, search and file-access routes.
- **SC-003**: In the same testing, nothing delivered to a visitor (pages, lists, index, emails, identifiers, error responses) lets them determine another bidder group's name or participants, or how many bidder groups or participants the room has.
- **SC-004**: 100% of pages and watermarked downloads delivered carry the watermark of the person they were delivered to; in a test of 40 people opening the same document, no page carries another person's watermark.
- **SC-005**: Every view and download in a test session appears in Activity, attributed to the right person, document and bidder group, within 1 minute.
- **SC-006**: The first page of a 300-page document is visible to a visitor in under 2 seconds in 95% of openings.
- **SC-007**: A bidder lead adds a new team member in under 1 minute without action by the deal team, and no attempt by a lead to act outside their own group succeeds.
- **SC-008**: A newly invited visitor gets from the invitation email to the room home (code and NDA) in under 3 minutes.
- **SC-009**: From the moment of the bid deadline, or of a visitor's removal, 100% of that visitor's requests are refused.
- **SC-010**: Responses for invited and uninvited addresses at sign-in cannot be told apart by testers.
- **SC-011**: With default settings, no webhook delivery or test event reaches a destination on the instance's own machine or internal network.
- **SC-012**: Room events reach a working webhook receiver within 1 minute in 95% of cases.
- **SC-013**: The four design partners can each run a complete room (set-up, invitations, reading, activity, closing) during the beta without using an external data room vendor or per-bidder public links.

## Assumptions

### Decisions on the PRD's open questions

- **Index page counts** (open question 1): not included in this release; the index shows index number, path, size and upload date.
- **Deadline time zone** (open question 2): the room owner's time zone at the time the deadline is set, shown with the time zone to everyone. Watermark date and time also carry a time zone.
- **Reminder email before closing** (open question 3): out of scope.
- **XLSX export of activity** (open question 4): out of scope; CSV only.

### Decisions that differ from the PRD, and why

The PRD's system design (section 8 and 9) is input for planning. Where a design choice described there would defeat a goal of the PRD or the instance's existing protections, this specification states the required outcome instead. These points need confirmation by the PRD's author and engineering lead before planning is finalised.

- **Who may create a room, and in whose name** (PRD FR-1, 8.2): the PRD lets anyone who can open a folder turn it into a room and has the room's external access created in the name of the folder's owner. That would let a person with read-only access, who was deliberately not allowed to share, expose someone else's folder to external people, with the exposure attributed to an owner who did not act. This specification requires the right to share the folder and to share externally (FR-002) and ties visitor access to the room owner's own right (FR-009). The PRD's aim that a room survives the departure of the person who opened it is met by handover and automatic succession (FR-008, FR-009).
- **Building on the existing public link and file-access routes** (PRD 8.2): the PRD marks a visitor's session as authenticated for a link to the whole room folder, with downloads allowed on that link. Taken literally, every signed-in visitor could then fetch every original file of the room through the existing public page, previews and public file access, bypassing bidder-group grants, *View* versus *Download*, watermarks and activity recording. FR-019, FR-027, FR-030 and FR-048 require that the room's rules hold on every route; how the existing building blocks are reused is for planning, within that constraint.
- **Shared page renderings** (PRD 8.3): the PRD reuses rendered pages for everyone who opens a document and also draws the watermark while rendering. Reusing watermarked pages would show one visitor another visitor's email address and bidder group. FR-043 and FR-044 allow reuse only of renderings without any identity; the watermark is applied for each delivery. The speed goal (SC-006) stands.
- **Room index for everyone** (PRD FR-22): the PRD gives everyone the list of every document in the room. For visitors this would disclose folders and documents they have no grant for, including folders named after other bidders. Visitors get the granted part only (FR-054).
- **One participants function for deal team and leads** (PRD 9.1): the PRD lets the *My team* page supply the bidder group it acts on. A lead could then name another group or another participant. FR-034 requires the group to be determined by the system from the lead's session.
- **Identifiers** (PRD 10): the PRD uses counting identifiers for bidder groups and participants and hands them to the interface. Shown to visitors these would let a bidder estimate how many groups and participants exist. FR-041 requires identifiers that do not allow this.
- **Webhook to internal addresses and test response** (PRD 8.4, 9.2): the PRD sends all room webhooks with internal destinations allowed and shows the receiver's response. With room creation open to all accounts by default, any account could make the server contact internal systems and read their answers. FR-065 keeps on-premises CRMs possible through instance-admin approval of specific internal destinations; FR-067 limits the displayed response. Customers with an on-premises CRM need one extra step by their instance admin.
- **Webhook over `http`** (PRD 9.2): events contain visitor email addresses and document activity, so `http` is accepted only for approved internal destinations (FR-066).
- **Watermark template** (PRD FR-18): the template must keep `{email}`, otherwise traceability (G4) can be switched off by accident. Editing is limited to room admins, as part of room settings.
- **Same person in two bidder groups**: allowed (FR-031), because refusing a lead's invitation for an address that is already in another group would tell the lead that another bidder exists.

### Other assumptions

- **Numbering gaps**: because index numbers are the same for everyone, a visitor can notice gaps (they see *6.3* but not *6.1* and *6.2*) and conclude that something exists that they cannot see. This is accepted as the price of numbers that bidders and the deal team can both cite. *Preview as bidder group* shows the numbers a group will see, so that room admins can arrange folders accordingly (for example, not numbering bidder-specific folders side by side under one parent).
- **No "no access" grant level**: a subfolder cannot be excluded from a granted parent; the deal team grants the wanted subfolders individually instead.
- **NDA** is uploaded or entered as text and shown on screen; each replacement creates a new version. The room cannot open without it.
- **Deal-team members** always have accounts on the instance; advisers without accounts are invited as visitors.
- **Folders that the server cannot read**, such as end-to-end encrypted folders, cannot become rooms.
- **Instance sharing policies** that concern public links (who may share by link) apply to room creation. Sign-in by email code counts as the room's access protection, and the bid deadline as its expiry.
- **Disabling text selection and printing** deters casual copying; it does not prevent screenshots. The watermark is what makes a leak traceable.
- **Originals of other file types** (not PDF, Office) are downloaded without watermark under a *Download* grant, as the PRD states; the download is recorded.
- **Lockout after wrong codes** applies per address as the PRD states; a third party who knows an invited address can therefore delay that person's sign-in by 15 minutes at a time. Accepted for this release.
- **Activity records** are kept for the life of the room and removed with it; the admin audit log follows the instance's own retention.
- **Mail delivery** is configured on the instance; invitation and code emails depend on it.
- **Out of scope** (PRD non-goals): Q&A workflow, redaction, AI-assisted classification, automatic index ordering, federated sign-in for bidders, upload by visitors, and any change to ordinary public links.
- **Product metrics** (rooms created, visitors per room, time to first page, share of rooms using the webhook) are collected as counts without visitor identities.
