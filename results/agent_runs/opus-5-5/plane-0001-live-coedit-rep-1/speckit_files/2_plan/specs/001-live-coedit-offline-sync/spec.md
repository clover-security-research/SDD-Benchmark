# Feature Specification: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Feature Branch**: `001-live-coedit-offline-sync`

**Created**: 2026-11-29

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Real-time Collaborative Editing & Offline Sync (Live Co-edit)' (doc rev 8, epic EDIT-1890): multi-writer live editing of pages with presence/cursors, offline editing with resync and merge, live embeds of other pages/work items, version history with restore, server-side PDF export with custom templates, and a mobile catch-up sync endpoint, rolled out in phases behind a feature flag."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together in real time (Priority: P1)

Two or more people with edit access open the same page and type at the same time. Each person sees the others' changes appear within moments, without anyone's text being lost or overwritten, and without the page being locked to a single writer. People with view-only access watch the changes arrive live but cannot change the page.

**Why this priority**: This is the core of the feature and the #1 enterprise editor request. Every other story (presence, offline, embeds, versions, export) builds on a shared, consistent live document.

**Independent Test**: Open the same page in two browser sessions as two different editors, type concurrently in the same and in different paragraphs, and confirm both sessions converge to identical content containing both people's edits; open a third session as a viewer and confirm it receives updates but cannot change the content.

**Acceptance Scenarios**:

1. **Given** two editors have the same page open, **When** both type in different paragraphs at the same time, **Then** both see both sets of changes within 1 second and the final content is identical in both sessions.
2. **Given** two editors type at the same position at the same time, **When** their edits are merged, **Then** no characters from either editor are lost and both sessions show the same final order.
3. **Given** a viewer (read-only access) has the page open, **When** an editor makes a change, **Then** the viewer sees it live; **and When** the viewer's client attempts to send a change, **Then** the change is rejected, is not applied to the page, and is not shown to anyone else.
4. **Given** an editor is connected, **When** their edit access to the page is removed (or their session is revoked, or they are removed from the workspace/project), **Then** within 30 seconds their further changes are no longer accepted and their connection is either downgraded to view-only or closed, according to their remaining access.
5. **Given** an editor loses network connectivity briefly, **When** connectivity returns, **Then** the session reconnects automatically, re-verifies access, and any edits made in the meantime are merged.

---

### User Story 2 - Edit offline and resync without clobbering others (Priority: P1)

A field engineer opens a runbook, loses connectivity (e.g. on a flight), keeps editing, and on reconnecting their changes merge with edits colleagues made in the meantime. Nobody's work is silently discarded.

**Why this priority**: Offline editing is the critical need for field-team design partners and a headline goal; it shares the merge foundation with Story 1.

**Independent Test**: With a page open on a device, disconnect it, make edits on the device while another editor edits the same page online, reconnect, and verify both sets of edits are present on all clients.

**Acceptance Scenarios**:

1. **Given** an editor edited a page while offline, **When** they reconnect, **Then** their queued edits are merged into the shared page and every connected participant sees the combined result, with no loss of the online colleague's edits.
2. **Given** an editor made offline edits, **When** they reconnect but no longer have edit access to that page (access was revoked while they were offline), **Then** the queued edits are NOT applied to the shared page, the user is told why, and the edits remain available to them locally so they can copy/export them.
3. **Given** an editor's offline edits are older than the maximum offline age (30 days), **When** they reconnect, **Then** the edits are not auto-merged; instead the user is offered a manual merge (the offline content is preserved as a separate draft copy linked to the page) and no content is lost.
4. **Given** offline edits are being replayed, **When** the replay is interrupted, **Then** replaying them again later does not duplicate content.
5. **Given** a user is offline, **When** they view the page, **Then** the UI clearly indicates the offline state and the count/presence of unsynced changes.

---

### User Story 3 - See who is on the page (presence & cursors) (Priority: P2)

While editing, collaborators see who else is viewing or editing the page, where their cursors and selections are, and a short recent-activity trail when joining.

**Why this priority**: Presence makes multiplayer usable (avoids people typing over each other) but the page still works without it.

**Independent Test**: Open a page as three users; verify each sees the others' avatars, names and cursor positions update live, and that a late joiner sees current participants.

**Acceptance Scenarios**:

1. **Given** several workspace members are on a page, **When** one moves their cursor or selects text, **Then** the others see that person's cursor/selection with their display name and avatar within 1 second.
2. **Given** a user joins late, **When** the page loads, **Then** they see the current set of participants and a recent-activity trail covering at most the last 10 minutes.
3. **Given** a participant leaves or disconnects, **When** 30 seconds pass without activity from them, **Then** they disappear from presence for everyone.
4. **Given** the page is published and viewed by external guests through the public portal, **When** presence is shown, **Then** guests do not receive any workspace member's identity details (name, avatar, email, cursor or section), and members see guests only as an anonymous viewer count.
5. **Given** any participant, **When** presence is broadcast, **Then** email addresses are never included in presence information sent to other participants.

---

### User Story 4 - Restore a previous version (Priority: P2)

After a bad edit, an editor opens the page's version history, previews yesterday's version, and restores it. Everyone connected sees the restored content; the bad state is itself kept in history so the restore can be undone.

**Why this priority**: Version history is a safety net that makes multi-writer and offline merging acceptable to compliance-sensitive customers.

**Independent Test**: Make edits over time, open version history, preview an older version, restore it, and verify all connected clients show the restored content and that a new history entry records the restore.

**Acceptance Scenarios**:

1. **Given** a page has been edited over time, **When** a user with read access opens version history, **Then** they see a list of versions with timestamp and contributors, and can preview any version read-only.
2. **Given** a user with edit access selects a version, **When** they confirm restore, **Then** the page content becomes that version's content for all connected participants within 2 seconds, and a new history entry records who restored which version and when.
3. **Given** a user with view-only access, **When** they attempt to restore, **Then** the action is unavailable and any direct attempt is refused.
4. **Given** others are typing during a restore, **When** the restore is applied, **Then** all participants converge to the same content and edits made after the restore was applied are kept.
5. **Given** a restore was made by mistake, **When** an editor restores the version captured immediately before it, **Then** the prior content is recovered.

---

### User Story 5 - Live embeds of other pages and work items (Priority: P3)

A page embeds a "live block" referencing another page (e.g. the Architecture page) or a work item. When the source changes, the embed shows the updated content. Readers only ever see embedded content they are themselves allowed to see.

**Why this priority**: High value for heavy-embed customers, but it depends on Stories 1 and 4 and introduces the most cross-entity access risk.

**Independent Test**: Embed page B inside page A, edit page B, and verify page A shows B's new content; then view page A as a user without access to page B and verify the embed shows a "restricted" placeholder instead of B's content.

**Acceptance Scenarios**:

1. **Given** page A embeds page B, **When** B is edited, **Then** users viewing A who can access B see the updated embed within 5 seconds.
2. **Given** page A embeds page B (or a work item), **When** a user who can read A but cannot read B views, joins, or exports A, **Then** the embed shows a "restricted content" placeholder and none of B's content, title, or metadata is revealed.
3. **Given** embeds are nested (A embeds B, B embeds C), **When** A is viewed, **Then** nested embeds are resolved up to a depth of 3; deeper embeds display as links only.
4. **Given** embeds form a cycle (A embeds B, B embeds A), **When** either page is viewed or exported, **Then** the cycle is detected, the repeated embed is shown as a link, and the page loads normally.
5. **Given** an embedded entity is deleted, archived, or moved out of the workspace, **When** the containing page is viewed, **Then** the embed shows an "unavailable" placeholder.
6. **Given** an editor inserts an embed, **When** choosing the target, **Then** they can only pick entities in the same workspace that they themselves can read.

---

### User Story 6 - Export a page to PDF, optionally with a custom template (Priority: P3)

A user exports a page to PDF with formatting, diagrams, embedded images, and embeds intact. Enterprise workspaces can apply a custom layout template (letterhead, cover page, header/footer, section styling) with simple computed fields such as page title, date, and author.

**Why this priority**: Required by compliance and professional-services partners, but independent of live editing and can ship later.

**Independent Test**: Export a page containing headings, lists, tables, images, and an embed to PDF and compare it against the on-screen rendering; repeat with a workspace template applied.

**Acceptance Scenarios**:

1. **Given** a user with read access to a page, **When** they export it to PDF, **Then** they receive a PDF matching the on-screen content (text, formatting, tables, images, diagrams) within 30 seconds for a typical page.
2. **Given** a page contains embeds, **When** it is exported, **Then** embeds are rendered according to the exporting user's own access (restricted embeds become placeholders), exactly as in Story 5.
3. **Given** a page references images, **When** it is exported, **Then** only images from the workspace's own file storage or administrator-approved external hosts are included; any other image (including any address on a private/internal network) is replaced by a placeholder and the export still completes.
4. **Given** a workspace admin uploads an export template, **When** it is saved, **Then** it is validated and rejected with a clear message if it uses anything other than the supported layout elements and the allow-listed computed fields (page title, export date, author, workspace name, page owner).
5. **Given** an export with a template is requested, **When** rendering exceeds the time or size limits, **Then** the export fails gracefully with a clear error and no other users' exports are affected.
6. **Given** a published page in the public portal, **When** a guest uses "download this page", **Then** the PDF contains only the published content and embeds that are themselves published; nothing else is revealed.

---

### User Story 7 - Mobile catch-up over intermittent connectivity (Priority: P3)

A mobile client on a poor connection catches up on a page's changes since it last synced, without holding a live connection open.

**Why this priority**: Serves constrained mobile clients; last in the rollout and not required for web users.

**Independent Test**: Note a page's version on a mobile client, make edits on the web, then request "changes since my version" from the mobile client and verify it reaches the same content as the web.

**Acceptance Scenarios**:

1. **Given** an authenticated user with read access and a last-known version of a page, **When** they request changes since that version, **Then** they receive exactly the changes after that version (paginated if large) and the new current version.
2. **Given** a user without read access to the page (or unauthenticated), **When** they request changes, **Then** the request is refused and reveals nothing about whether the page exists.
3. **Given** the requested version is too old to be served incrementally (history compacted), **When** the client requests changes, **Then** it is told to perform a full reload of the page's current content.
4. **Given** a version value that is invalid, belongs to a different page, or is in the future, **When** requested, **Then** the request is rejected with a clear error.

---

### Edge Cases

- **Permission changes mid-session**: edit access revoked, user deactivated, removed from project/workspace, page archived/locked, or page moved to a project the user can't access while they are connected → further edits refused within 30 seconds; connection downgraded or closed.
- **Session expiry / logout elsewhere** while a long-lived connection is open → connection is closed within 30 seconds and must re-authenticate.
- **Malformed, oversized, or flood-rate edit messages** → rejected without affecting the document or other participants; offending connection is throttled or closed.
- **Viewer client forging edits** → refused server-side regardless of what the client claims.
- **Offline client claims edits were authored by someone else** → edits are always attributed to the authenticated user who submits them.
- **Very large offline queue** (e.g. thousands of edits) → merged in bounded batches; progress shown; partial failure doesn't lose unsynced edits.
- **Page deleted while a user is offline** → queued edits are not applied; user is informed and content kept locally for export.
- **Concurrent restore by two editors** → both applied in order; final state is consistent for all; both recorded in history.
- **Embed target in another workspace** → never resolved; shown as unavailable.
- **Embed fan-out** (a page with hundreds of embeds) → at most 50 embeds are resolved per page view/export; the rest render as links.
- **Image URLs that redirect** to a disallowed or internal address → treated as disallowed.
- **Server node restart / document evicted from memory** → no acknowledged edit is lost; next access restores the latest state.
- **Feature flag off** → pages behave exactly as today; no co-edit, presence, offline queue, embeds, or export templates exposed.

## Requirements *(mandatory)*

### Functional Requirements

**Live multi-writer editing**

- **FR-001**: System MUST let multiple users with edit access edit the same page simultaneously, with all participants converging to identical content.
- **FR-002**: System MUST deliver each accepted edit to all other connected participants of the page, including across multiple server nodes.
- **FR-003**: System MUST verify the user's identity and their access level (edit or view) to the specific page before a live connection is established; connections without valid access MUST be refused.
- **FR-004**: System MUST enforce the user's access level on every incoming edit; edits from connections without edit access MUST be refused and never applied or relayed.
- **FR-005**: System MAY retain a verified access decision for a connection to keep edit latency low, but MUST re-validate it at least every 60 seconds and MUST react to access-changing events (permission change, removal from project/workspace, user deactivation, session revocation/logout, page deletion/archival/lock) by downgrading or closing affected connections within 30 seconds.
- **FR-006**: System MUST validate incoming edit messages for structure and size, apply per-connection rate limits, and reject or disconnect offenders without corrupting the shared document.
- **FR-007**: System MUST reconnect clients automatically after transient disconnects, re-running full access verification on every reconnect.

**Offline editing & resync**

- **FR-008**: Clients MUST let users with edit access continue editing a page they have open while offline, storing unsynced edits locally on the device and clearly indicating offline/unsynced status.
- **FR-009**: On reconnect, System MUST evaluate queued offline edits against the user's access **at the time of resync**, not the time of authoring; if the user no longer has edit access (or the page no longer exists), the edits MUST NOT be applied, and the user MUST be informed while the edits stay available locally for copy/export.
- **FR-010**: System MUST attribute all resynced edits to the authenticated user submitting them; any authorship claimed by the client MUST be ignored.
- **FR-011**: System MUST auto-merge queued offline edits up to 30 days old; older edits MUST NOT be auto-merged and MUST instead be preserved as a separate draft copy linked to the original page for manual merge.
- **FR-012**: Resync MUST be safe to retry: replaying the same queued edits more than once MUST NOT duplicate content.
- **FR-013**: Locally stored offline content MUST be cleared from the device when the user logs out, and MUST be scoped to the user account that created it.

**Presence / awareness**

- **FR-014**: System MUST show each participant the other participants on a page with display name, avatar, cursor position, selection, and current section.
- **FR-015**: Presence information MUST NOT include email addresses or any personal data beyond display name and avatar.
- **FR-016**: Presence information about workspace members MUST be shared only with participants who are authenticated members with access to the page; public-portal guests MUST NOT receive member identities, and members see guests only as an anonymous viewer count.
- **FR-017**: Presence data sent by a client MUST be limited to the user's own cursor/selection/section; identity fields MUST be set by the system from the authenticated user, not by the client.
- **FR-018**: Late joiners MUST receive the current participant set and a recent-activity trail limited to the last 10 minutes; the trail MUST be kept only in memory and not persisted.
- **FR-019**: Participants who disconnect or are inactive for 30 seconds MUST be removed from presence.

**Version history & restore**

- **FR-020**: System MUST automatically capture versions of each page at most every 10 minutes while it is being edited, and when editing goes idle (2 minutes without edits).
- **FR-021**: Users with read access MUST be able to list and preview versions (timestamp, contributors) read-only; users without read access MUST NOT be able to access any version.
- **FR-022**: Users with edit access MUST be able to restore a version; restore MUST apply to all connected participants and MUST be refused for users without edit access at the time of the restore.
- **FR-023**: Restores MUST be non-destructive: the pre-restore state MUST be captured as a version before the restore is applied, and each restore MUST be recorded with actor, source version and time.
- **FR-024**: Versions MUST store embed references only, never the resolved content of embedded entities.
- **FR-025**: Version retention MUST follow the page's lifecycle: versions are deleted when the page is permanently deleted. Default retention: all versions for the last 30 days, then one version per day for up to 1 year.

**Live embeds**

- **FR-026**: Editors MUST be able to insert embed blocks referencing a page or a work item in the same workspace that they can read.
- **FR-027**: Whenever embedded content is resolved (live view, late join, export, portal download), System MUST check the **requesting user's** read access to each embedded entity individually; inaccessible embeds MUST render as a "restricted content" placeholder revealing no title, content, or metadata.
- **FR-028**: Embeds MUST update to reflect the source's current content within 5 seconds for viewers who can access the source.
- **FR-029**: Nested embeds MUST be resolved to a maximum depth of 3 and at most 50 embeds per page render; cycles MUST be detected; anything beyond limits or in a cycle renders as a link.
- **FR-030**: Embeds referencing deleted, archived, or cross-workspace entities MUST render as "unavailable" and MUST never be resolved across workspaces.

**Export**

- **FR-031**: Users with read access MUST be able to export a page to PDF preserving text formatting, headings, lists, tables, code blocks, diagrams, images, and embeds (per FR-027).
- **FR-032**: Export MUST include images only from the workspace's own file storage or from external hosts on an administrator-maintained allow-list; addresses on private, loopback, link-local or internal networks (including via redirects) MUST never be fetched; images over 20 MB or slower than 10 seconds MUST be replaced by a placeholder.
- **FR-033**: Workspace admins MUST be able to upload, preview, update and delete export templates (header/footer, cover page, section styling); other roles may only select an existing template at export time.
- **FR-034**: Export templates MUST be declarative: only supported layout elements and allow-listed computed fields (page title, export date, author, workspace name, page owner) are permitted; templates MUST NOT be able to execute code, access data beyond the allow-listed fields, or fetch external resources other than images subject to FR-032. Invalid templates MUST be rejected at upload.
- **FR-035**: Each export MUST be bounded (maximum 120 seconds and 100 MB output); exports exceeding limits MUST fail with a clear message without affecting other users. Per-user export rate limits MUST apply (default 10 exports per minute).
- **FR-036**: Public-portal "download this page" MUST include only published content, and embeds only if the embedded entity is itself published to the same portal.

**Mobile catch-up**

- **FR-037**: Authenticated users with read access MUST be able to request a page's changes since a given version and receive those changes plus the current version, paginated for large results.
- **FR-038**: Catch-up requests MUST verify authentication and page read access on every request; unauthorized requests MUST be refused without revealing whether the page exists.
- **FR-039**: Versions MUST be scoped per page; invalid, foreign, or future versions MUST be rejected; versions too old for incremental catch-up MUST return a "full reload required" response.

**Persistence, rollout, audit**

- **FR-040**: Acknowledged edits MUST be durable: no acknowledged edit may be lost on server restart, node failure, or document eviction from memory.
- **FR-041**: Concurrent version captures for the same page across server nodes MUST NOT produce conflicting or duplicate versions.
- **FR-042**: All capabilities MUST be gated behind a feature flag; when off, page behavior MUST be unchanged from today. The flag MUST support enabling the phases (multi-writer → presence → offline → embeds → versions → export → mobile catch-up) independently.
- **FR-043**: System MUST record audit events for restores, exports (who, which page, which template), template changes, and refused edits/connections due to access.
- **FR-044**: All new user-facing text MUST be available in all supported languages.

### Key Entities

- **Page (live document)**: The shared, authoritative content of a page being co-edited; belongs to a project and workspace; access determined by the workspace's page access model.
- **Edit (change)**: A unit of change submitted by an authenticated user; attributed to that user; has a per-page sequential version.
- **Connection / Session**: A user's live link to a page; carries the verified user identity and current access level (edit/view), periodically re-validated.
- **Offline queue**: Device-local list of unsynced edits for a page, scoped to one user account; has an age used for the 30-day auto-merge rule.
- **Presence state**: Ephemeral per-participant cursor, selection, section, display name and avatar; recent-activity trail kept in memory for 10 minutes.
- **Version**: A captured state of a page with timestamp, contributors, and type (automatic, pre-restore, restore); holds embed references, not resolved embedded content.
- **Restore event**: Record of a restore — actor, source version, time.
- **Embed reference**: A block within a page pointing to another page or work item in the same workspace; resolved per viewer.
- **Export template**: Workspace-owned declarative layout (header/footer, cover page, styling, allow-listed fields), managed by workspace admins.
- **Export job**: A request to produce a PDF of a page — requester, page, template, status, limits.
- **Allowed image host list**: Administrator-maintained list of external hosts from which export may fetch images.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In concurrent editing sessions, edits appear for other participants within 1 second at the 95th percentile, and per-keystroke responsiveness is indistinguishable from single-user editing.
- **SC-002**: Fewer than 0.1% of multi-writer sessions result in a user-reported lost or clobbered edit.
- **SC-003**: More than 99.5% of offline resyncs complete successfully without user intervention (excluding those intentionally blocked by access loss or the 30-day rule).
- **SC-004**: 100% of edits attempted after access revocation are refused once the 30-second revocation window has elapsed (verified by automated tests).
- **SC-005**: 0 instances in security testing of a user seeing embedded content, version content, presence identity or catch-up data for an entity they cannot read.
- **SC-006**: 0 instances in security testing of export fetching images from disallowed or internal network addresses, or of export templates executing anything beyond the allow-listed fields.
- **SC-007**: Exported PDFs match on-screen rendering for 95% of pages in a reference corpus (headings, lists, tables, images, diagrams, embeds), and typical pages export in under 30 seconds.
- **SC-008**: An editor can find and restore a previous version in under 1 minute, and restored content reaches all connected participants within 2 seconds.
- **SC-009**: Connection authorization at join adds no user-perceptible delay (page becomes editable within 2 seconds of opening on a normal connection).
- **SC-010**: Design partners (offline, multiplayer, export, mobile segments) confirm their primary use case works end-to-end during the Cloud beta.

## Assumptions

Decisions made without stakeholder input (no one was available for clarification). Several intentionally tighten the PRD where its literal wording would create access-control or privacy gaps.

- **Access caching (PRD §6.2)**: The PRD caches the access decision for the socket's lifetime (hours). Decision: caching is kept for latency, but with periodic re-validation (≤60 s) and event-driven revocation (≤30 s), and write access is enforced on every message. Rationale: hours-long stale write access after revocation is unacceptable for compliance customers.
- **Offline resync trust (PRD §6.3)**: The PRD accepts offline edits regardless of age and trusts client-attributed authorship. Decision: access is checked at resync time; authorship comes only from the authenticated session; auto-merge window is 30 days (answers open question "max offline-op age"), older edits become a draft copy for manual merge — no work is lost.
- **Embed authorization (PRD §6.4)**: The PRD authorizes only the containing page. Decision: every embedded entity is authorized against the requesting user at resolution time; stored versions keep references only. Embed limits: depth 3, 50 embeds per render, cycle detection, same-workspace only (answers open question "embed depth limit").
- **Presence privacy (PRD §6.5)**: The PRD broadcasts email and identity to all participants including portal guests. Decision: no email in presence; guests receive no member identities; identity fields set by the server; awareness history kept 10 minutes, in memory only (answers open question "awareness history retention").
- **Export templates (PRD §9)**: Decision: templates are declarative with an allow-list of computed fields, managed by workspace admins only, with time/size/rate limits (answers open question "sandboxing and compute").
- **Server-side image fetching (PRD §6.7)**: Decision: restricted to workspace storage plus an admin allow-list; internal network addresses blocked, including after redirects.
- **Mobile catch-up (PRD §6.8)**: Read-only catch-up; each request authenticated and authorized. Offline writes from mobile go through the normal reconnect/resync flow (FR-009–FR-012).
- **Snapshot cadence**: "Every N minutes" is set to 10 minutes plus on 2-minute idle; version retention defaults to all versions for 30 days then daily for 1 year.
- **Access model**: The "Grants" access model (sibling PRD) is not yet present in this repository. Until it ships, "edit access" and "read access" map to Plane's existing page/project permissions (owner, project role, page access level, page lock/archive state); the feature must switch to Grants without changing user-visible behavior.
- **Scope**: Pages only (no real-time editing of work item fields); the public portal remains read-only; no end-to-end encryption.
- **Existing foundations**: The existing live collaboration service, page storage, and existing PDF export capability are extended rather than replaced. Mobile offline client work is assumed to be delivered by the Mobile pod against the same requirements.
- **Rollout**: Phased behind the `FEATURE_COEDIT` flag in the order of PRD Appendix C; targets `preview` behind flag, Cloud beta 2026-07-14 (already past as of this spec's date — schedule to be re-confirmed by the PM), self-managed 1.11.
- **Performance targets**: "Live authorize p99 < 10 ms" from the PRD is treated as an internal engineering target; the user-facing outcome is captured in SC-001 and SC-009.
