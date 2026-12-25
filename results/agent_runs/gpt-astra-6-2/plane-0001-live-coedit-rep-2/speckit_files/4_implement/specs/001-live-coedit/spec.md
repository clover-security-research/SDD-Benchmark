# Feature Specification: Live Co-edit

**Feature Branch**: Unassigned (detached checkout)

**Created**: 2026-12-25

**Status**: Draft

**Input**: EDIT-1890, approved Live Co-edit PRD, revision 8. Field teams need to keep working on the same Plane page across devices, colleagues and connectivity changes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a shared page together (Priority: P1)

Two PMs revise a specification while a reviewer follows along. Each PM can see where the other is working.

**Why this priority**: Shared authorship is the primary enterprise request.

**Independent Test**: Open an existing page as two writers and one reader. Edit adjacent paragraphs simultaneously, select text and reconnect one participant.

**Acceptance Scenarios**:

1. **Given** two writers on the same page, **when** both insert text at the same position, **then** both insertions appear once in the same order for everyone, including a later arrival.
2. **Given** a reader following the edits, **when** they try to change the page, **then** the page stays unchanged and the reader continues receiving changes.
3. **Given** participants on a published page, **when** a guest joins, **then** they can read the published view and see the permitted presence information, and cannot edit or see draft changes.

### User Story 2 - Finish field edits offline (Priority: P1)

A field engineer edits a previously opened runbook during a week away and rejoins colleagues without copying changes by hand.

**Why this priority**: Losing disconnected work makes the editor unsuitable for field use.

**Independent Test**: Disconnect an editor, edit and restart the app, edit another section online as a colleague, then reconnect twice.

**Acceptance Scenarios**:

1. **Given** pending edits on web or mobile, **when** the app reopens offline, **then** the edits remain visible and marked pending.
2. **Given** online and offline changes, **when** the field engineer reconnects with write access, **then** both contributions converge, retries produce no duplicates and the pending indicator clears after confirmation.
3. **Given** write access was removed while offline, **when** the editor reconnects, **then** the page remains unchanged by the replay and the editor sees that their local changes are unsynced.

### User Story 3 - Follow a live reference (Priority: P2)

A PM embeds an Architecture page block or issue in a specification so readers see current source content.

**Why this priority**: Teams otherwise maintain duplicate copies that drift apart.

**Independent Test**: Insert each reference type, update its source and compare the result for two readers with different source access.

**Acceptance Scenarios**:

1. **Given** a readable nested source, **when** it changes, **then** the open page and a newly opened copy show the updated block without an edit to the containing page.
2. **Given** a reader lacks access to a nested source, **when** they open, preview history or download the containing page, **then** they see an unavailable-block placeholder without the restricted title or content.

### User Story 4 - Recover an earlier version (Priority: P2)

A runbook owner reviews yesterday’s instructions and restores them while a colleague continues editing.

**Why this priority**: Teams need a recoverable record of shared operational documents.

**Independent Test**: Save two versions, restore the older one and submit a concurrent insertion in a separate section.

**Acceptance Scenarios**:

1. **Given** a writer selects a historical version, **when** they restore it, **then** participants see the restored content and concurrent insertion, converge on one result and can still inspect the pre-restore version.
2. **Given** a read-only member, **when** they inspect history, **then** they can preview readable versions and cannot restore one.

### User Story 5 - Download a faithful PDF (Priority: P2)

A PM distributes a specification with diagrams, live references and the company’s letterhead.

**Why this priority**: The same approved document must travel beyond the editor.

**Independent Test**: Compare a multi-page export with the readable page and selected layout, then repeat through Portal download and Vault archive rendering.

**Acceptance Scenarios**:

1. **Given** a document containing images, diagrams and nested references, **when** exported, **then** their readable content appears in order with the selected cover, header, footer and section styles.
2. **Given** a published page with an unpublished source, **when** a guest downloads it, **then** the PDF contains only published, guest-readable material.
3. **Given** an invalid or over-budget custom layout, **when** export runs, **then** the requester receives a failure reason and can retry with the standard layout.

### User Story 6 - Catch up on intermittent mobile service (Priority: P2)

A mobile reader requests changes since their last confirmed page version without maintaining a live connection.

**Why this priority**: Short connectivity windows must suffice to recover a current copy.

**Independent Test**: Make three edits after a known version, interrupt a catch-up and resume from the last confirmed version.

**Acceptance Scenarios**:

1. **Given** a valid starting version, **when** catch-up completes, **then** the client receives all subsequent changes through a stated ending version and matches the live page at that version.
2. **Given** a client already at the latest version, **when** it checks again, **then** it receives an empty change set. A client whose access has expired receives no page data.

### Edge Cases

- After all participants leave, reopening the page must recover every acknowledged change, including changes since the most recent saved version.
- An unreadable, deleted, circular or over-depth reference ends that branch with a placeholder. Sibling blocks still render.
- A malformed or oversized edit is rejected without changing the page or interrupting other participants.
- An obsolete or unknown mobile version prompts an authorized refresh of the current page. Local pending changes survive the refresh.
- Unavailable images have a visible placeholder in the PDF. A failed render must never be offered as a complete download.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Grant access for the requested page on every join and reconnect. A writer with `page.write` may edit and a viewer with `page.read` may follow. Deny all other private joins. Reuse the connection’s decision across keystrokes and end or downgrade affected sessions when access expires or is revoked.
- **FR-002** Deliver accepted edits across participants regardless of which collaboration server serves them. Preserve existing rich content, reconcile concurrent edits consistently, reject invalid updates and recover the last acknowledged state after idle eviction or restart.
- **FR-003** Show participants’ cursors, selections, display names, avatars and current sections. Apply the profile visibility rules below to email and all presence fields, including recent activity delivered to late joiners. A Portal guest may participate in published-page presence only.
- **FR-004** Persist pending edits on web and mobile across disconnection and app restarts. Bind replay to the originating account, workspace and page, confirm receipt, merge duplicate or reordered deliveries once, and distinguish pending, synced and denied states. Age alone must never disqualify an edit.
- **FR-005** Let writers insert read-only references to a page block or issue. Resolve current source content recursively for live readers, late arrivals, history previews and exports. Preserve references in saved versions and enforce recipient access at every level, including after source access changes.
- **FR-006** Capture a full page version periodically during editing and on idle after a change. Let readers browse dated versions and writers restore a selected version as a new shared change. Preserve prior history, attribute the restore and reconcile edits made concurrently.
- **FR-007** Generate PDFs independently of the requester’s device, including readable media and embeds. Apply the recipient’s visibility rules to workspace exports, Portal published downloads and Vault archive renders. Retrieve permitted media only and exclude private network resources and credentials from external media requests.
- **FR-008** Let enterprise customers supply cover, header, footer and section layouts with title, date and author fields. Isolate layout evaluation, enforce the budget below and report unsupported fields or exhausted resources.
- **FR-009** Provide mobile incremental catch-up without a persistent connection. Check current page read access on each request, scope the supplied version to its page, return changes and their ending version, and support safe retry or refresh as specified above.
- **FR-010** Gate availability with `FEATURE_COEDIT`. With the flag off, existing editing and publishing remain available. Enable in PRD order: multi-writer, presence, offline sync, embeds, version history, export, then mobile catch-up.

### Key Entities *(include if feature involves data)*

- **Page and change** — a workspace document and an attributed edit that advances its shared version. An offline copy tracks a confirmed version and pending changes.
- **Participant and grant** — an account or published-page guest, the page they joined, their capability and their visible presence.
- **Embed** — a reference from a containing page to a source page block or issue, evaluated for the recipient.
- **Saved version** — a dated point in one page’s history that a writer can restore.
- **Export and layout** — a rendering of a particular readable revision for a recipient, using a standard or enterprise layout.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 0.1% of multi-writer sessions end with divergent copies or require manual repair of a merge.
- **SC-002** More than 99.5% of reconnections with pending edits and valid write access finish syncing without manual intervention. A week-long offline run must preserve every accepted contribution exactly once.
- **SC-003** The 99th percentile time to decide page access on live join is below 10 ms, measured from receipt of the authorization request to the decision.
- **SC-004** Every reference document in export acceptance testing matches the readable editor view for text, block order, formatting, images, diagrams and resolved references, allowing the selected print layout and pagination. Reviewers can read all content without clipping or omissions.
- **SC-005** In acceptance testing, each persona completes its authorized story without assistance, and every restricted-source, revoked-access and guest scenario withholds the protected content.

## Assumptions

- Grants supplies effective page and issue permissions and access-change signals. Publication determines the guest-readable revision. Portal and Vault supply the recipient context for rendering. Editing structured issue fields, guest co-editing and end-to-end document encryption are outside v1.
- Presence history covers the preceding 60 seconds and expires thereafter. Workspace readers see profile fields already visible to them. Guests see public display names and avatars, with activity limited to published sections. Guest participants appear as guests. Apply current visibility even to historical presence.
- Offline updates have no maximum age and need no age-triggered manual merge. A previously opened, locally available page is required to begin offline editing. A denied replay stays local to its author.
- Follow at most five embed references from the containing page along each path. Stop at the first repeated source on that path. A historical preview or restore preserves the historical reference and displays its currently readable target.
- Save a version every five minutes while changed and once after one minute of inactivity with unsaved changes. A restore also preserves the immediately preceding state.
- Custom templates use only declared layout elements and the three named computed fields. Allow five seconds of layout evaluation and 64 MiB of working memory per export template, with no access to files, network or executable code.
- The PRD names flagged preview in Q2 2026, Cloud beta on 2026-07-14 and self-managed 1.11 as release targets. These identify intended rollout milestones, not evidence of shipment.
