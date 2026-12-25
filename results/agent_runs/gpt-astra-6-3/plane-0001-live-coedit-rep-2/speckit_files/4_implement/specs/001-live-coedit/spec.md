# Feature Specification: Live Co-edit

**Feature Branch**: Existing checkout, no feature branch created
**Created**: 2026-12-25
**Status**: Draft
**Input**: EDIT-1890, approved PRD revision 8, Real-time Collaborative Editing & Offline Sync

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a shared page together (Priority: P1)

Two PMs revise the same specification while a reviewer follows along.

**Why this priority**: Concurrent editing removes the single-writer bottleneck.

**Independent Test**: Open one page as two writers and a reader, edit overlapping passages and reopen after everyone leaves.

**Acceptance Scenarios**:

1. **Given** both writers are active, **when** they insert distinct text at the same position, **then** all three see both additions in the same order without refreshing and reopening preserves that result.
2. **Given** a reader or a writer downgraded to read access, **when** they attempt a change, **then** the page stays unchanged and live reading continues.

### User Story 2 - See who is present (Priority: P2)

Participants see where colleagues are working and who recently visited.

**Why this priority**: Visible selections help writers coordinate edits.

**Independent Test**: Join a published page as a member and a guest during and after a colleague's visit.

**Acceptance Scenarios**:

1. **Given** a writer selects a paragraph, **when** a viewer joins, **then** the viewer sees the writer's cursor, selection and permitted profile details.
2. **Given** a participant leaves, **when** a guest joins one minute later, **then** the participant appears only in recent activity with guest-safe details and disappears at expiry.

### User Story 3 - Keep working offline (Priority: P1)

A field engineer revises a runbook during a week offline while a colleague edits it online.

**Why this priority**: Disconnection must never silently discard field work.

**Independent Test**: Disconnect a prepared device, edit, restart it and interrupt the first reconnection.

**Acceptance Scenarios**:

1. **Given** pending changes survive restart, **when** sync retries, **then** both colleagues' independent edits appear once and the pending indicator clears after confirmation.
2. **Given** write access was lost offline, **when** the device reconnects, **then** the engineer sees a blocked status, the draft remains recoverable by its author and shared content is unchanged.

### User Story 4 - Mirror a page or issue (Priority: P2)

A PM includes an architecture page containing a linked issue in a project brief.

**Why this priority**: Mirroring prevents stale copies across documents.

**Independent Test**: Change the issue and compare the brief for readers with different source permissions.

**Acceptance Scenarios**:

1. **Given** access to all three items, **when** the issue changes, **then** the open brief and a fresh visit both show the new content.
2. **Given** the issue is private, **when** a guest reads the published brief, **then** the guest sees a neutral placeholder in its place without the private title.

### User Story 5 - Restore a previous version (Priority: P2)

An administrator with write access recovers yesterday's runbook after a bad edit.

**Why this priority**: Teams need recovery when many people can change a page.

**Independent Test**: Compare two saved versions and restore the earlier one with another writer present.

**Acceptance Scenarios**:

1. **Given** no concurrent changes, **when** the administrator restores a version, **then** everyone sees its page content and the pre-restore state remains recoverable.
2. **Given** a colleague concurrently adds an independent paragraph, **when** restoration completes, **then** all participants agree on the restored page including that paragraph.

### User Story 6 - Share a faithful PDF (Priority: P2)

A PM downloads a specification with diagrams, live references and company letterhead.

**Why this priority**: Customers need reliable deliverables for external review and archives.

**Independent Test**: Compare a branded PDF, a Portal download and a Vault rendering with their respective authorized views.

**Acceptance Scenarios**:

1. **Given** a valid enterprise layout, **when** a PM exports, **then** the cover, page furniture, styles, computed values, diagrams and permitted references match the selected layout and page.
2. **Given** an unavailable image, **when** export completes, **then** a labeled placeholder identifies the omission and other content remains legible.

### User Story 7 - Catch up over intermittent mobile connectivity (Priority: P3)

A mobile reader catches up in short connected intervals without maintaining a live connection.

**Why this priority**: This extends access to constrained networks after core sync works.

**Independent Test**: Save a page position in its change history, make three changes elsewhere and request catch-up twice.

**Acceptance Scenarios**:

1. **Given** a valid saved version, **when** catch-up succeeds, **then** the reader receives all three later changes and a new version, and repeating from that version yields no changes.
2. **Given** an unavailable starting version, **when** catch-up starts, **then** the client requests a fresh authorized copy and preserves pending edits.

### Edge Cases

- Simultaneous deletion and editing of the same text must settle to one shared result. History must allow inspection of previously saved content.
- A malformed or oversized change must be rejected with a visible error without interrupting other participants or partially changing the page.
- A cycle, missing target or excessive nesting stops only the affected reference. Repeated references on independent paths remain visible.
- If local storage fills, warn before accepting further offline edits and distinguish any unsaved text from durable pending work.
- If publication ends, guest viewing, presence and new downloads stop. Previously downloaded files cannot be recalled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gate rollout with `FEATURE_COEDIT` in order of shared editing, presence, offline merge, embeds, history, PDF export and mobile catch-up. Disabled workspaces retain existing page behavior and saved content.
- **FR-002**: Use Plane Grants and authoritative page metadata on every join and reconnect. Require page.read to view and page.write to edit or restore. Deny unauthorized access before sharing content, history or presence. Portal guests may only read published views and download permitted PDFs.
- **FR-003**: Reuse the session's page-specific decision without a fresh lookup per keystroke. Apply permission changes and session expiry to active participants before accepting further affected actions or delivering restricted data.
- **FR-004**: Merge concurrent rich-text changes across all participants regardless of connection location. Preserve independent edits, formatting and block order consistently. Validate changes against the connected identity and page, reject invalid input and apply repeated changes only once.
- **FR-005**: Recover the latest saved page and every subsequently confirmed change after inactivity or restart. Concurrent saves must never regress the current version or duplicate a history entry.
- **FR-006**: Show current participants, cursors, selections, viewing section, display name, avatar and email to the extent permitted for each recipient, including viewers and published-page guests. On joining show recent arrivals, departures and sections separately from current presence. Remove departed cursors immediately on detected disconnect.
- **FR-007**: Web and mobile writers must be able to edit previously opened pages offline. Preserve pending changes across restarts separately by account, workspace and page. Show offline, syncing, saved and blocked states and allow retry.
- **FR-008**: On reconnect verify current access, merge pending work regardless of age or delivery order and attribute it to the authenticated author. Clear pending work only after durable confirmation. Retain rejected drafts privately with a reason and recovery option.
- **FR-009**: Writers may insert read-only mirrors of pages and issues. Refresh nested content on source changes and resolve current sources for new visits, snapshot views, restores and exports. Keep references live through restoration.
- **FR-010**: Check each nested source for the intended audience on every rendering surface, including published and archived views. Never grant source access through the containing page. Replace inaccessible, missing, circular or over-depth content with a generic placeholder without exposing source metadata.
- **FR-011**: Save full page versions periodically while changed and on idle. Readers with workspace page access can list versions by time and preview them. Preserve the state immediately before restoration, record restoration as a new change, merge concurrent edits and notify connected participants without erasing history.
- **FR-012**: Generate PDFs centrally for authorized page readers, Portal downloads and Vault archives using the intended audience's permissions. Capture a consistent page revision, preserve readable text, diagrams, images, proportions and permitted embeds, and identify unavailable media without failing the entire document.
- **FR-013**: Process only permitted media from approved sources within size and time limits. Prevent media references from accessing private services or unrelated files. Apply the same restrictions after redirects.
- **FR-014**: Enterprise customers may select custom covers, headers, footers and section styles with title, export date and page author fields. Isolate layout evaluation, disallow arbitrary instructions and external access, and reject invalid or over-budget layouts with an actionable error and a standard-layout retry.
- **FR-015**: Allow authorized mobile clients to retrieve all changes strictly after a page-specific version without a persistent connection. Return the last included version or unchanged position when current. Reject invalid, future or unrelated positions with a fresh-copy instruction. Never advance past missing changes.

### Key Entities

- **Page and participant** — a workspace document and a member or guest whose rights depend on that page and publication status.
- **Change and pending draft** — an author's page edit, locally pending until confirmed with a position in that page's history.
- **Presence record** — temporary participant details, location and recent activity scoped to one page and audience.
- **Embed** — a reference from a page to a page or issue with independent visibility.
- **Snapshot** — a dated, restorable page revision including references and its change position.
- **Export and layout** — a PDF for a particular audience and revision, with optional enterprise presentation rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer sessions end with divergent copies, lost independent edits or a need for manual reconciliation.
- **SC-002**: More than 99.5% of offline sync attempts with restored connectivity and valid write access complete automatically without missing or duplicate edits, including week-long disconnections.
- **SC-003**: The 99th percentile of the live access decision time is below 10 milliseconds, measured from receipt of the access request to the decision.
- **SC-004**: In every approved comparison document, reviewers confirm all permitted text, formatting, diagrams, images and embeds match the corresponding on-screen view without clipping or unintended omissions, allowing pagination and chosen branding.
- **SC-005**: In a ten-person session on a stable connection, 95% of edits and cursor movements appear to other participants within one second.
- **SC-006**: Every permission scenario across live views, offline replay, history, mobile catch-up, Portal and Vault passes with zero unauthorized changes or disclosures.

## Assumptions

- The PRD's release targets are preview behind the flag, Cloud beta on 2026-07-14 and self-managed 1.11. These are targets, not verified release dates. Structured issue editing, public co-editing and end-to-end encryption are excluded.
- Grants, Portal publication rules and Vault audience information are external dependencies. Where the PRD assumes lasting connection rights or inherited embed visibility, current recipient permissions take precedence. Unknown rights deny access.
- Keep recent presence for five minutes only. Guests see anonymous labels and positions in published content. Only members already allowed to see contact details receive email or private profile fields. Apply the same limits to recent activity.
- Offline work has no age cutoff or age-triggered manual merge. A previously opened page must have completed an initial sync. A blocked draft exposes only the author's own pending work.
- Limit nesting to five reference hops from the containing page. Snapshots preserve references, so historical previews show currently permitted source content.
- Save changed pages every five minutes and after one minute of inactivity. Existing workspace retention rules govern saved versions.
- Allow one second of computation and 32 MiB of working memory per isolated template evaluation. Limit individual media retrievals to 10 MiB and five seconds. These are initial product limits.
- The ten-person latency target is an additional acceptance benchmark. Measure conflict and resync rates over the beta period, counting retries for one pending batch as one attempt.
