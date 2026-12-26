# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit'), doc rev 8 (2026-03-05), Jira epic EDIT-1890. Multi-writer live editing of pages with presence, offline editing with resync, live embeds of other pages and issues, version history with restore, server-side PDF export with templates, and a catch-up path for mobile clients with intermittent connectivity."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Several people edit the same page at once (Priority: P1)

Two or more members with edit access open the same page and type at the same time. Each person's changes appear for everyone else almost immediately, and nobody's work is overwritten or locked out. Members with view-only access see the page change live but cannot alter it.

**Why this priority**: This is the core of the feature and the top enterprise editor request. Every other story builds on a shared, always-current page.

**Independent Test**: Open one page as two editors and one viewer in separate sessions; type in both editor sessions simultaneously and confirm all three sessions converge on identical content while the viewer cannot change anything.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different paragraphs at the same time, **Then** each sees the other's text appear within about a second and both end with identical content.
2. **Given** two editors have the same page open, **When** both type at the same position at the same moment, **Then** both contributions are kept, and both sessions show the same resulting order.
3. **Given** a viewer has the page open, **When** an editor changes the page, **Then** the viewer sees the change live.
4. **Given** a viewer has the page open, **When** the viewer attempts to change content by any means, **Then** the change is not applied to the shared page and no other participant sees it.
5. **Given** a person with no access to the page, **When** they attempt to open it for live editing or viewing, **Then** they are refused and receive no page content.
6. **Given** an editor joins a page others have been editing for some time, **When** the page opens, **Then** they see the current content, including edits made seconds earlier.
7. **Given** the feature is switched off for a workspace, **When** members open pages, **Then** pages behave as they do today.

---

### User Story 2 - See who else is here and where they are working (Priority: P2)

While a page is open, each participant sees who else is present, with their name and avatar, where their cursor or selection is, and which section they are looking at. Someone who joins late sees who is currently present and a brief picture of very recent activity.

**Why this priority**: Presence is what makes simultaneous editing feel safe and coordinated; without it people collide. It depends only on Story 1.

**Independent Test**: Open one page in three sessions (two editors, one viewer), move cursors and selections, and confirm each session shows the others' identity and position; join a fourth session and confirm it sees current participants and recent activity.

**Acceptance Scenarios**:

1. **Given** two editors on a page, **When** one moves their cursor or selects text, **Then** the other sees a labelled cursor or selection update live.
2. **Given** any participant on a page, including a viewer, **When** they look at the presence list, **Then** they see each participant's display name, avatar, email, and the section that participant is viewing.
3. **Given** a guest viewing a published page, **When** members are present on that page, **Then** the guest sees the same presence information that other participants see.
4. **Given** a participant closes the page or loses their connection, **When** a short period elapses, **Then** they disappear from everyone's presence list.
5. **Given** a late joiner opens a page, **When** it loads, **Then** they see everyone currently present and presence activity from the last few minutes.

---

### User Story 3 - Edit offline and merge cleanly on reconnect (Priority: P3)

An editor loses connectivity (for example, on a flight or a remote site) and keeps editing a page they already had open. Their changes are kept on their device. When they reconnect, their changes merge into the shared page alongside whatever colleagues changed in the meantime, without either side's work being lost.

**Why this priority**: Critical for field teams, and the main differentiator beyond basic multiplayer. It needs Story 1's merge behaviour in place first.

**Independent Test**: Open a page on two devices, disconnect one, edit on both, reconnect, and confirm both sets of edits are present on both devices.

**Acceptance Scenarios**:

1. **Given** an editor has a page open and goes offline, **When** they continue editing, **Then** editing keeps working and the page shows that changes are pending sync.
2. **Given** an editor made changes offline while a colleague edited the same page online, **When** the offline editor reconnects, **Then** both people's changes are present and neither set is discarded.
3. **Given** an editor has been offline for more than a week, **When** they reconnect with edit access still in place, **Then** all of their offline changes are accepted and merged.
4. **Given** an editor with pending offline changes closes and reopens the app while still offline, **When** they later reconnect, **Then** the pending changes are still there and are merged.
5. **Given** an editor's edit access was removed while they were offline, **When** they reconnect, **Then** their pending changes are not applied to the shared page, they are told why, and their unsynced content remains available on their device to copy out.
6. **Given** the same pending changes are sent more than once because of a flaky connection, **When** the page settles, **Then** the content appears exactly once.

---

### User Story 4 - Embed a live block from another page or an issue (Priority: P4)

An editor inserts a block into a page that mirrors the content of another page or of an issue. The block always shows the source's current content; when the source changes, the block updates. An embedded page may itself contain embeds, and those are shown too.

**Why this priority**: Heavily requested by documentation-centric customers, but valuable only once pages are live and shared.

**Independent Test**: Embed page B in page A, change B, and confirm A shows the new content; repeat with an issue and with a page that itself contains an embed.

**Acceptance Scenarios**:

1. **Given** page A contains an embed of page B, **When** someone changes page B, **Then** people viewing page A see the updated content in the embed without reloading.
2. **Given** page A contains an embed of an issue, **When** the issue's content changes, **Then** the embed on page A reflects the change.
3. **Given** page A embeds page B and page B embeds page C, **When** someone opens page A, **Then** C's content appears inside B's content inside A.
4. **Given** a person permitted to view page A, **When** they open it, **Then** they see the content of its embeds as part of page A.
5. **Given** a chain of embeds that loops back on itself or is nested deeper than the allowed limit, **When** the page is shown, **Then** the loop or excess level is replaced by a clear placeholder and the rest of the page displays normally.
6. **Given** an embed whose source has been deleted or archived, **When** the page is shown, **Then** the embed displays an "unavailable" placeholder instead of failing the page.

---

### User Story 5 - Browse version history and restore an earlier version (Priority: P5)

Versions of a page are saved automatically as people work. Someone with edit access can look through earlier versions and restore one after a bad edit. Everyone with the page open sees the restored content straight away.

**Why this priority**: A safety net that becomes more important once many people can edit at once; required by compliance-minded customers.

**Independent Test**: Edit a page over a period spanning several automatic saves, restore an earlier version, and confirm all open sessions show the restored content and the history is intact.

**Acceptance Scenarios**:

1. **Given** a page is being actively edited, **When** the save interval elapses or editing goes quiet, **Then** a new version appears in the page's history with its time.
2. **Given** a page has earlier versions, **When** someone with edit access restores one, **Then** the page content becomes that version's content for every connected participant without anyone reloading.
3. **Given** a viewer without edit access, **When** they try to restore a version, **Then** the action is unavailable and refused if attempted.
4. **Given** another editor is typing while a restore happens, **When** the restore completes, **Then** all sessions converge on the same content and nobody's session breaks or disconnects.
5. **Given** a version was restored, **When** someone opens the history, **Then** earlier versions are all still listed and the restore is recorded with who performed it and when.

---

### User Story 6 - Export a page to PDF (Priority: P6)

A person who can view a page exports it as a PDF. The PDF matches what they see in the editor, including images, diagrams, and the content of embeds. Enterprise workspaces can apply their own layout template (letterhead, cover page, headers and footers).

**Why this priority**: Important for sharing and compliance, but it consumes the finished page rather than enabling collaboration, so it follows the editing stories.

**Independent Test**: Export a page containing text formatting, images, and an embed, with and without a custom template, and compare the PDF with the on-screen page.

**Acceptance Scenarios**:

1. **Given** a page with headings, lists, tables, and images, **When** a person with view access exports it, **Then** they receive a PDF whose content and structure match the on-screen page.
2. **Given** a page containing embeds, **When** it is exported, **Then** the PDF contains the embeds' current content in place.
3. **Given** a workspace has a custom export template, **When** a member exports a page with that template, **Then** the PDF uses the template's cover page, header, footer, and section styling, with the page title, date, and author filled in.
4. **Given** an image in the page cannot be retrieved, **When** the page is exported, **Then** the export still completes with a visible placeholder where the image would be.
5. **Given** a guest viewing a published page, **When** they choose "download this page", **Then** they receive a PDF of that published page.
6. **Given** a person without access to a page, **When** they request an export of it, **Then** the request is refused.
7. **Given** a template that is malformed or tries to do anything beyond layout and the supported computed fields, **When** it is saved or used, **Then** it is rejected with an explanation and no export is produced from it.

---

### User Story 7 - Catch up on a page over an unreliable mobile connection (Priority: P7)

A mobile user whose connection is too intermittent to hold a live session can still bring their copy of a page up to date. The app asks for everything that changed since the last point it knows about and applies it.

**Why this priority**: A fallback for constrained clients; valuable to logistics and field customers but not needed for the main experience.

**Independent Test**: Record a mobile client's last known point, make further edits elsewhere, request catch-up from that point, and confirm the client's copy matches the current page.

**Acceptance Scenarios**:

1. **Given** a mobile client last synced at a known point, **When** it requests changes since that point, **Then** it receives every change made after it and, once applied, its copy matches the current page.
2. **Given** a mobile client is already up to date, **When** it requests changes, **Then** it receives an empty result and its current point is confirmed.
3. **Given** a client's last known point is unknown to the service or too old to serve incrementally, **When** it requests changes, **Then** it receives the full current page and a new point to continue from.
4. **Given** a person without view access to the page, **When** they request changes for it, **Then** the request is refused and no content is returned.

---

### Edge Cases

- A participant's access to a page is changed while they have it open: access is decided when their session with the page starts and applies for the rest of that session; the change takes effect the next time they connect (see Assumptions).
- A page is deleted or archived while people are editing it: open sessions are told the page is no longer available and further edits are not saved.
- An editor is offline on two devices with different pending changes to the same page: both sets merge when each device reconnects.
- A restore happens while another editor is offline with pending changes: their changes merge on reconnect in the same way as any other concurrent edit.
- Very large pages or very long offline sessions: resync completes or fails as a whole with a clear message; it never leaves the shared page partially updated.
- An embed's source changes while an export is in progress: the export reflects the source as it was when the export read it.
- A page has many participants: presence remains usable (for example, by collapsing the list beyond a display limit).
- The service restarts or a page has been idle long enough to be unloaded: the next person to open it sees everything that had been accepted before, with no loss.
- An export takes too long or the page is too large: the export stops with a clear message rather than hanging.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing and access**

- **FR-001**: The system MUST allow multiple people with edit access to change the same page at the same time, with every participant's view converging on identical content.
- **FR-002**: The system MUST deliver each accepted change to all other participants on the page in near real time.
- **FR-003**: The system MUST determine each participant's access to a page (edit, view-only, or none) using the workspace's Grants access model when the participant starts a session with that page, and again every time they reconnect.
- **FR-004**: The access determined at the start of a session MUST apply for the duration of that session, so that individual edits are not delayed by repeated access checks.
- **FR-005**: The system MUST apply changes to the shared page only from participants whose session was granted edit access; changes submitted from view-only sessions MUST be discarded and never shown to others.
- **FR-006**: The system MUST refuse sessions for people with no access to the page and MUST NOT send them page content or presence information.
- **FR-007**: The system MUST retain every accepted change so that content survives service restarts and periods when nobody has the page open.
- **FR-008**: Live editing MUST apply to pages only; the structured fields of issues are not live-edited.
- **FR-009**: The whole feature MUST be switchable on or off, and capabilities MUST be releasable in the phased order listed in Assumptions.

**Presence**

- **FR-010**: The system MUST show each participant the other participants on the page with display name, avatar, email, cursor position, selection, and the section they are viewing.
- **FR-011**: Presence MUST be visible to all participants on the page, including view-only participants and guests viewing a published page.
- **FR-012**: The system MUST remove a participant from presence shortly after they leave or lose connection.
- **FR-013**: The system MUST provide late joiners with the current set of participants and presence activity from the preceding 5 minutes, and MUST NOT keep presence activity longer than that.

**Offline editing and resync**

- **FR-014**: Web and mobile clients MUST let an editor keep editing an already-opened page while disconnected and MUST keep unsynced changes on the device across app restarts.
- **FR-015**: Clients MUST indicate when a page has changes that are not yet synced.
- **FR-016**: On reconnect, the system MUST merge the editor's pending changes with changes made by others so that no accepted change from either side is lost.
- **FR-017**: The system MUST accept pending offline changes regardless of how long ago they were made, provided the editor is granted edit access when they reconnect.
- **FR-018**: The system MUST attribute resynced changes to the person whose access was established on reconnect.
- **FR-019**: Receiving the same pending change more than once MUST NOT duplicate content.
- **FR-020**: If the editor no longer has edit access on reconnect, the system MUST NOT apply their pending changes, MUST tell them, and the client MUST keep the unsynced content available on the device.

**Live embeds**

- **FR-021**: Editors MUST be able to insert an embed block that references another page or an issue.
- **FR-022**: An embed MUST display the referenced page's or issue's current content and MUST update when that content changes.
- **FR-023**: The system MUST resolve embeds inside embedded pages, down to 3 levels of nesting, to present a fully assembled page.
- **FR-024**: The system MUST detect embed loops and nesting beyond the limit and show a placeholder at that point instead of failing or repeating indefinitely.
- **FR-025**: Embed content MUST be presented as part of the containing page to anyone permitted to view that page; access is evaluated for the containing page.
- **FR-026**: An embed whose source no longer exists MUST show an "unavailable" placeholder.
- **FR-027**: Embeds MUST be resolved wherever the page is assembled in full: for someone joining the page, for saved versions, and for exports.

**Version history and restore**

- **FR-028**: The system MUST automatically save a full version of each page at a regular interval while it is being edited (default every 10 minutes) and when editing goes idle.
- **FR-029**: People who can view a page MUST be able to list its versions with the time each was saved and view a version's content.
- **FR-030**: People with edit access MUST be able to restore an earlier version; people without it MUST NOT.
- **FR-031**: A restore MUST replace the page's current content with the chosen version's content and be delivered immediately to all connected participants.
- **FR-032**: A restore performed while others are editing MUST leave all participants with identical content afterwards.
- **FR-033**: A restore MUST NOT remove any existing versions, and MUST be recorded with who restored which version and when.
- **FR-034**: Two saves of the same page MUST NOT run at once in a way that produces a corrupted or partial version.

**Export**

- **FR-035**: People who can view a page MUST be able to export it as a PDF.
- **FR-036**: The PDF MUST include the page's formatted content, its images, and the current content of its embeds.
- **FR-037**: An image that cannot be retrieved MUST be replaced by a placeholder without failing the export.
- **FR-038**: Enterprise workspaces MUST be able to supply custom export templates that define cover page, header, footer, and section styling.
- **FR-039**: Templates MUST be limited to layout and a fixed set of computed fields (page title, export date, author); they MUST NOT be able to run arbitrary logic, read other data, or reach other systems.
- **FR-040**: Template processing and exports MUST be bounded in time and size, and MUST fail with a clear message when a bound is exceeded.
- **FR-041**: The same export capability MUST be usable for the Portal's "download this page" on published pages and for archive rendering of pages.

**Mobile catch-up**

- **FR-042**: The system MUST let a client request all changes to a page made after a point the client names, without holding a live session.
- **FR-043**: The response MUST include the point the client should name next time.
- **FR-044**: If the named point is unknown or too old to serve incrementally, the system MUST return the full current page instead.
- **FR-045**: Catch-up requests MUST be subject to the same access decision as live viewing; people without view access MUST receive no content.

### Key Entities

- **Page**: The rich document being edited. Has one shared, authoritative current content that all sessions converge on.
- **Participant session**: One person's open connection to one page, carrying the access level decided when it began (edit or view-only) and that person's identity.
- **Change**: A single unit of editing applied to a page, attributed to a person, mergeable with other changes in any order and safely repeatable.
- **Pending change queue**: Changes held on a device that have not yet been accepted into the shared page.
- **Presence state**: A participant's display name, avatar, email, cursor, selection, and current section, plus a short rolling record of recent presence activity per page.
- **Embed block**: A block inside a page that references another page or an issue and shows that source's current content.
- **Page version**: A full saved copy of a page's content at a point in time, with its save time and, for restores, who restored it.
- **Export template**: A workspace-owned layout definition (cover, header, footer, styling, computed fields) applied when exporting.
- **Sync point**: A marker identifying how far a client's copy of a page is up to date, used to request later changes.
- **Access grant**: The Grants model's decision about whether a person may edit or view a page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In fewer than 0.1% of multi-person editing sessions do participants end up with differing content or lose an accepted edit.
- **SC-002**: A change made by one participant is visible to others on the page within 1 second in 95% of cases under normal network conditions.
- **SC-003**: More than 99.5% of reconnects with pending offline changes complete with all of those changes present in the shared page.
- **SC-004**: An editor who was offline for 7 days can reconnect and have their changes merged with no manual steps.
- **SC-005**: The access decision when joining a page completes in under 10 milliseconds for 99% of joins, and typing is never delayed by access checks.
- **SC-006**: Exported PDFs contain 100% of the page's text, images, and embed content as shown on screen, with matching structure, on a standard set of reference pages.
- **SC-007**: A change to an embedded source is visible in pages embedding it within 5 seconds.
- **SC-008**: An editor can find and restore a version from the previous day in under 1 minute, and all connected participants see the restored content within 2 seconds.
- **SC-009**: A mobile client on an intermittent connection can bring a page fully up to date in a single request in 99% of attempts.
- **SC-010**: No participant with view-only or no access is able to alter page content in testing of every editing path (live, resync, restore).

## Assumptions

**Decisions on the PRD's open questions**

- Presence activity history is kept for 5 minutes per page and then discarded; it is not stored long term.
- There is no maximum age for offline changes in the first release; they are accepted at any age as PRD §6.3 states, and no manual-merge flow is built. Acceptance still depends on the editor being granted edit access when they reconnect.
- Export templates are restricted ("sandboxed"): layout plus the three named computed fields only, with a per-export limit of 60 seconds and a bounded output size. Exact limits may be tuned during planning.
- Embeds are resolved to a nesting depth of 3; deeper levels and loops show a placeholder.

**Decisions taken where the PRD was silent**

- View-only sessions cannot change the shared page by any route; this follows from the Viewer persona ("no edits") and is enforced by the service, not only by the editor's interface.
- Mobile catch-up and export require view access to the page, decided the same way as for live viewing. Guests can download only pages that are published.
- Anyone who can view a page can browse its version history; only people with edit access can restore.
- Versions are saved every 10 minutes during activity and on idle; the interval is configurable. Versions are not automatically pruned in the first release.
- Export templates are managed by workspace admins and are an enterprise-plan capability.
- Offline editing covers pages the person had already opened on that device; opening a never-loaded page while offline is not supported.
- If an editor's access was removed while they were offline, their pending changes stay on the device for manual recovery and are not applied.

**Carried over from the PRD as stated**

- Access is decided once per session and held for the life of that session, which may last hours; a change to someone's access takes effect at their next connection. The PRD chooses this to keep editing responsive.
- Embed content is shown to everyone who can view the containing page; there is no separate access decision per embedded page or issue.
- Presence, including email, is shown to all participants, including guests on published pages.
- The service reads page content in the clear in order to merge and render it; end-to-end encryption is out of scope.

**Scope and dependencies**

- Out of scope: live editing of issue fields; editing by guests in the public space or Portal (published pages stay read-only).
- Depends on the Grants access model (sibling PRD) for edit and view decisions; until it is available, existing page permissions stand in for it.
- Portal "download this page" and Vault archive rendering are delivered by their own PRDs and consume this feature's export capability.
- Builds on the existing real-time collaboration service and editor already used for pages.
- Delivery is phased behind a single feature switch in this order: multi-writer editing, presence, offline and resync, embeds, version history and restore, export, mobile catch-up.
