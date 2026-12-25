# Feature Specification: Live Co-edit and Offline Sync

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Live Co-edit PRD, EDIT-1890, revision 8 (2026-03-05)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

Two PMs revise the same proposal while a reviewer follows along.

**Why this priority**: Concurrent writing removes the single-writer bottleneck.

**Independent Test**: Open one page as two editors and one viewer, then reopen after idle.

**Acceptance Scenarios**:

1. **Given** two editors working in the same paragraph, **When** both insert text, **Then** all three participants see both additions once and reopening preserves them.
2. **Given** a viewer or an editor downgraded to viewer, **When** they submit an edit, **Then** the shared page stays unchanged and they can still follow updates.

---

### User Story 2 - See who is present (Priority: P2)

A reviewer follows a colleague's selection and sees who recently left.

**Why this priority**: Presence helps people coordinate overlapping edits.

**Independent Test**: Join a published page as a member and a guest and compare the participant lists.

**Acceptance Scenarios**:

1. **Given** an active selection and a recent departure, **When** a guest joins, **Then** the selection appears live and the departure appears only in recent activity with guest-safe names.
2. **Given** a participant leaves, **When** five minutes pass, **Then** their activity disappears from both lists.

---

### User Story 3 - Work offline (Priority: P1)

A field engineer updates a cached runbook during a week away.

**Why this priority**: Field work must survive interruptions and competing changes.

**Independent Test**: Disconnect web and mobile devices, edit, restart and reconnect twice.

**Acceptance Scenarios**:

1. **Given** pending changes and a colleague's online additions, **When** connectivity returns, **Then** all additions appear once and pending status clears after confirmation.
2. **Given** write access removed during travel, **When** the engineer reconnects, **Then** the queue remains blocked and the shared document is unchanged.

---

### User Story 4 - Follow live references (Priority: P2)

An author includes an architecture section and an issue in a project brief.

**Why this priority**: Readers need current source material without manual copying.

**Independent Test**: Change a nested source and compare authorized and restricted views.

**Acceptance Scenarios**:

1. **Given** an open brief, **When** the source changes, **Then** eligible readers see the update without refreshing and late arrivals see the same content.
2. **Given** a restricted nested source, **When** a guest opens or downloads the brief, **Then** only a neutral placeholder appears for that source.

---

### User Story 5 - Recover a version (Priority: P2)

An admin with editing rights recovers yesterday's runbook.

**Why this priority**: Recovery limits the impact of accidental replacements.

**Independent Test**: Select a dated version while a second editor adds a paragraph.

**Acceptance Scenarios**:

1. **Given** a prior version, **When** the editor restores it, **Then** all participants see restored content plus the concurrent addition and can find the pre-restore version.
2. **Given** a read-only reviewer, **When** they attempt a restore, **Then** no revision is created.

---

### User Story 6 - Export a finished page (Priority: P2)

A PM produces a branded PDF for distribution.

**Why this priority**: Enterprise teams need faithful copies for clients and archives.

**Independent Test**: Compare a sample with diagrams, images and references across workspace, Portal and Vault outputs.

**Acceptance Scenarios**:

1. **Given** an approved layout, **When** the PM exports, **Then** the PDF includes the cover and correct title, date, author, section styling, headers and footers.
2. **Given** an unavailable image, **When** a guest downloads a published page, **Then** a placeholder marks the missing image and other content remains readable.

---

### User Story 7 - Catch up on mobile (Priority: P3)

A mobile reader retrieves missed changes over brief connections.

**Why this priority**: Intermittent networks may prevent a continuous session.

**Independent Test**: Interrupt catch-up midway and resume from the last saved position.

**Acceptance Scenarios**:

1. **Given** a saved page version, **When** a reader reconnects briefly, **Then** only later changes arrive and repeated catch-up leaves the same final page.
2. **Given** an expired position, **When** the reader requests changes, **Then** they receive a clear refresh instruction and retain pending edits.

---

### Edge Cases

- A lost confirmation can trigger replay after a restore. Previously accepted changes must stay accounted for without undoing the restore.
- If local storage fills, warn immediately and identify edits that cannot survive closing the page.
- If two pages reference each other, stop at the repeated page and continue rendering unrelated blocks.
- If access expires during export, recheck before delivery and withhold any output that exceeds current access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gate Live Co-edit behind FEATURE_COEDIT. With it disabled, retain existing page behavior and preserve pending work. Enable stages in order from shared editing through presence, offline merge, references, history, export and mobile catch-up.
- **FR-002**: Apply Grants to the signed-in person and specific page at every join and reconnect. Allow page.read to follow changes and require page.write to change content or restore. Deny unknown access. Limit Portal guests to published views, permitted presence and downloads.
- **FR-003**: Reuse the session decision while valid without a fresh access request per keystroke. Invalidate it on permission changes, sign-out, expiry or unpublishing before further affected reads or writes. Never carry authority across pages.
- **FR-004**: Merge concurrent rich text and formatting edits into one consistent page for all participants across service instances. Preserve independent changes, resolve competing edits consistently and apply repeats once. Reject malformed or misdirected changes without disrupting other participants.
- **FR-005**: On reopening after inactivity or service restart, recover the latest saved version plus every subsequently confirmed change. Concurrent saves must never move the page backwards or duplicate a version.
- **FR-006**: Share current cursors, selections, section, display name and avatar with all participants, including viewers and published guests, subject to profile visibility. Show email only to people entitled to see it. Distinguish guests with anonymous labels. Supply current participants and recent activity on joining, remove disconnected participants from active presence and expire history after five minutes. Exclude presence from versions and exports.
- **FR-007**: On web and mobile, retain offline edits to previously opened editable pages across restarts, separated by account, workspace and page. Show offline, pending, synchronized and blocked states. Prevent another account from reading or submitting pending work.
- **FR-008**: Automatically retry pending changes on reconnect under the original account's current write grant. Attribute accepted changes to that account, tolerate reordering and retries, and clear only confirmed items. Never reject solely for age. Preserve blocked work separately if access is lost or the page is deleted and explain the failure.
- **FR-009**: Let editors insert read-only references to pages and issues. Refresh open views on source changes and resolve current content recursively for new arrivals, version views, saves and exports. Preserve references through restore. Check each source against its audience at every level and keep restricted content out of shared copies.
- **FR-010**: Show the same neutral placeholder for inaccessible, missing, cyclic or over-limit references without exposing source metadata. Limit expansion to five reference levels and 100 occurrences per document in reading order.
- **FR-011**: Save a full dated version of changed pages every five minutes and after one minute of inactivity. Let authorized workspace readers browse and preview versions by time. Preserve the state immediately before restore and record the restoring editor and time in a new version.
- **FR-012**: Replace the page with the selected version as a shared change. Deliver it to active participants, merge concurrent and later offline changes under the same rules as live edits and retain earlier history.
- **FR-013**: Produce PDFs centrally for eligible workspace readers, Portal downloads and Vault archives using the requesting audience's permissions. Match the visible page at export time including diagrams, formatted text, resolved references and proportionally sized images. Include only permitted media from approved public locations or authorized Plane attachments. Mark unavailable or unsupported media in place.
- **FR-014**: Support enterprise layouts with covers, headers, footers, section styles and computed title, date and author. Isolate layouts from other data and external resources. Permit only those fields and layout controls. Stop layout evaluation after two seconds or 64 MiB of working memory and report invalid or excessive layouts without issuing a partial PDF.
- **FR-015**: Allow mobile readers to catch up without a continuous connection. Verify current page access for each request. Return every change strictly after the supplied page version in ascending order with a resumable position, or no changes when current. Reject invalid, future or foreign positions and require a fresh page copy for unavailable history. Preserve unsent work during refresh.

### Key Entities

- **Page** — Workspace document with rich content, publication status, current version and access grants.
- **Participant** — Person or guest with page-specific rights and transient presence.
- **Change** — An attributed edit or restore with a unique identity and a page position once accepted. Pending changes belong to the originating account.
- **Version** — Dated full page state with references and a position from which later changes can be recovered.
- **Live reference** — A block pointing to a source page or issue whose visibility depends on the reader.
- **Export** — A point-in-time PDF for a defined audience with an optional enterprise layout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer sessions end with divergent page copies or require manual conflict resolution after synchronization.
- **SC-002**: More than 99.5% of offline queues with retained write access synchronize automatically after stable connectivity returns, including week-long disconnections. No confirmed edit is duplicated on retry.
- **SC-003**: The 99th percentile of page access decision time at join and reconnect is below 10 milliseconds, excluding participant network travel time.
- **SC-004**: In a review of 20 representative documents, every PDF matches the permitted on-screen content, order, formatting and media proportions without clipping or omission. Reviewers allow pagination and selected branding differences.
- **SC-005**: In a ten-person session on a stable connection, 95% of edits and selection changes appear to other participants within one second.
- **SC-006**: At least nine of ten pilot editors independently recover a prior version and correctly identify whether offline work has synchronized.
- **SC-007**: Across all acceptance tests, zero unauthorized changes or disclosures occur, including after access changes and through nested references, presence, history, catch-up and downloads.

## Assumptions

- Scope covers page bodies. Structured issue editing, public co-editing and end-to-end encryption are excluded. Grants supplies current permissions, Plane supplies identity and page metadata, and Portal and Vault supply publication and archive audience rules.
- The PRD's rollout targets are preview in Q2 2026, Cloud beta on July 14, 2026 and self-managed 1.11. These are targets only.
- Current permissions take precedence over session reuse and containing-page access. Publishing a page does not publish its sources or private profile fields. Recent activity retains only the last five minutes to support late arrivals while limiting exposure.
- Offline work has no age cutoff. Local retention assumes available device storage and intact application data. Mobile catch-up retrieves changes only. Pending writes resume through normal synchronization.
- Five-minute saves and one-minute idle saves balance recovery and history volume. Historical references remain live so restoring a page cannot revive withdrawn material.
- Five levels and 100 references bound nested documents. Isolated layout evaluation has a two-second and 64 MiB allowance per export, excluding media processing and PDF production.
- The pilot sizes, one-second visibility target and review sample are proposed acceptance baselines. Evaluate session and queue rates over each rolling 30-day beta window.
