# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit'), epic EDIT-1890, doc rev 8 (2026-03-05). Multi-writer live editing of pages with presence and cursors, offline editing with resync, live embeds of pages and work items, version history with restore, server-side PDF export with templates, and a catch-up endpoint for constrained mobile clients."

## Terms

- **Editor**: a person who currently has write access to the page.
- **Viewer**: a person who currently has read access but not write access.
- **Member**: a signed-in person with access to the page through the workspace. Editors and viewers are both members.
- **Project guest**: a signed-in member with the existing restricted guest role. Subject to the existing page visibility rules.
- **Published-page visitor**: someone viewing a page through its public link, usually anonymous. The PRD calls this persona "Guest (via Portal)".
- **Work item**: what the PRD calls an "issue".
- **Page's shared content**: the content that is synchronized to everyone who has the page open.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together, live (Priority: P1)

Two or more people with write access open the same page and type at the same time. Each sees the others' changes within moments, nobody's work is overwritten, and everyone ends up with the same document. People with read access watch the changes arrive but cannot make any. If someone's access is removed while the page is open, they stop receiving and sending changes promptly.

**Why this priority**: This is the core of the feature and the top enterprise editor request. Every other story depends on it.

**Independent Test**: Open one page as two editors and one viewer, edit simultaneously, and confirm that all three converge on identical content, that the viewer cannot alter it, and that removing one editor's access ends their session.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different paragraphs at the same time, **Then** each sees the other's text without refreshing and both finish with identical content.
2. **Given** two editors have the same page open, **When** both type in the same sentence at the same time, **Then** neither person's characters are lost and both finish with identical content.
3. **Given** a viewer has the page open, **When** an editor changes it, **Then** the viewer sees the change live.
4. **Given** a viewer has the page open, **When** a modified client sends a change on the viewer's connection, **Then** the change is refused, never saved, and never shown to anyone else.
5. **Given** an editor has had the page open for hours, **When** an administrator removes their access, **Then** within 60 seconds they stop receiving page content and presence, and any later change they send is refused.
6. **Given** an editor has the page open, **When** their access is reduced to read-only, **Then** within 60 seconds their changes are refused while live viewing continues.
7. **Given** several people are editing, **When** someone with permission locks or archives the page, **Then** everyone's editor becomes read-only and no change made after the lock is saved.
8. **Given** a person has no access to a page, **When** they try to open a live session on it by its identifier, **Then** they are refused in the same way as if the page did not exist.

---

### User Story 2 - See who is here and where they are working (Priority: P2)

People on a page see who else is present, where their cursors are, and what they have selected, so they can avoid collisions. Presence shows only what each audience should see.

**Why this priority**: It makes simultaneous editing comprehensible, and has little value without Story 1.

**Independent Test**: Open a page as two editors, a viewer and a published-page visitor. Compare what each one sees and what each one's client receives.

**Acceptance Scenarios**:

1. **Given** two members have the page open, **When** one moves their cursor or selects text, **Then** the other sees a labelled cursor or selection with that person's display name.
2. **Given** a member closes the page or loses their connection, **When** 30 seconds have passed, **Then** they no longer appear as present.
3. **Given** a member joins late, **When** the page opens, **Then** they see everyone currently present and a brief indication of who was recently active.
4. **Given** a published page is being edited, **When** a visitor opens the public link, **Then** nothing their browser receives contains a member's name, email, avatar, cursor or selection.
5. **Given** a member uses a modified client, **When** it claims another person's name or avatar in its presence information, **Then** other participants still see the member's real identity.
6. **Given** any participant is present, **When** the presence data sent to other participants is inspected, **Then** it contains no email address.

---

### User Story 3 - Keep working offline and resync (Priority: P2)

A field engineer edits a runbook with no connection, closes the app, reopens it and keeps editing. On reconnection the edits merge with whatever colleagues did in the meantime. If the edits cannot be accepted, the engineer is told why and keeps a copy of the work.

**Why this priority**: Critical for field teams (Atlas, Vantage). It depends on Story 1's merge behaviour.

**Independent Test**: Take one client offline, edit in both places, restart the offline client, reconnect, and verify that both sets of edits are present. Repeat after revoking the offline person's access.

**Acceptance Scenarios**:

1. **Given** an editor has previously opened a page, **When** they lose connectivity, **Then** they can continue to read and edit it and can see that their changes are not yet synced.
2. **Given** an editor has unsynced changes, **When** they close and reopen the client while still offline, **Then** the changes are still there.
3. **Given** an editor made changes offline while a colleague edited the same page, **When** the editor reconnects, **Then** both people's changes are present and the editor sees that sync is complete.
4. **Given** a resync is interrupted partway, **When** it is retried, **Then** no change is lost or applied twice.
5. **Given** an editor lost write access while offline, **When** they reconnect, **Then** their queued changes are not applied, they are told why, and they can save their own unsynced text elsewhere.
6. **Given** queued changes started more than 30 days ago, **When** the editor reconnects, **Then** the changes are not merged automatically. The editor can review them against the current page and then apply or discard them.
7. **Given** two people share a device, **When** the first signs out with unsynced changes and the second signs in, **Then** the second person can neither see nor submit the first person's changes.
8. **Given** a page was deleted, locked or archived while an editor was offline, **When** they reconnect, **Then** their changes are not applied and are offered to them as a recoverable copy.

---

### User Story 4 - Review history and restore a version (Priority: P2)

After a bad edit, someone with write access opens the page's history, previews yesterday's version, and restores it. Everyone on the page sees the restored content. The restore is itself recorded, so it can be undone.

**Why this priority**: It is the safety net for multi-writer editing, and a requirement for compliance-driven customers (Caldera).

**Independent Test**: Edit a page over several intervals, restore an earlier version while a second editor is typing, and then undo the restore from history.

**Acceptance Scenarios**:

1. **Given** a page has been edited over time, **When** an editor opens its history, **Then** they see versions with the time and the contributors, and can preview each one.
2. **Given** an editor previews an earlier version, **When** they restore it, **Then** all connected participants see the restored content without refreshing.
3. **Given** a restore has happened, **When** an editor opens history, **Then** the content from immediately before the restore is available as a version, and the restore is recorded with who did it and when.
4. **Given** a colleague is typing while a restore happens, **When** the restore completes, **Then** everyone converges on the same content and text typed after the restore is kept.
5. **Given** a viewer has the page open, **When** they request the page's history, a version or a restore by any route, **Then** the request is refused.
6. **Given** a version belongs to another page, **When** someone tries to restore it onto this page, **Then** the request is refused.
7. **Given** a page is locked or archived, **When** an editor tries to restore a version, **Then** the restore is refused with an explanation.

---

### User Story 5 - Embed live content from another page or work item (Priority: P3)

An author inserts a block that mirrors another page or a work item. When the source changes, the block updates. Each reader sees embedded content only if they themselves may read the source.

**Why this priority**: High value for spec-heavy teams (Northwind), but the product is useful without it. It is also the most sensitive to access mistakes.

**Independent Test**: Embed a restricted page in a widely shared one. Open the containing page as someone with access to both and someone with access only to the container, and compare the displayed content and the data each receives.

**Acceptance Scenarios**:

1. **Given** an author can read a source page, **When** they embed it, **Then** the block shows the source's current content.
2. **Given** an embed is on screen, **When** the source changes, **Then** the embed updates without a refresh.
3. **Given** a reader may read the containing page but not the source, **When** they open the containing page, **Then** they see a neutral "content unavailable" placeholder, and nothing they receive reveals the source's title, content or existence.
4. **Given** a reader loses access to the source while viewing the containing page, **When** 60 seconds have passed, **Then** the embedded content is no longer displayed or updated for them.
5. **Given** page A embeds B and B embeds A, **When** either is opened or exported, **Then** the view completes, and the repeated page appears as a link instead of expanding again.
6. **Given** a page embeds content nested beyond the depth limit, **When** it is opened, **Then** embeds within the limit are shown and deeper ones appear as links that respect the reader's access.
7. **Given** a published page embeds another page, **When** a visitor opens it, **Then** the embed is shown only if the source is itself currently published. Otherwise the placeholder is shown.
8. **Given** a source is deleted, **When** the containing page is opened, **Then** the same placeholder is shown and the rest of the page works normally.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A PM exports a spec to PDF with its diagrams, images and embeds intact, optionally using the organization's branded template.

**Why this priority**: Needed by compliance and client-facing customers, but independent of the live editing loop.

**Independent Test**: Export a reference page with every supported block type, images and embeds, with and without a template, and compare the result with the on-screen page.

**Acceptance Scenarios**:

1. **Given** a member can read a page, **When** they export it, **Then** they receive a PDF of its current content, including images, diagrams and embeds.
2. **Given** a page embeds a source the exporter cannot read, **When** they export it, **Then** the PDF shows the neutral placeholder in that position.
3. **Given** a page contains an image address that points to an internal or private network location, **When** it is exported, **Then** no request reaches that location, and the PDF shows a missing-image marker.
4. **Given** one image is unavailable, too large or malformed, **When** the page is exported, **Then** the export still completes with a missing-image marker and the exporter is told which items were omitted.
5. **Given** a workspace administrator has added a letterhead template, **When** a member exports using it, **Then** the PDF has the template's header, footer, cover page and styles, with the title, date and author filled in.
6. **Given** a template contains an unsupported field or instruction, **When** an administrator tries to save it, **Then** it is rejected with an explanation of the problem.
7. **Given** an export exceeds its time or size limits, **When** the limit is reached, **Then** the export stops with a clear message and live editing is unaffected.

---

### User Story 7 - Catch up on a constrained mobile connection (Priority: P3)

A mobile client that cannot hold a live connection asks for everything that changed since the version it last saw, and brings its local copy up to date.

**Why this priority**: It serves a specific segment (Vantage). Most mobile use is covered by Stories 1 and 3.

**Independent Test**: Record a client's last known version, edit the page elsewhere, request the changes since that version, apply them, and compare with the live page.

**Acceptance Scenarios**:

1. **Given** a client knows a recent version, **When** it requests later changes, **Then** applying the response gives exactly the current page content.
2. **Given** there are more changes than fit in one response, **When** the client keeps requesting from the point each response indicates, **Then** it receives every change without gaps.
3. **Given** the client's version is older than the retained change history, **When** it requests changes, **Then** it is told to resynchronize and receives the full current state instead of a partial result.
4. **Given** a person's access was removed after their last request, **When** the client requests changes, **Then** it is refused in the same way as if the page did not exist.
5. **Given** a missing, malformed, negative or future version, **When** the client requests changes, **Then** it gets a clear error and no page content.

---

### Edge Cases

- **Access check unavailable**: new sessions are refused. Existing sessions continue only until their last successful check is 60 seconds old, then pause without losing local edits.
- **Sign-out, account deactivation or session expiry**: treated as loss of access for that person's open sessions.
- **Same person in several tabs or devices**: all converge. The person appears once in the participant list, with a cursor per active tab.
- **Collaboration server restarts or is replaced**: clients reconnect automatically and any change shown as saved is still present.
- **Participants on the same page served by different servers**: they behave as if on one server, including for access removal, locks and restores.
- **Malformed, oversized or excessively frequent messages**: the offending connection is refused or closed. Other participants are unaffected.
- **Page reaches the maximum size**: further growth is refused with a clear message, content already saved is safe, and the author can still delete content.
- **Restore while someone is offline**: their unsynced changes merge when they return. Content the restore removed does not come back unless it is part of what they wrote offline.
- **Offline edits to a section a colleague deleted**: the document converges, and the author is told that some edits targeted removed content and can recover their text.
- **Device storage full or cleared while offline**: the editor is warned as soon as changes cannot be stored locally, rather than losing them silently.
- **Queue holds changes authored under a different account**: it is never submitted under the current account.
- **Publishing or unpublishing during a session**: visitors lose access within 60 seconds of unpublishing.
- **Page moved, unlinked from a project or made private during a session**: access is re-evaluated as for any other access change.
- **An embedded source belongs to another workspace**: the embed cannot be created, and is shown as a placeholder if such a reference is introduced some other way.
- **Copying a page that has embeds**: the copy contains references, not the embedded content.
- **Access to the page is removed while an export is running**: the finished file is not delivered.
- **Feature switched off after use**: pages remain readable and editable through the existing experience, with no loss of content.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing**

- **FR-001**: Multiple editors MUST be able to edit the same page at the same time, with each person's changes shown to all other participants without a refresh.
- **FR-002**: All participants on a page MUST converge on identical content once they have received the same changes, regardless of the order of arrival or which server they are connected to.
- **FR-003**: Viewers MUST receive live changes and MUST NOT be able to change the page. This MUST be enforced by the server, not only by the user interface.
- **FR-004**: The editor MUST show each person whether their changes are saved, being saved, stored only on this device, or failed to save. "Saved" MUST appear only once the change would survive a server failure.
- **FR-005**: Locking or archiving a page MUST stop all participants' changes from being accepted, including those already connected. Unlocking MUST allow editing to resume without reopening the page.
- **FR-006**: The system MUST validate every incoming message, and MUST enforce limits on message size, message rate, page size, and connections per person and per page. Violations MUST NOT affect other participants.

**Access control**

- **FR-007**: The system MUST verify a person's identity and access to the specific page before sending any page content, presence or metadata, and MUST derive that access on the server rather than from anything the client claims.
- **FR-008**: The system MUST NOT treat the access granted at connection as valid for the life of the connection. Any loss or reduction of access MUST take effect on open sessions within 60 seconds, for both sending and receiving. This covers permission changes, membership removal, page privacy changes, unpublishing, sign-out and account deactivation.
- **FR-009**: Enforcing FR-008 MUST NOT require an access check round trip for each keystroke.
- **FR-010**: If access cannot be confirmed, the system MUST refuse new sessions, and MUST pause existing sessions once their last successful check is more than 60 seconds old.
- **FR-011**: Refusals caused by lack of access MUST be indistinguishable from the page not existing.
- **FR-012**: Live sessions MUST be accepted only from the product's own approved origins and clients, so that another website cannot open a session using a signed-in person's browser.
- **FR-013**: The same access rules MUST apply to every route to page content: live session, offline resync, embeds, history, export and mobile catch-up.
- **FR-014**: Trusted internal operations between the product's own services MUST be authenticated, and MUST NOT be reachable or triggerable by end-user clients.

**Presence**

- **FR-015**: Members MUST see the other members present on the page, with display name, avatar, cursor, selection and current section.
- **FR-016**: The identity shown in presence MUST be set by the server from the verified account. Identity supplied by a client MUST be ignored.
- **FR-017**: Presence data MUST NOT include email addresses for any audience.
- **FR-018**: Published-page visitors MUST NOT receive any member's identity, cursor, selection or section. They MAY be shown a count of people currently active. Members MUST see visitors only as an anonymous count.
- **FR-019**: A participant who leaves or loses connection MUST disappear from presence within 30 seconds.
- **FR-020**: Late joiners MUST receive the current participants and a recent-activity summary covering at most the last 10 minutes. The summary MUST be limited to who was active and when, MUST follow the same audience rules, and MUST NOT be stored permanently.
- **FR-021**: Presence MUST NOT disclose the title or content of any embedded source.

**Offline editing and resync**

- **FR-022**: Editors MUST be able to continue editing previously opened pages while offline, and unsynced changes MUST survive a restart of the client.
- **FR-023**: On reconnection, the system MUST re-evaluate the person's current access before accepting queued changes. If they no longer have write access, or the page is locked, archived or deleted, no queued change may be applied.
- **FR-024**: Accepted queued changes MUST be merged with changes made by others, with none lost or applied twice, including when a resync is interrupted and retried.
- **FR-025**: Accepted changes MUST be attributed to the authenticated person who submitted them. Authorship claimed inside the queued data MUST NOT be trusted, and the record MUST show that the changes were synced from offline and when they were received.
- **FR-026**: Queues whose oldest unsynced change is up to 30 days old MUST merge automatically. Older queues MUST be presented to their author for review, to apply or discard. The system MUST NOT discard them because of age. The server MUST decide age from when the client last synchronized according to the server's own records, not from the device clock.
- **FR-027**: Queued changes MUST be subject to the same validation and size limits as live changes. Large valid queues MUST be processed in parts rather than rejected for their total size.
- **FR-028**: When queued changes cannot be accepted, the author MUST be told why and MUST be able to export or copy their own unsynced text before it is removed from the device.
- **FR-029**: Content and queued changes on a device MUST be separated by account and MUST NOT be visible to, or submitted by, another account on that device.
- **FR-030**: Signing out MUST remove locally stored page content, after warning the person about unsynced changes. When a client learns that access to a page was removed, it MUST remove its stored copy of that page, apart from the person's own unsynced text, which stays available for recovery under FR-028.

**Live embeds**

- **FR-031**: Editors MUST be able to embed a page or a work item from the same workspace, and MUST have read access to it when they insert it.
- **FR-032**: Each embed MUST be authorized separately, at every nesting level, against the current access of the person receiving the content. Access to the containing page MUST NOT imply access to an embedded source.
- **FR-033**: The containing page's shared content, its saved versions and its change history MUST hold only the reference to a source, never the source's content or title.
- **FR-034**: Where a source is not accessible, deleted, or in another workspace, the reader MUST see one identical neutral placeholder. The system MUST NOT disclose which of these reasons applies, or any detail of the source.
- **FR-035**: An embed MUST update when its source changes, and MUST stop being shown within 60 seconds of the reader losing access to the source.
- **FR-036**: Embeds MUST expand to at most 3 nested levels and at most 100 embeds per page view or export. Anything beyond that, and any source already open higher in the same chain, MUST appear as a link that respects the reader's access.
- **FR-037**: On published pages and in downloads from them, a page embed MUST be shown only if the source page is itself currently published. Work item embeds MUST always show the placeholder.
- **FR-038**: Embedded content MUST be read-only in the containing page.

**Version history and restore**

- **FR-039**: The system MUST save a version at least every 10 minutes while a page is being changed, and when editing stops. It MUST NOT create versions when nothing has changed.
- **FR-040**: Each version MUST record when it was saved and which people contributed since the previous version.
- **FR-041**: All versions MUST be kept for 30 days, and at least the last version of each day for 180 days. Self-managed administrators MUST be able to change these periods.
- **FR-042**: Only people with write access to the page MUST be able to list, preview or restore versions, because history can contain content that was deliberately removed.
- **FR-043**: Restoring MUST replace the page's current content with the version's content and MUST show the result to all connected participants. It MUST NOT change the page's permissions, privacy, publication or lock state.
- **FR-044**: The state immediately before a restore MUST be saved as a version first. If it cannot be saved, the restore MUST NOT proceed.
- **FR-045**: Changes made concurrently with a restore MUST converge for everyone. Changes made after the restore MUST be kept.
- **FR-046**: A version MUST only be restorable to the page it was taken from.
- **FR-047**: Embeds in a previewed or restored version MUST be authorized against the current access of each reader.

**Export**

- **FR-048**: Anyone who can read a page MUST be able to export it to PDF. The export MUST contain only content the requester may currently read, including embeds and media.
- **FR-049**: The export MUST represent every block type supported by the page editor, including images, diagrams and embeds.
- **FR-050**: When including media referenced by address, the system MUST NOT contact internal, private or otherwise non-public network locations. This MUST hold after redirects and name resolution. The product's own stored files MUST be included only if they belong to the page's workspace and the requester may read them.
- **FR-051**: Media MUST be limited in type, download size, decoded dimensions and fetch time. Media that fails MUST be replaced by a marker without failing the export, and the requester MUST be told what was omitted.
- **FR-052**: Exports MUST have limits on duration, output size and number running at once, per person and per workspace. Exports MUST NOT degrade live editing.
- **FR-053**: Exported files MUST be delivered only to the requester, and MUST NOT be reachable by others through a guessable or lasting address.
- **FR-054**: Workspace administrators MUST be able to create, preview, change and delete export templates that define header, footer, cover page and section styling. Templates MUST be available only within their own workspace.
- **FR-055**: Templates MUST be purely declarative. They may use a fixed list of fields: page title, export date, author, workspace name and page number. They MUST NOT be able to run code, read other data, or load anything from the network. Images in templates MUST be files uploaded to the workspace.
- **FR-056**: Templates MUST be validated when saved and again when used. Field values MUST always be inserted as plain text and never interpreted as template instructions.
- **FR-057**: The export capability MUST be usable by the Portal's "download this page" and the Vault archive. Each MUST state on whose behalf the export runs, and the content MUST be limited to what that audience may read. For the Portal this is the anonymous public.

**Mobile catch-up**

- **FR-058**: Clients MUST be able to request all changes to a page after a given server version, without a live connection.
- **FR-059**: Each catch-up request MUST be separately authenticated and authorized, against current read access.
- **FR-060**: Responses MUST be limited in size and MUST indicate the version reached and whether more changes remain.
- **FR-061**: If the requested version predates the retained change history, the system MUST say so and provide the full current state.
- **FR-062**: Catch-up MUST return embeds only as references, and MUST validate the requested version.

**Data handling and operations**

- **FR-063**: The system MUST keep an audit record of restores, exports, template changes, offline resyncs (accepted and refused), and sessions ended because access was lost. Each record MUST state who, which page and when.
- **FR-064**: Page content, presence details and credentials MUST NOT appear in logs, audit records, error messages or analytics.
- **FR-065**: Permanently deleting a page MUST also delete its versions, change history and any stored exports.
- **FR-066**: The feature MUST be controlled by a switch that is off by default. When off, every new entry point MUST be unavailable on the server as well as hidden in the interface, and existing page behaviour MUST be unchanged.
- **FR-067**: Each delivery phase MUST be releasable separately, in this order: live editing, presence, offline, embeds, versions, export, mobile catch-up.
- **FR-068**: Existing pages MUST open in the new experience with their content intact and without any action by users.
- **FR-069**: The system MUST report the measures needed to verify the success criteria, without recording page content.
- **FR-070**: Presence, sync status and history MUST be usable by keyboard and screen reader, MUST NOT rely on colour alone, and MUST be available in every language the product supports.

### Key Entities

- **Page**: The document being edited. Has an owner, privacy setting, lock and archive state, publication state, links to projects, and shared content.
- **Live session**: One person's open connection to one page. Has a verified identity, current access level and time of the last successful access check.
- **Change**: An individual edit to a page. Has a position in the page's server version sequence, the person who submitted it, the time received, and whether it was synced from offline.
- **Offline queue**: Changes on one device, for one account and one page, that the server has not yet accepted.
- **Presence entry**: Temporary information about a participant: display name, avatar, cursor, selection and current section. Never permanently stored.
- **Embed reference**: A block in a page that points to a source page or work item. Holds the reference only.
- **Page version**: A saved state of a page. Has a time, contributors and a reason (periodic, idle, before restore, restore).
- **Export job**: A request to produce a PDF. Has a requester, the audience it runs for, a page, an optional template, a status and a list of omitted items.
- **Export template**: A workspace-owned declarative layout, managed by workspace administrators.
- **Audit record**: A content-free record of a sensitive action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 50 people editing one page, 95% of changes appear to the other participants within 500 milliseconds and 99% within 2 seconds, on a normal broadband connection.
- **SC-002**: A page supports 200 simultaneous participants, of whom 50 are editing, with no loss of content.
- **SC-003**: Fewer than 0.1% of multi-writer sessions end with participants seeing different content, or with an edit lost.
- **SC-004**: More than 99.5% of offline resyncs by people who still have access complete without lost or duplicated edits and without manual help. Queues sent for review because of age are excluded.
- **SC-005**: No change shown as "saved" is lost when any single server fails.
- **SC-006**: In 100% of tests, removed or reduced access takes effect on open sessions within 60 seconds.
- **SC-007**: In tests covering every route to content (live, resync, embed, nested embed, history, export, catch-up, published page), no person receives content, titles or identities they may not see.
- **SC-008**: Access checks add no noticeable delay: 95% of pages of typical size (up to 20 printed pages) are ready to edit within 2 seconds, and 99% of access decisions complete within 10 milliseconds.
- **SC-009**: An editor can find and restore the previous day's version in under 1 minute, and can undo the restore in the same way.
- **SC-010**: 95% of changes to an embedded source are visible in open containing pages within 5 seconds.
- **SC-011**: On an agreed set of reference pages covering every block type, 100% of accessible blocks appear in the PDF in the correct order, and reviewers judge at least 95% of pages visually equivalent to the on-screen version.
- **SC-012**: 95% of exports of pages with up to 50 printed pages and 50 images complete within 30 seconds, and running exports at their permitted maximum does not breach SC-001.
- **SC-013**: No export test aimed at internal network locations, oversized media or hostile templates reaches a protected resource or interrupts service.
- **SC-014**: During beta, at least 4 of the 6 design partners confirm that the feature meets the need listed for them in the PRD.

## Assumptions

### Decisions on the PRD's open questions

- **Awareness history retention**: 10 minutes, in temporary storage only. This is enough to orient a late joiner without building a record of who read what.
- **Maximum offline age**: 30 days for automatic merging, then author review. This covers the PRD's week-long field trip with margin. The PRD says old changes are always accepted (§6.3) and also asks for an age limit (§9). Review instead of rejection satisfies both.
- **Template sandboxing and compute**: templates are declarative with a fixed field list, so no customer code runs. Templates count towards the export's own time and size limits.
- **Embed depth**: 3 levels and 100 embeds per view, with repeated sources in a chain shown as links.

### Deliberate departures from the PRD

These change something the PRD states. Product owners should confirm them before planning is finalized.

- **Access cached for the life of the socket (§6.2)**: replaced by access that takes effect within 60 seconds (FR-008). Connections last for hours, so the PRD design would let a removed person keep reading and writing. The no-round-trip-per-keystroke goal is kept.
- **Trusting queued offline changes (§6.3)**: changes are accepted under the person's access at the time of resync and attributed to the submitting account. Merge guarantees say nothing about whether the author is still allowed to edit. Work done legitimately offline before access was removed is therefore not applied, but its author can recover it.
- **Embeds authorized through the containing page (§6.4)**: replaced by authorization of each source for each reader. Embedded content is never placed in shared content or versions, because these are common to people with different access. The PRD design would let any editor expose content through an embed.
- **Email in presence, and presence sent to visitors (§6.5)**: email is removed for everyone, and visitors receive at most a count. Published pages can be opened by anyone, so the PRD design would publish staff identities. Meridian's "guest awareness" need is met by the count.
- **Version history access**: the PRD defines who can restore but not who can view history. It is limited to editors, which is stricter than the current behaviour, where anyone who can read a page can request its versions. The current behaviour stays while the feature is off.
- **Templates for "enterprise customers" (§6.7)**: management is limited to workspace administrators. Which paid plans include templates is a commercial decision outside this specification.

### Other assumptions

- "Conflict rate" in the PRD is read as participants diverging or losing edits, because simultaneous edits merge automatically and produce no conflicts for users to resolve.
- Sixty seconds is the upper limit for access changes. Reacting sooner is expected where the change is made within the product.
- The connection, message and page size limits in FR-006 and the media and export limits in FR-051 and FR-052 are set during planning, and must be compatible with the success criteria.
- Mobile catch-up is for reading only, as in the PRD. Mobile clients submit offline edits through a short live connection.
- The mobile application is not in this repository. This feature delivers the server behaviour it needs and the web client's offline support.
- Offline editing covers pages the person has already opened on that device. Creating pages offline and downloading whole workspaces are out of scope.
- Content stored on a device relies on the protection of the operating system and browser. The product cannot erase an offline device remotely, so FR-030 applies when the client next runs with a connection.
- The PRD's target dates (Q2 2026, beta 2026-07-14) have passed at the time of writing. The scope and phase order are kept, and dates need to be set again.

### Out of scope

- Real-time editing of work item fields.
- Editing through published pages.
- End-to-end encryption of page content.
- Embeds across workspaces.
- Export formats other than PDF.
- Comments and suggestions on changes.

### Dependencies and current state of the repository

- **Grants (sibling PRD)** is not present in this repository. Until it is, "read" and "write" access follow the existing page rules: active project membership, page ownership, page privacy, and guest visibility. Requirements are worded so that Grants can replace these rules without changing behaviour described here.
- **Portal and Vault (sibling PRDs)** are not present either. This feature provides the export capability they will use (FR-057). Their own screens and flows belong to those features. Viewing published pages publicly also depends on that work, so visitor requirements apply once it exists.
- **Live collaboration** already exists in basic form, including an access check when connecting, a read-only mode, and local storage of page content in the browser. This feature extends it. Access is currently not re-checked during a connection, and local content is stored per page rather than per account, which FR-008 and FR-029 change.
- **Version history** already exists in part, with at most 20 versions per page. From reading the code, two problems need to be confirmed and fixed for Story 4: version capture appears to fail because it reads a page field that no longer exists, and the web client calls a restore operation for which no server route was found.
- **PDF export** already exists in basic form, without embeds or templates.
- **No feature switch mechanism** matching the PRD's `FEATURE_COEDIT` was found, so one must be provided.
