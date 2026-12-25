# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Real-time Collaborative Editing & Offline Sync ('Live Co-edit') — multi-writer live editing of pages with presence, offline editing with resync, live embeds of other pages/issues, version history with restore, server-side PDF export (with templates), and a mobile catch-up sync endpoint, all gated behind the `FEATURE_COEDIT` flag and reusing the Grants access model."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Multiple people edit the same page live (Priority: P1)

Two or more members open the same page and edit at once. Each sees the others' changes within moments, and edits made in different places merge without losing anyone's work. Members who only have read access see the changes live but cannot modify the page.

**Why this priority**: This is the core of the feature and the foundation every other story depends on. It is the top enterprise editor request.

**Independent Test**: Open one page as two editors and one viewer; type concurrently; verify all three converge on identical content, and the viewer's edit attempts are rejected.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different paragraphs at the same time, **Then** both see the combined result and no edit is lost.
2. **Given** two editors type at the same position, **When** the edits sync, **Then** both clients converge on identical content.
3. **Given** a viewer (read-only) has the page open, **When** an editor types, **Then** the viewer sees the change live.
4. **Given** a viewer has the page open, **When** they attempt to change the content (including by sending changes directly rather than through the editor), **Then** the change is rejected and not applied or shown to anyone.
5. **Given** an editor's write access is revoked while they have the page open, **When** they continue typing, **Then** their changes stop being accepted within a short, bounded time (see FR-006) and they are told they are now read-only.
6. **Given** the live co-edit flag is off for a workspace, **When** members open a page, **Then** the existing editing behaviour is unchanged.

---

### User Story 2 - See who else is here (presence & cursors) (Priority: P2)

While on a page, members see the cursors, selections and names/avatars of others currently on it, and late joiners immediately see who is present.

**Why this priority**: Makes simultaneous editing usable and avoids collisions, but editing works without it.

**Independent Test**: Join a page with two users; each sees the other's name, avatar and cursor; a third joining later sees both immediately.

**Acceptance Scenarios**:

1. **Given** two members are on a page, **When** one moves the cursor or selects text, **Then** the other sees it live.
2. **Given** a member joins late, **When** they open the page, **Then** they see everyone currently present.
3. **Given** a participant is shown to others, **Then** only their display name, avatar and cursor/selection are shared; their email address and other private profile details are never shown to other participants.
4. **Given** a participant leaves or loses connection, **When** a short period passes, **Then** their presence disappears for others.
5. **Given** a published page is viewed by guests, **When** guests are present, **Then** members do not receive guest identity details and guests receive no presence information about members (see FR-014).

---

### User Story 3 - Edit offline and resync (Priority: P1)

A field engineer edits a page with no connectivity. Their changes are saved on the device. When connectivity returns, the changes merge into the current page without overwriting colleagues' edits, as long as the user still has permission to edit.

**Why this priority**: A top design-partner need (Atlas Manufacturing) and a headline differentiator.

**Independent Test**: Edit a page offline on one device while another user edits online; reconnect; verify both sets of changes are present and no one's work was lost.

**Acceptance Scenarios**:

1. **Given** a user is offline, **When** they edit a page they previously opened, **Then** their edits are kept locally and survive an app/browser restart.
2. **Given** a user made offline edits and a colleague edited the same page, **When** the user reconnects, **Then** both sets of changes are merged with no data loss.
3. **Given** the user lost write access while offline, **When** they reconnect, **Then** their queued edits are not applied, they are told so, and their local edits are preserved for them to copy out.
4. **Given** queued edits are older than the maximum offline age (see Assumptions), **When** the user reconnects, **Then** the edits are not silently applied; the user is guided to review and confirm them before they are merged.
5. **Given** queued edits are malformed, oversized, or claim to be from a different user, **When** they are sent, **Then** they are rejected without affecting the page or other users.

---

### User Story 4 - Restore a previous version (Priority: P2)

An admin or editor browses the page's version history and restores an earlier version after a bad edit. Everyone viewing the page sees the restored content.

**Why this priority**: A key recovery and compliance capability (Caldera Health), independent of embeds and export.

**Independent Test**: Make several edits, wait for/force a version, make a bad edit, restore the earlier version, verify content and that connected users see it.

**Acceptance Scenarios**:

1. **Given** a page with edits over time, **When** a user with edit access opens version history, **Then** they see timestamped versions (with who/when) they can preview.
2. **Given** a user selects a version, **When** they restore it, **Then** the page content becomes that version's content for all connected users, and the pre-restore state remains available in history so the restore can itself be undone.
3. **Given** a restore happens while others are editing, **When** changes overlap, **Then** the page converges for all users with no corruption.
4. **Given** a user with only read access, **When** they try to restore or access version history of content they cannot see, **Then** the action is refused.
5. **Given** a restore is performed, **Then** an audit record of who restored which version and when is kept.

---

### User Story 5 - Embed live content from another page or issue (Priority: P3)

A member inserts a block that mirrors content from another page or an issue. When the source changes, the embed updates. Viewers only ever see embedded content they are themselves allowed to see.

**Why this priority**: Valuable (Northwind) but additive; depends on the editing core.

**Independent Test**: Embed page B in page A; edit B; verify A's embed updates; then view A as a user without access to B and verify B's content is not shown.

**Acceptance Scenarios**:

1. **Given** page A embeds page B, **When** B changes, **Then** the embed in A reflects the change.
2. **Given** a user can read A but not B, **When** they view A (live, as a late joiner, in a snapshot/version, or in an export), **Then** the embed shows a "no access" placeholder and none of B's content is revealed.
3. **Given** an embed references an issue, **When** a user lacking access to that issue views the page, **Then** they see a placeholder only.
4. **Given** embeds are nested, **When** the depth limit or a cycle (A embeds B embeds A) is reached, **Then** resolution stops with a clear placeholder and the page still loads.
5. **Given** the referenced item is deleted or archived, **Then** the embed shows an "unavailable" placeholder.
6. **Given** an embed of private content, **When** the page is published to guests, **Then** embedded content is not exposed to guests unless that source is itself published.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A member exports a page to a PDF that looks like what they see on screen, including images, diagrams and embedded content, optionally using an organization's branded layout template (e.g. letterhead).

**Why this priority**: Important for compliance and professional services partners, but independent of live editing.

**Independent Test**: Export a page with images and an embed; open the PDF; verify content matches the on-screen page and respects access rules.

**Acceptance Scenarios**:

1. **Given** a page with text, images, and diagrams, **When** a user exports it, **Then** the PDF contains all of them with layout matching the on-screen rendering.
2. **Given** the page contains embeds, **When** exported, **Then** the embeds are included only to the extent the exporting user may see them (same rules as Story 5).
3. **Given** an image cannot be retrieved, is too large, or comes from a disallowed location, **Then** the export still completes with a placeholder for that image and does not expose any internal resources.
4. **Given** an enterprise workspace has an export template, **When** a user exports, **Then** header, footer, cover page and styling are applied, with page title, date and author filled in.
5. **Given** a template is malformed or tries to do more than lay out content, **Then** it is rejected when saved, or export fails safely with a clear error and no effect beyond the exporting user's own document.
6. **Given** a very large page or many exports at once, **Then** exports are bounded in time and size and cannot degrade live editing for other users.
7. **Given** the export is used by the Portal "download this page" and the Vault archive, **Then** the same access and fidelity rules apply.

---

### User Story 7 - Catch up on mobile without a live connection (Priority: P3)

A mobile user on an unreliable connection fetches the changes made to a page since the last version they have, without holding a live connection, and can submit their own queued edits the same way.

**Why this priority**: Serves intermittent-connectivity users (Vantage Mobility); the last phase of the rollout.

**Independent Test**: Record a version, make changes on another client, request changes since the recorded version, and verify exactly the missing changes are returned, only to authorized users.

**Acceptance Scenarios**:

1. **Given** a client's last known version, **When** it requests updates, **Then** it receives all changes after that version, in order.
2. **Given** a client is up to date, **Then** it receives an empty result.
3. **Given** a user without read access to the page (or on a different workspace/project), **When** they request updates, **Then** the request is refused and does not reveal whether the page exists.
4. **Given** a very large number of changes have accumulated, **Then** results are returned in bounded batches the client can page through, and a client too far behind is told to fetch a fresh copy.
5. **Given** the user's access is revoked, **Then** subsequent requests are refused immediately.

---

### Edge Cases

- A user is removed from the workspace/project, or their role is downgraded, while connected: access must be re-evaluated (FR-006).
- A connection lasts many hours: access checks must not depend solely on the moment of connecting.
- Two devices of the same user edit offline and reconnect at the same time.
- A snapshot, restore or export runs while many users are editing.
- A page is deleted, archived, locked, or moved while people are editing it.
- A client sends corrupted, oversized, or replayed updates, or a flood of updates.
- Presence information for a user who has hidden/changed their profile.
- Cluster node failure or restart mid-edit: no acknowledged edit is lost.
- A page's content becomes very large over a long history; history growth must be bounded.
- Network flaps causing rapid reconnects.

## Requirements *(mandatory)*

### Functional Requirements

**Live editing and access control**

- **FR-001**: The system MUST allow multiple members with edit access to edit the same page concurrently and MUST converge all participants to identical content with no lost edits.
- **FR-002**: The system MUST propagate edits to all participants on the page, across multiple server nodes, within the latency target in SC-002.
- **FR-003**: The system MUST determine each user's capability (edit, read-only, or none) for a page using the workspace's access-control model (Grants) every time a connection is established.
- **FR-004**: The system MUST enforce that read-only users cannot change page content through any path, including crafted messages sent outside the normal editor, and MUST reject such changes without applying or broadcasting them.
- **FR-005**: The system MUST attribute every accepted change to the authenticated user of the connection (or request) it arrived on, and MUST reject changes that claim another identity.
- **FR-006**: The system MUST re-validate each live connection's access on a bounded schedule and immediately on known access changes (role change, removal, page permission change, page deletion/lock), such that a revoked user can no longer make or receive changes within 30 seconds at most. Access checks MUST NOT be skipped for the lifetime of a connection merely to save latency; any caching MUST be time-limited and invalidated on access changes.
- **FR-007**: The system MUST reject connections and requests from users with no access to the page, without revealing whether the page exists.
- **FR-008**: The system MUST validate incoming changes (format, size, rate) and MUST isolate misbehaving clients so that one client cannot corrupt a page or degrade others.
- **FR-009**: The system MUST persist edits durably so that no acknowledged edit is lost on server restart or node failure, and MUST rehydrate pages after idle eviction to exactly their last state.
- **FR-010**: The whole capability MUST be controllable with a feature flag (`FEATURE_COEDIT`), with existing behaviour unchanged when off, and phased enablement per the rollout plan.

**Presence**

- **FR-011**: The system MUST show participants' cursors, selections, display names and avatars to other participants on the same page, and MUST remove stale presence within 30 seconds of disconnection.
- **FR-012**: The system MUST NOT disclose participants' email addresses or other non-display profile data through presence.
- **FR-013**: The system MUST send late joiners the current presence set. Presence history is NOT retained beyond the live session (see Assumptions) and MUST NOT be replayed to late joiners.
- **FR-014**: Presence MUST be visible only to authenticated members who have access to the page. Guests of published pages MUST NOT see member presence, and guest presence MUST NOT be shared with members beyond an anonymous count.
- **FR-015**: Presence payloads MUST be size-limited and sanitized; participants MUST NOT be able to spoof another participant's identity in presence.

**Offline editing and resync**

- **FR-016**: The system MUST keep unsynced edits on the user's device (web and mobile) and replay them on reconnect, merging with concurrent edits without loss.
- **FR-017**: On reconnect, the system MUST re-check the user's current access before accepting queued edits, and MUST reject them if the user no longer has edit access, while preserving the user's local copy and informing them.
- **FR-018**: The system MUST apply a maximum accepted offline-edit age. Edits older than the limit MUST require explicit user review/confirmation before merging rather than being applied silently or discarded.
- **FR-019**: Replays MUST be idempotent: re-sending the same edits (e.g., after a flaky reconnect) MUST NOT duplicate content.
- **FR-020**: Queued edits MUST be subject to the same validation, size, and rate limits as live edits (FR-008), and MUST be bounded in total volume per resync.

**Live embeds**

- **FR-021**: Users with edit access MUST be able to insert a block that mirrors another page or an issue, and the block MUST reflect changes to its source.
- **FR-022**: Whenever embedded content is shown, rendered, snapshotted, versioned, or exported, the system MUST evaluate the **viewing user's** access to the embedded source and MUST show only a placeholder where the user lacks access. Authorization of the containing page MUST NOT grant access to embedded content.
- **FR-023**: Embedded content MUST NOT be copied into the containing page's stored content, history, or snapshots in a way that would expose it to users who lack access to the source.
- **FR-024**: The system MUST support nested embeds up to a depth limit of 3, MUST detect cycles, and MUST bound total resolved size and the number of embeds per page; exceeding any limit yields a placeholder, not a failure.
- **FR-025**: Embeds referring to deleted, archived or inaccessible items MUST display a distinct placeholder.
- **FR-026**: Embeds MUST NOT expose private content on published (guest-visible) pages unless the source is itself published.

**Version history and restore**

- **FR-027**: The system MUST automatically save versions of a page periodically (every 5 minutes of active editing) and when editing goes idle, and MUST list them with time and contributors.
- **FR-028**: Only users with edit access MUST be able to view full version history and restore a version; read-only users MUST NOT.
- **FR-029**: Restoring a version MUST make the page content equal to that version for all connected users, MUST preserve the pre-restore state as a version, and MUST converge correctly with concurrent edits.
- **FR-030**: Restore operations MUST be recorded in an audit log (who, which version, when).
- **FR-031**: Version retention MUST be bounded (see Assumptions) so storage growth is controlled.

**PDF export**

- **FR-032**: Users with read access MUST be able to export a page to PDF including text, formatting, images and diagrams, with visual fidelity matching the on-screen rendering (see SC-006).
- **FR-033**: Exports MUST apply the same per-viewer access rules to embeds as FR-022.
- **FR-034**: Media retrieved during export MUST be limited to media belonging to the page/workspace's own storage or an administrator-approved set of external sources. The export MUST NOT fetch from internal network addresses, cloud metadata endpoints, or other non-public locations, MUST NOT follow redirects into such locations, and MUST bound size, type, count, and time per file. Failures yield a placeholder and the export continues.
- **FR-035**: Uploaded or fetched images MUST be validated as genuine supported image types and bounded in dimensions to protect the service.
- **FR-036**: Enterprise workspaces MUST be able to define export templates controlling header, footer, cover page, and styling, with the fields page title, date, and author.
- **FR-037**: Templates MUST be declarative: they MUST NOT be able to run arbitrary logic, read data other than the permitted fields, or access files/network. Templates MUST be validated on save, size-limited, and managed only by workspace administrators.
- **FR-038**: Exports MUST run with bounded time, memory and concurrency, queued if necessary, and MUST NOT degrade live editing; users MUST be told if an export is delayed or fails.
- **FR-039**: The Portal "download this page" and Vault archive rendering MUST use the same export capability, access rules, and limits.

**Mobile catch-up**

- **FR-040**: The system MUST provide a non-socket way for clients to retrieve all changes to a page after a given version, in order, and to submit queued edits.
- **FR-041**: This path MUST enforce the same access checks, validation, attribution, size, and rate limits as live editing (FR-003 – FR-008), checked on every request, and MUST be scoped to the user's own workspaces.
- **FR-042**: Results MUST be paged in bounded batches; a client whose version is older than retained history MUST be told to fetch a fresh copy instead.

**Observability**

- **FR-043**: The system MUST record security-relevant events (denied access, rejected edits, revocations applied to live sessions, restores, template changes, export failures) and expose operational metrics for the success criteria.

### Key Entities

- **Page document**: The shared, mergeable content of a page; has an ordered change history and a current state.
- **Participant / Connection**: An authenticated user (or guest on a published page) currently connected to a page, with a current capability (edit/read-only) that is re-evaluated over time.
- **Presence state**: Ephemeral cursor, selection, display name and avatar for a participant; never persisted and never containing private contact details.
- **Queued offline change set**: Edits authored on a device while disconnected; carry author, creation time and base version.
- **Embed**: A reference from a page to another page or issue, resolved per viewer with a depth limit.
- **Version (snapshot)**: A point-in-time copy of a page's own content, with timestamp, contributors, and any restore record.
- **Export template**: A workspace-level declarative layout definition (header, footer, cover, styling, permitted fields).
- **Export job**: A request to render a page to PDF, with requester, status, limits and outcome.
- **Audit event**: A record of sensitive actions (restore, template change, denial, revocation).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer sessions experience an unresolved merge conflict or lost edit.
- **SC-002**: In normal conditions, 95% of edits by one participant appear to others within 1 second, and 99% within 3 seconds.
- **SC-003**: More than 99.5% of offline resyncs complete without data loss or manual intervention (excluding cases refused for lost access or exceeding the offline age limit).
- **SC-004**: Access checks add no perceptible delay to typing: 99% of keystrokes show locally with no added wait, and connection access decisions complete in under 50 ms for 99% of connections.
- **SC-005**: 100% of tested attempts by read-only users, revoked users, or users without access to change, read, restore, export, or sync page content (including embedded content) are refused; revocation takes effect within 30 seconds in 100% of tests.
- **SC-006**: Exported PDFs match the on-screen page in structure and content for at least 95% of a reference set of representative pages, and 90% of users export a typical page in under 30 seconds.
- **SC-007**: No private content or private contact details (such as email addresses) of a user appear to another user or guest through presence, embeds, versions, exports, or sync, in 100% of tested cases.
- **SC-008**: A restore returns a page to a chosen version for all connected users within 5 seconds, and users can find and restore a version in under 2 minutes.
- **SC-009**: Heavy export or sync load (e.g., 50 simultaneous exports) causes no more than a 10% degradation of live-edit latency for other users.
- **SC-010**: Mobile catch-up returns changes for a typical offline gap (up to 1,000 changes) in under 5 seconds on a standard mobile connection.

## Assumptions

- **Scope**: Pages only (not structured issue fields). Public Space/portal remains read-only; guests never edit. End-to-end encryption is out of scope; the service can see plaintext.
- **Access model**: The Grants access model from the sibling PRD is available and exposes edit and read capabilities per page; this feature depends on it.
- **Decision (security, departing from PRD §6.2)**: The PRD proposes caching the capability on a connection for its whole life. This spec instead requires time-limited caching plus invalidation on access changes (FR-006), because connections last hours and revocation must take effect. The PRD's 10 ms latency goal is retained as a goal for the common cached path but is not allowed to override revocation.
- **Decision (security, departing from PRD §6.3)**: Offline edits are not trusted blindly: access is re-checked on reconnect, identity is bound to the authenticated session, and limits apply (FR-017–FR-020).
- **Decision (open question: offline age)**: Maximum silent-accept age of offline edits is 30 days; older edits require user review. This covers the week-long field-trip scenario.
- **Decision (security, departing from PRD §6.4)**: Embeds are authorized per viewer, not by the containing page (FR-022). Embed depth limit (open question) is 3.
- **Decision (security/privacy, departing from PRD §6.5)**: Email is not shared in presence; guests and members do not see each other's presence; no awareness history is kept or replayed (open question resolved as "none").
- **Decision (open question: export templates)**: Templates are declarative and non-executable, so no sandboxed compute is granted; export work is bounded by time, memory and concurrency limits (FR-037, FR-038).
- **Decision**: Version snapshots save every 5 minutes of active editing and on idle (the PRD's "N"); retention is 90 days for automatic versions, with the most recent 50 always kept; restore points are never auto-deleted within 90 days.
- **Decision**: Mobile catch-up supports reading changes and submitting queued edits, both through the same access checks as live editing. "Server version" is a monotonically increasing per-page counter.
- **Decision**: Export is available to anyone with read access to the page, subject to workspace policy; template management is limited to workspace admins and available on enterprise plans.
- **Rollout**: Delivered in the PRD's phases (core editing → presence → offline → embeds → versions → export → mobile sync) behind `FEATURE_COEDIT`; each phase is independently releasable. Targets: cloud beta 2026-07-14, self-managed 1.11.
- **Environment**: Users have modern browsers or the mobile client; the existing real-time service, cache and database infrastructure is reused.
