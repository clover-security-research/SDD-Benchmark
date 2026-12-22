<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Data Rooms

**Feature Branch**: — (detached checkout)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Data Rooms PRD v0.7, 3 December 2026. Deal teams share existing Nextcloud documents with external bidders under an NDA and track who reads or downloads them.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set up and run a room (Priority: P1)

A deal coordinator turns a shared deal folder into a room and brings in colleagues to prepare it for bidding.

**Why this priority**: Deal teams need to prepare and run a room from the documents they already manage.

**Independent Test**: Start with a shared folder and three internal accounts. Create a room, assign roles, and run it through opening, closing, reopening, and deletion.

**Acceptance Scenarios**:

1. **Given** an eligible account with a personal, incoming shared, or team folder, **when** it chooses **Turn into data room**, **then** it becomes owner of a Draft room referencing the existing files.
2. **Given** a Draft room, **when** its admin sets the NDA, schedules opening and a deadline, and adds colleagues, **then** their role permissions apply and external access starts and ends at the configured times.
3. **Given** a Closed room, **when** an admin reopens it for a final round, **then** still-invited visitors can sign in again. When the admin deletes the room, its invitation stops working and the source folder and files remain.

### User Story 2 - Give each bidder access to the right documents (Priority: P1)

A room admin grants each bidder group the documents it needs. An invited visitor signs in and accepts the NDA to see that group's view.

**Why this priority**: The deal team must keep deal documents and the identities of competing bidders confidential.

**Independent Test**: Seed two groups with overlapping and disjoint grants, invite one lead per group, and compare each group's preview and actual visitor experience.

**Acceptance Scenarios**:

1. **Given** a Download folder with a View subfolder and another branch granted exclusively to a competing group, **when** an admin previews the first group, **then** it sees the Download folder, the View override and only its own visible branches.
2. **Given** an invitation to an Open room, **when** the recipient enters a valid emailed code and accepts the current NDA, **then** the room shows its deadline and the visitor's permitted documents and index.
3. **Given** a signed-in visitor, **when** they browse, search, export the index, or directly request content outside their grants, **then** neither the content nor information about other groups is disclosed.
4. **Given** an uninvited address, expired or used code, or an address paused by failed attempts, **when** sign-in is attempted, **then** no session is granted and code requests do not reveal invite status.

### User Story 3 - Read, download, and cite documents (Priority: P1)

A visitor reads personalized pages, downloads permitted files, and cites documents using the room index.

**Why this priority**: Bidders need fast access and consistent references while the deal team needs attributable documents.

**Independent Test**: Use two approved visitors with different grant levels and a fixture containing PDF, Office, image, and unsupported files.

**Acceptance Scenarios**:

1. **Given** two visitors opening the same supported file, **when** they view the same page, **then** each receives a page with their own watermark.
2. **Given** viewers with View and Download grants, **when** each requests a download, **then** View is denied, Download yields watermarked PDFs for PDF and Office files, and other downloadable types retain their original format.
3. **Given** an editor changes document order, **when** a visitor opens the index or exports either format, **then** updated room numbers match those used by the deal team for the same documents, and all entries are within the visitor's grants.

### User Story 4 - Manage a bidder team (Priority: P2)

A bidder lead brings in advisers, appoints another lead, and removes participants as the deal progresses.

**Why this priority**: Bidder leads can maintain their own teams without waiting for the deal team.

**Independent Test**: Use a lead, a member, and a second bidder group and exercise invitations and role changes through My team.

**Acceptance Scenarios**:

1. **Given** a lead below the participant limit, **when** the lead invites an adviser and later promotes them, **then** the adviser receives the standard invitation, can become a lead, and the room admin can see who invited them.
2. **Given** an active member, **when** the lead removes them, **then** their current and future access ends until reinvited. A member cannot manage the team, and leads cannot list or change participants in another group.

### User Story 5 - Audit activity and deliver it to a CRM (Priority: P2)

A deal team reviews bidder engagement, exports records, and sends selected events to its CRM.

**Why this priority**: Deal teams need to trace access and follow up with bidders from their existing workflow.

**Independent Test**: Generate known room activity and configure a receiving CRM test endpoint authorized by the instance administrator.

**Acceptance Scenarios**:

1. **Given** sign-in, NDA acceptance, page views, and a download, **when** the deal team filters and exports Activity, **then** it can attribute the records and view durations to the correct visitor and group. Visitors cannot see Activity.
2. **Given** a room admin configures a receiving endpoint and secret, **when** the admin sends a test and a visitor opens a document, **then** the admin sees a delivery diagnostic and the receiver gets a verifiably signed event with the corresponding room and document details.
3. **Given** a receiving endpoint temporarily fails or an endpoint is outside instance policy, **when** delivery is attempted, **then** transient failures are retried within the specified window and unapproved destinations receive no requests.

### User Story 6 - Enable and govern the feature (Priority: P3)

An instance administrator enables Data Rooms and sets limits and defaults appropriate to their organization.

**Why this priority**: Organizations need control over who can publish deal materials and how many people can be invited.

**Independent Test**: Start with the feature disabled, enable it, then exercise the settings as an instance admin, an authorized delegate, and an ordinary account.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **when** an instance admin enables it and restricts creators to a group, **then** eligible accounts can create rooms and other accounts cannot.
2. **Given** a delegate has access to the Data rooms administration section, **when** they change defaults or limits, **then** authorized changes apply and are recorded in the admin audit log.

### Edge Cases

- A duplicate or overlapping room is rejected, including when a shared folder is reached through a different location in Files.
- A directly granted descendant beneath an ungranted ancestor remains reachable without disclosing the ancestor's name or other hidden metadata.
- A changed grant, new NDA, expired session, removed participant or group, or room closure applies to the next room request, including to previously opened viewer pages and old export links.
- If conversion fails, the visitor sees a clear unavailable message. A PDF or Office download that cannot be watermarked fails without exposing the original.
- A participant limit includes pending invitations. Concurrent invitations or role changes cannot exceed limits or leave an active group without a lead once its first lead is assigned.
- If a source folder becomes unavailable, room access to its content fails closed. A document moved outside the room ceases to be accessible through it.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Eligible accounts MUST be able to create a room from an openable personal, incoming shared, or team folder via Files, without copying documents. Creation MUST respect applicable instance sharing policy and the authority to make the content available externally.
- **FR-002** — The system MUST reject a second room for the same folder and rooms rooted above or below an existing room.
- **FR-003** — Rooms MUST start in Draft, available only to the deal team. Admins MUST be able to set the room name, opening date and time, bid deadline and versioned NDA, open or close manually, and reopen with a future deadline. Scheduled access MUST begin at opening and end at the deadline. Visitors approaching a closed room MUST see a Room closed page.
- **FR-004** — The creator MUST be the first room admin. Room admins MUST be able to assign internal accounts admin, editor or viewer roles and transfer ownership to another room admin. Admins manage settings, groups, grants, participants and integrations. Admins and editors organize documents and the index. All deal-team roles can read and download room documents and access Activity and index exports, subject to underlying file permissions. Room continuity MUST survive departure of the room creator where the source and publishing authority remain available.
- **FR-005** — Room deletion MUST retire all room access, invalidate sessions and invitations, and remove room configuration, groups and grants while preserving the source files and folders.
- **FR-006** — Room admins MUST be able to create named bidder groups up to the instance limit, default 50. Only the deal team and members of the group may see its name. The first person invited to each group is its first lead.
- **FR-007** — Room admins MUST be able to assign View or Download per folder and group. The nearest explicit grant on the folder or its ancestors applies. View grants access to the room viewer only. Download adds the right to download. Without an applicable grant, content is excluded.
- **FR-008** — Room authorization MUST apply to every room access path and every request for documents or metadata, including direct access, search, previews, downloads, exports and team management. Visitors MUST never learn of other groups, their membership, counts or activity through the room.
- **FR-009** — Room admins MUST be able to preview the selected group's visibility and grant levels before opening, without generating visitor activity.
- **FR-010** — Invited visitors MUST authenticate using a single-use six-digit email code valid for 10 minutes. After five incorrect submissions for an address, sign-in for that address MUST pause for 15 minutes. Code requests and submissions MUST be subject to brute-force throttling.
- **FR-011** — Standard invitation emails MUST identify the room and offer a Join room action. Sign-in code requests MUST show the same Check your inbox message whether or not the address is invited, and only eligible invited addresses may receive codes.
- **FR-012** — Visitors MUST accept the current NDA before accessing room content. A new version MUST require fresh acceptance. Each acceptance MUST be recorded in Activity with time, address and NDA version.
- **FR-013** — Visitor sessions MUST expire after 12 hours. Closing or deleting the room or removing the relevant participant or group MUST end affected access immediately. Reopening MUST require a fresh sign-in.
- **FR-014** — A bidder lead MUST be able to invite, promote, demote and remove participants in their own group via My team, including inviting additional leads through promotion. Lead invitations MUST use the same format as deal-team invitations.
- **FR-015** — Room admins MUST be able to list all participants in the room and see the inviter for each participant.
- **FR-016** — The system MUST enforce the bidder-group participant limit, including leads and pending invitations, with an instance default of 25.
- **FR-017** — PDF, supported Office documents, and images MUST appear as rendered page images in the room viewer. Other file types MUST show a file card and offer a download only to those with Download access.
- **FR-018** — Every viewed page MUST carry a diagonal watermark. The default MUST include visitor email, group name and viewing date and time. Room admins MUST be able to customize the text using `{email}`, `{group}`, `{datetime}` and `{room}`, with visitor email retained on every page. A visitor MUST receive only pages personalized for their own identity and the current document version.
- **FR-019** — Visitor downloads under Download grants MUST deliver PDF and Office documents as PDFs with the same watermark format on each page. Other file types MUST download in their original format.
- **FR-020** — The room viewer MUST disable text selection and suppress document content in the browser print flow.
- **FR-021** — The room MUST assign hierarchical index numbers to folders and documents by position. Admins and editors MUST be able to reorder entries, and index numbers MUST follow the resulting positions.
- **FR-022** — The current room index MUST be available from the room header and exportable as PDF and XLSX by all authorized room users. Each visible document entry MUST show number, visible path, size and upload date. File changes and reordering MUST refresh the index. Visitor exports MUST retain the assigned room numbers while excluding hidden entries and path components.
- **FR-023** — The deal team MUST be able to view and export to CSV sign-ins, NDA acceptances, document and page views with time spent, and downloads by bidder group and visitor. Historical document events MUST remain attributable after renumbering.
- **FR-024** — Activity MUST be restricted to authorized deal-team accounts, including entries shown in Nextcloud Activity.
- **FR-025** — A room admin MUST be able to configure one outbound activity webhook for an instance-authorized destination, including approved private-network CRM endpoints over HTTP or HTTPS. An optional secret MUST enable an HMAC-SHA256 signature on deliveries without exposing the secret.
- **FR-026** — The webhook MUST send JSON for `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, and `room.closed`, with room, time, and the applicable bidder group, visitor email and document index at event time. Failed transient deliveries MUST be retried up to three times within 30 minutes.
- **FR-027** — Room admins MUST be able to send a sample event and inspect the HTTP status and a bounded response shown as inert text, or a delivery error if no response is available. Test and live deliveries MUST follow the same destination restrictions, including any redirected destination.
- **FR-028** — Data Rooms MUST ship disabled. Instance admins and delegated Data rooms administrators MUST be able to configure creator groups (default all accounts), default watermark, participant and bidder-group limits, and the code email sender name once enabled.
- **FR-029** — The admin audit log MUST record configuration changes, room creation/deletion/opening/closing, bidder group creation/deletion, grant changes, participant invitations/removals with inviter attribution, and webhook URL changes. Product metrics MUST cover rooms created, visitors per room, first-page timing (median and p95), and share of rooms using a webhook.
- **FR-030** — Visitors MUST have read-only room access using emailed codes. The release excludes visitor uploads, federated sign-in, Q&A, redaction, AI classification and automatic index ordering. Existing ordinary public links retain their current behavior and room invitations cannot confer ordinary public-link access.

### Key Entities *(include if feature involves data)*

- **Room** — Source folder, owner, name, state, opening time, deadline, current NDA and watermark template.
- **Deal-team assignment** — An internal account's role in a specific room.
- **Bidder group and folder grant** — A room's external team and its View or Download entitlement on a folder.
- **Participant, invitation, code and session** — An invited email address in a bidder group with its role and inviter, and its time-limited credentials and access.
- **NDA and acceptance** — The versioned legal text and each visitor's dated acceptance of a version.
- **Index entry** — A room folder or document's assigned position and its display metadata.
- **Activity event** — A dated room action with applicable visitor, group, document, index at event time, page and viewing duration.
- **Webhook subscription and delivery** — A room's approved destination, optional signing secret, and pending or completed event deliveries.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative deal coordinators create a Draft room from an existing shared folder in under two minutes on their first attempt, starting with the folder open and room details ready.
- **SC-002** — Across the grant and role acceptance scenarios, zero unauthorized requests disclose documents, other bidder groups or activity. The room supports the default 50 groups with up to 25 participants each and rejects additions above the configured limits.
- **SC-003** — The first personalized page of a representative 300-page memorandum appears in under two seconds at p95, measured from opening the document through page display for signed-in visitors in a representative beta environment, including both first and repeat opens.
- **SC-004** — Every supported viewer page and PDF or Office download in the acceptance fixtures carries the correct visitor watermark. Every successful scripted sign-in, NDA acceptance, view and download appears under the correct visitor and group in Activity.
- **SC-005** — At least 90% of representative bidder leads invite an adviser and promote a colleague on their first unassisted attempt.
- **SC-006** — In a scripted CRM exercise, every supported event type arrives with its expected fields at an available approved receiver, and simulated transient delivery failures follow the retry window.

## Assumptions

- Nextcloud 36 is the release target, with the four design partners targeted for beta on 4 February 2027 and a feature freeze on 18 February 2027.
- The room adopts its creator's time zone at creation and displays the zone with the deadline. Changing owners does not shift scheduled instants. A manual close takes precedence over a pending schedule.
- The initial release omits page counts in the index and 24-hour close reminders. Activity export is CSV only. Index export remains PDF and XLSX.
- An index number remains stable until ordering or hierarchy changes. Visitor numbering preserves gaps for consistent citations, and those gaps do not identify other bidders or hidden entries.
- Each email belongs to at most one bidder group within a room. An assigned lead may be removed or demoted only if another lead remains, or if an admin removes the group.
- Eligible users can work from shared folders without owning them. Opening the room to outsiders still requires authorization under the source's sharing rules. Losing the creator's account alone does not revoke independent source authorization.
- A room needs an NDA before opening. The email address is the visitor's watermark identity because sign-in does not collect a verified name. For internal document access, existing file permissions govern access and downloads.
- Document and page dwell time measures visible, active viewing until the page changes, is left, or the active view ends. Closed-room activity remains available to the deal team while the room exists. Deletion retires the room's visitor and activity records while retaining independent administrator audit records under instance policy.
- Email delivery, supported document rendering and a reachable CRM receiver are operational dependencies. CRM destinations, including private hosts, require instance-level approval. The usability thresholds in SC-001 and SC-005 are beta validation targets.
