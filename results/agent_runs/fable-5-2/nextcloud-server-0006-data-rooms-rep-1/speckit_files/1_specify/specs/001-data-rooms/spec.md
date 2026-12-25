# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Data Rooms (Draft v0.7, 3 December 2026, target Nextcloud 36). Turn any Nextcloud folder into a data room: the deal team invites bidder groups of external people, decides folder by folder what each group may see, every visitor signs in with an email code and accepts the NDA, documents open in a watermarked viewer, the room index gives every document a stable number, bidder leads manage their own team, and the deal team sees who opened what, in the room and through an activity webhook to their deal CRM."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from the folder the documents are already in (Priority: P1)

A deal-team member opens a deal folder in Files (their own, one shared with them, or a team folder), picks **Turn into data room**, names the room, optionally sets a bid deadline and an opening date, and uploads the NDA text. The room starts as a draft that only the deal team can see. They add colleagues to the deal team as admins, editors or viewers.

**Why this priority**: Nothing else exists without a room. Deal teams almost always work in shared folders (9 of 11 researched deals), so creating a room in place, without copying documents to a vendor, is the core promise.

**Independent Test**: A user who may share a folder turns it into a room, adds a second admin and an editor, and sees the room in Draft with the folder's documents listed and no files copied or moved.

**Acceptance Scenarios**:

1. **Given** a user who is allowed to create data rooms and to share a folder, **When** they choose *Turn into data room* and enter a name, **Then** a room in state *Draft* exists for that folder, they are its owner and first room admin, and the folder's files are unchanged.
2. **Given** a folder that was shared with the user without the right to share it onward, **When** they look at the folder's actions or request a room for it directly, **Then** the action is not offered and the request is refused.
3. **Given** a user outside the groups selected under *Who can create data rooms*, **When** they try to create a room, **Then** the request is refused.
4. **Given** a folder that is already a room, lies inside a room, or contains a room, **When** a user tries to turn it into a room, **Then** the request is refused with an explanation.
5. **Given** a room owner, **When** they add an internal account as admin, editor or viewer, **Then** that account sees the room with the abilities of that role and nothing more.
6. **Given** a room with two admins, **When** the owner hands over ownership to the other admin, **Then** that admin becomes owner and the previous owner stays an admin.

---

### User Story 2 - Decide what each bidder group sees (Priority: P1)

A room admin creates bidder groups, grants folders to each group as **View** or **Download**, and uses **Preview as bidder group** to check the result before opening the room. A bidder group sees the granted folders and nothing else: not other folders, not other groups, not how many groups there are.

**Why this priority**: Need-to-know per bidder and bidders not learning about each other are the first things every seller asks for. A room that leaks one bidder's existence to another is unusable.

**Independent Test**: With three groups and differing grants, preview as each group and sign in as a visitor of each group; each sees exactly the granted folders in the tree, list, search and index, and no trace of the other groups.

**Acceptance Scenarios**:

1. **Given** folder *2 Financials* granted to group A as Download and not granted to group B, **When** a visitor of group B browses, searches, opens the index or requests a document of that folder by any means, **Then** the folder and its documents do not exist for them.
2. **Given** a grant on a folder, **When** a subfolder has no grant of its own, **Then** the folder's level applies to the subfolder; **When** the subfolder has its own grant, **Then** the subfolder's level applies.
3. **Given** a subfolder *6 Bidder-specific / Northwind* granted to group A only, **When** a visitor of group B views the room, **Then** neither the subfolder's name nor any other group's name appears anywhere.
4. **Given** a room admin, **When** they choose *Preview as bidder group* for group A, **Then** the room home shows exactly what a visitor of group A would see, and nothing is recorded as visitor activity.
5. **Given** a room that already has the maximum number of bidder groups, **When** an admin adds another, **Then** the request is refused.
6. **Given** a room editor or viewer, **When** they try to create a group or change grants, **Then** the request is refused.

---

### User Story 3 - A visitor signs in by email code and accepts the NDA (Priority: P1)

An invited external person clicks **Join room** in the invitation email, enters their email address, receives a 6-digit code, enters it, and accepts the NDA. Only then do they reach the room home with their group's folders, the room index and the bid deadline.

**Why this priority**: Visitors have no account; this is the only way in, and it is the gate that makes every later view attributable to one person under an NDA.

**Independent Test**: Invite an address, complete sign-in and NDA with the emailed code, and reach the room home; repeat with a non-invited address and confirm the same on-screen message, no email and no access.

**Acceptance Scenarios**:

1. **Given** an invited address in an open room, **When** the visitor enters the address and then the correct code within 10 minutes, **Then** they are shown the NDA, and after accepting it they reach the room home.
2. **Given** an address that is not invited, **When** it is entered, **Then** the page shows the same *Check your inbox* message, no email is sent, and nothing in the page's behaviour distinguishes it from an invited address.
3. **Given** a code that was already used or is older than 10 minutes, **When** it is entered, **Then** sign-in fails.
4. **Given** 5 wrong codes for one address, **When** a sixth attempt is made within 15 minutes, **Then** it fails even with the correct code.
5. **Given** a signed-in visitor who has not accepted the current NDA version, **When** they request any document, page, list, search result or index, **Then** they get nothing but the NDA.
6. **Given** a visitor who accepted NDA version 1, **When** the deal team publishes version 2, **Then** the visitor must accept version 2 before seeing anything further, including in a session that is already running.
7. **Given** a room in *Draft* or *Closed*, **When** a visitor tries to sign in, **Then** they cannot enter and see a neutral *not open* or *Room closed* page.

---

### User Story 4 - Read and download documents with a personal watermark (Priority: P1)

A visitor opens a document in the room viewer. Each page is an image carrying a diagonal watermark with their own email address, their bidder group's name and the date and time. With a Download grant they can download the document, which arrives as a PDF with the same watermark on every page. With a View grant there is no way to obtain the document other than through the viewer.

**Why this priority**: Traceable views are the reason customers pay vendors today: if a page appears in the press, the seller must know whose it was.

**Independent Test**: Two visitors of different groups open the same document; each sees only their own watermark on every page. A visitor with a View grant cannot obtain the file by any route; a visitor with a Download grant receives a watermarked PDF.

**Acceptance Scenarios**:

1. **Given** a visitor with a View or Download grant, **When** they open a PDF, Office document or image, **Then** every page shown carries their own email address, group name and the current date and time.
2. **Given** two visitors who open the same document one after the other, **When** the second views a page, **Then** it carries the second visitor's watermark and never the first's.
3. **Given** a visitor with a View grant, **When** they try to download the document through the room or through any other public file access offered by the server, **Then** they are refused.
4. **Given** a visitor with a Download grant, **When** they download a PDF or Office document, **Then** they receive a PDF with their watermark on each page; **When** they download another file type, **Then** they receive the original.
5. **Given** a file type the viewer cannot show, **When** a visitor opens it, **Then** they see a file card, with a download button only if they hold a Download grant.
6. **Given** a 300-page document, **When** a visitor opens it, **Then** the first page appears within 2 seconds in 95% of cases.
7. **Given** the room viewer, **When** a visitor tries to select text or use the browser's print dialog, **Then** both are disabled.

---

### User Story 5 - A bidder lead runs their own team (Priority: P2)

A bidder lead opens *My team*, invites colleagues and advisers by email, makes a colleague a second lead or turns a lead back into a member, and removes people, all without contacting the deal team. Room admins see every participant, and who invited them, on the *Participants* tab.

**Why this priority**: Bidders bring in advisers constantly; without self-service every addition is a ticket for the deal team. It builds on stories 2 and 3.

**Independent Test**: A lead invites a person, who signs in and sees the lead's group's folders; the lead cannot see or affect any participant of another group, whatever they ask for.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address, **Then** that person joins the lead's own group as a member and receives the same invitation email the deal team would send.
2. **Given** a bidder lead, **When** they ask to list, invite into, change or remove participants of any other group, however the request is formed, **Then** the request is refused and reveals nothing about that group or whether it exists.
3. **Given** a bidder member, **When** they try any *My team* action, **Then** it is refused.
4. **Given** a group that has reached its participant limit, **When** a lead or admin invites another person, **Then** the request is refused.
5. **Given** a lead who invites an address that already belongs to another group of the room, **When** the invitation is submitted, **Then** the lead sees the same result as for any new invitation, the person is not added or emailed, and room admins are told about the conflict.
6. **Given** a group with one lead, **When** that lead tries to remove or demote themselves, **Then** the request is refused.
7. **Given** a room admin, **When** they open *Participants*, **Then** they see all participants of all groups with role, inviter and NDA status.

---

### User Story 6 - Cite documents by index number (Priority: P2)

Every folder and document in the room has an index number from its position (4.2.7 is the seventh document of the second subfolder of folder 4). Editors reorder; numbers follow. Everyone in the room can download the room index as PDF or XLSX from the room header, limited to what they are allowed to see.

**Why this priority**: Index numbers are how bidders, lawyers and the deal team refer to documents in emails and bid letters; it is standard in every vendor room.

**Independent Test**: Reorder two documents as editor and see their numbers swap; download the index as a visitor and find only granted documents, with the same numbers the deal team sees.

**Acceptance Scenarios**:

1. **Given** a room, **When** anyone views a folder or document, **Then** it shows its index number, and the number is the same for every person who can see it.
2. **Given** an editor, **When** they reorder items in a folder, **Then** the numbers follow the new order and the index is regenerated.
3. **Given** a visitor, **When** they download the index, **Then** it lists index number, path, size and upload date for documents granted to their group only.
4. **Given** a deal-team member, **When** they download the index, **Then** it lists every document in the room.
5. **Given** a viewer or a visitor, **When** they try to reorder, **Then** the request is refused.

---

### User Story 7 - Follow activity (Priority: P2)

The deal team opens **Activity** and sees, per bidder group and per visitor, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and exports them as CSV. Visitors see no activity at all.

**Why this priority**: Knowing which bidder is seriously studying which documents is a main reason to run a room, and the record is the counterpart of the watermark.

**Independent Test**: A visitor signs in, accepts the NDA, views three pages and downloads one document; the deal team sees each event attributed to that person and the CSV contains the same rows.

**Acceptance Scenarios**:

1. **Given** visitor actions in a room, **When** a deal-team member opens Activity, **Then** each sign-in, NDA acceptance (time, address, NDA version), document and page view with time spent, and download appears, attributed to one visitor and their group.
2. **Given** the Activity page, **When** a deal-team member exports, **Then** they receive a CSV with the same events.
3. **Given** a visitor (lead or member), **When** they look for or request activity data, their own group's included, **Then** none is available.
4. **Given** an account that is not on the room's deal team, **When** it looks at activity anywhere in the product, **Then** room events are not shown.

---

### User Story 8 - Close, reopen and delete a room (Priority: P2)

At the bid deadline the room closes by itself and visitors see a *Room closed* page. Room admins can close it earlier, reopen it for a final round, and delete it; deleting keeps the folder and its files.

**Why this priority**: A deal process has a hard end; access after the deadline is a compliance problem for the seller.

**Independent Test**: Set a deadline a few minutes ahead with a visitor signed in; at the deadline the visitor's next request shows *Room closed*. Reopen, sign in again, then delete the room and confirm the folder is intact and the room link is dead.

**Acceptance Scenarios**:

1. **Given** an open room with a deadline, **When** the deadline passes, **Then** no visitor request made after that moment is served, including in sessions that were running, and visitors see *Room closed*.
2. **Given** a draft room with an opening date, **When** that date arrives, **Then** the room is open and pending invitations are sent.
3. **Given** a closed room, **When** a room admin reopens it with a new deadline, **Then** invited visitors can sign in again.
4. **Given** a room, **When** a room admin deletes it, **Then** the folder and files remain, and the room, its groups, grants, participants and visitor sessions are gone and its link no longer works.
5. **Given** a room, **When** a participant or a whole bidder group is removed, **Then** their very next request is refused.

---

### User Story 9 - Send room activity to the deal CRM (Priority: P3)

On the *Integrations* tab a room admin enters a webhook address and an optional shared secret. Room events are then delivered to that address as they happen. **Send test event** delivers a sample event and shows the outcome so field mappings can be fixed on the spot.

**Why this priority**: Important for design partners whose deal CRM is the system of record, but the room is fully usable without it.

**Independent Test**: Configure an address pointing at a test receiver, send a test event, then perform a sign-in and a document view and see both events arrive, signed with the shared secret.

**Acceptance Scenarios**:

1. **Given** a configured webhook, **When** a visitor signs in, accepts the NDA, views or downloads a document, or the room closes, **Then** an event with room, bidder group, visitor email, document index number and time is delivered.
2. **Given** a shared secret, **When** an event is delivered, **Then** it carries a signature the receiver can verify with that secret.
3. **Given** a delivery that fails, **When** retries are due, **Then** it is retried 3 times over 30 minutes and then recorded as failed for room admins to see.
4. **Given** an address on a private or internal network that the instance admin has not approved, **When** a room admin saves it or sends a test event, **Then** it is refused and nothing is sent to it.
5. **Given** an approved or public address, **When** a room admin sends a test event, **Then** they see the status returned and a short excerpt of the response.
6. **Given** a room editor, viewer or any visitor, **When** they try to see or change the integration, **Then** the request is refused.

---

### User Story 10 - Instance administration (Priority: P3)

The instance admin enables Data Rooms and, under *Administration → Data rooms*, sets who may create rooms, the default watermark template, the participant limit per bidder group, the maximum number of bidder groups per room, the sender name for code emails, and the internal webhook destinations that rooms may use. The section can be delegated to groups.

**Why this priority**: Defaults work out of the box; configuration is needed for rollout at scale, not for the first room.

**Independent Test**: Restrict room creation to one group and confirm a user outside it cannot create a room; change the participant limit and confirm new groups use it; find each change in the admin audit log.

**Acceptance Scenarios**:

1. **Given** a fresh installation, **When** the feature has not been enabled, **Then** no data room function is available to anyone.
2. **Given** *Who can create data rooms* limited to a group, **When** a user outside it tries to create a room, **Then** they are refused.
3. **Given** a group that holds the delegated *Data rooms* section, **When** a member opens Administration, **Then** they can change these settings and no others.
4. **Given** any change to these settings, **When** it is saved, **Then** the admin audit log records who changed what.

---

### Edge Cases

- **Room owner loses the folder**: the share through which the owner reached the folder is withdrawn, loses its sharing right, or the owner's account is disabled or deleted. Visitor access stops at once; see FR-008.
- **Folder deleted, or moved into or under another room**: the room closes and room admins are notified; restoring the folder from the trash lets an admin reopen it.
- **Document moved out of a granted folder** into one not granted to a group: it disappears for that group immediately, including pages they had open.
- **Document replaced by a new version** while a visitor reads it: subsequent pages come from the new version; no page of an old version is served after the change.
- **Grant lowered from Download to View** during a session: the next download is refused.
- **Granted subfolder under a parent that is not granted**: the visitor sees the names of the parent folders on the path to it and nothing else inside them.
- **Gaps in index numbers**: a visitor who sees 4.2.7 but not 4.2.1 to 4.2.6 can infer that other items exist. Names, counts of groups and contents are never shown; this is accepted so that numbers stay citable across all parties (see Assumptions).
- **Same address in several rooms**: sign-in, code and session are per room; signing in to one room gives nothing in another.
- **Someone locks a bidder out** by entering wrong codes for their address: the pause is 15 minutes and applies equally to non-invited addresses, so it reveals nothing; room admins see repeated failed sign-ins in Activity.
- **Repeated code requests** for one address: only the newest code is valid, and requests per address are limited so an invited person's inbox cannot be flooded.
- **Sign-in link opened by someone uninvited**: they see a neutral sign-in page without the room's name, deadline or any hint of its content.
- **Watermark template without the visitor's identity**: refused when saved.
- **Document that cannot be rendered** (damaged, password-protected, too large): the visitor sees the file card and an explanation; with a Download grant the original is not offered in place of the watermarked PDF for PDF and Office types.
- **Encrypted folders** whose content the server cannot read: cannot be turned into a room.
- **Bidder group removed** while its members are signed in: their next request is refused; its activity history stays visible to the deal team.
- **Deal-team member removed**: they lose the room immediately; if they were owner, ownership must have been handed over first.
- **Webhook endpoint slow, redirecting or returning a huge response**: delivery times out, redirects are not followed, and only a short excerpt is shown for the test event.

## Requirements *(mandatory)*

References such as (PRD FR-7) point to the source requirement in the PRD.

### Functional Requirements

**Rooms**

- **FR-001**: Users MUST be able to turn a folder into a data room in place, without copying or moving files: their own folders, folders shared with them, and team folders. (PRD FR-1)
- **FR-002**: Room creation MUST be allowed only when all of the following hold, checked by the service before the room is created: the user belongs to a group selected under *Who can create data rooms*; the user is the folder's owner or holds the right to share that folder onward; and the instance's sharing rules allow that user to share with people outside the instance. Where a condition fails, the action MUST NOT be offered and a direct request MUST be refused.
- **FR-003**: A room MUST never expose to anyone more than the room owner is able to read and share in that folder themselves.
- **FR-004**: A folder MUST belong to at most one room, and a room MUST NOT be created inside, or around, another room. (PRD FR-2)
- **FR-005**: The folder's owner and anyone who administers sharing of that folder MUST be able to see that it is a data room and who opened it, and MUST be able to end the room, as they can for any other share of their folder.
- **FR-006**: A room MUST have a name, an NDA text with a version, an optional opening date, an optional bid deadline and a watermark template, all editable by room admins.
- **FR-007**: A room MUST be in one of three states: *Draft* (visible to the deal team only), *Open*, or *Closed*. It opens manually or on its opening date and closes manually or at its bid deadline. Room admins MUST be able to reopen a closed room. (PRD FR-3)
- **FR-008**: A room's validity MUST follow its owner's standing in the folder. If the owner can no longer read or share the folder, or the owner's account is disabled or removed, visitor access MUST stop immediately and stay stopped until a room admin who satisfies FR-002 for that folder takes over ownership. Room admins MUST be notified. Other deal-team members leaving MUST NOT affect the room.
- **FR-009**: Room admins MUST be able to add and remove internal accounts on the deal team as admin, editor or viewer. The owner MUST be able to hand over ownership to another room admin who satisfies FR-002; only the owner (or, under FR-008, an eligible admin) may change ownership. The owner cannot be removed or demoted by other admins. (PRD FR-4)
- **FR-010**: Deal-team roles MUST govern the room only. Deal-team members can read the room's documents through the room; changing, moving, renaming or deleting files MUST continue to depend on each member's own file permissions for the folder.
- **FR-011**: Deleting a room MUST leave the folder and its files untouched and MUST remove the room, its bidder groups, grants, participants, sign-in codes, visitor sessions and stored renderings, and MUST make the room's link stop working. (PRD FR-5)
- **FR-012**: After the bid deadline, or once a room is closed, no visitor request MUST be served, regardless of any delay in the room's displayed state changing; visitors see a *Room closed* page.

**Bidder groups and grants**

- **FR-013**: A room MUST support up to the configured maximum number of bidder groups (default 50). Each group has a name, at least one lead once invited, and members. A group's name MUST be shown only to the deal team and to that group. (PRD FR-6)
- **FR-014**: Room admins MUST be able to set grants per folder and per bidder group at level *View* (room viewer only) or *Download* (viewer and download). A grant covers subfolders unless a subfolder has its own grant for that group. (PRD FR-7)
- **FR-015**: A grant MUST only refer to a folder inside the room and a bidder group of the same room; anything else MUST be refused.
- **FR-016**: Without a grant, a folder and everything in it MUST NOT exist for a bidder group: not in the folder tree, document list, search, index, viewer, download, thumbnails, error messages, or any other response. (PRD FR-7, FR-8)
- **FR-017**: The restrictions of a visitor's group (which folders, View or Download, watermarking, activity recording, NDA acceptance) MUST be enforced by the service on every way a visitor can reach room content, not by what a page displays. In particular, signing in to a room MUST NOT give a visitor access to the room folder through the ordinary public-link pages, file access or preview functions of the server, and the room's link MUST NOT work as an ordinary public link for anyone.
- **FR-018**: A visitor MUST NOT be able to learn, through content, identifiers, counts, numbering of groups or participants, messages or timing, who else is in the room, what other groups opened, or how many other groups there are. Identifiers shown to visitors MUST NOT reveal how many groups or participants exist. (PRD G3)
- **FR-019**: Room admins MUST be able to switch the room home to the view of a chosen bidder group (*Preview as bidder group*). Preview is available to room admins only, records no visitor activity, and any page shown carries the admin's own identity in the watermark. (PRD FR-9)
- **FR-020**: Changes to grants, groups and participants MUST take effect on the affected visitors' next request.

**Visitors and sign-in**

- **FR-021**: Visitors are identified by email address only and have no account. An address MUST belong to at most one bidder group per room; addresses are compared case-insensitively.
- **FR-022**: A visitor MUST sign in with their email address and a 6-digit code sent to it. A code is valid for 10 minutes, for one use, for one room and one address; requesting a new code invalidates earlier ones. Codes MUST be unpredictable and MUST NOT be recoverable from stored data. (PRD FR-10)
- **FR-023**: After 5 wrong codes for an address in a room, sign-in for that address MUST pause for 15 minutes. Sign-in and code requests MUST additionally be slowed for sources that fail repeatedly, and code emails per address MUST be limited. (PRD FR-10)
- **FR-024**: Only invited addresses of an open room receive a code. For any other address the page MUST show the same *Check your inbox* message and behave identically (wording, pauses, response time as far as practical), and nothing is sent. (PRD FR-11)
- **FR-025**: The sign-in, *not open* and *Room closed* pages MUST NOT show the room's name, deadline, NDA or any content to a person who has not signed in.
- **FR-026**: After sign-in and before anything else in the room, a visitor MUST accept the current NDA version. Acceptance is stored with time, address and NDA version. When the NDA changes, every visitor MUST accept the new version before their next request is served. (PRD FR-12)
- **FR-027**: A visitor session MUST end 12 hours after sign-in and is valid for one room only. Removing a participant or bidder group, closing or deleting the room, or the room being suspended under FR-008 MUST end access on the next request. (PRD FR-13)
- **FR-028**: Invitations MUST be sent by email with the room name and a *Join room* button. Invitations created while the room is a draft are sent when it opens.

**Bidder leads and My team**

- **FR-029**: The first person invited to a bidder group by the deal team is its lead unless the deal team chooses otherwise. Room admins MUST be able to invite, change the role of, move and remove participants in any group.
- **FR-030**: A bidder lead MUST be able to see the participants of their own group, invite people into it, change a member to lead and a lead to member, and remove people from it. Invitations from a lead look the same as those from the deal team. (PRD FR-14)
- **FR-031**: Everything a lead does MUST be confined to the lead's own bidder group by the service, which determines the group from the lead's sign-in and never from what the request names. Requests that name another group or a participant of another group MUST be refused in the same way as requests for something that does not exist. Leads MUST NOT be able to move participants between groups.
- **FR-032**: Bidder members MUST NOT be able to see or use any team management function beyond seeing who is in their own group.
- **FR-033**: A bidder group that has participants MUST always keep at least one lead; a lead cannot remove or demote themselves when they are the only lead.
- **FR-034**: When a lead invites an address that already belongs to another group of the room, the lead MUST see the same outcome as for any other new invitation; the person is neither added nor emailed, and room admins are notified of the conflict.
- **FR-035**: A bidder group MUST have at most the configured number of participants, pending invitations included (instance default 25). (PRD FR-16)
- **FR-036**: Room admins MUST see every participant of the room on the *Participants* tab with group, role, who invited them, and NDA status. (PRD FR-15)

**Viewer, downloads and watermarks**

- **FR-037**: Documents MUST open in the room viewer as page images produced on the server. PDF, Office documents and images are supported; other types show a file card and, with a Download grant, a download button. (PRD FR-17)
- **FR-038**: Every page image delivered to a visitor MUST carry a diagonal watermark with that visitor's email address, their bidder group's name, and the date and time of viewing including the time zone. (PRD FR-18)
- **FR-039**: A page MUST never be delivered to a person with someone else's watermark or with no watermark. Whatever is kept to make repeat viewing fast MUST NOT be reachable by visitors other than as their own watermarked page, MUST only be served after the requester's right to that document has been checked for that request, and MUST be discarded when the document changes, leaves the room, or the room is deleted.
- **FR-040**: Room admins MUST be able to change the watermark text template with the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`. A template MUST contain `{email}`; one without it is refused. (PRD FR-18)
- **FR-041**: With a Download grant, PDF and Office documents MUST download as a PDF watermarked on every page for the downloading visitor; other file types download as the original. With a View grant, no download of the document in any form other than viewer pages MUST be possible. (PRD FR-19)
- **FR-042**: Text selection and the browser's print dialog MUST be disabled in the room viewer. This is a deterrent; protection rests on FR-038 to FR-041. (PRD FR-20)
- **FR-043**: The first page of a document of up to 300 pages MUST be shown within 2 seconds for 95% of openings, for the first and for later readers. (PRD G6)
- **FR-044**: A request for a page or download MUST be refused unless the document is inside the room named in the request, the requester's session belongs to that room, and the requester's group holds a grant covering it at the needed level.

**Room index**

- **FR-045**: Every folder and document in the room MUST have an index number from its position, identical for everyone who can see it. Room admins and editors can reorder items; numbers follow. (PRD FR-21)
- **FR-046**: The room index (index number, path, size and upload date per document) MUST be kept current with every change and be downloadable as PDF or XLSX from the room header by everyone in the room. The deal team's index lists every document; a visitor's index MUST list only documents granted to their group, with unchanged numbers. (PRD FR-22)

**Activity**

- **FR-047**: The system MUST record sign-ins, failed sign-in pauses, NDA acceptances, document and page views with time spent, downloads (documents and index), and room closing, each attributable to one person. (PRD FR-23)
- **FR-048**: Deal-team members (admin, editor, viewer) MUST be able to see activity per visitor and per bidder group and export it as CSV. Exported files MUST be safe to open in spreadsheet programs: values supplied by visitors or other users are not interpreted as formulas. (PRD FR-23)
- **FR-049**: Visitors MUST NOT see any activity, their own group's included. Room activity MUST NOT appear to accounts outside the room's deal team. (PRD FR-24)
- **FR-050**: Time spent reported from a visitor's browser MUST be treated as indicative and bounded to plausible values.

**Activity webhook**

- **FR-051**: Room admins MUST be able to set one webhook address and an optional shared secret per room. Events sent: visitor signed in, NDA accepted, document viewed, document downloaded, room closed, each with room, bidder group, visitor email, document index number and time. With a secret, each delivery carries a signature the receiver can verify.
- **FR-052**: Failed deliveries MUST be retried 3 times over 30 minutes; final failures are visible to room admins. Delivery MUST NOT delay or block visitors.
- **FR-053**: A webhook address on a private, internal or local network MUST be accepted only if the instance admin has approved that destination for data rooms. Unapproved internal destinations MUST be refused when saved and again at each delivery. Redirects MUST NOT be followed.
- **FR-054**: Public destinations MUST use an encrypted connection. Unencrypted addresses are accepted only for destinations the instance admin has approved under FR-053.
- **FR-055**: *Send test event* MUST send a sample event under the same rules as real events and show the room admin the returned status and a short, size-limited excerpt of the response displayed as plain text.
- **FR-056**: The shared secret MUST NOT be shown again after it is saved, to anyone. Only room admins can see or change the webhook address.

**Administration and audit**

- **FR-057**: The feature MUST ship disabled until an instance admin enables it.
- **FR-058**: Instance admins, and groups given the delegated *Data rooms* section, MUST be able to set: who can create data rooms (groups; default all accounts), default watermark template, default participants per bidder group (25), maximum bidder groups per room (50), code email sender name, and approved internal webhook destinations (default none).
- **FR-059**: The admin audit log MUST record: changes to these settings; room created, deleted, opened, closed, suspended, ownership changed; deal-team changes; bidder group created or deleted; grants changed; participant invited, role changed or removed, with who did it; webhook address changed.
- **FR-060**: Every action MUST be permitted only to the roles in the table below, checked by the service before the action is carried out.

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, open/close, delete, deal team | ✔ | | | | |
| Bidder groups and grants, preview as group | ✔ | | | | |
| Edit index order | ✔ | ✔ | | | |
| Participants: invite, change role, remove | ✔ (all groups) | | | ✔ (own group only) | |
| See activity | ✔ | ✔ | ✔ | | |
| Integrations (webhook) | ✔ | | | | |
| Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
| Download | ✔ | ✔ | ✔ | ✔ (Download grant) | ✔ (Download grant) |
| Download the room index | ✔ (full) | ✔ (full) | ✔ (full) | ✔ (granted part) | ✔ (granted part) |

### Key Entities *(include if feature involves data)*

- **Room**: a data room on exactly one folder. Has an owner, name, state (Draft, Open, Closed), opening date, bid deadline, NDA text and version, watermark template, and optionally a webhook address and secret.
- **Deal-team member**: an internal account with a role in one room (admin, editor, viewer). The owner is always an admin.
- **Bidder group**: a named group of external people in one room, with a participant limit.
- **Grant**: says that one bidder group may see one folder of the room at level View or Download.
- **Participant (visitor)**: an email address in one bidder group, with role lead or member, who invited them, and the NDA version and time they accepted.
- **Sign-in code**: a short-lived, single-use code for one participant.
- **Visitor session**: a time-limited sign-in of one participant to one room.
- **Index entry**: the position and resulting number of a folder or document in the room.
- **Activity event**: something a person did in a room (sign-in, NDA acceptance, view of a page with time spent, download, closing), with time and, where relevant, document and page.
- **Instance settings**: creator groups, default watermark template, limits, sender name, approved internal webhook destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing folder into a draft room, with name, deadline and NDA, in under 2 minutes, with zero files copied.
- **SC-002**: In testing across every way a visitor can reach content (tree, list, search, index, viewer, download, and the server's ordinary public file access), visitors obtain 0 documents, names or thumbnails outside their group's grants.
- **SC-003**: In testing, visitors of one bidder group find 0 indications of another group's existence, name, members, size or activity.
- **SC-004**: 100% of pages and downloaded PDFs delivered to a visitor carry that visitor's own identity; 0 carry another person's or none.
- **SC-005**: 100% of visitor sign-ins, NDA acceptances, page views and downloads appear in Activity attributed to one person, within 1 minute.
- **SC-006**: The first page of a 300-page document appears in under 2 seconds for 95% of openings.
- **SC-007**: A bidder lead adds a new team member, who then reaches the room home, without any action by the deal team, in under 3 minutes excluding email delivery.
- **SC-008**: 0 visitor requests are served after a room's bid deadline.
- **SC-009**: A person who is not invited cannot tell from the sign-in page whether a given address is invited.
- **SC-010**: 99% of room events reach a reachable webhook endpoint within 5 minutes.
- **SC-011**: A user without the right to share a folder cannot make any of its content reachable by an external person through this feature (0 cases in testing).
- **SC-012**: Within two release cycles, deals lost or delayed for lack of a data room fall by half against the 2026 baseline (27 of 88), and support tickets about watermarks, download tracking and per-bidder links fall by half (baseline 141).

## Assumptions

### Decisions that differ from, or tighten, the PRD

Nobody was available for questions, so the following were decided here. Each is a point where the PRD's design section, read literally, would contradict its own goals G2 to G4 or existing sharing rules. They should be confirmed with the PRD author and engineering lead before planning.

- **Who may open a room (PRD FR-1, 8.2)**: the PRD lets any user who can open a folder make it a room and has the room's link created in the folder owner's name. That would let someone who received a folder without the right to share it onward publish it to external people, with the owner appearing as the sharer. The spec requires the right to share onward and compliance with the instance's sharing rules (FR-002, FR-003), gives the folder owner visibility and control (FR-005), and ties the room to its owner's standing (FR-008). The PRD's aim that a room survives its opener leaving is met by ownership handover rather than by acting in the folder owner's name. How the link is attributed is left to planning, within these requirements.
- **Visitor access through ordinary public-link functions (PRD 8.2)**: the PRD marks the visitor's session as authenticated for the room's link so that the public page, previews and public file access work, with download not hidden. Those functions know nothing about bidder groups, View versus Download, watermarks or activity, so any signed-in visitor could fetch every original in the room. FR-017 requires all of these rules on every route; reusing existing building blocks is fine only where that holds.
- **Reuse of rendered pages (PRD 8.3)**: the PRD draws the watermark and then keeps pages for reuse by everyone who opens the document. Read literally, the second reader would get the first reader's watermark. FR-039 requires a per-person watermark on every delivery; what is reused must be the un-watermarked rendering, kept out of visitors' reach. The speed target (FR-043) is unchanged.
- **Room index for everyone (PRD FR-22)**: the PRD's index lists every document in the room and is downloadable by all. That would hand bidders the names of folders they were not granted, including other bidders' names in bidder-specific folders. Visitors get the granted part only (FR-046).
- **Participant management by leads (PRD 9.1)**: the PRD has the lead's page supply the bidder group in the request. FR-031 requires the service to confine a lead to their own group whatever the request names, and FR-018 requires that identifiers shown to visitors do not reveal counts of groups or participants (the PRD's sequential numbers would).
- **Webhook to internal addresses and test response (PRD 8.4, 9.2)**: the PRD allows any room admin, by default any account, to send requests to internal hosts and read the response. That turns the feature into a way to probe the company network. Internal destinations need instance-admin approval (FR-053), redirects are not followed, and the test shows status plus a short excerpt (FR-055). On-premises CRMs remain supported once approved.
- **Unencrypted webhook addresses (PRD 9.2)**: events carry visitors' email addresses and reading behaviour, so unencrypted delivery is limited to approved internal destinations (FR-054).
- **Closing at the deadline (PRD 8.5)**: the PRD closes rooms by a check every 5 minutes; FR-012 requires that nothing is served after the deadline itself.
- **Watermark template (PRD FR-18)**: `{email}` is mandatory so that G4 cannot be configured away (FR-040).
- **Ownership handover (PRD FR-4)**: read as "the owner hands over", not "any admin may take ownership" (FR-009).
- **Sign-in page**: shows no room name before sign-in, since room names usually name the deal (FR-025).

### Open questions from the PRD, as decided

- Page counts in the index: not included in this release.
- Bid deadline time zone: the room owner's, as today; the deadline is always displayed with its time zone, to visitors in their own local time as well.
- "Last chance" reminder email 24 hours before close: not in this release.
- XLSX export of activity: not in this release; CSV only.

### Other assumptions

- The bid deadline is optional; a room without one closes only manually.
- There is no "no access" grant level; a group's access to a subfolder is withheld by not granting its parent.
- Index numbers are the same for all parties so they can be cited; gaps visible to a bidder are accepted (see Edge Cases). Deal teams who need to hide the number of bidder-specific folders can check the result with *Preview as bidder group*.
- Downloads of non-PDF, non-Office files are unwatermarked originals, as the PRD states; they are recorded per person.
- Deal-team members are internal accounts on the same instance; they do not sign in by code and are not subject to the NDA step.
- Deleting a room deletes its activity record; room admins are offered the CSV export first. Admin audit log entries remain under the instance's retention rules.
- Activity and participant data are personal data of external people; they are kept for the life of the room and fall under the instance's existing data protection processes.
- Email delivery on the instance is configured and working; delivery time is outside the feature's time targets.
- The instance can already preview PDF and Office documents; where it cannot, those types behave as unsupported types.
- Out of scope for this release, as in the PRD: Q&A between bidders and the deal team, redaction, automatic classification or index ordering, federated sign-in for bidders, uploads by visitors, and any change to ordinary public link sharing.
- Design-partner beta is planned for 4 February 2027 and feature freeze for 18 February 2027.
