<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7, 3 December 2026. Target Nextcloud 36, with a four-partner beta on 4 February 2027 and feature freeze on 18 February 2027.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open the existing deal folder (Priority: P1)

Marc needs to open a room from the M&A team's shared folder and hand responsibility to Sophie without moving the deal documents.

**Why this priority**: The seller must retain one working set of documents throughout the sale.

**Independent Test**: Start in Files with a shared folder eligible for external sharing and a second internal account.

**Acceptance Scenarios**:

1. **Given** Marc can create rooms, **when** he selects *Turn into data room*, names the room, supplies the NDA and sets a deadline, **then** he owns a Draft room containing the existing documents.
2. **Given** Sophie is a room admin, **when** ownership passes to her and Marc leaves, **then** she can open the same room with its existing groups and grants.
3. **Given** an open room with signed-in visitors, **when** its deadline arrives, **then** visitors see *Room closed* and lose document access. Sophie can set a future deadline and reopen it.

### User Story 2 - Admit a bidder to its own documents (Priority: P1)

Sophie assigns Northwind and Ostara their folders. Jana joins as Northwind's lead and searches the documents her group may read.

**Why this priority**: Disclosing another bidder's participation or documents can compromise the sale.

**Independent Test**: Use a room with one common folder, one private folder per bidder and an invited address in each group.

**Acceptance Scenarios**:

1. **Given** a Draft room, **when** Sophie previews Northwind, **then** she sees the tree, search results, index and download choices that Northwind will see after opening.
2. **Given** an invited and an uninvited address, **when** each requests a code, **then** both see *Check your inbox* and only the invitee receives mail.
3. **Given** Jana follows her invitation and submits a valid code, **when** she accepts the current NDA, **then** she sees the deadline, tree and index for Northwind. Before acceptance she cannot read room contents.
4. **Given** Jana is reading, **when** Sophie removes Northwind, **then** the next request for a page, index or download is denied.

### User Story 3 - Read and cite a document (Priority: P1)

Jana reads a customer contract and cites its room index number to her lawyer. She can take a marked copy of the accounts where the seller permits downloads.

**Why this priority**: The document must be legible, attributable and identifiable in correspondence.

**Independent Test**: Give two visitors access to the same multipage document, one with View and one with Download.

**Acceptance Scenarios**:

1. **Given** both visitors open the same page in succession, **when** each reads it, **then** each sees their own identity and group on that page.
2. **Given** a Download grant on an Office file, **when** the visitor downloads it, **then** every page of the resulting PDF carries that visitor's watermark. A visitor with View alone can only read its marked pages.
3. **Given** two groups share access to a contract, **when** they export their indexes, **then** the contract has the same number in both and each export contains only its group's visible entries.

### User Story 4 - Manage advisers without seller intervention (Priority: P2)

Jana invites advisers from *My team* and appoints a colleague to manage Northwind in her absence.

**Why this priority**: Bidders can staff a review without waiting for a room admin.

**Independent Test**: Use a lead, a member, an unrelated group and an available participant place.

**Acceptance Scenarios**:

1. **Given** Jana invites an adviser, **when** the adviser joins, **then** the standard invitation, code and NDA journey applies and Sophie sees Jana as inviter.
2. **Given** Jana promotes her colleague to lead, **when** that colleague removes an adviser, **then** the adviser loses access immediately. Neither lead can list or modify the unrelated group's participants.

### User Story 5 - Follow diligence in the room and CRM (Priority: P2)

Sophie reviews which bidder read which pages and connects the same deal's events to her company's CRM.

**Why this priority**: The seller needs attributable evidence of engagement throughout the deal.

**Independent Test**: Use a room with recorded visitor actions and a designated CRM receiver.

**Acceptance Scenarios**:

1. **Given** a visitor signs in, accepts the NDA, reads two pages and downloads a document, **when** a deal-team viewer filters Activity and exports CSV, **then** the records identify that visitor, group and actions, including time spent on the pages.
2. **Given** Sophie configures an approved company-network receiver, **when** she sends a test, **then** she sees its status and response. Subsequent room events reach the receiver even after a temporary failure within the retry window.

### Edge Cases

- Concurrent creations on the same or nested folders yield at most one room. Concurrent invitations for the final group place cannot exceed capacity.
- A granted descendant under an ungranted parent is reachable without revealing hidden ancestor names, sibling names or bidder counts, including in exported paths.
- A grant change, replacement file or new NDA applies on the next content request, including from an already-open viewer. A previous visitor's watermark must never appear.
- Closing before a scheduled opening cancels that opening. Reopening requires fresh sign-in. Unrenderable supported documents show an error without offering an unmarked original.
- A member cannot manage participants. An active group must retain a lead when someone is removed or demoted.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Required behavior |
|---|---|
| FR-001 | Eligible creators can convert an accessible owned, shared or team folder in Files without copying it, subject to existing authority to share its contents externally. Each folder belongs to at most one room, including through ancestry. |
| FR-002 | The creator becomes owner and first admin. Admins can add internal accounts as admin, editor or viewer and transfer ownership to an existing room admin. The room survives the creator's departure after transfer. |
| FR-003 | Draft admits only the deal team. Admins can open manually or on schedule, close manually or at the bid deadline, and reopen. Deleting a room removes its dedicated share, groups, grants, participants and sessions while preserving the folder, files and independent shares. |
| FR-004 | Admins manage named bidder groups up to the configured limit (default 50) and invite the first lead by email. The invitation names the room and includes a Join room action. |
| FR-005 | Admins grant View or Download per group and folder. The nearest explicit grant on the folder or its ancestors within the room applies. Download includes View. No applicable grant means no visibility. Admins can preview the effective home for a selected group before opening. |
| FR-006 | A visitor can discover only their group's content across browsing, search, listings, index exports, previews, downloads and direct file access. Every access path enforces the same room, group, NDA and state restrictions. Visitors cannot discover another group's identity, membership, activity or the number of groups. |
| FR-007 | Only an invited address receives a six-digit, single-use email code valid for ten minutes. All requesters see the same inbox prompt. Requests are throttled, and five wrong codes pause sign-in for that address for 15 minutes. |
| FR-008 | Visitors accept the current room NDA before access to room content. Record the time, email and NDA version for each acceptance. A new version requires fresh acceptance. Sessions expire after 12 hours and access ends immediately upon participant or group removal or room closure. |
| FR-009 | Leads may list, invite, promote, demote and remove participants only within their own group. Membership limits include leads and pending invitations (default 25). Admins manage all groups and see each participant's inviter. Lead and admin invitations give recipients the same experience. |
| FR-010 | All deal-team roles can read and download all room documents within their underlying file permissions and follow activity. Admins and editors can organise documents and reorder the index. Only admins manage room settings, grants, participants across groups, lifecycle and integrations. Visitors have read-only document access. |
| FR-011 | PDF, Office and image files open as page images in the room viewer with text selection and browser printing disabled there. Other types show a file card and offer the original only to a visitor with Download. |
| FR-012 | Every displayed page carries a diagonal watermark identifying the visitor by email, group and viewing date and time. Admins can customise the template using {email}, {group}, {datetime} and {room} while preserving the required attribution. |
| FR-013 | With Download, PDF and Office files are delivered as PDFs marked on every page for the requesting visitor. Other files, including images, download in their original format. View alone never supplies a downloadable source file. |
| FR-014 | Number every folder and document by its ordered position in the hierarchy. Numbers persist between ordering or structural changes. Refresh the index after every change. Everyone admitted to the room can export their visible index from the header as PDF or XLSX with canonical number, visible path, size and upload date for each document. |
| FR-015 | Room Activity and the deal team's Nextcloud activity record sign-ins, NDA acceptances, document and page views with time spent, downloads and closure. The team can review by visitor or group and export CSV. Visitors cannot see activity. |
| FR-016 | A room admin can configure one HTTP or HTTPS activity webhook, including an instance-authorised on-premises destination, and an optional shared secret for an HMAC-SHA256 signature. Send test event displays the designated receiver's HTTP status and response. |
| FR-017 | Deliver JSON events visitor.signed_in, nda.accepted, document.viewed, document.downloaded and room.closed with room and time, and group, email and document index number where applicable. Temporary failures allow three retries over 30 minutes without delaying the visitor. |
| FR-018 | The bundled Data Rooms app ships disabled. Instance admins enable it. Instance admins and groups delegated the Data rooms administration section can set creator groups (initially all accounts), default watermark, participant limit, group limit and code email sender name. Audit every settings change. |
| FR-019 | The admin audit log records room creation, deletion, opening and closure, group creation and deletion, grant changes, invitations and removals with inviter attribution, and changes of webhook URL. |
| FR-020 | Product reporting measures rooms created, visitors per room, median and 95th-percentile time to first visible page, and the proportion of rooms using a webhook. |

### Key Entities

- **Room and deal team** — one source folder, dedicated read-only sharing relationship, room name, owner, internal roles, state, opening time, deadline, NDA versions and watermark template.
- **Bidder group and grant** — a named team within one room, its capacity and its folder-specific reading or downloading rights.
- **Participant and admission** — invited email, room, group, role and inviter, with temporary sign-in codes, time-limited sessions and versioned NDA acceptances.
- **Index entry** — a folder or document's ordered location, shared citation number and current descriptive information.
- **Activity event and integration** — a dated action attributable to a room and, when applicable, a visitor, group, document and page. A room's configured receiver receives the specified event types.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A deal-team user with a prepared name, deadline and NDA can turn each supported folder kind into a Draft room in under two minutes without copying documents.
- **SC-002** At the 95th percentile, a visitor sees the first personalised page of a 300-page memorandum less than two seconds after selecting it. Measure across a 40-visitor review, including the first opening.
- **SC-003** With two groups having different grants, every tree, search result, exported index and delivered file matches the requesting group's rights, with zero disclosures of the other group's identity or documents.
- **SC-004** Across a two-visitor review of the same PDF and Office document, every viewed page and every page of each downloaded PDF identifies the correct recipient. The deal team can attribute every tested view and download to the individual.
- **SC-005** A bidder lead can invite an adviser, designate a second lead and remove the adviser in one review session with zero deal-team actions.
- **SC-006** In partner acceptance testing, each seller can identify which bidder opened a selected document from Activity, and a configured CRM receives all five event types for a completed review and closure.

## Assumptions

- Nextcloud 36 excludes Q&A, redaction, AI classification, automatic ordering, federated visitor sign-in and visitor uploads. Existing ordinary public links retain their existing behaviour.
- The index omits page counts. Activity export is CSV only. There is no 24-hour reminder email. Deadlines use the room owner's time zone at entry, display an explicit zone and retain their instant on ownership transfer.
- Source-folder access and external-sharing policy govern room creation. When someone can open a folder but cannot share it externally, the folder owner or an authorised colleague must create the room.
- Citation numbers are room-wide and may have gaps in a bidder's view. Hidden path segments are omitted. Visitors may cite the same number until a structural change or deliberate reorder changes it.
- A visitor email belongs to one bidder group per room. Admins can prepare empty groups before inviting the first lead. Membership limits count distinct invited addresses.
- Company-network CRM delivery depends on instance approval for that destination. Room admins select destinations within that policy. Email delivery, document previews including Office conversion, and instance activity and audit facilities are dependencies.
