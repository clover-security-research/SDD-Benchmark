# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Branch**: `001-live-coedit-offline-sync`

**Created**: 2026-11-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Real-time Collaborative Editing & Offline Sync (Live Co-edit)' (rev 8, 2026-03-05): multi-writer live editing of pages with presence/cursors, offline editing with resync and merge, live embeds of other pages/work items, version history with restore, server-side PDF export with templates, and a catch-up sync endpoint for constrained mobile clients, all access-controlled by the Grants model and shipped behind a feature flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Multiple editors work on the same page at the same time (Priority: P1)

Two or more people who are allowed to edit a page open it at the same time. Each person's typing, formatting and structural changes appear on everyone else's screen within moments, without anyone's work being overwritten, and without anyone having to "take a lock" on the page. People who are only allowed to read the page see the same changes arrive live but cannot change anything.

**Why this priority**: This is the foundation of the whole feature and the #1 enterprise editor request. Every other story (presence, offline, embeds, versions, export) builds on a page that many people can edit concurrently with a single, consistent result.

**Independent Test**: Open the same page in two browsers signed in as two different editors and a third signed in as a read-only viewer. Type in different and in the same paragraph concurrently. All three views converge to identical content; the viewer cannot make any change stick.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** editor A types a sentence, **Then** editor B sees the sentence appear within 1 second without refreshing.
2. **Given** two editors type into the same paragraph at the same moment, **When** both stop typing, **Then** both views show the same final content and neither editor's characters are lost.
3. **Given** a viewer with read-only access has the page open, **When** an editor changes the page, **Then** the viewer sees the change live; **and When** the viewer attempts to change content (via the UI or by sending a crafted change), **Then** the change is rejected and never reaches other participants or storage.
4. **Given** an editor has the page open, **When** an administrator removes that editor's write access (or all access) to the page, **Then** within 60 seconds the editor's open session stops accepting their changes (downgraded to read-only or disconnected, matching their new access), and they are told why.
5. **Given** a person's account is deactivated or removed from the workspace while they have the page open, **When** the removal is saved, **Then** their open session is ended within 60 seconds.

---

### User Story 2 - Offline editing that merges cleanly on reconnect (Priority: P1)

A field engineer opens a runbook, loses connectivity (e.g., boards a flight), and keeps editing. Their changes are kept safely on the device. When they reconnect, their changes merge into the current page alongside whatever colleagues changed in the meantime, without clobbering anybody's work.

**Why this priority**: Offline editing is the critical need of field-team design partners (Atlas Manufacturing, Vantage Mobility) and is a key differentiator. It depends only on Story 1.

**Independent Test**: Open a page on a device, cut the network, make edits, while a second editor makes different edits online. Restore the network. Both sets of edits are present on both devices and in the stored page.

**Acceptance Scenarios**:

1. **Given** an editor is offline with a page they previously opened, **When** they edit, **Then** the edits are saved on the device and survive closing and reopening the app/browser tab.
2. **Given** an editor made offline edits while a colleague edited the same page online, **When** the offline editor reconnects, **Then** both sets of edits are merged, all participants converge to the same content, and the device shows that all pending changes have synced.
3. **Given** an editor made offline edits, **When** they reconnect, **Then** the merged changes are attributed to the person who is authenticated on the reconnecting session — never to an identity claimed inside the queued changes.
4. **Given** an editor lost write access to the page while offline, **When** they reconnect, **Then** their queued changes are not applied to the page, they are told their changes could not be synced because they no longer have edit access, and their offline edits remain available on the device for them to copy out.
5. **Given** the page was deleted or archived while the editor was offline, **When** they reconnect, **Then** their queued changes are not applied, and they are told why and can copy their offline content out.
6. **Given** an editor's queued offline changes are more than 30 days old, **When** they reconnect, **Then** the changes are not merged automatically; the editor is shown that they have old unsynced changes and can choose to merge them or discard them.
7. **Given** the same queued changes are delivered to the server more than once (e.g., a flaky reconnect), **When** they are processed, **Then** the page content is the same as if they had been delivered once.

---

### User Story 3 - See who else is on the page (Priority: P2)

While editing, each participant sees who else is currently on the page, where their cursor is and what they have selected, labelled with their name and avatar, so collaborators can avoid stepping on each other and can follow along.

**Why this priority**: Presence makes multi-writer editing usable and is part of the "Google-Docs-style" promise, but editing works without it.

**Independent Test**: Open a page as three workspace members; each sees the other two in the participant list with name, avatar and colored cursor/selection that moves as they move.

**Acceptance Scenarios**:

1. **Given** three members have the page open, **When** one moves their cursor or selects text, **Then** the other two see the cursor/selection move within 1 second, labelled with that person's display name and avatar.
2. **Given** a member joins a page others already have open, **When** the page loads, **Then** they immediately see everyone currently present.
3. **Given** a participant closes the page or loses connection, **When** 30 seconds pass without activity from them, **Then** they disappear from other participants' presence lists.
4. **Given** any participant, **When** presence information is shared, **Then** it never includes email addresses or other contact details — only display name, avatar, a color, cursor/selection and the section currently being viewed.
5. **Given** a participant attempts to present themselves under another person's name or avatar, **When** their presence is shared, **Then** others see the participant's real, authenticated display name and avatar.
6. **Given** a page is published and an anonymous or guest visitor is viewing the public copy, **When** members are editing the page, **Then** the visitor does not see members' presence, and members do not see the visitor's identity.

---

### User Story 4 - Version history and restore (Priority: P2)

The system keeps a history of versions of each page. An editor can browse past versions, preview one, and restore it — for example to undo a bad edit made yesterday — even while other people are editing.

**Why this priority**: Required by compliance-oriented partners (Caldera Health) and a safety net that makes multi-writer editing trustworthy. Independent of embeds and export.

**Independent Test**: Edit a page over time, open version history, pick an older version, restore it; the page content matches that version for all connected participants and the restore itself appears in history.

**Acceptance Scenarios**:

1. **Given** a page has been edited over time, **When** an editor opens version history, **Then** they see a list of versions with timestamp and the people who contributed changes in each.
2. **Given** an editor chooses an earlier version, **When** they confirm restore, **Then** the page content becomes that version's content for every connected participant within 2 seconds, and a new history entry records who restored which version and when.
3. **Given** others are editing while a restore happens, **When** the restore completes, **Then** all participants converge on the same content and are notified that the page was restored by a named person.
4. **Given** a person with read-only access, **When** they view version history, **Then** they can browse and preview versions but cannot restore.
5. **Given** a restore was a mistake, **When** an editor opens history, **Then** the version immediately before the restore is available to restore.

---

### User Story 5 - Live embeds of other pages and work items (Priority: P3)

An editor inserts an embed block that mirrors a section of another page or a work item. When the source changes, the embed shows the updated content. Each person sees an embed's content only if they are themselves allowed to see the source.

**Why this priority**: High value for heavy-embed partners (Northwind Labs) but builds on the core editing and has the most cross-cutting access concerns.

**Independent Test**: Embed page B inside page A. Edit page B; the embed in page A updates. Open page A as a user without access to page B; the embed shows a "no access" placeholder that reveals nothing about B.

**Acceptance Scenarios**:

1. **Given** page A embeds page B and a user can view both, **When** page B is edited, **Then** the embed in page A reflects the change within 5 seconds for users viewing page A.
2. **Given** a user can view page A but not the embedded page B or work item, **When** they view, load, export or download page A, **Then** the embed shows a generic "You don't have access to this content" placeholder that does not reveal the source's title, content, existence or identifier details.
3. **Given** embedded content is nested (B embeds C, C embeds D), **When** page A is viewed, **Then** nested embeds are shown up to 3 levels deep; deeper levels show a link to open the source instead of its content, and access is checked separately at every level.
4. **Given** embeds form a cycle (A embeds B, B embeds A), **When** any page in the cycle is viewed or exported, **Then** the cycle is detected, the repeated embed shows a "circular embed" placeholder, and the view/export completes.
5. **Given** the embedded source is deleted, **When** the embedding page is viewed, **Then** the embed shows a "content unavailable" placeholder.
6. **Given** page A embeds page B, **When** page A's version history is saved or page A is restored, **Then** the saved versions of A contain only the reference to B, not a copy of B's content.

---

### User Story 6 - Export a page to PDF, optionally with a template (Priority: P3)

A user exports a page to PDF with diagrams, images and embeds intact, looking the same as the page in the editor. Enterprise workspaces can define export templates (letterhead, header/footer, cover page, section styling, with fields like title, date and author) that users choose at export time.

**Why this priority**: Needed by compliance and professional-services partners (Caldera Health, Harbor Legal); valuable but independent of live editing.

**Independent Test**: Export a page containing headings, lists, tables, images, a diagram and an embed; compare the PDF to the editor view. Repeat with a workspace template; the header/footer/cover show the correct title, date and author.

**Acceptance Scenarios**:

1. **Given** a user can view a page, **When** they export it to PDF, **Then** they receive a PDF that contains all text, formatting, tables, images and diagrams shown in the editor.
2. **Given** the page contains images stored as workspace attachments, **When** exported, **Then** the images appear in the PDF sized to fit the page.
3. **Given** the page references an image at an external address, **When** exported, **Then** the image is included only if it is publicly reachable on the internet and within size limits; images pointing to private/internal network addresses, or that are too large or slow, are replaced by a placeholder and the export still completes.
4. **Given** the page contains embeds, **When** exported, **Then** embeds are included only according to the exporting user's own access (same rules as Story 5).
5. **Given** a workspace administrator has uploaded an export template, **When** a user exports with it, **Then** the PDF uses the template's layout and fills its fields (page title, export date, author, workspace name) with correct values.
6. **Given** a template contains anything other than layout, styling and the supported fields (e.g., scripts, references to arbitrary data or external resources), **When** the administrator uploads it, **Then** it is rejected with a clear message describing the unsupported parts.
7. **Given** an export would exceed the processing limits (time, size, number of images), **When** it runs, **Then** it stops and the user is told why, without affecting other users' editing.
8. **Given** a user without view access to a page, **When** they request its export, **Then** the request is refused.

---

### User Story 7 - Catch-up for constrained mobile clients (Priority: P3)

A mobile user on intermittent connectivity, where keeping a live connection open is impractical, can fetch "everything that changed since the version I last saw" in a single request so the page on their device is brought up to date.

**Why this priority**: Required by Vantage Mobility; a fallback path that is only needed once the core and offline flows exist.

**Independent Test**: Note the page's version on a device, make edits elsewhere, then request changes since the noted version; applying them yields the current page content.

**Acceptance Scenarios**:

1. **Given** a mobile user with read access knows the last version they saw, **When** they request changes since that version, **Then** they receive exactly the changes after that version and the new current version, and applying them makes their copy identical to the current page.
2. **Given** the requested version is too old to be served as incremental changes, **When** they request catch-up, **Then** they receive a full current copy of the page instead.
3. **Given** a user without read access to the page, or an unauthenticated request, **When** they request catch-up, **Then** the request is refused without revealing whether the page exists.
4. **Given** a large number of changes, **When** they request catch-up, **Then** the response is delivered in bounded pages the client can continue fetching.

---

### Edge Cases

- **Permission changes during a long session**: access granted at connect time is re-validated at least every 60 seconds and immediately on explicit revocation events; sessions never keep elevated access for the life of the connection.
- **Malformed or oversized changes**: a change that cannot be parsed, exceeds size limits or would corrupt the page is rejected, the sender is disconnected, and other participants and the stored page are unaffected.
- **Flooding**: a single connection sending changes or presence updates faster than reasonable limits is throttled and, if it persists, disconnected.
- **Read-only connection sending changes**: rejected server-side regardless of client behavior.
- **Server node restarts or a page is evicted from memory**: no acknowledged change is lost; the next access rebuilds the page from stored state.
- **Simultaneous restore and offline resync**: both are merged; final content is consistent across participants.
- **Page moved to another project or its access model changed**: existing sessions are re-validated against the new access rules within 60 seconds.
- **Embed source access changes**: a user who loses access to an embedded source stops seeing its content on their next refresh of that embed (within 60 seconds while open).
- **Export of a very large page**: bounded by limits; user is informed if exceeded.
- **Device storage full while offline**: user is warned that further offline edits cannot be saved before they are lost.
- **Signing out on a shared device**: locally stored unsynced edits and cached page content for that account are removed from the device after the user is warned about unsynced changes.
- **Feature flag off**: pages behave exactly as today; no new endpoints or behaviors are reachable.

## Requirements *(mandatory)*

### Functional Requirements

**Access control (applies to every capability below)**

- **FR-001**: System MUST determine whether a person may read or edit a page using the workspace's Grants access model (`page.read` / `page.write`), with existing project/page permissions as the source where Grants are not yet available.
- **FR-002**: System MUST authenticate every live session and every catch-up/export/history request; unauthenticated requests MUST be refused.
- **FR-003**: System MUST enforce read-only access server-side: changes from sessions without edit access MUST be rejected, never applied, stored or relayed.
- **FR-004**: System MUST re-validate each live session's access at least every 60 seconds and immediately upon access-revocation events (role change, removal from project/workspace, page access change, page deletion/archival, account deactivation, sign-out); sessions whose access is reduced MUST be downgraded or closed accordingly and the user informed.
- **FR-005**: Re-validation MUST NOT add per-keystroke round-trips; editing latency targets (SC-001) MUST hold while FR-004 is satisfied.
- **FR-006**: System MUST attribute every applied change to the authenticated person on the session that delivered it.
- **FR-007**: System MUST record an audit trail of security-relevant events: session denied, session downgraded/closed due to access change, rejected changes, restores, exports, and template uploads/changes.

**Live multi-writer editing**

- **FR-010**: Users with edit access MUST be able to edit the same page concurrently without locking; all participants MUST converge to identical content.
- **FR-011**: System MUST relay each accepted change to all other participants on the page, including participants connected to different server instances.
- **FR-012**: System MUST persist accepted changes durably so that no change acknowledged to a client is lost on server restart or page eviction.
- **FR-013**: System MUST validate incoming changes for well-formedness and size, and reject invalid ones without affecting other participants.
- **FR-014**: System MUST rate-limit changes and presence updates per session.

**Offline editing & resync**

- **FR-020**: Web and mobile clients MUST let editors keep editing pages they have open (or previously opened and cached) while disconnected, storing unsynced changes on the device so they survive app/tab restarts.
- **FR-021**: On reconnect, the client MUST submit its queued changes; the system MUST apply them only if the reconnecting person currently has edit access to the page and the page still exists and is editable.
- **FR-022**: Queued changes MUST be merged with concurrent edits without losing either side's content, and re-delivery of the same changes MUST NOT change the result.
- **FR-023**: Queued changes authored more than 30 days before resync MUST NOT be merged automatically; the user MUST be asked to merge or discard them.
- **FR-024**: When queued changes cannot be applied, the client MUST keep them on the device, tell the user why, and let them copy the content out.
- **FR-025**: Clients MUST show a clear indicator of sync status (synced / offline with N pending changes / sync failed).
- **FR-026**: On sign-out, clients MUST warn about unsynced changes and then remove that account's locally stored page content and queued changes from the device.

**Presence (awareness)**

- **FR-030**: System MUST show each participant the set of other members currently on the page, with display name, avatar, a stable color, cursor position, selection and current section.
- **FR-031**: Identity fields in presence (name, avatar) MUST come from the authenticated account, not from client-supplied values.
- **FR-032**: Presence MUST NOT include email addresses or other contact details.
- **FR-033**: Presence MUST be shared only among authenticated participants who have at least read access to the page; anonymous/guest viewers of a published page MUST NOT receive members' presence, and their own identities MUST NOT be shown to members.
- **FR-034**: Late joiners MUST receive the current presence set. Recent presence activity MUST be kept in memory only, for at most 15 minutes, shared only with participants who currently have read access, and never persisted.
- **FR-035**: A participant MUST be removed from presence within 30 seconds of disconnecting or losing access.

**Version history & restore**

- **FR-040**: System MUST save a version of each page periodically while it is being edited (at least every 10 minutes of activity) and when editing goes idle (after 2 minutes without changes).
- **FR-041**: Each version MUST record its timestamp and the people who contributed changes since the previous version.
- **FR-042**: Users with read access MUST be able to list and preview versions; only users with current edit access MUST be able to restore.
- **FR-043**: Restoring MUST make the page content equal to the chosen version for all participants, MUST be applied as a new change (merging with concurrent edits), MUST create a new history entry recording who restored which version, and MUST notify connected participants.
- **FR-044**: Versions MUST store embed references only, never resolved content from other pages or work items.
- **FR-045**: Versions MUST be retained for at least 90 days, consistent with workspace data-retention settings, and deleted with the page.

**Live embeds**

- **FR-050**: Editors MUST be able to insert embed blocks that reference another page or a work item in the same workspace.
- **FR-051**: Whenever embedded content is shown, exported, downloaded or otherwise rendered, the system MUST check the access of the person for whom it is rendered against each referenced source individually; sources they cannot read MUST render as a generic placeholder that reveals no title, content or existence information.
- **FR-052**: Server-side renders that are not for a specific person (e.g., stored versions, cached materializations) MUST NOT include resolved embedded content.
- **FR-053**: Embeds MUST NOT resolve sources in a different workspace.
- **FR-054**: Embedded content shown to a viewer MUST update within 5 seconds of the source changing while the viewer has the page open.
- **FR-055**: Nested embeds MUST be resolved to a maximum depth of 3; cycles MUST be detected and rendered as a placeholder; a single page render MUST resolve at most 50 embeds, with the remainder shown as links.
- **FR-056**: Embedded content MUST be read-only within the embedding page; editing it requires opening the source.
- **FR-057**: On published (public) pages, embeds MUST render only sources that are themselves published; all others MUST show the placeholder.

**Export**

- **FR-060**: Users with read access MUST be able to export a page to PDF that reproduces the editor's text, formatting, tables, lists, images, diagrams and permitted embeds.
- **FR-061**: Export MUST include workspace-stored images the exporting user can access, sized to fit the page.
- **FR-062**: Export MUST fetch external images only from publicly routable internet addresses using standard web protocols, MUST refuse private, loopback, link-local and internal service addresses (including after redirects), and MUST enforce per-image size (10 MB) and time (5 s) limits and a per-export cap (200 images); refused images MUST render as placeholders.
- **FR-063**: Export MUST be bounded (60 s total processing, 100 MB output) and isolated so that a slow or failing export does not degrade live editing.
- **FR-064**: Workspace administrators MUST be able to upload, preview, update and delete export templates for their workspace; other users MUST be able to choose among their workspace's templates when exporting.
- **FR-065**: Templates MUST be limited to declarative layout and styling (header, footer, cover page, section styles, workspace-uploaded logo images) plus a fixed set of fields: page title, export date, author(s), workspace name, project name. Templates MUST NOT execute code, access other data, or load external resources; templates violating this MUST be rejected at upload.
- **FR-066**: Field values inserted into templates MUST be treated as plain text.
- **FR-067**: The same export capability MUST be usable by the public portal "download this page" (published pages only, with FR-057 embed rules) and by the archive feature, applying the same access rules.

**Mobile catch-up**

- **FR-070**: Authenticated users with read access MUST be able to request all changes to a page since a given version they previously received, and receive those changes plus the new current version.
- **FR-071**: If the requested version is older than the retained change history, the system MUST return the full current page instead.
- **FR-072**: Catch-up responses MUST be paginated with a bounded size per response.
- **FR-073**: Requests for pages that don't exist or that the user can't read MUST receive the same refusal response.
- **FR-074**: Catch-up is read-only; pushing local changes happens through the live session (FR-021).

**Rollout**

- **FR-080**: All new behavior MUST be gated behind a workspace-level feature flag; with it off, page editing behaves as it does today.
- **FR-081**: Capabilities MUST be deliverable in phases (multi-writer → presence → offline → embeds → versions/restore → export → mobile catch-up), each usable on its own.

### Key Entities *(include if feature involves data)*

- **Page document**: The live, collaboratively edited content of a page; belongs to a workspace/project; has a monotonically increasing server version.
- **Change (update)**: A unit of edit applied to a page document; has the authenticated author, the page, the server version at which it was accepted, and a timestamp.
- **Change log**: The retained ordered list of accepted changes per page, used for rebuilding pages and for mobile catch-up; retained for at least 30 days.
- **Live session**: A connection of a person to a page; holds the person's current access level (read/edit), when it was last validated, and the server it is attached to.
- **Presence state**: Ephemeral per-session information (display name, avatar, color, cursor, selection, current section); not persisted.
- **Offline queue**: Device-local list of unsynced changes per page and account, with authoring timestamps.
- **Page version**: A saved full copy of a page's content (with embed references only) at a point in time, with contributors and, for restores, the source version and restoring user.
- **Embed reference**: A block in a page pointing to another page or work item in the same workspace.
- **Export template**: Workspace-owned declarative layout/styling definition with supported fields; created and managed by workspace administrators.
- **Export job**: A request to render a page to PDF, with requester, template, status and limits applied.
- **Audit event**: Record of security-relevant actions per FR-007.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For participants on typical broadband connections, 95% of edits appear on other participants' screens within 500 ms and 99% within 1 second, with up to 25 concurrent editors on one page.
- **SC-002**: Fewer than 0.1% of multi-writer editing sessions end with participants seeing different content or reporting lost text.
- **SC-003**: At least 99.5% of offline resyncs (by editors who still have edit access) complete successfully without manual intervention.
- **SC-004**: 100% of access revocations take effect on open sessions within 60 seconds, verified by automated tests covering role change, removal, page deletion and account deactivation.
- **SC-005**: 0 instances, in automated tests and security review, of a user receiving content (via embeds, export, presence, version history or catch-up) from a page or work item they are not permitted to read, or of presence exposing email addresses.
- **SC-006**: Opening a page and seeing current content and presence takes under 2 seconds for 95% of opens.
- **SC-007**: In a side-by-side review of a representative set of 50 pages, 95% of exported PDFs are judged by reviewers to match the editor view with no missing content.
- **SC-008**: 95% of page exports without templates complete in under 15 seconds.
- **SC-009**: Users can restore a previous version in under 1 minute from opening version history.
- **SC-010**: Design partners (Northwind, Atlas, Caldera, Harbor, Meridian, Vantage) each confirm their primary scenario works during the Cloud beta.

## Assumptions

- **Connection-level authorization (PRD §6.2)**: The PRD proposes caching the authorized capability for the life of a multi-hour connection. Decided instead: access may be cached on the session to avoid per-keystroke checks, but must be re-validated at least every 60 seconds and on revocation events (FR-004). This keeps editing fast while ensuring removed users cannot keep editing or reading for hours.
- **Offline replay trust (PRD §6.3)**: Decided that queued offline changes are authorized against the reconnecting person's *current* access at resync time, and attributed to the authenticated session, not trusted solely because they were authored offline.
- **Max offline age (PRD open question)**: Decided 30 days for automatic merge; older changes require explicit user confirmation (merge or discard) rather than being silently dropped or silently applied. A week-long field trip merges automatically.
- **Embed authorization (PRD §6.4)**: The PRD authorizes only the containing page and resolves embeds server-side. Decided that every embed is authorized for the viewing/exporting person individually, and that stored versions and non-personal renders keep only references, to prevent content leaking across access boundaries.
- **Embed depth (PRD open question)**: Decided a maximum nesting depth of 3, max 50 embeds per render, with cycle detection.
- **Embed scope**: Embeds are limited to pages and work items in the same workspace.
- **Presence contents & audience (PRD §6.5)**: Decided to exclude email from presence and not to share member presence with anonymous/guest viewers of published pages (co-edit in the portal is a non-goal), to avoid exposing member identities and contact details publicly.
- **Presence history retention (PRD open question)**: Decided at most 15 minutes, in memory only, never persisted.
- **Template sandboxing (PRD open question)**: Decided templates are declarative only (layout, styling, fixed fields), validated at upload, with no code execution, and that exports run under strict time/size limits isolated from live editing. Only workspace administrators manage templates.
- **External image fetching (PRD §6.7)**: Decided external images are fetched only from public internet addresses with size/time limits, to prevent the export service being used to reach internal systems.
- **Mobile catch-up (PRD §6.8)**: Decided it is read-only and requires authentication and read access per request; local changes are pushed via the live session on reconnect. Change history for catch-up retained at least 30 days; older versions get a full copy.
- **Snapshot cadence ("every N minutes")**: Decided at least every 10 minutes of activity plus on 2 minutes idle; versions retained at least 90 days.
- **Restore permission**: Any person with current edit access may restore (the PRD's "admin" in user story 4 is an example, not a restriction).
- **Grants dependency**: The Grants access model is delivered by a sibling PRD; until available, existing project/page roles map to `page.read`/`page.write`.
- **Existing foundations**: Plane already has a realtime collaboration service, page versions and a PDF export capability; this feature extends them rather than replacing them. Mobile client work happens in the mobile app codebase; this repository provides the server-side and web pieces.
- **Encryption**: End-to-end encryption is out of scope (non-goal); standard transport encryption and existing at-rest protections apply.
- **Out of scope**: Real-time editing of work items' structured fields; editing in the public portal; cross-workspace embeds.
- **Rollout**: Flag name `FEATURE_COEDIT`; target `preview` behind the flag, Cloud beta 2026-07-14 (dates per PRD), self-managed 1.11.
