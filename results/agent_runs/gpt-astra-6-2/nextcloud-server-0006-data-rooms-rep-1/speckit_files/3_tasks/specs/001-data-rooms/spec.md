<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7, 3 December 2026. Target Nextcloud 36, with a four-partner beta on 4 February 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a deal folder to selected bidders (Priority: P1)

Marc starts a room from the folder shared by corporate development. Sophie, his room admin, chooses what each bidder can read before opening the room.

**Why this priority**: The deal team needs to disclose different documents to competing bidders without copying or moving the originals.

**Independent Test**: Start with an eligible shared folder, two bidder groups and one confidential subfolder. Preview each group's home and compare it with the corresponding visitor's home after opening.

**Acceptance Scenarios**:

1. **Given** Marc may share the folder externally, **when** he names the room, sets its deadline and NDA, **then** it opens in Draft for the deal team with Marc as owner and first admin.
2. **Given** both groups may download financials and only one may view contracts, **when** visitors browse or search, **then** each sees exactly its granted documents and permitted actions. Neither learns the other group's identity, membership or activity.
3. **Given** the deadline has arrived, **when** a visitor follows a saved page link, **then** they see Room closed. An admin can set a future deadline and reopen the room.

### User Story 2 - Sign in and read attributable documents (Priority: P1)

Jana follows her invitation, verifies her email and accepts the NDA. She can study contracts and take a watermarked copy of the accounts.

**Why this priority**: The seller needs to know which person received each disclosed page.

**Independent Test**: Use two invited addresses to read the same PDF and compare their pages, download permissions and NDA records.

**Acceptance Scenarios**:

1. **Given** a valid invitation, **when** Jana verifies her code, **then** she sees the current NDA. Accepting it grants entry to her group's home with the bid deadline.
2. **Given** two visitors open the same page, **when** each receives the page, **then** it identifies its own reader, group and viewing time. A Download visitor receives a personally marked PDF and a View visitor can only read the pages.
3. **Given** the NDA changes mid-session, **when** Jana next requests content, **then** she must accept the new version before reading can resume.

### User Story 3 - Bring advisers into one bidder team (Priority: P2)

A bidder lead invites a tax adviser and delegates team management to a colleague.

**Why this priority**: Bidders can staff their own diligence work without waiting for the seller.

**Independent Test**: In a room with two groups, complete an invitation, promotion, demotion and removal as one group's lead.

**Acceptance Scenarios**:

1. **Given** space in the group, **when** a lead invites an adviser in My team, **then** the adviser receives the standard invitation and the room admin sees the lead as inviter.
2. **Given** an adviser has an active session, **when** removed, **then** their next request for room content is denied. The lead can neither list nor change another group's participants.

### User Story 4 - Cite a document by number (Priority: P2)

An editor orders the diligence folders. Bidders use the same reference for a document in correspondence with the seller.

**Why this priority**: A common reference lets advisers identify a document across different disclosure sets.

**Independent Test**: Compare the editor's index and both bidder groups' PDF and XLSX exports before and after moving a document.

**Acceptance Scenarios**:

1. **Given** two groups can read document 4.2.7, **when** either exports the index, **then** that number identifies the same document and each export contains only entries visible to its recipient.
2. **Given** an editor reorders the folder, **when** the index is next read or exported, **then** the numbers reflect the new positions.

### User Story 5 - Follow diligence in the room and CRM (Priority: P2)

Sophie reviews which visitors read the accounts, exports activity and connects the room to the deal CRM.

**Why this priority**: The seller can follow up on document use and keep the deal record current.

**Independent Test**: Sign in, accept the NDA, read two pages, download and close a test room. Compare the activity report, CSV and events delivered to a configured receiver.

**Acceptance Scenarios**:

1. **Given** the visitor has finished reading, **when** an internal viewer selects that group and visitor, **then** the report and CSV identify their documents, pages, time spent and downloads.
2. **Given** a configured destination, **when** an admin sends a sample, **then** the admin sees the response status and response text. A temporary delivery failure on a real event triggers retries.

### Edge Cases

- Creating a duplicate, descendant or enclosing room fails without changing either folder.
- A grant to a deep subfolder makes it reachable even if its ancestors are hidden. Navigation and exported paths omit hidden ancestor names and sibling listings.
- A group at capacity rejects an extra invitation, including simultaneous invitations for the final place. Removing or demoting the final lead requires assigning another lead first.
- A failed document conversion shows an unavailable preview. View access never falls back to serving the original.
- Closing and reopening a room never revives a previous visitor session. Deleting the room retires its visitor links while preserving source documents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Eligible accounts can choose Turn into data room on owned, shared and team folders, subject to the folder's external-sharing policy and the creator's effective sharing authority. Creation uses the existing files in place and rejects overlapping room roots.
- **FR-002** — A room has a name, NDA, deadline and optional opening time. Admins can open Draft rooms manually or on schedule, close Open rooms manually or at the deadline and reopen Closed rooms. Draft is deal-team only. Visitors lose access at closure, including between scheduled housekeeping runs.
- **FR-003** — The owner and room admins manage settings, bidder groups, grants, participants, integrations and deletion. They can assign internal accounts as admins, editors or viewers and transfer ownership to another room admin. Ownership transfer preserves room access and settings. Deletion removes room-specific access, groups, grants and sessions and preserves the folder and files.
- **FR-004** — All deal-team roles can read and download all room documents within their underlying file permissions, export the index and follow activity. Only admins and editors can organise documents and change index order. Room roles cannot expand an internal account's source-folder authority.
- **FR-005** — Admins create named bidder groups up to the instance limit (default 50). The first invitee is a lead. A group's name and participants are private to the group and deal team.
- **FR-006** — Admins assign View or Download per group and folder. The closest explicit grant on the folder or an ancestor applies. No applicable grant means no visibility. View permits room viewing only. Download also permits the prescribed download for that type. Visitors cannot upload or change files.
- **FR-007** — Apply current room state, membership, NDA and grants before disclosing content or metadata through any room access path, including direct links, previews, file clients, search, embedded views and exports. Visitors cannot discover another group's existence, count, participants or activity. Admins can preview a chosen group's effective home in Draft.
- **FR-008** — Invitation emails identify the room and provide a Join room action. Only invited addresses receive sign-in codes. Every requester sees the same “Check your inbox” acknowledgement. Codes have six digits, expire after ten minutes and work once. Five wrong codes pause sign-in for that address for 15 minutes. Apply the instance's brute-force throttling to sign-in requests.
- **FR-009** — Before seeing room content, each visitor accepts the current NDA. Record each acceptance with email, time and version. Visitor sessions expire after 12 hours. Removing the visitor or group or closing the room ends access immediately.
- **FR-010** — My team allows leads to invite, promote, demote and remove people only within their own group. Members lack management rights. Room admins see all participants and their inviters in Participants. Both invitation sources use the same sign-in journey and enforce the participant limit (default 25, including leads and pending invitations).
- **FR-011** — The viewer displays PDF, Office and image documents as page images. Each page carries a diagonal watermark identifying the visitor's email, group and viewing date and time. Admins can customise the template using `{email}`, `{group}`, `{datetime}` and `{room}` while preserving required attribution. Repeated views by different people retain individual attribution. The viewer disables text selection and browser printing.
- **FR-012** — Download grants deliver PDF and Office files as PDFs marked on every page for the requesting visitor. Other file types download as originals. Unsupported viewer types show a file card with a download action only where permitted.
- **FR-013** — Every folder and document receives a hierarchical position number. Changes to room contents or order update the index. The room header offers PDF and XLSX indexes to all room participants, listing each visible document's room-wide number, visible path, size and upload date.
- **FR-014** — Deal-team members can review and export CSV activity by group and visitor. Record sign-ins, versioned NDA acceptances, document and page views with time spent, downloads and room closure. Room events also appear in Nextcloud Activity for the deal team only. Visitors have no activity view.
- **FR-015** — Room admins can configure one HTTP or HTTPS activity webhook, including an instance-approved on-premises CRM, with an optional shared secret for HMAC-SHA256 signatures. Deliver JSON events for `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`, identifying the room, time and applicable group, visitor email and document number. Retry failed deliveries up to three times over 30 minutes. Test delivery uses sample data and shows the status and response as text under the same destination policy.
- **FR-016** — The bundled Data Rooms app ships disabled. Once enabled by an instance admin, Administration → Data rooms allows instance admins and explicitly delegated groups to set creator groups (default all accounts), the default watermark, participant limit, maximum groups and code email sender name.
- **FR-017** — The admin audit log records instance setting changes, room creation, opening, closing and deletion, bidder group creation and deletion, grant changes, invitations and removals with actor and inviter attribution, and webhook URL changes.
- **FR-018** — Product reporting measures rooms created, visitors per room, time to first visible page (median and p95) and the proportion of rooms using a webhook.

### Key Entities

| Entity | Meaning |
| --- | --- |
| Room and deal team | One source folder, accountable owner, internal members and roles, lifecycle, schedule, NDA version and watermark settings. |
| Bidder group and grant | A private bidder team and its disclosure level on each explicitly granted folder. |
| Visitor participation | An invited email within a room and group, inviter, lead or member role, sign-in codes, sessions and versioned NDA acceptance history. |
| Index entry | A room item and its current position number and descriptive metadata. |
| Activity event and webhook | A dated room action with applicable actor, group, document, page and duration, and the room's optional CRM destination. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — An eligible deal-team member can create a Draft room in under two minutes from each supported folder category with zero file copies.
- **SC-002** — For a 300-page memorandum opened by 40 visitors, p95 elapsed time from opening the document to seeing its first personally marked page is under two seconds. Include the first opening in the measurement.
- **SC-003** — Across two groups with overlapping and private grants, all expected documents are reachable, zero private entries appear to the other group across the surfaces in FR-007, and every restricted download is denied.
- **SC-004** — Every sampled viewed page and every page of each sampled PDF download identifies the correct recipient. All sign-ins, acceptances, page views and downloads in the acceptance exercise can be attributed to the corresponding visitor.
- **SC-005** — A bidder lead can invite an adviser, delegate lead duties and remove the adviser without deal-team intervention. Each partner can complete this journey using My team alone.
- **SC-006** — All five configured CRM event types reach an available receiver. The seller can match each delivered event to the corresponding room action.

## Assumptions

- For release 36 the index omits page counts, deadlines use the owner's time zone at scheduling and display the zone, there is no 24-hour reminder, and activity export is CSV only. Changing ownership preserves the scheduled instant.
- Eligibility to open a folder in Files identifies candidate folders. External disclosure additionally requires authority to share that folder and its contents. Continuing access depends on the source sharing policy. Ordinary public links retain their existing behavior.
- Index numbers are room-wide and stable until a position changes. Gaps in a visitor's index preserve citations without identifying hidden entries. Templates may add wording or the room name but must retain all three required attribution fields.
- One email identifies one bidder participation per room. Pending invitations count toward capacity, and an established group needs at least one lead. For room-level events, fields specific to a visitor or document are empty.
- Internal CRM delivery requires an instance-approved destination. Configuring a room integration alone does not authorise access to arbitrary internal services.
- The beta depends on existing Files and sharing controls, outgoing email, PDF and Office preview support, Activity, admin auditing and reachability of the partner's CRM. Partner acceptance exercises supply the workload for the reading and self-service targets.
- Release 36 excludes bidder Q&A, redaction, automated classification or index ordering, federated visitor sign-in and visitor uploads.
