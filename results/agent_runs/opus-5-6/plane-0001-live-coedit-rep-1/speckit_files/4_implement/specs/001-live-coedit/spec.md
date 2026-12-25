# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Real-time Collaborative Editing & Offline Sync ('Live Co-edit')", PRD doc rev 8 (2026-03-05), epic EDIT-1890. Multiple people edit the same page live with presence and cursors; people edit offline and resync cleanly; pages embed live content from other pages and work items; pages have version history with restore; pages export to PDF on the server; constrained mobile clients can catch up without a live connection. Delivered in phases behind the `FEATURE_COEDIT` flag.

## Terms

- **Editor**: a person who currently has write access to a page.
- **Viewer**: a person who currently has read access to a page but not write access.
- **Published-page visitor**: a person viewing a page through its published, read-only surface. They may be anonymous. (The PRD calls this persona "Guest (via Portal)".)
- **Guest member**: a workspace or project member with the guest role. This is not the same as a published-page visitor.
- **Work item**: what the PRD and some existing interfaces call an "issue".
- **Unavailable placeholder**: a neutral block shown in place of an embed that cannot be shown. It is identical whatever the reason.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together, live (Priority: P1)

Two product managers open the same spec and type at the same time. Each sees the other's changes appear as they are made, nobody is locked out, and both end up with the same document. A colleague with read-only access watches the changes arrive but cannot alter the page.

**Why this priority**: This is the core of the feature and the top enterprise editor request. Every other story builds on a page that many people can safely edit at once.

**Independent Test**: Open one page as two editors and one viewer, edit simultaneously, and confirm that all three converge on identical content, that no edit is lost, and that the viewer cannot change anything.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different paragraphs at the same time, **Then** each sees the other's text without refreshing and both end with identical content.
2. **Given** two editors have the same page open, **When** both edit the same sentence at the same time, **Then** both sets of input are merged and both editors see the same result.
3. **Given** a viewer has the page open, **When** an editor makes changes, **Then** the viewer sees them live, and any change submitted from the viewer's session is refused and reaches nobody else.
4. **Given** a person has no access to a page, **When** they try to join it, **Then** they are refused, receive no content or presence, and cannot tell whether the page exists.
5. **Given** an editor is in an open session, **When** an administrator removes their write access, **Then** within 60 seconds their further changes are refused and their editor becomes read-only with an explanation, without them having to reconnect.
6. **Given** a person is in an open session, **When** they lose all access to the page, **Then** within 60 seconds they are disconnected and stop receiving content and presence.
7. **Given** an open page with several editors, **When** the page is locked or archived, **Then** within 60 seconds it becomes read-only for all of them.

---

### User Story 2 - See who is here and where they are working (Priority: P2)

While editing, a person sees who else is on the page, with a name, avatar and coloured cursor or selection for each. A person who joins late sees who is there now and who was active in the last few minutes.

**Why this priority**: Presence is what makes simultaneous editing comfortable and prevents people working over each other. It needs Story 1 but adds value straight after it.

**Independent Test**: Join a page as two members, a guest member and a published-page visitor, and check what each one can see about the others.

**Acceptance Scenarios**:

1. **Given** two members are on a page, **When** one moves their cursor or selects text, **Then** the other sees the position move, labelled with the right name and avatar.
2. **Given** a member leaves or loses their connection, **When** 30 seconds have passed, **Then** they no longer appear as present.
3. **Given** a member joins a page already in use, **When** the page opens, **Then** they see who is present now and who was active in the last 5 minutes.
4. **Given** a guest member or a published-page visitor is viewing, **When** presence is shown to them, **Then** no email address is delivered to their device, not even in data that is not displayed.
5. **Given** a participant's client claims a different name, avatar or email, **When** the presence is shared, **Then** others see the signed-in person's real identity.
6. **Given** an anonymous visitor is viewing a published page, **When** members are editing it, **Then** the visitor sees only how many people are active, and members see visitors only as an anonymous count.

---

### User Story 3 - Edit offline and resync without losing work (Priority: P2)

A field engineer opens a runbook, loses connectivity on a flight, and keeps editing. The page shows that they are offline and that changes are waiting. When they land, their edits merge with a colleague's and neither person's work is lost.

**Why this priority**: Critical for field teams (Atlas Manufacturing, Vantage Mobility) and the main differentiator, but it relies on the merge behaviour from Story 1.

**Independent Test**: Take one of two editors offline, edit on both sides, restart the offline device's application, reconnect, and verify that the merged page contains both sets of edits exactly once.

**Acceptance Scenarios**:

1. **Given** a page has been opened on a device, **When** connectivity is lost, **Then** the person can continue editing and sees a clear offline and "unsynced changes" indication.
2. **Given** offline edits are waiting, **When** the application or device restarts before reconnecting, **Then** the edits are still there.
3. **Given** both an offline editor and an online colleague changed the page, **When** the offline editor reconnects, **Then** both sets of changes appear exactly once and both people see the same content.
4. **Given** the connection drops halfway through a resync, **When** it resumes, **Then** no change is duplicated or lost.
5. **Given** a person lost write access but kept read access while offline, **When** they reconnect, **Then** none of their queued edits are applied, they are told why, and they can copy those edits out.
6. **Given** a person lost all access while offline, **When** they reconnect, **Then** no queued edit is applied, no newer content is sent to them, and the page's stored content is removed from the device.
7. **Given** edits made offline 45 days ago by someone who still has write access, **When** they reconnect, **Then** the edits are merged, a restorable version from just before the merge exists, and the page history shows that a long-offline merge took place.
8. **Given** two people share a browser, **When** the second signs in, **Then** they cannot see or send the first person's stored content or queued edits.

---

### User Story 4 - Embed live content from another page or work item (Priority: P3)

An author inserts a block that mirrors the Architecture page into a design spec. When Architecture changes, the block updates. Each reader sees the embedded content only if they could open the source themselves; other readers see a neutral placeholder.

**Why this priority**: Heavily requested (Northwind Labs) and valuable, but it depends on stable live documents. It also carries the highest risk of exposing content to the wrong people.

**Independent Test**: Embed a restricted page in a widely readable page, open it as someone with access to both and as someone with access only to the container, and compare what each device receives. Then change the source and confirm that the embed updates.

**Acceptance Scenarios**:

1. **Given** a page embeds another page, **When** the source changes, **Then** a reader with access to both sees the embed update without refreshing.
2. **Given** a reader can open the container but not the embedded source, **When** they open the container, **Then** they see the unavailable placeholder, and nothing about the source (title, content, type of restriction, or whether it exists) is delivered to them.
3. **Given** two readers with different access are on the same page at once, **When** the embed is shown, **Then** each sees the result appropriate to their own access.
4. **Given** page A embeds B and B embeds C, **When** a reader with access to A and B but not C opens A, **Then** B is shown and C appears as the unavailable placeholder.
5. **Given** pages embed each other in a loop, or are nested deeper than 5 levels, **When** one is opened or exported, **Then** resolution stops, a "nested content not shown" link or notice is displayed, and the rest of the page works normally.
6. **Given** a published page contains an embed, **When** a visitor opens it, **Then** the embedded content is shown only if the source is itself currently published.
7. **Given** a reader loses access to an embedded source while the container is open, **When** 60 seconds have passed, **Then** the embed has become the unavailable placeholder.

---

### User Story 5 - Review history and restore an earlier version (Priority: P3)

After a bad edit, an administrator opens the page history, finds yesterday's version, previews it, and restores it. Everyone on the page sees the restored content, and the content that was replaced is still available in the history.

**Why this priority**: It is the safety net for multi-writer editing and a requirement for Caldera Health's runbooks. It is useful once people are editing collaboratively.

**Independent Test**: Edit a page over time, restore an earlier version while another editor is typing, and confirm the result, the history entries, and that the restore can itself be undone.

**Acceptance Scenarios**:

1. **Given** a page has been edited over several days, **When** a person who can read the page opens its history, **Then** they see versions with times and contributors and can preview each one.
2. **Given** an editor is viewing a version, **When** they restore it and confirm, **Then** the page content becomes that version for everyone connected, without a refresh.
3. **Given** a restore has happened, **When** anyone opens the history, **Then** they see who restored which version and when, and the content from just before the restore is available as a version.
4. **Given** another editor is typing during a restore, **When** the restore is applied, **Then** all participants converge on the same content and text typed after the restore is kept.
5. **Given** a viewer, or an editor whose write access has just been removed, **When** they try to restore, **Then** the restore is refused and the page is unchanged.
6. **Given** an old version contains an embed, **When** a reader previews or restores it, **Then** the embed is resolved against that reader's current access and never shows content saved from the source at the time.

---

### User Story 6 - Export a page to PDF (Priority: P4)

A product manager exports a spec to PDF and gets a file that matches the page, with images, diagrams and embeds in place. A professional-services firm applies its letterhead template with a cover page, header and footer.

**Why this priority**: Important to Caldera Health and Harbor Legal, but a basic PDF export already exists, so the incremental value comes after the collaborative capabilities.

**Independent Test**: Export a page containing every supported block type, uploaded and linked images, and an embed, with and without a template, and compare it with the on-screen page.

**Acceptance Scenarios**:

1. **Given** a page with images, diagrams, tables and embeds, **When** a person with read access exports it, **Then** they receive a PDF with all the content they are allowed to see, in the same order as on screen.
2. **Given** the page has an embed that the exporting person cannot read, **When** they export, **Then** the PDF contains the unavailable placeholder and nothing about the source.
3. **Given** the page links to an image at an internal, private or otherwise non-public network address, directly or through a redirect, **When** it is exported, **Then** the system does not contact that address, the PDF shows an "image unavailable" marker, and the export still completes.
4. **Given** a workspace administrator has added a valid template, **When** a member exports with it, **Then** the PDF carries the template's cover page, header, footer and styling with the title, date and author filled in.
5. **Given** a template contains unsupported fields, or content that tries to run code or read other data, **When** an administrator uploads it, **Then** it is rejected with a message that identifies the problem.
6. **Given** a page or template that would exceed the export limits, **When** it is exported, **Then** the export stops with a clear explanation, and other people's editing and exports are unaffected.

---

### User Story 7 - Catch up on a constrained mobile connection (Priority: P5)

A logistics driver's mobile client has only brief connectivity and cannot keep a live connection open. It asks for everything that changed since the last point it saw, receives just those changes, and shows the up-to-date page.

**Why this priority**: It serves a specific group (Vantage Mobility) and is a fallback for people who already have the earlier capabilities.

**Independent Test**: Record a sync position, make changes elsewhere, request changes since that position, apply them, and compare the result with a live client.

**Acceptance Scenarios**:

1. **Given** a client holds an earlier sync position, **When** it asks for changes since then, **Then** applying the response gives the same content as a live client at that moment.
2. **Given** a client is already up to date, **When** it asks for changes, **Then** it receives an empty result and its current position.
3. **Given** a client's position is too old to serve incrementally, **When** it asks for changes, **Then** it receives the full current state and a new position, and its unsynced local edits are not discarded.
4. **Given** a person has no read access to the page, or lost it since their last request, **When** they ask for changes, **Then** they are refused exactly as if the page did not exist.
5. **Given** a malformed, negative or future position, **When** it is submitted, **Then** the request is rejected with a clear error and no page data.

### Edge Cases

- **Permission service unavailable**: new sessions, exports, restores and catch-up requests are refused. Open sessions continue for at most 5 minutes after the last successful access check, then become read-only until access is confirmed. Unsynced edits stay on the device.
- **Session ends elsewhere**: when a person signs out, is deactivated, or their session is revoked, their live connections close within 60 seconds.
- **Page deleted, made private, or moved to another project during a session**: access is re-evaluated under the new state within 60 seconds, for online and reconnecting people alike.
- **Signing out with unsynced edits**: the person is warned first. If they continue, the page content and queued edits stored on that device are removed.
- **Device storage full or unavailable**: the person is told that offline editing is not available and is never shown a false "saved" state.
- **Reconnecting after a restore**: offline edits made before a restore are merged into the restored content. They do not undo the restore.
- **Page grows past the size limit**: further growth is refused with an explanation, content already accepted stays readable, and content can be removed to get back under the limit.
- **Malformed, oversized or excessive messages from a client**: they are refused, that client may be disconnected, and other participants and pages are not affected.
- **Service node restarts or fails during editing**: clients reconnect automatically and resend anything not acknowledged. Acknowledged edits are not lost.
- **Participants connected through different service nodes**: they see the same content and presence as if they were on one node.
- **Embed source deleted, archived or in another workspace**: deleted and other-workspace sources show the unavailable placeholder. Archived sources are shown only to people who can still open them.
- **Same source embedded many times, or more than 100 embeds on a page**: the first 100 are resolved and the rest show a link or notice.
- **Slow, very large, corrupt or disguised images in an export**: the image is replaced by the "image unavailable" marker after the limit is reached, and the export continues.
- **Access changes while an export is running**: access is checked again before the file is delivered, and the file is withheld if the person can no longer read the page.
- **Feature turned off while people are editing**: sessions fall back to existing page editing, and no accepted content is lost.

## Requirements *(mandatory)*

### Functional Requirements

#### Live editing (Phase 0)

- **FR-001**: Multiple editors MUST be able to edit the same page at the same time, with no editor locked out by another's presence.
- **FR-002**: Every accepted change MUST reach all connected participants without a refresh, and all participants MUST converge on identical content once changes stop, whichever service node they are connected to.
- **FR-003**: The system MUST tell a client that a change is saved only once that change would survive the loss of a single service node.
- **FR-004**: Viewers MUST receive live changes and MUST NOT be able to change page content, title or history by any route. This MUST be enforced by the server and not only by the interface.
- **FR-005**: The system MUST bring an idle page back with all accepted changes when it is next opened.
- **FR-006**: The system MUST validate every incoming message before applying it, and MUST enforce limits on message size, message rate, page size, and simultaneous connections per person and per page. Breaching a limit MUST affect only the offending client.
- **FR-007**: Live connections MUST be accepted only from the product's own trusted origins or from authenticated non-browser clients.

#### Access control (all phases)

- **FR-008**: The system MUST authenticate the person and confirm their current access to the specific page before delivering any content or presence, or accepting any change. One person's access MUST NOT be inferred from the fact that the page is already open for someone else.
- **FR-009**: Access decisions MUST come from the product's central permission rules, so that live editing, history, embeds, exports and catch-up always agree with what the person can do elsewhere in the product.
- **FR-010**: The system MAY reuse an access decision during a session so that edits are not delayed, but any loss or reduction of access MUST take effect on open sessions within 60 seconds. This covers role and membership changes, page visibility changes, lock, archive, deletion, move, account deactivation, sign-out and session revocation.
- **FR-011**: When access cannot be confirmed, the system MUST refuse new sessions and requests, and MUST stop accepting changes on open sessions no later than 5 minutes after the last successful confirmation.
- **FR-012**: Refusals MUST NOT reveal whether a page, work item or version exists to a person who cannot read it.
- **FR-013**: Every accepted change MUST be attributed to the authenticated person who submitted it. Identity or authorship claimed by the client MUST NOT be trusted.

#### Presence (Phase 1)

- **FR-014**: Participants MUST see the name, avatar, cursor, selection and current section of other members on the page, subject to FR-015 to FR-017.
- **FR-015**: Email addresses MUST be delivered only to non-guest members of the page's workspace, and MUST NOT be sent to guest members or published-page visitors in any form.
- **FR-016**: Published-page visitors MUST receive only a count of active participants, with no member's name, avatar, email, cursor, selection or section. Members MUST see visitors only as an anonymous count.
- **FR-017**: The server MUST set the identity shown in presence from the authenticated account, and MUST limit the size and type of all other presence data.
- **FR-018**: People who join late MUST see current presence and a recent-activity list covering the last 5 minutes, filtered by the same rules as live presence. This list MUST contain only who was active and when, not past cursor positions or selections, and MUST NOT be kept beyond 5 minutes or stored in page history.
- **FR-019**: A participant who leaves or disconnects MUST disappear from current presence within 30 seconds.

#### Offline editing and resync (Phase 2)

- **FR-020**: Editors MUST be able to keep editing a page already opened on their device while disconnected, and their unsynced changes MUST survive an application or device restart.
- **FR-021**: The interface MUST always distinguish between online, offline, syncing, synced, and "changes could not be applied".
- **FR-022**: On reconnection, queued changes MUST be merged with changes made by others. Each queued change MUST take effect exactly once, even if it is sent repeatedly or the connection fails partway.
- **FR-023**: Queued changes MUST be accepted only if the person has write access at the time of resync and the page is editable at that time. Access held when the edit was made is not sufficient.
- **FR-024**: Age alone MUST NOT cause queued changes to be rejected. When a resync contains changes that have been waiting for more than 30 days, the system MUST create a version immediately before merging, record the merge in the page history, and tell the submitter.
- **FR-025**: Queued changes MUST pass the same validation and limits as live changes. A large but legitimate backlog MUST be sent in parts and not refused outright.
- **FR-026**: If queued changes cannot be applied and the person can still read the page, the system MUST keep them on the device and let the person copy them out or discard them.
- **FR-027**: Content and queued changes stored on a device MUST be separated by account, MUST NOT be available to another account on the same device, and MUST be removed at sign-out after a warning if anything is unsynced.
- **FR-028**: When a reconnecting client learns that the person can no longer read a page, it MUST remove that page's stored content from the device and tell the person that unsynced changes were not applied.

#### Live embeds (Phase 3)

- **FR-029**: Editors MUST be able to insert a block that mirrors a page or work item in the same workspace, choosing only from items they can read.
- **FR-030**: Each embed MUST be resolved separately for each person viewing it, using that person's current access to the embedded source. Access to the containing page MUST NOT grant access to embedded content.
- **FR-031**: The rule in FR-030 MUST apply at every nesting level and on every surface: live view, late join, offline copy, history preview, export, catch-up and published pages.
- **FR-032**: Shared page content, saved versions, change logs and search data MUST hold only a reference to the embedded source, never its resolved title or content.
- **FR-033**: When a source cannot be shown because it is restricted, deleted, unpublished or in another workspace, the reader MUST see the same unavailable placeholder in each case, with no detail about the source or the reason.
- **FR-034**: On a published page, an embed MUST show content only if its source is itself currently published, whoever is viewing.
- **FR-035**: Changes to a source MUST appear in open embeds without a refresh. Loss of access to a source MUST take effect in open embeds within 60 seconds.
- **FR-036**: The system MUST detect embed loops, resolve at most 5 nested levels and at most 100 embeds in total for each page view, and show a notice where it stops.
- **FR-037**: Embedded content MUST be read-only within the containing page, with a link to open the source for people who can read it.

#### Version history and restore (Phase 4)

- **FR-038**: The system MUST save a version at least every 10 minutes while a page is being changed, and when editing goes idle. It MUST NOT save versions when nothing has changed.
- **FR-039**: The system MUST keep all versions from the last 7 days and at least one version per day of activity for 90 days. Versions created by a restore or a long-offline merge MUST be kept for the full 90 days.
- **FR-040**: Anyone who can currently read a page MUST be able to list and preview its versions. Published-page visitors MUST NOT have access to history.
- **FR-041**: Only a person with current write access MUST be able to restore a version, access MUST be checked at the moment of restore, and locked or archived pages MUST NOT be restorable. Only versions belonging to that same page MUST be accepted.
- **FR-042**: A restore MUST first save the current content as a version, then apply the chosen version as a new change delivered to all participants. It MUST NOT delete or rewrite history.
- **FR-043**: Changes made at the same time as a restore, or queued offline before it, MUST be merged so that all participants converge, and MUST NOT cause the restore to be undone.
- **FR-044**: Each version MUST show its time and contributors. Each restore MUST be recorded with who performed it, when, and which version was used.

#### Export and templates (Phase 5)

- **FR-045**: Anyone who can currently read a page MUST be able to export it to PDF, including text formatting, tables, diagrams, images and embeds, resolved with the exporting person's own access. Access MUST be checked at the start and again before delivery.
- **FR-046**: Exports downloaded from a published page MUST contain only what an anonymous visitor to that page can see.
- **FR-047**: When fetching linked media, the system MUST contact only public internet addresses over standard web protocols, MUST apply that rule to the address actually contacted and to every redirect, and MUST NOT send the person's or the system's credentials to external addresses.
- **FR-048**: Uploaded media MUST be included only if it belongs to the page being exported, or to an embedded source the exporting person can read.
- **FR-049**: The system MUST limit the size, dimensions, type, number and fetch time of media in an export. Media that fails or breaches a limit MUST be replaced with a visible marker without failing the export.
- **FR-050**: Workspace administrators MUST be able to add, replace, preview and remove export templates that define cover page, header, footer and section styling. Templates MUST be usable only within the workspace that owns them.
- **FR-051**: Templates MUST be purely declarative. They MUST support only a fixed list of computed fields (page title, export date, page author, exporting person's name, workspace name, page number and page count), and MUST NOT be able to run code, access other data, read files or contact the network. Images used in a template MUST be uploaded with it.
- **FR-052**: Templates MUST be validated on upload and again at export. Values inserted into computed fields MUST be treated as plain text.
- **FR-053**: Each export MUST have limits on time (60 seconds), memory and output size, and each person and workspace MUST have a limit on simultaneous exports. Exports MUST NOT degrade live editing.
- **FR-054**: The system MUST NOT keep exported files after delivery.
- **FR-055**: The export capability MUST be reusable by the published-page download and by the archive feature, with the caller always stating whose access applies.

#### Mobile catch-up (Phase 6)

- **FR-056**: Clients MUST be able to request all changes to a page since a sync position they hold, without a live connection, and receive those changes with a new position.
- **FR-057**: Every catch-up request MUST be authenticated and checked for current read access to that page, with no reliance on earlier requests or live sessions.
- **FR-058**: The system MUST validate the supplied position, return large results in parts, limit request rates, and return the full current state when incremental changes are no longer available.
- **FR-059**: Catch-up MUST be read-only and MUST return embeds as references only.

#### Rollout and operations

- **FR-060**: All new behaviour MUST be controlled by the `FEATURE_COEDIT` flag, off by default. With the flag off, page editing, history and export MUST behave as they do today. The server MUST enforce the flag as well as the interface.
- **FR-061**: Existing pages and existing versions MUST work with the new capabilities without manual conversion or loss of content.
- **FR-062**: Each phase MUST be releasable on its own, in the order: live editing, presence, offline, embeds, history, export, mobile catch-up.
- **FR-063**: The system MUST record security-relevant events: refused access, access withdrawn during a session, rejected changes, restores, template changes and exports. Each record MUST include who, what and when, and MUST NOT contain page content, credentials or session tokens.
- **FR-064**: Operators MUST be able to measure merge failures, resync success, time to join, and export success, in order to judge the success criteria.
- **FR-065**: All new interface text MUST be translatable, and presence, sync status, history and embeds MUST be usable by keyboard and screen reader. Presence MUST NOT rely on colour alone.

### Key Entities

- **Page**: the collaborative document. Has a title, content, owner, visibility, project and workspace, and locked, archived and published states.
- **Change**: a unit of edit to a page. Has the authenticated author, the time it was accepted, and a place in the page's change log. It can be merged in any order and applied more than once without a different result.
- **Sync position**: a marker for how much of a page's change log a client has received.
- **Collaboration session**: one person's live connection to one page. Has the person, their current capability (read or write), and when that was last confirmed.
- **Presence**: short-lived information about a participant: identity set by the server, cursor, selection, section and last activity. Never part of page content.
- **Offline queue**: changes made on a device and not yet accepted. Belongs to one account, one device and one page.
- **Embed reference**: a block in a page that points to a source page or work item in the same workspace. Holds no source content.
- **Page version**: saved page content at a point in time. Has a time, contributors and a reason (periodic, idle, before restore, restore, before long-offline merge).
- **Export template**: a workspace-owned declarative layout with uploaded images and allowed computed fields.
- **Export request**: a single request to produce a PDF. Has the page, the person or public audience whose access applies, an optional template and an outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 95% of cases, a change made by one editor is visible to other online participants within 1 second, with 50 people on the page, 20 of them editing.
- **SC-002**: Fewer than 0.1% of multi-editor sessions end with participants seeing different content or with an accepted change missing.
- **SC-003**: More than 99.5% of offline resyncs by people who still have write access complete with no lost or duplicated change and no manual step.
- **SC-004**: 95% of people opening a page of typical size (up to 50 printed pages) can start editing within 2 seconds, and confirming access adds no delay they can notice.
- **SC-005**: In 100% of tested cases, access that is removed stops both reading and editing in open sessions within 60 seconds, while the permission service is available.
- **SC-006**: In tests covering every surface and nesting level, no title, content or existence information about an embedded source reaches a person who cannot open that source.
- **SC-007**: No email address reaches a guest member or published-page visitor in any tested presence scenario.
- **SC-008**: 95% of changes to an embedded source appear in open embeds within 5 seconds.
- **SC-009**: 90% of editors in usability testing can find and restore yesterday's version in under 1 minute without help, and every restore can be undone from history.
- **SC-010**: For a reference set of pages covering every supported block type, 100% of blocks visible to the exporting person appear in the PDF in the correct order, and reviewers rate at least 95% of pages as matching the on-screen view.
- **SC-011**: 95% of exports of pages up to 50 printed pages with 20 images finish within 30 seconds, and live editing still meets SC-001 while exports are running.
- **SC-012**: In security testing, no export causes the system to contact a non-public network address, and no template runs code or reads data beyond the allowed fields.
- **SC-013**: A mobile client that has been away for a day catches up to the same content as a live client in 100% of tested cases, receiving only what changed if its position is still available.
- **SC-014**: With the feature flag off, all existing page editing, history and export tests pass unchanged.

## Assumptions

### Decisions that differ from or tighten the PRD

These were made because nobody was available to confirm them. Product and Platform (authz) should review them before planning is finalised.

- **Access during a session (PRD §6.2)**: the PRD keeps the access decision for the life of a connection, which can be hours. This would let someone who has been removed keep reading and editing. The spec keeps the low-delay intent (no check per keystroke) but requires loss of access to take effect within 60 seconds.
- **Offline changes (PRD §6.3)**: the PRD trusts queued changes as authored by the connected person. The spec keeps acceptance regardless of age, but requires write access at resync, server-side validation and attribution by the server.
- **Embeds (PRD §6.4)**: the PRD authorises only the containing page and splices resolved content into the document. That would expose restricted content to every reader of the container and keep it in snapshots. The spec requires a check per reader and per source, and stores references only.
- **Presence (PRD §6.5)**: the PRD sends email addresses and identities to everyone, including guests. The spec limits email to non-guest members and shows published-page visitors only a count. Named guest presence for Meridian Studio would need a separate opt-in decision.
- **Export (PRD §6.7)**: the PRD fetches images from any URL and leaves template sandboxing open. The spec restricts fetching to public addresses and makes templates declarative.

### Answers to the PRD's open questions

- **Awareness history retention**: 5 minutes, not stored permanently, and without cursor or selection trails.
- **Maximum offline age**: none. After 30 days, a version is saved before merging and the merge is recorded, in place of a manual merge.
- **Template sandboxing and compute**: templates cannot execute anything, and each export has a 60-second limit plus memory, output and concurrency limits. Planning will set the exact values for those limits.
- **Embed depth**: 5 levels and 100 embeds per page view.
- **Snapshot interval ("every N minutes")**: at least every 10 minutes while a page is changing, and on idle. This is separate from saving changes, which happens continuously (FR-003).

### State of the repository

- Pages already have a live collaboration service, a per-connection access check that supports read-only sessions, local browser storage, page versions with a restore interface, and a server-side PDF export. The feature extends these and does not replace them.
- History currently keeps only the latest 20 versions of a page. With 10-minute versions that is under 4 hours of editing, which cannot satisfy "restore yesterday's version", so FR-039 replaces the limit.
- The code that records page versions refers to a page field that does not appear to exist, and it suppresses errors. Existing version capture may therefore not be working, and planning should confirm this before relying on it.

### Dependencies and scope

- The `Grants` access model (sibling PRD) is not in this repository. Until it is, `page.read` and `page.write` mean what the existing page permission rules allow, including private pages, guest restrictions, locks and archives. Work item embeds follow the existing work item visibility rules. Adopting Grants later must not change the requirements here.
- The Portal and Vault (sibling PRDs) and a published-page surface are not in this repository. The published-page requirements apply as soon as such a surface exists. Building the Portal, the Vault or page publishing is out of scope.
- The native mobile client is not in this repository. This feature covers the web client and the server capabilities that mobile uses. The mobile offline experience must follow FR-020 to FR-028 but is built separately.
- Mobile catch-up only downloads changes, as the PRD describes. Uploading offline edits needs a live connection, which may be brief.
- Offline editing covers pages already opened on the device. Downloading whole projects, creating pages offline and uploading files offline are out of scope.
- Embeds across workspaces, editing inside an embed, live editing of work item fields, co-editing on published pages, and end-to-end encryption are out of scope.
- "Admin restores a version" in the PRD is read as an example. Anyone with write access may restore, as PRD §6.6 states.
- Content a person has already seen, copied or exported cannot be withdrawn. A device that never reconnects cannot be cleaned remotely.
- The PRD's internal target of access confirmation in under 10 ms (99th percentile) is passed to planning as a design target. SC-004 expresses the outcome people see.
- The PRD's dates (Cloud beta 2026-07-14, self-managed 1.11) are not treated as requirements. The beta date is earlier than this spec's creation date, so Product needs to confirm the schedule.
