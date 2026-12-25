# Feature Specification: Live Co-editing & Offline Sync

**Feature Branch**: `001-live-coedit` (not created: no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Real-time Collaborative Editing & Offline Sync ("Live Co-edit"), per the Product Requirements Document (PRD) Approved for build, Q2 2026, Jira epic EDIT-1890, doc rev 8."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page with others in real time (Priority: P1)

Several people who can edit a page open it at the same time. Each person sees the others' changes appear as they type, and sees who else is on the page and where they are working. People who can only view the page see the same live changes and presence, but cannot change anything.

**Why this priority**: This is the core of the request and the most-asked-for enterprise editor capability. Every other story in this feature builds on it.

**Independent Test**: Open one page with two editor accounts and one viewer account. Type in one editor's window and confirm the other editor sees the text within one second, that each editor sees the other's name and cursor, and that the viewer sees the changes but cannot type into the page.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** one of them types a sentence, **Then** the other sees the sentence appear without reloading the page, within one second under normal network conditions.
2. **Given** two editors are changing different parts of the same page at the same moment, **When** both changes arrive, **Then** the page shows both changes and neither person's change is lost.
3. **Given** an editor has placed their cursor in a paragraph, **When** another person opens the page, **Then** that person sees the first editor's name, avatar, and cursor position.
4. **Given** a viewer has the page open, **When** an editor changes the page, **Then** the viewer sees the change live, and any attempt by the viewer to change the content is refused and not saved.
5. **Given** an editor's edit access is removed while they have the page open, **When** the change takes effect, **Then** within 60 seconds the editor can no longer change the page and sees a notice that their access has changed.

---

### User Story 2 - Edit offline and sync when reconnected (Priority: P2)

A field engineer edits a runbook with no connection, for example on a flight or at a remote site. The edits are kept on the device, marked as not yet synced, and merged into the page when the connection returns, without overwriting anything a colleague changed in the meantime. A mobile user who cannot keep a live connection can also catch up on changes by asking for everything made since the last version they saw.

**Why this priority**: Offline editing is the critical requirement for field teams and is one of the three headline goals. It depends on the live co-editing core in User Story 1.

**Independent Test**: Open a page on a device, turn off the connection, make edits, and have a colleague change a different part of the page. Reconnect the device and confirm both sets of changes are present and nothing was overwritten.

**Acceptance Scenarios**:

1. **Given** a user has no connection, **When** they edit a page, **Then** the edits are kept on their device, remain visible to them, and are shown as "not yet synced".
2. **Given** a user reconnects after a colleague has changed the same page, **When** the queued edits are sent, **Then** the page contains both the colleague's changes and the user's changes.
3. **Given** a user has been offline for seven days, **When** they reconnect and still have edit access, **Then** all of their queued edits are accepted, regardless of how old they are.
4. **Given** a user's edit access was removed while they were offline, **When** they reconnect, **Then** their queued edits are not applied to the page, the user is told which edits were not kept, and the user can copy those edits out of the app before discarding them.
5. **Given** a mobile client without a live connection, **When** it asks for all changes made after the last version it knows about, **Then** it receives every change made after that version, in the order they were made.

---

### User Story 3 - Embed a live block from another page or issue (Priority: P3)

A page author inserts an embed block that shows the current content of another page or of an issue. When the referenced content changes, every open copy of the embed updates, and the embed always shows the current content whenever the containing page is opened or exported.

**Why this priority**: Embeds turn pages into a shared reference surface and are heavily requested by design partners. They depend on the live core and are useful without offline support.

**Independent Test**: Create a page that embeds the "Architecture" page. Change the Architecture page and confirm the embed on the containing page updates for an open viewer within five seconds. Then remove the viewer's access to Architecture and confirm the embed no longer shows its content.

**Acceptance Scenarios**:

1. **Given** a page contains an embed of another page, **When** the referenced page changes, **Then** open viewers of the containing page see the updated content within five seconds.
2. **Given** a page contains an embed of an issue, **When** the page is opened, **Then** the embed shows the issue's current title, status, and description.
3. **Given** a viewer cannot read the referenced page or issue, **When** they open the containing page, **Then** the embed shows a "no access" placeholder and displays no title, text, or media from the referenced item.
4. **Given** an embedded page itself contains embeds, **When** the containing page is opened, **Then** the embeds are resolved up to three levels deep, and any deeper embed shows a "nesting limit reached" placeholder.
5. **Given** two pages embed each other, **When** the containing page is opened, **Then** the cycle is detected, the repeated embed shows a "circular reference" placeholder, and the page still loads.
6. **Given** the referenced page or issue has been deleted, **When** the containing page is opened, **Then** the embed shows an "unavailable" placeholder.

---

### User Story 4 - Restore a previous version of a page (Priority: P3)

After a bad edit, a user with edit access opens the page's version history, chooses an earlier version, and restores it. The restore does not throw away changes that colleagues are making at the same time, and the state that existed just before the restore is itself saved, so the restore can be undone.

**Why this priority**: Version history is a stated goal and is required for compliance-sensitive teams, but it is less urgent than live editing and can be delivered after it.

**Independent Test**: Edit a page, wait for a saved version, make a bad edit, and restore the earlier version. Confirm the page content matches the earlier version, that an open viewer sees the restore, and that the pre-restore state appears in the version history as a version that can be restored.

**Acceptance Scenarios**:

1. **Given** a page has been edited over several days, **When** a user with edit access opens version history, **Then** they see a list of saved versions with the date and time and the person who made the latest change in each version.
2. **Given** a user selects an earlier version, **When** they choose restore, **Then** the page content matches that version and all current viewers see the restored content within five seconds.
3. **Given** a colleague is editing the page while a restore happens, **When** the restore completes, **Then** the colleague's concurrent edits are kept and merged with the restored content.
4. **Given** a restore has completed, **When** the user looks at version history, **Then** the state that existed just before the restore is listed as its own version and can be restored.
5. **Given** a user has view access but not edit access, **When** they look at the page, **Then** they cannot open or restore version history.

---

### User Story 5 - Export a collaborative page to PDF (Priority: P4)

A project manager exports a page to PDF. The PDF has the same text, tables, diagrams, embedded images, and embedded content as the page, laid out in the same order. Enterprise customers can apply their own layout template (letterhead, cover page, header and footer) to every export.

**Why this priority**: High-fidelity export is a stated goal and is needed by compliance and legal customers. It depends on embeds (User Story 3) being resolved correctly, so it comes after them.

**Independent Test**: Export a page that contains text, a table, a diagram, an image by link, and one embed. Compare the PDF with the page on screen. Then set a workspace template with a header, footer, and cover page and confirm the template is applied and fills in the page title, export date, and author.

**Acceptance Scenarios**:

1. **Given** a page with text, tables, images, and diagrams, **When** the user exports it to PDF, **Then** the PDF contains all of that content in the same order as the page.
2. **Given** a page contains an image referenced by a web link, **When** the user exports it, **Then** the image appears in the PDF, sized to fit the page width.
3. **Given** a page contains an image link that points to an address inside a private network or to a non-web address, **When** the user exports it, **Then** the image is not fetched and the PDF shows a placeholder with the link text.
4. **Given** a page contains embeds, **When** the user exports it, **Then** the embedded content appears in the PDF subject to the same access rules as on screen (User Story 3).
5. **Given** a workspace administrator has set an export template, **When** any user exports a page, **Then** the template's header, footer, cover page, and section styling are applied, and the page title, export date, and author are filled in.
6. **Given** a template contains an error, **When** a user exports a page, **Then** the export uses the default layout, the administrator is warned that the template could not be applied, and the user still receives a PDF.

---

### Edge Cases

- Two people type in the same word at the same moment: both characters are kept, and every participant sees the same final text.
- The connection drops while a user is typing: text typed during the drop is kept on the device and synced when the connection returns (User Story 2).
- A page is deleted or archived while others have it open: open viewers are told the page is no longer available, and further changes are refused.
- A page changes from editable to read-only while someone is editing it: their edits are refused within 60 seconds and they are told why.
- A user restores a version that contains an embed to a page that has since been deleted: the embed shows the "unavailable" placeholder.
- A page contains more than 50 embeds: the first 50 are resolved, and the rest show a "limit reached" placeholder.
- A guest on a published page sees a presence entry for an editor: the entry shows the editor's name and avatar only, never their email address.
- An export is requested for a very large page: the user sees progress, and the export either completes or fails with a clear message within two minutes.
- A user with a non-browser client tries to change a page they can only view: the change is refused by the server, not just hidden in the interface.

## Requirements *(mandatory)*

### Functional Requirements

**Live co-editing**

- **FR-001**: The system MUST allow more than one person with edit access to change the same page at the same time.
- **FR-002**: Every participant MUST eventually see identical page content once all changes have been received.
- **FR-003**: When two participants change the same part of a page concurrently, the system MUST keep both changes; it MUST NOT silently discard either one.
- **FR-004**: The system MUST show every participant on a page, with their display name, avatar, cursor or selection position, and the section they are viewing.
- **FR-005**: Presence information MUST NOT include a participant's email address, for any viewer.
- **FR-006**: A person who opens a page MUST see who is currently on it and a short history of recent presence activity covering the last 15 minutes, up to 50 events.
- **FR-007**: Users with view access but not edit access MUST see live changes and presence, and MUST NOT be able to change the content.
- **FR-008**: The server MUST refuse and not store any change submitted by a user without edit access, regardless of what the interface allows.
- **FR-009**: Guests viewing a published page MUST see live changes and presence in read-only mode and MUST NOT be able to edit.
- **FR-010**: Edit and view access MUST be checked using the same permission rules that govern viewing and editing pages everywhere else in the product.
- **FR-011**: A change in a user's access to a page (granted, reduced, or removed) MUST take effect for that user's open sessions within 60 seconds.
- **FR-012**: Live co-editing MUST apply to pages only. Structured fields of issues MUST NOT be editable live.
- **FR-013**: Live co-editing MUST NOT be offered in the public space or the portal. Published pages remain read-only there.
- **FR-014**: When the live co-editing feature is turned off, editing MUST revert to the existing single-writer behavior without data loss.

**Offline editing and sync**

- **FR-015**: When a user has no connection, the system MUST keep their edits on the device, show those edits to the user, and mark them as "not yet synced".
- **FR-016**: The system MUST show each change as one of: synced, not yet synced, or failed to sync.
- **FR-017**: When a connection returns, the system MUST send the queued edits and merge them with changes made in the meantime, without overwriting any colleague's changes.
- **FR-018**: The system MUST accept queued edits regardless of how long ago they were made, provided the user still has edit access when they are sent.
- **FR-019**: If a user no longer has edit access when queued edits are sent, the system MUST NOT apply those edits, MUST tell the user which edits were not kept, and MUST let the user copy them out before discarding them.
- **FR-020**: A mobile client MUST be able to request all changes made to a page after the last version it knows about, and receive them in the order they were made, without an open live connection.

**Embeds**

- **FR-021**: A user with edit access MUST be able to insert an embed that references a page or an issue they can view.
- **FR-022**: Each open copy of an embed MUST show the referenced content's current state, and MUST update within five seconds of a change to that content.
- **FR-023**: An embed MUST show the referenced content only to users who can view that referenced page or issue. Otherwise it MUST show a "no access" placeholder that discloses no title, text, or media.
- **FR-024**: Embeds MUST be resolved up to three levels deep. An embed beyond three levels MUST show a "nesting limit reached" placeholder.
- **FR-025**: Circular embed references MUST be detected. The repeated embed MUST show a "circular reference" placeholder, and the page MUST still load.
- **FR-026**: A page MUST resolve at most 50 embeds. Embeds beyond 50 MUST show a "limit reached" placeholder.
- **FR-027**: An embed whose target has been deleted or is no longer available MUST show an "unavailable" placeholder.

**Versioning and restore**

- **FR-028**: The system MUST save a version of a page at least every 10 minutes while it is being edited, and when the last editor leaves the page.
- **FR-029**: Users with edit access MUST be able to view the list of saved versions, with the date and time and the person who made the latest change in each version.
- **FR-030**: Users with edit access MUST be able to restore any saved version. Restoring MUST NOT discard concurrent edits made by others.
- **FR-031**: Before a restore is applied, the system MUST save the current state as a version, so that every restore can itself be undone.
- **FR-032**: After a restore, all current viewers MUST see the restored content within five seconds.
- **FR-033**: Saved versions MUST be retained for one year.
- **FR-034**: Users who can view a page but not edit it MUST NOT be able to see its version history or restore a version.

**Export to PDF**

- **FR-035**: Any user who can view a page MUST be able to export it to PDF.
- **FR-036**: The PDF MUST contain all text, tables, images, diagrams, and resolved embeds from the page, in the same order as the page.
- **FR-037**: Images referenced by a web link MUST be included in the PDF, scaled to fit the page width.
- **FR-038**: The system MUST NOT fetch images from addresses inside private networks or from non-web addresses. For such images, the PDF MUST show a placeholder with the link text.
- **FR-039**: Resolved embeds in an export MUST follow the same access rules as on screen (FR-023) for the user who requested the export.
- **FR-040**: A workspace administrator MUST be able to set one export template per workspace. The template MAY define a header, footer, cover page, and section styling.
- **FR-041**: Export templates MAY include the page title, export date, and author as fields. Templates MUST NOT run code, make network requests, or read data beyond the page being exported.
- **FR-042**: If a template cannot be applied, the export MUST fall back to the default layout, the administrator MUST be warned, and the user MUST still receive the PDF.
- **FR-043**: An export MUST either complete or fail with a clear message within two minutes, and MUST show progress while it runs.

### Key Entities *(include if feature involves data)*

- **Page**: A collaborative document that can be edited by several people at once. Has a version history and may contain embeds. Access is governed by edit and view permissions.
- **Participant Presence**: The temporary record of a person who is on a page, including their display name, avatar, cursor or selection, and the section they are viewing. Does not include email address.
- **Page Version**: A saved state of a page, with the time it was saved and the person who made the latest change in it. Retained for one year. Restoring a version creates a new version.
- **Embed**: A block inside a page that references another page or an issue and shows that item's current content, subject to the viewer's access.
- **Offline Change Set**: The edits a user has made while disconnected, held on their device until they are synced, with a status for each change.
- **Export Template**: The workspace-level layout (header, footer, cover page, styling) applied to every PDF export, defined by an administrator.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 95% of changes typed by one editor appear for other editors within one second, and 99% within three seconds, under normal network conditions.
- **SC-002**: Fewer than 0.1% of multi-editor sessions show an unresolved conflict or a lost change.
- **SC-003**: At least 99.5% of offline editing sessions that reconnect while the user still has access are merged without manual intervention.
- **SC-004**: In acceptance testing, 100% of attempts by viewers or guests to change a page are refused, and zero attempts expose content from a page the viewer cannot read.
- **SC-005**: For 100% of tested access removals, the affected user can no longer make changes within 60 seconds.
- **SC-006**: Opening a page for editing completes in under two seconds for 99% of attempts.
- **SC-007**: A user with edit access can find and restore a previous version in under one minute, and 100% of restores can themselves be undone.
- **SC-008**: 95% of exported PDFs are judged by reviewers to match the on-screen page layout, and 99% of exports complete within two minutes.
- **SC-009**: Embedded content shows the referenced item's latest change for open viewers within five seconds for 95% of changes.
- **SC-010**: Participants see who else is on a page within two seconds of opening it.

## Assumptions

Each item below is a decision made in place of an open question, or a default chosen where the PRD was silent. The product owner may change any of them.

**Scope and phasing**

- The PRD describes seven delivery phases. This specification covers the full feature. Planning will sequence the work, following the order in the PRD: live co-editing, presence, offline sync, embeds, versioning, export, and mobile sync.
- Live co-editing is for pages only, in v1. Issue structured fields, the public space, and the portal do not get live co-editing.
- End-to-end encryption of page content is out of scope. The service can read page content to merge and render it.
- The Vault archive and the portal "download this page" feature are owned by sibling PRDs. This feature provides the export capability they will use, but does not define their behavior.
- The feature is gated by a feature flag, so it can be turned off without losing data (FR-014).

**Access and permissions**

- The access model ("Grants" in the sibling PRD) already exists and this feature reuses it for edit and view rights. Where the PRD names an "admin" for restoring versions, this spec applies the edit-access rule from the PRD's design section: only people with edit access can restore.
- Access is re-checked at least every 60 seconds for open sessions (FR-011). This is a deliberate choice: the PRD's connection-level caching would otherwise let a revoked editor keep editing until they reconnect, which conflicts with the compliance requirements of Caldera Health. Keeping the 60-second bound preserves most of the latency benefit.
- Presence never includes email addresses (FR-005). The PRD included email in presence data, but that would expose addresses to guests on published pages and to viewers, which conflicts with the "who sees what" requirement.
- Version history is visible only to people with edit access (FR-034). Viewers and guests do not see it, because it can contain content that was later removed.

**Offline sync**

- Queued offline edits have no maximum age; a week-long field trip is accepted in full (FR-018). This answers the PRD's open question on maximum offline-op age: no manual merge is required for age alone. Edits from users who have lost access are the only edits refused.
- Edits that are refused on reconnect can be copied out by the user (FR-019), so no work is silently lost.

**Presence**

- Awareness history is kept for 15 minutes, up to 50 events (FR-006). This answers the PRD's open question on awareness retention.

**Embeds**

- Embed nesting is limited to three levels, and a page resolves at most 50 embeds (FR-024, FR-026). These answer the PRD's open question on embed depth.
- Embeds are resolved using the viewer's access, not the container's access alone (FR-023). The PRD only checked access for the containing page, which could leak the content of pages that a viewer is not allowed to read.
- Users may only embed items they can view (FR-021).

**Versioning**

- Versions are saved every 10 minutes while a page is being edited, and when the last editor leaves (FR-028). The PRD left the interval as "N minutes"; 10 minutes is a reasonable default.
- Versions are kept for one year (FR-033), the default for this kind of page history. Compliance customers may need longer; that is a follow-up decision.

**Export**

- Each workspace has one export template, set by an administrator (FR-040). Per-page or per-user templates are out of scope.
- Export templates are declarative. They cannot run code or make network requests (FR-041). This answers the PRD's open question on template sandboxing: no custom code, no network access, and a two-minute ceiling on export time (FR-043) bounds the compute a template can use.
- Images are fetched only from public web addresses (FR-038). This prevents server-side requests to internal services.
- The export time limit is two minutes (FR-043), with progress shown while the export runs.

**Environment and dependencies**

- Users have an internet connection most of the time; the offline sync requirements cover the periods when they do not.
- Mobile clients are the primary offline users. The web client also keeps queued edits when the connection drops.
- Existing single-writer editing remains available when the feature is off (FR-014).
- Pages keep their existing identifiers, and the workspace's existing user accounts and avatars are reused for presence.
