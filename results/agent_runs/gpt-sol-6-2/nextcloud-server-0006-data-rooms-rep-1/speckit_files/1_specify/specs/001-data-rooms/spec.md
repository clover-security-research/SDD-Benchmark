<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Feature Specification: Data Rooms

**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Data Rooms PRD v0.7 for Nextcloud 36

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from Files (Priority: P1)

As a deal coordinator, I create a room from the folder where the team already works and define when bidders can enter.

**Why this priority**: Deal teams need to use their existing documents and shared working folders.

**Independent Test**: Create rooms from owned, shared and team folders and exercise their lifecycle with a test visitor.

**Acceptance Scenarios**:

1. **Given** an eligible creator with sharing authority over a shared folder, **when** they select **Turn into data room**, name the room, set a deadline and supply an NDA, **then** the room is a draft backed by the existing files.
2. **Given** a draft with an NDA and a scheduled opening, **when** the opening time arrives, **then** invited visitors can sign in. At the bid deadline, active visitors lose access and see **Room closed**.
3. **Given** a room with two admins, **when** ownership is transferred and the original owner leaves the deal team, **then** the new owner can manage the room. Deleting it removes room access and preserves the source folder and files.

### User Story 2 - Give each bidder access to the right documents (Priority: P1)

As a room admin, I set access by bidder group and verify what each group can see before opening the room.

**Why this priority**: Competing bidders must see only the material intended for them.

**Independent Test**: Set up two groups with different grants, a child override and an individually granted nested folder. Compare the admin preview and each group's visitor experience.

**Acceptance Scenarios**:

1. **Given** a Download grant on a parent and a View grant on its child, **when** a visitor opens the child, **then** they can view supported documents there and download remains unavailable.
2. **Given** different grants for two groups, **when** an admin previews either group, **then** the room home matches that group's document visibility. The visitor's tree, search, index and direct document access are limited by the same grants.
3. **Given** an invitation, **when** the visitor verifies their email and accepts the current NDA, **then** they see their group's room home and the deadline. An unknown address receives the same on-screen acknowledgment with no email sent.

### User Story 3 - Read, download and cite documents (Priority: P1)

As a visitor, I need a fast viewer, permitted downloads and document numbers I can cite to my advisers.

**Why this priority**: Bidders need to review large documents while the deal team can attribute copies to individuals.

**Independent Test**: Open the same PDF as two visitors, download a granted Office document and export the visible index before and after reordering.

**Acceptance Scenarios**:

1. **Given** two visitors with access to a document, **when** each opens the same page, **then** each sees a diagonal watermark with their own identity, group and view time.
2. **Given** a Download grant, **when** a visitor downloads a PDF or Office document, **then** they receive a PDF with their watermark on every page. Unsupported preview types display a file card and are downloadable in their original format only with Download access.
3. **Given** an editor reorders documents, **when** visitors reload the index or export it, **then** they see the updated numbers with gaps where entries are outside their grants.

### User Story 4 - Manage a bidder team (Priority: P2)

As a bidder lead, I invite advisers and manage roles in my own group.

**Why this priority**: Bidders can onboard advisers during a deal without waiting for a room admin.

**Independent Test**: Invite, promote, demote and remove participants in a seeded group, then verify access and inviter attribution.

**Acceptance Scenarios**:

1. **Given** a group below the participant limit, **when** a lead invites an adviser and promotes them, **then** the adviser receives the standard invitation and can manage the same group after signing in and accepting the NDA.
2. **Given** a lead removes an active member, **when** that member next requests room content, **then** access is denied and the room admin can identify the inviter in the room records.
3. **Given** a bidder lead, **when** they attempt to manage a participant outside their group, **then** the request is denied without disclosing that participant or group.

### User Story 5 - Follow activity in Nextcloud and the deal CRM (Priority: P2)

As a deal-team member, I review who accessed each document. As a room admin, I route room events to the deal CRM.

**Why this priority**: The deal team needs a record of due diligence and can keep using its existing CRM.

**Independent Test**: Generate visitor events and a closure, inspect Activity and its CSV, and inspect deliveries and retries at an approved test destination.

**Acceptance Scenarios**:

1. **Given** a visitor signs in, accepts the NDA, views pages and downloads a document, **when** an internal viewer opens Activity or exports CSV, **then** the actions are attributable to the visitor and group, with page and time-spent information for views. Visitors cannot access Activity.
2. **Given** a room admin selects an approved CRM destination and sets a secret, **when** they send a test event, **then** the UI shows delivery status and an approved response excerpt. Subsequent room events carry a signature, and failed deliveries are retried.

### Edge Cases

- Creating a room on an existing room root, above it or below it fails, including when the same folder appears under a different mount or path.
- Removing source sharing authority suspends visitor access until the room has a valid authorization basis. Moving content outside the room removes it from visitor access and the index.
- A code expires after 10 minutes, is consumed after successful use and cannot be reused. Five incorrect submissions for an address pause sign-in for that address for 15 minutes.
- Expired sessions, revoked grants, removal, closure and NDA changes take effect on the next protected request, including requests for previously opened pages and downloads. Reopening requires a fresh sign-in.
- Concurrent invitations cannot exceed the participant limit. Lead changes cannot leave an occupied group without a lead.
- If preview conversion is unavailable or fails, the visitor sees a file card and an explanation. A PDF or Office conversion failure never returns the original as a substitute.
- Webhook failures do not prevent the room event from appearing in Activity. An unapproved destination receives neither test nor live events.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001.** The app ships disabled. Instance admins can enable it and delegate its administration section. Settings include eligible creator groups (all accounts by default), default watermark, default participants per group (25), maximum groups per room (50 by default) and sender display name for code emails.
- **FR-002.** Eligible accounts can turn owned, shared or team folders into rooms from Files when authorized to share the source content with external visitors. Rooms reference existing documents. Each folder can be the root of at most one room, and room hierarchies cannot overlap.
- **FR-003.** A room has a name, NDA, deadline, optional opening time and Draft, Open or Closed state. Drafts are limited to the deal team. Admins can open, close and reopen rooms manually or schedule opening and deadline closure. An NDA is required before opening. Reopening after the deadline requires a new future deadline.
- **FR-004.** The creator is the initial room owner and admin. Room admins manage internal roles and can transfer ownership to another room admin. Editors organize documents and reorder the index subject to existing file permissions. All internal roles can review Activity and export the full room index. Room roles do not extend internal file permissions.
- **FR-005.** Room admins can delete a room. Deletion removes its access entry point, configuration, groups, grants, participant records and visitor sessions while preserving the source folder and files. Ordinary public links keep their existing behavior.
- **FR-006.** Room admins create named bidder groups within the configured limit. The first invited participant is a lead. Group names, participants and counts are visible only to the deal team or, for a group's own details, that group.
- **FR-007.** Room admins assign View or Download grants per group and folder. View permits the room viewer, Download also permits download, and the nearest explicit grant applies down the folder hierarchy. With no effective grant, content is hidden. An ancestor needed to navigate to a granted descendant may appear as a navigation path with no access to its other contents.
- **FR-008.** A visitor's current room state, identity, group, NDA acceptance and effective grants govern all protected requests before content or metadata is returned. The same scope applies to navigation, search, index exports, previews, viewer pages, downloads and any reused public file access. Visitor access is read-only.
- **FR-009.** Room admins can preview a selected group's room home to verify visibility without acting as a visitor or recording visitor events.
- **FR-010.** Invitations disclose the room name and provide a **Join room** link. The email-code sign-in sends a six-digit, single-use code only to an invited address. It uses instance brute-force protections, enforces the expiry and pause rules, and gives the same **Check your inbox** acknowledgment for invited and uninvited addresses.
- **FR-011.** Verified visitors must accept the current NDA before entering the room home or accessing content. Activity records the email, timestamp and version. A new published version requires fresh acceptance, including for already signed-in visitors.
- **FR-012.** Visitor sessions expire 12 hours after sign-in. Participant removal, group removal and room closure revoke affected sessions. Access ends at the deadline even if background closure bookkeeping takes up to five minutes.
- **FR-013.** Bidder leads can list, invite, promote, demote and remove participants from **My team** within their own group. Room admins can perform these actions across the room and see who invited each participant. Invitations from both roles have the same presentation. The group limit includes pending invitations, leads and members.
- **FR-014.** The viewer displays server-rendered page images for PDFs, supported Office documents and images. Other types show a file card with a download action where permitted. The room viewer disables text selection and its browser print interaction.
- **FR-015.** Every displayed page has a diagonal watermark. The default contains the visitor's email, group and view timestamp. Room admins can personalize the template with email, group, date and time, and room name while preserving those attribution fields. A visitor must never receive a page bearing another visitor's attribution.
- **FR-016.** Download grants yield personalized PDFs for PDF and Office files, with a watermark on every page. Other types download as originals with a Download grant. View grants do not expose originals or download copies.
- **FR-017.** Each folder and document gets a hierarchical position number. Editors and admins can reorder entries, and numbers update when positions change. Entries keep their numbers across audiences and across exports until the order or hierarchy changes.
- **FR-018.** The index updates on source or ordering changes and is available from the room header in PDF and XLSX. Entries include number, path, size and upload date. The visitor index contains only documents their group can access and the paths needed to locate them.
- **FR-019.** Deal-team Activity and CSV cover sign-ins, NDA acceptances, documents and pages viewed, time spent and downloads, attributable by visitor and bidder group. Room closures are also recorded. Activity is available to the deal team only, including in Nextcloud Activity.
- **FR-020.** A room admin can configure one JSON activity webhook for an instance-admin-approved HTTP or HTTPS destination, including an approved on-premises CRM gateway. Test and live delivery honor that destination approval and the instance's outbound policy. Test delivery shows HTTP status and a bounded plain-text response excerpt for approved destinations.
- **FR-021.** The webhook delivers sign-in, NDA acceptance, document view, document download and room closure events with event time, room and applicable group, visitor email and document index number. An optional shared secret signs the payload using HMAC-SHA256. Failed deliveries receive up to three retries within 30 minutes.
- **FR-022.** The admin audit log records settings changes, room creation/deletion/opening/closure, bidder group creation/deletion, grant changes, participant invitations/removals with actor attribution and webhook destination changes. Product metrics cover rooms created, visitors per room, median and p95 time to first page, and share of rooms using webhooks.
- **FR-023.** Nextcloud 36 scope excludes Q&A, redaction, AI classification, automatic index ordering, federated sign-in and visitor uploads. The design-partner beta targets 4 February 2027 and feature freeze targets 18 February 2027.

### Key Entities

- **Room** — Source folder, owner, name, lifecycle, schedule, NDA, watermark and integration settings.
- **Deal-team membership** — Internal account and room role.
- **Bidder group and grant** — Named visitor group, participant capacity and folder-level access.
- **Participant, code and session** — Visitor email, group, role, inviter, verification limits and expiring access.
- **NDA version and acceptance** — Published terms and the visitor's timestamped acceptance.
- **Index entry** — Folder or document position and descriptive file metadata.
- **Activity event and webhook delivery** — Auditable action and its delivery outcome for the configured destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001.** At least 90% of representative deal coordinators create a draft from an existing folder in under two minutes with the name, deadline and NDA ready.
- **SC-002.** Across two or more bidder groups with overlapping and exclusive grants, 100% of checked content and metadata surfaces show only the expected scope. Verify the same outcome after grant removal, NDA revision and closure.
- **SC-003.** First watermarked page appears in under two seconds at p95 from opening a 300-page PDF on a representative beta instance. Measure first opens and repeat opens separately, with 40 visitor opens in the repeat-open workload.
- **SC-004.** Every sampled viewer page and every page of sampled PDF and Office downloads has the requesting visitor's attribution. Test with at least two visitors opening the same file.
- **SC-005.** At least 90% of representative bidder leads complete invite, promote and remove tasks on their first attempt without deal-team assistance.
- **SC-006.** All supported event types appear in a healthy test CRM delivery run, and all sampled visitor actions reconcile with the deal team's Activity and CSV. Test delivery also works against an approved on-premises destination.
- **SC-007.** A room supports 50 groups with up to 25 participants each at default settings and rejects additions beyond the applicable limits without losing existing memberships.

## Assumptions

- Page counts, 24-hour close reminders and XLSX activity exports are deferred. CSV is the activity export format.
- Scheduling defaults to the room owner's time zone at setup. The saved opening and deadline represent fixed instants and the room displays the time zone alongside the deadline.
- External sharing authority is required even when the creator can already open the folder. Shared and team folders remain eligible where that authority exists. Room ownership and source-folder authorization are distinct.
- Missing child grants inherit. The initial release has no explicit deny level. Folder numbering is canonical across groups, and numbering gaps are acceptable without disclosing hidden entries or their metadata.
- Each email has one membership per room. Pending invitations count toward capacity. Admins may remove an entire group, but an occupied group needs at least one lead.
- View duration measures active viewer time and is an estimate. Document events retain the index number at the time of the event. Room deletion removes room-scoped history from the room, while instance audit records follow existing retention policy.
- Private CRM destinations require instance-level approval. Webhook response excerpts are bounded and displayed as plain text. Personalized output is scoped to its recipient even when rendering work can be reused.
- The feature depends on outbound email, source-folder availability, enabled preview support for the listed document types, and connectivity to approved CRM destinations.
