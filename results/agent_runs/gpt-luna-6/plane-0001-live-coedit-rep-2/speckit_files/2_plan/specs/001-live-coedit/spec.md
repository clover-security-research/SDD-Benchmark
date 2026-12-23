# Feature Specification: Live Co-edit

**Feature Branch**: `not assigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD “Real-time Collaborative Editing & Offline Sync (Live Co-edit)” (revision 8, 2026-03-05).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

A page editor works alongside other authorized editors on the same page. Their changes appear to one another as they work, without one person's edits replacing another's. A viewer can follow the live page without changing it.

**Why this priority**: Reliable multiplayer editing is the core value and the foundation for the later collaboration capabilities.

**Independent Test**: Have two editors make overlapping changes to one page and confirm both sets of changes remain visible to both editors; confirm a viewer sees updates but cannot make changes.

**Acceptance Scenarios**:

1. **Given** two people with edit access have the same page open, **When** either person changes its content, **Then** the other sees the change promptly and both people retain their own concurrent changes.
2. **Given** a person has view access only, **When** another editor changes the page, **Then** the viewer sees the updated content and cannot alter it.
3. **Given** a person has no access to a page, **When** they try to open it for live collaboration, **Then** they receive no page content or collaboration data.

---

### User Story 2 - See who is present (Priority: P1)

An editor or viewer can see who else is currently viewing a page, where collaborators are working, and their cursors or selections. A guest viewing a published page can see the presence information intended for published-page visitors.

**Why this priority**: Presence helps collaborators coordinate and makes live editing understandable as changes arrive.

**Independent Test**: Join a page as an editor and viewer, move a cursor and change sections, and confirm the eligible participants see current presence while unauthorized people do not.

**Acceptance Scenarios**:

1. **Given** multiple eligible participants are on a page, **When** a participant moves their cursor or changes sections, **Then** the other participants see the participant's name, avatar, cursor or selection, and current section.
2. **Given** a guest can view a published page, **When** they join it, **Then** they see the presence information permitted for guests and do not receive private account details.
3. **Given** a participant leaves the page, **When** their presence expires, **Then** they are no longer shown as currently present.

---

### User Story 3 - Edit while offline and resync (Priority: P1)

A mobile or web editor can continue editing a page while disconnected. When connectivity returns, their saved changes merge with the latest page and with other collaborators' work.

**Why this priority**: Field teams need to preserve work during long periods without connectivity, including when other people continue editing.

**Independent Test**: Disconnect an editor, make changes on that device while another editor changes the same page, reconnect, and confirm both authorized sets of changes are present.

**Acceptance Scenarios**:

1. **Given** an editor loses connectivity while editing, **When** they continue making changes, **Then** their changes remain saved on that device and are identified as not yet synced.
2. **Given** an editor has unsynced changes and reconnects while the page has changed elsewhere, **When** synchronization completes, **Then** both sets of changes are retained without requiring the editor to overwrite the other person's work.
3. **Given** an offline editor's write access has been removed before reconnection, **When** their queued changes are submitted, **Then** the changes are not published to the page and remain available on the device with a clear unsynced status.

---

### User Story 4 - Embed live content (Priority: P2)

An editor adds a block to a page that displays current content from another page or an issue. Readers of the containing page see current embedded content when viewing or exporting it, subject to their access rights.

**Why this priority**: Live embeds make related information available in context and are a core part of the document experience after multiplayer editing is established.

**Independent Test**: Embed a page and an issue in a test page, change the source content, and confirm the rendered containing page reflects current authorized source content.

**Acceptance Scenarios**:

1. **Given** an editor embeds a page or issue they may view, **When** the source changes, **Then** a subsequent view of the containing page shows the current source content.
2. **Given** an embedded source is unavailable, inaccessible to the reader, or part of a reference cycle, **When** the containing page is rendered, **Then** the reader sees a safe unavailable indicator and no protected source content.
3. **Given** embedded content contains further embeds beyond the supported nesting depth, **When** the containing page is rendered, **Then** resolution stops at the configured depth and presents a safe indicator rather than looping indefinitely.

---

### User Story 5 - Review and restore a prior version (Priority: P2)

An editor reviews prior saved versions of a page and restores one when needed. The restore becomes a new change in the page history and collaborators receive the resulting page content.

**Why this priority**: Version history provides recovery from unwanted edits and supports trusted collaboration.

**Independent Test**: Make several changes, select an earlier saved version, restore it, and confirm the current page reflects the selected content and the restore is recorded in history.

**Acceptance Scenarios**:

1. **Given** a page has saved versions, **When** an editor opens version history, **Then** they can identify and review available versions.
2. **Given** an editor chooses a prior version to restore, **When** the restore completes, **Then** the page reflects that version's content, the restore is recorded as a new version, and connected collaborators see the resulting content.
3. **Given** a viewer without edit access opens version history, **When** they attempt to restore a version, **Then** the restore is unavailable to them.

---

### User Story 6 - Export a page as PDF (Priority: P2)

An editor or permitted page reader creates a PDF containing the page's content, embedded content, and media. Enterprise customers can apply an approved layout template. Published-page readers can download the page, and the archive can use the same rendered page content.

**Why this priority**: Complete exports support customer workflows, sharing, and archival after core editing and recovery are available.

**Independent Test**: Export a page containing text, images, and embeds, then confirm the PDF is readable and includes content the requesting person is allowed to see.

**Acceptance Scenarios**:

1. **Given** a person may view a page, **When** they request a PDF, **Then** the PDF includes the page content and available media and embeds they may access.
2. **Given** an enterprise export template is selected, **When** the page is exported, **Then** the PDF applies the configured cover, header, footer, and section styling and uses supported page metadata.
3. **Given** a referenced image or embedded entity is missing or inaccessible, **When** export runs, **Then** the PDF completes with a clear placeholder and does not expose protected content.
4. **Given** a page is published or included in an archive, **When** a permitted person downloads or renders it, **Then** its content follows the same access and embed rules as a regular export.

---

### User Story 7 - Catch up over intermittent connectivity (Priority: P3)

A mobile user with an unreliable connection can request page changes made since their last known server version, then continue editing or reading with an up-to-date page.

**Why this priority**: This provides a reliable catch-up path for constrained mobile connections after the main offline workflow is in place.

**Independent Test**: Disconnect a mobile client, make several server-side changes, and confirm the client can request and apply the missing changes after reconnecting.

**Acceptance Scenarios**:

1. **Given** a mobile client has a known page version and cannot maintain a live connection, **When** it requests changes since that version, **Then** it receives all authorized changes needed to catch up.
2. **Given** the client's version is no longer available for incremental catch-up, **When** it requests changes, **Then** it receives a clear recovery path to obtain the current page without losing its locally saved edits.

### Edge Cases

- Two or more editors change the same passage while disconnected or at the same time; all authorized changes must be retained or surfaced for an explicit resolution, never silently discarded.
- An offline editor reconnects after an extended period; age alone does not discard queued changes, but current access rights still apply.
- A user's page access changes during an active session; future content delivery and edits must stop within the access-revocation window defined in Assumptions.
- An embed points to a deleted, unavailable, inaccessible, or cyclic source; rendering and export show a safe placeholder.
- A page contains nested embeds deeper than the supported maximum; processing terminates safely.
- A media URL cannot be fetched, is unsupported, or exceeds export limits; export identifies the unavailable media and continues where possible.
- A restore occurs while other editors are making changes; the restored content and concurrent authorized edits remain represented in the resulting page.
- A client disconnects during synchronization; locally queued changes remain available for a later retry and duplicate delivery does not create duplicate visible content.
- A PDF request is too large or encounters an unsupported element; the user receives a useful failure or partial-export indication without losing page content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow multiple people with page edit access to edit the same page at the same time and see one another's changes as they work.
- **FR-002**: The system MUST preserve concurrent edits and MUST NOT silently replace one collaborator's changes with another's.
- **FR-003**: The system MUST allow people with page view access to see current page content and live changes without granting them edit capability.
- **FR-004**: The system MUST check a person's page access before providing page content or collaboration data, and MUST prevent people without the required access from reading or changing the page.
- **FR-005**: The system MUST show eligible participants current collaborator presence, including display name, avatar, cursor or selection, and current section; private account details MUST NOT be exposed to guests.
- **FR-006**: The system MUST save offline edits on the user's device and synchronize them after reconnection, retaining changes made by other authorized editors in the meantime.
- **FR-007**: The system MUST accept queued changes regardless of their age when the author still has edit access, and MUST reject publication of queued changes when that access has been removed.
- **FR-008**: The system MUST support page and issue embeds and MUST display current source content to readers authorized to view that source.
- **FR-009**: The system MUST avoid disclosing embedded source content to readers who cannot access it and MUST handle missing sources, cycles, and nesting beyond the supported depth with a safe indicator.
- **FR-010**: The system MUST save periodic page versions and allow people with edit access to review and restore an available version.
- **FR-011**: The system MUST record each restore as a new version and make the resulting content available to connected collaborators while preserving concurrent edits.
- **FR-012**: The system MUST let authorized readers export a page to PDF with its readable text, supported layout, available media, and accessible embedded content.
- **FR-013**: The system MUST allow enterprise customers to apply approved export layouts for cover pages, headers, footers, section styling, and supported page metadata.
- **FR-014**: The system MUST support published-page downloads and archived page rendering with the same content-access and embed rules as a regular export.
- **FR-015**: The system MUST provide a mobile catch-up flow that returns all page changes after a client's last known version or guides the client to a full refresh when incremental changes are unavailable.
- **FR-016**: The system MUST retain locally saved offline edits and communicate their sync status when a connection is interrupted or synchronization cannot complete.
- **FR-017**: The system MUST remove a participant's access to future page content and editing within five minutes after their page access is revoked.

### Key Entities *(include if feature involves data)*

- **Page collaboration session**: A person's active participation on a page, including their access level, editing activity, and presence state.
- **Page change**: An authored change to page content that can be synchronized, merged with other changes, and represented in version history.
- **Offline change queue**: Locally saved page changes awaiting synchronization, associated with the author and their last known page version.
- **Presence state**: Short-lived information that describes an eligible participant's identity as shown to others and their current cursor, selection, or section.
- **Embed reference**: A page or issue reference whose current content may be shown within a containing page when the reader is authorized.
- **Page version**: A saved representation of page content that an editor can review and restore.
- **Export layout**: An approved set of presentation choices applied to an exported page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a stable internet connection, at least 95% of collaborators see another editor's change within one second.
- **SC-002**: At least 99.5% of offline synchronization attempts complete with all authorized queued changes retained and no other editor's changes lost.
- **SC-003**: Fewer than 0.1% of collaboration sessions result in a user-reported unresolved conflict or lost change.
- **SC-004**: At least 95% of evaluated PDFs preserve all readable text and layout hierarchy and include supported images and authorized embeds; inaccessible content is clearly marked and unauthorized content is never included.
- **SC-005**: At least 90% of users in usability evaluation can identify who is present and where collaborators are working without assistance.
- **SC-006**: At least 90% of editors in usability evaluation can find and restore a prior page version within two minutes.
- **SC-007**: All users whose page access is revoked stop receiving page content and sending accepted edits within five minutes.

## Assumptions

- Page editing and viewing permissions are determined by the product's existing page access model; only edit-authorized people can change a page.
- The first release covers collaborative editing of pages only. It does not provide real-time editing of structured issue fields or collaborative editing of public portal pages.
- Guests may view eligible published pages and presence, but presence shown to guests includes display name and avatar only, not email or other private account details.
- A user must have access to an embedded page or issue to see its content. An unavailable or unauthorized embed is shown as a placeholder, even when the containing page is readable.
- Embed resolution is limited to five nested levels; cycles and deeper references stop with a safe placeholder.
- Presence history is retained only briefly, for up to five minutes, and is available only to people who can currently view the page. Current presence is shown while participants remain active.
- Page versions are retained for 90 days by default. A restore creates a new current version and does not erase the intervening history.
- Export templates are declarative layouts with a restricted set of supported page fields; they cannot execute arbitrary code or access information beyond the exporter's page permissions.
- Offline edits of any age can be synchronized while the author still has edit access. If access is revoked, queued work remains on the device for the user to copy or recover, but is not published.
- Access revocation takes effect for active collaboration within five minutes; reconnection or permission re-evaluation may end access sooner.
- Exported PDFs and mobile catch-up are available only for page content the requesting person is authorized to access.
- Rollout proceeds in the PRD's stated order: multiplayer editing and presence, offline sync, embeds, version history, export, and mobile catch-up.
