# Feature Specification: Live Collaborative Editing and Offline Sync

**Feature Branch**: `001-live-co-edit`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Real-time collaborative editing and offline sync for Plane pages, including live embeds, version history and restore, PDF export, and mobile catch-up."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

A member with permission to edit a page works alongside other editors and viewers. Editors see each other's changes as they happen, and participants can tell who is present and where they are working. Viewers can follow the changes without altering the page.

**Why this priority**: Concurrent editing and awareness are the central value of Live Co-edit and provide a usable foundation for the other journeys.

**Independent Test**: Open one page in separate sessions as two editors and a viewer. Make overlapping edits and move each editor's cursor; verify all participants see the evolving content and permitted presence, and that the viewer cannot change the page.

**Acceptance Scenarios**:

1. **Given** two members with edit access have the same page open, **When** either member edits text, **Then** the other member sees the change within two seconds and neither member's committed text is lost.
2. **Given** an editor and a viewer are on a page, **When** the editor changes content or moves their cursor, **Then** the viewer sees the updated content and permitted presence but cannot make or submit an edit.
3. **Given** a member without read access requests a page, **When** access is checked, **Then** the member cannot view its content or join its collaboration session.
4. **Given** a participant's page access is removed while they are connected, **When** the access change takes effect, **Then** they can no longer submit edits or receive page updates within 60 seconds.
5. **Given** a guest views a published page, **When** other participants are present, **Then** the guest sees only the presence information allowed for published-page guests and cannot edit the page.

---

### User Story 2 - Continue editing offline (Priority: P1)

An editor loses connectivity while working on a page, continues making changes, and reconnects later. Their work is incorporated alongside changes made by colleagues while they were away.

**Why this priority**: Field teams need reliable work continuity in places with intermittent or no connectivity; offline work is a primary product goal.

**Independent Test**: Disconnect an editor after opening a page, make edits offline, have another editor change the same page, and reconnect. Verify both sets of work are available and the offline editor receives a clear outcome.

**Acceptance Scenarios**:

1. **Given** an editor has opened a page and then loses connectivity, **When** they edit while offline, **Then** their unsent changes remain available on that device after closing and reopening the editing experience.
2. **Given** two editors change a page while one is offline, **When** the offline editor reconnects with current edit access, **Then** both editors' changes are incorporated without silently replacing either person's work.
3. **Given** an offline editor reconnects after an extended period, **When** their queued work is synchronized and they still have edit access, **Then** the work is accepted regardless of its age.
4. **Given** a disconnected editor no longer has page edit access, **When** they reconnect, **Then** their queued work is not submitted to the shared page and remains available locally with an explanation of how to retain or copy it.
5. **Given** connectivity is interrupted during catch-up, **When** the editor reconnects again, **Then** synchronization resumes without duplicating or losing the editor's changes.

---

### User Story 3 - Show current content from another page or issue (Priority: P2)

An editor places a live embed in a page to show content from another page or issue. Readers see the latest permitted content wherever the containing page is displayed or exported.

**Why this priority**: Live embeds let teams reuse source material and keep related documents aligned, while depending on the core page collaboration experience.

**Independent Test**: Add page and issue embeds to a page, update the source content, then view the containing page as users with different access. Verify that permitted sources update and inaccessible sources reveal no protected content.

**Acceptance Scenarios**:

1. **Given** a page contains an embed referencing a readable page or issue, **When** the source content changes, **Then** the embedded view shows the current source content when the containing page is next viewed or rendered.
2. **Given** a reader cannot access an embedded source, **When** they view, export, or download the containing page, **Then** the source's protected content is not disclosed and a safe unavailable indication is shown.
3. **Given** embeds reference other embeds, **When** the content is displayed, **Then** nested content is resolved up to the supported depth and cyclic or over-depth references are shown as safe placeholders.
4. **Given** a referenced page or issue has been removed or cannot be loaded, **When** the containing page is rendered, **Then** the rest of the page remains available and the broken embed is identified without exposing unrelated content.

---

### User Story 4 - Review or restore an earlier version (Priority: P2)

An editor reviews saved versions of a page and restores one when needed. Other people working on the page are informed of the restored content and retain concurrent edits.

**Why this priority**: Version history provides a recovery path for unwanted edits and is important for shared documents, but builds on the collaborative document lifecycle.

**Independent Test**: Make several distinct edits over time, inspect the available versions, and restore an earlier one as an editor. Verify the restored page and the view of another connected editor.

**Acceptance Scenarios**:

1. **Given** a page has been edited, **When** an editor opens its version history, **Then** they can identify prior saved versions by their time and author and inspect their content.
2. **Given** a member has edit access, **When** they restore a prior version, **Then** that content becomes the current page state and connected participants are notified of the change.
3. **Given** edits are made while a restore is in progress, **When** the restored state is applied, **Then** concurrent work is retained or clearly surfaced for resolution rather than silently discarded.
4. **Given** a member has read access only, **When** they view version history, **Then** they cannot restore a version.

---

### User Story 5 - Export or download a page as a PDF (Priority: P2)

A member exports a page to PDF for sharing or archiving. The PDF includes the page's readable content, supported diagrams, images, and permitted live embeds, with the selected organization template when available.

**Why this priority**: High-fidelity documents support customer sharing, compliance workflows, and offline reference, and depend on content and embed behavior being established.

**Independent Test**: Export a page containing common text, images, diagrams, and permitted embeds; compare the PDF with the page and verify that a configured template is applied.

**Acceptance Scenarios**:

1. **Given** a member can read a page, **When** they export it, **Then** the PDF includes the current readable content and supported media in the correct order.
2. **Given** a page contains live embeds, **When** the page is exported, **Then** each embed is represented using current content the requesting member is permitted to read.
3. **Given** an organization has an approved export template, **When** an authorized member exports a page, **Then** the PDF applies its configured cover, header, footer, section styling, and supported page metadata.
4. **Given** a media item or embed cannot be retrieved, **When** export continues, **Then** the PDF preserves the surrounding content and clearly indicates the unavailable item.
5. **Given** a published page is available in the Portal, **When** a guest downloads it, **Then** the resulting PDF contains only content available to that guest.

---

### User Story 6 - Catch up on a mobile connection (Priority: P3)

A mobile editor with an unreliable connection catches up on page changes without keeping a continuous live connection open.

**Why this priority**: A catch-up path improves mobile reliability in constrained networks and complements offline editing, while the main edit experience can be delivered first.

**Independent Test**: Record the last version seen by a mobile session, make subsequent page changes, and request catch-up after reconnecting. Verify that the editor receives all later changes and can continue editing from the current page state.

**Acceptance Scenarios**:

1. **Given** an authorized mobile editor has a known page version, **When** they request catch-up, **Then** they receive the changes made after that version and can bring their page current.
2. **Given** the mobile editor's known version is already current, **When** they request catch-up, **Then** they receive an empty change set and the page remains unchanged.
3. **Given** the requested page is not readable by the mobile editor, **When** they request catch-up, **Then** no page content or changes are disclosed.

### Edge Cases

- Multiple editors make overlapping changes, including edits near the same text or block, while connected or while one editor is offline.
- A viewer attempts to change content, restore a version, or upload offline edits.
- Page access is revoked during an active session or before queued offline edits reconnect.
- A client disconnects during synchronization or requests catch-up from a version no longer available in the change history.
- An embed refers to inaccessible, deleted, cyclic, or excessively nested content.
- A page contains an image or diagram that is unavailable, unsupported, or too large to process for export.
- A restore occurs while other participants are making edits.
- A custom export template contains unsupported fields, malformed layout instructions, or excessive work.
- A published-page guest joins or leaves while workspace members are editing.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST allow multiple members with page edit access to edit the same page at the same time.
- **FR-002**: The service MUST make connected participants' page changes visible to one another within two seconds for at least 95% of changes under normal operating conditions.
- **FR-003**: The service MUST show participants' cursor or selection and presence information to other authorized participants on the same page.
- **FR-004**: Presence MUST identify active participants with their display name, avatar when available, and current page section; it MUST NOT expose email addresses to published-page guests.
- **FR-005**: The service MUST allow members with read access to see live page updates while preventing them from editing, restoring, or submitting changes.
- **FR-006**: The service MUST check page read or edit access when a participant joins and MUST stop an active participant from sending or receiving page content within 60 seconds after their access is revoked.
- **FR-007**: The service MUST retain a short, rolling awareness history of up to five minutes for late joiners to understand recent participant activity; expired presence details MUST no longer be available.
- **FR-008**: The editing experience MUST retain unsent page changes on the user's device while disconnected, including across application restarts.
- **FR-009**: After reconnection, the service MUST merge queued offline changes with the current page so that independent or overlapping work is not silently lost or duplicated.
- **FR-010**: The service MUST accept queued offline edits of any age when the submitting user still has page edit access.
- **FR-011**: When the submitting user lacks current edit access, the service MUST reject the queued changes for the shared page and preserve the local copy with a clear explanation.
- **FR-012**: Synchronization MUST tolerate further interruptions and allow the user to retry without losing or duplicating already submitted changes.
- **FR-013**: Editors MUST be able to add an embed that references a page or issue and see its latest available content when the containing page is viewed or rendered.
- **FR-014**: Embed content MUST respect the requesting participant's access to the referenced page or issue, including in live views, version views, exports, and downloads.
- **FR-015**: The service MUST limit embed nesting to five levels and MUST safely indicate cyclic, unavailable, or over-depth embeds without exposing protected source content.
- **FR-016**: The service MUST save page versions periodically and after a period of inactivity, and MUST make available versions identifiable by time and author.
- **FR-017**: Members with page edit access MUST be able to inspect and restore an available prior version; members with read-only access MUST NOT be able to restore.
- **FR-018**: A restore MUST update the page for connected participants and MUST preserve or clearly surface edits made concurrently with the restore.
- **FR-019**: Members with page read access MUST be able to request a PDF export containing current readable page content and supported media.
- **FR-020**: PDF export MUST include permitted live embed content and MUST not include content the requesting member cannot access.
- **FR-021**: Authorized enterprise administrators MUST be able to configure an export template for cover pages, headers, footers, section styling, and supported metadata fields such as page title, date, and author.
- **FR-022**: Export templates MUST be limited to supported layout and metadata fields and MUST NOT execute arbitrary code.
- **FR-023**: Portal downloads and Vault page archives MUST apply the same access rules and supported content handling as page exports.
- **FR-024**: An authorized mobile user MUST be able to request page changes since a known server version and receive all available later changes or a clear response that a full refresh is required.
- **FR-025**: Presence, embed resolution, version history, restore, export, downloads, and mobile catch-up MUST enforce the same page access rules as the corresponding page view or edit action.

### Key Entities *(include if feature involves data)*

- **Page collaboration session**: A participant's active access to a page, including their permission level and live viewing state.
- **Page change**: A committed edit to page content, including changes made while disconnected and submitted later.
- **Presence state**: Short-lived information showing active participants, their cursors or selections, and current section.
- **Embed reference**: A link from a page block to a page or issue whose current readable content can be displayed in context.
- **Page version**: A saved view of page content with a creation time and author, available for inspection or restoration.
- **Export template**: An administrator-approved set of layout choices and supported page metadata used to produce PDFs.
- **Catch-up position**: The last page version known to a mobile user, used to determine which subsequent changes they need.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 95% of connected page changes are visible to other participants within two seconds during normal operation.
- **SC-002**: Fewer than 0.1% of collaboration sessions require manual recovery because concurrent edits were lost, duplicated, or merged incorrectly.
- **SC-003**: At least 99.5% of offline reconnect attempts with valid page access complete successfully without user-visible loss of queued edits.
- **SC-004**: In export review, at least 95% of supported page elements match the source page's content and ordering, with all available text and images represented.
- **SC-005**: At least 90% of test participants can identify who is currently editing, make a change alongside another editor, and verify the change without assistance.
- **SC-006**: No unauthorized page content is disclosed through presence, embeds, version history, exports, downloads, or mobile catch-up in access-control validation scenarios.

## Assumptions

- The feature applies to Plane pages; issue structured fields remain outside its collaborative editing scope.
- Existing page read and write permissions determine who can view and edit, and published Portal pages remain read-only for guests.
- A user must still have edit access when queued offline work is submitted; access loss does not erase the local queued copy.
- Offline edits have no age-based expiry when the editor remains authorized.
- Presence history is retained for at most five minutes. Guest-facing presence omits email addresses and other contact details not intended for public display.
- Embedded content is visible only when the requesting user can also read its source. This preserves source permissions when page content is reused.
- Embed resolution is limited to five nested levels; cycles and deeper references are represented by safe placeholders.
- Export templates support only predefined layout and metadata options. They do not run user-provided executable logic.
- Existing export, Portal download, and Vault archive use cases must observe the access rights of the user or process requesting the rendered content.
- The target rollout dates in the PRD are planning context and do not define acceptance criteria for this specification.
