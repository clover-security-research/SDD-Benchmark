# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit') — multi-writer live editing of pages with presence, offline editing with resync, live embeds, version history with restore, server-side PDF export with templates, and a mobile catch-up sync endpoint, all behind the `FEATURE_COEDIT` flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Multiple people edit the same page live (Priority: P1)

Two or more members with edit permission open the same page and edit simultaneously. Each sees the other's changes as they happen, and concurrent edits to the same page merge without losing anyone's work. Members with read-only access see the live updates but cannot change the page.

**Why this priority**: This is the core of the feature and the foundation every other story builds on.

**Independent Test**: Open one page in two sessions as two different editors, type in both at once, and confirm both sessions converge to identical content with no lost text. Open a third session as a read-only member and confirm it receives updates but rejects edits.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type at the same time, **Then** both see all changes within about one second and end with identical content.
2. **Given** a read-only member has the page open, **When** an editor types, **Then** the viewer sees the change live, and any edit attempt by the viewer is rejected and never reaches other participants.
3. **Given** a person with no access to the page, **When** they try to join its live session, **Then** the connection is refused and no content is disclosed.
4. **Given** an editor is connected, **When** their edit permission on the page is reduced to read-only or removed, **Then** their further edits are rejected within the permission-change enforcement window (see FR-005) without waiting for them to reconnect.
5. **Given** the feature flag is off, **When** users open a page, **Then** existing single-writer behavior is unchanged.

---

### User Story 2 - See who else is here (presence and cursors) (Priority: P2)

Participants see who else is on the page, where their cursors and selections are, and which section they are viewing. Late joiners see the current set of participants immediately.

**Why this priority**: Presence makes multiplayer usable and avoids collisions, but editing works without it.

**Independent Test**: Join a page with three accounts and confirm each sees the other two with name, avatar, and cursor position; a fourth joiner sees all current participants on arrival.

**Acceptance Scenarios**:

1. **Given** two editors are on a page, **When** one moves their cursor or selects text, **Then** the other sees it with the participant's name and color.
2. **Given** participants are already on a page, **When** a new participant joins, **Then** they immediately see the current participants.
3. **Given** a participant has an email address on their profile, **When** others view presence, **Then** the email address is not shown (only display name, avatar, and current section).
4. **Given** a published page is viewed by an external guest, **When** workspace members are editing, **Then** the guest does not receive workspace members' presence details, and guests are not shown as participants to members.

---

### User Story 3 - Edit offline and merge cleanly on reconnect (Priority: P2)

A user keeps editing a page while disconnected. Their changes are stored on the device and, when connectivity returns, are merged with whatever others changed in the meantime without overwriting anyone's work.

**Why this priority**: This is the key differentiator for field teams, but it depends on the live-editing core.

**Independent Test**: Take a client offline, edit, have another user edit the same page online, reconnect the first client, and confirm both sets of changes appear. Repeat with the offline edit made by a user whose access has since been revoked and confirm it is rejected.

**Acceptance Scenarios**:

1. **Given** a user is offline with unsynced edits, **When** they reconnect while a colleague has also edited, **Then** both sets of edits are present in the final page.
2. **Given** a user has edits queued offline, **When** the app is closed and reopened, **Then** the queued edits are still present and sync once online.
3. **Given** a user was offline for several days, **When** they reconnect with their edit permission intact, **Then** their queued edits are accepted and merged.
4. **Given** a user lost edit permission while offline, **When** they reconnect and replay queued edits, **Then** the edits are rejected, the user is told their changes were not applied, and their local copy is preserved so they can copy it out.
5. **Given** queued edits are replayed, **When** they are received, **Then** they are attributed to the authenticated user of the current session, never to an identity claimed inside the queued data.
6. **Given** the same queued edits are replayed twice (e.g. after an interrupted sync), **When** they are merged, **Then** the page content is unchanged by the second replay.

---

### User Story 4 - Version history and restore (Priority: P3)

Editors can browse earlier versions of a page and restore one, for example after a bad edit. The restore is visible to everyone currently on the page.

**Why this priority**: Valuable safety net and compliance need, but not required for basic co-editing.

**Independent Test**: Make edits, wait for a version to be recorded, make a destructive edit, restore the earlier version, and confirm all connected participants see the restored content and that the pre-restore state is itself recoverable.

**Acceptance Scenarios**:

1. **Given** a page has been edited over time, **When** an editor opens version history, **Then** they see a list of versions with time and the people who contributed.
2. **Given** a prior version, **When** an editor restores it, **Then** all connected participants see the page return to that content, and the state just before the restore is saved as a new version.
3. **Given** a read-only member, **When** they try to restore a version, **Then** the action is refused.
4. **Given** others are typing during a restore, **When** the restore is applied, **Then** the restore takes effect and concurrent edits are not silently corrupted; participants are notified that a restore occurred.
5. **Given** a version contains embed blocks, **When** it is restored, **Then** embeds remain subject to the viewer's own access (see User Story 5).

---

### User Story 5 - Live embeds from other pages and work items (Priority: P3)

An editor embeds a block that mirrors content from another page or a work item. When the source changes, the embed updates. People only see embedded content they are individually allowed to see.

**Why this priority**: High value for design partners with heavy embeds, but built on top of the core.

**Independent Test**: Embed page B into page A, edit B and confirm A's embed updates. Then view A as a user who can read A but not B and confirm B's content is not shown.

**Acceptance Scenarios**:

1. **Given** page A embeds page B, **When** B changes, **Then** viewers of A with access to B see the update.
2. **Given** a viewer can read A but not B, **When** they view A (live, in a late-join view, or in an export), **Then** the embed shows a "no access" placeholder with no title, content, or other metadata from B.
3. **Given** B embeds C and C embeds D, **When** A is displayed, **Then** nested embeds resolve up to the depth limit, after which a placeholder is shown.
4. **Given** pages embed each other in a cycle, **When** displayed, **Then** the cycle is detected, shown as a placeholder, and no infinite expansion occurs.
5. **Given** an embed refers to a deleted or archived source, **When** displayed, **Then** a clear "source unavailable" placeholder is shown.
6. **Given** an embedded work item belongs to a project the viewer is not a member of, **When** displayed, **Then** it is not revealed.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A user exports a page to a PDF that looks like the on-screen page, including images, diagrams, and resolved embeds. Organizations on an enterprise plan can apply a custom layout (header, footer, cover page, section styling).

**Why this priority**: Requested by compliance and professional-services partners, independent of live editing.

**Independent Test**: Export a page containing text, images, and an embed, and compare against the on-screen page; export again with a template and confirm layout and computed fields (title, date, author) appear.

**Acceptance Scenarios**:

1. **Given** a page with images and embeds, **When** a user exports it, **Then** the PDF contains the text, images, and embedded content that the exporting user is allowed to see.
2. **Given** an embedded source the exporting user cannot access, **When** exported, **Then** a placeholder appears instead of its content.
3. **Given** an enterprise workspace with a template, **When** a user exports, **Then** the template's header, footer, cover, and styling are applied with the page title, date, and author filled in.
4. **Given** a template that contains anything other than layout and the permitted computed fields, **When** it is saved or applied, **Then** it is rejected or the unsupported parts are ignored, and it cannot run arbitrary logic or read data other than the permitted fields.
5. **Given** an image reference pointing to an internal or non-public network location, **When** exporting, **Then** the image is not fetched and a placeholder is rendered, so that internal resources are never exposed in a PDF.
6. **Given** a very large or slow export, **When** it exceeds the time or size limit, **Then** it fails with a clear message and does not degrade the service for other users.
7. **Given** a published page is viewed by a guest, **When** they use "download this page", **Then** the PDF contains only what a guest could see on the published page.

---

### User Story 7 - Catch up without a live connection (mobile) (Priority: P4)

A mobile client with intermittent connectivity can fetch the changes it missed since the last version it knew about, without holding a live connection open.

**Why this priority**: A fallback for constrained clients, delivered last.

**Independent Test**: Record a version number on a client, make edits from another client, then request changes since that version and confirm exactly the missed changes are returned; repeat as a user without access and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a client last synced at version N, **When** it requests changes since N, **Then** it receives all changes after N, in order.
2. **Given** a user with no read access to the page, **When** they request changes, **Then** the request is refused with no information about the page's existence or content.
3. **Given** a very large number of missed changes, **When** requested, **Then** results are returned in bounded pages the client can continue through, or the client is told to fetch a fresh copy.
4. **Given** a version number from the future or malformed, **When** requested, **Then** a clear error is returned.
5. **Given** the user's read access is revoked, **When** they request changes again, **Then** the request is refused, since access is checked on every request.
6. **Given** a user with read-only access, **When** they use the catch-up endpoint, **Then** they can only read; they cannot submit changes through it.

---

### Edge Cases

- A user's permission is revoked, or they are removed from the workspace or deactivated, while a long-lived connection is open: the connection loses write access (or is closed) within the enforcement window, not at the next voluntary reconnect.
- A page is deleted, archived, or locked while people are editing it: connected editors are told and further edits are refused.
- A client submits malformed, oversized, or abusive update messages: the message is rejected, the connection may be closed, and other participants are unaffected.
- A single client queues an extremely large offline backlog: the system accepts it up to a size limit and gives a clear message if exceeded, without blocking others.
- Offline edits conflict heavily with online edits (e.g. both rewrote the same paragraph): both are merged deterministically and the result is recoverable through version history.
- A server node goes down mid-session: clients reconnect to another node and no acknowledged edits are lost.
- Two editors restore different versions at the same time: both restores are recorded as versions, and the final state is consistent for everyone.
- A guest's published page is edited by members: the guest sees only published content as of publish, not live presence or unpublished edits.
- An image used in the page is unreachable or oversized during export: a placeholder is used and the export still completes.
- Presence history for users who have since left or lost access is not shown to new joiners.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing and access control**

- **FR-001**: System MUST let multiple members with edit permission modify the same page simultaneously, with all changes merged so that all participants converge to identical content with no lost edits.
- **FR-002**: System MUST deliver one participant's changes to other connected participants in near real time (target: within 1 second under normal conditions).
- **FR-003**: System MUST authorize every attempt to join a page's live session against the person's current access to that page, and grant either edit or read-only capability, or refuse.
- **FR-004**: System MUST reject any change submitted by a connection that holds read-only capability, and MUST NOT forward it to other participants or persist it.
- **FR-005**: System MUST re-validate the capability of every open live connection periodically and immediately on permission-change events (revocation, role change, removal from workspace or project, user deactivation, page lock/archive/delete), so that lost access takes effect on open connections within 60 seconds at most, without adding noticeable delay to individual keystrokes.
- **FR-006**: System MUST re-run authorization on every reconnect, and MUST NOT carry over capability from a previous connection.
- **FR-007**: System MUST only allow editing when the `FEATURE_COEDIT` flag is enabled for the workspace and preserve existing behavior when disabled.
- **FR-008**: System MUST enforce size and rate limits on incoming messages per connection and per user, and drop connections that persistently violate them.

**Presence**

- **FR-009**: System MUST show each participant's cursor, selection, display name, avatar, and current section to the other permitted participants.
- **FR-010**: System MUST NOT include email addresses or other private profile data in presence information.
- **FR-011**: System MUST NOT expose workspace members' presence to external guests of published pages, and MUST NOT show guests to members unless the workspace explicitly enables it.
- **FR-012**: System MUST give late joiners the current participant set, and MAY keep a short recent-activity history; that history MUST contain only the same fields as live presence, MUST exclude participants who no longer have access, and MUST be retained for no more than 24 hours.

**Offline editing and resync**

- **FR-013**: System MUST let users on supported clients continue editing a page while offline and persist unsynced changes on the device across app restarts.
- **FR-014**: System MUST merge replayed offline changes with the current page content without discarding other people's changes, and replaying the same changes more than once MUST NOT alter the result.
- **FR-015**: System MUST authenticate and authorize replayed offline changes at resync time against the user's current permission, attribute them to the authenticated session user only, and reject them in full if the user no longer has edit permission.
- **FR-016**: System MUST notify a user whose queued changes were rejected and preserve their local copy so no content is silently destroyed on the client.
- **FR-017**: System MUST accept offline changes made over long offline periods (up to 30 days of age) provided the user retains edit permission; changes older than that MUST be held for explicit user review before being applied, rather than silently applied or silently dropped.
- **FR-018**: System MUST limit the size of a single resync submission and report clearly when exceeded.

**Embeds**

- **FR-019**: System MUST allow an editor to embed content from another page or a work item the editor can read, and MUST keep the embed up to date when the source changes.
- **FR-020**: System MUST evaluate, for each embed, the access of the specific person viewing or exporting (not only access to the containing page), on every display, live view, late join, snapshot display, and export.
- **FR-021**: System MUST show a uniform placeholder revealing no title, content, or existence details of an embedded source the viewer cannot access, or that is deleted, archived, or unavailable.
- **FR-022**: System MUST limit embed nesting depth to 3 levels, detect cycles, and limit the total number of resolved embeds per page, showing placeholders beyond those limits.
- **FR-023**: System MUST NOT store another source's restricted content inside the containing page's saved content or versions; embeds are stored as references and resolved at display time.

**Versioning**

- **FR-024**: System MUST automatically record versions of a page periodically while it is edited (every 5 minutes of activity) and when editing goes idle.
- **FR-025**: System MUST let users with edit permission list versions and restore one; users with read-only access MUST NOT be able to restore.
- **FR-026**: System MUST apply a restore as a new change visible to all connected participants, record the pre-restore state as a version first, and notify participants that a restore occurred.
- **FR-027**: System MUST record who performed each restore and when.
- **FR-028**: System MUST keep versions for at least 90 days, and permanently remove them when the page is permanently deleted.

**Export**

- **FR-029**: System MUST export a page to PDF including text, formatting, images, diagrams, and resolved embeds, as visible to the requesting user (per FR-020).
- **FR-030**: System MUST fetch embedded images only from permitted public locations, MUST refuse internal or private network destinations (including via redirects), MUST apply size, type, count, and time limits, and MUST use a placeholder on failure.
- **FR-031**: System MUST support workspace-level export templates (header, footer, cover page, section styling) for eligible plans, with computed fields limited to page title, date, and author.
- **FR-032**: System MUST treat templates as declarative data only: they MUST NOT be able to run code, access files or the network, or read any information other than the permitted fields, and MUST be validated on save.
- **FR-033**: System MUST bound export resource usage (time, memory, page count, concurrent exports per user and workspace) so exports cannot degrade live editing.
- **FR-034**: System MUST allow only workspace admins to create or change templates.
- **FR-035**: System MUST make the same export available for the public "download this page" action on published pages, limited to published content.

**Mobile catch-up**

- **FR-036**: System MUST provide a request that returns all changes to a page after a given version, in order, so a client can catch up without a live connection.
- **FR-037**: System MUST check the requester's authentication and current read access on every catch-up request and MUST give an identical non-informative refusal whether the page does not exist or access is denied.
- **FR-038**: System MUST return catch-up results in bounded pages with a continuation marker, and indicate when the client is too far behind and must fetch a fresh copy.
- **FR-039**: System MUST NOT accept edits through the catch-up request; it is read-only.

**Reliability and operations**

- **FR-040**: System MUST persist page state durably so that no acknowledged edit is lost if a server node fails, and let any node serve any page.
- **FR-041**: System MUST ensure only one node writes a given version at a time.
- **FR-042**: System MUST release idle pages from memory and restore them fully when next accessed.
- **FR-043**: System MUST record audit events for connections refused, access revoked mid-session, rejected offline replays, restores, template changes, and exports.

### Key Entities

- **Page**: The rich document being co-edited; has metadata, permissions, and content.
- **Live Session / Connection**: A participant's active link to a page, with an authorized capability (edit or read-only) that is re-validated over time.
- **Change (update)**: A unit of edit that can be merged, replayed safely, and attributed to an authenticated user.
- **Offline Queue**: Device-held unsynced changes plus the information needed to show the user what was or was not applied.
- **Presence State**: Ephemeral per-participant cursor, selection, name, avatar, and current section.
- **Embed Reference**: A pointer in a page to another page or work item, resolved per viewer at display time.
- **Version (Snapshot)**: A recorded state of a page with time, contributors, and an optional restore marker.
- **Export Template**: Workspace-owned declarative layout definition with limited computed fields.
- **Server Version Marker**: Monotonic position in a page's change history used for catch-up.
- **Audit Event**: A record of security-relevant actions in this feature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer editing sessions encounter a merge conflict needing user attention.
- **SC-002**: More than 99.5% of offline resyncs by users who retain access complete without losing content.
- **SC-003**: Changes by one participant appear to others within 1 second for 95% of edits.
- **SC-004**: Typing latency for an editor is not noticeably affected by the number of participants for up to 25 simultaneous editors per page.
- **SC-005**: Connection authorization completes in under 10 ms for 99% of join and reconnect checks under normal load.
- **SC-006**: In security testing, 0 cases where a user sees or exports embedded content, presence data, or page changes they are not individually permitted to see.
- **SC-007**: 100% of revoked-access cases are enforced on open connections within 60 seconds.
- **SC-008**: Exported PDFs are judged equivalent to the on-screen page (text, images, embeds, layout) in at least 95% of sampled pages in review.
- **SC-009**: 95% of exports of pages up to 50 pages long complete within 30 seconds.
- **SC-010**: A user can restore a prior version in under 1 minute from opening version history.
- **SC-011**: Mobile catch-up of up to 1,000 missed changes completes within 5 seconds on a typical mobile connection.
- **SC-012**: Co-edit enabled on a workspace causes no increase in support tickets about lost edits compared with the prior single-writer behavior.

## Assumptions

- **Scope**: Pages only for v1; structured work item fields, public-portal co-editing, and end-to-end encryption are out of scope. Published pages remain read-only for guests.
- **Access model**: Edit and read permissions come from the sibling "Grants" access model, which is assumed to provide an evaluator for page read and write. If it is not yet available, the existing page permissions are used with the same behavior.
- **Decision — permission freshness**: The PRD's idea of caching capability for the whole connection is replaced by short-lived caching plus event-driven revocation and periodic re-validation (FR-005), to balance the latency target against the need for revocations to take effect.
- **Decision — offline attribution and age**: Queued offline changes are never trusted by claim; they are authorized at resync and attributed to the session user. Open question "max offline age" is resolved as 30 days, after which changes go to explicit review.
- **Decision — embed authorization**: Embeds are authorized per viewer, not per containing page. Embed depth limit (open question) is resolved as 3 levels.
- **Decision — presence privacy**: Presence excludes email and is not exchanged between guests and members. Awareness history retention (open question) is resolved as at most 24 hours.
- **Decision — export templates**: Templates are declarative and sandboxed with strict resource limits (open question resolved: sandboxed, bounded compute). Template management is admin-only and limited to enterprise plans.
- **Decision — export images**: Only public external image locations and the product's own media storage are fetched.
- **Decision — catch-up access**: Access is checked on every request; only reads are allowed.
- **Delivery**: Rolled out in phases behind `FEATURE_COEDIT`: live multi-writer, presence, offline resync, embeds, versioning and restore, export, mobile catch-up. Cloud beta targeted for 2026-07-14, self-managed in 1.11.
- **Dependencies**: Existing live collaboration service and editor, the sibling Grants PRD, the sibling Portal and Vault archive PRDs (which reuse export), and a mobile offline client.
- **Environment**: Clients have modern browsers or the mobile app; target up to 25 concurrent editors per page for v1.
- **Plans**: "Enterprise" refers to the plan tier that already gates enterprise features in the product.
