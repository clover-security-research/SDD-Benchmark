<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Data Rooms

**Feature Branch**: Detached checkout (feature directory `001-data-rooms`)  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7, 3 December 2026, for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a deal folder to selected bidders (Priority: P1)

Marc turns a shared deal folder into Project Falcon. Sophie, his co-admin, checks what each bidder will see before opening.

**Why this priority**: Deal teams need to publish existing documents without copying them or disclosing competing bids.

**Independent Test**: Create a room on a shared folder with two bidder groups and compare each preview against a written grant list.

**Acceptance Scenarios**:

1. **Given** an eligible creator and an enabled app, **When** Marc names the room, supplies an NDA and deadline and adds Sophie, **Then** both can administer the draft and visitors cannot enter.
2. **Given** shared financials and separate bidder folders, **When** Sophie previews each group, **Then** each sees financials and only its own bid material, with the correct download choices.
3. **Given** a scheduled draft, **When** opening time arrives, **Then** invited visitors can begin sign-in and unrelated links continue working as before.

### User Story 2 - Join and read under an NDA (Priority: P1)

Jana signs in by email, accepts the NDA and studies documents attributable to her.

**Why this priority**: Confidential review requires verified identities and enforceable limits on copies.

**Independent Test**: Use two invited mailboxes and one uninvited address in an open room with View and Download folders.

**Acceptance Scenarios**:

1. **Given** identical sign-in prompts, **When** each address requests a code, **Then** only invited addresses receive mail and all see the same acknowledgement.
2. **Given** a valid code, **When** Jana declines the NDA, **Then** no room contents appear. **When** she accepts, **Then** her home shows the deadline, permitted tree and index.
3. **Given** two readers opening the same pages in succession, **When** each reads and downloads an allowed Office document, **Then** every page identifies its own reader and neither can download a View-only document.
4. **Given** an active reader, **When** the NDA changes, **Then** further reading and exports require fresh acceptance.

### User Story 3 - Close and account for access (Priority: P1)

Sophie reviews engagement and ends access at the bid deadline.

**Why this priority**: The seller must establish who saw each document and when access ended.

**Independent Test**: Follow one recorded visit through closure, reopening and deletion.

**Acceptance Scenarios**:

1. **Given** a completed visit, **When** a deal-team viewer exports activity, **Then** sign-in, consent, page times and downloads match the visitor and group. Visitors cannot see this history.
2. **Given** an open document, **When** the deadline arrives, **Then** further page requests show Room closed. Reopening with a future deadline requires a new sign-in.
3. **Given** a closed room, **When** an admin deletes it, **Then** its invitation no longer works and the original files remain in Files.

### User Story 4 - Manage advisers independently (Priority: P2)

Jana invites an adviser and promotes a colleague to share responsibility.

**Why this priority**: Leads can handle staffing changes without involving the seller.

**Independent Test**: Exercise My team with two groups and a participant limit of three.

**Acceptance Scenarios**:

1. **Given** one lead, **When** she adds two people and promotes one, **Then** the new lead can manage that group, the member cannot, and a fourth invitation is rejected.
2. **Given** another bidder group, **When** a lead manages participants, **Then** only their own group is visible and editable. The room admin sees both groups and each inviter.
3. **Given** a signed-in adviser, **When** a lead removes them, **Then** their next request is denied.

### User Story 5 - Cite documents consistently (Priority: P2)

An editor orders documents so a bidder and counsel can cite the same contract.

**Why this priority**: Shared references reduce ambiguity across different permission sets.

**Independent Test**: Compare both export formats for two groups before and after a reorder.

**Acceptance Scenarios**:

1. **Given** a common contract numbered 4.2.7, **When** either group exports its index, **Then** the contract has that number even where earlier entries are hidden.
2. **Given** an editor moves the contract, **When** users next read or export the index, **Then** the updated path and position agree across formats.

### User Story 6 - Deliver activity to a deal CRM (Priority: P3)

A room admin connects an approved company CRM and verifies delivery.

**Why this priority**: Integration saves reconciliation work while in-room reporting remains usable independently.

**Independent Test**: Compare a sample delivery and recorded visit with the receiving CRM, including a temporary outage.

**Acceptance Scenarios**:

1. **Given** an approved on-premises destination, **When** Sophie sends a test, **Then** she sees its status and safe response text and no real visit is recorded.
2. **Given** a failed delivery, **When** the CRM recovers before the next retry, **Then** the event arrives with its original time and further retries stop.

### Edge Cases

- Reject duplicate and nested rooms even through another shared view of the same folder. Reject moves that would nest rooms.
- A directly granted child of a hidden folder appears as an entry point without disclosing hidden ancestor names. Moving a file outside the room ends room access to it.
- At the participant limit, simultaneous invitations for the last slot admit only one. Reject removal or demotion of the last lead while the group remains populated.
- An expired, replaced or reused code cannot start a session. Resending during a pause cannot shorten it.
- If rendering fails, show an unavailable message. Never substitute an unmarked original for a protected page or PDF.
- If scheduled opening was missed and the deadline has passed, keep the room closed. Closing twice records one closure.

## Requirements *(mandatory)*

### Functional Requirements

#### Administration and lifecycle

- **FR-001**: Data Rooms MUST ship disabled. Instance admins enable it. Instance admins and delegates for Administration → Data rooms MUST be able to set creator groups (initially all accounts), default watermark, participants per group (25), maximum groups per room (50) and code email sender name. Delegation alone confers no room membership.
- **FR-002**: Eligible accounts MUST be able to choose Turn into data room on any folder they can open in Files, including owned, shared and team folders. Use the existing contents in place, respect instance sharing restrictions and enforce one room per folder with no nesting.
- **FR-003**: The creator MUST become owner and first admin. Admins MUST manage the name, NDA text, opening time and bid deadline. Start in Draft, restricted to the deal team. Require an NDA and future deadline before opening, with scheduled opening earlier than closure.
- **FR-004**: Admins MUST be able to open or close manually, schedule opening, and reopen closed rooms. Close automatically at the deadline. Display the deadline with its time zone and show Room closed to visitors after closure.
- **FR-005**: Admins MUST manage internal accounts as admins, editors or viewers and transfer ownership to another admin. Preserve administration across handover and departure of the former owner. Require transfer before removing the owner.
- **FR-006**: All deal-team roles MUST read and download all room documents, export the full index and review and export activity. Only editors and admins may organise documents and reorder the index. Only admins may change settings, lifecycle, team, bidder groups, grants or integrations, preview groups or delete the room.
- **FR-007**: Deletion MUST remove room access, its dedicated link, memberships, invitations, grants, sessions and integration while preserving the source folder, files and unrelated shares.

#### Bidders and access

- **FR-008**: Admins MUST create, rename and remove named bidder groups within the configured maximum. Only the deal team and the group itself may see its name. Visitors MUST learn no other group's identity, population, activity or group count.
- **FR-009**: Admins MUST assign or remove View or Download per group and folder. The closest explicit grant on the folder or an ancestor wins. Without one, hide the folder and its documents. View allows supported viewing only. Download adds permitted file downloads. Visitors cannot modify or upload content.
- **FR-010**: Enforce current room, role, membership, consent and grant requirements before each applicable operation, including direct links, public and embedded views, previews, file access, search, lists, exports and team changes. A room link alone MUST grant no content access. Hidden items MUST contribute no names, paths, results or totals.
- **FR-011**: Preview as bidder group MUST reproduce that group's home, visible documents, index and download options even in Draft, without creating visitor activity.
- **FR-012**: Admins MUST manage participants across groups and see each inviter on Participants. The first invitee becomes lead. Leads may list, invite, promote, demote and remove participants only within their own group through My team. Members have no participant management rights.
- **FR-013**: Count pending and active participants against the configured group limit. Invitations from either source MUST email the room name and Join room action and require the same sign-in.

#### Sign-in and consent

- **FR-014**: In an open room, send a six-digit code only to the invited address. Always acknowledge requests with “Check your inbox”. Apply Nextcloud's brute-force throttling to requests and verification. Codes MUST be single-use, expire after ten minutes and apply only to that invitation.
- **FR-015**: Five wrong codes for an address MUST pause sign-in for that address for 15 minutes. Sessions MUST expire 12 hours after verification. Removal of a participant or group and room closure MUST immediately invalidate affected sessions and outstanding codes.
- **FR-016**: Require acceptance of the current NDA before room content or visitor tools become available. Record address, version and acceptance time in Activity. Preserve earlier acceptances and require renewed consent for every new version.

#### Reading and citation

- **FR-017**: Display PDF, Office and image files as watermarked page images in the room viewer. Disable text selection and browser printing within the viewer. Other formats MUST show a file card with a download action only where allowed.
- **FR-018**: Every viewed page MUST carry a diagonal watermark with visitor email, bidder group and viewing date and time. Admins MUST be able to customise wording using `{email}`, `{group}`, `{datetime}` and optional `{room}`. Reject templates missing required attribution.
- **FR-019**: Visitor downloads of PDF and Office files MUST be PDFs with the recipient's watermark on every page. Other allowed downloads retain the original format and content. Repeat visits and revised files MUST show the correct reader and current content.
- **FR-020**: Number every folder and document by its one-based position at each level, separated by dots. Refresh the index on every change. Keep numbers consistent across audiences and stable while positions remain unchanged.
- **FR-021**: Everyone admitted to a room MUST be able to download the current authorised index from the header as PDF or XLSX, including for View grants. List document number, visible path, size and upload date.

#### Reporting and integrations

- **FR-022**: Record sign-ins, NDA acceptances, document and page views with time spent, downloads and room closure in room history and Nextcloud Activity for the deal team only. Support review by group and visitor and CSV export. Preserve attribution and event time through subsequent reordering and participant removal.
- **FR-023**: Admins MUST be able to configure, replace, test or disable one activity webhook per room. Support HTTP and HTTPS destinations subject to instance policy, including explicitly authorised internal CRM destinations. Apply the same destination restrictions to tests, redirects and retries.
- **FR-024**: Deliver sign-in, NDA acceptance, document view, download and closure events with room, time and applicable group, visitor email and document number. Support an optional shared secret for signed deliveries. Send test event MUST use sample data and display response status and safe response content or a delivery error.
- **FR-025**: Retry failed event delivery three times over 30 minutes unless successful or disabled. Delivery failures MUST leave local reporting and room use available.
- **FR-026**: The administrative audit log MUST identify actor, time and affected room or setting for administration changes, room creation, deletion, opening and closing, group creation and deletion, grant changes, invitations and removals including inviter, and webhook destination changes. Exclude secrets and codes.
- **FR-027**: Support measurement of rooms created, visitors per room, median and 95th percentile time to first page and proportion of rooms using a webhook.

### Key Entities

- **Room** — One source folder, named deal, owner, lifecycle, schedule, NDA versions, watermark and optional CRM destination.
- **Deal-team membership** — An internal account's role in one room.
- **Bidder group and grant** — A private team with a participant limit and folder-specific rights in one room.
- **Participant** — Invited email, group, role, inviter, sign-in status and versioned consents.
- **Index entry** — A folder or document's current numbered position and visible metadata.
- **Activity event** — A time-stamped room action with applicable visitor, group, document, page and duration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In partner trials, at least 9 of 10 eligible creators save a named draft with supplied NDA and deadline in under two minutes from the folder action, without copying files. Include all three folder types.
- **SC-002**: With 40 visitors opening the same 300-page memorandum, the 95th percentile from selecting the document to seeing a readable personalised first page is under two seconds, including the first opening.
- **SC-003**: Across a 50-group trial, every preview, search, tree, document list and export matches the expected permissions, with zero cross-group disclosures or unauthorised downloads.
- **SC-004**: Every inspected viewer page and protected download page identifies the correct visitor. All scripted visits, consents and downloads reconcile with deal-team records and no expired or revoked visit permits further access.
- **SC-005**: At least 9 of 10 first-time leads invite an adviser and promote a colleague without seller assistance and describe the task as easy or very easy.
- **SC-006**: For a trial covering all five event types and a temporary outage resolved before the final retry, the CRM receives every expected event within 30 minutes.

## Assumptions

- **Release scope** — Target the four design partners on 4 February 2027 and general availability in Nextcloud 36. Exclude Q&A, redaction, automated classification or ordering, federated visitor login, visitor uploads and changes to ordinary public links.
- **Open PRD decisions** — Omit page counts to keep index refresh fast. Interpret dates in the owner's time zone at scheduling and preserve the instant on handover. Send no 24-hour reminder. Activity export is CSV only. XLSX remains available for the index.
- **Confidentiality** — “Every document” means every document visible to the recipient. Preserve numbering gaps and omit hidden path segments. The seller must avoid putting competing bidders' names in shared content. Room access cannot override instance prohibitions on external sharing.
- **Membership** — One email belongs to one group per room. New codes replace older ones. Successful verification or completion of a pause resets failures. New defaults apply to newly created rooms or groups. Lowering limits never removes existing participants.
- **Measurement** — Count time while a page is visible in the active viewer, sum it per document and treat it as exposure time, not proof of reading. Use simultaneous opens under normal partner network conditions for the performance trial.
- **Dependencies** — Files and sharing, outgoing email, supported document conversion, Activity and administrative auditing must be available for their respective workflows. Internal CRM access requires instance approval. Retained audit records follow instance retention policy.
