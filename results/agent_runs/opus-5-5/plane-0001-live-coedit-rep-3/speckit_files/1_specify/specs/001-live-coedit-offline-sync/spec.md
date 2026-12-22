# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Branch**: `001-live-coedit-offline-sync`

**Created**: 2026-11-27

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Real-time Collaborative Editing & Offline Sync (Live Co-edit)', rev 8 (2026-03-05), epic EDIT-1890: multi-writer live editing of pages with presence, offline editing with resync, live embeds of pages/work items, version history with restore, server-side PDF export with templates, and a catch-up sync endpoint for constrained mobile clients, all behind the `FEATURE_COEDIT` flag."

## Overview

Pages in Plane are rich documents, but today editing is effectively single-writer with coarse locking. Live Co-edit lets several people edit the same page at once and see each other's presence, lets people keep editing while offline and merge cleanly when they reconnect, lets a page show a live, always-current block from another page or work item, keeps a version history that can be restored, and produces high-fidelity PDF exports.

The PRD describes several mechanisms that, taken literally, would let people see or change content they are not allowed to access. Examples: trusting a permission check made once for a connection that lasts hours, resolving embeds with the permissions of the containing page, broadcasting email addresses to guests, fetching arbitrary URLs from the server during export, and an ops endpoint with no stated access check. This specification keeps the user-facing goals of the PRD. Where the PRD's mechanism conflicts with Plane's access model, the access model wins. Each such decision is listed in **Assumptions** with its rationale.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Multiple people edit the same page live (Priority: P1)

Two product managers open the same specification page. Each sees the other's changes appear within about a second, with no manual refresh and no lock that blocks one of them. Concurrent edits to the same paragraph merge without either person's text being lost. A colleague with read-only access watches the page update live but cannot change it.

**Why this priority**: This is the core capability and the #1 enterprise editor request. Every other story (presence, offline, embeds, versions, export) builds on a page that several writers can share.

**Independent Test**: Open one page in two browser sessions as two members with edit access and type in both at once, including in the same paragraph. Confirm both see a converged, identical document with no lost characters. Open a third session as a read-only member and confirm it updates live and that any edit it attempts is rejected.

**Acceptance Scenarios**:

1. **Given** two members with edit access have the same page open, **When** both type in different paragraphs at the same time, **Then** each sees the other's text within 1 second and both end with identical content.
2. **Given** two members with edit access type in the same sentence at the same moment, **When** the edits merge, **Then** no characters from either author are lost and both clients converge to the same content.
3. **Given** a member with read-only access has the page open, **When** an editor makes a change, **Then** the viewer sees it live. **And When** the viewer's client sends a change anyway (for example, from a modified client), **Then** the server rejects it, it never reaches the stored page or other participants, and the viewer's view is corrected back to the authoritative content.
4. **Given** an editor is connected to a page, **When** a workspace or project admin removes that editor's access or reduces it to read-only, **Then** within 30 seconds the editor can no longer change the page. If their access was removed completely, they also stop receiving updates and are shown a clear "access changed" message.
5. **Given** a page is locked or archived, **When** any participant tries to edit, **Then** the edit is rejected and the page shows as read-only to everyone, as it does today.

---

### User Story 2 - Edit offline and merge on reconnect (Priority: P1)

A field engineer opens a runbook, loses connectivity on a flight, and keeps editing. When they land and reconnect, their edits merge into the current page alongside the edits a colleague made in the meantime, and neither person's work is lost.

**Why this priority**: This is a critical need for design partners with field teams and long offline periods (Atlas Manufacturing, Vantage Mobility). Without it, offline users lose work or overwrite each other.

**Independent Test**: Open a page, cut the network, and make edits. A second user edits the same page online during that time. Restore the network and confirm both sets of edits are present, the result is identical on both clients, and the reconnecting user's edits are attributed to them.

**Acceptance Scenarios**:

1. **Given** an editor loses connectivity with a page open, **When** they continue editing, **Then** the page stays editable, a clear "offline — changes saved on this device" indicator appears, and their unsynced edits survive closing and reopening the browser tab on the same device.
2. **Given** an editor has unsynced offline edits and a colleague edited the same page online in the meantime, **When** the editor reconnects, **Then** both sets of edits are present after the merge, both clients converge, and the indicator changes to "all changes synced".
3. **Given** an editor has been offline for 14 days, **When** they reconnect and still have edit access, **Then** their queued edits are merged. Age alone never causes edits to be discarded.
4. **Given** an editor had their edit access removed or reduced while offline, **When** they reconnect, **Then** their queued edits are not applied to the page. The editor is told that their changes could not be synced because their access changed, and they can copy or download their unsynced changes so the work is not silently lost.
5. **Given** a page was deleted while the editor was offline, **When** they reconnect, **Then** the queued edits are not applied, and the editor is told the page no longer exists and is offered a way to copy or download their unsynced content.
6. **Given** an editor reconnects, **When** their queued edits are merged, **Then** the edits are recorded as made by the authenticated person who reconnected, never by an identity stated in the queued data.

---

### User Story 3 - See who is on the page (presence) (Priority: P2)

While editing, people see who else is on the page: an avatar strip, each collaborator's name and colored cursor or selection, and which section they are working in. This helps them avoid editing the same thing at once.

**Why this priority**: Presence makes multi-writer editing usable, but editing works without it. It depends on Story 1.

**Independent Test**: Open the page as three members. Confirm each sees the other two in the presence strip with names, avatars and live cursor positions. Then join late as a fourth member and confirm the current presence set appears immediately.

**Acceptance Scenarios**:

1. **Given** three members are on a page, **When** one moves their cursor or selects text, **Then** the others see that cursor or selection, labelled with the person's display name and a consistent color, within 1 second.
2. **Given** a member joins a page others are already on, **When** the page loads, **Then** they immediately see everyone currently present, along with a short recent-activity list (who was here and left within the last 10 minutes).
3. **Given** any participant, **When** presence information is shown to others, **Then** it includes only display name, avatar, color, cursor/selection and current section. Email addresses and other contact details are never sent to other participants.
4. **Given** a client tries to show itself in presence under someone else's name or avatar, **When** its presence update reaches the server, **Then** the server replaces the identity fields with the authenticated person's own profile.
5. **Given** a page is published to the public portal and guests are viewing it, **When** members and guests are present, **Then** guests see at most an anonymous count of viewers (no names, avatars, cursors or emails of members). Members see guests only as anonymous "Guest" entries without identifying details.
6. **Given** a participant leaves the page or disconnects, **When** 30 seconds pass without a heartbeat, **Then** they are removed from the live presence set.

---

### User Story 4 - Restore a previous version (Priority: P2)

After a bad edit, a page editor opens the page's version history, previews yesterday's version, and restores it. Everyone currently on the page sees the restored content, and the pre-restore state is kept as its own version so the restore can itself be undone.

**Why this priority**: This is a safety net for multi-writer editing and a compliance need (Caldera Health's versioned runbooks). It depends on Story 1.

**Independent Test**: Edit a page over time so that several versions exist. As an editor, restore an earlier version while another editor is connected. Confirm the content matches the chosen version, the other editor sees it live, a version holding the pre-restore state exists, and the restore appears in the page's activity with the actor and time.

**Acceptance Scenarios**:

1. **Given** a page has been edited, **When** 10 minutes of editing have elapsed, or editing has been idle for 2 minutes after changes, **Then** a new version is recorded automatically, unless the content is unchanged since the last version.
2. **Given** a member with read access opens version history, **When** they select a version, **Then** they can preview it read-only, along with who contributed and when it was captured.
3. **Given** a member with edit access selects a version and confirms "Restore", **When** the restore completes, **Then** the page content equals the selected version, every connected participant sees the change live, and a version holding the immediately pre-restore content is recorded.
4. **Given** a member's access was reduced to read-only after they opened the page, **When** they attempt a restore, **Then** the restore is refused. Restore always checks the person's current access at the moment of the request.
5. **Given** another editor is typing when a restore happens, **When** the restore is applied, **Then** every client converges to the same content and the restore is recorded in page activity with the actor, time and source version.
6. **Given** a version was captured from a page containing embeds, **When** that version is previewed or restored, **Then** the embeds show the referenced entity's current content, resolved for the viewer's own access (see Story 5). Content from another entity is never stored inside the version.

---

### User Story 5 - Live embeds of other pages and work items (Priority: P3)

A page includes a "live block" that mirrors the Architecture page, or a work item. When the source changes, the embed updates. Each reader sees an embed only if they are allowed to see its source.

**Why this priority**: This is a high-value need for heavy-embed customers (Northwind Labs), but it is additive. It depends on Stories 1 and 4.

**Independent Test**: Embed page B and work item W into page A. Edit B and confirm the embed in A updates for an open reader. Then open A as a member who can read A but not B. Confirm the embed of B shows a "restricted" placeholder that reveals nothing about B's content or title.

**Acceptance Scenarios**:

1. **Given** page A embeds page B, **When** B is edited, **Then** readers of A who can read B see the updated content within 5 seconds.
2. **Given** a member can read page A but not page B (or work item W), **When** they open, export or view a version of A, **Then** the embed is shown as "You don't have access to this content". B's (or W's) title, content and existence details are never sent to that member.
3. **Given** an editor inserts an embed, **When** they pick the source, **Then** they can only choose pages and work items they can currently read. A reference that a client fabricates to an entity the editor cannot read is shown as restricted to anyone who also cannot read it.
4. **Given** embeds are nested (A embeds B, which embeds C), **When** A is rendered, **Then** nested embeds resolve up to 3 levels deep. Deeper embeds appear as a link, and each level is checked against the reader's access separately.
5. **Given** an embed cycle (A embeds B, which embeds A), **When** A is rendered, **Then** the cycle is detected, the repeated embed appears as a link, and rendering completes normally.
6. **Given** the embedded entity is deleted, archived or in another workspace, **When** the embed is rendered, **Then** a "content unavailable" placeholder is shown. Embeds never resolve across workspaces.
7. **Given** a page is published to the public portal, **When** a guest views it, **Then** an embed shows content only if its source is itself published to the same audience. Otherwise it shows the restricted placeholder.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A product manager exports a specification to PDF. Headings, lists, tables, code blocks, diagrams, images and readable embeds come out as they appear in the editor. An enterprise workspace can apply its letterhead template.

**Why this priority**: This is a compliance and sharing need (Caldera Health, Harbor Legal), and it feeds sibling features (portal download, archive rendering). It depends on Story 5 for embeds.

**Independent Test**: Export a page containing every supported block type, an uploaded image, an external image and an embed the exporter cannot read. Confirm the PDF matches the editor rendering, includes the uploaded image, handles the external image according to the rules below, and shows the restricted placeholder for the unreadable embed.

**Acceptance Scenarios**:

1. **Given** a member with read access to a page, **When** they export it to PDF, **Then** the PDF reflects the current content with all supported block types rendered as in the editor, and is delivered within 30 seconds for pages up to 50 printed pages.
2. **Given** the page contains images uploaded to the workspace, **When** it is exported, **Then** those images are included at appropriate size and quality.
3. **Given** the page references an external image URL, **When** it is exported, **Then** the image is included only if it is publicly reachable over HTTPS, is a supported image type, and is within the size limit (10 MB and 40 megapixels). Addresses that resolve to internal, private, loopback, link-local or cloud-metadata networks are never contacted. An image that cannot be included appears as a captioned link.
4. **Given** the page contains embeds, **When** it is exported, **Then** each embed is resolved using the exporting person's own access, as in Story 5.
5. **Given** a workspace admin has uploaded an export template (header/footer, cover page, section styles), **When** a member exports with that template, **Then** the layout is applied, and the template's fields (page title, export date, page author, workspace name, exported-by name) are filled in. Templates can only lay out and style content. They cannot run code, fetch resources, or read any data other than those fields.
6. **Given** a template is invalid, oversized (over 1 MB) or exceeds rendering limits, **When** it is uploaded or applied, **Then** it is rejected with a clear message and the export can proceed with the default layout.
7. **Given** a guest uses the portal "download this page", **When** the PDF is produced, **Then** it contains only content visible to that guest on the published page.

---

### User Story 7 - Catch-up sync for constrained mobile clients (Priority: P4)

On an intermittent connection where keeping a live connection open is impractical, a mobile client asks for "everything that changed since version N" and brings its local copy up to date.

**Why this priority**: This is needed by one design partner (Vantage Mobility) and is the last rollout phase. Live connections (Story 2) already cover most offline cases.

**Independent Test**: Record a page's current server version and make further edits. Request changes since that version and confirm that applying them brings a local copy to the current content. Confirm that a request from a person without read access is refused, and that the refusal does not reveal whether the page exists.

**Acceptance Scenarios**:

1. **Given** a member with read access and a known server version, **When** they request changes since that version, **Then** they receive every change after that version, in order, along with the new current version. Large responses are split into pages.
2. **Given** a requester without read access to the page (including someone from another workspace), **When** they request changes, **Then** the request is refused with the same response as for a page that does not exist.
3. **Given** a requester supplies a version that is invalid, in the future, or older than the retained change history, **When** they request changes, **Then** they are told to perform a full reload of the page instead of receiving partial or incorrect data.
4. **Given** the page contains embeds, **When** changes are returned, **Then** they contain only the page's own content and embed references, never resolved content of embedded entities.
5. **Given** a client sends requests faster than 60 per minute for one page, **When** the limit is exceeded, **Then** further requests are throttled with a retry-after indication.

---

### Edge Cases

- **Permission change during a long session**: A connection can last for hours. Access removal, a downgrade to read-only, removal from the project or workspace, a page becoming private, page lock, archive or deletion, and account deactivation or logout must all take effect within 30 seconds on every open connection, on every server node.
- **Permission upgrade during a session**: A read-only viewer who is granted edit access gains it on their next reconnect or re-check (within 30 seconds). No page reload is needed.
- **Session expiry**: When the person's sign-in session expires or is revoked, open connections are closed within 30 seconds and the person must sign in again. Unsynced edits are kept locally.
- **Malformed or oversized messages**: Changes or presence updates that are malformed, exceed 2 MB per message, or would push the page past its maximum size (10 MB of content) are rejected without affecting the page or other participants. The connection that sent them is closed.
- **Flooding**: A single connection sending more than a reasonable rate (for example, over 100 changes per second sustained for 10 seconds) is throttled, and then disconnected if it persists. Other participants are unaffected.
- **Very large offline queues**: Queued edits are replayed in bounded batches. A replay that cannot complete (for example, because the content is too large) leaves the remaining edits queued locally and tells the user, rather than partially applying them silently.
- **Duplicate replay**: Replaying the same queued edits twice (for example, after a dropped acknowledgement) has no additional effect.
- **Wrong-document targeting**: A connection or request that names a page in a different workspace or project than the one the person is browsing, or a page identifier that does not exist, is refused with a response that does not reveal whether the page exists.
- **Server node failure or restart**: Participants reconnect automatically, with no loss of acknowledged edits. Unacknowledged edits stay queued on the client and are replayed.
- **Two nodes writing a version at once**: Only one version is recorded per capture interval. Concurrent captures never corrupt or duplicate history.
- **Restore during an offline editor's absence**: When an offline editor reconnects after a restore, their queued edits merge on top of the restored content, consistent with Story 2.
- **Embed source permissions change**: When a reader loses access to an embedded source, the embed switches to the restricted placeholder within 30 seconds for open sessions.
- **Export of a very large page or many images**: Exports exceeding 200 printed pages, 100 images or 60 seconds of processing fail with a clear message instead of degrading the service for others.
- **Feature flag off**: With `FEATURE_COEDIT` disabled, pages behave exactly as they do today. Offline edits queued under the flag are kept locally and synced once the flag is re-enabled or the page is opened in the current editing mode.

## Requirements *(mandatory)*

### Functional Requirements

**Live multi-writer editing**

- **FR-001**: The system MUST let any number of people with edit access to a page edit it at the same time (supporting at least 50 simultaneous participants, of whom at least 20 are editing). Concurrent changes MUST merge automatically, with no lost input and with all participants converging to identical content.
- **FR-002**: The system MUST deliver each accepted change to all other participants on the page, across all server nodes, within 1 second at the 95th percentile under normal network conditions.
- **FR-003**: The system MUST verify, when a connection is opened, that the person is authenticated and has at least read access to the named page. The page MUST belong to the workspace and project named in the request. The system MUST refuse the connection otherwise, without revealing whether the page exists.
- **FR-004**: The system MUST enforce access on every incoming change. Changes from a connection that holds only read access, or whose access is no longer valid, MUST be rejected and MUST NOT be stored or forwarded.
- **FR-005**: The system MAY remember a connection's access level to avoid a permission round-trip per keystroke. When it does, it MUST re-validate that access no later than every 30 seconds. It MUST also act within 30 seconds on access-change events (access removed or downgraded, membership removed, page made private, locked, archived or deleted, user deactivated, session revoked), on all server nodes. Acting means downgrading the connection to read-only or closing it, as appropriate.
- **FR-006**: When access is removed or reduced mid-session, the system MUST tell the affected person why, and MUST preserve any of their unsynced local edits on their device.
- **FR-007**: Existing page rules MUST continue to apply. Locked and archived pages are read-only to everyone. Private pages are accessible only to those currently permitted.
- **FR-008**: The system MUST reject malformed messages, messages over 2 MB, and changes that would grow a page beyond 10 MB, and MUST rate-limit each connection. None of these conditions may affect other participants.

**Offline editing and resync**

- **FR-009**: The web editor MUST let a person with edit access keep editing an open page while offline. It MUST persist their unsynced edits on the device so that they survive tab close, browser restart and device restart, and it MUST show a clear sync-status indicator (synced / syncing / offline with unsynced changes / sync failed).
- **FR-010**: On reconnect, the client MUST re-establish a fully authorized connection (FR-003) before replaying queued edits. The system MUST then apply queued edits only if the person currently has edit access to the page.
- **FR-011**: The system MUST attribute all replayed edits to the authenticated person on the reconnected connection, and MUST ignore any author identity carried in the queued data.
- **FR-012**: The system MUST NOT discard queued edits based on their age alone. Edits made over any offline period MUST merge as long as FR-010 is satisfied.
- **FR-013**: When queued edits cannot be applied (access lost, page deleted, size limits), the system MUST keep them on the device, tell the person why, and offer a way to copy or download the unsynced content.
- **FR-014**: Replay MUST be idempotent. Applying the same queued edits more than once MUST have no additional effect.

**Presence**

- **FR-015**: The system MUST show each participant who else is on the page: display name, avatar, a consistent color, cursor or selection, and current section. Updates MUST arrive within 1 second at the 95th percentile.
- **FR-016**: The system MUST set the identity fields in presence (name, avatar, user identifier) from the authenticated person's profile, not from client-supplied values.
- **FR-017**: The system MUST NOT send email addresses or any contact details beyond display name and avatar to other participants.
- **FR-018**: On a page published to the portal, guests MUST NOT receive members' identities, cursors or selections; at most an anonymous viewer count is shown. Members MUST see guests only as anonymous entries.
- **FR-019**: Late joiners MUST receive the current presence set and a recent-activity list covering the last 10 minutes. That list MUST be subject to the same restrictions as FR-017 and FR-018, MUST be held only in memory, and MUST NOT be persisted.
- **FR-020**: Participants MUST be removed from presence within 30 seconds of disconnecting or going silent.

**Version history and restore**

- **FR-021**: The system MUST capture a page version after every 10 minutes of active editing and after 2 minutes of idleness following changes, skipping captures when content is unchanged. Each version MUST record capture time and contributing people.
- **FR-022**: Only one version per capture event MUST be recorded even when multiple server nodes host the page. Version capture MUST never corrupt page content.
- **FR-023**: People with read access MUST be able to list and preview versions read-only. People without current read access MUST NOT be able to list or preview any version.
- **FR-024**: People with edit access MUST be able to restore a version. Restore MUST check the person's access at the time of the request, not a remembered access level.
- **FR-025**: A restore MUST record the pre-restore content as a new version, apply the selected content so that all connected participants see it live, and converge with concurrent edits.
- **FR-026**: Each restore MUST be recorded in page activity with actor, time and source version.
- **FR-027**: Versions MUST store only the page's own content, including embed references, never resolved content of embedded entities.
- **FR-028**: Versions MUST be retained per the workspace's existing page-version retention. In the absence of one, all versions from the last 30 days are kept, plus at least one version per day for 1 year.

**Live embeds**

- **FR-029**: Editors MUST be able to insert an embed of a page or work item they can currently read, from the same workspace only.
- **FR-030**: When any embed is shown, exported, previewed in a version, or delivered to a late joiner, the system MUST resolve it using the access of the person who will see the output. Embeds MUST NOT be resolved with the containing page's access or a service identity. Unreadable, deleted, archived or cross-workspace sources MUST render as a placeholder that reveals no title or content.
- **FR-031**: Readers MUST see embed content update within 5 seconds of a source change, and the restricted placeholder within 30 seconds of losing access to the source.
- **FR-032**: Nested embeds MUST resolve to a maximum depth of 3, with a separate access check at each level, and with cycle detection. Embeds beyond the limit or forming a cycle MUST render as links.
- **FR-033**: For portal guests, embeds MUST show content only when the source is itself published to the same audience.

**PDF export**

- **FR-034**: People with read access MUST be able to export a page to PDF that reproduces all supported block types as rendered in the editor, including uploaded images, diagrams and readable embeds (resolved per FR-030).
- **FR-035**: The export MUST include only images stored in the page's own workspace and readable by the exporter, plus external images that are on public HTTPS addresses, of a supported image type, and no larger than 10 MB and 40 megapixels. The system MUST NOT contact internal, private, loopback, link-local or metadata network addresses, including through redirects. Images that are excluded MUST appear as captioned links.
- **FR-036**: Only workspace admins MUST be able to upload, replace or delete export templates. Templates MUST be declarative layout/styling only, limited to the fields page title, export date, page author, workspace name and exporting person's name. They MUST NOT be able to execute code, load external resources, or access other data. Templates MUST be at most 1 MB.
- **FR-037**: Each export MUST be bounded to 200 printed pages, 100 images and 60 seconds of processing. Exceeding any bound MUST fail the export with a clear message without degrading service for other users.
- **FR-038**: Portal "download this page" exports MUST include only content visible to the guest on the published page.

**Catch-up sync**

- **FR-039**: The system MUST provide a way for an authenticated client with read access to fetch, in order and in pages, all changes to a page since a given server version, together with the new current version.
- **FR-040**: Catch-up requests MUST check authentication and current read access on every request. Unauthorized requests and requests for non-existent pages MUST receive the same response.
- **FR-041**: Catch-up requests with invalid, future, or no-longer-retained versions MUST receive an instruction to reload the full page.
- **FR-042**: Catch-up responses MUST contain only the page's own changes and embed references, never resolved content of embedded entities.
- **FR-043**: Catch-up requests MUST be rate-limited to 60 per minute per person per page.

**Rollout, audit and compatibility**

- **FR-044**: All capabilities MUST be gated by the `FEATURE_COEDIT` flag and deliverable in phases: live editing → presence → offline → embeds → versions → export → catch-up sync. With the flag off, page behavior MUST be unchanged.
- **FR-045**: The system MUST log security-relevant events for audit: rejected connections, rejected changes, mid-session access revocations, restores, template changes, and blocked export fetches. Logs MUST NOT include page content.
- **FR-046**: Existing page content MUST open in Live Co-edit without migration loss, and the existing single-user editing behavior MUST continue to work for pages opened while the flag is off.

### Key Entities

- **Page**: An existing Plane document within a project and workspace. It carries access (public/private), owner, lock and archive state. It is the unit of co-editing, versioning, embedding and export.
- **Co-edit Session / Connection**: One person's live attachment to one page. It carries the authenticated identity, the current access level (read or edit), and the time access was last validated.
- **Change**: An incremental edit to a page's content made by one authenticated person. It is ordered by a server version number per page.
- **Offline Change Queue**: Unsynced changes held on a person's device for a specific page, with sync status. It is never trusted as proof of identity or permission.
- **Presence Entry**: An ephemeral record of a participant's display name, avatar, color, cursor/selection and current section. It is not persisted, and recent-activity entries expire after 10 minutes.
- **Page Version**: A captured copy of a page's own content at a point in time, with capture time, contributors, and (for restores) actor and source version.
- **Embed Reference**: A block in a page that points to another page or work item in the same workspace. It stores only the reference, never the source content.
- **Export Template**: A workspace-level, admin-managed declarative layout (header/footer, cover page, section styles) with a fixed set of fillable fields.
- **Export Job**: A request by one person to render one page to PDF, with template choice, status, and resource limits.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In 95% of cases, an edit appears to other participants on the same page within 1 second. Pages with 20 simultaneous editors remain responsive (typing feels instant) for every participant.
- **SC-002**: Fewer than 0.1% of multi-writer sessions end with participants holding divergent content or reporting lost input.
- **SC-003**: More than 99.5% of offline reconnections, for people who still have edit access, sync all queued edits with no data loss, including after 14+ days offline.
- **SC-004**: In 100% of tested cases, a revoked or downgraded person can no longer edit (or, if fully revoked, read) an open page within 30 seconds of the change.
- **SC-005**: In security testing, 0 cases of content disclosure through embeds, versions, export, presence or catch-up sync to people without access to that content. This includes portal guests and cross-workspace attempts.
- **SC-006**: In security testing, 0 server-initiated requests to internal, private or metadata network addresses during export.
- **SC-007**: In 95% of exports of pages up to 50 printed pages, the PDF is delivered within 30 seconds. In a side-by-side review, 95% of supported block types render equivalently to the editor.
- **SC-008**: An editor can find and restore a previous version in under 1 minute, and 100% of restores are recorded in page activity.
- **SC-009**: Design partners (Northwind, Atlas, Caldera, Harbor, Meridian, Vantage) confirm during the beta that their primary use case is met, and the share of editing-related support tickets about overwritten or lost page content drops by 50% within one quarter of general availability.

## Assumptions

These decisions resolve ambiguities and open questions in the PRD, recorded in place of clarification questions because no reviewer was available.

1. **Connection-level permission caching (PRD §6.2)**: The PRD caches the access check for the life of a connection (hours) with no revocation. Decision: caching for latency is allowed, but access must be re-validated at least every 30 seconds and on access-change events (FR-005). Every change is checked against the current cached level, so read-only connections can never write (FR-004). Rationale: a person removed from a project must not keep editing or reading for hours. The p99 authorization target is met by the cache, and a check every 30 seconds adds negligible per-keystroke cost.
2. **Trusting offline queues (PRD §6.3)**: The PRD accepts queued changes "as authored by that client's principal" regardless of age. Decision: identity always comes from the reconnected, authenticated connection (FR-011). Queued edits apply only if the person *currently* has edit access (FR-010). There is no maximum age (resolving PRD open question "max offline-op age"), so field users don't lose work. Unappliable edits are kept locally and offered for copy/download instead of being merged.
3. **Embed authorization (PRD §6.4)**: The PRD resolves embeds under the containing page's authorization, which would leak private pages and work items to anyone who can read the containing page. Decision: embeds are always resolved with the access of the person viewing the output (FR-030). Versions and catch-up responses store and return references only. Embed depth limit (PRD open question): **3 levels**, with cycle detection.
4. **Presence data (PRD §6.5)**: The PRD broadcasts email to all participants, including portal guests. Decision: email and contact details are never broadcast. Identity fields are set by the server. Guests see only an anonymous count. Members see guests anonymously. Awareness history retention (PRD open question): **10 minutes, in memory only**.
5. **Restore authorization (PRD §6.6)**: Restore re-checks access at request time rather than relying on the connection's cached level. Restore is non-destructive: the pre-restore state becomes a version. Capture interval "N": **10 minutes active / 2 minutes idle**.
6. **Export media fetching (PRD §6.7)**: Server-side fetching of arbitrary image URLs would allow requests into internal networks. Decision: workspace-stored images are fetched under the exporter's access, and external images only from public HTTPS addresses with size, type and pixel limits, re-validated on redirects (FR-035).
7. **Export templates (PRD open question "sandboxed? compute?")**: Templates are declarative and admin-managed, with a fixed field list, no code execution or external loading, a 1 MB size limit, and each export is bounded to 60 seconds / 200 pages / 100 images (FR-036, FR-037).
8. **Mobile catch-up endpoint (PRD §6.8)**: The PRD does not specify authorization. Decision: per-request authentication and read access, a uniform not-found response, a reload instruction for invalid or expired versions, paginated output, and a limit of 60 requests per minute (FR-039–FR-043). The endpoint is read-only in v1: mobile clients push edits through a live connection, which gets full per-change enforcement. Change history is retained at least as long as the 30-day version window, so older versions trigger a full reload.
9. **Access model**: The PRD reuses the sibling "Grants" model (`page.read` / `page.write`). Until Grants ships, "read access" and "edit access" map to Plane's existing page permissions: project membership role, page public/private access, ownership, and lock/archive state. Live Co-edit must work with either model without behavior changes visible to users.
10. **Mobile client scope**: The native mobile offline client is not in this repository. This feature delivers the server-side behavior and the web client's offline editing, and the server rules apply identically to any client.
11. **Portal**: Portal pages remain read-only. Guests can view live updates of published pages, with presence and embed restrictions (FR-018, FR-033), and can download a PDF limited to published content (FR-038).
12. **Non-goals (from PRD)**: There is no real-time editing of work-item structured fields, no co-editing in the public portal, and no end-to-end encryption. The server processes plaintext content to merge, version and render.
13. **Limits**: The numeric limits (2 MB per message, 10 MB per page, 100 changes per second per connection, 10 MB / 40 MP per image, 1 MB per template) are initial defaults chosen from common industry practice. They are operator-configurable for self-managed instances.
14. **Dependencies**: The feature depends on the existing real-time collaboration service and editor, the existing page and page-version records, workspace asset storage, the existing PDF export capability (which is extended rather than replaced), and a mechanism to publish access-change events to all real-time server nodes.
