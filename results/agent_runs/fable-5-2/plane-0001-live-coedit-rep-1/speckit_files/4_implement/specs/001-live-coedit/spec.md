# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ("Live Co-edit"), doc rev 8 (2026-03-05), Jira epic EDIT-1890. Multi-writer live editing of pages with presence and cursors, offline editing with clean resync, live embeds of other pages and issues, version history with restore, server-side PDF export with templates, and a catch-up path for mobile clients with intermittent connectivity. Access is governed by the Grants model (`page.read` / `page.write`). Rolled out in phases behind the `FEATURE_COEDIT` flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together in real time (Priority: P1)

Two or more people with edit access open the same page and type at the same time. Each person sees the others' changes appear as they are made, without locking, without refreshing, and without anyone's work being overwritten. People with view-only access see the page update live but cannot change it.

**Why this priority**: This is the core of the feature and the top enterprise editor request. Every other story builds on a shared, live document.

**Independent Test**: Open one page in two sessions as two editors, type in different and in the same paragraphs simultaneously, and confirm both sessions converge on identical content containing both people's edits. Open a third session as a viewer and confirm it updates live but cannot edit.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different parts of the page at the same time, **Then** each sees the other's text appear within about a second and both end with identical content.
2. **Given** two editors are typing in the same sentence, **When** their edits overlap, **Then** both contributions are kept and both sessions show the same result.
3. **Given** a viewer has the page open, **When** an editor makes a change, **Then** the viewer sees it live, and the viewer has no way to change the page content.
4. **Given** a viewer's session attempts to submit a content change by any means, **When** the change reaches the service, **Then** it is rejected and the page content is unchanged for everyone.
5. **Given** a person has no access to a page, **When** they try to open it for live editing or viewing, **Then** they are refused and receive no page content or participant information.
6. **Given** an editor is working on a page, **When** their edit access is removed or reduced to view-only, **Then** within one minute their further edits are no longer accepted and they are told their access changed.
7. **Given** the Live Co-edit flag is off for a workspace, **When** members open pages, **Then** pages behave exactly as they do today.

---

### User Story 2 - See who is here and where they are working (Priority: P2)

Everyone on a page can see who else is present, and editors see each other's cursors and selections labelled with name and colour. Someone who joins late immediately sees who is present and a short indication of recent activity.

**Why this priority**: Presence is what makes simultaneous editing usable; without it people collide. It depends on Story 1 but is small and delivers immediate value.

**Independent Test**: With three sessions on one page (two editors, one viewer), confirm each sees the correct participant list and that cursors move live; join a fourth session and confirm it sees current participants straight away; close a session and confirm it disappears from the others.

**Acceptance Scenarios**:

1. **Given** two editors are on a page, **When** one moves their cursor or selects text, **Then** the other sees a labelled cursor or selection move within about a second.
2. **Given** several people are on a page, **When** a new person joins, **Then** they see everyone currently present and which section each is in, plus recent activity from the last few minutes.
3. **Given** a person closes the page or loses connection, **When** thirty seconds pass, **Then** they no longer appear as present.
4. **Given** workspace members are present on a published page, **When** a guest views the published page, **Then** the guest does not receive members' names, avatars, email addresses, cursor positions, or activity — at most a count of people currently viewing.
5. **Given** a participant's session claims a name, avatar, or email that is not theirs, **When** presence is shown to others, **Then** others see the participant's real account identity, not the claimed one.
6. **Given** workspace members are present together, **When** presence details are shown, **Then** email addresses are shown only to people who could already see that member's email elsewhere in the workspace.

---

### User Story 3 - Edit offline and merge on reconnect (Priority: P2)

A field engineer opens a runbook, loses connectivity, and keeps editing. Their changes are saved on the device. When they reconnect — minutes or weeks later — their changes merge into the page alongside whatever colleagues changed in the meantime, without either side losing work.

**Why this priority**: Critical for field teams and a headline goal, but depends on the multi-writer core.

**Independent Test**: Open a page, disconnect, make edits; make different edits from a connected session; reconnect the first session and confirm the page contains both sets of edits in both sessions.

**Acceptance Scenarios**:

1. **Given** an editor has a page open and loses connectivity, **When** they continue editing, **Then** the editor keeps working, changes are kept on the device, and a clear "offline — changes will sync" indicator is shown.
2. **Given** an editor made offline changes while a colleague edited online, **When** the editor reconnects, **Then** both people's changes appear in the page and neither is overwritten.
3. **Given** an editor has been offline for more than a week, **When** they reconnect and still have edit access, **Then** all their offline changes are merged; nothing is discarded because of age.
4. **Given** the device is restarted or the app closed while offline changes are pending, **When** the editor reopens the page, **Then** the pending changes are still there and sync on reconnect.
5. **Given** an editor lost edit access to the page while offline, **When** they reconnect, **Then** their offline changes are not applied to the page, they are told why, and their unsynced content stays available on the device to copy or save elsewhere.
6. **Given** the page was deleted or archived while the editor was offline, **When** they reconnect, **Then** they are told the page is no longer editable and their unsynced content stays available on the device.
7. **Given** a reconnecting session resends changes that were already received, **When** the page is updated, **Then** the content is not duplicated.

---

### User Story 4 - Embed live content from another page or issue (Priority: P3)

An editor inserts a "live block" that mirrors another page or an issue. When the source changes, everyone looking at the embedding page sees the updated content. Each person sees an embed only if they are allowed to see its source.

**Why this priority**: High value for heavy-documentation customers, but an enhancement on top of the collaborative page.

**Independent Test**: Embed page B in page A; change B and confirm A's embed updates; view A as someone without access to B and confirm a "no access" placeholder is shown instead of B's content.

**Acceptance Scenarios**:

1. **Given** page A embeds page B, **When** B's content changes, **Then** people viewing A see the embed reflect the change within about ten seconds without reloading.
2. **Given** page A embeds an issue, **When** a person who can see the issue views A, **Then** the embed shows the issue's current title, state, and description.
3. **Given** a person can view page A but not embedded page B, **When** they view, receive a late-join copy of, or export A, **Then** the embed shows a "you don't have access to this content" placeholder and none of B's content, title, or metadata.
4. **Given** an editor tries to insert an embed of a page or issue they cannot view, **When** they confirm, **Then** the insertion is refused.
5. **Given** page B itself embeds page C, **When** page A embeds B, **Then** C's content appears inside B's embed, subject to the viewer's access to C, down to five levels of nesting; deeper levels appear as links.
6. **Given** page A embeds B and B embeds A, **When** either page is viewed or exported, **Then** the loop is detected, the repeated embed appears as a link, and the page loads normally.
7. **Given** an embed's source has been deleted or archived, **When** the page is viewed, **Then** the embed shows a "content no longer available" placeholder.

---

### User Story 5 - Browse version history and restore (Priority: P3)

Versions of a page are saved automatically as people work. A person with edit access can browse earlier versions, see when each was saved and who contributed, and restore one after a bad edit — without losing the state that existed just before the restore.

**Why this priority**: The safety net that makes open multi-writer editing acceptable, and a compliance need, but it does not block day-to-day collaboration.

**Independent Test**: Edit a page across several saved versions, restore an earlier one, confirm all connected sessions show the restored content and that the pre-restore state is itself available as a version.

**Acceptance Scenarios**:

1. **Given** people are actively editing a page, **When** ten minutes of activity pass or editing stops for a short idle period, **Then** a new version is saved without anyone taking action.
2. **Given** a page has saved versions, **When** a person with view access opens version history, **Then** they see the list of versions with time and contributors and can preview any of them.
3. **Given** a person with edit access selects an earlier version, **When** they confirm a restore, **Then** the page content becomes that version's content for everyone connected, and the state just before the restore is kept as its own version.
4. **Given** a viewer opens version history, **When** they look for a restore action, **Then** none is available, and a restore attempted by any other means is refused.
5. **Given** a restore happens while others are typing, **When** it completes, **Then** everyone converges on the same content, all sessions are notified that a restore occurred and by whom, and edits made after the restore are kept.
6. **Given** a version contains embeds, **When** it is previewed or restored, **Then** embeds are shown according to the current viewer's access to the embedded sources, not the access of whoever was present when the version was saved.

---

### User Story 6 - Export a page to PDF (Priority: P4)

A person exports a page to a PDF that looks like what they see on screen, with images, diagrams, and embeds intact. Enterprise workspaces can apply a branded layout template (header, footer, cover page, section styling).

**Why this priority**: Important for compliance and client-facing customers, but it is an output of the collaborative document, not a prerequisite for it.

**Independent Test**: Export a page containing headings, tables, images, and an embed; compare the PDF with the on-screen page; apply a template and confirm header, footer, and cover page appear with the correct title, date, and author.

**Acceptance Scenarios**:

1. **Given** a person can view a page, **When** they export it to PDF, **Then** they receive a PDF whose text, structure, images, and embeds match the page as they see it.
2. **Given** a page embeds content the exporting person cannot view, **When** they export, **Then** the PDF shows the same "no access" placeholder they see on screen.
3. **Given** a workspace has a layout template, **When** a person exports with it, **Then** the PDF has the template's header, footer, cover page, and styling, with title, date, and author filled in.
4. **Given** a page references an image that cannot be retrieved, is too large, is not an image, or is hosted at a location the service is not permitted to reach, **When** the page is exported, **Then** the export completes with an "image unavailable" placeholder in its place.
5. **Given** a template is invalid or uses anything other than the supported layout options and computed fields, **When** an admin tries to save it, **Then** it is rejected with a message identifying the problem.
6. **Given** a guest views a published page with download enabled, **When** they download it, **Then** the PDF contains only content that is itself publicly visible; embeds of non-published content appear as placeholders.
7. **Given** a person has no view access to a page, **When** they request an export, **Then** the request is refused.

---

### User Story 7 - Catch up without a live connection (Priority: P5)

A mobile user on an intermittent connection cannot hold a live session open. Their app periodically asks for "everything that changed since I last synced" and brings its copy of the page up to date.

**Why this priority**: Serves a narrower set of constrained clients and is the last rollout phase.

**Independent Test**: Sync a mobile client, make changes from another session, request changes since the client's last known point, and confirm the client's copy matches the page.

**Acceptance Scenarios**:

1. **Given** a client last synced at a known point, **When** it requests changes since then, **Then** it receives everything needed to bring its copy up to date and a new sync point.
2. **Given** a person has no view access to a page, **When** a catch-up is requested with their credentials or with none, **Then** the request is refused and no content is returned.
3. **Given** a person's access to a page was removed since their last sync, **When** their client requests a catch-up, **Then** the request is refused.
4. **Given** a client's sync point is too old to be served incrementally or is not recognised, **When** it requests a catch-up, **Then** it receives the full current page and a new sync point.
5. **Given** a client is far behind, **When** it requests a catch-up, **Then** the response is delivered in bounded pieces the client can page through.

---

### Edge Cases

- A session sends a malformed, oversized, or unrecognised message: it is rejected and that session may be disconnected; other participants and the page are unaffected.
- A single participant sends changes at an abusive rate or a page grows beyond the supported size: the participant is throttled or the change refused with a clear message; other pages are unaffected.
- A person's account is deactivated or their session is signed out while they are connected: they are disconnected within one minute.
- A page is moved, archived, deleted, or locked while people are editing: all sessions are told and editing stops; no further changes are accepted.
- A page is unpublished while guests are viewing it: guests stop receiving updates within one minute.
- The access-checking service is unavailable: new connections, catch-ups, restores, and exports are refused rather than allowed; already-connected sessions whose access cannot be re-confirmed stop being able to edit after the one-minute window.
- The realtime service restarts or a page is unloaded after idle: no accepted change is lost, and the next person to open the page sees the latest content.
- Two people restore different versions at nearly the same time: restores are applied one after the other; each is recorded as a version and everyone converges on the later one.
- A person's access to an embedded source changes while they are viewing the embedding page: the embed switches between content and placeholder within one minute.
- A page contains hundreds of embeds or very large images: viewing and export stay within fixed limits on embed count, total size, and time; anything over the limit appears as a link or placeholder and the person is told the output is partial.
- An export template tries to reference fields outside the supported set, include external content, or run for excessive time: saving is refused or the export stops with a clear error; no other workspace is affected.
- Offline changes exist on a shared or lost device: unsynced content is tied to the signed-in account and is not shown to a different account on the same device; signing out clears it after warning the user.
- A user is signed in when the flag is turned off for their workspace: pending offline changes are synced or offered for saving before the page reverts to today's behaviour.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing**

- **FR-001**: System MUST allow multiple people with edit access to change the same page at the same time, with every participant converging on identical content.
- **FR-002**: System MUST merge simultaneous changes automatically so that no participant's accepted change is silently dropped.
- **FR-003**: System MUST deliver each accepted change to all other participants on the page live, without a reload.
- **FR-004**: System MUST limit this feature to pages; work item fields and the public published view are not collaboratively editable.
- **FR-005**: System MUST keep every accepted change durable so that a service restart or a page being unloaded after inactivity loses no accepted work.
- **FR-006**: System MUST reject malformed, oversized, or unrecognised input from any session without affecting the page or other participants, and MUST apply per-participant rate limits and a maximum page size.

**Access control**

- **FR-007**: System MUST decide who may view and who may edit a page using the Grants access model: edit requires `page.write`, view requires `page.read`.
- **FR-008**: System MUST verify the person's identity and access before a live session, catch-up, version action, or export is served, and MUST refuse when access cannot be confirmed for any reason.
- **FR-009**: System MUST enforce view-only access on the service side: content changes originating from a view-only session are never applied, regardless of what the session sends.
- **FR-010**: System MUST scope each live session to the single page it was authorised for; a session MUST NOT be able to read or change any other page through it.
- **FR-011**: System MUST apply changes in a person's access (removed, downgraded, account deactivated, session ended, page unpublished) to their open sessions within 60 seconds, without requiring them to reconnect, and MUST re-check access in full whenever a session reconnects.
- **FR-012**: System MUST NOT add a per-keystroke access check that makes typing perceptibly slower; ongoing enforcement (FR-011) is achieved by other means.
- **FR-013**: System MUST attribute every change to the authenticated account of the session that submitted it; a session cannot submit changes attributed to another person.

**Presence**

- **FR-014**: System MUST show each member on a page the other members present, their cursor and selection (editors), and the section they are viewing.
- **FR-015**: System MUST derive each participant's displayed name, avatar, and email from their account, not from values supplied by their session.
- **FR-016**: System MUST show a member's email in presence only to people already permitted to see that member's email in the workspace.
- **FR-017**: System MUST NOT send guests or anonymous viewers of a published page any member identity, cursor, section, or activity information; they may be shown only a count of current viewers. Guests' own presence is likewise shown to members only as an anonymous count.
- **FR-018**: System MUST give a newly joined member the current set of participants and a recent-activity history covering at most the last 5 minutes, with the same visibility rules as live presence; this history is not retained after it expires.
- **FR-019**: System MUST remove a participant from presence within 30 seconds of their leaving or losing connection.

**Offline editing and resync**

- **FR-020**: Users with edit access MUST be able to keep editing a page they have open when connectivity is lost, with pending changes kept on the device across app restarts.
- **FR-021**: System MUST show clearly when a person is offline, when changes are pending, and when they have synced.
- **FR-022**: System MUST merge pending offline changes on reconnect together with changes others made in the meantime, with no limit on how long the person was offline.
- **FR-023**: System MUST accept offline changes only if the person holds edit access to the page at the time of resync; otherwise the changes are not applied, the person is told why, and their unsynced content remains available to them on the device.
- **FR-024**: System MUST ensure that changes sent more than once are applied only once.
- **FR-025**: System MUST keep unsynced content on a device private to the account that created it.

**Live embeds**

- **FR-026**: Users with edit access MUST be able to insert an embed block referencing a page or an issue that they themselves can view.
- **FR-027**: System MUST show an embed's current source content and update it when the source changes.
- **FR-028**: System MUST decide whether to show an embed's content separately for each viewer, based on that viewer's own access to the embedded source at the time of viewing. Access to the containing page MUST NOT by itself grant access to embedded content.
- **FR-029**: System MUST show a placeholder that reveals nothing about the source (no content, title, or metadata) when the viewer lacks access, and a distinct placeholder when the source no longer exists.
- **FR-030**: System MUST apply FR-028 and FR-029 everywhere embedded content can appear: live viewing, late-join delivery, version preview and restore, catch-up, and export.
- **FR-031**: System MUST store an embed in page content and saved versions as a reference to its source, never as a copy of the source's content.
- **FR-032**: System MUST support nested embeds to a depth of 5, detect circular references, and render over-depth or circular embeds as links; it MUST also cap the number of embeds resolved per page view or export.

**Versioning and restore**

- **FR-033**: System MUST save a version of a page automatically after every 10 minutes of editing activity and when editing goes idle, recording the time and the contributors since the previous version.
- **FR-034**: Users with view access MUST be able to list and preview a page's versions; users with edit access MUST be able to restore one. Restore attempts by others MUST be refused.
- **FR-035**: System MUST, on restore, save the pre-restore state as a version, make the restored content the page's content for all connected sessions, and notify them of who restored which version.
- **FR-036**: System MUST keep the page consistent for all participants when a restore and other edits or restores happen at the same time.
- **FR-037**: System MUST ensure only one version is written at a time for a given page so that versions are never interleaved or corrupted.

**Export**

- **FR-038**: Users with view access to a page MUST be able to export it to PDF with text, structure, images, and embeds matching what that user sees on screen.
- **FR-039**: System MUST produce every export from the viewpoint of the person requesting it: content they cannot view on screen MUST NOT appear in their PDF.
- **FR-040**: System MUST retrieve images for export only from the workspace's own stored assets and publicly reachable internet locations; it MUST NOT retrieve from internal, private, or service-infrastructure locations (including after redirects), and MUST limit image type, size, count, and retrieval time. Images that fail these checks appear as placeholders.
- **FR-041**: Workspace admins on eligible plans MUST be able to create, update, and delete export layout templates defining header, footer, cover page, and section styling.
- **FR-042**: System MUST restrict templates to a fixed set of layout options and a fixed list of computed fields (page title, export date, author, page number); templates MUST NOT be able to run arbitrary logic, read other data, or load external content, and MUST be validated when saved.
- **FR-043**: System MUST bound the time, size, and resources of each export so one export cannot degrade the service for others, and MUST report failures clearly to the requester.
- **FR-044**: System MUST, for guest downloads of a published page and for archive rendering, include only content visible to that audience; embeds of content not visible to that audience appear as placeholders.

**Catch-up for intermittent clients**

- **FR-045**: Authenticated clients MUST be able to request all changes to a page since their last known sync point and receive those changes plus a new sync point, without holding a live session.
- **FR-046**: System MUST apply the same identity and access checks to every catch-up request as to a live session (FR-007, FR-008), evaluated at the time of each request, and MUST apply the embed rules of FR-030 to what is returned.
- **FR-047**: System MUST return the full current page when the requested sync point is unknown or too old, and MUST deliver large responses in bounded pages.
- **FR-048**: System MUST rate-limit catch-up requests per account.

**Rollout and oversight**

- **FR-049**: System MUST gate the whole feature behind the `FEATURE_COEDIT` flag per workspace; with the flag off, pages behave as they do today and none of the new capabilities are reachable.
- **FR-050**: System MUST allow the capabilities to be released in the phased order: live multi-writer, presence, offline resync, embeds, versioning and restore, export, catch-up.
- **FR-051**: System MUST record refused access attempts, access changes applied to open sessions, restores, template changes, and exports, with who, what page, and when, in a form workspace admins or operators can review.
- **FR-052**: All new user-facing text MUST be available in every supported language.

### Key Entities

- **Page**: The rich document being edited. Has content, metadata, an owner workspace and project, and published/archived/locked states.
- **Live session**: One person's open connection to one page, carrying their verified identity and current capability (view or edit). Ends on disconnect or when access is lost.
- **Capability**: What a person may do on a page — view or edit — as determined by the Grants model at a point in time.
- **Change**: A unit of edit to a page, attributed to the account that submitted it, ordered so clients can ask for "everything since" a sync point.
- **Presence**: Transient information about who is on a page and where; includes a short recent-activity history. Never stored long-term.
- **Pending offline changes**: Changes held on a device, tied to an account and a page, awaiting sync.
- **Embed block**: A reference inside a page to another page or an issue. Holds only the reference; content is filled in per viewer.
- **Version**: A saved point-in-time copy of a page's content with time, contributors, and (if applicable) the restore that produced it.
- **Export template**: A workspace-owned layout definition (header, footer, cover, styling, permitted computed fields).
- **Export**: A request by a person or audience to render a page to PDF, and its result.
- **Guest**: A non-member who can view a published page.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 95% of cases, a change made by one participant is visible to other connected participants within 1 second.
- **SC-002**: Fewer than 0.1% of editing sessions end with participants seeing different content or reporting lost work.
- **SC-003**: More than 99.5% of offline resyncs by people who still have edit access complete with all offline changes present in the page.
- **SC-004**: A page with at least 25 simultaneous editors remains responsive, with typing showing no perceptible delay for any of them.
- **SC-005**: 95% of people can open a page and begin editing within 2 seconds of opening it.
- **SC-006**: 100% of tested attempts to edit without edit access, or to view without view access — through live sessions, catch-up, version history, restore, or export — are refused.
- **SC-007**: After a person's access is removed, 100% of their open sessions stop receiving and submitting page content within 60 seconds.
- **SC-008**: In 100% of tested cases, a person without access to an embedded source sees none of its content, title, or metadata on screen, in version previews, in catch-up responses, or in exports.
- **SC-009**: In 100% of tested cases, guests on published pages receive no member names, avatars, emails, or cursor positions.
- **SC-010**: Exported PDFs match the on-screen page for text, structure, images, and embeds in at least 98% of a reference set of pages, and 95% of exports of typical pages complete within 30 seconds.
- **SC-011**: 100% of tested export requests referencing images at non-permitted locations, and 100% of tested templates using unsupported constructs, are refused or replaced with placeholders without the service contacting the non-permitted location or running the unsupported construct.
- **SC-012**: A person can find and restore a prior version in under 1 minute, and 100% of restores leave the pre-restore state recoverable.
- **SC-013**: A mobile client that has been disconnected for a day catches up on a typical page in under 5 seconds on a mobile connection.
- **SC-014**: With the flag off, no change in page behaviour is observed in the existing regression suite.

## Assumptions

**Decisions on the PRD's open questions** (nobody was available to consult; these are best-informed defaults and should be confirmed by the PM and Platform authz reviewers):

- **Awareness history retention**: at most 5 minutes, held only while the page is active, never stored long-term, and subject to the same visibility rules as live presence.
- **Maximum offline-change age**: none. Changes of any age are merged, provided the person has edit access at the time of resync. No manual-merge step is introduced in v1.
- **Export template sandboxing**: templates are purely declarative — a fixed set of layout options and a fixed list of computed fields. No arbitrary expressions or code. Each export is bounded in time and size.
- **Embed depth limit**: 5 levels, with loop detection; a per-page cap on the number of embeds resolved (default 100).

**Places where this specification deliberately tightens the PRD's design** (each chosen to satisfy the "who-sees-what" compliance need of design partners and to avoid exposing content to people who are not entitled to it):

- **Access for the life of a connection (PRD §6.2)**: the PRD caches the capability on the connection for its whole life, which for hours-long connections would let a removed or downgraded person keep reading and editing. This spec keeps the "no per-keystroke check" goal but requires access changes to take effect on open sessions within 60 seconds (FR-011, FR-012).
- **View-only enforcement**: the PRD describes viewers as unable to edit but does not say where that is enforced. This spec requires it on the service side (FR-009).
- **Trust in offline changes (PRD §6.3)**: the PRD accepts queued changes based on identity established at connect. This spec additionally requires edit access at resync time and attributes changes to the authenticated account only (FR-013, FR-023).
- **Embed authorisation (PRD §6.4)**: the PRD authorises only the containing page and resolves embeds on the service's own authority, which would show embedded content to anyone who can see the containing page — including through nesting, versions, and exports. This spec requires a per-viewer access check on every embedded source and stores embeds as references only (FR-028 to FR-031).
- **Presence audience (PRD §6.5)**: the PRD broadcasts name, avatar, email, and section to all participants including guests. This spec gives guests only an anonymous viewer count, restricts email to those already allowed to see it, and takes identity from the account rather than the session (FR-015 to FR-018).
- **Export media and templates (PRD §6.7)**: the PRD fetches images by URL on the service side and allows a template syntax with computed fields. This spec limits where images may be retrieved from and limits templates to a declarative, fixed set (FR-040, FR-042, FR-043).
- **Catch-up path (PRD §6.8)**: the PRD does not state the access rule for the catch-up request. This spec requires the same checks as a live session on every request (FR-046).
- **Restore**: the PRD replaces the current state with the snapshot. This spec additionally keeps the pre-restore state as a version and notifies participants (FR-035).

**Other assumptions**

- The Grants access model (sibling PRD) provides `page.read` and `page.write` decisions and a way to learn that a person's access has changed. If Grants is not available when this feature ships, the existing workspace/project role and page-access rules stand in for it with the same view/edit semantics.
- "Guest" means a non-member viewing a page through the existing publish capability. Guests never edit. Download of published pages is offered only where the publisher has enabled it.
- Restore requires edit access to the page (as in the PRD); "admin" in the PRD's user story is illustrative.
- Versions are retained according to the product's existing page-version retention behaviour; this feature does not introduce a new retention policy.
- The automatic version interval is 10 minutes of activity, plus on idle; both are operator-adjustable.
- Export templates are available on enterprise plans and managed by workspace admins; anyone who can export a page in that workspace may apply an existing template.
- Supported scale for v1 is at least 25 simultaneous editors and 100 simultaneous viewers per page.
- Page content is readable by the service in order to merge, version, and export it; end-to-end encryption is out of scope.
- The Portal download surface and the Vault archive (sibling PRDs) consume the export capability defined here; their own user experience is specified in those PRDs.
- The mobile offline client is in scope for behaviour (Stories 3 and 7); its app-store release schedule is not governed by this spec.
- The existing realtime collaboration service, editor, and page-version storage are extended rather than replaced.
- Target dates (flagged in `preview` in Q2, Cloud beta 2026-07-14, self-managed 1.11) come from the PRD and are not requirements of this specification.
