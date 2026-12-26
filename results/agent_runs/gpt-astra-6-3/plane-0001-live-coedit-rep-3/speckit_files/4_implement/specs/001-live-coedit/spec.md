# Feature Specification: Live Co-edit

**Feature Branch**: Unassigned (detached checkout)
**Created**: 2026-12-25
**Status**: Draft
**Input**: EDIT-1890, approved Live Co-edit PRD, revision 8, 2026-03-05

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

Two PMs revise a specification while a reviewer follows along.

**Why this priority**: Shared editing removes the single-writer bottleneck.

**Independent Test**: Open an existing page as two writers and one reader, edit simultaneously, then reopen after everyone leaves.

**Acceptance Scenarios**:

1. **Given** two writers working in the same paragraph, **When** both insert text concurrently, **Then** all three participants see both insertions in the same order without refreshing and reopening shows the same result.
2. **Given** a reader, **When** they attempt a change, **Then** the shared page stays unchanged and live reading continues.
3. **Given** a writer whose access changes, **When** they reconnect, **Then** their new permissions determine whether they can join and edit.

### User Story 2 - See who is present (Priority: P2)

A reviewer follows a colleague’s selection during a discussion.

**Why this priority**: Visible activity helps collaborators avoid overlapping work.

**Independent Test**: Join a published page as a member and a guest during and after another member’s visit.

**Acceptance Scenarios**:

1. **Given** a participant selecting text, **When** a viewer joins, **Then** they see the current selection, cursor, participant details and recent activity.
2. **Given** a published page, **When** a guest joins, **Then** they see permitted presence details, can appear as a guest and cannot edit.

### User Story 3 - Finish work offline (Priority: P1)

A field engineer revises a runbook during a week without connectivity.

**Why this priority**: Losing field notes would make the page unreliable for disconnected teams.

**Independent Test**: Take a saved page offline, edit it, restart the device and reconnect twice after a colleague edits online.

**Acceptance Scenarios**:

1. **Given** pending edits on web or mobile, **When** the app restarts offline, **Then** the edits remain visible and marked pending.
2. **Given** concurrent online edits, **When** the engineer reconnects and retries an interrupted upload, **Then** both sets of independent changes appear exactly once on all devices.
3. **Given** lost write access, **When** upload resumes, **Then** the page stays unchanged and the engineer sees that work remains unsynced.

### User Story 4 - Follow a live reference (Priority: P2)

An author includes architecture guidance and issue context without maintaining copies.

**Why this priority**: Readers need current guidance wherever it appears.

**Independent Test**: Embed an issue in a page referenced by a second page, then change the issue and compare two readers’ views.

**Acceptance Scenarios**:

1. **Given** a permitted nested reference, **When** its source changes, **Then** open pages and late arrivals show the updated content without author intervention.
2. **Given** an inaccessible source, **When** a reader opens or downloads the containing page, **Then** a neutral placeholder replaces the source without revealing its title or content.

### User Story 5 - Recover an earlier version (Priority: P2)

A runbook owner reverses an accidental rewrite while teammates continue editing.

**Why this priority**: Recovery reduces the cost of mistakes in shared documents.

**Independent Test**: Compare two saved versions and restore the earlier one while another writer adds a note.

**Acceptance Scenarios**:

1. **Given** a writer viewing history, **When** they restore yesterday’s version, **Then** everyone sees the restored content merged with concurrent work and the pre-restore version remains available.
2. **Given** a reader, **When** they attempt a restore, **Then** the current version remains unchanged.

### User Story 6 - Share a faithful PDF (Priority: P2)

A PM distributes a branded specification with diagrams and live references.

**Why this priority**: Customers and archive users need a portable record.

**Independent Test**: Compare a multi-page export with the same page viewed by the requester, with and without enterprise branding.

**Acceptance Scenarios**:

1. **Given** an enterprise layout, **When** a PM exports, **Then** the cover, headings, footer, computed fields, images and permitted references appear in reading order.
2. **Given** a published download or Vault archive, **When** a source image is unavailable, **Then** the PDF marks its location and preserves the remaining content within the recipient’s access.

### User Story 7 - Catch up over intermittent connections (Priority: P3)

A mobile reader refreshes a saved page without maintaining a live connection.

**Why this priority**: This extends access to networks where continuous sessions fail.

**Independent Test**: Disconnect at a known version, make three changes elsewhere and refresh twice.

**Acceptance Scenarios**:

1. **Given** a valid saved version, **When** the reader refreshes, **Then** they receive all subsequent changes and a second unchanged refresh returns none.
2. **Given** an unusable version, **When** the reader refreshes, **Then** they are directed to reload the current page without losing pending local work.

### Edge Cases

- Simultaneous deletion and editing of the same block must yield one consistent result. Earlier saved versions remain available for review.
- A malformed or oversized change must leave the last accepted page intact and other participants connected.
- A reference loop, deleted source or excessive nesting must terminate at the affected block while sibling blocks remain readable.
- If a page disappears during offline work, stop retries, explain the failure and retain pending edits for the original account.
- If a restore occurs during disconnection, merge pending changes against the restored state on return.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gate delivery behind `FEATURE_COEDIT`. Preserve existing page behavior when disabled. Release in order of shared editing, presence, offline work, embeds, history, export and mobile catch-up.
- **FR-002**: On every join and reconnect, establish identity and page-specific rights through Grants. Allow page.write to edit, page.read to follow. Deny private page data to anyone with neither permission. Bind rights to that page and connection for its lifetime. Deny entry if rights cannot be established.
- **FR-003**: Merge concurrent rich-text changes across participants regardless of which service instance they reach. Preserve independent edits, ignore duplicate deliveries and converge even if delivery order differs. Reject invalid changes without partial application.
- **FR-004**: Recover every acknowledged change after idle eviction or restart, including changes since the last saved version. Simultaneous saves of the same revision must produce one history entry.
- **FR-005**: Show current participants, cursor, selection, display name, avatar, email and viewed section to participants including viewers and published guests, subject to profile visibility. Distinguish recent activity from active participants and remove departed users from the active list.
- **FR-006**: On web and mobile, retain pending work across restarts by account and page. Show offline, syncing, synced and failed states. Clear pending changes only after confirmation. Never upload another account’s work.
- **FR-007**: Reconnect under the authenticated author’s current rights and automatically merge queued changes of any age. Retry interruptions without duplication. Explain denied uploads and retain unsent work.
- **FR-008**: Writers can insert read-only page and issue references. Refresh nested content on source changes and resolve current sources for late arrivals, saved-version rendering and PDF creation. Preserve references through restore.
- **FR-009**: Apply source visibility at every nesting level for the viewing or receiving audience, including published views, history and archives. Replace unavailable, restricted, circular and over-limit references with placeholders. Never reuse another audience’s expanded content.
- **FR-010**: Save full changed pages every five minutes and on idle. Let writers browse dated versions, preview content and restore any retained version. Save outstanding changes before restore and record the restoration as a new version with actor and time.
- **FR-011**: Broadcast a restore to all connected participants. In the absence of concurrent edits reproduce the selected page exactly apart from refreshed references. Merge concurrent edits under FR-003.
- **FR-012**: Produce PDFs independently of the requester’s device for authorized page users, enabled Portal downloads and Vault archives. Capture a consistent page revision, preserve rich formatting, diagrams, image proportions and readable pagination, and identify omitted media. Only retrieve permitted media from accessible public or authorized Plane sources.
- **FR-013**: Enterprise customers can supply covers, headers, footers, section styles and computed title, date and author fields. Isolate template evaluation, allow only supported layout operations and fields, and deny access to unrelated data, files and network resources. Reject invalid or over-budget templates with an explanation and offer the default layout.
- **FR-014**: On each mobile refresh verify page read access and return all changes strictly after the supplied page version through a stated latest version. Return no changes when current. Reject unknown, future or mismatched versions with reload guidance. Advance the saved position only after successful application.

### Key Entities

- **Collaborative page** — one rich document with a stable identity, current revision and ordered record of accepted changes.
- **Participant** — an identity with page-specific access, current activity and short-lived presence history.
- **Pending change** — an account’s local edit tied to one page until acknowledged.
- **Embed** — a reference to a page or issue whose displayed content depends on audience and time.
- **Saved version** — a dated page state with references and restoration history.
- **Export** — a PDF for a particular revision and audience, using a default or enterprise layout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer sessions end with divergent copies, lost independent edits or conflicts requiring manual repair.
- **SC-002**: More than 99.5% of offline sessions returning with write access and stable connectivity synchronize automatically without missing or duplicated changes, including week-long absences.
- **SC-003**: The 99th percentile of page access decision time is below 10 milliseconds across joins and reconnects.
- **SC-004**: In connected trials, 95% of edits and cursor movements appear to other participants within one second.
- **SC-005**: Every reference PDF in the release comparison set matches the audience’s page in text, reading order, styles, diagrams, accessible images and embeds, allowing intentional branding and pagination. Reviewers find no clipped or unreadable content.
- **SC-006**: In release trials, at least nine of ten writers independently identify and restore the requested version. All connected copies agree after concurrent work settles.
- **SC-007**: Every tested guest, reader and writer receives only permitted source content across live views, history, mobile refresh and downloads.

## Assumptions

- Scope covers Plane pages. Structured issue editing, public co-editing and end-to-end encryption are excluded. Portal guests see only published content and permitted presence. Grants, publishing settings and Vault audience rules are dependencies.
- Connection rights follow the approved lifetime rule. Changes to Grants may therefore take effect only on reconnect for existing live sessions. Separate restore, refresh and export requests use current rights.
- Recent presence covers the preceding five minutes, enough to explain recent movement. Hidden profile fields stay hidden even for guests. Guests without profiles use anonymous labels.
- Offline changes never expire or require manual merge solely because of age. Offline editing requires a previously saved local page.
- Allow five reference hops from the containing page to bound expansion. Source access is checked independently because sharing a containing page does not imply permission to republish its sources.
- Five-minute saves and a final save after one minute of inactivity balance recovery precision with history volume. Existing workspace retention governs history. Writers have history access.
- Enterprise templates run in isolation with a two-second computation allowance per export, excluding media retrieval and PDF layout. This keeps layout failures separate from document availability.
- The one-second visibility and restore usability targets supplement the PRD. Comparison trials include nested content, multi-page tables, images, diagrams, restricted sources and both layout modes.
