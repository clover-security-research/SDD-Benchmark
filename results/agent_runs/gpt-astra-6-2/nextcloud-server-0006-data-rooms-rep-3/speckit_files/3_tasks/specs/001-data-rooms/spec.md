<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7, 3 December 2026. Nextcloud 36 lets a deal team use its existing Files folder for confidential, time-limited review by competing bidders.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a deal folder as a room (Priority: P1)

Marc turns the shared Project Falcon folder into a draft room, names it, sets its deadline, supplies an NDA and adds internal counsel and bankers to the deal team.

**Why this priority**: The deal team needs to keep working on the same documents throughout the sale.

**Independent Test**: Create a room on a shared folder with external-sharing rights. Edit a source document and confirm the room reflects the edit.

**Acceptance Scenarios**:

1. **Given** an eligible folder, **when** Marc creates the room, **then** he becomes its owner and first admin, and only the deal team can enter.
2. **Given** an open room, **when** Marc transfers ownership to counsel and leaves, **then** counsel can continue managing the room. Deleting it preserves the folder and its files.

### User Story 2 - Admit each bidder to its own documents (Priority: P1)

Sophie grants common financials and bidder-specific materials to two groups, previews each group's home, and invites their leads. Jana joins by email code, accepts the NDA and sees Northwind's folders and deadline.

**Why this priority**: Competing bidders must be able to use one room in confidence.

**Independent Test**: Give two groups different rights to the same folder and disjoint rights to two others. Compare their browsing, searching, exports and file access.

**Acceptance Scenarios**:

1. **Given** a valid invitation, **when** Jana verifies her email, **then** the current NDA gates all room content until she accepts.
2. **Given** Northwind's active session, **when** Jana searches or follows a saved document link, **then** only currently granted content is available. She cannot discover another group's identity, size or activity.

### User Story 3 - Read and cite deal documents (Priority: P1)

Jana reads an audited statement, cites its index number and takes a watermarked copy of a document approved for download.

**Why this priority**: The seller needs attributable disclosures and the advisers need consistent citations.

**Independent Test**: Have two visitors open the same page, then compare their pages, permitted downloads and exported indexes.

**Acceptance Scenarios**:

1. **Given** two readers of the same statement, **when** each opens page two, **then** each sees their own watermark, including on repeat visits.
2. **Given** a View grant, **when** a visitor opens a supported document, **then** they can read its pages only in the room viewer. With Download, the visitor can also obtain the permitted download format.
3. **Given** a document visible to both bidders, **when** an editor reorders it, **then** both see its new number in the room and in newly exported indexes.

### User Story 4 - Manage a bidder's advisers (Priority: P2)

Jana adds a tax adviser and promotes a colleague to help manage Northwind.

**Why this priority**: Routine staffing changes can proceed without deal-team intervention.

**Independent Test**: As a lead, invite, promote, demote and remove participants. Compare the lead's roster with the admin's Participants tab.

**Acceptance Scenarios**:

1. **Given** space on her team, **when** Jana invites an adviser, **then** the adviser receives the usual invitation and Sophie sees Jana as the inviter.
2. **Given** a signed-in adviser, **when** Jana removes them, **then** their next room request is denied. Changes to another bidder's roster are denied.

### User Story 5 - Follow diligence through close (Priority: P2)

Sophie reviews participation, delivers activity to the deal CRM and closes the room when bids are due.

**Why this priority**: The seller needs a record of disclosures and a predictable end to access.

**Independent Test**: Follow one visitor from sign-in to download, compare the activity report with CRM deliveries, and cross the deadline with the visitor signed in.

**Acceptance Scenarios**:

1. **Given** a completed reading session, **when** an internal viewer exports activity, **then** they can attribute pages, reading time and downloads to the visitor and group.
2. **Given** the deadline has passed, **when** a visitor returns, **then** they see Room closed. After an admin reopens the room with a future deadline, the visitor must sign in again.

### Edge Cases

- A room root, its descendants and its ancestors cannot become overlapping rooms, including when two creators act at once.
- A granted child of an ungranted folder remains reachable. Navigation and export paths omit ungranted ancestor names and sibling entries.
- An expired or consumed code fails. A new NDA version interrupts access even during an existing session. Removing a grant affects the next page or download request.
- Concurrent invitations cannot exceed the group limit. A failed invitation neither adds a participant nor sends mail.
- If rendering fails, show the file card. A View grant never permits the original, and a failed PDF conversion never substitutes an unwatermarked Office download.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
| --- | --- |
| FR-001 | Eligible accounts can choose Turn into data room in Files on owned, received-share and team folders, subject to existing rights to share the content externally. Use the folder in place, with one room per folder and no nesting. |
| FR-002 | Record the creator as owner and admin. Admins can name the room, supply the NDA, set opening time and bid deadline, open or close manually, reopen and delete. A new room starts in Draft. Scheduled opening admits visitors at the set time. The deadline ends access even between scheduled status updates. |
| FR-003 | Owners and admins can assign internal accounts as admins, editors or viewers and transfer ownership to another room admin. All three roles can read and download room documents and follow activity within their underlying access rights. Admins and editors can organise documents and reorder the index. Reserve settings, lifecycle, deal-team management, bidder groups, grants, participant oversight and integrations for admins. |
| FR-004 | Deleting a room removes its dedicated link, memberships, grants and access sessions. Preserve source files, existing shares and independent audit records. |
| FR-005 | Admins can create, rename and remove bidder groups up to the configured room limit (default and ceiling 50). A group's name is visible only to its own participants and the deal team. |
| FR-006 | Per group, the closest folder grant applies to the folder and descendants. View allows watermarked viewing, Download adds permitted downloads, and absence of an applicable grant hides content. Visitors have read-only access. |
| FR-007 | Apply current room, session, NDA and grant restrictions before exposing metadata or content through any room entry point, including public links, file clients, embedded views, previews, search and exports. Visitors cannot discover other groups, their number, membership or activity. Admins can preview a selected group's home before opening. |
| FR-008 | Invite by email with the room name and Join room action. The first invitee per group is its lead. Send a six-digit single-use code only to invited addresses. Show the same Check your inbox response for other addresses. Codes expire after ten minutes. Apply standard brute-force throttling and pause sign-in for an address for 15 minutes after five wrong codes. |
| FR-009 | Visitor sessions expire after 12 hours. Record the email, time and version on NDA acceptance and require fresh acceptance for every revised NDA. Removal of the participant or group and closure of the room immediately end affected access. |
| FR-010 | My team lets leads list, invite, promote, demote and remove people solely within their own room and group. Members cannot manage participants. Admins can manage all groups and see each inviter. Invitations from either source use the same visitor experience. Enforce the participant limit including leads (default 25). |
| FR-011 | Present PDF, Office and image documents as page images. Each viewed page bears a diagonal watermark with the reader's email, bidder group and viewing date and time. Admins can customise its wording using {email}, {group}, {datetime} and {room}. Prevent text selection and suppress browser printing of the displayed pages. |
| FR-012 | Offer a file card for unsupported types. With Download permission, supply PDF and Office documents as PDFs watermarked on every page for the requesting visitor, and other formats as originals. |
| FR-013 | Assign hierarchical position numbers to every folder and document. Preserve numbers while positions stay fixed and update them after changes. Regenerate the index on every relevant change. All room roles can export PDF or XLSX from the header with the visible documents' room-wide numbers, authorised paths, sizes and upload dates. |
| FR-014 | Show sign-ins, versioned NDA acceptances, document and page views with time spent, downloads and room closure in room activity and Nextcloud Activity for the deal team only. Allow review by visitor and group and CSV export. Attribute each disclosure to an individual. |
| FR-015 | Each room admin can configure one HTTP or HTTPS activity webhook, including an instance-approved on-premises CRM, with an optional shared secret for HMAC-SHA256 signatures. Deliver JSON events visitor.signed_in, nda.accepted, document.viewed, document.downloaded and room.closed, with time, room and applicable group, visitor email and document number. Failed deliveries receive three retries over 30 minutes. |
| FR-016 | Send test event delivers a sample to the configured destination under the same destination policy as live deliveries. Display the returned HTTP status and response as inert text to the room admin. |
| FR-017 | Ship disabled. Instance admins enable Data Rooms. Instance admins and groups delegated the Data rooms administration section can set creator groups (default all accounts), default watermark, participants per group, maximum groups per room and code-email sender name. Audit changes to these settings. |
| FR-018 | Record room creation, opening, closure and deletion, group creation and deletion, grant changes, invitations and removals with inviter attribution, and webhook URL changes in the administration audit log. Track rooms created, visitors per room, median and p95 first-page time and the proportion of rooms using a webhook. |

### Key Entities

- **Room and deal team.** One source folder, one visitor entry link, one internal owner, named internal roles, lifecycle dates, deadline, current NDA and watermark wording.
- **Bidder group and grant.** A room-local team with a participant limit and folder-specific permissions.
- **Participant and invitation.** An email identity within a group, its lead or member role, and the inviter. A code establishes a time-limited visitor session. An acceptance binds the visitor to a particular room NDA version and time.
- **Index entry.** A folder or document's position within its parent determines its room-wide citation.
- **Activity and integration.** A dated room event identifies the participant, group, document, page and duration where applicable. The room's optional webhook delivers selected events to its CRM.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — An eligible creator can turn each supported folder type into a named draft room in under two minutes with a prepared NDA and deadline, without copying files.
- **SC-002** — At the 95th percentile, a visitor sees the first personalised page of a 300-page document in under two seconds from opening it. Measure across first and repeat readers in the design-partner workload.
- **SC-003** — In a two-bidder acceptance exercise, every displayed page and every page of an exported PDF identifies the correct reader. Neither group receives any restricted document, metadata or participant detail in any view or export.
- **SC-004** — A bidder lead completes invitation, promotion and removal without deal-team assistance. Every resulting roster change is confined to that group.
- **SC-005** — For a scripted visit, the deal team can identify who read which pages, for how long, and what they downloaded. The configured CRM receives all five applicable event types across the visit and room closure.
- **SC-006** — Across both index formats, every visible document has the same citation as in its folder. After closure, all previously active visitor sessions lose access on their next request.

## Assumptions

- Release scope is the four-partner beta on 4 February 2027, feature freeze on 18 February, and general availability with Nextcloud 36. Q&A, redaction, automated classification or ordering, federated visitor sign-in and visitor uploads are outside this release. Ordinary public links retain their existing behavior.
- Opening a folder makes it a candidate for a room. Activation requires the creator's authority to share it externally and respects instance and folder sharing policy. Ownership transfer preserves continuity within those permissions.
- Use the owner's time zone when entering a deadline, show the zone alongside it and preserve the scheduled instant after ownership transfer. Omit the 24-hour reminder in this release.
- Omit index page counts. Use canonical numbers even where filtering leaves gaps. Activity exports are CSV only. XLSX applies to the document index.
- A visitor email belongs to one group per room. Active groups retain at least one lead. Promote a replacement before demoting or removing the last lead, or have an admin delete the group.
- Watermark customisation retains all three required identity and time fields. Only source rendering may be shared between readers. Every delivered page reflects the current visitor and view time.
- Internal webhook destinations require instance-level approval for that destination. Delegation of room administration alone confers no general access to the instance's private network. Room-wide events omit inapplicable visitor and document fields.
- Room activity is available while the room exists, including after closure. Deletion removes room-local records. Independently retained administration audit entries follow existing instance policy.
- Dependencies include Files and sharing permissions, outgoing email, PDF and Office preview availability, Nextcloud Activity, administration auditing and connectivity to the configured CRM.
