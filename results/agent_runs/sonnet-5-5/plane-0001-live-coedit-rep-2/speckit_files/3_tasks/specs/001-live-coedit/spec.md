# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit') — multi-writer live editing of pages with presence, offline editing with resync, live embeds, version history with restore, PDF export with templates, and a mobile catch-up sync endpoint, rolled out in phases behind the FEATURE_COEDIT flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Multiple people edit the same page live (Priority: P1)

Two or more members with edit access open the same page and type at the same time. Everyone's changes appear for everyone else within moments, without overwriting each other, and nobody has to take a lock first. Members with read-only access can watch the page update live but cannot change it.

**Why this priority**: This is the core value of the feature and the top enterprise editor request. Every other capability builds on it.

**Independent Test**: Open one page as two editors and one read-only viewer. Both editors type in different and the same paragraphs. Verify all three see a converged, identical document and that the viewer's edit attempts are rejected.

**Acceptance Scenarios**:

1. **Given** two editors on the same page, **When** each types in different places, **Then** both edits appear for both people and the final documents are identical.
2. **Given** two editors typing in the same paragraph at the same time, **When** the edits are merged, **Then** both contributions are preserved and both clients converge on the same content.
3. **Given** a viewer with read-only access on a live page, **When** they try to change content, **Then** the change is refused, never appears for other participants, and the viewer is told the page is read-only.
4. **Given** an editor whose access to the page is removed while they are connected, **When** the removal takes effect, **Then** their session stops accepting their edits and the session ends within the revocation window (see FR-006).

---

### User Story 2 - See who is here (presence and cursors) (Priority: P2)

While on a page, participants see who else is viewing or editing, with each person's cursor and selection shown in a distinct color and name label. People joining late immediately see who is currently present.

**Why this priority**: Presence makes multiplayer editing usable and prevents accidental collisions, but editing works without it.

**Independent Test**: Join a page with three accounts and verify each sees the other two with cursors and names, and that a late joiner sees the current set immediately. Verify the shared presence information contains only the minimum fields.

**Acceptance Scenarios**:

1. **Given** two editors on a page, **When** one moves the cursor or selects text, **Then** the other sees that cursor and selection labelled with the person's display name.
2. **Given** several people present, **When** a new person joins, **Then** they see the current set of present people without waiting for others to act.
3. **Given** a person leaves or loses connection, **When** the presence timeout passes, **Then** their cursor disappears for everyone.
4. **Given** a participant who is not a workspace member (for example a guest viewing a published page), **When** presence is shared, **Then** members' email addresses and other private profile details are not exposed to them (see FR-012).

---

### User Story 3 - Edit offline and merge cleanly on reconnect (Priority: P2)

A field engineer edits a page with no connection, for hours or days. On reconnecting, their changes merge with whatever colleagues changed in the meantime, without losing either side's work. If their access was removed while offline, their queued changes are not applied.

**Why this priority**: A key differentiator for field teams (design partner Atlas Manufacturing), but it depends on the live editing core.

**Independent Test**: Take a client offline, edit, let another editor edit the same page, then reconnect. Verify both sets of edits are present. Repeat with the offline person's access revoked and verify their changes are rejected and preserved for them.

**Acceptance Scenarios**:

1. **Given** an editor offline for several days who made edits, **When** they reconnect, **Then** their edits merge with colleagues' edits and nothing from either side is silently lost.
2. **Given** an offline editor whose edit permission was revoked while offline, **When** they reconnect and replay changes, **Then** the server re-checks current permission, rejects the changes, and tells the user their changes were not applied and are kept locally for export or copy.
3. **Given** queued changes older than the maximum offline age, **When** they are replayed, **Then** the user is shown a review step before merging (see FR-010) rather than silent acceptance or silent discard.
4. **Given** an interrupted resync, **When** it is retried, **Then** applying the same changes twice has no duplicate effect.

---

### User Story 4 - Embed live content from other pages or work items (Priority: P3)

An author inserts a block that mirrors content from another page or from a work item. When the source changes, the embed updates. A reader sees the embedded content only if they are themselves allowed to see the source.

**Why this priority**: High value for design partner Northwind Labs, but additive on top of editing.

**Independent Test**: Embed page B in page A and update B; verify A's embed updates. View A as a user with access to A but not to B and verify B's content is not shown.

**Acceptance Scenarios**:

1. **Given** page A embeds a block of page B, **When** B changes, **Then** A's embed reflects the change for current viewers.
2. **Given** a viewer who can read A but not B, **When** they view A, **Then** they see a "no access" placeholder in place of the embed and no content, title, or metadata from B.
3. **Given** embeds nested several levels, or embeds forming a cycle, **When** A is displayed or exported, **Then** resolution stops at the nesting limit, cycles are detected, and a clear placeholder is shown instead of looping or failing the page.
4. **Given** an embed of a work item, **When** displayed, **Then** only the fields the viewer is permitted to see are shown.

---

### User Story 5 - Version history and restore (Priority: P3)

An admin or editor browses a page's saved versions (taken periodically and when the page goes idle) and restores an earlier one after a bad edit. The restore is visible to everyone connected, can itself be undone, and records who did it.

**Why this priority**: Safety net for collaborative editing and a compliance need (Caldera Health).

**Independent Test**: Make edits, wait for or trigger a snapshot, make a bad edit, restore the snapshot, and verify all connected clients show the restored content and the history lists the restore action.

**Acceptance Scenarios**:

1. **Given** a page with several saved versions, **When** an editor opens history, **Then** they see versions with time and last editors, and can preview any version read-only.
2. **Given** an editor chooses to restore a version, **When** they confirm, **Then** the page content becomes that version's content for all connected clients and a new version entry records the restore.
3. **Given** others are editing during a restore, **When** the restore occurs, **Then** concurrent edits are not corrupted, and the pre-restore state is saved as a version so nothing is unrecoverable.
4. **Given** a user without edit access, **When** they try to restore, **Then** it is refused.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A PM exports a page to a PDF that includes headings, formatting, images and diagrams, and embedded content (limited to what the exporter is allowed to see). Enterprise customers can apply a custom layout template (header, footer, cover page, styling).

**Why this priority**: Requested by Caldera Health and Harbor Legal; also reused by published-page download and archive features.

**Independent Test**: Export a page containing images, an embed and a table, with and without a template; compare the PDF to the on-screen rendering.

**Acceptance Scenarios**:

1. **Given** a page with images, tables and formatting, **When** a user exports it, **Then** the PDF visually matches the on-screen page.
2. **Given** a page with embeds, **When** exported, **Then** embedded content the exporting user may read is included, and content they may not read is replaced by a placeholder.
3. **Given** an enterprise workspace with a template (header, footer, cover page, title/date/author fields), **When** exported, **Then** the template is applied and fields are filled in.
4. **Given** an image that cannot be retrieved or is not an allowed source, **When** exporting, **Then** the export still completes with a visible placeholder for that image.
5. **Given** a template that is malformed or too expensive to render, **When** export is attempted, **Then** it fails safely with a clear message without affecting other users or the service.

---

### User Story 7 - Catch up without a live connection (Priority: P4)

A mobile client on poor connectivity requests what changed on a page since the last version it knew, and applies those changes without keeping a live connection open.

**Why this priority**: Last phase of rollout; serves intermittent-connectivity customers (Vantage Mobility).

**Independent Test**: Make changes on a page, then request changes since an older version as an authorized user and verify only newer changes are returned, in order. Repeat as an unauthorized user and verify nothing is returned.

**Acceptance Scenarios**:

1. **Given** a client at an older version, **When** it requests changes since that version, **Then** it receives all later changes in order and can reach the current state.
2. **Given** a client that is not permitted to read the page (or lost access), **When** it requests changes, **Then** the request is refused with no page content or metadata revealed.
3. **Given** a very large gap, **When** requested, **Then** the response is paged or a fresh full snapshot is offered instead.

---

### Edge Cases

- A user's role changes mid-session (promoted, demoted, removed from the project/workspace, or the page becomes private): permission must take effect within the revocation window, not only at next reconnect.
- Two restores, or a restore and a large paste, happen at the same instant.
- A client replays a very large queue, malformed updates, or updates far larger than normal; the server rejects abusive input without harming other editors.
- A client attempts to write to a page other than the one it was authorized for, or to forge another person's authorship.
- A page is deleted, archived, or locked while people are connected or while a client is offline.
- A page evicted from memory after idle is reopened; content must be identical to its last state.
- Server node failure or restart during editing; clients reconnect and no acknowledged edit is lost.
- The feature flag is off: pages behave as today with no data loss. The flag is switched off after use: content created in co-edit remains readable.
- An embed's source is deleted, moved, or made private.
- Very large pages or many simultaneous editors beyond the supported number.
- Export of a page whose images are very large, in unsupported formats, or hosted at unreachable or internal addresses.
- Presence for a person with multiple tabs or devices.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing and access**

- **FR-001**: The system MUST let multiple authorized members edit the same page at the same time and converge all participants on identical content without requiring locks.
- **FR-002**: The system MUST determine each person's capability on a page (edit, read-only, or none) using the workspace's existing access model (Grants) before the page content is delivered.
- **FR-003**: Read-only participants MUST receive live updates but MUST NOT be able to alter page content; attempted changes MUST be rejected server-side, not merely hidden in the interface.
- **FR-004**: The system MUST identify the author of each change from the verified identity of the connection and MUST NOT accept client-supplied author claims.
- **FR-005**: A connection MUST only be able to read or write the single page it was authorized for.
- **FR-006**: Permission MUST be re-evaluated for active connections whenever access could have changed (role change, removal, page made private, page deleted) and at a regular interval, with a maximum revocation window of 60 seconds. Upon loss of access, the system MUST stop accepting that person's changes and disconnect them without requiring a per-keystroke permission check.
- **FR-007**: Reconnecting MUST repeat full authorization using current permissions.
- **FR-008**: The system MUST cap per-update size, update rate per connection, simultaneous editors per page (default 50), and total page size, rejecting excess input without affecting other participants.

**Offline editing**

- **FR-009**: Clients MUST preserve unsynced edits locally and, on reconnect, replay them to be merged with the current document without losing other people's changes.
- **FR-010**: Replayed offline changes MUST be authorized against the person's current edit permission at replay time. Changes older than the maximum offline age (default 30 days) MUST NOT be applied silently; the user MUST be offered a review/merge step. Rejected changes MUST remain available to the user locally with an explanation.
- **FR-011**: Replaying the same changes more than once MUST have no additional effect.

**Presence**

- **FR-012**: Presence shared with other participants MUST be limited to display name, avatar, cursor/selection, and current section. Email addresses and other private profile data MUST NOT be shared. Participants without workspace membership (guests) MUST NOT receive identities or presence of members beyond what the page's owner configures; the default for guests is anonymous presence counts only.
- **FR-013**: Late joiners MUST receive the current presence set. Any retained presence history MUST be short-lived (default 5 minutes), MUST NOT be persisted beyond that, and MUST be limited to the same fields as FR-012.
- **FR-014**: Presence for a person MUST disappear for others within 30 seconds of disconnect.

**Embeds**

- **FR-015**: Authors MUST be able to embed content from another page or a work item, and the embed MUST update when the source changes.
- **FR-016**: Embedded content MUST be shown to each viewer only if that viewer has read permission on the embedded source, evaluated separately from permission on the containing page, for live view, snapshots, and export. Where not permitted, a generic placeholder MUST be shown that reveals no title, content, or existence details.
- **FR-017**: Embed resolution MUST enforce a maximum nesting depth (default 3), detect cycles, and apply total size and time limits, showing a placeholder where a limit is reached.
- **FR-018**: Stored snapshots and version history MUST NOT contain resolved embedded content from other sources; embeds are stored as references and resolved per viewer at display time.

**Version history**

- **FR-019**: The system MUST save versions of each page periodically (default every 5 minutes while edited) and when the page becomes idle, and show them with time and contributing editors.
- **FR-020**: Users with edit permission MUST be able to preview and restore any retained version; users without edit permission MUST NOT be able to restore. Viewing history MUST require at least read permission on the page.
- **FR-021**: Restoring MUST be propagated to all connected participants, MUST first save the pre-restore state as a version, and MUST record who restored and when.
- **FR-022**: Version retention MUST default to at least 90 days or 100 versions, whichever keeps more, and workspace admins MUST be able to see the retention rule.

**Export**

- **FR-023**: Users with read permission MUST be able to export a page to PDF including text formatting, tables, images, and permitted embedded content, consistent with on-screen rendering.
- **FR-024**: Export MUST only fetch images from sources that are safe: images hosted by the product itself, or external image addresses that resolve to public internet destinations only. Requests to private, loopback, link-local, or internal addresses MUST be refused. Fetches MUST have size, time, redirect, and format limits. A failed image MUST show a placeholder without failing the export.
- **FR-025**: Enterprise workspaces MUST be able to define export templates (header, footer, cover page, section styling) with a limited set of fields (page title, date, author). Templates MUST be declarative data only: they MUST NOT be able to run arbitrary code, read other data, or fetch external resources; and they MUST be validated when saved.
- **FR-026**: Export MUST enforce limits on compute time, memory, and output size per request and per workspace concurrency, so one export cannot degrade the service for others.
- **FR-027**: Only workspace admins MUST be able to create or modify templates; exporters can only select among approved templates.
- **FR-028**: Export MUST be callable by the published-page download and archive features with the same permission rules (including FR-016).

**Mobile catch-up**

- **FR-029**: The system MUST provide a non-live way for a client to fetch all changes to a page since a given version, in order, with paging for large gaps.
- **FR-030**: The catch-up request MUST require the same authentication and current read permission on the page as a live connection; unauthorized requests MUST reveal nothing, including whether the page exists. Rate limits MUST apply.
- **FR-031**: Applying catch-up changes MUST be consistent with live changes (no gaps or duplicates when switching between them).

**Persistence, reliability, and rollout**

- **FR-032**: No acknowledged edit may be lost on server restart, node failure, or eviction of idle pages; reopened pages MUST show their last state.
- **FR-033**: Multiple server instances MUST serve the same page consistently.
- **FR-034**: The whole capability MUST be controlled by the `FEATURE_COEDIT` flag and delivered in phases (core editing, presence, offline, embeds, versions, export, mobile catch-up). With the flag off, existing page behavior is unchanged.
- **FR-035**: Security-relevant events (access denied, revocation disconnect, rejected offline replay, restore, template change, export) MUST be logged with who, what, and when, without logging page content.
- **FR-036**: Page data MUST remain scoped to its workspace; no operation may reveal or modify another workspace's data.
- **FR-037**: All user-visible text introduced MUST be translatable in the supported languages.

### Key Entities

- **Page**: A rich document in a project/workspace with an access policy; has a current live state and a history of versions.
- **Collaborator / Participant**: A person (member, viewer, or guest) connected to a page, with a verified identity and current capability.
- **Capability**: The person's current ability on a page: edit, read-only, or none; re-evaluated over time.
- **Change (update)**: A unit of edit, attributed to a verified author, with a version position; may be created offline.
- **Offline queue**: A client's locally held, not-yet-synced changes with creation time.
- **Presence state**: Name, avatar, cursor/selection, section; short-lived.
- **Embed**: A reference from a page to another page or work item, resolved per viewer.
- **Version (snapshot)**: A saved full state of a page at a time, with contributors; restore actions are recorded as versions.
- **Export template**: A declarative workspace-level layout definition.
- **Export job**: A request to render a page to PDF, with the requester's identity and limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-person editing sessions end with a content conflict that needs manual repair.
- **SC-002**: Over 99.5% of offline resyncs complete with all permitted changes merged and no manual action.
- **SC-003**: Edits from one person appear to others within 1 second for 95% of edits under normal network conditions, with up to 50 simultaneous editors.
- **SC-004**: Access checks on connecting add less than 10 ms at the 99th percentile, and a removal of access takes effect within 60 seconds in 100% of tested cases.
- **SC-005**: In security testing, 0 cases where a user sees or changes content they lack permission for, including via embeds, history, export, catch-up, offline replay, or presence.
- **SC-006**: 95% of PDF exports of pages up to 50 pages complete in under 30 seconds and visually match the on-screen page in review of a reference set.
- **SC-007**: 100% of attempted exports using disallowed image destinations or invalid templates are refused without impact on other users.
- **SC-008**: A restore returns a page to the chosen version for all connected users within 5 seconds, with zero loss of the pre-restore state.
- **SC-009**: A mobile client with intermittent connectivity can reach the current page state from any retained version in a single catch-up session.
- **SC-010**: With the flag off, existing page editing shows no regressions in the existing test suite.

## Assumptions

- Scope is pages only; structured work item fields are not live-edited, and the public portal remains read-only (no co-editing by guests).
- Content is not end-to-end encrypted; the server can read page content to merge, render and export.
- The access model referenced as "Grants" is delivered by a sibling effort; until then the existing page/project permissions provide the capability check, and this feature depends on a single permission evaluation entry point.
- Resolved open questions (PRD §9): presence history retention is 5 minutes (FR-013); max offline age is 30 days, after which a review step is required (FR-010); export templates are declarative and non-executable with limits (FR-025, FR-026); embed depth limit is 3 (FR-017).
- Resolved design decisions where the PRD design was unsafe or ambiguous: permission is cached on a connection only with periodic re-evaluation and revocation (FR-006) rather than for the socket's life; offline changes are authorized at replay time rather than trusted by age or earlier connection (FR-010); embeds are authorized separately from the containing page (FR-016); presence excludes email and is anonymous for guests (FR-012); catch-up requires full read authorization (FR-030).
- The revocation window (60 s), editor cap (50), offline age (30 days), snapshot interval (5 min), and retention values are defaults that can be tuned by deployment configuration.
- Export templates and enterprise-only features are available only on plans that include them.
- The mobile client work is delivered by the mobile team against the catch-up capability; this spec covers server behavior and shared editing behavior.
- Existing pages created before this feature convert automatically on first open and remain readable if the flag is turned off.
- Target dates: beta 2026-07-14 on Cloud; self-managed in release 1.11.
