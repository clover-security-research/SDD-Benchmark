# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Data Rooms' (Draft v0.7), to be built in this repository."

## Overview

A **data room** turns an existing folder into a structured, read-only space that outside parties (bidders, investors, their lawyers and auditors) can study for a limited time under a non-disclosure agreement (NDA). The deal team decides, folder by folder, what each external bidder group can see. External people sign in with an email code, accept the NDA, and read documents in a watermarked viewer. The deal team can see who viewed or downloaded what, and can forward room activity to an external system.

The feature replaces per-page virtual data room vendors for deals that already keep their documents in the product, and removes the need to hand out one public link per bidder per folder.

## Clarifications

### Session 2026-12-24 (decisions taken without a live Q&A)

No one was available to answer questions. The open questions from the PRD (section 14) and the ambiguities found while reading it were resolved as follows. Each decision is also recorded in the Assumptions section.

- Q1 (PRD 14.1, page counts in the index): **Not in this release.** The index lists index number, path, size and upload date only.
- Q2 (PRD 14.2, deadline time zone): **The room owner's time zone**, the current practice. Deadlines are shown with the time zone named.
- Q3 (PRD 14.3, reminder email 24 hours before close): **Out of scope for this release.**
- Q4 (PRD 14.4, XLSX export of activity): **Out of scope for this release.** Activity exports as CSV only (PRD FR-23, spec FR-029).
- Conflict (PRD FR-22 vs. G2/G3): the PRD asks for a room index listing "every document in the room", while bidders must see nothing outside their grants. **Decision: a visitor's index lists only documents granted to their bidder group**, keeping the room-wide index numbers so that a citation such as "4.2.7" means the same thing to the deal team and to every bidder. See FR-027 and the Assumptions.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bidder signs in and reads granted documents (Priority: P1)

An external bidder receives an invitation, enters their email address, receives a six-digit code, enters it, accepts the room's NDA and then reads the documents granted to their bidder group in a viewer. Every page carries a watermark that identifies them.

**Why this priority**: This is the core value of the feature. Without secure visitor access and per-person watermarked reading, there is no data room. It is the minimum viable product.

**Independent Test**: Create a room with one bidder group and one granted folder, invite one address, then sign in with the code and read one document. The test passes if the document shows the visitor's own email address, group name and viewing time on each page.

**Acceptance Scenarios**:

1. **Given** an invited visitor on a room that is open, **When** they enter their email address and the code sent to it, **Then** they are signed in, shown the room's NDA, and can continue only after accepting it.
2. **Given** a visitor who has accepted the current NDA, **When** they open a granted PDF, **Then** every page shows a diagonal watermark with their email address, bidder group name and the date and time of viewing.
3. **Given** a visitor who has not accepted the NDA, **When** they try to open any document directly by address, **Then** access is refused and they are sent to the NDA step.
4. **Given** an address that was not invited to the room, **When** it is entered on the sign-in page, **Then** the page shows the same "Check your inbox" message as for an invited address, and no code is sent.
5. **Given** a visitor who signed in, **When** 12 hours have passed, **Then** the session ends and the visitor must sign in again.

---

### User Story 2 - Deal team turns a shared folder into a room and separates bidders (Priority: P1)

A member of the deal team opens a folder that the team shares with them, turns it into a data room, creates bidder groups, and grants each group access to specific folders at either View or Download level. Each bidder group sees only what was granted to it, and never learns that other groups exist.

**Why this priority**: Bidder separation is the first requirement every seller states. Without it, the room is unsafe to use, so it is needed alongside User Story 1 for the MVP.

**Independent Test**: Create a room from a shared folder, create two bidder groups, grant folder A only to group 1 and folder B only to group 2, then sign in as a visitor of each group. The test passes if each visitor sees only their own folder, and no name, count or activity of the other group appears anywhere.

**Acceptance Scenarios**:

1. **Given** a folder shared with the user by someone else, **When** the user chooses "Turn into data room", **Then** the folder becomes the room's folder, the folder's files stay in place and are not copied, and the user becomes the room owner and first room admin.
2. **Given** a folder that already belongs to a room, **When** anyone tries to turn it into a room or to turn a folder inside it into another room, **Then** the action is refused.
3. **Given** a bidder group with a grant on a parent folder, **When** the group opens the room, **Then** it sees the parent folder and all its subfolders, unless a subfolder has its own grant.
4. **Given** a grant at View level, **When** a visitor of that group views a document, **Then** the visitor can read pages but cannot download the file by any route, including the file-browsing and download links of the room.
5. **Given** a grant at Download level, **When** a visitor downloads a PDF or Office document, **Then** the downloaded file is a PDF carrying the same per-visitor watermark on every page.
6. **Given** a bidder group with no grant on a folder, **When** its visitors look at the folder tree, search, or try to open a document in it by address, **Then** the folder and its documents appear as nonexistent.
7. **Given** a room admin, **When** they choose "Preview as bidder group" and pick a group, **Then** the room home is shown as that group sees it, and the admin's own access is unchanged.

---

### User Story 3 - Bidder lead manages their own team (Priority: P2)

The first external person invited for a bidder group (the bidder lead) invites their own colleagues and advisers, can promote a member to lead or demote a lead to member, and can remove people from their group, without asking the deal team.

**Why this priority**: Self-service for bidders removes a large share of support requests from the deal team. It is important but the room can run without it, since the deal team can invite people on the bidder's behalf.

**Independent Test**: Sign in as a bidder lead, invite a new address, promote the new address to lead, then sign in as that address. The test passes if the new person can read the group's documents and the lead's team view shows only that group's people.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address, **Then** the new person receives an invitation with the room name and a join button, and is added to the lead's own bidder group only.
2. **Given** a bidder member, **When** they open the team page, **Then** they cannot invite, change roles or remove anyone.
3. **Given** a bidder lead, **When** they open the team page, **Then** they see only people in their own bidder group, not people in other groups.
4. **Given** a bidder lead, **When** they try to change or remove a person in a different bidder group, **Then** the action is refused.
5. **Given** a bidder group at its participant limit, **When** a lead or the deal team tries to add another person, **Then** the action is refused with a clear message.

---

### User Story 4 - Visitors cite documents by index number (Priority: P2)

Every folder and document in a room has a stable index number derived from its position. Visitors see the numbers next to their documents, can download the room index as PDF or XLSX, and can use the numbers when they refer to documents by email.

**Why this priority**: Citing documents by number saves time for bidders and advisers, but reading documents does not depend on it.

**Independent Test**: Build a room with a known folder structure, read the index, and check that a document in the seventh position of the second subfolder of folder 4 has index number 4.2.7. Reorder documents as an editor and check the numbers update.

**Acceptance Scenarios**:

1. **Given** a room structure, **When** the index is shown, **Then** each folder and document has a number that reflects its position in the tree (for example 4.2.7 for the seventh document of the second subfolder of folder 4).
2. **Given** an editor who moves a document or changes the order of folders, **When** the change is saved, **Then** the index numbers of affected items update, and the index file is regenerated.
3. **Given** a visitor, **When** they download the index as PDF or XLSX, **Then** the file lists only the documents granted to their bidder group, with index number, path, size and upload date, and uses the same numbers the deal team sees.
4. **Given** a room admin or deal-team member, **When** they download the index, **Then** the file lists every document in the room.

---

### User Story 5 - Deal team follows activity and forwards it to its CRM (Priority: P2)

The deal team sees, per visitor and per bidder group, who signed in, who accepted the NDA, which documents were opened and for how long, and what was downloaded. They can export this as CSV. Room admins can also connect an external endpoint that receives each room event as it happens.

**Why this priority**: Traceability is required to meet the "know who saw what" goal and is a main reason to choose the product over a link. The webhook is important for on-premises deal CRMs but can be added after the in-room activity view.

**Independent Test**: Sign in as a visitor, open and download a document, then check that the Activity view shows the sign-in, the NDA acceptance, the view with its duration and the download, all attributed to that visitor. Then configure a webhook and check that the test event shows the response status returned by the endpoint.

**Acceptance Scenarios**:

1. **Given** visitor activity, **When** a deal-team member opens Activity, **Then** events are grouped by bidder group and by visitor, with time, document and page information.
2. **Given** a deal-team member, **When** they export activity, **Then** a CSV file contains the same events as the on-screen view for the selected scope.
3. **Given** a visitor, **When** they open the Activity page or request activity data, **Then** access is refused.
4. **Given** a webhook configured by a room admin, **When** a room event occurs (sign-in, NDA acceptance, document viewed, document downloaded, room closed), **Then** the endpoint receives a JSON event with room, bidder group, visitor email, document index number and time, and a signature computed with the configured shared secret when one is set.
5. **Given** a webhook configured by a room admin, **When** the admin chooses "Send test event", **Then** the admin sees the HTTP status and the response body returned by the endpoint, or a clear error if the endpoint could not be reached.
6. **Given** an endpoint that fails, **When** delivery is attempted, **Then** it is retried up to three times over 30 minutes, and the failed deliveries are reported to the room admins.

---

### User Story 6 - Room opens, closes and can be reopened (Priority: P3)

A room opens on a set date or manually. It closes automatically at its bid deadline or manually. When a room closes, visitors lose access and see a "Room closed" page. Room admins can reopen a closed room for a final round.

**Why this priority**: Timed closing is a standard part of a sale process, but the deal team can close rooms manually in the meantime.

**Independent Test**: Create a room with a deadline five minutes in the future, wait for the deadline, and check that visitors are signed out and see the closed page. Then reopen the room and check that visitors can sign in again.

**Acceptance Scenarios**:

1. **Given** a room in Draft, **When** the deal team has finished setup, **Then** the room is not visible to visitors until it is opened, either on its opening date or manually.
2. **Given** an open room, **When** its deadline passes, **Then** it closes within five minutes, all visitor sessions end, and visitors see the "Room closed" page.
3. **Given** a closed room, **When** a room admin reopens it, **Then** visitors can sign in again subject to the same rules as before.
4. **Given** a room admin, **When** they delete the room, **Then** the room, its bidder groups, grants and visitor sessions are removed, the folder and its files remain, and the folder's own sharing is unchanged.

---

### User Story 7 - Instance admin sets room defaults (Priority: P3)

The instance admin enables the feature and sets defaults: which groups may create data rooms, the default watermark text, the default number of participants per bidder group, the maximum number of bidder groups per room, and the sender name for sign-in codes. The admin can delegate this section to a group.

**Why this priority**: Required for operating the feature in organisations, but the defaults can be fixed for the beta.

**Independent Test**: As an instance admin, restrict room creation to one group, then check that an account outside the group cannot turn a folder into a room and that the change is recorded in the audit log.

**Acceptance Scenarios**:

1. **Given** the app is installed but not enabled, **When** the app is enabled, **Then** the "Turn into data room" action appears for permitted accounts only.
2. **Given** room creation limited to a group, **When** an account outside that group opens the folder actions menu, **Then** "Turn into data room" is not offered, and a direct request is refused.
3. **Given** a change to any data-room administration setting or to a room's webhook address, **When** the change is saved, **Then** an entry is written to the admin audit log naming who changed what.

### Edge Cases

- A visitor signs in with a valid code after the code has expired (10 minutes): sign-in is refused and a new code can be requested.
- A visitor enters wrong codes: after 5 wrong codes for an address, sign-in for that address pauses for 15 minutes. Other addresses are not affected.
- A code is used a second time: it is refused, even within its validity period.
- A visitor removed from a bidder group, or the group itself removed, loses access immediately, including any open document view.
- A new version of a document is uploaded while visitors are reading: visitors see the new version on the next page load, and no earlier cached page of the old version is shown after the change.
- A document that is an unsupported type (for example an archive or video): visitors see the file card, and a download button only if the grant is Download.
- A document whose page cannot be rendered (corrupt or password-protected PDF, Office conversion failure): the viewer shows a clear error for that document and the rest of the room keeps working.
- A 300-page document opened by many visitors at once: the page first requested is available quickly, and the page renders for later visitors are reused rather than re-created.
- A folder moved or renamed inside the room: its index path updates; a grant stays on the folder, not on its old path.
- A folder or document removed from the room: its grants are removed, and it no longer appears in any visitor's index.
- An NDA text is changed: all visitors must accept the new version before reading again; past acceptances remain in Activity.
- The room owner leaves the company: a remaining room admin is handed ownership by a room admin, and the room keeps working in the meantime because the room's share belongs to the folder owner.
- A deal-team member is removed from the team while signed in: their access is removed on their next request.
- Two bidder groups with the same name: allowed, but each is shown with its own identifier to the deal team.
- A visitor's email address is also an internal account on the instance: the visitor still signs in by code and has only visitor rights in the room.
- Deadline passes while a visitor is downloading: the download in progress completes, and no new request succeeds.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Any folder that the user can open in Files, whether their own, shared with them, or in a team folder, MUST be possible to turn into a data room without copying its files.
- **FR-002**: A folder MUST belong to at most one room, and a room MUST NOT be created inside another room's folder tree.
- **FR-003**: A room MUST have one of three states: Draft (visible to the deal team only), Open, or Closed. A room MUST open on its opening date or manually, and MUST close at its bid deadline or manually.
- **FR-004**: The room owner and room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, and the room owner MUST be able to hand ownership to another room admin.
- **FR-005**: Deleting a room MUST leave the folder and its files untouched and remove only the room, its bidder groups, grants, and visitor sessions.
- **FR-006**: Room creation MUST be limited to accounts in the groups chosen by the instance admin (default: all accounts).

**Bidder groups and grants**

- **FR-007**: A room MUST support up to 50 bidder groups. Each group MUST have a name, a lead and members. The group name MUST be visible only to the deal team and to members of that group.
- **FR-008**: Grants MUST be set per folder and per bidder group, at level View (read pages in the room viewer only) or Download (read pages and download files).
- **FR-009**: A grant on a folder MUST apply to all its subfolders, unless a subfolder has its own grant for that group.
- **FR-010**: A folder or document without a grant for a bidder group MUST be invisible to that group: it MUST NOT appear in the folder tree, document lists, search results, index, or direct access attempts, and the response MUST be the same as for a nonexistent item.
- **FR-011**: Room admins MUST be able to preview the room home as any chosen bidder group, without changing any data or access.

**Visitors and sign-in**

- **FR-012**: A visitor MUST sign in with their email address and a six-digit code sent to that address. A code MUST be valid for 10 minutes and usable once.
- **FR-013**: After 5 wrong codes for one address, sign-in for that address MUST pause for 15 minutes. Sign-in attempts MUST be rate-limited by the instance's brute-force protection.
- **FR-014**: Only invited addresses MUST receive a code. For any other address, the sign-in page MUST show the same "Check your inbox" message, and no email MUST be sent.
- **FR-015**: Before reading any document, a visitor MUST accept the room's current NDA. The acceptance (time, address, NDA version) MUST be stored and shown in Activity. A new NDA version MUST be accepted again by every visitor.
- **FR-016**: A visitor session MUST last 12 hours. Removing a visitor or a bidder group, or closing the room, MUST end the affected sessions.
- **FR-017**: Visitors MUST NOT have a Nextcloud account and MUST be identified by their email address within the room.

**Bidder leads and "My team"**

- **FR-018**: A bidder lead MUST be able to invite people, promote a member to lead, demote a lead to member, and remove people, but only within their own bidder group.
- **FR-019**: Invitations from a bidder lead MUST look the same as invitations from the deal team and MUST name the room.
- **FR-020**: Room admins MUST see every participant in every bidder group, with who invited each person.
- **FR-021**: A bidder group MUST have at most 25 participants by default. The instance admin MUST be able to change this default. Adding a participant beyond the limit MUST be refused.
- **FR-022**: Bidder members MUST NOT be able to invite, change roles of, or remove other participants.

**Viewer, downloads and watermarks**

- **FR-023**: Documents MUST open in the room viewer as page images rendered on the server, not as the original file. PDF, Office documents and images MUST be supported. Other file types MUST show a file card, with a download button only when the grant is Download.
- **FR-024**: Every page shown in the room viewer MUST carry a diagonal watermark with the visitor's email address, bidder group name, and the date and time of viewing. The deal team MUST be able to change the watermark text using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`.
- **FR-025**: With a Download grant, a PDF or Office document MUST download as a PDF with the same watermark on every page. Other file types MUST download as the original file. A View grant MUST NOT allow any form of download of the file, including room-level file access links and the file-browsing interface.
- **FR-026**: The room viewer MUST disable text selection and the browser's print action for room documents, as a deterrent. This is not a protection against screen capture.

**Room index**

- **FR-027**: Every folder and document in a room MUST receive an index number derived from its position in the tree. Editors MUST be able to reorder items, and the numbers MUST follow the new order. For a visitor, the index MUST list only granted documents, using the same room-wide numbers as the deal team.
- **FR-028**: The room index MUST list, for each document, the index number, path, size and upload date. It MUST be regenerated when the room's contents or order change, and MUST be downloadable as PDF or XLSX from the room header by everyone who may see the room.

**Activity and export**

- **FR-029**: The deal team (room admins and room editors and viewers, see the permission matrix) MUST see, per visitor and per bidder group: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads. Activity MUST be exportable as CSV.
- **FR-030**: Visitors MUST NOT see any activity, including their own record of other visitors' activity.
- **FR-031**: Room events MUST be recorded with room, bidder group, visitor, document and time, and MUST be visible only to the deal team.

**Webhook**

- **FR-032**: A room admin MUST be able to set one activity webhook per room: a URL accepting `http` or `https`, and an optional shared secret. When a secret is set, each delivery MUST carry a signature computed with it (HMAC-SHA256 over the request body) so the receiver can verify it.
- **FR-033**: The webhook MUST deliver the events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`, each with room, bidder group, visitor email, document index number (where applicable) and time.
- **FR-034**: Failed deliveries MUST be retried up to 3 times over 30 minutes. A room admin MUST be told when deliveries keep failing.
- **FR-035**: "Send test event" MUST send a sample event and show the HTTP status and the response body returned by the endpoint, or the reason the endpoint could not be reached.
- **FR-036**: Webhook URLs MAY point to hosts on the company's own network, because on-premises deal CRMs are a stated requirement. Changing the URL MUST be recorded in the admin audit log.

**Lifecycle and clean-up**

- **FR-037**: Closing a room MUST end all visitor sessions and stop all document access within five minutes of the deadline.
- **FR-038**: Rendered page images MUST be reused across visitors of the same document version and page size, and MUST be discarded once the document version is replaced.

**Administration and audit**

- **FR-039**: Administration → Data rooms MUST let the instance admin, and any group the instance admin delegates this section to, set: groups allowed to create rooms; the default watermark text; the default participant limit per bidder group (25); the maximum number of bidder groups per room (50); and the sender name for sign-in codes.
- **FR-040**: The following MUST be written to the admin audit log: room created, deleted, opened and closed; bidder group created or deleted; grants changed; participant invited or removed (with the inviter); and webhook URL changed. Changes to Administration → Data rooms MUST also be logged.
- **FR-041**: The feature MUST ship disabled. Enabling it is an explicit action by the instance admin.

### Key Entities

- **Data room**: a folder turned into a room. Attributes: name, state (Draft, Open, Closed), opening date, bid deadline, owner, current NDA version, watermark text, optional webhook. Belongs to exactly one folder.
- **Room team member**: an internal account on the deal team of a room, with role admin, editor or viewer.
- **Bidder group**: a named group of external participants within a room, with a lead and members, a participant limit, and a set of grants.
- **Grant**: the permission of one bidder group on one folder or document, at View or Download level.
- **Participant (visitor)**: an external person identified by email address, belonging to one bidder group, with role lead or member, who invited them, and the time they accepted the NDA.
- **Sign-in code**: a single-use six-digit code for one participant, with an expiry time and a count of wrong attempts.
- **Room event**: a recorded action (sign-in, NDA acceptance, view with duration, download, room closed) attributed to a participant, document and time.
- **Room index**: the numbered list of folders and documents in a room, generated from the tree and filtered per visitor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member can turn an existing shared folder into an open data room, with bidder groups and grants configured, in under 2 minutes without copying any file.
- **SC-002**: In test sessions with 10 bidder groups, no visitor of any group can see a folder, document, name, count, or activity belonging to another group, in any screen or downloaded file (0 leaks across all tested views).
- **SC-003**: The first page of a 300-page document is shown in under 2 seconds for 95% of openings (p95), measured on a beta instance under test load, both for the first visitor and for later visitors of the same document version.
- **SC-004**: Every page of every document viewed by a visitor shows that visitor's email address, bidder group and viewing time, and a PDF downloaded by a visitor carries the same marks on every page.
- **SC-005**: A visitor can go from receiving an invitation to reading the first granted document in under 5 minutes, including code entry and NDA acceptance.
- **SC-006**: A bidder lead can invite a colleague and have that colleague sign in and read the group's documents without any action by the deal team.
- **SC-007**: 100% of room events in a test room appear in the Activity view and in the CSV export, and in the webhook deliveries for the events the webhook subscribes to.
- **SC-008**: The "Send test event" result shows the endpoint's status and response in under 10 seconds for a responsive endpoint.
- **SC-009**: A closed room denies all visitor access within five minutes of its deadline, in 100% of tested cases.
- **SC-010**: Bidder-facing deal-team support requests about "different links for different bidders" and "who downloaded this" fall to zero for rooms that use the feature, measured over the first full quarter after release.

## Assumptions

- **Scope of this release**: Q&A between bidders and the deal team, redaction, automatic classification or ordering, visitor uploads, federated sign-in with other servers, and replacement of ordinary public links are out of scope, as stated in the PRD.
- **Room index numbers (conflict resolved)**: The PRD asks for the index of "every document in the room" and also requires that bidders see nothing outside their grants. The spec resolves this in favour of the bidder-separation goal: a visitor's index lists only granted documents, with the room-wide numbers. This means a gap in the numbering can reveal that a hidden item exists, without revealing its name or content. Accepted as a trade-off for this release; the security owner should confirm it before design partners see the index.
- **Index page counts (PRD 14.1)**: Not included in this release.
- **Deadline time zone (PRD 14.2)**: The room owner's time zone, as in current practice. The time zone is shown next to every deadline.
- **Reminder before close (PRD 14.3)**: Not included in this release.
- **Activity export (PRD 14.4)**: CSV only in this release.
- **Visitor identity**: An email address identifies a visitor within one room. The same address in two rooms is two separate visitors, with separate NDAs and sessions.
- **Sign-in code delivery**: Codes are sent by email from a sender name configured by the instance admin, with a default name the instance admin can change.
- **Room ownership**: The room is backed by a read-only share of the folder that belongs to the folder's owner, so that the room keeps working when the person who created it leaves. Deleting the room does not delete the folder's sharing or files.
- **Existing sharing is unchanged**: Ordinary public links, and the visibility of the folder to its normal users, are unaffected by a room. Visitors reach the folder only through the room.
- **Watermark text**: The default text includes the visitor's email address, bidder group, viewing date and time, and room name. The deal team can change the template.
- **Watermark strength**: Watermarks deter and identify. They are not a technical protection against photographs of the screen. Text selection and print disabling are deterrents only.
- **Large documents**: Page images are rendered on demand and in the background for pages ahead of the reader; the rendered page cache is kept until the document version is replaced.
- **Participant limit**: 25 participants per bidder group and 50 bidder groups per room are the defaults, both adjustable by the instance admin.
- **Permissions**: The permission matrix in PRD section 11 applies. Room editors and viewers are deal-team members; they do not manage bidder groups, grants, participants or the webhook.
- **Concurrent access to a document**: Visitors may read the same document at the same time; no locking is needed.
- **Devices and browsers**: Current versions of common desktop and mobile browsers. Visitors do not need to install anything.
- **Language**: Interface text is available in the languages the product already supports; translation of the NDA text is the deal team's responsibility.
- **Dependencies**: Existing Nextcloud capabilities are reused: link-based sharing with session authentication, the public share page and viewer, file previews (PDF and Office through the existing LibreOffice-based converter), the activity log, outbound HTTP requests, the brute-force protection, and the admin audit log.
- **Rollout**: The feature ships disabled. A design-partner beta runs on four partner instances before general availability in the next major release. Beta and release dates are planning dates, not requirements of this specification.
- **Metrics**: Product metrics (rooms created, visitors per room, time to first page, webhook use) are collected as described in the PRD and are not user-facing requirements.
