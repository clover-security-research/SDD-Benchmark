# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the Data Rooms product requirements document (PRD, draft v0.7, 3 December 2026)."

## Overview

A **data room** turns an existing folder into a controlled space where outside parties (bidders, investors, their lawyers and auditors) can study documents for a limited period under a non-disclosure agreement (NDA). The documents stay where they are; nothing is copied. The deal team decides, folder by folder, what each bidder group may see. Visitors sign in with a one-time code sent to their email address, accept the NDA, and read documents in a viewer where every page carries a watermark identifying the visitor. The deal team can see who viewed or downloaded what, and can forward those events to an external deal CRM.

Out of scope for this release: a question-and-answer workflow between bidders and the deal team, redaction, automatic document classification or ordering, visitor uploads, federated sign-in for visitors, and any change to ordinary public link sharing.

## Clarifications

### Session 2026-12-24

No interactive clarification was possible. The open questions in the PRD (section 14) and the ambiguities found while writing this specification were resolved as recorded in the Assumptions section below (see the items marked *Decision*).

## User Scenarios & Testing *(mandatory)*

<!--
  Stories are ordered by priority. Each story is independently testable: implementing only
  the P1 stories yields a usable, if minimal, data room.
-->

### User Story 1 - Turn an existing folder into a data room (Priority: P1)

A member of the deal team opens a folder they can access in Files (their own, one shared with them, or a team folder) and turns it into a data room. They give the room a name and a bid deadline, and can attach the NDA text. The folder's files are not moved or copied.

**Why this priority**: Without a room there is nothing else to do. It also delivers the core promise of starting from documents that already exist in the instance.

**Independent Test**: Pick a shared folder with several subfolders, turn it into a room, and confirm the room exists in Draft state, the folder content is unchanged in Files, and the folder cannot be turned into a second room.

**Acceptance Scenarios**:

1. **Given** a user with access to a folder in Files and permission to create data rooms, **When** they choose "Turn into data room" and enter a name and deadline, **Then** a room in Draft state is created for that folder and the folder's files are unchanged.
2. **Given** a folder that already belongs to a room, **When** another user tries to turn it into a room, or a user tries to turn a folder inside a room into a room, **Then** the action is refused with a message that the folder already belongs to a room (or is inside one).
3. **Given** a user who is not in any group allowed to create data rooms, **When** they open the Files actions menu, **Then** "Turn into data room" is not offered, and a direct request to create a room is refused.
4. **Given** a room, **When** the room owner deletes it, **Then** the folder and all its files remain in Files, and only the room, its bidder groups, grants, participants and visitor sessions are removed.

---

### User Story 2 - Give each bidder group access to specific folders (Priority: P1)

A room admin creates bidder groups (for example, one per bidder) and grants each group access to specific folders, at either View or Download level. A bidder group sees only the folders and documents granted to it and nothing else about the room.

**Why this priority**: Per-bidder separation is the main reason deal teams use data rooms instead of shared links.

**Independent Test**: Create two bidder groups with different grants, sign in as a participant of each, and confirm that each sees only its own folder tree, document list and search results.

**Acceptance Scenarios**:

1. **Given** a room with bidder groups A and B, **When** A is granted folder "2 Financials" at Download and B has no grant on it, **Then** A sees the folder and its documents and B does not see that folder, its documents, or any search hit inside it.
2. **Given** a grant on a folder, **When** the group views its subfolders, **Then** the subfolders are visible at the same level unless a subfolder has its own grant, which then takes precedence.
3. **Given** a bidder group, **When** any of its visitors lists the room, its participants, its activity or its index, **Then** no information about other bidder groups (their names, members, counts, or activity) is returned.
4. **Given** a room admin, **When** they use "Preview as bidder group" for group A, **Then** the room home shows exactly what A would see, and the admin's own access is not otherwise changed.
5. **Given** a grant at View level, **When** a visitor of that group attempts to download a document through any route, **Then** the download is refused by the server, not only hidden in the interface.

---

### User Story 3 - Visitors sign in with an email code and accept the NDA (Priority: P1)

An invited visitor opens the room link, enters their email address and receives a 6-digit code. After entering the code they accept the room's NDA once before their first document.

**Why this priority**: Visitors have no Nextcloud account. Identity and NDA acceptance are preconditions for any access and for traceability.

**Independent Test**: Invite a visitor, sign in with the emailed code, accept the NDA, and confirm access; then try wrong codes and an uninvited address to confirm the throttling and the non-disclosure behaviour.

**Acceptance Scenarios**:

1. **Given** an invited visitor, **When** they enter their address on the room sign-in page, **Then** a 6-digit code arrives at that address, valid for 10 minutes and usable once.
2. **Given** an address that is not invited, **When** it is entered on the sign-in page, **Then** the page shows the same "Check your inbox" message as for an invited address, and no email is sent.
3. **Given** a visitor who has entered 5 wrong codes for an address, **When** they try again within 15 minutes, **Then** sign-in for that address is paused and the visitor sees a message saying to try again later, without revealing whether the address is invited.
4. **Given** a visitor who has signed in but not accepted the current NDA, **When** they request a document, **Then** they are shown the NDA first and cannot open any document until they accept it.
5. **Given** a room whose NDA text has changed (new NDA version), **When** a previously accepting visitor returns, **Then** they must accept the new version before accessing documents again, and both acceptances remain recorded.
6. **Given** a signed-in visitor, **When** 12 hours have passed since sign-in, **Then** the session has ended and the visitor must sign in again.

---

### User Story 4 - Read documents in a watermarked viewer (Priority: P1)

A visitor opens a document granted to their group. It opens in the room viewer as page images. Every page carries a diagonal watermark with the visitor's email address, bidder group name, and the date and time of viewing. With a Download grant, the visitor can download the document; for PDF and Office documents the download is a watermarked PDF.

**Why this priority**: Viewing and watermarking is the core reading experience and the main protection against leaks.

**Independent Test**: Open a multi-page PDF as a visitor, confirm each page shows the visitor's watermark, download it with a Download grant, and confirm the downloaded file is watermarked on every page.

**Acceptance Scenarios**:

1. **Given** a visitor with access to a PDF, **When** they open it, **Then** every page shown carries the diagonal watermark containing their email, their group name and the current date and time.
2. **Given** a deal team member who has changed the watermark template to include `{room}`, **When** a visitor opens a page, **Then** the room name replaces `{room}` in the watermark.
3. **Given** a visitor with a Download grant, **When** they download a PDF or Office document, **Then** they receive a PDF in which each page carries their watermark.
4. **Given** a visitor with a Download grant, **When** they download an image or another file type, **Then** they receive the original file, unwatermarked, as specified in the requirements.
5. **Given** a visitor with a View grant, **When** they open a document, **Then** no download control is offered and no download is possible.
6. **Given** a file type that cannot be shown (for example, an archive), **When** a visitor opens it, **Then** they see its file card, and a download button only if they hold a Download grant.
7. **Given** any document page in the viewer, **When** the visitor tries to select text or open the browser print dialog, **Then** neither is available.

---

### User Story 5 - Bidder leads manage their own team (Priority: P2)

A bidder lead invites colleagues and advisers to their bidder group, promotes a member to lead or demotes a lead back to member, and removes people. Invitations sent by a lead look the same as invitations sent by the deal team. Each invited person signs in the same way as any visitor.

**Why this priority**: Self-service avoids a support request for every extra adviser, which is a key pain point of the design partners. It is not needed to read documents, so it follows the P1 stories.

**Independent Test**: As a bidder lead, invite a tax adviser, promote a colleague to lead, and remove a member; confirm each change takes effect and that the lead cannot change any other bidder group.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address to their own group, **Then** that person receives the same invitation email the deal team would send and can sign in.
2. **Given** a bidder lead, **When** they try to invite, change or remove participants of a different bidder group, **Then** the request is refused.
3. **Given** a bidder member (not a lead), **When** they open "My team", **Then** they can see the group's participants but cannot invite, change roles or remove anyone.
4. **Given** a bidder group at its participant limit, **When** a lead tries to invite another person, **Then** the invitation is refused with a message that the group is full.
5. **Given** a bidder lead who removes themselves or the last lead of a group, **When** the change is requested, **Then** it is refused unless another lead remains in that group.

---

### User Story 6 - Deal team follows activity (Priority: P2)

Room admins and room viewers open an activity view showing, per visitor and per bidder group, sign-ins, NDA acceptances, documents opened with the time spent, and downloads. The view can be exported as CSV.

**Why this priority**: Traceable views (who saw which page) is a stated goal, but reading documents works without it.

**Independent Test**: Have one visitor sign in, accept the NDA, open a document and download it; confirm all four events appear in activity for the right visitor and group, and that the CSV export contains the same events.

**Acceptance Scenarios**:

1. **Given** a visitor who performs sign-in, NDA acceptance, document views and a download, **When** a room admin opens the activity view, **Then** each event appears under the visitor and bidder group with its time, and view events show time spent.
2. **Given** the activity view, **When** a room admin or room viewer exports it, **Then** a CSV file with the same events is produced.
3. **Given** a room editor, **When** they open the activity view, **Then** they see it (read-only), in line with the permission table.
4. **Given** a visitor (lead or member), **When** they look for any activity information, **Then** none is shown.

---

### User Story 7 - Room index with stable document numbers (Priority: P2)

Every folder and document in a room gets an index number derived from its position, so that the seventh document in the second subfolder of folder 4 is numbered 4.2.7. Editors can reorder items and the numbers follow. Everyone in the room can download the index as PDF or XLSX; it lists every document with its number, path, size and upload date.

**Why this priority**: Stable numbers let bidders and advisers cite documents precisely by email. Nice to have for the first use of a room, but not essential to reading.

**Independent Test**: Reorder two folders in a room, confirm the document numbers change accordingly, and download the index in both formats to confirm they list the same documents, numbered the same way.

**Acceptance Scenarios**:

1. **Given** a room with folders 1 to 6 and documents in them, **When** the index is viewed, **Then** every folder and document has a number derived from its position, and numbers for siblings are consecutive.
2. **Given** an editor who moves folder 2 before folder 1, **When** they save, **Then** the numbers of both folders and all their contents update, and the index download reflects the new numbers.
3. **Given** a visitor, **When** they download the index as PDF or XLSX, **Then** the file lists only the documents visible to their bidder group, and the numbers match the numbers shown in the room.
4. **Given** a file that is added or replaced in the folder, **When** the change is saved, **Then** the index is regenerated so that it reflects the new content.

---

### User Story 8 - Send room activity to the deal CRM (Priority: P3)

A room admin configures a webhook URL (and an optional shared secret) on the room's Integrations page. The room then sends the five defined events to that URL. The admin can send a test event and see the HTTP status and response returned by the endpoint.

**Why this priority**: Important for customers with a CRM, but deal teams can use the Activity view without it.

**Independent Test**: Configure a webhook to a test endpoint, send a test event and confirm the status and response are shown; then perform a visitor action and confirm the event arrives with the expected fields and a valid signature.

**Acceptance Scenarios**:

1. **Given** a room admin, **When** they save a webhook URL and secret, **Then** the URL and secret are stored and subsequent events are signed with the secret.
2. **Given** a configured webhook, **When** a visitor signs in, accepts the NDA, views or downloads a document, or the room closes, **Then** an event with room, bidder group, visitor email, document index number (where applicable) and time is delivered to the URL.
3. **Given** a configured webhook, **When** the endpoint fails, **Then** delivery is retried 3 times over 30 minutes before the event is abandoned.
4. **Given** a room admin, **When** they press "Send test event", **Then** a sample event is sent and the HTTP status and response body (truncated if long) from the endpoint are shown.
5. **Given** a webhook URL with a scheme other than `http` or `https`, **When** it is saved, **Then** it is rejected.
6. **Given** a room editor, viewer or visitor, **When** they try to view or change the webhook, **Then** they are refused.

---

### User Story 9 - Room lifecycle: open, close, reopen (Priority: P3)

A room is in Draft state until opened, either on a set date or manually. It closes automatically when the bid deadline passes, or manually. When a room closes, visitors' sessions end and they see a "Room closed" page. Room admins can reopen a closed room for a final round.

**Why this priority**: Important for the closing workflow, but a room can be run manually in the first release.

**Independent Test**: Create a room with an opening date and a deadline a few minutes ahead, confirm it opens, then closes automatically and ends a visitor's session; then reopen it.

**Acceptance Scenarios**:

1. **Given** a Draft room with an opening date, **When** the date and time arrive, **Then** the room is Open and visitors can sign in.
2. **Given** an Open room, **When** the bid deadline passes, **Then** the room is Closed within 5 minutes, all visitor sessions end, and visitors see a "Room closed" page.
3. **Given** a Closed room, **When** a room admin reopens it, **Then** visitors can sign in again, and access follows the existing grants.
4. **Given** a Draft room, **When** a visitor opens the room link, **Then** they see that the room is not yet open, and no document or room information is shown.

---

### User Story 10 - Instance administration of data rooms (Priority: P3)

An instance admin, or a member of a group given the Data rooms delegated admin section, enables the app (it ships disabled) and sets the defaults: which groups may create data rooms, the default watermark template, the default participant limit per bidder group, the maximum number of bidder groups per room, and the sender name for code emails. Every change is recorded in the admin audit log.

**Why this priority**: Needed for rollout and governance, but defaults exist so rooms work without it.

**Independent Test**: Enable the app, restrict room creation to one group, confirm that a user outside the group cannot create a room, and confirm the change appears in the admin audit log.

**Acceptance Scenarios**:

1. **Given** a fresh instance, **When** the app is installed, **Then** data rooms are unavailable until an instance admin enables the app.
2. **Given** a restriction of room creation to group G, **When** a user outside G opens the Files actions menu, **Then** "Turn into data room" is not offered.
3. **Given** a change to any Data rooms setting, **When** it is saved, **Then** an admin audit entry records who changed what and when.

### Edge Cases

- A folder shared to the user is later unshared: the room must not be accessible through the user's copy, and the deal team must still be able to manage the room (the room is owned by the folder's owner rather than by the person who opened it).
- The room owner leaves the company or the deal team: ownership can be handed over to another room admin, and the room keeps working in the meantime.
- A document is granted to a bidder group, then the grant is removed while the visitor has the document open: the next page request is refused, and access ends for that document.
- A file is replaced with a new version: visitors see the new version's pages; earlier versions' pages are not shown.
- A file is moved within the room: the grants move with the file, and its index number changes.
- A visitor's email address is removed from the room while they have an active session: access ends immediately, not at the end of the 12-hour session.
- Removing a bidder group ends all sessions of its participants; the group's events remain in the room's activity record.
- A visitor requests a page number greater than the document's page count, or a file that is not in their grants: the request is refused.
- A document of 300 pages, or a large Office file, is opened by many visitors at the same time: the first page is still shown quickly, and the processing for the same document is not repeated for each visitor.
- An Office file or PDF that cannot be converted: the viewer shows the file card and an explanation, and the download button depends on the grant as usual.
- The same person is invited to two bidder groups of the same room: the request is refused, because one email address belongs to one bidder group within a room.
- The bid deadline passes while a visitor is downloading: the download in progress completes; new requests are refused.
- The webhook endpoint is unreachable or slow: the event is retried as specified; the room is not blocked.
- Two room admins change the same grant at the same time: the last saved change wins and the activity/audit record shows both changes.
- A room is deleted while a visitor is signed in: the visitor's session ends and they see a "Room closed" or "Not found" page, never document content.

## Requirements *(mandatory)*

### Roles and Permissions

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|--------|------------|-------------|-------------|-------------|---------------|
| Room settings, open/close, delete | Yes | No | No | No | No |
| Bidder groups and grants | Yes | No | No | No | No |
| Organise documents, edit index order | Yes | Yes | No | No | No |
| Participants: invite, change role, remove (own group only) | Yes (all groups) | No | No | Yes | No |
| See activity | Yes | Yes | Yes | No | No |
| Integrations (webhook) | Yes | No | No | No | No |
| Read granted documents | Yes (all) | Yes (all) | Yes (all) | Yes (granted) | Yes (granted) |
| Download (Download grant) | Yes | Yes | Yes | Yes | Yes |
| Download the room index | Yes | Yes | Yes | Yes | Yes |

Bidder members can see the participants of their own group but cannot change them (FR-015, FR-017).

### Functional Requirements

**Rooms**

- **FR-001**: Users MUST be able to turn any folder they can open in Files into a data room, including their own folders, folders shared with them, and team folders, without moving or copying any file.
- **FR-002**: A folder MUST belong to at most one room, and a room MUST NOT be created inside another room's folder or on a folder containing another room.
- **FR-003**: A room MUST be in exactly one of three states: Draft (visible to the deal team only), Open (visitors can sign in and read), or Closed. A room MUST open on its scheduled date or manually, and MUST close at its bid deadline or manually.
- **FR-004**: The room owner and room admins MUST be able to add internal accounts to the deal team with the role admin, editor or viewer, and to hand over room ownership to another room admin.
- **FR-005**: Deleting a room MUST remove the room, its bidder groups, grants, participants, visitor sessions and events, but MUST NOT delete the folder or any file in it.

**Bidder groups and grants**

- **FR-006**: A room MUST support up to 50 bidder groups. Each group MUST have a name, a lead and members. Group names MUST be visible only to the deal team and to members of that group.
- **FR-007**: Grants MUST be set per folder and per bidder group at one of two levels: View (read in the room viewer) or Download (read and download). A grant on a folder MUST apply to its subfolders unless a subfolder has its own grant. A folder with no grant for a group MUST NOT exist for that group.
- **FR-008**: Each bidder group MUST see only the folders and documents granted to it, including in the folder tree, document lists, search results, the index and downloads.
- **FR-009**: Room admins MUST be able to preview the room home as any bidder group, without that preview granting them additional access.

**Visitors and sign-in**

- **FR-010**: A visitor MUST sign in with their email address and a 6-digit code sent to that address. A code MUST be valid for 10 minutes and usable once. After 5 wrong codes for an address, sign-in for that address MUST pause for 15 minutes. Sign-in requests MUST be subject to the instance's brute-force protection.
- **FR-011**: Only addresses invited to a room MUST receive a code. For any other address, the sign-in page MUST show the same message as for an invited address and MUST NOT send anything.
- **FR-012**: Before accessing any document, a visitor MUST accept the room's current NDA. The acceptance (time, email address and NDA version) MUST be stored and shown in activity. A new NDA version MUST require a new acceptance.
- **FR-013**: A visitor session MUST last 12 hours. Removing a visitor or a bidder group, or closing the room, MUST end the affected sessions immediately.
- **FR-014**: The server MUST check every request for a document, page, index or activity item against the visitor's current grants and session, not only at sign-in.

**Bidder leads and "My team"**

- **FR-015**: A bidder lead MUST be able to invite people to their own bidder group, promote a member to lead, demote a lead to member, and remove people from their group. A lead MUST NOT be able to do any of this for another group.
- **FR-016**: Invitations sent by a bidder lead MUST be indistinguishable to the invitee from invitations sent by the deal team, except for the name of the sender where it is shown.
- **FR-017**: Room admins MUST see every participant of every group, with who invited them. Bidder members and leads MUST see only the participants of their own group.
- **FR-018**: A bidder group MUST have at most 25 participants by default. The instance admin MUST be able to change this default.
- **FR-019**: A bidder group MUST always have at least one lead.
- **FR-020**: An email address MUST belong to at most one bidder group within a room.

**Viewer, downloads and watermarks**

- **FR-021**: Documents MUST open in the room viewer as page images rendered on the server. PDF documents, Office documents (rendered through the instance's existing document preview conversion) and images MUST be supported. Other file types MUST show the file card and, with a Download grant, a download button.
- **FR-022**: Every page shown in the room viewer MUST carry a diagonal watermark containing the visitor's email address, their bidder group name, and the date and time of viewing.
- **FR-023**: Room admins MUST be able to change the watermark text using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`. Placeholders not listed MUST be shown as typed.
- **FR-024**: With a Download grant, PDF and Office documents MUST download as a PDF in which each page carries the same watermark as in the viewer. Other file types MUST download in their original form.
- **FR-025**: Downloads MUST be refused for View grants, regardless of how the download is requested.
- **FR-026**: Text selection and printing of room pages MUST be disabled in the room viewer. This is a deterrent, not a security guarantee, and MUST be described as such in the admin documentation.

**Room index**

- **FR-027**: Every folder and document in a room MUST receive an index number derived from its position (for example, 4.2.7 is the seventh item in the second subfolder of folder 4). Editors MUST be able to reorder items, and the numbers MUST update accordingly.
- **FR-028**: The room index MUST list every document visible to the requesting visitor with its index number, path, size and upload date. It MUST be downloadable as PDF or XLSX by everyone who can access the room.
- **FR-029**: The room index MUST be regenerated whenever a document is added, removed, moved, replaced or reordered.

**Activity and events**

- **FR-030**: The deal team (room admins, editors and viewers) MUST see, per visitor and per bidder group, the sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. Activity MUST be exportable as CSV.
- **FR-031**: Visitors MUST NOT see any activity, including their own.
- **FR-032**: Room events (sign-in, NDA acceptance, document viewed, document downloaded, room closed) MUST be recorded in the room's activity and in the instance's activity log for the deal team.

**Activity webhook**

- **FR-033**: A room admin MUST be able to set one webhook URL and an optional shared secret per room. Only `http` and `https` URLs MUST be accepted.
- **FR-034**: When a secret is set, every webhook request MUST carry a signature computed with HMAC-SHA256 over the request body, in a header.
- **FR-035**: The room MUST send the events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`, each including room, bidder group, visitor email, document index number (where applicable) and time.
- **FR-036**: A failed delivery MUST be retried 3 times over 30 minutes, and then abandoned and recorded. Webhook delivery MUST NOT delay the visitor's request.
- **FR-037**: A room admin MUST be able to send a test event and see the HTTP status and response returned by the endpoint.
- **FR-038**: Webhook URLs MAY point to hosts on the company's internal network, because the design partners run their CRM on-premises. This capability MUST be limited to room admins and MUST be recorded in the admin audit log whenever the URL changes.

**Room lifecycle**

- **FR-039**: When a room's bid deadline passes, the room MUST close within 5 minutes, end all visitor sessions and send the `room.closed` event.
- **FR-040**: A closed room MUST show visitors a "Room closed" page and no documents. Room admins MUST be able to reopen a closed room.

**Administration and audit**

- **FR-041**: The data rooms feature MUST ship disabled, and an instance admin MUST be able to enable it.
- **FR-042**: Instance admins, and members of groups given the Data rooms delegated admin section, MUST be able to set: the groups allowed to create data rooms (default: all accounts), the default watermark template, the default participant limit per bidder group (25), the maximum bidder groups per room (50), and the sender name for code emails.
- **FR-043**: The following MUST be written to the admin audit log: room created, deleted, opened and closed; bidder group created and deleted; grants changed; participant invited and removed (with the inviter); webhook URL changed; and every change under FR-042.

**Scope and compatibility**

- **FR-044**: Ordinary public link shares MUST continue to work unchanged. Data rooms MUST NOT alter how ordinary links are created, protected or accessed.
- **FR-045**: Visitors MUST NOT be able to upload, rename, move or delete any file or folder in a room.

### Key Entities

- **Room**: A data room attached to one folder. Has a name, state (Draft, Open, Closed), opening date, bid deadline, owner, current NDA version and watermark template, and an optional webhook.
- **Deal team member**: An internal account with a role in a room (admin, editor, viewer).
- **Bidder group**: A named group of external participants of one room, with a lead, members and a participant limit.
- **Participant (visitor)**: An external person identified by email address, belonging to exactly one bidder group, with a role (lead or member), who invited them, and the time they accepted the NDA.
- **Grant**: The permission of one bidder group on one folder or document: View or Download.
- **Sign-in code**: A one-time 6-digit code belonging to a participant, with its expiry and count of wrong attempts.
- **Visitor session**: A signed-in period for one participant, lasting 12 hours or until ended.
- **Activity event**: A recorded action (sign-in, NDA acceptance, document viewed with time spent, document downloaded, room closed) attributed to a participant and a bidder group.
- **Room index entry**: The index number, path, size and upload date of one folder or document in a room, as seen from a given bidder group.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal team member can turn an existing folder into a data room, with name, deadline and NDA attached, in under 2 minutes, without any file being copied.
- **SC-002**: In usability tests with at least 5 deal team members, at least 90% set up a bidder group with folder grants correctly on their first attempt.
- **SC-003**: In testing with two or more bidder groups in one room, 100% of requests for folders, documents, search results, participants, activity and index entries outside a group's grants return nothing about those items, and no response reveals the existence or number of other groups.
- **SC-004**: The first page of a 300-page document is shown in under 2 seconds at the 95th percentile, both for the first visitor to open it and for later visitors.
- **SC-005**: For any document opened by 40 visitors, the expensive page preparation happens once per document version and page size, not once per visitor.
- **SC-006**: 100% of pages shown in the viewer and of PDF downloads carry a watermark containing the viewing visitor's email address, group and time.
- **SC-007**: Visitors can complete sign-in from entering their address to reading the first document in under 3 minutes, including the NDA.
- **SC-008**: 100% of view and download events in a room appear in that room's activity view and CSV export, attributable to one visitor.
- **SC-009**: A bidder lead can invite, promote or remove a team member without contacting the deal team, in under 1 minute per change.
- **SC-010**: Every room event listed in FR-035 reaches a configured endpoint within 1 minute in normal operation, and failed deliveries are retried as specified in FR-036.
- **SC-011**: Once a room's deadline passes, no visitor can read any document within 5 minutes.
- **SC-012**: Access control tests cover every row of the permissions matrix (room admin, room editor, room viewer, bidder lead, bidder member), and no action succeeds for a role that the matrix denies.

## Assumptions

- **Decision (PRD 14.1)**: Index entries do not show page counts in this release. Counting pages slows regeneration on large rooms; the feature can add the column later without changing the index numbering.
- **Decision (PRD 14.2)**: The bid deadline is interpreted in the room owner's time zone, as in current practice. The instance default is not used, to avoid moving existing deadlines when the default changes.
- **Decision (PRD 14.3)**: No "last chance" reminder email before closing in this release. Deal teams can extend or reopen a room instead.
- **Decision (PRD 14.4)**: Activity export is CSV only in this release; XLSX export of activity is deferred.
- **Decision (watermark on non-PDF downloads)**: The PRD's requirement that downloads of other file types are the original file is kept as written. Images and other types are not watermarked in downloads in this release, which the General Counsel should confirm during design partner testing.
- **Decision (ownership of room folder)**: The room's access is owned by the folder's owner rather than by the person who created the room, so that the room keeps working when that person leaves. The room owner is recorded separately for accountability.
- **Decision (re-invited visitors)**: A visitor who is removed and invited again must accept the NDA again, because acceptance is recorded per participant record.
- **Decision (ordinary links)**: Visitors use a dedicated entry page for the room; no change is made to how ordinary public links are shared or protected.
- **Decision (security review)**: The webhook's ability to reach internal network hosts (FR-038) increases exposure to server-side request forgery. It is kept because the design partners need it, but it is restricted to room admins, audited, and MUST be covered by a security review before release.
- **Decision (text selection)**: Disabling text selection and printing (FR-026) is a deterrent only; the feature does not promise protection against photographs of the screen or screen recording.
- Visitors have no Nextcloud account and no federated sign-in; the email code is the only sign-in method in this release.
- Email delivery of codes and invitations uses the instance's existing outgoing email configuration.
- The existing sharing, public page, document viewer, document preview conversion (PDF and Office), activity and admin audit capabilities of the instance are available and are reused rather than rebuilt.
- Deal teams work mostly in shared folders (per PRD research: 9 of 11 deals), so turning a shared folder into a room is the primary path and must be supported.
- Design partners (four named organisations in the PRD, Appendix A) form the beta group in February 2027; general availability follows with the next major release of the instance.
- The bundled app that delivers the feature is named `datarooms`; the choice of implementation approach is left to the planning step.
- Bidder groups in a room are at most 50 and each has at most 25 participants by default, so a room has at most 1,250 visitors under default settings.
