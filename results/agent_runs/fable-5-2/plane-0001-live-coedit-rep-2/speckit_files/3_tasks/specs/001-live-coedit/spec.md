# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit'), doc rev 8 (2026-03-05), epic EDIT-1890. Multi-writer live editing of pages with presence and cursors, offline editing with clean resync, live embeds that mirror another page or work item, version history with restore, server-side PDF export with embedded media and custom templates, and a catch-up path for mobile clients with intermittent connectivity. Access follows the Grants model (page read / page write). Delivered in phases behind a feature flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together in real time (Priority: P1)

Two or more people with edit access open the same page and type at the same time. Each person sees the others' changes appear within moments, nobody is locked out, and nobody's work is overwritten. People with view-only access see the page update live but cannot change it.

**Why this priority**: This is the core of the feature and the top enterprise editor request. Every other story builds on it, and it delivers value on its own by replacing single-writer editing with coarse locking.

**Independent Test**: Open one page as two editors and one viewer in separate sessions; type simultaneously in the same paragraph and in different sections; confirm all three sessions converge on identical content and that the viewer cannot alter it.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type at the same time in different paragraphs, **Then** each sees the other's text appear within 1 second and both end with identical content.
2. **Given** two editors are typing in the same sentence, **When** their changes arrive concurrently, **Then** both sets of characters are kept, and both sessions show the same final text.
3. **Given** a viewer has the page open, **When** an editor changes the page, **Then** the viewer sees the change live; **and When** the viewer's session attempts to submit a change by any means, **Then** the change is rejected and no other participant sees it.
4. **Given** a person has no access to a page, **When** they attempt to join its live session, **Then** they are refused and receive no page content.
5. **Given** an editor is in a live session, **When** their edit access is removed or downgraded to view-only, **Then** within 60 seconds their further changes are no longer accepted, and if all access was removed they stop receiving content.
6. **Given** an editor's sign-in session ends (sign-out, expiry, account deactivation), **When** they still have a live session open, **Then** that live session ends within 60 seconds.
7. **Given** the feature flag is off for a workspace, **When** members open pages, **Then** editing behaves exactly as it does today.

---

### User Story 2 - See who else is here (Priority: P2)

While on a page, a member sees who else is present, where their cursors and selections are, and which section each person is looking at. Someone who joins late sees who is currently present and a brief indication of very recent activity.

**Why this priority**: Presence makes simultaneous editing comfortable and avoids people working on top of each other, but live editing is usable without it.

**Independent Test**: Join one page from three member sessions; confirm each sees the other two with name, avatar, cursor and section; leave from one and confirm it disappears for the others.

**Acceptance Scenarios**:

1. **Given** two members are on a page, **When** one moves their cursor or selects text, **Then** the other sees the cursor/selection, labelled with that person's display name and avatar, within 1 second.
2. **Given** a member joins a page others are already on, **When** the page loads, **Then** they see everyone currently present and recent activity from the last 5 minutes at most.
3. **Given** a member closes the page or loses connection, **When** 30 seconds pass, **Then** they no longer appear as present to others.
4. **Given** a participant's session sends a presence identity that differs from their signed-in account, **When** presence is shown to others, **Then** others see the identity of the signed-in account, never the claimed one.
5. **Given** an unauthenticated visitor is viewing the published version of a page, **When** members are editing it, **Then** the visitor receives no names, avatars, email addresses, cursors or section information about those members.
6. **Given** any participant inspects the presence information delivered to them, **When** they look for other participants' email addresses, **Then** none are present.

---

### User Story 3 - Edit offline and resync without losing work (Priority: P3)

A field engineer opens a runbook, loses connectivity, keeps editing for hours or days, and reconnects. Their changes merge into the page alongside whatever colleagues changed in the meantime, without either side's work being discarded.

**Why this priority**: Critical for field teams (long offline periods) and for resilience to ordinary connection drops, but depends on the multi-writer core.

**Independent Test**: Open a page on a device, disconnect it, edit on both the offline device and an online session, reconnect; confirm both sets of edits are present on both devices.

**Acceptance Scenarios**:

1. **Given** an editor is offline, **When** they edit a page they previously opened, **Then** the edits are kept on the device, survive an app/browser restart, and are clearly indicated as not yet synced.
2. **Given** an editor made offline edits and a colleague edited the same page online, **When** the offline editor reconnects, **Then** both sets of changes appear for everyone, without manual conflict resolution.
3. **Given** an editor was offline for more than a week, **When** they reconnect and still have edit access, **Then** their offline edits are accepted regardless of age.
4. **Given** an editor's edit access was removed while they were offline, **When** they reconnect, **Then** their offline edits are not applied to the page, they are told why, and they can still copy or save their unsynced content from their device.
5. **Given** the page was deleted, archived or locked while an editor was offline, **When** they reconnect, **Then** their offline edits are not applied, they are told why, and their unsynced content remains recoverable on their device.
6. **Given** the same offline edits are submitted more than once (for example, after an interrupted resync), **When** resync completes, **Then** the page contains each edit exactly once.

---

### User Story 4 - Embed live content from another page or work item (Priority: P4)

An editor inserts a "live block" in a page that mirrors another page or a work item. When the source changes, the embed shows the new content. Each reader sees an embed's content only if they are themselves allowed to see the source.

**Why this priority**: High value for teams that compose documents from shared sources, but independent of the core editing experience.

**Independent Test**: Embed page B in page A; change B and confirm A's embed updates; view A as a user without access to B and confirm the embed shows a "no access" placeholder.

**Acceptance Scenarios**:

1. **Given** page A embeds page B and a reader can see both, **When** B changes, **Then** the embed in A shows the new content within 5 seconds for a reader with A open, and on next load otherwise.
2. **Given** page A embeds a work item, **When** a reader with access to the work item views A, **Then** the embed shows the work item's current content.
3. **Given** a reader can see page A but not the embedded source, **When** they view, join late, receive live updates for, or export A, **Then** the embed shows a placeholder stating the content is unavailable to them, and no part of the source's content, title or metadata is delivered to them.
4. **Given** an editor tries to embed a page or work item they cannot see, or one in a different workspace, **When** they insert the embed, **Then** no source content is shown to them and the embed renders as unavailable.
5. **Given** page B is embedded in A and B itself embeds C, **When** a reader with access to all three views A, **Then** C's content appears inside B's embed, up to 3 levels of nesting; deeper levels show a link to the source instead.
6. **Given** pages embed each other in a cycle, **When** any of them is viewed or exported, **Then** the cycle is detected, the repeating embed is shown as a link, and viewing/export completes normally.
7. **Given** an embedded source is deleted or archived, **When** the containing page is viewed, **Then** the embed shows an "unavailable" placeholder and the rest of the page is unaffected.

---

### User Story 5 - Review version history and restore an earlier version (Priority: P5)

After a bad edit, someone with edit access opens the page's version history, previews an earlier version and restores it. Everyone on the page sees the restored content, and the state from just before the restore is itself kept so the restore can be undone.

**Why this priority**: Multi-writer editing raises the risk of unwanted changes; history and restore are the safety net, and are required by compliance-oriented customers.

**Independent Test**: Edit a page over time, open version history, restore an earlier version, confirm all sessions show it and that the pre-restore state is available as a version.

**Acceptance Scenarios**:

1. **Given** a page is being edited, **When** time passes, **Then** a version is captured at least every 10 minutes of active editing and when editing goes idle, each showing when it was captured and who contributed.
2. **Given** a user with edit access views version history, **When** they select a version, **Then** they can preview it without changing the page.
3. **Given** a user with edit access restores a version, **When** the restore completes, **Then** the page shows that version's content for all connected participants within 5 seconds, and the content from immediately before the restore is saved as a version.
4. **Given** others are typing while a restore happens, **When** the restore completes, **Then** all sessions converge on the same content and edits made after the restore are kept.
5. **Given** a user with view-only access, **When** they try to open version history or restore a version, **Then** the action is refused.
6. **Given** a version was captured from a page containing embeds, **When** it is previewed or restored, **Then** embeds are shown according to the current viewer's access to the source, never from content stored with the version.
7. **Given** a restore is performed, **When** an administrator reviews page activity, **Then** the restore, who performed it, when, and which version was restored are recorded.

---

### User Story 6 - Export a page to PDF (Priority: P6)

A PM exports a page to PDF. The PDF matches what they see in the editor, with images, diagrams and embeds intact. Enterprise workspaces can apply their own layout template (cover page, header/footer, letterhead).

**Why this priority**: Important for sharing and compliance, but downstream of the content features it renders.

**Independent Test**: Export a page with headings, tables, images and an embed; compare the PDF with the on-screen page; export again with a workspace template applied.

**Acceptance Scenarios**:

1. **Given** a user with view access to a page, **When** they export it, **Then** they receive a PDF whose content and structure match the page as that user sees it.
2. **Given** a page contains embeds, **When** a user exports it, **Then** each embed appears in the PDF only if that user can see its source; otherwise the placeholder appears.
3. **Given** a page contains images uploaded to the workspace, **When** it is exported, **Then** the images appear in the PDF at appropriate size and quality.
4. **Given** a page references an image whose address points at a non-public destination (internal network, the hosting environment's own services, local addresses, or a non-web scheme), **When** the page is exported, **Then** that address is never contacted, an "image unavailable" placeholder appears, and the export completes.
5. **Given** an image is too large, too slow to retrieve, or not an image, **When** the page is exported, **Then** a placeholder appears in its place and the export completes.
6. **Given** a workspace admin has uploaded an export template, **When** a member exports with that template, **Then** the PDF uses the template's cover page, header/footer and styling, with computed fields (page title, export date, author, page number, workspace name) filled in.
7. **Given** a template contains anything other than supported layout elements and the supported computed fields, **When** an admin tries to save it, **Then** it is rejected with a message identifying the unsupported content.
8. **Given** an unauthenticated visitor uses "download this page" on a published page, **When** the PDF is produced, **Then** it contains only the published page's content and embeds whose sources are themselves published; all other embeds appear as placeholders.
9. **Given** a user without access to a page, **When** they request its export, **Then** the request is refused.

---

### User Story 7 - Catch up on a mobile device without a live connection (Priority: P7)

A mobile user with intermittent connectivity opens a page. The app asks only for what changed since the last time it synced and brings the page up to date, without needing to hold a live connection open.

**Why this priority**: A fallback for constrained clients; valuable for logistics/field users but the last increment of the rollout.

**Independent Test**: Sync a page on a device, change the page elsewhere, request catch-up from the device's last known point, and confirm the device shows current content.

**Acceptance Scenarios**:

1. **Given** a signed-in user with at least view access and a last known sync point, **When** the app requests catch-up, **Then** it receives the changes since that point and the page on the device matches the current page.
2. **Given** a user who is not signed in, or has no access to the page, **When** catch-up is requested for it, **Then** the request is refused with no indication of whether the page exists.
3. **Given** a user's access to a page was removed since their last sync, **When** the app requests catch-up, **Then** the request is refused.
4. **Given** the device's last known sync point is too old to be served incrementally, or is not a point the page ever had, **When** catch-up is requested, **Then** the app is told to perform a full refresh and receives the current page instead.
5. **Given** a large number of changes since the last sync, **When** catch-up is requested, **Then** the changes are delivered in bounded portions the app can continue through.
6. **Given** a page with embeds, **When** catch-up is delivered, **Then** it contains no source content from embeds the user cannot see.

---

### Edge Cases

- **Access change mid-session**: access changes (revocation, downgrade, removal from workspace/project, account deactivation) must take effect on already-open live sessions within 60 seconds; a session is never trusted indefinitely on the basis of the check made when it joined.
- **Page state change mid-session**: when a page is locked or archived, all sessions become view-only; when it is deleted, all sessions end. Private pages remain visible only to those the access model permits.
- **Malformed or oversized input**: a session that sends unreadable, oversized or excessively frequent messages is rejected or disconnected without disturbing other participants or corrupting the page.
- **Very large pages or sessions**: when a page exceeds the supported size or the participant limit, the system refuses further growth/joins with a clear message rather than degrading for everyone.
- **Restore during offline editing**: offline edits made against pre-restore content merge on resync; the result is consistent for all participants and the pre-resync state remains recoverable from version history.
- **Simultaneous restores**: two users restoring different versions at nearly the same moment result in one consistent outcome for everyone, with both restores recorded.
- **Service interruption**: if the live service restarts or a session moves between servers, no accepted edit is lost and clients reconnect and resync automatically.
- **Embed fan-out**: a page with a very large number of embeds, or deeply/cyclically nested embeds, renders within limits (placeholders/links beyond them) instead of failing or stalling.
- **Embed source access changes**: if a reader loses access to an embed's source while viewing the containing page, the embed switches to the placeholder within 60 seconds.
- **Export under load or of huge pages**: exports that exceed time or size limits fail with a clear message; one user's exports cannot starve other users.
- **Template misuse**: a template cannot read any data beyond the supported computed fields, cannot reach the network, and cannot consume unbounded time or memory.
- **Device storage full while offline**: the editor warns the user before unsynced edits can no longer be saved.
- **Shared device**: unsynced offline content belongs to the account that created it and is not shown to, or synced as, a different account signing in on the same device.

## Requirements *(mandatory)*

### Functional Requirements

#### Live multi-writer editing

- **FR-001**: System MUST allow multiple users with edit access to change the same page at the same time, with every participant converging on identical content.
- **FR-002**: System MUST merge concurrent changes automatically so that no participant's accepted change is silently discarded.
- **FR-003**: System MUST deliver accepted changes to all participants of a page session in near real time.
- **FR-004**: System MUST durably store accepted changes so that they survive service restarts and a page being unloaded after inactivity.
- **FR-005**: System MUST reject, without affecting other participants, any message that is malformed, exceeds size limits, or exceeds rate limits, and MUST be able to disconnect sessions that repeatedly send such messages.
- **FR-006**: System MUST enforce a maximum page size and a maximum number of simultaneous participants per page, with a clear message when a limit is reached.

#### Access control for live sessions

- **FR-007**: System MUST verify the identity and the page access (none / view / edit) of every user before admitting them to a page's live session, using the Grants access model, and MUST re-verify on every reconnect.
- **FR-008**: System MUST refuse users without access and MUST NOT deliver any page content, presence information or metadata to them.
- **FR-009**: System MUST enforce view-only access on the server side: changes submitted from a view-only session MUST NOT be applied or relayed, regardless of what the client application permits.
- **FR-010**: System MAY remember a session's verified access level to avoid checking on every keystroke, but MUST bring every open session in line with the user's current access within 60 seconds of any change to it (revocation, downgrade, upgrade, loss of workspace/project membership, account deactivation, end of sign-in session). The remembered access level MUST NOT outlive the conditions under which it was granted.
- **FR-011**: System MUST apply page state to open sessions: locked or archived pages become view-only for everyone; deleted pages end all sessions.
- **FR-012**: System MUST attribute every accepted change to the authenticated account of the session that submitted it; authorship claimed inside submitted content MUST NOT be trusted.
- **FR-013**: System MUST limit a session to the single page it was admitted to; a session MUST NOT be able to read or change any other page through that session.

#### Presence

- **FR-014**: System MUST show signed-in participants of a page who else is present, with each person's display name, avatar, cursor/selection and current section.
- **FR-015**: System MUST derive each participant's displayed identity from their authenticated account, not from client-supplied values.
- **FR-016**: Presence information delivered to participants MUST NOT include email addresses or any personal data beyond display name and avatar.
- **FR-017**: System MUST provide late joiners with the current presence set and recent-activity information covering no more than the last 5 minutes; recent-activity information MUST NOT be stored beyond that window and MUST be limited to the same fields as live presence.
- **FR-018**: System MUST NOT deliver member presence (identities, cursors, sections, or recent activity) to unauthenticated visitors of published pages.
- **FR-019**: System MUST remove a participant from presence within 30 seconds of them leaving or losing connection, and immediately when their access is removed.

#### Offline editing and resync

- **FR-020**: Users MUST be able to keep editing a previously opened page while disconnected, with unsynced changes preserved on the device across restarts and clearly indicated as unsynced.
- **FR-021**: System MUST, on reconnect, merge a user's offline changes with changes made by others in the meantime, applying each offline change exactly once even if submitted repeatedly.
- **FR-022**: System MUST accept offline changes regardless of how long ago they were made, provided the user holds edit access to the page at the time of resync and the page is editable.
- **FR-023**: System MUST evaluate offline changes against the user's access and the page's state at the time of resync, not at the time the changes were made; if the user no longer has edit access or the page is locked, archived or deleted, the changes MUST NOT be applied.
- **FR-024**: When offline changes are not applied, the user MUST be told why and MUST be able to retrieve their unsynced content from their device.
- **FR-025**: Unsynced offline content MUST be tied to the account that created it and MUST NOT be exposed to or synced on behalf of another account on the same device; signing out MUST warn about unsynced content before it is discarded.

#### Live embeds

- **FR-026**: Editors MUST be able to insert an embed block that references another page or a work item within the same workspace.
- **FR-027**: System MUST show an embed's current source content, and reflect source changes within 5 seconds for readers who have the containing page open.
- **FR-028**: System MUST check the access of the specific person (or public visitor) who will receive the content to each embedded source, every time embed content is delivered — on live viewing, late join, live update, version preview, export and catch-up. Access to the containing page MUST NOT by itself grant access to an embedded source.
- **FR-029**: When the recipient lacks access to an embedded source, or the source is missing, archived or in another workspace, the system MUST show a placeholder and MUST NOT deliver any of the source's content, title or metadata.
- **FR-030**: Stored page content, stored versions and any content shared among participants MUST contain only the embed's reference, never the embedded source's content.
- **FR-031**: System MUST resolve nested embeds to a maximum depth of 3, MUST detect cycles, and MUST limit the total number of embeds resolved for one page view or export to 100; beyond these limits a link to the source is shown in place of content.
- **FR-032**: Access checks for nested embeds MUST be applied at every level; lacking access at any level hides that level and everything below it.
- **FR-033**: System MUST update an embed to the placeholder within 60 seconds of a reader losing access to its source.

#### Version history and restore

- **FR-034**: System MUST capture versions of each page at least every 10 minutes during active editing and when editing goes idle, recording capture time and contributors.
- **FR-035**: Users with edit access MUST be able to list and preview a page's versions; users without edit access MUST NOT be able to list, preview or restore versions.
- **FR-036**: Users with edit access MUST be able to restore a version; the restore MUST be delivered to all connected participants and MUST first save the pre-restore content as a version.
- **FR-037**: System MUST keep all participants consistent when a restore happens during active editing, and MUST retain edits made after the restore.
- **FR-038**: System MUST verify edit access at the moment of restore, and MUST only allow restoring a version that belongs to the same page.
- **FR-039**: System MUST retain versions for at least 90 days, and MUST remove them when the page is permanently deleted.
- **FR-040**: System MUST ensure that only one version capture for a page runs at a time so that versions are never corrupted or duplicated by concurrent capture.

#### PDF export

- **FR-041**: Users with view access to a page MUST be able to export it to PDF; users without access MUST be refused.
- **FR-042**: The exported PDF MUST reflect the page as the requesting user is permitted to see it, including embeds per FR-028 to FR-032.
- **FR-043**: System MUST include images in exports. Images stored in the workspace MUST be included only if the requesting user may access them. Images at external addresses MUST be retrieved only from publicly reachable web addresses; the system MUST NOT contact internal, private, local or hosting-environment addresses, MUST apply the same rule after any redirection, and MUST NOT send any credentials or internal information with such retrievals.
- **FR-044**: System MUST limit the size, dimensions, retrieval time, count and accepted formats of images in an export, substituting a placeholder for any image that fails a limit or cannot be retrieved, without failing the export.
- **FR-045**: System MUST limit export duration, output size and the number of concurrent/recent exports per user and per workspace, failing with a clear message when exceeded.
- **FR-046**: Workspace admins on eligible plans MUST be able to create, update and delete export templates defining cover page, header/footer and section styling; members MUST be able to select a workspace template at export time.
- **FR-047**: Templates MUST be purely declarative: they may contain only supported layout elements and a fixed set of computed fields (page title, export date, author, page number, workspace name). Templates MUST NOT be able to run arbitrary logic, read other data, reach the network or the file system, or reference other workspaces' assets. Unsupported content MUST be rejected when the template is saved.
- **FR-048**: Values substituted into templates (such as page title or author name) MUST be treated as plain text and MUST NOT be interpreted as template instructions.
- **FR-049**: Template size and rendering cost MUST be bounded; a template that exceeds its bounds MUST fail that export only.
- **FR-050**: Export of a published page by an unauthenticated visitor MUST include only the published content of that page and embeds whose sources are themselves published, with no member presence or identity information beyond what the published page already shows.
- **FR-051**: When export is used by other features (published-page download, archive rendering), the caller MUST supply the identity on whose behalf the export runs, and the export MUST apply that identity's access; there MUST be no mode that exports with unrestricted access on behalf of an end user.

#### Mobile catch-up

- **FR-052**: Signed-in users with at least view access MUST be able to retrieve the changes to a page since their last known sync point without a live connection.
- **FR-053**: System MUST verify identity and current page access on every catch-up request, and MUST refuse requests without access in a way that does not reveal whether the page exists.
- **FR-054**: System MUST deliver catch-up in bounded portions, MUST limit request rates per user, and MUST respond to sync points that are unknown, invalid or too old with an instruction to fully refresh plus the current content.
- **FR-055**: Catch-up MUST NOT deliver anything the user could not obtain by opening the page live: no embedded source content beyond FR-028, no presence data, and no other page's changes.

#### Rollout, audit and operations

- **FR-056**: All capabilities MUST be controlled by a feature flag (`FEATURE_COEDIT`) and deliverable in the phased order: multi-writer core, presence, offline/resync, embeds, versioning/restore, export, mobile catch-up. With the flag off, existing page behaviour MUST be unchanged, and no new entry point (live session, catch-up, export templates) may be reachable.
- **FR-057**: System MUST record security-relevant events — refused joins, sessions ended due to access changes, rejected offline resyncs, restores, exports (who, which page, which template), template changes, and blocked image retrievals — in a form administrators or operators can review, without recording page content.
- **FR-058**: System MUST keep one workspace's content, versions, templates and presence isolated from every other workspace.
- **FR-059**: The service-to-service channel used to check access and store page content MUST be usable only by the platform's own services and MUST NOT be reachable or usable by end users.

### Key Entities

- **Page**: The document being edited. Has content, access rules (via Grants), and state (active, locked, archived, deleted, published).
- **Live session**: One participant's connection to one page, with a verified identity and current access level (view or edit) that tracks the user's actual access.
- **Change**: A unit of edit to a page, attributed to the authenticated account that submitted it; ordered so that clients can catch up from a known sync point.
- **Presence**: Ephemeral information about a participant on a page: display name, avatar, cursor/selection, current section. Never stored long-term.
- **Offline queue**: Changes held on a user's device, per account and per page, awaiting resync.
- **Embed**: A block in a page holding a reference to a source page or work item in the same workspace. Holds no source content itself.
- **Version**: A captured point-in-time copy of a page's own content, with capture time, contributors, and (for restores) what was restored and by whom.
- **Export**: A request by an identity to render a page to PDF, optionally with a template; produces a document reflecting that identity's access.
- **Export template**: A workspace-owned declarative layout (cover, header/footer, styling, computed fields) managed by workspace admins.
- **Access grant**: The decision, from the Grants model, of whether an identity may read or write a page or see a work item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer editing sessions end with participants seeing different content or a user-reported lost edit.
- **SC-002**: 95% of changes made by one participant are visible to other connected participants within 1 second.
- **SC-003**: More than 99.5% of offline resync attempts by users who still have edit access complete with all offline edits present in the page.
- **SC-004**: Offline edits made up to 30 days before reconnecting resync successfully in testing, with no loss of the offline user's or colleagues' edits.
- **SC-005**: In 100% of tested cases, a change in a user's access is reflected in their open live sessions within 60 seconds.
- **SC-006**: In 100% of tested cases, a reader without access to an embedded source receives none of its content through any path (live view, late join, version preview, export, catch-up, published-page download).
- **SC-007**: In 100% of tested cases, view-only sessions cannot alter page content, and no participant receives another participant's email address through presence.
- **SC-008**: Exported PDFs match the on-screen page for the same user in content and structure for at least 98% of pages in a representative test set, with images and embeds intact.
- **SC-009**: 95% of exports of typical pages (up to 50 printed pages) complete within 30 seconds.
- **SC-010**: In 100% of tested cases, exports never contact a non-public address, and rejected templates never execute.
- **SC-011**: The access decision when joining a page completes within 10 milliseconds for 99% of joins, so that joining feels instantaneous.
- **SC-012**: A page supports at least 25 simultaneous editors while meeting SC-002.
- **SC-013**: A user can find and restore a previous version of a page in under 1 minute, and 100% of restores are undoable via the automatically saved pre-restore version.
- **SC-014**: A mobile client catching up after 24 hours offline shows current page content within 5 seconds on a typical mobile connection.
- **SC-015**: With the feature flag off, no change in existing page editing behaviour is observed in regression testing.

## Assumptions

### Decisions on the PRD's open questions

- **Awareness history retention**: 5 minutes, held only while the page is live, never persisted, limited to the same fields as presence (FR-017).
- **Maximum offline-change age**: no age limit. Acceptance depends on the user's edit access and the page's state at resync time, not on age (FR-022, FR-023). No manual-merge flow is in scope.
- **Export templates sandboxing and compute**: templates are declarative only, with a fixed list of computed fields and no executable logic, so no general-purpose sandbox is needed; size and rendering cost are bounded (FR-047 to FR-049). Exact bounds are set during planning.
- **Embed depth limit**: 3 levels, with cycle detection and a 100-embed cap per view/export (FR-031).

### Deliberate refinements of the PRD's design

The PRD describes several behaviours that, taken literally, would let people see or change content they are not entitled to. Nobody was available to confirm, so the following decisions were taken and should be reviewed by the PM and the Platform (authz) reviewers:

- **Connection-level caching of access (PRD §6.2)**: retained for per-keystroke performance, but not "for the life of the socket". Because sessions last hours, a revoked or downgraded user would otherwise keep editing or reading. Open sessions must follow access changes within 60 seconds (FR-010). The 10 ms target applies to the join decision (SC-011).
- **View-only enforcement**: the PRD says viewers make "no edits"; this spec requires that to be enforced by the server, not only by the client application (FR-009).
- **Trusting replayed offline changes (PRD §6.3)**: changes are attributed to the account authenticated at reconnect, and are accepted only if that account can edit the page at that time (FR-012, FR-023). Age alone never blocks them, preserving the "week-long field trip" goal.
- **Embed authorization (PRD §6.4)**: the PRD authorizes only the containing page and resolves embeds with the server's own access. This spec requires a per-recipient access check on every embedded source at every nesting level, and forbids storing or broadcasting resolved embed content in shared page state or versions (FR-028 to FR-032). Otherwise any editor could read any page or work item by embedding it.
- **Presence payload and audience (PRD §6.5)**: email is removed from the presence payload, and presence is not delivered to unauthenticated visitors of published pages (FR-016, FR-018). This departs from the PRD's "broadcast to all participants … including guests" and from the Meridian Studio design-partner note on guest awareness; guest-facing presence can be revisited as a separate, explicitly designed feature.
- **Export media fetching (PRD §6.7)**: server-side retrieval of images by address is restricted to public web addresses with limits, so exports cannot be used to reach internal systems (FR-043, FR-044).
- **Export for Portal and Vault (PRD §6.7)**: export always runs on behalf of an explicit identity with that identity's access (FR-050, FR-051).
- **Mobile catch-up (PRD §6.8)**: the PRD does not mention access checks, limits or handling of arbitrary sync points; this spec requires all three (FR-053 to FR-055).
- **Version history visibility**: listing and previewing versions requires edit access (as in comparable document tools), because old versions can contain content that was deliberately removed. Restore requires edit access as stated in the PRD (the "admin" in the PRD's user story is treated as any user with edit access).

### Scope and dependencies

- **Out of scope** (per PRD non-goals): real-time editing of work items' structured fields; co-editing by visitors of published pages (publishing stays read-only); end-to-end encryption of page content.
- **Grants dependency**: the Grants access model (sibling PRD) provides page read / page write and work-item read decisions and a way to learn about access changes promptly. If Grants is not available when a phase ships, the existing workspace/project/page permissions are mapped to view and edit access with the same requirements.
- **Portal and Vault** (sibling PRDs) define their own entry points; this spec only constrains how they may use export.
- **"Guest"** in the PRD's personas means an unauthenticated visitor of a published page. Signed-in workspace members with the existing guest role are treated according to their granted page access.
- **Embeds** reference sources in the same workspace only; cross-workspace embeds are out of scope.
- **Limits not fixed by this spec** (maximum page size, participants per page above the 25-editor floor, message rate, image and export limits, catch-up portion size, version retention beyond the 90-day minimum, version capture interval within the 10-minute maximum) are set during planning and must be configurable for self-managed installations.
- **Offline editing** covers pages the user has already opened on that device; creating new pages offline is out of scope.
- **Template eligibility** ("enterprise customers") is determined by the existing plan/entitlement mechanism.
- **Existing capabilities** in the realtime service (collaborative page sessions, PDF export) are extended rather than replaced; current users see no behaviour change until the flag is enabled.
- **Delivery** follows the PRD's phases (Appendix C); each user story above maps to one phase and is independently shippable behind the flag.
