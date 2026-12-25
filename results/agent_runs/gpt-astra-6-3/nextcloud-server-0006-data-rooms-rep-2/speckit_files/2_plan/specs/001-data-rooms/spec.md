<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout (feature directory `001-data-rooms`)
**Created**: 2026-12-25
**Status**: Draft
**Input**: Data Rooms PRD v0.7, 3 December 2026, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a deal folder for review (Priority: P1)

Marc turns an existing shared folder into a room, adds counsel and bankers, and hands responsibility to counsel before leaving the deal.

**Why this priority**: Deal teams need to retain the original documents and control the review period.

**Independent Test**: Use a shared folder, two internal accounts and a scheduled deadline to exercise the room lifecycle.

**Acceptance Scenarios**:

1. **Given** an eligible creator, **When** Marc selects **Turn into data room**, names it, sets a deadline and supplies the NDA, **Then** he owns a Draft containing the existing files and only the deal team can enter.
2. **Given** counsel is an admin, **When** Marc transfers ownership and leaves, **Then** counsel retains control and the room opens on schedule.
3. **Given** an open room, **When** the deadline arrives, **Then** even active visitors see **Room closed** and counsel can set a later deadline and reopen.
4. **Given** a room with invitations, **When** counsel deletes it, **Then** its entry link stops working and the original folder, files and unrelated shares remain intact.

### User Story 2 - Review only the permitted documents (Priority: P1)

Sophie previews each bidder's access. Jana verifies her email, accepts the NDA, reads a contract and cites its number to her lawyer.

**Why this priority**: A deal depends on confidential participation and traceable disclosure.

**Independent Test**: Give two groups different rights over the same document and separate private folders. Compare their home pages, searches, exports, page images and downloads.

**Acceptance Scenarios**:

1. **Given** a Draft with two groups, **When** Sophie previews either group, **Then** she sees its permitted tree and index without opening the room or generating bidder activity.
2. **Given** an open invitation, **When** Jana verifies her code, **Then** only NDA acceptance unlocks the home, deadline, tree and index. An uninvited address sees the same inbox prompt but receives nothing.
3. **Given** a Download folder with a View subfolder, **When** Jana opens a contract there, **Then** every page identifies her and she cannot download it. A permitted Office file in the parent downloads as a personalized PDF.
4. **Given** both groups open the same page, **When** each exports the index, **Then** the shared citation matches, each page identifies its own reader and neither export reveals the other group's private entries.

### User Story 3 - Bring advisers into the bidder team (Priority: P2)

Jana invites advisers and delegates team management to a colleague.

**Why this priority**: Bidders can staff their review without waiting for the seller.

**Independent Test**: Start with a lead in each of two groups and a small participant limit.

**Acceptance Scenarios**:

1. **Given** a free place, **When** Jana invites and promotes a colleague, **Then** that colleague can manage only Jana's group after sign-in and acceptance, and Sophie sees Jana as inviter.
2. **Given** a full group, **When** either an admin or lead invites someone, **Then** no invitation is issued. Removing a participant frees a place and immediately ends their access.
3. **Given** a second lead, **When** Jana demotes them, **Then** they retain reading rights and lose management rights immediately.

### User Story 4 - Follow deal activity (Priority: P2)

Sophie reviews engagement by bidder and sends events to the firm's deal system.

**Why this priority**: The seller needs evidence of disclosure and timely follow-up.

**Independent Test**: Run a known sequence of visits against a test destination and reconcile the activity report, CSV and delivered events.

**Acceptance Scenarios**:

1. **Given** a visitor signs in, accepts, reads two pages and downloads, **When** a deal viewer filters by group and visitor, **Then** the report and CSV agree on attribution, pages and reading times. Visitors cannot see either report.
2. **Given** a configured destination, **When** Sophie sends a test, **Then** she sees the status and response. A temporary outage during a real visit leaves the visit recorded and delivery is retried.

### User Story 5 - Govern room creation (Priority: P3)

An instance admin enables rooms and delegates management of defaults.

**Why this priority**: Organizations need a controlled rollout across departments.

**Independent Test**: Compare a delegated administrator, an eligible creator and an excluded account before and after a settings change.

**Acceptance Scenarios**:

1. **Given** a fresh installation, **When** the app is disabled, **Then** no room creation action is available.
2. **Given** an enabled app, **When** a delegate restricts creation and changes defaults, **Then** only selected groups can create, new rooms use the defaults and the audit identifies the change.

### Edge Cases

- Simultaneous attempts to create overlapping rooms or claim the last participant place yield only one success, including through different shared views of a folder.
- A granted child beneath a hidden parent appears as an accessible starting point. Breadcrumbs and exported paths omit hidden names.
- Moving content outside the room removes it from room access. Moving it within the room recomputes inherited rights and numbering before the next read.
- A new document version replaces old pages. Failed conversion shows an unavailable message and never substitutes an unmarked protected original.
- A changed NDA blocks the next content request until accepted. Reopening never restores expired or revoked sessions.
- If a room folder disappears, access stops. A replacement folder with the same name does not inherit the room.

## Requirements *(mandatory)*

### Functional Requirements

#### Administration and lifecycle

- **FR-001** The bundled Data Rooms app MUST ship disabled. Only instance admins may enable it. Instance admins and delegates for **Administration → Data rooms** MUST be able to set creator groups (default all accounts), default watermark, participants per group (25), groups per room (50) and code email sender name.
- **FR-002** Eligible accounts MUST be able to create a room from any folder they can open in Files, including owned, shared and team folders, without copying content. A folder MUST belong to at most one room, with no nested rooms.
- **FR-003** The creator MUST become owner and first admin. Admins MUST be able to assign internal accounts as admins, editors or viewers and transfer ownership to another room admin. The room MUST survive the creator's departure after transfer.
- **FR-004** Only room admins may change settings, manage groups and grants, configure integrations, open, close, reopen or delete. All deal roles MUST be able to read and download all room documents, export the index and review activity. Only admins and editors may organize documents and reorder the index.
- **FR-005** Admins MUST set a name, deadline and versioned NDA before opening. Draft is deal-team only. Opening may be manual or scheduled before the deadline. Manual closure or reaching the deadline MUST immediately end visitor access and show **Room closed**. Reopening requires a future deadline and fresh sign-in.
- **FR-006** Deletion MUST remove the room, its dedicated link, memberships, grants and visitor sessions while preserving source content and independent shares.

#### Bidder separation and entry

- **FR-007** Admins MUST be able to create, rename and remove named bidder groups up to the configured limit. The first invitee becomes lead. Invitations from either inviter type MUST include the room name and **Join room** action in the same format.
- **FR-008** A group's nearest explicit folder grant MUST govern descendants. View permits room viewing only. Download also permits file download. No applicable grant means no visibility. Admins MUST be able to preview the selected group's home before opening.
- **FR-009** Every room entry point, including direct links, previews, embedded views, file access, search, lists and exports, MUST enforce current room, role, membership, NDA and content rights before releasing information or acting. A room link alone confers no access. Visitors MUST never discover another group's existence, count, names, people or activity. Visitors cannot upload or modify files.
- **FR-010** Only invited addresses in an open room MUST receive a six-digit email code. All requests MUST display **Check your inbox** regardless of eligibility. Apply instance brute-force throttling to requests and verification. Codes expire after ten minutes, work once and apply only to the invited address and room. Five incorrect attempts pause sign-in for that address for 15 minutes, including across code requests.
- **FR-011** Visitor sessions MUST expire 12 hours after verification. Before seeing room content visitors MUST accept the current NDA. Record address, version and acceptance time for each acceptance. A returning visitor need not reaccept an unchanged version.
- **FR-012** Leads MUST be able to list, invite, promote, demote and remove participants only within their own group through **My team**. Members cannot manage participants. Admins MUST have equivalent room-wide controls and see each inviter on **Participants**. Both invitation paths MUST enforce the participant limit.
- **FR-013** Removing a participant or group MUST immediately invalidate affected access and outstanding codes. Role and grant changes MUST apply on the next action, including during an existing visit.

#### Reading and citation

- **FR-014** Home MUST show the permitted folder tree, index and bid deadline. The viewer MUST present PDF, Office and image content as page images with text selection and browser printing disabled within the viewer. Other formats MUST show a file card with download offered only when authorized.
- **FR-015** Each visitor page MUST carry a diagonal watermark with that visitor's email, group and viewing date and time. Admins may customize wording using `{email}`, `{group}`, `{datetime}` and `{room}` while retaining required attribution. Repeat views MUST reflect the current reader and document version.
- **FR-016** Authorized visitor downloads of PDF and Office files MUST be PDFs with the visitor's watermark on every page. Other authorized downloads MUST retain the original file.
- **FR-017** Each folder and document MUST have a hierarchical position number, such as 4.2.7. Changes to contents or order MUST refresh the index and affected numbers. Filtering MUST preserve room-wide numbers.
- **FR-018** All room participants with current access MUST be able to export their visible index from the header as PDF or XLSX, including number, permitted path, size and upload date for each visible document, including View items.

#### Reporting and integrations

- **FR-019** Room Activity and the deal team's activity feed MUST record sign-ins, NDA acceptances, document and page views with time spent, downloads and closure. Deal roles MUST be able to filter by group and visitor and export CSV. Visitors MUST see no activity.
- **FR-020** Each room MUST support one optional activity webhook for HTTP or HTTPS destinations, including approved on-premises systems. Admins may supply a shared secret for signed delivery and send a sample event to inspect the response status and body.
- **FR-021** Deliver sign-in, acceptance, document view, download and closure events with room and time plus group, visitor email and document number where applicable. Failed deliveries MUST receive up to three retries over 30 minutes without delaying room use or losing local history.
- **FR-022** The administrative audit MUST identify actor, time and affected subject for settings changes, room creation, deletion, opening and closure, group creation and deletion, grant changes, participant invitations and removals including inviter, and webhook address changes. Scheduled actions MUST be distinguishable from manual ones.
- **FR-023** Product reporting MUST measure rooms created, visitors per room, median and 95th percentile time to first page and proportion of rooms using a webhook.

### Key Entities *(include if feature involves data)*

- **Room** associates one existing folder with its owner, internal roles, state, schedule, NDA versions, watermark and optional activity destination.
- **Bidder group** belongs to one room and holds participants and folder grants. Each grant pairs one group and folder with an access level.
- **Participant** identifies an invited email, group, role and inviter. Codes and sessions establish temporary identity. Acceptance records link that identity to a dated NDA version.
- **Index entry** describes a folder or document and its current position in the shared ordering.
- **Activity event** records a timed action with applicable visitor, group, document, page and duration. Administrative audit records track management actions separately.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** An eligible deal professional can create a named Draft with deadline and prepared NDA in under two minutes from each supported folder type without re-uploading documents.
- **SC-002** Across 100 opens of a representative 300-page memorandum by 40 visitors, the 95th percentile from selecting the document to seeing its readable watermarked first page is under two seconds, including first and repeat opens.
- **SC-003** In a three-bidder review, every displayed and exported document matches the expected grants, with zero disclosures of other bidders or denied content and matching citations for common files.
- **SC-004** Every sampled visitor page and every page of downloaded PDF and Office conversions identifies the correct reader. All scripted views and downloads reconcile to the correct person in Activity and CSV.
- **SC-005** A bidder lead can invite two colleagues and an adviser, promote a colleague and remove an adviser without seller assistance. Zero actions by removed visitors succeed after revocation.
- **SC-006** A deal administrator can reconcile all five event types with the destination after a temporary outage resolved before the first retry, without manually resending events.

## Assumptions

- Nextcloud 36 targets the four design partners on 4 February 2027, feature freeze on 18 February and general availability with the release. All priorities are in scope.
- Use the owner's time zone when setting deadlines, display the zone to visitors and preserve the instant through ownership transfer. Omit page counts and 24-hour reminders. Activity exports are CSV only. XLSX remains available for the index.
- Numbering stays stable while positions stay unchanged. Bidder confidentiality takes precedence over a complete room-wide export. Gaps may remain without identifying hidden entries or groups.
- Each email belongs to one group per room. Pending invitations count toward capacity. Keep at least one lead in a populated group and transfer ownership before removing an owner. Defaults apply to new rooms and groups.
- A visitor's email is the personal identifier. Reading time counts time with the page visible in the active window. Historical events retain attribution and the citation at the time of viewing.
- Existing Files and sharing policies, email delivery, document conversion, activity reporting and administrative auditing are dependencies. Private network destinations require instance approval for both tests and delivery. Existing public links retain their independent behavior.
- Excluded from this release are Q&A, redaction, automated classification or ordering, federated visitor sign-in, visitor uploads and replacement of ordinary public sharing.
