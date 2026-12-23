# Feature Specification: Live Collaborative Editing & Offline Sync

**Feature Branch**: `[001-live-coedit]`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD “Real-time Collaborative Editing & Offline Sync (Live Co-edit)”

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

A page editor and other authorized collaborators can work in the same page at the same time. Each sees changes as they happen, can tell who else is present, and can see collaborators’ cursors and selections. A viewer can follow updates without changing the page.

**Why this priority**: Reliable multi-person editing is the central value of Live Co-edit and provides the foundation for the remaining journeys.

**Independent Test**: Open one page as two editors and a viewer. Make overlapping edits and verify that each participant sees the shared result and the viewer cannot change it.

**Acceptance Scenarios**:

1. **Given** two members with edit access have the same page open, **When** either member types or changes content, **Then** the other member sees the change promptly without refreshing and neither member’s content is lost.
2. **Given** an authorized viewer has the page open with an editor, **When** the editor changes the page, **Then** the viewer sees the update and cannot alter the content.
3. **Given** multiple authorized participants are on the page, **When** a participant moves their cursor or changes their selection, **Then** other participants can identify that participant and see their current cursor or selection.
4. **Given** a member does not have permission to read or edit the page, **When** they try to open a collaborative session, **Then** the page content and participant information are not shown to them.

---

### User Story 2 - Continue editing offline (Priority: P1)

A member can keep working on a page while disconnected. Their unsynced work is saved on their device and reconciled with other edits when connectivity returns, including after an extended time offline.

**Why this priority**: Field teams need to trust that work done without a connection will survive and combine with teammates’ work.

**Independent Test**: Disconnect one editor, have them make changes, edit the same page from another connected session, and reconnect the offline editor. Verify that both contributions remain and the page reaches a consistent state.

**Acceptance Scenarios**:

1. **Given** a member has opened a page with edit access and then loses connectivity, **When** they continue editing, **Then** their changes are saved locally and clearly identified as not yet synchronized.
2. **Given** offline and online members edit the same page, **When** the offline member reconnects, **Then** their changes and the online member’s changes are reconciled without silently discarding either contribution.
3. **Given** a member reconnects after an extended offline period, **When** their queued changes are synchronized, **Then** the system attempts to reconcile them regardless of their age, provided the member still has edit access.
4. **Given** a member’s edit access was removed while they were offline, **When** they reconnect, **Then** their queued changes are not applied to the shared page and remain available to that member for recovery or copying.
5. **Given** a member has intermittent connectivity that cannot sustain a live session, **When** they request synchronization, **Then** they can retrieve changes since their last successful synchronization and resume from the current page state.

---

### User Story 3 - Reuse live content in a page (Priority: P2)

An editor can add a live embed of another page or an issue to a page. Readers see the referenced content as it currently exists without maintaining a duplicate copy by hand.

**Why this priority**: Live embeds keep related documentation useful as source content changes, especially for teams with heavy cross-page references.

**Independent Test**: Embed a readable page and issue in another page, change the source content, and verify that readers see the current source content in the rendered page. Repeat with a source the reader cannot access.

**Acceptance Scenarios**:

1. **Given** an editor has access to a containing page and a referenced page or issue, **When** they add a live embed, **Then** readers with access to the referenced item see its current content in the containing page.
2. **Given** a referenced page or issue changes, **When** the containing page is next displayed or exported, **Then** its embed reflects the current source content.
3. **Given** a reader can access the containing page but cannot access an embedded item, **When** they view or export the containing page, **Then** the restricted item’s content is not disclosed and a clear unavailable-content indication is shown.
4. **Given** embeds contain further embeds or form a reference loop, **When** the containing page is displayed or exported, **Then** nested content is resolved up to the supported depth and a loop or over-depth reference is shown as unavailable without preventing the rest of the page from rendering.

---

### User Story 4 - Review and restore an earlier version (Priority: P2)

An editor can review saved versions of a page and restore an earlier version after an unwanted change. Connected collaborators see the restored content, while edits made concurrently with the restore are reconciled rather than silently erased.

**Why this priority**: Version history gives teams a practical recovery path for important shared documents.

**Independent Test**: Make and save multiple changes, select an earlier version, restore it, and verify that the restoration is visible to collaborators and recorded as a new version.

**Acceptance Scenarios**:

1. **Given** a page has been edited over time, **When** an editor opens its version history, **Then** they can identify and preview available earlier versions with their dates and authors.
2. **Given** an editor with edit access selects an earlier version, **When** they restore it, **Then** the page returns to that version’s content and the restoration is recorded as a new version.
3. **Given** collaborators are editing while a restore occurs, **When** the restore is applied, **Then** all participants receive the restored state and concurrent edits are reconciled without silently disappearing.
4. **Given** a viewer or a member without edit access attempts to restore a version, **When** the action is requested, **Then** the page is unchanged and the user is informed that they cannot restore it.

---

### User Story 5 - Export a page as a polished PDF (Priority: P2)

An authorized user can download a page as a PDF that preserves its structure, images, diagrams, and accessible embedded content. An organization can apply a reusable export layout to match its document standards.

**Why this priority**: Teams need a dependable, shareable record of collaborative pages, including for published pages and archives.

**Independent Test**: Export a page containing formatted text, images, diagrams, and permitted embeds; compare the PDF with the page and verify the content and selected layout are present.

**Acceptance Scenarios**:

1. **Given** a user can read a page, **When** they request its PDF, **Then** the downloaded document includes the page’s text, formatting, images, diagrams, and readable embeds.
2. **Given** an export includes media that cannot be retrieved or an embed the requester cannot access, **When** the PDF is produced, **Then** the rest of the document remains usable and the unavailable content is clearly indicated without exposing restricted content.
3. **Given** an organization has selected an export template, **When** an authorized user exports a page, **Then** the PDF applies the template’s cover, header, footer, section styling, and supported page details.
4. **Given** a published page is available for download, **When** an authorized guest downloads it, **Then** the PDF includes only content that guest is allowed to view.

---

### User Story 6 - Join and understand who is present (Priority: P3)

A late-arriving participant can see who is currently working on a page and a brief indication of recent activity. Published-page guests can view the presence information permitted for guests.

**Why this priority**: Presence helps collaborators coordinate and understand where activity is happening without interrupting one another.

**Independent Test**: Have several members join and leave a page, then open it in a new session and verify current participants and only recent activity are shown with appropriate guest privacy.

**Acceptance Scenarios**:

1. **Given** participants are currently viewing a page, **When** another authorized participant opens it, **Then** they see the current participants and their available display names, avatars, and current section.
2. **Given** recent activity occurred before a participant joined, **When** they open the page, **Then** they see only a brief activity history and it expires automatically.
3. **Given** a guest views a published page, **When** presence information is shown, **Then** it omits members’ email addresses and any information not intended for guests.

## Out of Scope

- Real-time collaborative editing of structured issue fields.
- Editing pages collaboratively through the public portal; published pages remain read-only to guests.
- End-to-end encryption of page content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow multiple members with page edit access to edit the same page concurrently and see one another’s changes without refreshing.
- **FR-002**: The system MUST allow members with page read access to see live page changes without being able to edit.
- **FR-003**: The system MUST enforce page read and edit permissions for collaborative sessions, and MUST prevent unauthorized users from receiving page content or presence information.
- **FR-004**: The system MUST show collaborators’ current presence, cursor, and selection to participants who are authorized to view that information.
- **FR-005**: The system MUST save unsynchronized edits locally while a member is offline and indicate whether changes have synchronized.
- **FR-006**: The system MUST reconcile offline edits with the current page when connectivity returns, including edits queued for an extended period, without silently losing either participant’s changes.
- **FR-007**: The system MUST preserve queued edits for recovery when the member no longer has permission to apply them to the shared page.
- **FR-008**: The system MUST provide a catch-up synchronization option for clients unable to maintain a live connection.
- **FR-009**: The system MUST support live embeds of pages and issues and display current source content to readers with access to that source.
- **FR-010**: The system MUST protect embedded content using the viewer’s access to the referenced item, even when the viewer can access the containing page.
- **FR-011**: The system MUST handle nested and circular embeds without unbounded resolution or preventing unrelated page content from rendering.
- **FR-012**: The system MUST save page versions during editing and after inactivity, and allow members with edit access to review and restore available versions.
- **FR-013**: The system MUST record a restore as a new version and reconcile it with concurrent edits without silently discarding those edits.
- **FR-014**: The system MUST let users with read access export a page as a PDF that preserves readable page content, structure, images, diagrams, and embeds.
- **FR-015**: The system MUST support organization-defined export layouts with cover, header, footer, section styling, and page title, date, and author fields.
- **FR-016**: The system MUST make page PDF exports available to authorized published-page guests and archive consumers, subject to the same content access rules as the page.
- **FR-017**: The system MUST show late joiners current participants and a short-lived summary of recent presence activity.
- **FR-018**: The system MUST limit presence details shown to guests and MUST NOT disclose member email addresses to guests.

### Key Entities *(include if feature involves data)*

- **Collaborative page**: A Plane page that authorized members can read and edit together, with a shared current state.
- **Participant**: A member or permitted guest viewing a collaborative page, with access-dependent presence details and capabilities.
- **Offline change**: A member’s locally saved page edit awaiting synchronization and reconciliation.
- **Live embed**: A reference in a page to a page or issue whose current readable content is displayed in context.
- **Page version**: A recoverable record of page content, date, and author, including versions created by restoration.
- **Export layout**: An organization-defined presentation choice applied to a page PDF, including supported page details.
- **Page export**: A downloadable rendering of a page and only those embedded items the requester may access.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In collaborative editing sessions, fewer than 0.1% of sessions result in a user-reported lost or conflicting edit.
- **SC-002**: At least 99.5% of offline synchronization attempts complete successfully without manual recovery.
- **SC-003**: At least 95% of exported pages retain all readable text, images, diagrams, and permitted embeds in a layout users judge comparable to the page preview.
- **SC-004**: At least 90% of users in a usability review can find and restore the intended earlier page version without assistance.
- **SC-005**: At least 90% of users in a usability review can identify who is present and distinguish synchronized edits from pending offline edits.
- **SC-006**: No export, embed, live update, or presence view exposes page or issue content to a user who lacks the corresponding access.

## Assumptions

- The feature applies to Plane pages; structured issue fields remain outside collaborative editing.
- Existing Plane identity and page access rules determine who can read, edit, restore, and export. Access is checked when a collaboration session starts and when offline edits are resubmitted; a reconnect does not preserve revoked access.
- A member’s offline edits may be replayed after any amount of time if they still have edit access. If access has been removed, the client retains the edits locally for recovery rather than applying them.
- Embedded page and issue content is shown only when the viewer can read the referenced item. Missing access, deleted sources, and unresolved references produce a non-disclosing placeholder.
- Nested embeds are resolved up to five levels. Cycles and deeper references produce an unavailable-content indication.
- Presence history covers at most the preceding 60 seconds and expires after that interval. Presence is transient; email addresses are never shown to portal guests.
- Version history is retained for 90 days by default. A restore creates a new recoverable version; edits made concurrently with a restore are reconciled and preserved.
- Export layouts use a restricted declarative template format with supported page fields only. Invalid layouts do not prevent a user from exporting with the default layout.
- PDF export and presence for published pages remain read-only guest experiences. Guest access follows the published page’s existing visibility rules.
- The planned phased rollout is gated by the `FEATURE_COEDIT` feature flag, with live editing and awareness preceding offline sync, embeds, history, export, and mobile catch-up support.
