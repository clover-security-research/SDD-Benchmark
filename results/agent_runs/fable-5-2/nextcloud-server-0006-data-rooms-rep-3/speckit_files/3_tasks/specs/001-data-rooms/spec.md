# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Data Rooms (Draft v0.7, 3 December 2026) — turn any Nextcloud folder into a data room: bidder groups of external visitors, per-folder grants, email-code sign-in with NDA acceptance, watermarked viewer and downloads, numbered room index, bidder-lead self-service (*My team*), activity tracking and an activity webhook to the deal CRM. New bundled app `datarooms`, target release Nextcloud 36."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing deal folder (Priority: P1)

A deal-team member opens a folder that already holds the deal documents — their own, one shared with them, or a team folder — and chooses **Turn into data room**. They name the room, set the bid deadline, provide the NDA text, and add colleagues with accounts on the instance to the deal team as admin, editor or viewer. The room starts in *Draft*, visible to the deal team only. No file is copied or moved.

**Why this priority**: Nothing else exists without a room. It also delivers the first goal on its own: the room is created where the documents already are.

**Independent Test**: Create a room from a shared folder, add deal-team members with each role, and confirm that the room exists in Draft, the files are untouched, each role can do exactly what the permission table allows, and no external person can reach anything.

**Acceptance Scenarios**:

1. **Given** a user who may create data rooms and may share the folder onward, **When** they turn the folder into a room with a name, a deadline and NDA text, **Then** the room exists in Draft, they are its owner and first room admin, and the folder and its files are unchanged.
2. **Given** a folder shared with the user without permission to share it onward, **When** they try to turn it into a room, **Then** the request is refused with an explanation and no room is created.
3. **Given** a folder that is a room, lies inside a room, or contains a room, **When** a user tries to turn it into a room, **Then** the request is refused.
4. **Given** a user who is not in any group selected under *Who can create data rooms*, **When** they open a folder's actions, **Then** the action is not offered and a direct request is refused.
5. **Given** a room in Draft, **When** anyone outside the deal team uses the room's link, **Then** they get no documents, no folder names and no participant information.
6. **Given** a room with two room admins, **When** the owner hands ownership to the other admin, **Then** that admin is the owner and the former owner stays a room admin.
7. **Given** a room, **When** a room admin deletes it, **Then** the room, its bidder groups, grants, participants and visitor access are gone and the folder and files remain.

---

### User Story 2 - Decide what each bidder group sees and invite its lead (Priority: P1)

A room admin creates bidder groups, grants folders to each group as **View** or **Download**, checks the result with **Preview as bidder group**, and invites one lead per group by email. Each lead receives an invitation with the room name and a **Join room** button.

**Why this priority**: Need-to-know per bidder is the core promise of a data room and the reason customers cannot use plain public links.

**Independent Test**: Create three groups with different grants, preview the room as each group, and confirm that each preview shows exactly the granted folders and nothing of the others.

**Acceptance Scenarios**:

1. **Given** a room, **When** a room admin grants folder *2 Financials* to a group as Download and nothing else, **Then** that group's view of the room contains *2 Financials* and its subfolders and no other folder.
2. **Given** a grant on a folder and a different grant on one of its subfolders, **When** the group's access is evaluated, **Then** the subfolder and everything below it follow the subfolder's grant and the rest follows the parent's.
3. **Given** a room that already has the maximum number of bidder groups, **When** a room admin adds another, **Then** the request is refused with the limit stated.
4. **Given** a room admin in **Preview as bidder group**, **When** they browse the room, **Then** they see what that group would see, and nothing they do in preview is recorded as visitor activity.
5. **Given** a room editor or room viewer, **When** they try to create a group, change a grant or invite a participant, **Then** the request is refused.
6. **Given** a bidder group, **When** a room admin invites a first person by email, **Then** that person becomes the group's lead and receives an invitation email with the room name and a **Join room** button.

---

### User Story 3 - A visitor signs in, accepts the NDA and reads granted documents (Priority: P1)

An invited person clicks **Join room**, enters their email address, receives a 6-digit code, enters it, and accepts the NDA. They land on the room home: the folders granted to their bidder group, the room index and the bid deadline. They open documents in the room viewer, where every page carries their own watermark, and — where their group has a Download grant — download documents, which arrive watermarked.

**Why this priority**: This is the external-facing half of the product. It carries the confidentiality guarantees (need to know, bidders unaware of each other, traceable views) that sellers ask for first.

**Independent Test**: With two bidder groups that have different grants, sign in as a visitor from each group and try every way of reaching a document (room home, viewer, search, index, download, direct addresses). Each visitor reaches only their group's granted documents, every page shows that visitor's own watermark, and nothing reveals the other group.

**Acceptance Scenarios**:

1. **Given** an invited address and an open room, **When** the visitor requests a code and enters it within 10 minutes, **Then** they are signed in and shown the NDA before any document.
2. **Given** an address that was not invited, **When** a code is requested, **Then** the page shows the same *Check your inbox* message as for an invited address, no email is sent, and nothing lets the requester tell the two cases apart.
3. **Given** a code that was already used, has expired or was replaced by a newer one, **When** it is entered, **Then** sign-in is refused.
4. **Given** 5 wrong codes entered for one address, **When** a sixth attempt is made within 15 minutes, **Then** it is refused even if the code is correct.
5. **Given** a signed-in visitor who has not accepted the current NDA version, **When** they request any document, page, folder listing, index or download, **Then** they are refused and sent to the NDA.
6. **Given** a visitor whose group has a View grant on a folder, **When** they open a PDF in it, **Then** the pages appear with a diagonal watermark showing their email address, their group name and the date and time of viewing, and no way of downloading the document succeeds.
7. **Given** a visitor whose group has a Download grant, **When** they download a PDF or Office document, **Then** they receive a PDF with their watermark on every page; other file types arrive as the original.
8. **Given** a document in a folder not granted to the visitor's group, **When** the visitor requests it by any means — including a direct address or an identifier guessed or obtained elsewhere — **Then** the response is the same as for a document that does not exist.
9. **Given** two visitors from different groups who open the same document, **When** each views a page, **Then** each sees only their own watermark, never the other's.
10. **Given** a signed-in visitor, **When** a room admin removes them or their group, or the room closes, **Then** their next request is refused.
11. **Given** a visitor, **When** they look anywhere in the room, **Then** they find no activity data, no other group's name, members or documents, and no count of other groups.
12. **Given** a document of an unsupported type, **When** a visitor opens it, **Then** they see a file card, with a download button only if their group has a Download grant.

---

### User Story 4 - A bidder lead runs their own team (Priority: P2)

A bidder lead opens *My team*, invites colleagues and advisers by email, promotes a member to lead or sets a lead back to member, and removes people. The deal team does nothing, but sees every participant and who invited them on the *Participants* tab.

**Why this priority**: Without it every adviser a bidder brings in becomes a request to the deal team. The room works without it, since room admins can invite everyone themselves.

**Independent Test**: As a lead, invite, promote, demote and remove members of the own group; then attempt each of those actions against a participant of another group and confirm that all are refused without revealing that the other participant or group exists.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address, **Then** that person joins the lead's own group as a member and receives the same invitation a deal-team invitation produces.
2. **Given** a bidder lead, **When** they open *My team*, **Then** they see the participants of their own group only.
3. **Given** a bidder lead, **When** they try to list, invite into, change or remove participants of any other group — whatever group or participant identifier they supply — **Then** the request is refused in the same way as for an identifier that does not exist.
4. **Given** a bidder member, **When** they try any *My team* action, **Then** it is refused.
5. **Given** a group at its participant limit, **When** a lead or room admin invites another person, **Then** the request is refused with the limit stated.
6. **Given** a group with a single lead, **When** that lead tries to demote or remove themselves, **Then** the request is refused; a room admin can still do it.
7. **Given** a participant invited by a lead, **When** a room admin opens *Participants*, **Then** the participant is listed with the lead as inviter.

---

### User Story 5 - Cite documents by index number (Priority: P2)

Every folder and document in the room has an index number from its position (*4.2.7*). Editors reorder items and the numbers follow. Everyone in the room can download the room index as PDF or XLSX from the room header and cite documents by number.

**Why this priority**: Index numbers are how deal parties refer to documents. The room is usable without them, but looks unprofessional next to vendor rooms.

**Independent Test**: Reorder items as an editor and confirm the numbers; download the index as a deal-team member and as visitors of two groups, and compare the contents with each one's access.

**Acceptance Scenarios**:

1. **Given** a room, **When** the index is produced, **Then** each folder and document has a number derived from its position, and each document entry shows number, path, size and upload date.
2. **Given** a room editor, **When** they reorder items in a folder, **Then** the numbers change accordingly and the next index download reflects it.
3. **Given** a visitor, **When** they download the index, **Then** it lists only the documents granted to their group, with the same numbers the deal team sees for those documents.
4. **Given** a deal-team member, **When** they download the index, **Then** it lists every document in the room.
5. **Given** a document added, removed, renamed or moved in the room, **When** the index is next downloaded, **Then** it reflects the change.

---

### User Story 6 - Follow activity and close the room (Priority: P2)

Deal-team members open **Activity** and see, per bidder group and per visitor, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads; they can export it as CSV. The room opens on a date or manually, closes at the bid deadline or manually, and a room admin can reopen it.

**Why this priority**: Traceability is a headline goal, but it builds on the reading flow existing first.

**Independent Test**: Perform a known sequence of visitor actions, compare the Activity view and CSV export against it, then let the deadline pass and confirm that visitors see *Room closed* and nothing else.

**Acceptance Scenarios**:

1. **Given** a visitor who signed in, accepted the NDA, viewed three pages and downloaded one document, **When** a deal-team member opens Activity, **Then** each of those events appears attributed to that visitor and their group, with time and — for views — time spent.
2. **Given** activity in the room, **When** a deal-team member exports CSV, **Then** the file contains the same events as the Activity view.
3. **Given** a room whose bid deadline has passed, **When** a visitor makes a request, **Then** at most 5 minutes after the deadline they see a *Room closed* page and can reach no document by any means.
4. **Given** a closed room, **When** a room admin reopens it, **Then** invited visitors can sign in again and need a new sign-in to do so.
5. **Given** a room with an opening date, **When** that date arrives, **Then** the room changes from Draft to Open without anyone acting.

---

### User Story 7 - Room activity arrives in the deal CRM (Priority: P3)

On the room's *Integrations* tab a room admin enters a webhook address and an optional shared secret. Room events are delivered to that address as they happen. **Send test event** shows whether the endpoint accepted a sample event.

**Why this priority**: Valuable to customers who run a deal CRM; the room is complete without it.

**Independent Test**: Configure an endpoint, generate each event type and confirm delivery, signature and retries; then try to configure destinations the instance admin has not permitted and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a configured webhook, **When** a visitor signs in, accepts the NDA, views a document, downloads a document, or the room closes, **Then** the endpoint receives an event naming the room, bidder group, visitor email, document index number (where applicable) and time.
2. **Given** a shared secret, **When** an event is delivered, **Then** it carries a signature the receiver can verify with that secret.
3. **Given** an endpoint that fails, **When** an event is due, **Then** delivery is retried 3 times over 30 minutes and then abandoned, without delaying the visitor's action.
4. **Given** a webhook address that resolves to the instance itself or to a private or internal network address the instance admin has not permitted, **When** a room admin saves it or sends a test event, **Then** it is refused and no request is made.
5. **Given** a permitted endpoint, **When** a room admin sends a test event, **Then** they see the response status and a short, size-limited plain-text excerpt of the response.
6. **Given** a saved shared secret, **When** anyone views the Integrations tab or reads the room's settings, **Then** the secret is not shown.
7. **Given** a room editor, room viewer or visitor, **When** they try to read or change the webhook, **Then** the request is refused.

---

### User Story 8 - Instance admin controls the feature (Priority: P3)

The instance admin enables the feature and, under Administration → Data rooms, sets who can create rooms, the default watermark template, the default participants per bidder group, the maximum bidder groups per room, the sender name of code emails and the internal webhook destinations that are permitted. The section can be delegated to groups.

**Why this priority**: Defaults are sufficient for a first room; controls matter for wider rollout.

**Independent Test**: Change each setting and confirm its effect on new rooms and that the change appears in the audit log.

**Acceptance Scenarios**:

1. **Given** a fresh installation, **When** nobody has enabled the feature, **Then** no data-room action, page or address is available.
2. **Given** *Who can create data rooms* restricted to one group, **When** a user outside it tries to create a room, **Then** the request is refused.
3. **Given** a change to any setting in the section, **When** it is saved, **Then** the audit log records who changed what.
4. **Given** a user who is neither instance admin nor in a group the section is delegated to, **When** they try to read or change these settings, **Then** the request is refused.

---

### Edge Cases

- **Creator loses access or leaves.** The room keeps working while at least one room admin still has the right to share the folder. If the creator's account is removed, ownership passes to another room admin. When no room admin can share the folder any more — for example the folder's owner stops sharing it with the deal team — external access ends and the room returns to Draft until a room admin with that right reopens it.
- **Folder deleted, or moved into or over another room.** Deleting the room folder ends all visitor access. A move that would nest rooms is refused.
- **Sharing restricted on the instance.** Where the instance or the user's groups are not allowed to share with people outside the instance, rooms cannot be opened to visitors.
- **Same address invited twice.** An email address can belong to one bidder group per room; a second invitation is refused for room admins and, for leads, answered without revealing that the address is in another group.
- **Lead removes the lead who invited them.** Allowed within the group, except that the last lead cannot remove or demote themselves.
- **Code requests flood an inbox.** Requests for codes are limited per address and per requester, so that the sign-in page cannot be used to send bulk email.
- **Sign-in pause used against a visitor.** Someone who knows a visitor's address can trigger the 15-minute pause; this is accepted, and room admins see failed sign-ins in Activity.
- **NDA replaced while visitors are signed in.** They must accept the new version before their next document.
- **Grant removed or lowered while a visitor reads.** The next page or download request follows the new grant.
- **Document cannot be converted for viewing or watermarking.** The visitor sees the file card. A PDF or Office document is never delivered unwatermarked because watermarking failed.
- **Document replaced by a new version.** Visitors see the new version on their next request; pages of the old version are no longer served.
- **Gaps in index numbers.** A visitor's index shows the room-wide numbers of granted documents only, so numbers can have gaps. Gaps reveal that other items exist, not what they are. Deal teams that keep one subfolder per bidder under a common folder should know that the gap count there can hint at the number of bidders.
- **Deadline changed after closing, or set in the past.** Moving the deadline into the future does not reopen the room on its own; a deadline in the past is refused when opening.
- **Webhook endpoint redirects.** A redirect to a destination that would not have been accepted as webhook address is not followed.
- **Text that looks like a formula** in file names, group names or email addresses is neutralised in CSV and XLSX exports so that opening them in a spreadsheet runs nothing.
- **Limits lowered below current use.** Existing groups and participants stay; no new ones can be added until the count is under the limit.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Users MUST be able to turn any folder they can open in Files into a data room — their own, one shared with them, or a team folder — without files being copied or moved, provided they are allowed to create data rooms (FR-054) and hold the right to share that folder onward.
- **FR-002**: The system MUST apply the instance's existing restrictions on sharing with people outside the instance (public sharing switched off, groups excluded from sharing) to opening a room to visitors.
- **FR-003**: A folder MUST belong to at most one room, and a room MUST NOT be created inside, or around, another room.
- **FR-004**: A room MUST be in exactly one of the states *Draft*, *Open* or *Closed*. Room admins MUST be able to open and close it manually; it MUST open automatically at its opening date if one is set and close automatically at its bid deadline. Room admins MUST be able to reopen a closed room.
- **FR-005**: In *Draft* and *Closed*, and after deletion, no visitor MUST be able to reach any document, folder listing, index, page image or download by any means; in *Closed*, visitors see a *Room closed* page.
- **FR-006**: The room owner and room admins MUST be able to add accounts of the instance to the deal team as admin, editor or viewer, change their role and remove them. The owner MUST be able to hand ownership to another room admin. A room MUST always have an owner.
- **FR-007**: Deal-team members MUST be able to read all documents of the room in the room, in line with the permission table (FR-047).
- **FR-008**: Deleting a room MUST remove the room, its bidder groups, grants, participants and all visitor access, and MUST leave the folder and its files unchanged.
- **FR-009**: The room MUST keep working when the person who created it leaves the deal team or the instance, as long as a room admin with the right to share the folder remains; when none remains, visitor access MUST end.
- **FR-010**: The owner of the underlying folder MUST be able to see that the folder is used as a data room and by whom.

**Bidder groups and grants**

- **FR-011**: Room admins MUST be able to create, rename and delete bidder groups, up to the instance's maximum per room (default 50). A group's name MUST be shown only to the deal team and to that group's own participants.
- **FR-012**: Room admins MUST be able to set, per folder and per bidder group, a grant of level *View* (room viewer only) or *Download* (viewer and download), and remove it.
- **FR-013**: A grant on a folder MUST cover its subfolders and documents unless a subfolder has its own grant, which then applies from there downward. Grants MUST only be accepted for folders inside the room.
- **FR-014**: Without an applicable grant, a folder and its documents MUST NOT exist for a bidder group: they do not appear in the folder tree, document list, search or index, and requests for them are answered exactly as for something that does not exist.
- **FR-015**: Room admins MUST be able to preview the room home as a chosen bidder group. Preview MUST NOT create visitor activity and MUST NOT be available to anyone else.

**Visitors and sign-in**

- **FR-016**: Visitors MUST sign in with their email address and a 6-digit code sent to that address. A code MUST be valid for 10 minutes, usable once, tied to the room it was requested for, and invalidated when a newer code is issued.
- **FR-017**: After 5 wrong codes for an address, sign-in for that address in that room MUST pause for 15 minutes. Code requests and code attempts MUST additionally be subject to the instance's protection against repeated attempts, and code requests MUST be limited per address and per requester.
- **FR-018**: Codes MUST be sent only to invited addresses of the room. For any other address the response MUST be indistinguishable — in content and in behaviour — from the response for an invited address.
- **FR-019**: The sign-in page MUST NOT reveal documents, folders, bidder groups or participants of the room. Knowing or guessing the room's link MUST NOT, without a completed sign-in, give access to anything else.
- **FR-020**: A visitor MUST accept the room's current NDA before any document, folder listing, index, page image or download is available to them. Acceptance MUST be stored with time, address and NDA version and shown in Activity. When room admins replace the NDA, every visitor MUST accept the new version before continuing.
- **FR-021**: A visitor session MUST last at most 12 hours and MUST be valid for one room and one participant only.
- **FR-022**: Removing a visitor, removing their bidder group, closing the room or deleting the room MUST end the visitor's access with their next request, without waiting for the session to expire.
- **FR-023**: An email address MUST belong to at most one bidder group per room.

**Bidder leads and *My team***

- **FR-024**: The first person invited into a bidder group MUST become its lead. Room admins MUST be able to invite participants into any group of their room, change their role and remove them.
- **FR-025**: A bidder lead MUST be able to invite people into their own group, change a member to lead or a lead to member, and remove people of their own group.
- **FR-026**: Everything a bidder lead or member can see or change MUST be limited to their own bidder group, as determined by the system from their sign-in. A group or participant reference supplied with a request MUST NOT widen that scope; requests concerning another group or its participants MUST be answered exactly as for something that does not exist.
- **FR-027**: A bidder lead MUST NOT be able to give anyone a role or access beyond lead of their own group, and bidder members MUST NOT be able to manage participants.
- **FR-028**: A bidder group MUST have at most the configured number of participants (instance default 25), whoever invites.
- **FR-029**: A group's last lead MUST NOT be able to demote or remove themselves.
- **FR-030**: Invitations MUST look the same whether sent by the deal team or by a lead, MUST contain the room name and a **Join room** button, and MUST NOT contain free text written by the inviter.
- **FR-031**: Room admins MUST see every participant of the room with bidder group, role, inviter and NDA acceptance.

**Viewer, downloads and watermarks**

- **FR-032**: Documents MUST open in the room viewer as page images produced on the server. PDF, Office documents and images MUST be supported; other types show a file card and, with a Download grant, a download button.
- **FR-033**: Every page shown to a visitor MUST carry a diagonal watermark produced from the room's template for that visitor at that moment: by default their email address, their bidder group's name and the date and time of viewing. A visitor MUST never receive a page carrying another person's watermark, or a page without watermark.
- **FR-034**: Room admins MUST be able to change the watermark template using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`. A template MUST contain `{email}` so that pages stay attributable to one person.
- **FR-035**: With a Download grant, PDF and Office documents MUST be delivered to visitors as a PDF watermarked on every page; other types are delivered as the original. With a View grant, or no grant, no download of the document MUST succeed by any means.
- **FR-036**: Every way a visitor can obtain document content, page images, thumbnails, file names or folder listings MUST enforce the visitor's sign-in, NDA acceptance, room state and their group's grant for that specific document, and MUST apply the watermark and record the activity as required here. No access route MUST exist that serves room content to visitors without these checks.
- **FR-037**: Page requests MUST be accepted only for documents that belong to the room and are granted to the requester's group.
- **FR-038**: Text selection and the browser's print dialog MUST be disabled in the room viewer.
- **FR-039**: The first page of a 300-page document MUST appear within 2 seconds for 95% of openings. Work reused between visitors to achieve this MUST NOT contain anything specific to one visitor.

**Room index**

- **FR-040**: Every folder and document in the room MUST have an index number derived from its position in the room. Room admins and editors MUST be able to reorder items within a folder, and numbers MUST follow.
- **FR-041**: Everyone in the room MUST be able to download the room index as PDF and as XLSX, listing index number, path, size and upload date per document, reflecting the room's current content.
- **FR-042**: The index a visitor receives MUST contain only folders and documents granted to their bidder group, with the same numbers the deal team sees. Deal-team members receive the complete index.

**Activity**

- **FR-043**: The system MUST record, attributable to one participant: sign-ins, failed sign-ins, NDA acceptances, document and page views with time spent, and downloads; and room closings.
- **FR-044**: Deal-team members (admin, editor, viewer) MUST be able to see this activity per visitor and per bidder group and export it as CSV. Visitors MUST NOT be able to see any activity, including their own group's.
- **FR-045**: Time spent reported by a visitor's browser MUST be bounded to plausible values and MUST only be accepted for documents that visitor may view.
- **FR-046**: Exports (activity CSV, index XLSX) MUST be safe to open in spreadsheet software: content that would be interpreted as a formula is neutralised.

**Permissions**

- **FR-047**: The system MUST enforce the following permissions for every request, before the action is carried out, independently of what the interface offers:

  | Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
  |---|---|---|---|---|---|
  | Room settings, open/close, delete | ✔ | | | | |
  | Deal-team membership | ✔ | | | | |
  | Bidder groups and grants | ✔ | | | | |
  | Organise documents, edit index order | ✔ | ✔ | | | |
  | Participants: invite, change role, remove | ✔ (whole room) | | | ✔ (own group) | |
  | See activity | ✔ | ✔ | ✔ | | |
  | Integrations (webhook) | ✔ | | | | |
  | Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
  | Download | ✔ | ✔ | ✔ | ✔ (Download grant) | ✔ (Download grant) |
  | Download the room index | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |

- **FR-048**: Every request that names a room, bidder group, participant, document or page MUST be checked against the requester's membership of that room and, for visitors, their own group; a reference belonging to another room or group MUST NOT be honoured.
- **FR-049**: Nothing shown or returned to a visitor — including identifiers, numbers, counts, error messages and response differences — MUST let them learn who else is in the room, how many other bidder groups or participants there are, or what others were granted or opened.

**Activity webhook**

- **FR-050**: Room admins MUST be able to set, change and remove one webhook address and an optional shared secret per room. Events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` MUST be delivered with room, bidder group, visitor email, document index number where applicable, and time; when a secret is set, each delivery MUST carry a signature computed with it. Delivery MUST NOT delay the visitor and MUST be retried 3 times over 30 minutes.
- **FR-051**: Webhook addresses MUST use an encrypted connection and MUST NOT point to the instance itself or to private, loopback, link-local or otherwise internal network addresses — unless the instance admin has explicitly permitted that destination, in which case unencrypted `http` is also accepted for it. The check MUST apply when saving, on every delivery, on test events and to redirects.
- **FR-052**: **Send test event** MUST send a sample event containing no real visitor data and show the room admin the response status and a short, size-limited plain-text excerpt of the response.
- **FR-053**: A saved shared secret MUST NOT be shown or returned to anyone again; it can only be replaced or removed.

**Administration, audit and rollout**

- **FR-054**: The feature MUST ship disabled. Instance admins — and groups the *Data rooms* admin section is delegated to — MUST be able to set: who can create data rooms (groups; default all accounts), the default watermark template, the default participants per bidder group (25), the maximum bidder groups per room (50), the sender name of code emails and the permitted internal webhook destinations.
- **FR-055**: Changes to these settings MUST be written to the admin audit log.
- **FR-056**: The admin audit log MUST record: room created, deleted, opened, closed; ownership handed over; deal-team member added, changed, removed; bidder group created and deleted; grants changed; participant invited, role changed and removed, each with who did it; NDA replaced; webhook address changed.
- **FR-057**: Room events MUST also appear in the instance's activity stream for deal-team members only.
- **FR-058**: Ordinary public links MUST keep working unchanged.

### Key Entities

- **Room**: A folder designated as a data room. Has a name, state (Draft, Open, Closed), optional opening date, bid deadline, owner, NDA (text and version), watermark template and optional webhook (address, secret). One per folder.
- **Deal-team member**: An account of the instance attached to a room with role admin, editor or viewer. The owner is always an admin.
- **Bidder group**: A named set of external participants within one room, with a participant limit. Invisible to other groups.
- **Grant**: The access level (View or Download) of one bidder group on one folder of the room, inherited downward until overridden.
- **Participant (visitor)**: An external person identified by email address, belonging to one bidder group of one room, with role lead or member, the inviter, and the NDA version and time they accepted.
- **Sign-in code**: A short-lived, single-use secret issued to a participant for one room, with a count of failed attempts.
- **Visitor session**: A time-limited sign-in of one participant to one room.
- **Index entry**: The position-derived number of a folder or document in the room, with the ordering editors have set.
- **Activity event**: A recorded action (sign-in, failed sign-in, NDA acceptance, view with page and time spent, download, room closing) attributed to a participant and a room.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing folder into a room, with name, deadline and NDA, in under 2 minutes, and no file is copied.
- **SC-002**: In testing with at least three bidder groups holding different grants, visitors reach 100% of the documents granted to their group and 0 documents, file names or folder names outside it, through every access route the product offers.
- **SC-003**: In the same testing, no visitor can determine the existence, name, membership, number or activity of any other bidder group, apart from gaps in index numbers.
- **SC-004**: 100% of pages shown to visitors and 100% of PDF and Office downloads by visitors carry the watermark of the person who requested them and of nobody else.
- **SC-005**: 100% of visitor sign-ins, NDA acceptances, document views and downloads appear in Activity attributed to exactly one person.
- **SC-006**: The first page of a 300-page document appears in under 2 seconds for 95% of openings.
- **SC-007**: A bidder lead adds a new team member in under 1 minute without involving the deal team, and 0 actions by a lead affect a participant outside their own group.
- **SC-008**: After a room closes, or a visitor or group is removed, 0 further documents are served to the affected visitors; automatic closing takes effect within 5 minutes of the deadline.
- **SC-009**: Room events reach a working CRM endpoint within 1 minute in 95% of cases, and no webhook request is ever sent to a destination the instance admin has not permitted where permission is required.
- **SC-010**: An uninvited person who knows a room's link and requests codes for arbitrary addresses cannot tell which addresses are invited.
- **SC-011**: Support tickets about watermarks, download tracking and per-bidder links fall by half within two releases of general availability, and "virtual data room" stops being the most frequent missing-feature reason in the finance, legal and public-procurement pipeline.

## Assumptions

**Decisions where this specification deliberately differs from the PRD.** The PRD's system-design sections (8 and 9) describe how to build the feature; this specification states what must hold. In six places the described design would contradict the PRD's own goals G2–G4 or weaken the instance's existing protections. The requirements above take precedence, and planning must choose a design that satisfies them. Nobody was available to confirm these decisions; the PRD author and engineering lead should review them.

1. *Creating the room's share on behalf of the folder's owner (PRD 8.2).* As described, anyone who can open a shared folder could publish it to external people in the owner's name, even where the owner shared it without permission to share onward, or where the instance restricts external sharing. FR-001, FR-002, FR-009 and FR-010 require the creator to hold the right to share the folder, keep instance sharing restrictions in force, and make the room visible to the folder's owner. The stated purpose — the room survives its creator leaving — is kept through FR-009.
2. *Letting signed-in visitors use the ordinary public-link page, file access and previews for the whole room folder (PRD 8.2).* That route knows nothing about bidder groups: any visitor could read and download every folder of the room, unwatermarked and unrecorded, and the link would also work while the room is in Draft. FR-005, FR-014, FR-019, FR-035 and FR-036 require every route to enforce grants, room state, NDA, watermark and recording. Whether existing building blocks are reused is a planning matter, as long as that holds.
3. *Storing rendered pages with the watermark and reusing them for everyone (PRD 8.3).* A page first opened by one bidder would be shown to others with the first bidder's email address and group name — disclosing other bidders and making leaked pages point to the wrong person. FR-033 and FR-039 require that only visitor-independent work is reused and the watermark is always the viewer's own.
4. *One participants implementation for deal team and bidder leads, with the group taken from the request (PRD 9.1), and sequential identifiers (PRD 10).* A lead could list, invite into or remove people from other groups by changing a number, and could count groups and participants from the identifiers. FR-026, FR-027, FR-048 and FR-049 require the scope to come from the lead's sign-in and identifiers to reveal nothing.
5. *The room index listing every document for everyone (PRD FR-22).* That would hand each bidder the names of all folders and documents, including other bidders' own subfolders, contradicting PRD FR-8 and G3. FR-042 limits a visitor's index to granted documents with unchanged numbers.
6. *Webhooks allowed to reach any internal address over `http`, with the endpoint's response shown to the room admin (PRD 8.4, 9.2).* By default every account can create a room and thus be a room admin, so any user could make the server call internal services and read the answers. FR-051, FR-052 and FR-053 keep on-premises CRMs possible — the instance admin permits the destination once — and bound what the test shows. This adds one admin setting to PRD section 12.

**Open questions of the PRD (section 14), decided for this release.**

- The index does not show page counts per document.
- The bid deadline is entered and evaluated in the room owner's time zone, and is shown to visitors with its time zone.
- No "last chance" reminder email before closing.
- Activity is exported as CSV only.

**Other assumptions.**

- "Folders the user can open in Files" excludes folders the user may not share onward and the root of the user's files.
- Deal-team members are accounts of the instance; adding one to the deal team gives them read access to the room's documents in the room, even if the folder is not otherwise shared with them. Only room admins can do this.
- A visitor's sign-in is per room; a person invited to two rooms signs in to each.
- The sign-in page shows a generic prompt; the room name is shown to visitors in the invitation email and after sign-in.
- The NDA is provided as text; each replacement creates a new version. Earlier acceptances are kept for the record.
- Room admins and deal-team members reading in the room are not watermarked and not recorded as visitor activity; downloads by deal-team members deliver the original.
- Removing a participant keeps their past activity and NDA acceptance for the record until the room is deleted. Activity is kept for the life of the room and deleted with it.
- Failed sign-ins are recorded in Activity in addition to the events listed in the PRD, so that room admins can see misuse of the sign-in pause.
- Images open in the viewer watermarked like other pages and, with a Download grant, download as the original, as the PRD states for non-PDF, non-Office types.
- Disabling text selection and printing (FR-038) is a deterrent, not a protection; attribution rests on the watermark.
- Email delivery is configured on the instance; the feature depends on it for invitations and codes.
- Viewing Office documents depends on document conversion being available on the instance; where it is not, those documents show the file card.
- Out of scope for this release, as in the PRD: Q&A workflow, redaction, AI-assisted classification, automatic index ordering, federated sign-in for bidders, uploads by visitors, and any change to ordinary public links.
- Rollout: design-partner beta on 4 February 2027, feature freeze 18 February 2027, general availability with Nextcloud 36.
