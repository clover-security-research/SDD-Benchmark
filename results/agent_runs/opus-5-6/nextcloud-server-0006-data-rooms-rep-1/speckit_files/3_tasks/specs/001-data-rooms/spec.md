# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Data Rooms (Draft v0.7, 3 December 2026)": turn any Nextcloud folder into a data room in which external bidder groups, signed in by email code and bound by an NDA, read watermarked documents folder by folder, while the deal team controls access and follows activity in the room and in its deal CRM. Target release: Nextcloud 36 (design-partner beta 4 February 2027, feature freeze 18 February 2027).

## Overview

Companies that are sold, raise money or run a large tender open a *data room*: a structured set of folders that outside parties study for a few weeks under an NDA. Customers who already keep these documents in Nextcloud currently copy them to a per-page vendor or hand out dozens of untracked public links. Data Rooms lets them open the room where the documents already are.

**Goals**

- **G1**: Any deal folder becomes a room in under two minutes, without copying files.
- **G2**: The deal team decides folder by folder what each bidder group sees, and a group sees nothing else.
- **G3**: Bidder groups never learn about each other.
- **G4**: Every page view and download is attributable to one person.
- **G5**: Bidder leads run their own team.
- **G6**: Documents open fast.

**Roles**

| Role | Who |
|---|---|
| Instance admin | Administers the Nextcloud instance; enables the feature and sets defaults |
| Folder owner | The account (or team folder) the room folder belongs to; often not the person who opens the room |
| Room owner | The account that turned the folder into a room; its first room admin |
| Room admin | Manages settings, bidder groups, grants, participants, integrations, and opening and closing |
| Room editor | Internal account that organises documents and index order |
| Room viewer | Internal account that reads documents and follows activity |
| Bidder lead | External person who reads documents and manages their own group's team |
| Bidder member | External person who reads documents granted to their group |

Room admins, editors and viewers are the **deal team**. Bidder leads and members are **visitors**; they have no Nextcloud account and are identified by email address.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing folder (Priority: P1)

Marc opens the *Project Falcon* folder that the M&A team shares with him, picks **Turn into data room**, names the room, sets the bid deadline, uploads the NDA text, and adds colleagues to the deal team.

**Why this priority**: Nothing else works without a room, and 9 of 11 researched deals run from a folder the user does not own.

**Independent Test**: Create a room from an owned folder, a shared folder and a team folder. Check that the deal team can use the room and that no file was copied or moved.

**Acceptance Scenarios**:

1. **Given** a folder shared with Marc with permission to share it onward, **When** he turns it into a room, **Then** a Draft room exists with Marc as room owner, and the folder and its files are unchanged.
2. **Given** a folder shared with Marc *without* permission to share it onward, **When** he tries to turn it into a room by any means, **Then** the request is refused and nothing is created.
3. **Given** a folder that is, contains, or lies inside an existing room's folder, **When** a user tries to turn it into a room, **Then** it is refused, without naming the other room unless the user is on its deal team.
4. **Given** a Draft room, **When** a room admin adds an internal account as editor, **Then** that account can read the room and change the index order but cannot change settings, grants or participants.
5. **Given** Marc opened a room in a folder owned by someone else, **When** he leaves the deal team after handing over ownership, **Then** the room continues to work.
6. **Given** Marc opened a room in a folder owned by Lena, **When** the room is created, **Then** Lena is notified, can see that the room exists and who runs it, and can end it.
7. **Given** a room, **When** a room admin deletes it, **Then** all visitor access ends and the folder and files remain.

---

### User Story 2 - Decide what each bidder group sees (Priority: P1)

Sophie creates three bidder groups, grants them folders as **View** or **Download**, checks the result with **Preview as bidder group**, and invites one lead per group.

**Why this priority**: Separation between bidders is the first thing every seller asks for, and a leak here defeats the product.

**Independent Test**: Give two groups different grants, then compare what each can discover and retrieve through every way of reaching the room.

**Acceptance Scenarios**:

1. **Given** Northwind has View on *4 Commercial* and no other grant, **When** a Northwind visitor browses, searches, downloads the index or requests any other document directly, **Then** only *4 Commercial* and its contents are available and everything else behaves as if it did not exist.
2. **Given** a Download grant on a folder and a View grant on one of its subfolders, **When** a visitor opens the subfolder, **Then** its documents can be viewed but not downloaded.
3. **Given** a grant on a folder and *No access* set on one of its subfolders, **When** a visitor browses, **Then** the subfolder does not appear.
4. **Given** a group is granted only its own subfolder of *6 Bidder-specific*, **When** its visitor browses, **Then** they see that subfolder, but neither the name of the parent nor any sibling.
5. **Given** a room admin uses *Preview as bidder group*, **When** the room home loads, **Then** it shows exactly what that group's visitors would see, and no visitor activity is recorded.
6. **Given** a visitor has a document open, **When** a room admin removes the grant, **Then** the visitor's next request for any page or download of it is refused.

---

### User Story 3 - Sign in and accept the NDA (Priority: P1)

Jana clicks **Join room** in her invitation, enters her email address, types the 6-digit code she receives, accepts the NDA and lands on the room home.

**Why this priority**: This is the only way for external people to enter, and all attribution depends on it.

**Independent Test**: Invite an address, sign in with a mailed code, accept the NDA, and confirm that nothing in the room can be reached before both steps are complete.

**Acceptance Scenarios**:

1. **Given** an invited address and an Open room, **When** Jana enters a valid code and accepts the NDA, **Then** she sees the folders granted to her group, the room index and the bid deadline.
2. **Given** an address that was not invited, **When** it is entered, **Then** the page shows the same *Check your inbox* message, nothing is sent, and no later behaviour reveals that the address was not invited.
3. **Given** a code that was already used or is older than 10 minutes, **When** it is entered, **Then** sign-in fails.
4. **Given** 5 wrong codes for an address, **When** another code is entered or requested, **Then** sign-in for that address stays paused for 15 minutes, even with a new code.
5. **Given** someone holds the room's link but has not signed in, **When** they use it in any way, including ways that work for ordinary public links, **Then** they get no document, file name or folder name.
6. **Given** Jana is signed in, **When** a new NDA version is published, **Then** she must accept it before she sees anything further.
7. **Given** Jana is signed in, **When** she or her group is removed, the room closes, or 12 hours pass, **Then** her next request is refused.

---

### User Story 4 - Read and download watermarked documents (Priority: P1)

Jana opens *Audited accounts 2025.pdf* in the room viewer. Every page carries her email address, group and the time. Where she has a Download grant, the downloaded PDF carries the same watermark.

**Why this priority**: Reading documents traceably and quickly is the core value for both sides.

**Independent Test**: Have two visitors from different groups open and download the same document, one after the other, and check that every page carries only the current reader's details.

**Acceptance Scenarios**:

1. **Given** a visitor with View, **When** they open a PDF, Office document or image, **Then** every page shows a diagonal watermark with their own email, group name and the viewing time.
2. **Given** a visitor from Ostara has just read a document, **When** Jana from Northwind opens it, **Then** her pages carry only her details and no trace of the Ostara visitor.
3. **Given** a Download grant, **When** a visitor downloads a PDF or Office document, **Then** they receive a PDF watermarked on every page with their details, and never the unmarked original.
4. **Given** a View grant, **When** a visitor attempts to obtain the file or an unmarked preview by any route, **Then** it is refused.
5. **Given** an unsupported file type, **When** a visitor opens it, **Then** a file card is shown, with a download button only if they have a Download grant.
6. **Given** a 300-page document, **When** a visitor opens it, **Then** the first page appears in under 2 seconds in 95% of openings.

---

### User Story 5 - Cite documents by index number (Priority: P2)

Jana cites *4.2.7* to her lawyer. Both find the same document in the index, which either can download as PDF or XLSX.

**Why this priority**: Professional users expect it, but documents can be read without it.

**Independent Test**: Build a room with nested folders, reorder items, and compare the index downloaded by the deal team with the one downloaded by each group.

**Acceptance Scenarios**:

1. **Given** the seventh document of the second subfolder of folder 4, **When** anyone allowed to see it views it, **Then** it is numbered *4.2.7*.
2. **Given** an editor reorders or adds documents, **When** the index is next viewed or downloaded, **Then** the numbers reflect the new order.
3. **Given** Northwind and Ostara have different grants, **When** a visitor from each downloads the index, **Then** each file lists only documents granted to that visitor's group, with no names, paths, counts or totals for anything else.
4. **Given** a deal-team member downloads the index, **Then** it lists every document in the room.

---

### User Story 6 - Bidder leads manage their own team (Priority: P2)

On *My team*, Jana invites two colleagues and a tax adviser, makes one colleague a second lead, and later removes the adviser.

**Why this priority**: It removes the deal team as a bottleneck, though the deal team can invite everyone in the meantime.

**Independent Test**: As a lead, manage people in the own group, then attempt the same actions against another group's participants and confirm they fail.

**Acceptance Scenarios**:

1. **Given** Jana leads Northwind, **When** she invites an address, **Then** the person joins Northwind as a member and receives the same invitation as one sent by the deal team.
2. **Given** Jana leads Northwind, **When** she tries to list, invite into, change or remove participants of another group, including by altering a request, **Then** it fails exactly as if that group or person did not exist.
3. **Given** a bidder member who is not a lead, **When** they attempt any team management action, **Then** it is refused.
4. **Given** the tax adviser is already a participant of Ostara, **When** Jana invites them, **Then** she sees an ordinary successful invitation and nothing hints at the other participation.
5. **Given** a group has 25 participants, **When** a lead invites another person, **Then** the invitation is refused with an explanation of the limit.
6. **Given** a group has one lead, **When** that lead tries to step down or be removed by a visitor, **Then** it is refused until another lead exists.
7. **Given** a lead invited someone, **When** a room admin opens *Participants*, **Then** the person is listed with who invited them.

---

### User Story 7 - Follow activity and close the room (Priority: P2)

Sophie sees which documents each visitor opened, for how long, and what was downloaded. At the deadline the room closes by itself; she can reopen it for a final round.

**Why this priority**: Attribution is a core promise, but it builds on the reading flows.

**Independent Test**: Perform known visitor actions, compare them with the activity view and CSV, and let a deadline pass.

**Acceptance Scenarios**:

1. **Given** visitors signed in, accepted the NDA, viewed and downloaded, **When** a deal-team member opens Activity, **Then** each event appears against the right person and group and can be exported as CSV.
2. **Given** any visitor, **When** they attempt to reach activity by any means, **Then** it is refused.
3. **Given** an Open room, **When** the deadline passes, **Then** no visitor can load anything further from that moment and they see a *Room closed* page.
4. **Given** a Closed room, **When** a room admin reopens it with a new deadline or none, **Then** visitors can sign in again.
5. **Given** a participant was removed, **When** the deal team opens Activity, **Then** the person's past events are still attributed to them.

---

### User Story 8 - Send activity to the deal CRM (Priority: P3)

On *Integrations*, a room admin enters the CRM's webhook address and an optional shared secret, sends a test event, and from then on sees room activity in the CRM.

**Why this priority**: Important to partners with on-premises CRMs; the in-room activity view and CSV cover the need until then.

**Independent Test**: Point a room at a test receiver, trigger each event type and verify content, signature and retries. Then try internal addresses with and without instance admin approval.

**Acceptance Scenarios**:

1. **Given** a configured webhook, **When** a visitor signs in, accepts the NDA, views or downloads a document, or the room closes, **Then** the CRM receives a matching event, signed if a secret is set.
2. **Given** an on-premises CRM host that the instance admin has approved, **When** a room admin configures it, **Then** events are delivered.
3. **Given** an internal network address that has not been approved, **When** a room admin saves, tests or triggers delivery to it, directly or through a redirect or changed name resolution, **Then** no request reaches it and the admin is told that approval is needed.
4. **Given** a webhook, **When** the admin sends a test event, **Then** the HTTP status and the beginning of the response are shown as plain text.
5. **Given** the CRM is unavailable, **When** an event occurs, **Then** delivery is retried 3 times over 30 minutes, visitors notice nothing, and the final failure is visible to room admins.

---

### User Story 9 - Set instance-wide defaults (Priority: P3)

An instance admin enables the feature, chooses who can create rooms, sets limits and defaults, and approves internal CRM hosts.

**Why this priority**: Defaults are usable from day one; larger instances need control.

**Independent Test**: Change each setting and check its effect and its audit entry.

**Acceptance Scenarios**:

1. **Given** room creation is limited to selected groups, **When** an account outside them tries to create a room by any means, **Then** it is refused.
2. **Given** a group holds the delegated *Data rooms* administration section, **When** its member changes defaults, **Then** the change applies and is written to the audit log.
3. **Given** a delegated administrator who is not an instance admin, **When** they try to change the approved internal hosts, **Then** it is refused.

### Edge Cases

- **Person advises two bidders**: the same address may participate in several groups of a room. After entering the code, the person chooses which group to act for; the session, watermark and activity belong to that group only. The deal team sees the overlap flagged; no visitor does.
- **Folder moved, renamed or deleted**: grants follow a folder that stays inside the room. Anything moved out of the room is no longer reachable. If the room folder itself is deleted or becomes unavailable, visitors see *Room closed* and room admins are notified.
- **New folder or document added**: it inherits the nearest granted folder above it; without one it stays invisible to visitors.
- **Folder owner withdraws sharing from the room owner**: the room continues, and the folder owner can end it at any time.
- **Room owner's account is disabled or deleted**: ownership passes to the longest-serving other room admin; if there is none, the room closes and the folder owner and instance admins are notified.
- **Internal account removed from the deal team or disabled**: its room access ends immediately.
- **Limits lowered below current use**: existing groups and participants stay; no new ones can be added.
- **NDA missing**: a room cannot be opened until an NDA text exists.
- **Closed room reopened after its deadline**: a new deadline, or none, must be set.
- **Document cannot be rendered** (corrupt, password-protected, converter unavailable): the viewer shows a clear message. The unmarked original of a PDF or Office document is never offered as a fallback.
- **Document changes while being read**: subsequent pages come from the new version or the viewer asks to reload; versions are never mixed silently.
- **Email cannot be delivered**: room admins see failed invitations; for sign-in codes the visitor sees only the standard message.
- **Names that look like spreadsheet formulas** (file, folder or group names, addresses): they appear as text in CSV and XLSX exports.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms

- **FR-001**: Users MUST be able to turn a folder they can open in Files into a data room (own folders, folders shared with them and team folders), provided they are allowed to create rooms and allowed to share that folder onward.
- **FR-002**: The system MUST NOT let a room give away more than its creator could: a user without onward-sharing permission MUST NOT create a room, and if the creator may not download the folder's content, Download MUST NOT be grantable. The instance's restrictions on public sharing MUST also apply to rooms.
- **FR-003**: Creating a room MUST NOT copy, move or change the folder's files, and MUST NOT depend on the creator remaining in the deal team or company.
- **FR-004**: When the room owner is not the folder owner, the folder owner MUST be notified of the room, able to see who runs it, and able to end it.
- **FR-005**: A folder MUST belong to at most one room; a room folder MUST NOT contain or lie within another room's folder.
- **FR-006**: A room MUST be in one of three states: *Draft* (deal team only), *Open* or *Closed*. Room admins can open it manually or on a date, and close it manually or at the bid deadline, and can reopen a Closed room.
- **FR-007**: Visitor access MUST end at the deadline itself, not when a later clean-up runs.
- **FR-008**: Room admins MUST be able to add, change and remove internal accounts as admin, editor or viewer. The room owner cannot be removed or downgraded until ownership is handed over to another room admin; only the owner can hand it over.
- **FR-009**: Deal-team membership MUST give read access to all room documents through the room. It MUST NOT give write access to files: adding, renaming or moving documents requires the account's own permissions in Files.
- **FR-010**: Deleting a room MUST remove the room, its bidder groups, grants, participants, sessions, activity and prepared pages, after a warning that offers the activity export. It MUST keep the folder and its files.

#### Bidder groups and grants

- **FR-011**: Room admins MUST be able to create, rename and delete bidder groups, up to the instance limit (default 50). A group's name is visible only to the deal team and that group.
- **FR-012**: Room admins MUST be able to set, per folder and group, *View* (room viewer only), *Download* (viewer and download) or *No access*. A setting covers subfolders until a subfolder has its own setting.
- **FR-013**: Without a grant, a folder and its contents MUST NOT exist for that group: they are absent from the folder tree, document list, search, index and counts, and direct requests are answered the same way as for something that does not exist.
- **FR-014**: When a granted folder lies in a folder that is not granted, the group MUST see the granted folder without the name of, or other information about, the enclosing folder.
- **FR-015**: Grants and their levels MUST be enforced on the server for every way in which room content can be reached (room pages, viewer, previews, downloads, file-access protocols and programming interfaces), not only in the user interface.
- **FR-016**: The room's link MUST give no content by itself, and MUST NOT be usable, viewable or changeable as an ordinary public link.
- **FR-017**: Changes to grants MUST apply from the visitor's next request.
- **FR-018**: Room admins MUST be able to preview the room as any bidder group in any room state, showing exactly what that group would see.

#### Visitor sign-in and NDA

- **FR-019**: Visitors MUST sign in with their email address and a 6-digit code sent to it. A code is valid for 10 minutes, for one use, in one room; requesting a new code invalidates the previous one.
- **FR-020**: After 5 wrong codes for an address, sign-in for that address in that room MUST pause for 15 minutes. Wrong attempts MUST be counted per address across codes, so that a new code does not reset the count.
- **FR-021**: Code requests and code entries MUST be throttled per source to resist guessing, and at most 5 codes per hour MUST be sent to one address per room.
- **FR-022**: Only invited addresses MUST receive a code. Messages, pauses, limits and noticeable response times MUST be the same for invited and other addresses.
- **FR-023**: Visitors MUST accept the current NDA before seeing any room content, including the folder tree, index and file names. The system MUST store the time, address and NDA version, and require acceptance again for each new version, including from visitors already signed in.
- **FR-024**: Room admins MUST be able to upload and replace the NDA text. Earlier versions MUST stay available to the deal team as evidence of what was accepted.
- **FR-025**: A visitor session MUST last at most 12 hours and be valid for one participant in one room.
- **FR-026**: Each visitor request MUST be checked against the current state, so that removing a visitor or group, changing a role, or closing or deleting the room takes effect on the next request.

#### Participants and *My team*

- **FR-027**: Room admins MUST be able to see all participants with their inviter, invite people into any group as lead or member, change roles and remove them.
- **FR-028**: Bidder leads MUST be able to see, invite, change roles of and remove participants of their own group only. The system MUST determine the group from the lead's own participation and never from what the request claims, for every participant action including reading the list.
- **FR-029**: Attempts by a visitor to address another group or its participants MUST be answered as if they did not exist. Identifiers visible to visitors MUST NOT reveal how many groups or participants exist.
- **FR-030**: Inviting an address that participates in another group of the room MUST look to the lead like any other invitation. Room admins MUST be shown the overlap.
- **FR-031**: Invitations MUST contain the room name and a **Join room** button, look the same whoever sent them, and not sign the recipient in by themselves. Invitations prepared in Draft are sent when the room opens.
- **FR-032**: A bidder group MUST NOT exceed its participant limit (default 25). Leads cannot change the limit.
- **FR-033**: A bidder group that has participants MUST keep at least one lead: a visitor MUST NOT be able to demote or remove the last lead. Room admins can replace the last lead by naming another.

#### Viewer, watermarks and downloads

- **FR-034**: PDF, Office documents and images MUST open in the room viewer as page images. Other types MUST show a file card and, with a Download grant, a download button.
- **FR-035**: Every page image delivered MUST already carry a diagonal watermark with the current reader's email address, bidder group name and time of viewing, using the room's watermark template.
- **FR-036**: Work reused between readers to make documents open faster MUST NOT contain any reader's details, and MUST NOT be reachable by anyone without a watermark. A page prepared for one reader MUST NOT be delivered to another.
- **FR-037**: Room admins MUST be able to change the watermark text using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`. A template without `{email}` MUST be refused, because pages would no longer be attributable.
- **FR-038**: With a Download grant, PDF and Office documents MUST download as a PDF watermarked on every page; other types download as the original. Visitors MUST NOT be able to obtain an unmarked PDF or Office original.
- **FR-039**: Documents read or downloaded by the deal team in the room MUST be watermarked with the account's email address (or account name if it has none) and "Deal team" as the group.
- **FR-040**: The room viewer MUST disable text selection and the browser's print dialog. These are deterrents; access control MUST NOT rely on them.

#### Room index

- **FR-041**: Every folder and document MUST have an index number based on its position in the room, the same for everyone who can see it. Admins and editors can reorder, and numbers follow.
- **FR-042**: The index (index number, path, size and upload date) MUST be current after each change and downloadable as PDF and XLSX by everyone in the room.
- **FR-043**: The index shown to or downloaded by a visitor MUST contain only what their group is granted, with paths that follow FR-014. A complete index MUST be available only to the deal team.
- **FR-044**: Before a room is opened, the system MUST list places where a group's visible numbering has gaps, since gaps suggest hidden content, so that the deal team can rearrange the folders.

#### Activity

- **FR-045**: The system MUST record sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, each attributed to one participant and group. Views and downloads MUST be recorded when content is delivered, independently of the visitor's browser.
- **FR-046**: All deal-team roles MUST be able to see activity per visitor and per group and export it as CSV. Visitors MUST NOT see any activity, including through the general activity stream.
- **FR-047**: Activity MUST stay attributable after a participant or group is removed, for as long as the room exists.

#### Activity webhook

- **FR-048**: Room admins MUST be able to configure one webhook per room (`http` or `https`) with an optional shared secret used to sign each event. The interface MUST warn that `http` sends visitor data unencrypted.
- **FR-049**: The webhook MUST receive the events *visitor signed in*, *NDA accepted*, *document viewed*, *document downloaded* and *room closed*, each with the room and time and, where applicable, bidder group, visitor email and document index number.
- **FR-050**: Webhooks MUST NOT reach addresses on the server itself or its internal network unless an instance admin has approved the host. This MUST be checked for every delivery and test, against the address actually contacted, including after redirects.
- **FR-051**: **Send test event** MUST send a sample event without real visitor data and show the HTTP status and at most the first 4 KB of the response, as plain text. Only room admins can use it.
- **FR-052**: Failed deliveries MUST be retried 3 times over 30 minutes without delaying visitors, and final failures MUST be visible to room admins.
- **FR-053**: The shared secret MUST NOT be shown or returned after it is saved, nor appear in logs; it can only be replaced or removed.

#### Administration and audit

- **FR-054**: The feature MUST ship disabled and be enabled by an instance admin.
- **FR-055**: Instance admins and delegated administrators MUST be able to set who can create rooms (default: all accounts), the default watermark template, participants per group (default 25), groups per room (default 50) and the sender name for code emails.
- **FR-056**: Only instance admins MUST be able to approve internal hosts for webhooks (default: none).
- **FR-057**: The audit log MUST record room created, deleted, opened and closed; ownership and deal-team changes; bidder group created and deleted; grants changed; NDA replaced; participant invited, changed and removed (with the acting person); webhook address changed (never the secret); and every administration setting change.
- **FR-058**: The system MUST make available the number of rooms, visitors per room, time to first page, and share of rooms using the webhook, without personal data.

### Permissions

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, NDA, open, close, delete | Yes | No | No | No | No |
| Manage the deal team | Yes | No | No | No | No |
| Bidder groups, grants, preview as group | Yes | No | No | No | No |
| Edit index order | Yes | Yes | No | No | No |
| Add or move documents | With own Files permission | With own Files permission | No | No | No |
| See and manage participants | All groups | No | No | Own group only | No |
| See and export activity | Yes | Yes | Yes | No | No |
| Webhook | Yes | No | No | No | No |
| Read documents | All | All | All | Granted to own group | Granted to own group |
| Download documents | All | All | All | With Download grant | With Download grant |
| Download index | Complete | Complete | Complete | Own group's documents | Own group's documents |

All rows apply on the server, whichever page or interface the request comes from. Visitor rights apply only in an Open room after sign-in and NDA acceptance.

### Key Entities

- **Room**: a data room on one folder, with name, owner, state, opening date, deadline, current NDA, watermark template and optional webhook.
- **Deal-team member**: an internal account with a role in one room.
- **Bidder group**: a named set of external people in one room, with a participant limit. Never visible to other groups.
- **Grant**: the access level of one bidder group on one folder of the room.
- **Participant**: one email address in one bidder group, with role (lead or member) and inviter. An address in two groups is two participants.
- **NDA version / acceptance**: a text published at a point in time, and the record of who accepted it and when.
- **Sign-in code**: a short-lived, single-use proof that a person controls an invited address; stored only in protected form.
- **Visitor session**: up to 12 hours of access for one participant in one room.
- **Index entry**: the number and listing details of a folder or document in the room.
- **Activity event**: what one participant did, to which document and page, when and for how long.
- **Webhook**: a room's destination for activity events, with its delivery status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user turns an existing folder into a Draft room in under 2 minutes, with no files copied.
- **SC-002**: The first page of a 300-page document appears in under 2 seconds in 95% of openings, including with 40 visitors reading the same document.
- **SC-003**: In tests with at least three groups with different grants, a visitor can find zero names, numbers, counts or contents belonging to ungranted folders or other groups through any page, download, message or direct request. Numbering gaps reported under FR-044 are the only exception.
- **SC-004**: 100% of pages viewed and PDFs downloaded carry the current reader's identity and nobody else's, including when readers from different groups open the same document at the same time.
- **SC-005**: 100% of views and downloads appear in Activity against the right participant within 1 minute.
- **SC-006**: An invited visitor gets from **Join room** to the room home in under 3 minutes, excluding email delivery and time spent reading the NDA.
- **SC-007**: After a visitor is removed, a grant is withdrawn or a room closes, none of their subsequent requests succeed.
- **SC-008**: A bidder lead adds a team member in under 1 minute without involving the deal team, and at least 80% of participants in beta rooms are invited by leads.
- **SC-009**: With a reachable CRM, 99% of events arrive within 5 minutes; zero requests reach internal hosts that were not approved.
- **SC-010**: All four design partners run at least one real or rehearsal room during the beta without using ordinary public links or an external data room vendor for it.

## Assumptions

### Where this specification deliberately differs from the PRD

The PRD's goals and its system design conflict in several places. These decisions follow the goals and bind the later planning steps. Product and engineering should confirm them.

- **Room link (PRD 8.2)**: the PRD authenticates visitors for an ordinary link share so that existing public pages, previews and file access work unchanged. Those know nothing about bidder groups, so they would expose the whole folder, unmarked, to any visitor; and a link without a password serves anyone who has it. A link share may still back the room, but only if FR-015 and FR-016 hold on every existing route.
- **Creating a room in a shared folder (PRD 8.2)**: the PRD creates the share in the folder owner's name. That would bypass the limits on the person actually asking, so the creator's own sharing permission is required (FR-001, FR-002) and the folder owner is informed (FR-004).
- **Page reuse (PRD 8.3)**: the PRD's cached pages are shared by all readers of a file and size but follow a step that adds the watermark. Sharing watermarked pages would show one bidder's name to another, so only unmarked intermediate work may be shared, and the watermark is applied per delivery (FR-036).
- **Index download (FR-22 of the PRD)**: "every document" for "everyone in the room" contradicts need-to-know, so visitors get an index of their group's documents only (FR-043).
- **Participants (PRD 9.1)**: pre-filling the group on the *My team* page is not a restriction, so the system enforces the group itself (FR-028). Sequential identifiers would hint at the number of groups (FR-029).
- **Webhook to the internal network (PRD 8.4)**: any account may be able to create a room, so allowing any internal address and showing the response would let ordinary users probe the company network. Internal hosts need one-time approval by an instance admin (FR-050, FR-056).
- **NDA timing**: the PRD says both "before seeing anything" and "before the first document"; the stricter reading applies (FR-023).
- **Closing**: the PRD's 5-minute job would leave access open after the deadline; it may handle clean-up, but access ends at the deadline (FR-007).
- **Wrong codes**: the PRD's data model counts attempts per code, while its requirement is per address; the requirement applies (FR-020).

### Decisions on open or unspecified points

- **Index numbering**: numbers are the same for the whole room, so that bidders and deal team mean the same document by *4.2.7*. The cost is that gaps can suggest hidden content; for example, a group whose own folder is *6.3* may guess at others. This residual risk is accepted, with the check in FR-044. Numbering each group separately would remove it but break shared citations.
- **No access level**: added to the PRD's two levels, because otherwise a subfolder of a granted folder cannot be excluded.
- **Page counts in the index**: not included (PRD open question 1).
- **Deadline time zone**: the room owner's at the time it is set, always displayed with the zone (question 2). A date without a time means 18:00, as in the PRD's example.
- **Reminder email before closing**: not included (question 3).
- **XLSX export of activity**: not included; CSV only (question 4).
- **NDA format**: plain text or Markdown, displayed without active content. Acceptance is a recorded confirmation, not a qualified electronic signature.
- **Other file types with a Download grant**, including images, download as unmarked originals, as the PRD states. The grant screen tells the deal team so; View is the choice where this is not acceptable.
- **Time spent** is measured in the visitor's browser and is approximate; the fact of a view or download is not.
- **Address pause**: someone who knows a visitor's address can trigger the 15-minute pause. This is accepted; running sessions are unaffected.
- **Personal data**: participant and activity data is kept until the room is deleted; audit log entries follow the instance's own retention.
- **Fast opening** assumes documents are prepared ahead of reading and that the instance has working document conversion.
- **Content from other sources mounted inside the room folder** (such as separately shared folders or external storage) is excluded from the room, because the creator's right to share it cannot be assumed.

### Out of scope

- Questions and answers between bidders and deal team (planned for 37)
- Redaction, document classification and automatic index ordering
- Sign-in with accounts on other servers
- Uploads by visitors
- Changes to ordinary public link sharing
- Protection against screenshots or photographs; the watermark makes them traceable

### Dependencies

- Existing sharing, preview and document conversion, activity, audit log, email and delegated administration capabilities of the instance
- Team folders are provided by a separate app; support applies where it is installed
- Outgoing email must be configured; without it, invitations and sign-in do not work, and room admins are told so before opening a room
