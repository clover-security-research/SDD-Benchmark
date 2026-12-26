<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout (feature directory `001-data-rooms`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7, 3 December 2026, for Nextcloud 36

Deal teams can run a sale, fundraising round or tender from an existing folder. Each bidder reviews a private selection of documents under a confidentiality agreement (NDA). The seller can trace each view and download.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and close a shared deal folder (Priority: P1)

Marc creates a room from a folder shared with him, appoints Sophie and sets a deadline.

**Why this priority**: The team needs one working copy and control over when disclosure begins and ends.

**Independent Test**: Use a shared folder with known files, a second admin and a scheduled opening and closing.

**Acceptance Scenarios**:

1. **Given** an eligible creator, **When** Marc chooses *Turn into data room*, names it, supplies NDA text and sets a deadline, **Then** the team sees a draft containing the existing files and visitors cannot enter.
2. **Given** Sophie takes ownership and Marc leaves, **When** the opening time arrives, **Then** the room opens with its original contents and grants.
3. **Given** an active visitor, **When** the deadline arrives, **Then** further reads show *Room closed*. **When** Sophie reopens with a future deadline, **Then** the visitor must sign in again.
4. **Given** a closed room, **When** Sophie deletes it, **Then** its entry link stops working and the source folder, files and unrelated shares remain intact.

### User Story 2 - Review only authorised material (Priority: P1)

Sophie previews each bidder’s access. Jana signs in, accepts the NDA and reads the material released to her group.

**Why this priority**: A disclosure to the wrong bidder can compromise the sale.

**Independent Test**: Give two groups a common PDF, separate private folders and different download rights. Compare their sessions and exports.

**Acceptance Scenarios**:

1. **Given** a draft, **When** Sophie previews either group, **Then** its tree, search results, index and available actions match that group’s eventual view.
2. **Given** an invitation, **When** Jana verifies her email, **Then** she sees the NDA before any content. Acceptance reveals the authorised tree, index and deadline.
3. **Given** a Download folder with a View child, **When** Jana opens both documents, **Then** every page identifies her and only the parent document can be downloaded as a marked PDF.
4. **Given** two visitors opening the same page in succession, **When** each reads it, **Then** each sees only their own identity and group. Neither discovers the other group through the room.
5. **Given** an active session, **When** the NDA changes, **Then** subsequent content waits for renewed acceptance. Removing the group ends access immediately.

### User Story 3 - Delegate bidder staffing (Priority: P2)

Jana brings in an adviser and promotes a colleague to share responsibility.

**Why this priority**: Bidders can staff their review without waiting for the seller.

**Independent Test**: Start with a lead and member in each of two groups and one free seat in Jana’s group.

**Acceptance Scenarios**:

1. **Given** the last seat, **When** Jana invites her adviser, **Then** the adviser receives the standard invitation, Sophie sees Jana as inviter and another invitation cannot exceed capacity.
2. **Given** a promoted colleague, **When** they remove the adviser, **Then** the adviser loses access and the seat becomes available.
3. **Given** a demoted lead, **When** they try to change membership, **Then** no change occurs. A current lead also cannot list or change another group.

### User Story 4 - Cite the current document set (Priority: P2)

An editor orders the deal documents so advisers can cite the same numbers.

**Why this priority**: Shared references reduce ambiguity in negotiations.

**Independent Test**: Reorder a nested folder and compare the header exports with the tree as editor and bidder.

**Acceptance Scenarios**:

1. **Given** document 4.2.7 visible to both readers, **When** either exports the index in either format, **Then** its number agrees across views and hidden material has no entries in the bidder export.
2. **Given** a reordered document, **When** the editor saves, **Then** the next list and exports reflect the new position. A room viewer cannot reorder it.

### User Story 5 - Reconcile the review with the deal record (Priority: P2)

Sophie follows engagement in Activity and sends events to the company’s deal management system.

**Why this priority**: The seller needs evidence of disclosure and a consistent deal history.

**Independent Test**: Record a scripted visit, compare the activity export with the visit and observe deliveries to a test destination.

**Acceptance Scenarios**:

1. **Given** a sign-in, acceptance, two pages read and one download, **When** a team viewer exports activity, **Then** records identify the visitor, group, agreement version, documents and page durations. Visitors cannot retrieve the report.
2. **Given** an approved on-premises destination, **When** Sophie sends a sample, **Then** she sees its status and response. A temporary outage during a real visit leaves room access and local records available while delivery retries.
3. **Given** delegated settings access, **When** a delegate changes defaults, **Then** the audit trail identifies the change and new rooms use the defaults. Delegation alone gives no room access.

### Edge Cases

- A second creation attempt on the same folder, an ancestor or a descendant fails without changing either tree. Concurrent attempts can create at most one overlapping room.
- A granted child of an ungranted folder appears as an accessible entry without hidden ancestor names, siblings or hidden path segments.
- Moving a file outside the room removes it from subsequent reads and exports. Replacing it exposes only the current version for new reads.
- A rendering failure offers a retry and never substitutes an unmarked original for a required marked rendition.
- At the fifth wrong code, even a correct code cannot start a session during the pause. Requesting another code does not clear the failure count.
- Concurrent invitations must respect the final seat. A lead cannot remove or demote the last lead of a populated group.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Ship Data Rooms disabled. Instance admins can enable it. Only instance admins and delegates for Administration → Data rooms may configure creator groups (all accounts by default), default watermark, participants per group (25), groups per room (50) and code email sender name.
- **FR-002**: Offer eligible accounts creation from any folder they can open in Files, including owned, shared and team folders. Use the existing content in place. Enforce one room per folder and prohibit nesting.
- **FR-003**: Record the creator as owner and first admin. Keep the room available independently of the creator’s continued membership. Admins including the owner can appoint internal admins, editors and viewers and transfer ownership to an existing admin.
- **FR-004**: Only room admins may change room settings, manage groups and grants, manage participants across groups, configure integrations, open, close or delete the room. All deal-team roles can read and download all room documents, export the index and follow activity. Admins and editors can organise documents and reorder the index.
- **FR-005**: Support a name, versioned NDA text, optional opening time and bid deadline. Draft is team-only. Open manually or on schedule and close manually or at the deadline. Show the deadline on the open home and *Room closed* after closure. Allow manual reopening with a future deadline.
- **FR-006**: Deletion removes room access, its dedicated link, sessions, participants, groups and grants while preserving source data and ordinary shares.
- **FR-007**: Enforce the configured group maximum. Each named group’s first invitee is a lead. Show group names only to the deal team and the respective group. Reveal no other group’s existence, count, identities or actions to visitors.
- **FR-008**: Apply the nearest explicit folder grant for the current group to all contents below it. View permits viewing only. Download adds permitted downloads. No applicable grant means invisible and inaccessible.
- **FR-009**: Check current room, role, membership, session, NDA and applicable rights before each protected operation, including direct links, previews, file access, search, exports and participant changes. Room links alone confer no access. Visitors cannot upload, edit or delete files. Admins can preview any group’s effective home before opening without recording a bidder visit.
- **FR-010**: Send the room name and *Join room* action for invitations from either admins or leads. Visitors use email only, without an account. Throttle requests through existing sign-in protections. Show the same *Check your inbox* response for all addresses and send a six-digit code only to invited addresses for an open room.
- **FR-011**: Bind codes to the invited address and room, expire them after ten minutes and allow one use. Pause sign-in for that address for 15 minutes after five wrong codes. End sessions after 12 hours or immediately on participant removal, group removal or closure.
- **FR-012**: Require acceptance of the current NDA before showing room material, including listings and index exports. Record address, time and version for each acceptance and require acceptance again on a version change.
- **FR-013**: In *My team*, leads may list, invite, promote, demote and remove only their own group’s participants. Members have no management rights. Admins see all participants with inviter on *Participants*. Count pending invitations toward the configured participant limit.
- **FR-014**: Present PDF, Office and image documents as page images in the room viewer with text selection and browser printing disabled there. Show a file card for unsupported formats and offer download only where permitted.
- **FR-015**: Mark every displayed visitor page diagonally with that visitor’s email, group and viewing date and time. Admins can customise the template with `{email}`, `{group}`, `{datetime}` and `{room}`. Preserve mandatory attribution across all templates and repeated views.
- **FR-016**: Deliver authorised visitor downloads of PDF and Office files as PDFs marked on every page for the recipient at download time. Deliver other authorised types as originals.
- **FR-017**: Number every folder and file by hierarchical position starting at one at each level. Maintain common numbers across groups until positions change. Refresh the index on every change. Offer PDF and XLSX from the header to all admitted users, listing only accessible documents with number, visible path, size and upload date, without page counts.
- **FR-018**: Record sign-ins, NDA acceptances, document and page views with time spent, downloads and closures. Show room history in room Activity and Nextcloud Activity only to the deal team. Support review by visitor and group and CSV export. Preserve event-time attribution through reordering and participant removal.
- **FR-019**: Allow one webhook per room for HTTP or HTTPS destinations including permitted company-network systems. Support an optional shared secret for signed deliveries. A test sends sample data and shows the status and response to the room admin.
- **FR-020**: Send visitor.signed_in, nda.accepted, document.viewed, document.downloaded and room.closed events with room and time, plus group, visitor email and document number where applicable. Retry failed deliveries up to three times over 30 minutes without blocking room use.
- **FR-021**: Audit administration changes, room creation, opening, closure and deletion, group creation and deletion, grant changes, invitations and removals with inviter and acting person, and webhook address changes.
- **FR-022**: Measure rooms created, visitors per room, median and 95th percentile time to first page, and proportion of rooms with a webhook. Keep these reports unavailable to visitors.

### Key Entities

- **Room** links one source folder to an owner, internal team, lifecycle, schedule, agreement versions, watermark and optional delivery destination.
- **Bidder group** holds a private roster. Each participant has an invited email, inviter and lead or member role. A folder grant connects one group to one folder at one access level.
- **Visitor session** represents a verified participant for a limited period. An NDA acceptance associates that participant with a version and time.
- **Index entry** associates an item with its current position and descriptive details.
- **Activity event** captures what happened, when and by whom, with document, page and duration where applicable. A delivery conveys a reportable event to the room’s destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In timed trials with prepared NDA text, at least 9 of 10 eligible organisers create a named draft with a deadline in under two minutes without copying files. Include owned, shared and team folders.
- **SC-002**: Across a 50-group exercise with common and private material, every group sees exactly its granted set across browsing, search and both exports, with zero disclosures of other bidders or unauthorised downloads.
- **SC-003**: For 40 bidders opening the same 300-page memorandum, the 95th percentile from selecting the document to seeing its readable, personally marked first page is under two seconds. Include the first opening.
- **SC-004**: In the review exercise, every displayed page and every page of a downloaded PDF or converted Office document identifies the correct recipient. Every observed view and download matches an attributable activity record.
- **SC-005**: At least 9 of 10 first-time leads independently invite an adviser, promote a colleague and remove the adviser without seller help.
- **SC-006**: In all expiry, closure and removal scenarios the next protected request is denied. All five reportable event types reach a working destination and a destination restored before the last retry receives the outstanding event.

## Assumptions

- Use the owner’s time zone when setting opening and deadline times. Display the zone and preserve the chosen instants through ownership changes. Reject openings at or after the deadline. No 24-hour reminder is included.
- Omit index page counts to keep regeneration quick. Activity export is CSV only. Index numbers can have gaps after filtering and change with order. Hidden ancestors are omitted from displayed paths.
- Treat one email as one participant per room to keep sign-in unambiguous. Reject duplicates without revealing membership elsewhere. Admins can resolve last-lead changes by appointing a replacement or deleting the group.
- Use current instance limits for new admissions without evicting existing participants or groups when limits fall. Require the three attribution fields in customised watermarks.
- Count visible reading time, excluding time spent on a hidden page. Preserve existing audit retention rules. Company-network delivery assumes instance permission for the destination, including test deliveries.
- Depend on existing folder sharing, outbound email, document conversion, activity reporting and administrator auditing. Ordinary public links retain their existing behaviour.
- Nextcloud 36 targets a four-partner beta on 4 February 2027 and feature freeze on 18 February. Scope excludes Q&A, redaction, automated classification or ordering, federated visitor sign-in and visitor uploads.
