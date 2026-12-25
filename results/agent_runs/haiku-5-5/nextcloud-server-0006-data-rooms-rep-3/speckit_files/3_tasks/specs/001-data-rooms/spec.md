# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms` (no git branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Data Rooms: turn any Nextcloud folder into a data room for external bidders, investors and advisers, with per-group folder access, email-code sign-in, NDA acceptance, watermarked viewing, a numbered room index, bidder self-service teams, activity tracking and an activity webhook to the deal CRM. Source: PRD Data Rooms, Draft v0.7, 3 December 2026."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn a shared deal folder into a data room (Priority: P1)

A member of the deal team opens a folder that a colleague has shared with them and turns it into a data room in a few steps. The documents stay where they are; nothing is copied. They name the room, set a bid deadline and attach the NDA text. Internal colleagues are added to the deal team with a role.

**Why this priority**: Without a room there is nothing else to use. It is also the first thing every design partner tests, since the deal team seldom owns the folder it works in.

**Independent Test**: Share a folder with a deal-team member who did not create it, turn it into a room, and confirm the room lists the same files and that no file was copied or moved.

**Acceptance Scenarios**:

1. **Given** a folder shared with the user by someone else, **When** the user chooses "Turn into data room" and enters a name, deadline and NDA text, **Then** a draft room exists for that folder, visible only to the deal team, and the folder's files are unchanged in place.
2. **Given** a folder that already belongs to a room, **When** a user tries to turn it or any folder inside or containing it into another room, **Then** the action is refused with a clear message and no room is created.
3. **Given** a draft room, **When** the room owner adds an internal account as editor and another as viewer, **Then** both see the room in their deal-team list with their role, and a viewer cannot change documents or grants.

---

### User Story 2 - Create bidder groups and grant folders per group (Priority: P1)

The deal team creates one bidder group per bidder, names it, and decides folder by folder which groups may see what and at which level: view only, or view and download. Each group sees only what it was granted.

**Why this priority**: Per-bidder separation is the main reason customers buy the feature. It has to exist before any external person is invited.

**Independent Test**: Create three groups, grant different folders to each, and confirm that a member of one group sees exactly the folders granted to that group and nothing else.

**Acceptance Scenarios**:

1. **Given** a room with no groups, **When** the deal team creates groups "Northwind Capital", "Ostara Partners" and "Helix Industries", **Then** each group gets an ID, a name visible only to the deal team and to that group, and no group count or name is shown to other groups.
2. **Given** a grant of "Download" on folder "2 Financials" for one group, **When** a member of that group opens a file in a subfolder of "2 Financials" with no subfolder grant of its own, **Then** the member can view and download it.
3. **Given** a subfolder with its own grant of "View" under a folder granted "Download", **When** a member of the group opens a file in the subfolder, **Then** the member can view it but cannot download it.
4. **Given** a folder with no grant for a group, **When** a member of that group browses, searches or opens a direct link to a file in it, **Then** the folder and its files do not appear in the list or search, and the direct access is refused.
5. **Given** a room admin, **When** they choose "Preview as bidder group" and pick a group, **Then** the room home shows exactly what that group would see, and the preview is not visible to any visitor.

---

### User Story 3 - Visitor signs in with an email code and accepts the NDA (Priority: P1)

An invited bidder opens the room link, enters their email address, receives a 6-digit code, enters it and accepts the room's NDA. Only then do they see the room home with the folders granted to their group.

**Why this priority**: Visitors are external and have no Nextcloud account. Sign-in and NDA acceptance are the gate that protects every document.

**Independent Test**: Invite one address, complete sign-in with the emailed code and NDA acceptance, and confirm the room home opens. Repeat with an uninvited address and confirm nothing is sent.

**Acceptance Scenarios**:

1. **Given** an invited address, **When** the visitor requests a code and enters the correct code within 10 minutes, **Then** the visitor is signed in and asked to accept the current NDA before any document is shown.
2. **Given** an address that was never invited, **When** the visitor submits it, **Then** the page shows the same "Check your inbox" message as for an invited address, and no email is sent.
3. **Given** a code, **When** it is used once, or 10 minutes have passed, or 5 wrong codes were entered for that address, **Then** it is rejected; after 5 wrong codes sign-in for that address pauses for 15 minutes.
4. **Given** the room has a new NDA version, **When** a signed-in visitor who accepted the old version next opens the room, **Then** they must accept the new version before viewing documents again.
5. **Given** a signed-in visitor, **When** the deal team removes them or their group, or closes the room, **Then** their access ends at once and the next request requires a new sign-in.

---

### User Story 4 - Read and download documents in a watermarked viewer (Priority: P1)

A visitor opens a document from the room home. It appears page by page in the room viewer, and each page carries a diagonal watermark with the visitor's email address, group name and the viewing date and time. Text selection and printing are disabled. A visitor with a Download grant can download a watermarked PDF.

**Why this priority**: This is the reading experience that bidders compare against vendor rooms, and the watermark is how a leaked page is traced to its reader.

**Independent Test**: Open a 300-page PDF as a visitor, confirm the first page appears quickly and carries the visitor's watermark, and download it with and without a Download grant.

**Acceptance Scenarios**:

1. **Given** a visitor with access to a PDF, **When** they open it, **Then** the first page is shown with a watermark containing their email, group name and the current date and time.
2. **Given** a visitor with a Download grant on a PDF, **When** they download it, **Then** the file is a PDF whose every page carries the same watermark.
3. **Given** a visitor with a View grant, **When** they open a PDF, **Then** no download control is offered.
4. **Given** a file type the viewer does not render (for example, an archive), **When** a visitor opens it, **Then** a file card is shown, with a download button only if the group has a Download grant. With a Download grant the original file is downloaded unchanged.
5. **Given** the room viewer is open, **When** the visitor tries to select text or open the print dialog, **Then** both are disabled.

---

### User Story 5 - Bidder lead manages their own team (Priority: P2)

The first external person invited to a bidder group becomes its lead. The lead opens "My team", invites colleagues and advisers, promotes a member to lead or demotes a lead back to member, and removes people. The lead cannot see or change any other group.

**Why this priority**: Bidders bring in advisers all the time. Without self-service the deal team is flooded with requests, but this does not block a first working room.

**Independent Test**: As a lead of one group, invite a new person, promote them to lead, then demote them, and confirm the lead cannot reach another group's participants.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an address to "My team", **Then** the invitation is pre-assigned to their own group, the invitee receives the same email as one from the deal team, and signs in the same way.
2. **Given** a member of the lead's group, **When** the lead changes the member's role to lead, **Then** that person can now also manage "My team", and the change is visible to room admins.
3. **Given** a lead, **When** they try to invite, change or remove a person in another group, **Then** the action is refused.
4. **Given** the lead's group is at its participant limit, **When** the lead invites someone, **Then** the invitation is refused with a message that the limit is reached.

---

### User Story 6 - Numbered room index that visitors can cite (Priority: P2)

Every folder and document in the room gets a number from its position, so a document can be cited as, for example, "4.2.7". Editors can reorder items and the numbers follow. Anyone in the room can download the index as PDF or XLSX from the room header. Each group's index lists only what that group can see.

**Why this priority**: Citing documents by number is the workflow bidders ask for, and it makes e-mail references unambiguous. It is not needed to open a room.

**Independent Test**: Reorder two subfolders and confirm the numbers of their documents change; download the index as each format and compare it with the visible tree for one group.

**Acceptance Scenarios**:

1. **Given** folder 4 with subfolders 4.1 and 4.2, **When** the seventh document of 4.2 is looked at, **Then** it is numbered 4.2.7.
2. **Given** an editor who moves subfolder 4.2 before 4.1, **When** the change is saved, **Then** former 4.2 is numbered 4.1 and its documents follow.
3. **Given** a bidder group without a grant on folder 6, **When** its member downloads the index, **Then** nothing under folder 6 is listed.
4. **Given** a room with changes, **When** any user downloads the index, **Then** it reflects the state after the most recent change.

---

### User Story 7 - Deal team follows visitor activity (Priority: P2)

Deal-team members open "Activity" and see, per bidder group and per visitor, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. They can export this as CSV. Visitors never see any of it.

**Why this priority**: Traceability is the goal of the feature (G4), but a room can run without the view as long as events are recorded.

**Independent Test**: Have a visitor sign in, accept the NDA, view two documents and download one; confirm each event appears with the right visitor, group and time, and that the CSV contains the same rows.

**Acceptance Scenarios**:

1. **Given** a visitor who signed in, accepted the NDA, viewed a document for 3 minutes and downloaded it, **When** a deal-team member opens Activity, **Then** all four events appear under that visitor and group with their times.
2. **Given** the activity list, **When** the user exports CSV, **Then** the file contains one row per event with room, group, visitor email, document index number, event type and time.
3. **Given** a visitor signed in to the room, **When** they look for any activity or other visitors, **Then** no activity information is shown to them.

---

### User Story 8 - Send room activity to the deal CRM (Priority: P2)

A room admin enters the URL of an endpoint at their deal CRM (or any system that accepts JSON) and an optional shared secret. From then on the room sends the events named in the requirements to that endpoint. Before going live, the admin sends a test event and sees the status and response the endpoint returned.

**Why this priority**: Two of four design partners need activity in their CRM, and they will not run a second dashboard. It is optional for a room to work.

**Independent Test**: Point a room at a test receiver, send a test event, confirm the status and response appear, then sign in as a visitor and confirm the sign-in event is received with a valid signature.

**Acceptance Scenarios**:

1. **Given** a webhook URL and a secret, **When** the admin sends a test event, **Then** the admin sees the HTTP status code and the response body the endpoint returned.
2. **Given** a configured webhook, **When** a visitor signs in, accepts the NDA, views or downloads a document, or the room closes, **Then** the matching event is delivered with room, group, visitor email, document index number and time.
3. **Given** the endpoint is unavailable, **When** a delivery fails, **Then** it is retried up to 3 times over 30 minutes, and the final failure is visible to room admins.
4. **Given** a webhook URL that is not http or https, **When** the admin saves it, **Then** saving is refused.

---

### User Story 9 - Room lifecycle, administration and audit (Priority: P3)

A room opens on a set date or manually and closes at its bid deadline or manually. Visitors who arrive after closing see a "Room closed" page. Room admins can reopen a closed room for a final round. The instance admin enables the app and sets defaults under Administration → Data rooms, and every change of room, group, grant, participant or webhook is recorded.

**Why this priority**: Closing at the deadline matters for every sale, but the first beta can run with manual open and close. Administration and audit are needed before general availability.

**Independent Test**: Set a deadline a few minutes ahead, confirm the room closes on time and visitors see the closed page, reopen it, and check the audit log for each change.

**Acceptance Scenarios**:

1. **Given** an open room with a deadline, **When** the deadline passes, **Then** the room closes, all visitor sessions end, and visitors see "Room closed".
2. **Given** a closed room, **When** a room admin reopens it, **Then** invited visitors who were not removed can sign in again with a new code and see their granted documents again.
3. **Given** the instance admin changes the default watermark template or the maximum number of bidder groups, **When** the change is saved, **Then** the audit log records who changed it, when and the old and new values.
4. **Given** a room admin deletes a room, **When** deletion completes, **Then** the folder and its files are still in place and the room's groups, grants and visitor sessions are gone.

---

### Edge Cases

- A visitor enters an invited address, but the code email is delayed or lost. The visitor can request a new code; the earlier code stays valid only until its 10-minute expiry, and each request is throttled.
- An address already in one bidder group is added by a lead of another group. The addition is refused with a neutral message that does not say which group holds the address.
- The room folder is renamed or moved inside its owner's storage. The room keeps working; the folder is tracked by identity, not by path.
- A file in a granted folder is replaced by a new version. Visitors see the new version's pages; earlier cached page renderings are never shown for the new version.
- A file is deleted from the room folder. It disappears from the tree, index, search and direct access for all groups, and the index is regenerated.
- The room owner's account is disabled or removed. The room keeps working for visitors; a room admin can take over ownership.
- A bidder group is deleted while members are signed in. Their sessions end at once and their access is removed.
- A grant is changed while a visitor is viewing the document. The next page request follows the new grant.
- A visitor has a Download grant and a download is requested after the room closed. The download is refused.
- The deadline falls during a visitor's session. The session ends when the room closes.
- A webhook endpoint answers slowly or with an error on the test event. The admin sees the status and response within the test's time limit and can fix the URL.
- A bidder lead tries to demote the only lead of their own group. The change is refused so that every group keeps at least one lead.
- A room with 5,000 documents changes; the index is regenerated and visitors can keep reading documents while it is regenerated.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms and lifecycle**

- **FR-001**: Any folder a user can open in Files MUST be able to become a data room, including folders shared with the user and team folders, without copying or moving its files.
- **FR-002**: A folder MUST belong to at most one room. Nested rooms are not allowed: a folder inside a room, or containing a room, MUST NOT become a room.
- **FR-003**: A room MUST be in one of three states: Draft (visible only to the deal team), Open, or Closed. A room MUST open on a set date or manually, and MUST close at its bid deadline or manually.
- **FR-004**: The room owner and room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, and to hand over ownership to another room admin.
- **FR-005**: Deleting a room MUST keep the folder and all its files. Only the room, its bidder groups, grants, visitor sessions and access link MUST be removed.
- **FR-006**: A room MUST keep working when its owner's account is disabled or removed.
- **FR-007**: Closing a room MUST end all visitor sessions for that room at once. A closed room MUST show visitors a "Room closed" page. Room admins MUST be able to reopen a closed room.

**Bidder groups, grants and separation**

- **FR-008**: A room MUST support up to 50 bidder groups. Each group MUST have a name, visible only to the deal team and to that group, a lead and members.
- **FR-009**: Access MUST be granted per folder and per bidder group at one of two levels: View (read in the room viewer only) or Download (read and download). A grant on a folder MUST apply to its subfolders unless a subfolder has its own grant. A folder with no grant MUST NOT exist for that group.
- **FR-010**: A bidder group MUST see only the folders and documents granted to it in the folder tree, the document list, search and the index. The server MUST refuse direct access (by link, preview, download or search result) to any folder or document the group has no grant for. Hiding items in the interface alone is not sufficient.
- **FR-011**: A visitor MUST NOT be able to learn the existence, names, number, membership, activity or grants of any other bidder group in the room.
- **FR-012**: A room admin MUST be able to preview the room home as a chosen bidder group. This preview MUST NOT be visible to visitors.
- **FR-013**: An email address MUST belong to at most one bidder group per room.

**Visitors, sign-in and NDA**

- **FR-014**: A visitor MUST sign in with an email address and a 6-digit code sent to that address. A code MUST expire 10 minutes after it is sent and MUST be single use.
- **FR-015**: After 5 wrong codes for one address, sign-in for that address MUST pause for 15 minutes. Sign-in requests MUST be subject to the instance's brute-force protection.
- **FR-016**: Only addresses invited to the room MUST receive a code. For any other address the page MUST show the same "Check your inbox" message, and nothing MUST be sent; the response MUST NOT reveal whether the address is invited.
- **FR-017**: Before viewing any document, a visitor MUST accept the room's current NDA. Each acceptance MUST store the time, the address and the NDA version. A new NDA version MUST be accepted again before further viewing.
- **FR-018**: A visitor session MUST last 12 hours. Removing a visitor or a bidder group ends that access at once.
- **FR-019**: Visitors MUST NOT need a Nextcloud account and MUST NOT be able to upload files to the room. Visitors are identified by their email address.

**Bidder leads and "My team"**

- **FR-020**: A bidder lead MUST be able to invite people to their own group, promote a member to lead, demote a lead to member, and remove people from their own group. A lead MUST NOT be able to act on any other group.
- **FR-021**: An invitation made by a lead MUST look and work the same as one made by the deal team.
- **FR-022**: A bidder group MUST NOT have more than 25 participants by default. The instance admin MUST be able to change this limit.
- **FR-023**: Every group MUST keep at least one lead.
- **FR-024**: Room admins MUST see every participant in the room, with who invited them.

**Viewer, watermarks and downloads**

- **FR-025**: Documents MUST open in the room viewer as page images rendered on the server. PDF, Office documents and images MUST be supported. Other file types MUST show a file card, with a download button only when the group has a Download grant.
- **FR-026**: Every page shown in the room viewer MUST carry a diagonal watermark with the visitor's email address, the bidder group name, and the date and time of viewing. The deal team MUST be able to change the watermark text using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`.
- **FR-027**: With a Download grant, PDF and Office documents MUST download as a PDF whose every page carries the watermark. Other file types MUST download unchanged.
- **FR-028**: Text selection and the browser's print dialog MUST be disabled in the room viewer.
- **FR-029**: A document with a View grant MUST NOT offer a download control, and the server MUST refuse download requests for it.

**Room index**

- **FR-030**: Every folder and document in the room MUST receive an index number from its position (for example, 4.2.7 is the seventh document in the second subfolder of folder 4). Editors MUST be able to reorder items, and the numbers MUST follow.
- **FR-031**: The room index MUST list, for each item, its index number, path, size and upload date. It MUST be regenerated after each change.
- **FR-032**: Anyone in the room MUST be able to download the index as PDF or XLSX from the room header. The index a visitor downloads MUST list only what that visitor's group can see.

**Activity and audit**

- **FR-033**: The deal team MUST see, per visitor and per bidder group, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. Activity MUST be exportable as CSV.
- **FR-034**: Visitors MUST NOT see any activity, including their own.
- **FR-035**: Every room event (sign-in, NDA acceptance, page or document view, download, close) MUST be recorded and attributable to one visitor.
- **FR-036**: The following admin actions MUST be written to the audit log: room created, deleted, opened, closed or reopened; bidder group created or deleted; grants changed; participant invited or removed (with the inviter); webhook URL changed; instance settings changed (with old and new values).

**Activity webhook**

- **FR-037**: A room admin MUST be able to set one activity webhook per room, with an optional shared secret. Each delivery MUST be signed with that secret so that the receiver can verify it.
- **FR-038**: The webhook MUST deliver these events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`. Each MUST include the room, bidder group, visitor email, document index number (where relevant) and time.
- **FR-039**: A failed delivery MUST be retried up to 3 times over 30 minutes. A final failure MUST be visible to room admins.
- **FR-040**: A room admin MUST be able to send a test event and see the HTTP status and the response body returned by the endpoint.
- **FR-041**: Webhook URLs MUST use http or https. They MAY point to hosts on the company's private network (see Assumptions).

**Administration and configuration**

- **FR-042**: The app MUST ship disabled. The instance admin MUST enable it.
- **FR-043**: Under Administration → Data rooms, the instance admin MUST be able to set: which groups may create data rooms (default: all accounts), the default watermark template, the default maximum participants per bidder group (25), the maximum bidder groups per room (50), and the sender name for sign-in code emails. Members of a group given the "Data rooms" delegated admin section MUST be able to manage these settings.

### Key Entities

- **Data Room**: A deal-team workspace attached to one folder. Has a name, state (Draft, Open, Closed), opening date, bid deadline, owner, current NDA version, watermark text template and an optional activity webhook.
- **Deal-team Member**: An internal account with a role in one room: admin, editor or viewer.
- **Bidder Group**: A named set of external participants in one room, with a lead, members and a participant limit.
- **Folder Grant**: The access level (View or Download) one bidder group has on one folder of the room.
- **Visitor (Participant)**: An external person identified by email address, belonging to exactly one bidder group in one room, with a role (lead or member), an inviter and an NDA acceptance record.
- **Visitor Session**: A time-limited sign-in of one visitor to one room, lasting up to 12 hours.
- **Sign-in Code**: A one-time 6-digit code sent to an invited address, valid for 10 minutes and limited to 5 wrong attempts.
- **NDA Acceptance**: A record of when a visitor accepted which NDA version.
- **Activity Event**: A recorded visitor or room action with type, visitor, bidder group, document, page, duration and time.
- **Room Index**: The numbered list of a room's folders and documents, generated per bidder group view.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member can turn an existing shared folder into a working room with three bidder groups in under 2 minutes, without copying any file.
- **SC-002**: In acceptance testing with three or more bidder groups, zero visitors can see, open or download a document outside their group's grants, or learn any other group's name, membership or activity.
- **SC-003**: The first page of a 300-page document appears within 2 seconds for at least 95% of visitor requests, measured across all visitor requests in a test period.
- **SC-004**: 100% of pages shown in the room viewer and of downloaded PDFs carry the viewer's email address, group name and viewing time.
- **SC-005**: Sign-in codes are rejected in 100% of tests where they are reused, expired, or entered after 5 wrong attempts for the same address.
- **SC-006**: A visitor can complete sign-in and NDA acceptance in under 3 minutes from receiving the code.
- **SC-007**: Every visitor action listed in FR-033 appears in the deal team's activity view within 1 minute and in the CSV export with the same values.
- **SC-008**: A room admin can send a test event to a webhook and see the endpoint's response in under 15 seconds, or see a timeout message after that time.
- **SC-009**: Bidder leads can add or remove a team member without contacting the deal team in 100% of tested cases within their own group, and in 0% of cases outside it.
- **SC-010**: In the design-partner beta, support tickets about "watermark", "track who downloaded" and "different links for different bidders" for rooms that use the feature are at least 50% lower than the 2026 rate for the same topics on folder links.

## Assumptions

### Scope and product decisions

- Scope is the Nextcloud 36 release described in the PRD. Q&A between bidders and the deal team, redaction, AI classification, automatic index ordering, visitor uploads and federated sign-in are out of scope.
- Ordinary public link shares keep working unchanged. Data rooms are a separate feature.
- Visitors read documents only; they never upload, rename or delete.
- Deadline time zone (PRD open question 2): the bid deadline is stored in the room owner's time zone, as today, and each deadline shown to visitors is labelled with its time zone.
- Page counts per document in the index (PRD open question 1): not in 36. The index shows number, path, size and upload date only, which keeps regeneration fast on very large rooms. Revisit with real room sizes.
- "Last chance" reminder email 24 hours before close (PRD open question 3): not in 36. Visitors are informed through the room home only.
- Activity export (PRD open question 4): CSV only in 36, as FR-033 states. XLSX activity export is deferred.
- Room index visibility (conflict in the PRD): FR-022 says the index lists every document, while FR-010 and goal G3 forbid a group from seeing items it has no grant for. The index is therefore filtered per viewing group, and this is the behaviour specified.
- Each visitor belongs to exactly one bidder group per room (FR-013), so every recorded event can be attributed to one group.

### Security and privacy

- Watermarks and disabled text selection and printing deter leaks and make them traceable. They do not prevent a determined visitor from copying content. This limit is stated to customers.
- The webhook may point to hosts on the company's private network. This is an explicit product decision from on-premises design partners. Because it lets the server contact internal hosts, the security review must confirm which private destinations are blocked (for example, the instance's own services and metadata addresses), that redirects are not followed to other hosts, and that the secret is never shown back after saving. Treat this as a required review item before general availability.
- Sign-in codes are sent only to invited addresses, and the response must be the same for invited and uninvited addresses (FR-016).
- Access checks run on the server for every request, including direct links, previews and downloads, not only in the interface.

### Dependencies and environment

- Rooms rely on the server's existing public-link sharing, public page, viewer, preview, activity and admin-audit capabilities. How these are used is a planning decision, not part of this specification.
- The shared folder's owner remains the owner of the room's underlying content, so the room survives the departure of the person who opened it (FR-006).
- Rendering of Office documents depends on the server's existing document conversion capability. Where it is not available, Office documents show the file card (FR-025) rather than failing silently.
- The 2-second first-page target (SC-003) applies to the first page only. The server renders the requested page rather than the whole document, and rendered pages are reused across visitors of the same file version.
- Bidder participants count of 25 per group and 50 groups per room are defaults, configurable by the instance admin (FR-022, FR-043).
- Sign-in code email is sent from the configured sender name, so instance email delivery must be working for the feature to function.
- Design-partner beta is on four partner instances; general availability follows with Nextcloud 36.
