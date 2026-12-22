<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Data Rooms

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Data Rooms PRD v0.7, targeting Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing folder (Priority: P1)

As a deal team member, I can open a room from Files and assign colleagues roles so we can run the deal using our existing documents.

**Why this priority**: Deal teams commonly work from a shared folder and need to start without copying documents.

**Independent Test**: Enable the feature and create, schedule, close, reopen and delete rooms using owned, shared and team folders.

**Acceptance Scenarios**:

1. **Given** an eligible creator and an accessible shared folder, **when** they choose **Turn into data room**, name the room and set its NDA and deadline, **then** a draft room uses the existing folder and the creator is its owner and first admin.
2. **Given** a draft with a valid schedule and NDA, **when** the opening time arrives, **then** invited visitors can sign in. At the deadline, visitors see **Room closed**, and existing sessions lose access.
3. **Given** an existing room, **when** an admin transfers ownership to another room admin, **then** the new owner can administer it. Deleting the room removes visitor access and preserves the source documents.

### User Story 2 - Give each bidder a private view (Priority: P1)

As a room admin, I can invite bidder groups and choose which folders each may read or download.

**Why this priority**: A deal team must keep competing bidders and their materials confidential.

**Independent Test**: Configure two groups with overlapping and exclusive grants and compare their administrator previews and authenticated visitor experiences.

**Acceptance Scenarios**:

1. **Given** a parent with a Download grant and a child with a View grant, **when** a visitor opens the child, **then** they can read supported documents and cannot download them.
2. **Given** two groups with distinct grants, **when** either bidder browses, searches, exports the index or requests a document directly, **then** they receive only their own granted content and no other group's identity, membership, count or activity.
3. **Given** a draft with configured grants, **when** an admin selects **Preview as bidder group**, **then** the room home reflects the selected group's grants without changing membership or logging visitor activity.

### User Story 3 - Sign in and accept the NDA (Priority: P1)

As an invited visitor, I can sign in using my email and accept the current NDA before entering the room.

**Why this priority**: The deal team needs attributable access and a record of agreement.

**Independent Test**: Compare invited and unknown addresses, exercise code and session expiry, and replace the NDA while a visitor is signed in.

**Acceptance Scenarios**:

1. **Given** an invitation, **when** the visitor submits the invited email and enters a valid code, **then** they must accept the current NDA before accessing any room content.
2. **Given** invited and unknown addresses, **when** both request a code, **then** both see **Check your inbox** and only the invited address receives a code.
3. **Given** a signed-in visitor, **when** the NDA version changes, **then** room content requires renewed acceptance and Activity records both acceptances.

### User Story 4 - Read, download and cite documents (Priority: P1)

As a visitor, I can open documents with my own watermark, download permitted files, and cite documents using the room index.

**Why this priority**: Reviewers need fast document access and the deal team needs attributable copies.

**Independent Test**: Open and download the same document as two different visitors and export their indexes before and after an editor reorders files.

**Acceptance Scenarios**:

1. **Given** two authorized visitors opening the same supported document, **when** each views its pages, **then** every page shows the respective visitor's watermark, including on repeat opens.
2. **Given** Download access, **when** a visitor downloads a PDF or Office document, **then** every page in the resulting PDF carries that visitor's watermark. Other permitted file types download in their original format.
3. **Given** an editor changes the order, **when** a visitor exports either index format, **then** the export reflects the new numbering and includes only granted documents.

### User Story 5 - Manage my bidder team (Priority: P2)

As a bidder lead, I can invite and remove colleagues and delegate lead duties within my group.

**Why this priority**: Bidder teams change during a deal and can manage those changes directly.

**Independent Test**: Use two bidder groups and exercise invitations, role changes, removals and participant limits as a lead and as a member.

**Acceptance Scenarios**:

1. **Given** a lead with capacity in their group, **when** they invite an adviser and promote a colleague, **then** the adviser gets the standard invitation, the colleague can manage the group, and the room admin can see who invited the adviser.
2. **Given** a lead and a member, **when** the lead attempts to manage another group or the member attempts to manage participants, **then** the operation is denied and participant information remains private.

### User Story 6 - Review and deliver activity (Priority: P2)

As a deal team member, I can review and export room activity. As a room admin, I can send activity to our CRM.

**Why this priority**: Deal teams need a record of participant engagement in the room and in their existing workflow.

**Independent Test**: Generate sign-in, NDA, view, download and close events, compare Activity and CSV, then exercise webhook testing and delivery to an approved endpoint.

**Acceptance Scenarios**:

1. **Given** visitors have signed in and read documents, **when** a deal team member opens Activity or exports CSV, **then** they can attribute events and viewing time to the relevant visitor and group.
2. **Given** a configured approved endpoint and signing secret, **when** a room admin sends a test event, **then** they see the endpoint status and permitted diagnostic response. Subsequent room events arrive with a verifiable signature.
3. **Given** a visitor or an internal editor, **when** they attempt to configure or test a webhook, **then** the request is denied. Visitors cannot view or export Activity.

### Edge Cases

- Reject a second room on the same folder or a room above or below an existing room, including when the same source folder is reached through another share.
- An otherwise hidden parent may be traversed only to reach a granted descendant. Hidden siblings and their metadata stay private.
- Removing a grant, visitor or group takes effect on the next access attempt, including downloads and exports. Closing ends all visitor sessions. Reopening requires fresh sign-in.
- Expired or redeemed codes cannot be used. The fifth wrong attempt pauses sign-in for that address for 15 minutes.
- A conversion failure shows a clear error and never substitutes an unwatermarked PDF or Office original. A file revision displays the current content and retains its index number if its position is unchanged.
- Reject invitations above the participant cap and changes that leave a group without a lead. Protect both checks when requests are made concurrently.
- An unavailable webhook endpoint does not interrupt visitor access or local Activity. Events remain visible to the deal team even if webhook delivery fails.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Eligible accounts MUST be able to turn owned, shared and team folders they can open in Files into rooms without copying content. Each source folder MUST belong to at most one room, and rooms MUST NOT overlap by nesting.
- **FR-002** — Rooms MUST support Draft, Open and Closed states. Drafts are deal-team-only. Room admins MUST be able to open and close manually, schedule opening, and reopen a closed room. Visitor access MUST end at the bid deadline, even while administrative status updates are pending. Reopening after the deadline requires a new future deadline.
- **FR-003** — The creator MUST become owner and first room admin. Room admins MUST be able to manage internal admin, editor and viewer assignments and transfer ownership to another room admin. Admins manage settings, lifecycle, bidders, grants and integrations. Admins and editors organize documents and reorder the index. All deal-team roles can read all room documents, download them and see Activity. Room administration MUST remain available to the remaining room admins if the creator leaves, subject to the source folder's availability and access policy.
- **FR-004** — Admins MUST be able to delete the room, bidder groups, participants, grants, visitor sessions and room access link while preserving the folder and its files.
- **FR-005** — Room admins MUST be able to name and manage bidder groups up to the configured room limit, initially 50. A group's name and membership MUST be visible only to the deal team and authorized participants of that group, with the full participant roster in My team available only to its leads.
- **FR-006** — Admins MUST be able to set View and Download grants by group and folder. The nearest explicit folder grant applies, with no access where no grant applies. View permits supported viewer access and Download adds file download. Visitors MUST have read-only access.
- **FR-007** — Visitor isolation MUST apply across the room home, navigation, listings, search, direct links, previews, downloads, exports and participant actions. Every visitor operation MUST enforce the current room, participant, group, session, NDA and applicable grant or role. Visitor responses MUST exclude other groups' metadata, membership, counts and activity. Ordinary public links MUST retain existing behavior.
- **FR-008** — Room admins MUST be able to preview a selected group's room home before opening, including its effective folder and document visibility.
- **FR-009** — Invitations MUST include the room name and **Join room** action. Invited visitors MUST sign in using a single-use six-digit email code valid for 10 minutes. Code requests and verification MUST be throttled. Five wrong codes for an address MUST pause sign-in for that address for 15 minutes. Code requests MUST display the same confirmation for invited and unknown addresses and send mail only for invited addresses eligible to sign in.
- **FR-010** — Admins MUST be able to upload and replace the NDA. Visitors MUST accept the current NDA before entering room content. Activity MUST store and show each acceptance's time, address and version.
- **FR-011** — Visitor sessions MUST expire after 12 hours and end when the visitor or group is removed or the room closes. Revoked sessions MUST remain invalid after reopening or reinvitation.
- **FR-012** — Bidder leads MUST be able to invite, promote, demote and remove participants in their own group from **My team**. Admin and lead invitations MUST use the same format. Admins MUST see all participants and their inviter on **Participants**. The configurable participant cap MUST default to 25 per group and include pending invitations and leads.
- **FR-013** — The viewer MUST display PDF, supported Office documents and images as page images prepared by the service. It MUST disable text selection and the viewer's browser print action. For other file types it MUST show a file card and offer a download only with Download access.
- **FR-014** — Each viewer page MUST carry a diagonal watermark. The default contains the current visitor's email, group and viewing date and time. Room admins MUST be able to customize the template with `{email}`, `{group}`, `{datetime}` and `{room}`, while retaining visitor attribution on every page. Previously viewed pages MUST never display another visitor's watermark.
- **FR-015** — Authorized visitor downloads of PDFs and Office documents MUST be PDFs with the visitor's watermark on every page. Authorized downloads of other formats MUST preserve the original file.
- **FR-016** — Folders and documents MUST have hierarchical numbers based on position in the room. Admins and editors MUST be able to change order, with numbering and the index refreshed when document metadata, structure or order changes.
- **FR-017** — The room header MUST show the deadline for admitted visitors and offer the index in PDF and XLSX to all admitted users. The index MUST contain document number, path, size and upload date. The deal team gets all entries. Visitor exports MUST contain only granted entries with their room reference numbers.
- **FR-018** — Room Activity and the deal team's activity feed MUST record sign-ins, NDA acceptances, document and page views with time spent, downloads and room closures. The Activity view and CSV MUST support review by visitor and group, with identifying details for each applicable event. Visitors MUST have no access to Activity.
- **FR-019** — Room admins MUST be able to configure one JSON activity webhook per room, including approved on-premises CRM destinations over HTTP or HTTPS. The instance MUST enforce destination approval on each test and delivery. Only instance administrators or their authorized delegates may approve destinations. Configured secrets MUST be protected from disclosure and produce an HMAC-SHA256 signature header.
- **FR-020** — Webhooks MUST send `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` events with room and time, plus bidder group, visitor email and document index number where applicable. Failed deliveries MUST be retried up to three times within 30 minutes. Room admins MUST be able to send a sample and see its HTTP status and a bounded diagnostic response that excludes secrets.
- **FR-021** — Data Rooms MUST ship disabled. Instance admins MUST be able to enable it. Instance admins and authorized delegates MUST be able to set creator groups (all accounts by default), default watermark, participant cap, bidder-group cap and code email sender name in **Administration → Data rooms**.
- **FR-022** — The administrative audit log MUST record configuration changes, room creation, deletion, opening and closure, group creation and deletion, grant changes, participant invitations and removals including the responsible actor, and webhook destination changes. Product reporting MUST capture rooms created, visitors per room, median and p95 time to first page, and share of rooms using webhooks.

### Key Entities *(include if feature involves data)*

- **Room and deal team** — Source folder, owner, internal roles, name, lifecycle, schedule, NDA and watermark settings.
- **Bidder group and folder grant** — Room-scoped group, participant capacity and folder-specific access levels with inheritance.
- **Participant, invitation, code and session** — Email identity, group, role, inviter, temporary proof of email access and time-limited room access.
- **NDA version and acceptance** — Versioned terms and records of which participant accepted them and when.
- **Room index entry** — Position-based number, path, size and upload date associated with a document.
- **Activity event and webhook configuration** — Attributed room activity, delivery destination and optional secret.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In design-partner testing, at least 90% of eligible deal-team users create a draft from an existing folder in under two minutes, with the room name, deadline and NDA ready beforehand. Include owned, shared and team folders.
- **SC-002** — For a representative 300-page document, p95 elapsed time from an admitted visitor opening the document to seeing the first watermarked page is under two seconds. Include first and repeat opens and publish the test conditions.
- **SC-003** — With 50 groups and 25 participants per group under default limits, all representative access checks preserve group isolation, including direct access, grants, index exports, search and participant management. Additional groups and participants are rejected at the respective limits.
- **SC-004** — Across the representative sign-in, NDA, view, download and closure journeys, 100% of actions produce the expected local event with applicable attribution. Each supported webhook event type reaches a healthy approved test endpoint.
- **SC-005** — At least 90% of design-partner leads complete an invite, promotion and removal without assistance from the deal team or facilitator.

## Assumptions

- The index omits page counts in Nextcloud 36 to keep regeneration responsive. Activity exports use CSV only. There is no 24-hour deadline reminder.
- The room uses the owner's time zone at the time the deadline is set, displays it alongside the deadline and preserves the scheduled instant if ownership changes. Manual closure remains in effect until an admin reopens.
- The first invitee is the initial lead. Multiple leads are permitted, and an email can belong to only one group per room so sign-in unambiguously identifies its grants. A group can exist empty while being configured.
- A child grant can make a descendant reachable through a limited ancestor path. Visitor indexes use shared reference numbers so numbers can have gaps, and gaps are not annotated with hidden document information. Numbers remain stable while relative positions stay unchanged.
- Room creation and ongoing access depend on the source folder remaining available under the instance's sharing policy. The backing room link confers access only through the room's visitor rules.
- Watermark customization retains the visitor email for attribution. Viewing time means observed time with the document or page visible in the viewer and is recorded as a duration.
- Instance-managed destination approval allows legitimate internal CRM delivery while limiting where room data may be sent. Test responses expose only bounded diagnostics to room admins.
- Email delivery, document conversion for supported Office types and the instance's activity and audit services are dependencies. The design-partner beta is targeted for 4 February 2027, feature freeze for 18 February 2027 and general availability for Nextcloud 36.
- Q&A, redaction, AI classification, automatic index ordering, federated visitor sign-in and visitor uploads are outside this release.
