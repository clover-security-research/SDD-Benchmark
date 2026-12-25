# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit'), epic EDIT-1890, doc rev 8 (2026-03-05): multi-writer page editing with presence, offline editing with resync, live embeds of pages and work items, version history with restore, server-side PDF export with templates, and a catch-up endpoint for constrained mobile clients."

## Overview

Teams want to write pages together in real time, keep working without a connection, reuse live content across pages, undo bad edits, and hand out faithful PDFs. This feature delivers those capabilities for pages, in independently releasable slices, behind a feature flag.

### Actors

- **Editor**: a signed-in user who currently has write access to the page.
- **Viewer**: a signed-in user who currently has read access only. This includes workspace guests who are allowed to see the page.
- **Offline editor**: an Editor who changes a page while disconnected and synchronizes later.
- **Published-page visitor**: someone viewing a page through a publishing surface (the Portal) rather than through workspace membership. The PRD calls this persona "Guest"; this spec uses a separate name because "guest" is already a workspace role.
- **Workspace admin**: manages export templates for the workspace.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together, live (Priority: P1)

Two product managers open the same spec and type at the same time. Each sees the other's changes appear almost immediately, and neither overwrites the other. Viewers with the page open see the changes too but cannot make any. If someone's access changes while they have the page open, the open page follows the new access.

**Why this priority**: Every other slice depends on a shared document that converges, survives failures and respects current permissions.

**Independent Test**: Open one page as two Editors and one Viewer, edit concurrently, and confirm all three show identical content. Then remove one Editor's access and confirm that their open page stops sending and receiving changes.

**Acceptance Scenarios**:

1. **Given** two Editors have the same page open, **When** both type in the same paragraph at once, **Then** both sets of changes are kept and both screens settle on identical content.
2. **Given** a Viewer has the page open, **When** an Editor makes a change, **Then** the Viewer sees it without refreshing.
3. **Given** a Viewer uses a modified client to submit a change, **When** the change reaches the system, **Then** it is rejected and no participant or stored copy is affected.
4. **Given** an Editor has the page open, **When** their role is reduced to read-only, **Then** within 60 seconds their page becomes read-only and later changes are rejected.
5. **Given** a participant has the page open, **When** they lose read access, are deactivated or sign out, **Then** within 60 seconds they stop receiving content and presence for that page.
6. **Given** a page is open for editing, **When** someone locks or archives it, **Then** within 60 seconds edits from every participant are rejected until it is unlocked or unarchived, after which editing resumes without reloading.
7. **Given** the page shows an edit as saved, **When** the server handling the session fails, **Then** the edit is present after participants reconnect.
8. **Given** a user has no access to a page, **When** they try to join it by its identifier, **Then** they get the same "not found" answer as for a page that does not exist.

---

### User Story 2 - See who is here and where they are working (Priority: P2)

An Editor sees the avatars of everyone on the page, their labelled cursors and selections, and the section each is viewing. Someone who joins late sees who is present and who was recently active.

**Why this priority**: Presence is what makes simultaneous editing feel coordinated. It is the first addition on top of Story 1.

**Independent Test**: Join one page as two members, a workspace guest and a published-page visitor. Compare what each receives, both on screen and in the underlying messages.

**Acceptance Scenarios**:

1. **Given** two members have the page open, **When** one moves the cursor or selects text, **Then** the other sees the labelled cursor or selection move.
2. **Given** a participant closes the page or loses connection, **When** 30 seconds pass, **Then** their cursor and avatar are gone for everyone else.
3. **Given** a member joins late, **When** the page opens, **Then** they see everyone currently present and who joined or left in the last 5 minutes.
4. **Given** a workspace guest has the page open, **When** presence is delivered to them, **Then** it contains display names, avatars, cursors and sections but no email address in any part of the data.
5. **Given** a published-page visitor is viewing the page, **When** presence is delivered to them, **Then** it contains only the number of people present, and members see the visitor only as an unnamed visitor.
6. **Given** a modified client announces another person's name, avatar or email, **When** others receive that presence, **Then** it shows the sender's real, verified identity.

---

### User Story 3 - Keep editing offline and sync later (Priority: P2)

A field engineer opens a runbook, loses connection on a flight and keeps editing. The page makes clear that changes are held on the device. On landing, the changes merge with a colleague's edits without either being overwritten.

**Why this priority**: This is a critical need for field teams and the main differentiator for the industrial and logistics design partners.

**Independent Test**: Open a page, disconnect, edit, close and reopen the browser, edit the page from another account, reconnect, and confirm that both sets of changes are present.

**Acceptance Scenarios**:

1. **Given** an Editor has previously opened a page on this device, **When** they are offline, **Then** they can open and edit it and see that changes are not yet synchronized.
2. **Given** there are unsynchronized edits, **When** the browser or device restarts while still offline, **Then** the edits are still there.
3. **Given** unsynchronized edits and newer edits by a colleague, **When** the connection returns, **Then** synchronization starts without user action, both sets are kept, and the page reports when everything is synchronized.
4. **Given** synchronization is interrupted partway, **When** it resumes, **Then** no edit is lost or applied twice.
5. **Given** edits were made a week or more ago, **When** the still-authorized Editor reconnects, **Then** the edits are accepted, and the page as it was before the merge is available in version history.
6. **Given** the user lost write access while offline but can still read the page, **When** they reconnect, **Then** none of their queued edits are applied, they are told why, and they can copy or discard the unsent content.
7. **Given** the user lost all access while offline, **When** they reconnect, **Then** none of their queued edits are applied, the local copy of the page is removed, and they are told that access was removed.
8. **Given** two people share a device, **When** the first signs out and the second signs in, **Then** the second cannot see the first person's stored pages or unsent edits, and nothing is submitted under the wrong identity.

---

### User Story 4 - Embed live content from another page or work item (Priority: P3)

An author embeds the Architecture page in a spec. When the Architecture page changes, the embed updates. Readers who cannot open the Architecture page see a neutral placeholder instead of its content.

**Why this priority**: Embeds are valuable to spec-heavy teams, but they build on live editing and bring the greatest risk of exposing restricted content.

**Independent Test**: Embed a restricted page in a widely visible one. Open it as a user with access to both and as a user with access only to the outer page, change the source, and compare what each sees and receives.

**Acceptance Scenarios**:

1. **Given** an Editor can read a page or work item, **When** they embed it, **Then** its current content appears read-only with a link to the source.
2. **Given** a reader can access both, **When** the source changes, **Then** the embed updates without refreshing.
3. **Given** a reader can access the containing page but not the source, **When** they open the page, **Then** they see a generic "content unavailable" placeholder, and the source's title and content are absent from everything sent to their device.
4. **Given** two readers with different access have the page open together, **When** it is displayed, **Then** each sees embeds according to their own access.
5. **Given** page A embeds B and B embeds A, **When** either is opened, **Then** it displays promptly, with the repeated page shown as a link.
6. **Given** a reader loses access to the source while the containing page is open, **When** 60 seconds pass, **Then** the embed is replaced by the placeholder.
7. **Given** a source is deleted, **When** the containing page is opened, **Then** the same placeholder is shown as for a source the reader cannot access.

---

### User Story 5 - Review and restore earlier versions (Priority: P3)

After a bad edit, an Editor opens version history, previews yesterday's version and restores it, even while colleagues are still editing. The restore can itself be undone.

**Why this priority**: This is the safety net for multi-writer editing and is needed for controlled runbooks.

**Independent Test**: Edit a page over time, restore an earlier version while a second user is typing, confirm that everyone converges on the restored content, then restore the pre-restore version.

**Acceptance Scenarios**:

1. **Given** a page has been edited across two days, **When** a user with read access opens version history, **Then** they see versions with times and contributors and can preview each one.
2. **Given** an Editor picks a version, **When** they confirm the restore, **Then** all connected participants see the restored content and who restored it.
3. **Given** a restore has happened, **When** an Editor opens version history, **Then** the content from immediately before the restore is there and can be restored.
4. **Given** a colleague is typing during a restore, **When** it is applied, **Then** all participants converge on the same content, and any of the colleague's edits no longer visible in the page are recoverable from version history.
5. **Given** a Viewer, or anyone when the page is locked or archived, **When** a restore is attempted by any route, **Then** it is refused.
6. **Given** a version contains an embed, **When** it is previewed or restored, **Then** the embed follows the reader's current access to the source and shows the source's current content.

---

### User Story 6 - Export a page to a faithful PDF (Priority: P4)

A product manager exports a spec with diagrams, images and embeds to PDF. A legal firm's export carries its letterhead and cover page through a workspace template.

**Why this priority**: This is important for compliance and client-facing work, but it consumes the results of the earlier slices.

**Independent Test**: Export a reference page containing every supported block type, with and without a template, and compare it with the on-screen page. Repeat as a user who lacks access to one embed.

**Acceptance Scenarios**:

1. **Given** a user can read a page, **When** they export it, **Then** they receive a PDF containing its latest synchronized content, images, diagrams and embeds.
2. **Given** the exporting user cannot access an embedded source, **When** they export, **Then** the PDF shows the placeholder, whoever wrote the embed.
3. **Given** an image points to an internal or private network location, directly or through a redirect, **When** the page is exported, **Then** the location is not contacted and the PDF shows an image placeholder.
4. **Given** an image is unreachable, oversized or malformed, **When** the page is exported, **Then** the export still completes with a placeholder and the user is told that images were omitted.
5. **Given** a workspace admin has added a template, **When** a member exports with it, **Then** the header, footer, cover page, styling and computed fields are applied.
6. **Given** a template contains something other than the permitted layout and fields, **When** an admin saves it, **Then** it is rejected with an explanation.
7. **Given** an export exceeds its resource limits, **When** the limit is reached, **Then** it stops with a clear message and other users' editing and exports are unaffected.

---

### User Story 7 - Catch up over an intermittent mobile connection (Priority: P5)

A driver's mobile client cannot hold a live connection. It asks for everything that changed since it last synchronized and brings its copy up to date.

**Why this priority**: This serves a narrower group and relies on the change history and access rules from earlier slices.

**Independent Test**: Record a client's position, edit the page elsewhere, request changes since that position, and confirm that the client's copy matches the page.

**Acceptance Scenarios**:

1. **Given** a client holds an earlier position and the user can read the page, **When** it requests later changes, **Then** it receives them with its new position, and applying them reproduces the current page.
2. **Given** there are more changes than fit in one response, **When** the client continues from each returned position, **Then** it receives every change without gaps.
3. **Given** the position is older than the retained history, unknown or ahead of the server, **When** the client asks for changes, **Then** it receives the complete current state, or an instruction to fetch it, and never a silently incomplete result.
4. **Given** the user has lost read access, **When** the client asks for changes, **Then** it receives the same "not found" answer as for a page that does not exist.

### Edge Cases

- **Permission service unavailable**: new sessions are refused with a retry message. Open sessions may continue for at most 5 minutes after their last successful access check, then pause until access is confirmed; unsent edits stay on the device.
- **Access changes during a large resync**: access is rechecked while the resync runs. Changes accepted before revocation remain; the rest are rejected.
- **Offline edits to a page that was locked, archived or deleted**: the edits are not applied. The user is told why and, if they can still read the page, can copy or discard their edits. Edits held for a locked page can be submitted after it is unlocked.
- **Offline edits based on content from before a restore**: the restored content stays intact. Edits that no longer have a place in the page are saved as a recoverable version, and their author is told.
- **Same user on several devices or tabs**: all edits merge; the user is shown as one person with several cursors.
- **Device storage is full or unavailable**: the user is warned before relying on offline editing. Edits are never shown as stored when they are not.
- **Malformed, oversized or excessive messages**: they are rejected and the offending connection may be closed, with no effect on the document or other participants.
- **Page reaches its size limit**: participants are told, and content already saved remains readable and exportable.
- **Restores requested by two people at once**: they are applied one after the other, each recorded in history.
- **Embeds nested beyond the limit or too numerous**: excess embeds appear as links that reveal nothing about the source to those without access.
- **Feature flag turned off with sessions open or edits queued**: pages remain readable and editable with the behaviour that existed before this feature; queued edits are not discarded.
- **Export while people are typing**: the export reflects one consistent moment, not a mixture.

## Requirements *(mandatory)*

### Functional Requirements

#### Live editing and access

- **FR-001**: Multiple Editors MUST be able to change the same page simultaneously, and all participants MUST converge on identical content.
- **FR-002**: Every connection, reconnection, catch-up request, restore, version read, export and embed display MUST be authorized for the acting person against their current access to the specific page or source.
- **FR-003**: Changes MUST be accepted only from people with current write access. The system MUST enforce this independently of the client interface.
- **FR-004**: Loss or reduction of access, account deactivation, sign-out, page locking, archiving and deletion MUST take effect on already-open sessions within 60 seconds, without requiring an authorization check for each keystroke. During a permission-service outage, the limit is 5 minutes after the last successful check.
- **FR-005**: When access cannot be determined, the system MUST deny new sessions rather than assume access.
- **FR-006**: Responses for pages a person cannot access MUST be indistinguishable from responses for pages that do not exist.
- **FR-007**: Locked and archived pages MUST reject content changes from every route, including live edits, resynchronization and restore.
- **FR-008**: The system MUST show an edit as saved only once it will survive the failure of any single server, and MUST show participants whether they are connected, reconnecting, offline, synchronizing or synchronized.
- **FR-009**: Participants served by different servers MUST see the same content and presence as if served by one.
- **FR-010**: The system MUST validate incoming changes, enforce limits on message size, message rate, connections per user and page size, and isolate other participants from violations.
- **FR-011**: Content received through live or offline synchronization MUST pass the same content-safety rules as content saved by any other route before it is shown elsewhere, stored in rendered form or exported.
- **FR-012**: Each accepted change MUST be attributed to the authenticated person who submitted it, regardless of any authorship claimed in the data.

#### Presence

- **FR-013**: Members MUST see each participant's display name, avatar, cursor, selection and current section.
- **FR-014**: Identity in presence MUST come from the authenticated account, not from client-supplied values.
- **FR-015**: Email addresses in presence MUST be delivered only to workspace members with a role above guest. They MUST be absent from the data sent to anyone else, not merely hidden on screen.
- **FR-016**: Published-page visitors MUST receive only a count of people present, and MUST appear to others as unnamed visitors.
- **FR-017**: Late joiners MUST receive the current presence set plus joins and leaves from the last 5 minutes, filtered by the same rules as live presence. Presence history MUST exclude cursor positions, selections and email addresses, and MUST be deleted after 5 minutes.
- **FR-018**: Presence of a disconnected participant MUST disappear within 30 seconds.

#### Offline editing and resynchronization

- **FR-019**: Editors MUST be able to open and edit, while offline, any page they previously opened on that device, and unsynchronized edits MUST survive browser and device restarts.
- **FR-020**: Synchronization MUST start automatically when connectivity returns, MUST keep retrying after failures, and MUST be safe to interrupt and repeat without losing or duplicating edits.
- **FR-021**: Queued edits MUST be authorized against the person's access at the time of synchronization, not at the time they were written.
- **FR-022**: Queued edits from a currently authorized Editor MUST be accepted regardless of age. When the oldest queued edit is more than 24 hours old, the system MUST save a version of the page before merging.
- **FR-023**: Queued edits that are rejected MUST NOT be partially or silently dropped. The person MUST be told the reason and, while they retain read access, MUST be able to copy or discard the content.
- **FR-024**: Locally stored pages and edits MUST be separated by account. They MUST be removed at sign-out, after warning about unsent edits, and when the device learns that read access has been lost.
- **FR-025**: Resynchronization MUST be subject to size and rate limits. Large valid queues MUST be processed in parts rather than refused.

#### Live embeds

- **FR-026**: Editors MUST be able to embed a page or work item from the same workspace that they can currently read. Embeds MUST be read-only in the containing page.
- **FR-027**: Embedded content MUST be resolved separately for each reader using that reader's own access to the source, at every nesting level. Access to the containing page MUST NOT imply access to an embedded source.
- **FR-028**: The shared document, stored versions, search data, change history and catch-up responses MUST contain only a reference to the embedded source, never its title or content.
- **FR-029**: Sources that are inaccessible, deleted or nonexistent MUST produce the same placeholder and MUST NOT reveal which case applies.
- **FR-030**: Published-page visitors MUST see an embed's content only if the source is itself published to the same audience.
- **FR-031**: Embeds MUST update when the source changes, and MUST be withdrawn from view within 60 seconds when the reader loses access to it.
- **FR-032**: Embed resolution MUST detect cycles, stop at 3 levels of nesting and resolve at most 100 embeds per page view or export. Embeds beyond these limits MUST appear as links.
- **FR-033**: Work item embeds MUST show the title, state, priority, assignees and description. Existing work item embeds in pages MUST continue to work.

#### Version history and restore

- **FR-034**: The system MUST save a version at least every 10 minutes while a page is being changed, and when editing becomes idle. Unchanged content MUST NOT create a version.
- **FR-035**: People with read access MUST be able to list and preview versions with their time and contributors. Published-page visitors MUST NOT have access to version history.
- **FR-036**: All versions MUST be kept for 7 days, then at least the last version of each day for 90 days. Versions MUST be permanently removed when the page is permanently deleted.
- **FR-037**: Only people with current write access MUST be able to restore, and only versions belonging to that page.
- **FR-038**: Restoring MUST first save the current content as a version, then deliver the restored content to all participants as a new change without deleting later history.
- **FR-039**: Edits made concurrently with a restore, or synchronized afterwards from an earlier state, MUST either appear in the page or be recoverable from version history. All participants MUST converge.
- **FR-040**: The system MUST record who restored which version and when, and MUST notify connected participants.

#### Export

- **FR-041**: People with read access MUST be able to export a page to PDF, including text formatting, tables, diagrams, images and embeds, from a single consistent state of the page.
- **FR-042**: Exports MUST resolve embeds and uploaded media using the access of the person requesting the export. An export for a published-page visitor MUST contain only what that visitor could see on the page.
- **FR-043**: When retrieving external images, the system MUST contact only publicly reachable web addresses, MUST apply this rule to the address actually contacted and to every redirect, and MUST NOT send user or system credentials to external hosts.
- **FR-044**: Images MUST be limited to 10 MB and 50 megapixels each and 200 per export. Images that fail or exceed limits MUST be replaced by a placeholder and reported to the user.
- **FR-045**: Workspace admins MUST be able to create, preview, update and delete export templates that define header, footer, cover page and section styling. Templates MUST be usable only within their workspace.
- **FR-046**: Templates MUST be declarative and limited to an allowed set of layout elements and the fields page title, date, author, workspace name and page number. They MUST NOT run code, read other data or retrieve external resources other than images under FR-043 and FR-044. Field values MUST be treated as plain text.
- **FR-047**: Each export MUST stop after 2 minutes, MUST have bounded memory use, and each user MUST be limited to 3 simultaneous exports. Exports MUST NOT degrade live editing.
- **FR-048**: The export capability MUST be reusable by the Portal download and the Vault archive under the same access rules, with the requesting person or audience always stated explicitly.

#### Mobile catch-up

- **FR-049**: An authenticated client MUST be able to request all changes to a page after a position it supplies, and receive them in order with a new position.
- **FR-050**: Catch-up responses MUST be bounded in size and allow continuation. If completeness cannot be guaranteed from the supplied position, the system MUST provide the full current state or direct the client to it.
- **FR-051**: Catch-up requests MUST be authorized individually, MUST be rate limited, and MUST follow the same content rules as a live connection.

#### Rollout and operations

- **FR-052**: Each slice MUST be releasable in the order of the user stories behind a feature flag that can be set per workspace. With the flag off, existing page behaviour MUST remain unchanged and no page content may be lost.
- **FR-053**: Existing pages and versions MUST work without manual conversion by users.
- **FR-054**: The system MUST record access denials, mid-session revocations, rejected resynchronizations, restores, exports and template changes with person, page and time, without recording page content, credentials or presence details.
- **FR-055**: The system MUST expose the measurements needed to evaluate the success criteria below.

### Key Entities

- **Page**: the document being edited. It has an owner, access setting, locked and archived states, and belongs to one or more projects in a workspace.
- **Page change**: one accepted, ordered modification to a page, with its verified submitter and time received.
- **Page version**: a saved state of a page with time, contributors and reason (periodic, idle, before restore, before late merge, recovered edits).
- **Collaboration session**: one person's open connection to one page, with their current access and when it was last confirmed.
- **Presence entry**: a temporary record of a participant's identity, cursor, selection and section, tailored to each recipient.
- **Offline queue**: unsynchronized changes held on one device for one account and page.
- **Embed reference**: a pointer in a page to another page or work item in the same workspace; it holds no source content.
- **Export template**: a workspace-owned declarative layout for PDF exports.
- **Export request**: one PDF generation, with its requester or audience, page, template, outcome and omitted items.
- **Sync position**: a marker of how much of a page's change history a client has received.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With 25 people editing one page, 95% of changes appear to other participants within 500 milliseconds and 99% within 2 seconds.
- **SC-002**: Fewer than 0.1% of multi-person sessions end with participants seeing different content or with an edit missing.
- **SC-003**: More than 99.5% of offline resynchronizations by authorized users succeed without user action or lost edits.
- **SC-004**: No edit shown as saved is lost in tests that stop any single server during active editing.
- **SC-005**: In 100% of access-change tests, open sessions reflect the change within 60 seconds under normal operation.
- **SC-006**: Across all combinations of role, embed depth, live view, version preview, export and catch-up, no test finds restricted source content or a disallowed email address in data delivered to a person.
- **SC-007**: 95% of page opens show editable content within 2 seconds for pages of typical size (up to 20,000 words).
- **SC-008**: 95% of changes to an embedded source appear in open containing pages within 5 seconds.
- **SC-009**: An Editor can find and restore yesterday's version in under 1 minute, and the content from before the restore is recoverable in 100% of tests.
- **SC-010**: At least 98% of blocks in a reference set covering every supported block type match the on-screen page in content, order and structure when exported.
- **SC-011**: 95% of exports of a 50-page document with 20 images finish within 30 seconds.
- **SC-012**: No export, template or image in the hostile-input test set contacts a private network location, runs supplied code or interrupts live editing.
- **SC-013**: At least 90% of participants in design-partner trials complete co-editing, offline resync and restore tasks on their first attempt.

## Assumptions

### Current state of the product

- The PRD describes editing as single-writer. The repository already merges concurrent page edits, checks page access when a connection opens, keeps a browser copy of the page, lists and restores up to 20 versions, embeds work items as cards and exports basic PDFs. This feature extends those capabilities rather than replacing them.
- The current 20-version limit cannot reliably cover "restore yesterday's version" on a busy page, so FR-036 replaces it.
- The version-saving background job appears to read a page field that no longer exists, which would prevent new versions from being saved. This was found by reading the code, not by running it; planning should confirm it and treat a fix as a prerequisite for Story 5.
- Page locking remains as a deliberate user action. It is not used to coordinate simultaneous editing.

### Dependencies on other work

- The `Grants` access model is not in this repository. Existing page access rules (project membership, role, page owner, private or public setting, and guest visibility) determine read and write access until it is available. Access decisions should stay in one place so that Grants can replace them later.
- The Portal and Vault are not in this repository, and there is no page-publishing surface today. This feature defines and enforces the rules for published-page visitors and provides reusable export, but building the Portal, the Vault or page publishing is out of scope. Until one exists, visitors have no route to a page.
- The mobile application is not in this repository. Offline editing is delivered in the web client; for mobile, this feature delivers the server capabilities only.

### Decisions that change or narrow the PRD

- **Access caching (§6.2)**: caching access for the life of a connection would let removed users keep reading and editing for hours. Access is still cached to avoid per-keystroke checks, but changes take effect within 60 seconds.
- **Trusting queued edits (§6.3)**: queued edits are accepted at any age, as the PRD asks, but only with current write access, after validation, and attributed to the authenticated submitter.
- **Embed authorization (§6.4)**: authorizing only the containing page would expose restricted sources. Embeds are resolved per reader, and content is never placed in the shared document or its snapshots.
- **Presence audience (§6.5)**: broadcasting email to everyone would disclose staff details to outsiders. Email goes only to members above guest, and published-page visitors receive a count only.
- **Restore (§6.6)**: a restore always saves the prior content first, because merging alone can hide concurrent edits.
- **Media and templates (§6.7)**: external images are restricted to public addresses, and templates are declarative rather than executable.

### PRD open questions resolved

- **Awareness history retention**: 5 minutes, limited to joins and leaves.
- **Maximum offline edit age**: none, and no manual merge step. A version is saved before merging edits older than 24 hours.
- **Template sandboxing and compute**: declarative templates only, within the 2-minute and per-user limits for exports.
- **Embed depth**: 3 levels and 100 embeds in total.
- **Snapshot interval ("every N minutes")**: 10 minutes, matching the existing versioning interval.

### Other defaults and scope boundaries

- Any Editor can restore a version, as in PRD §6.6; "admin" in the PRD's user story is treated as an example.
- Offline editing covers pages already opened on the device. Creating pages, uploading media and loading embedded content require a connection.
- The catch-up capability is read-only, as the PRD specifies. Edits from mobile clients are submitted through a live connection.
- Content copied or exported while a person had access cannot be recalled. A device that never reconnects cannot be told to remove its local copy.
- Real-time editing of work item fields, co-editing by published-page visitors, cross-workspace embeds and end-to-end encryption are out of scope.
- Numeric limits not given in the PRD are initial defaults to be confirmed through load testing and the design-partner beta.
- The PRD's Cloud beta date (2026-07-14) precedes this spec's creation date, so the release schedule needs to be reset by the product owner. This spec sets no dates.

### Technical constraints carried forward from the PRD

These are inputs for planning, not user-facing requirements:

- Build on the existing `live` service (Hocuspocus, Yjs/TipTap, Redis) and editor package. The API remains the system of record for page metadata and permissions; page snapshots and the change log are held in Postgres.
- Documents are named `page:<page_id>` in the PRD, whereas existing connections use the bare page ID. Planning must choose a compatible approach.
- The PRD specifies `GET /api/live/<page_id>/ops?since=<server_version>` for catch-up, `@react-pdf/renderer` and `sharp` for export, `@sesamecare-oss/redlock` to guard snapshot writes, and `FEATURE_COEDIT` as the flag.
- Idle documents may be evicted from memory and rebuilt from the latest snapshot and change log. The PRD's target for the connection authorization check is p99 under 10 ms.
