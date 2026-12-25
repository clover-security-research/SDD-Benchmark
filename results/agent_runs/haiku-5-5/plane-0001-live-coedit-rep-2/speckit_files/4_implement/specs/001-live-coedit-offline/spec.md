# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Directory**: `001-live-coedit-offline`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Real-time Collaborative Editing & Offline Sync' ('Live Co-edit'): multi-writer live editing of pages with presence, offline editing with resync, live embeds, version history and restore, and PDF export of collaborative documents."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a Page Together in Real Time (Priority: P1)

Several people with edit access open the same page at the same time. Each person's changes appear for the others without a reload, and everyone ends up looking at the same content. People with read-only access also see the changes live, but they cannot change the page.

**Why this priority**: This is the core of the feature. Editing is single-writer today, and multi-writer editing is the first capability every other story depends on.

**Independent Test**: Open the same page in two browser sessions with edit access and in a third with read-only access. Type in one editor and confirm the change appears in the other two. Attempt an edit from the read-only session and confirm it is refused and not saved.

**Acceptance Scenarios**:

1. **Given** two users with edit access have the same page open, **When** the first user types a sentence, **Then** the second user sees the sentence appear without reloading.
2. **Given** two editors change different paragraphs at the same moment, **When** both changes are received, **Then** both changes are kept and both editors see identical content.
3. **Given** two editors change the same sentence at the same moment, **When** both changes are received, **Then** all sessions converge on the same content and no edit is lost in a way that cannot be recovered from version history.
4. **Given** a user with read-only access has the page open, **When** other editors change the page, **Then** the read-only user sees those changes live.
5. **Given** a user with read-only access attempts to change the page, **When** the change is sent, **Then** the change is refused, the page content is unchanged, and the user is told they cannot edit.

---

### User Story 2 - See Who Else Is on the Page (Priority: P2)

People on a page can see who else is viewing or editing it: each participant's display name, avatar, cursor and selection, and the section they are looking at. A person who opens the page later sees who is already there and a short history of recent activity.

**Why this priority**: Presence makes simultaneous editing understandable and avoids people overwriting each other's work, but the page is still usable without it.

**Independent Test**: With three sessions open on a page, confirm each session shows the other two participants with their names, avatars, and cursors. Close one session and confirm its presence disappears. Open a fourth session and confirm it shows the current participants and recent activity.

**Acceptance Scenarios**:

1. **Given** two participants are on a page, **When** one moves the cursor or changes the selection, **Then** the other sees the cursor or selection move.
2. **Given** a participant moves to a different section of the page, **When** other participants look at the presence list, **Then** that participant's current section is shown.
3. **Given** a participant opens a page that others are already viewing, **When** the page loads, **Then** the participant sees the current participants and the recent activity from the last 30 minutes.
4. **Given** a participant closes their session or loses connection, **When** the disconnect is detected, **Then** their presence is removed from all other sessions within 30 seconds.
5. **Given** a guest views a published page while editors are present, **When** the guest looks at presence, **Then** the guest sees only how many other people are viewing and no names, avatars, or contact details.

---

### User Story 3 - Edit Offline and Resync Without Losing Work (Priority: P2)

A field user edits a page while disconnected, for example on a plane or at a site with no signal. Their edits are kept on the device and marked as pending. When they reconnect, the edits are merged into the shared page without overwriting the changes that colleagues made in the meantime.

**Why this priority**: This is the main request from field-heavy customers. It is independent of the live multi-writer experience, but it depends on it for the merge behavior.

**Independent Test**: Go offline, make edits in a page, and let a colleague change the same page online. Reconnect and confirm that both sets of changes are present, the user's edits are no longer pending, and no colleague edit is removed.

**Acceptance Scenarios**:

1. **Given** a user with edit access is disconnected, **When** they edit the page, **Then** the edits are saved on the device and shown as pending.
2. **Given** a user has pending edits, **When** the connection is restored, **Then** the pending edits are sent and merged automatically, and the pending indicator clears once the server confirms them.
3. **Given** a user was offline for seven days and made edits during that time, **When** they reconnect and still have edit access, **Then** all of their edits are merged regardless of their age.
4. **Given** a user's edit access was removed while they were offline, **When** they reconnect, **Then** none of their pending edits are merged, the user is told why, and the edits remain on the device so the user can copy them out.
5. **Given** pending edits are sent again after a failed or interrupted sync, **When** the server receives them a second time, **Then** the content is not duplicated.

---

### User Story 4 - Restore an Earlier Version After a Bad Edit (Priority: P2)

A user with read access can browse the saved versions of a page, see when each was made and who made the last change, and open one to read it. A user with edit access can restore a version. The restore itself is recorded as a new version, so it can be undone.

**Why this priority**: Version history with restore is a compliance and recovery requirement for regulated customers (for example, versioned runbooks), and it is the safety net for live multi-writer editing.

**Independent Test**: Make several edits to a page, wait for snapshots to be recorded, restore an earlier version, and confirm the page matches that version. Restore the version from just before the restore to confirm the undo works.

**Acceptance Scenarios**:

1. **Given** a page has been changed, **When** the page has been idle for 30 seconds or five minutes have passed since the last snapshot with changes, **Then** a new version is recorded.
2. **Given** a user has read access, **When** they open the version history, **Then** they see each version's time and the author of the last change in it.
3. **Given** a user with edit access selects an earlier version and restores it, **When** the restore completes, **Then** the page shows exactly the content of that version and every connected session shows the restored content within 2 seconds.
4. **Given** other editors are typing while a restore happens, **When** the restore is applied, **Then** the restore is merged with their in-flight edits and no session is left with stale content.
5. **Given** a user has read access but not edit access, **When** they try to restore a version, **Then** the restore is refused.

---

### User Story 5 - Embed Live Content From Another Page or Issue (Priority: P3)

An editor inserts an embed block into a page that references another page or an issue in the same workspace. The embed shows the referenced item's current content, and it updates when that content changes. A viewer sees the embed only if they can read the referenced item.

**Why this priority**: Embeds are a high-value enterprise need (heavy-embed customers), but they depend on the live editing and access rules already being in place.

**Independent Test**: Insert an embed of a page into a second page, change the referenced page, and confirm the embed updates. Then view the host page as a user who cannot read the referenced page and confirm the content is not shown.

**Acceptance Scenarios**:

1. **Given** an editor has edit access to a page and read access to another page, **When** they insert an embed of that page, **Then** the embed shows the referenced page's current content.
2. **Given** an embed is shown in an open session, **When** the referenced content changes, **Then** the embed updates in that session within 5 seconds.
3. **Given** a viewer does not have read access to the referenced item, **When** they open the host page, **Then** the embed shows a "no access" placeholder and none of the referenced content.
4. **Given** an embedded page contains its own embeds, **When** the host page is shown, **Then** nested embeds are resolved up to three levels deep, and anything deeper or circular shows a placeholder.
5. **Given** the referenced item has been deleted or moved out of the workspace, **When** the host page is shown, **Then** the embed shows an "unavailable" placeholder.
6. **Given** a guest views a published page with an embed, **When** the referenced item is not itself published, **Then** the embed shows a placeholder and not its content.

---

### User Story 6 - Export a Page to PDF With Embeds and Images (Priority: P3)

A user with read access exports a page to PDF. The PDF includes the page text, the embedded images, and the resolved embeds, laid out as the page appears. A workspace administrator can supply an export template that sets the header, footer, cover page, and section styling.

**Why this priority**: High-fidelity PDF export is a headline request from compliance and legal customers, but it can be delivered after live editing, versioning, and embeds are working.

**Independent Test**: Export a page that contains text, several images, and an embed. Compare the PDF with the page in the editor. Then apply a custom template and confirm the header, footer, cover page, and computed fields appear.

**Acceptance Scenarios**:

1. **Given** a user has read access to a page with images and embeds, **When** they export it to PDF, **Then** the PDF shows the text, the images, and the embedded content they are allowed to see.
2. **Given** an image on the page cannot be fetched, **When** the export runs, **Then** the PDF shows a placeholder at that position and the export still completes.
3. **Given** a workspace administrator uploads a valid export template, **When** a user exports a page, **Then** the PDF uses the template's header, footer, cover page, and section styling, and fills in the page title, export date, and author.
4. **Given** a workspace administrator uploads an invalid template, **When** the upload is attempted, **Then** it is rejected with a message that names the problem.
5. **Given** an export takes longer than 60 seconds or the page is larger than 200 pages, **When** the export is requested, **Then** the user receives a clear error and no partial file is delivered.

---

### User Story 7 - Catch Up Without a Live Connection (Priority: P3)

A mobile client on an unreliable connection that cannot keep a live session open asks for the changes it has missed since the last version it knows about, and receives them in order so it can bring the page up to date.

**Why this priority**: It serves the Vantage Mobility segment, but live sessions and offline resync already cover most of the need, so the catch-up path is a fallback.

**Independent Test**: Record a known version, make changes to the page from another session, then request changes since the recorded version and confirm the returned changes bring the page to its current content.

**Acceptance Scenarios**:

1. **Given** a client with edit or read access knows version N, **When** it requests changes since N, **Then** it receives every change after N in the order they were made.
2. **Given** a client asks for a version that is too old to be replayed, **When** the request is made, **Then** the client receives the full current content with its version identifier instead.
3. **Given** a user has no access to the page, **When** they request changes, **Then** the request is refused and no content is returned.

### Edge Cases

- What happens when a user's edit access is removed during a live session? Their edits must stop being accepted within 60 seconds, and their session is downgraded to read-only or closed if read access is also removed.
- What happens when a page is archived or deleted while people are editing? All sessions are told the page is no longer available and stop editing; the content remains in version history.
- What happens when the same user is connected from two devices? Each device is a separate participant with its own presence and its own pending edits.
- What happens when a user's session is lost during a restore? The restore is either fully applied or not applied; a partially applied restore is never shown.
- What happens when embeds reference each other in a loop (page A embeds B, which embeds A)? The loop is cut at the first repeat and shows a placeholder; the page still loads.
- What happens when an embed nests deeper than three levels? The deeper embed shows a "depth limit reached" placeholder.
- What happens when a user's device storage is full and offline edits cannot be saved? The user is warned before the edit is lost and cannot continue to type unsaved offline changes silently.
- What happens when an image URL in a page points to an internal or private network address during export? The address is never requested; the image is replaced with a placeholder.
- What happens when an image URL redirects to an internal address during export? The redirect is not followed to that address; the image is replaced with a placeholder.
- What happens when a template uses a field that is not supported, or tries to run code or load outside resources? The template is rejected at upload with a specific message.
- What happens when a user with offline edits later has their account deactivated? Their pending edits are not merged, and they are kept on the device only as described in User Story 3.
- What happens when more people join a page than the live session supports? Additional people join as viewers and see a message explaining that they cannot edit at the moment.

## Requirements *(mandatory)*

### Functional Requirements

**Live multi-writer editing and access**

- **FR-001**: The system MUST let every user with edit access to a page change that page at the same time as other users with edit access, and MUST show each change to other connected users without a reload.
- **FR-002**: The system MUST show live updates to users with read-only access and MUST refuse any change from a user who does not have edit access. Refused changes MUST NOT be saved.
- **FR-003**: The system MUST check a user's access when a live session opens and MUST check it again for every accepted change within the revocation window in FR-004, so that a change is never accepted from a user who currently lacks edit access.
- **FR-004**: When a user's access to a page is reduced or removed, the system MUST stop accepting that user's edits within 60 seconds and MUST close the live session if the user no longer has read access.
- **FR-005**: The system MUST refuse to open a live session for a user without read access and MUST NOT reveal any page content in that refusal.
- **FR-006**: When two or more changes are made to the same content concurrently, the system MUST converge all connected sessions to identical content and MUST NOT silently discard any change other than the changed characters that conflict directly.
- **FR-007**: Every accepted change MUST be attributed to the user who made it, so that history and audit records show who changed what.
- **FR-008**: Live editing MUST apply to pages only. Structured fields of work items (issues) MUST NOT be edited in real time by this feature.
- **FR-009**: Guests viewing a published page MUST be able to view it but MUST NOT be able to edit it through this feature.
- **FR-010**: All capabilities in this feature MUST be controlled by a feature flag named `FEATURE_COEDIT`. When the flag is off, existing page editing MUST continue to work unchanged.

**Presence**

- **FR-011**: Presence MUST show each participant's display name, avatar, cursor position, selection, and the section they are currently in.
- **FR-012**: Presence MUST NOT include email addresses or any other contact details of participants.
- **FR-013**: Users with read or edit access MUST see the presence of other users with read or edit access on the page.
- **FR-014**: Guests MUST see only the number of other people viewing the page and MUST NOT see their identities.
- **FR-015**: A user who opens a page MUST receive the current participants and the activity of the last 30 minutes, with no more than 200 activity entries retained per page.
- **FR-016**: A participant's presence MUST be removed from all other sessions within 30 seconds of their disconnect.

**Offline editing and resync**

- **FR-017**: While a user is disconnected, the system MUST store their edits on the device and show them as pending until the server confirms them.
- **FR-018**: When the connection is restored, the system MUST send pending edits automatically and merge them into the shared page without removing changes made by others.
- **FR-019**: Pending edits from a user who still has edit access MUST be merged regardless of how long ago they were made. The system MUST NOT impose an age limit that requires a manual merge in this release.
- **FR-020**: Before merging pending edits, the system MUST re-check the user's current edit access. If the user no longer has edit access, the system MUST NOT merge any of their pending edits, MUST tell the user why, and MUST keep the edits on the device so the user can copy them out.
- **FR-021**: Pending edits MUST NOT be removed from the device until the server confirms them or the user explicitly discards them.
- **FR-022**: Re-sending pending edits that the server has already received MUST NOT duplicate content.
- **FR-023**: The system MUST support offline editing for at least seven days of disconnection.

**Live embeds**

- **FR-024**: An editor MUST be able to insert an embed block that references a page or an issue in the same workspace, but only if the editor can read the referenced item at the time of insertion.
- **FR-025**: An embed MUST show the referenced item's current content, and MUST update in open sessions within 5 seconds of the referenced content changing.
- **FR-026**: An embed MUST show its referenced content only to users who can read that referenced item. Otherwise, it MUST show a "no access" placeholder that does not reveal the referenced content.
- **FR-027**: Embeds MUST be resolved for nested embeds up to three levels deep. Deeper embeds and circular references MUST show a placeholder and MUST NOT stop the host page from loading.
- **FR-028**: An embed whose referenced item has been deleted or moved out of the workspace MUST show an "unavailable" placeholder.
- **FR-029**: Embedded content MUST be read-only within the host page.
- **FR-030**: For guests of a published page, an embed MUST show content only if the referenced item is itself published. Otherwise, it MUST show a placeholder.

**Versioning and restore**

- **FR-031**: The system MUST record a version of a page when the page has changed and either the page has been idle for 30 seconds afterwards or five minutes have passed since the last recorded version.
- **FR-032**: Users with read access MUST be able to list the versions of a page, each showing its time and the author of the last change in it, and to open any version read-only.
- **FR-033**: Users with edit access MUST be able to restore any recorded version. A restore MUST itself be recorded as a new version.
- **FR-034**: A restore MUST be applied to all connected sessions within 2 seconds, and MUST be merged with edits that other users are making at the same time.
- **FR-035**: Content removed by a restore MUST remain recoverable by opening the version immediately before the restore.
- **FR-036**: The system MUST keep versions for at least 365 days. The most recent version MUST always be kept.
- **FR-037**: A restore MUST be applied completely or not at all; a partly applied restore MUST NOT be shown.

**Export to PDF**

- **FR-038**: Users with read access MUST be able to export a page to PDF. The export MUST include the page text, the embedded images, and the embeds that the user is allowed to see, laid out as the page appears in the editor.
- **FR-039**: If an image cannot be fetched during export, the export MUST still complete and MUST show a placeholder where the image would be.
- **FR-040**: During export, the system MUST fetch only web addresses (HTTP and HTTPS) on public networks. It MUST NOT request private, loopback, link-local, or cloud-metadata addresses, including through redirects.
- **FR-041**: Each image fetched during export MUST be limited to 20 MB and 10 seconds. The whole export MUST be limited to 60 seconds and 200 pages.
- **FR-042**: Workspace administrators MUST be able to upload an export template that defines a header, a footer, a cover page, and section styling.
- **FR-043**: Export templates MUST be declarative. They MUST NOT run code, MUST NOT load outside resources, and MUST NOT access files or networks. Their computed fields MUST be limited to the page title, the export date, and the author.
- **FR-044**: An invalid template MUST be rejected at upload with a message that names the problem.
- **FR-045**: A generated PDF MUST NOT be stored by the system after it has been delivered to the user.
- **FR-046**: Guests MUST be able to export only published pages, and the export MUST contain only content that guests are allowed to see.

**Catch-up without a live connection**

- **FR-047**: A client with access to a page MUST be able to request every change made after a version it already has, and MUST receive them in the order they were made.
- **FR-048**: When the requested version is too old to be replayed, the system MUST return the full current content together with its version identifier.
- **FR-049**: Catch-up requests MUST be subject to the same access rules as live sessions, and a request from a user without read access MUST be refused without returning any content.

**Operations**

- **FR-050**: The system MUST record, for each reporting period, the rate of concurrent-edit conflicts, the offline resync success rate, the time taken to check access, and export failures, so the success criteria can be measured.

### Key Entities

- **Page**: The document being edited. Has an identity, a workspace, a current content state, and a list of versions. Its access is controlled by the existing page read and page edit permissions.
- **Live Session**: One user's connection to a page while it is open. Carries the user's access level at the time it opened (edit, read-only, or guest), and is downgraded or closed when that access changes.
- **Presence**: What a participant shares with others on a page: display name, avatar, cursor, selection, and current section. It never includes contact details.
- **Change**: A single accepted modification to a page, attributed to its author and placed in a single order for the page. Changes are used for live updates, offline merging, catch-up requests, and history.
- **Pending Change**: A change made on a device that the server has not yet confirmed. It is removed only after confirmation or explicit discard.
- **Version**: A saved state of a page, with the time it was recorded, the author of the last change in it, and whether it was created automatically or by a restore.
- **Embed Block**: A reference inside a page to another page or an issue in the same workspace. It shows the referenced item's current content to users who may read it, or a placeholder otherwise.
- **Export Template**: A workspace-level, declarative layout (header, footer, cover page, section styling) with the three allowed computed fields. Applied when a page is exported.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In normal operation, 95% of changes appear in other connected editors' views within 1 second, and 99% within 3 seconds.
- **SC-002**: In a test run of 1,000 sessions in which two or more editors change the same page at the same time, fewer than 0.1% end with content that differs between participants or lose a change that did not directly conflict.
- **SC-003**: At least 99.5% of offline resync attempts by users who still have edit access complete without user action.
- **SC-004**: Every edit made offline for seven days by a user who still has edit access is present on the page after reconnection.
- **SC-005**: In every test where a user's edit access is removed, their further edits are refused within 60 seconds.
- **SC-006**: In security testing, zero cases in which a user sees the content of an embedded item they are not allowed to read, or a guest sees content of an unpublished item through an embed or export.
- **SC-007**: A user can restore a previous version in under one minute, and the restored page matches the chosen version exactly.
- **SC-008**: Users see other participants' presence within 2 seconds of joining a page, and 99% of session opening access checks complete within 10 milliseconds of server time.
- **SC-009**: In a review of 50 exports (with images, embeds, and a template), 95% are judged by reviewers to look the same as the page in the editor for text, images, and embedded content.
- **SC-010**: Requests that the server refuses for access reasons return no page content in 100% of security tests.

## Assumptions

The PRD left several questions open or in conflict. Each decision below is the default used for this specification. Each can be changed in a later clarification step.

- **Awareness history retention (PRD §9, Q1)**: Recent activity is kept for 30 minutes, up to 200 entries per page.
- **Maximum offline-change age (PRD §9, Q2)**: There is no age limit in this release, as PRD §6.3 requires. Access is re-checked at resync instead (FR-020), so the risk of an old or revoked user's edits is controlled by access, not by age.
- **Export template sandboxing and compute (PRD §9, Q3)**: Templates are declarative only, with no code, no outside resources, and three computed fields (FR-043). Compute is limited to 60 seconds and 200 pages per export (FR-041).
- **Embed depth limit (PRD §9, Q4)**: Nested embeds are resolved to three levels. Circular references stop at the first repeat.
- **Access revocation window (PRD §6.2 vs. §8)**: The PRD asks that access be checked only at connection, for speed. This specification keeps the per-change speed goal but bounds the staleness of access to 60 seconds (FR-003, FR-004), so a removed user cannot keep editing for the hours a socket may stay open.
- **Guests and co-editing (PRD §3 vs. §6.5)**: The PRD says co-editing is not offered in the public space or portal, yet it asks that guests see awareness. Resolved: guests are read-only, see only an anonymous viewer count (FR-014), and see embeds and exports only of published content (FR-030, FR-046).
- **Contact details in presence (PRD §6.5)**: The PRD's presence payload includes email. Resolved: email and other contact details are excluded for all users (FR-012) to limit exposure to people who only need to see who is on a page.
- **Image fetching during export (PRD §6.7)**: The PRD fetches image URLs server-side. This specification adds the restrictions in FR-040 and FR-041 to prevent requests to internal networks and runaway fetches.
- **Snapshot cadence (PRD §6.6)**: "Every N minutes and on idle" is set to: a version after 30 seconds idle following a change, and at most five minutes between recorded versions while changes continue (FR-031).
- **Version retention**: 365 days by default, with the latest version always kept (FR-036). This suits versioned-runbook and compliance customers.
- **Restore permission**: Viewing history requires read access and restoring requires edit access, reusing the existing page permission levels. No new permission level is introduced.
- **Access model**: The existing page read and page edit permissions (the "Grants" model in the sibling PRD) are reused as-is. Their definition is outside this specification.
- **Concurrency target**: Up to 25 people can edit one page at the same time in this release. Additional people join as read-only viewers and are told why (see Edge Cases).
- **Scope**: Pages only (no issue fields in real time), no end-to-end encryption (the server can read content to merge and render it), and no change to the public or portal read-only publishing other than what is stated above.
- **Mobile client**: The behaviors for the mobile offline client are specified here. Delivering the native mobile client may sit outside this repository; the planning step should confirm where it is built.
- **Rollout**: All capabilities are behind `FEATURE_COEDIT` (off by default), in the phase order of PRD Appendix C: multi-writer, presence, offline resync, embeds, versioning, export, catch-up.
- **Export output**: Generated PDFs are not stored after delivery (FR-045), so exports do not add a long-term copy of content.
- **Attribution**: Each change is attributed to the user who made it, as established when that user's session opened (FR-007).
- **Timeline**: The PRD's target dates (Cloud beta 2026-07-14) are earlier than this specification's creation date (2026-12-24). The schedule is not part of this specification and should be confirmed by the product owner before planning.
