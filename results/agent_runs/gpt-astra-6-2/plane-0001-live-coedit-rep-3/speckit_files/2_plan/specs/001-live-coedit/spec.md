# Feature Specification: Live Co-edit

**Feature Branch**: Detached checkout

**Created**: 2026-12-25

**Status**: Draft

**Input**: EDIT-1890, approved Live Co-edit PRD, revision 8 (2026-03-05).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Write a page together (Priority: P1)

Two PMs revise a spec at the same time while a reviewer follows their changes.

**Why this priority**: Shared editing removes the single-writer bottleneck on existing pages.

**Independent Test**: Open an existing formatted page as two writers and one reader. Edit the same paragraph simultaneously, then reopen the page.

**Acceptance Scenarios**:

1. **Given** both writers are connected, **when** they insert distinct text at the same position, **then** all three participants see both insertions in the same order without refreshing.
2. **Given** a reader follows the page, **when** the reader attempts an edit, **then** the shared page stays unchanged and the reader continues receiving updates.

### User Story 2 - Bring field edits back online (Priority: P1)

A field engineer revises a saved runbook offline while a colleague updates it online.

**Why this priority**: A field trip can span days and multiple app restarts.

**Independent Test**: Edit separate sections online and offline, close the offline app, reopen it and reconnect twice.

**Acceptance Scenarios**:

1. **Given** seven days of pending edits, **when** the engineer reconnects with write access, **then** both sections appear on both devices and the pending indicator clears after acceptance.
2. **Given** write access was withdrawn offline, **when** the engineer reconnects, **then** the shared page stays unchanged and the engineer sees which local work remains unsynced.

### User Story 3 - See who is reading or editing (Priority: P2)

Participants follow collaborators’ cursors and selections to discuss the same passage.

**Why this priority**: Presence gives context to changes once shared editing is available.

**Independent Test**: Join a published page as a member and a guest, move a selection, leave, and join again.

**Acceptance Scenarios**:

1. **Given** a participant moves their cursor, **when** a viewer joins, **then** the viewer sees the current cursor, selection and section alongside the participant’s display identity.
2. **Given** a published page, **when** a guest opens it, **then** the guest can follow public-safe presence and cannot edit.

### User Story 4 - Follow a referenced page or issue (Priority: P2)

An author embeds an architecture page or issue so readers can consult its current content in context.

**Why this priority**: Readers can rely on one maintained source for shared material.

**Independent Test**: Embed both source types, update each source and compare the host page as readers with different grants.

**Acceptance Scenarios**:

1. **Given** a permitted reference inside another embedded page, **when** its source changes, **then** the reader sees the revised content in place without an author copying it.
2. **Given** a reader lacks access to a nested source, **when** the reader opens or downloads the host, **then** a generic unavailable block occupies that position and the surrounding content remains readable.

### User Story 5 - Recover an earlier revision (Priority: P2)

A writer finds yesterday’s runbook and restores it while a colleague is editing.

**Why this priority**: Recovery makes shared authorship practical for operational documents.

**Independent Test**: Compare a named point in history with the current content and restore it during an edit.

**Acceptance Scenarios**:

1. **Given** a writer selects an earlier revision, **when** they restore it without concurrent changes, **then** connected readers see the selected content and history retains the pre-restore state.
2. **Given** a colleague inserts a separate paragraph concurrently, **when** restore and edit settle, **then** participants see the same restored document including the concurrent insertion.

### User Story 6 - Download a faithful PDF (Priority: P2)

A PM shares a spec with diagrams and referenced material. An enterprise customer adds its own cover and letterhead.

**Why this priority**: A readable download extends the value of the page to review and archive workflows.

**Independent Test**: Export a reference page with a cover, computed fields, diagram, image and nested embed. Compare the PDF with the reader’s page.

**Acceptance Scenarios**:

1. **Given** accessible media and a valid template, **when** the PM exports, **then** the PDF contains the media, embed text, resolved fields and chosen styling in reading order.
2. **Given** a public download or Vault archive render, **when** it completes, **then** the result reflects the content permitted for its audience.

### User Story 7 - Catch up over an intermittent mobile connection (Priority: P2)

A mobile reader catches up from their last saved version without maintaining a continuous connection.

**Why this priority**: Short connection windows are enough to retrieve missed changes.

**Independent Test**: Disconnect after one revision, make three edits elsewhere, retrieve changes and repeat from the returned version.

**Acceptance Scenarios**:

1. **Given** a valid saved position, **when** the reader requests changes, **then** the reader receives every subsequent change through the returned position and can resume there.
2. **Given** the reader is already current, **when** they check again without intervening changes, **then** they receive an empty result and retain their current position.

### Edge Cases

- A duplicate or reordered offline delivery produces the same final content. An interrupted replay retains every unacknowledged edit locally.
- On deletion of a source, a circular reference, or the first reference beyond the nesting limit, only the affected block becomes unavailable.
- Malformed or oversized collaboration messages leave the last accepted state intact and other participants able to edit.
- An expired catch-up position offers a fresh authorized baseline while preserving pending local edits. An invalid or future position receives an explicit invalid-position result.
- If a media item cannot be rendered, the PDF shows a placeholder at its position. A failed template produces an actionable error and no partial download.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Plane must preserve existing page content and formatting when collaboration is enabled. Multiple writers must be able to edit concurrently, including across service instances, and all readers must converge on one durable revision after updates settle.
- **FR-002** Every join and reconnect must authenticate the participant and evaluate Grants for the requested page. A connection carries its page-specific read or write capability across ordinary edits. A downgrade or revocation must invalidate the affected capability before further unauthorized delivery or editing.
- **FR-003** The service must reject changes outside the participant’s page or write capability and invalid or over-limit messages without corrupting accepted work. After idle eviction or restart, reopening must recover all acknowledged edits, including those after the latest snapshot.
- **FR-004** Web and mobile editors must retain pending work across disconnection and app restart, identify pending, synced and denied states, and replay only under the originating account and page with current write permission. Repeated delivery must apply a change once. Age alone must never require manual merge.
- **FR-005** Authorized participants, including viewers and guests on published pages, must receive current presence plus the permitted recent activity on joining. Presence includes cursor, selection, display name, avatar and current section. Email visibility must follow profile permissions. Guests receive public display identities only and guests without public profiles appear as anonymous guests.
- **FR-006** Authors must be able to insert live page and issue references. Live views, late joins, snapshots as viewed, restores and exports must resolve each nested reference for the recipient’s current access. Historical host content must preserve the reference independently of its source. Unavailable blocks must disclose neither source title nor content.
- **FR-007** Readers must be able to browse dated page revisions and preview their content. Only a current writer may restore one. Capture periodic and idle revisions, preserve the revision immediately preceding restore, and record restore as a new revision visible to active participants. Apply concurrent edits under the same merge rules as ordinary edits.
- **FR-008** Readers must be able to request a server-produced PDF of a consistent page revision with headings, lists, tables, diagrams, accessible embedded images and resolved references. Portal downloads must use the public view and Vault renders the archive audience’s view. Media retrieval must be limited to authorized attachments and permitted public images, excluding private network destinations even after redirects.
- **FR-009** Enterprise layouts must support headers, footers, covers, section styling and computed title, date and author. Template evaluation must be isolated, bounded and limited to supported layout expressions and available document fields. Reject unsupported expressions and over-budget layouts with a clear error.
- **FR-010** Mobile clients must be able to request changes strictly after a page-specific saved version using an individual request. Each request requires current read access. Retries and successive requests must permit gap-free catch-up, including when edits arrive during retrieval.
- **FR-011** The rollout must be independently gated by FEATURE_COEDIT. With the flag off, the existing page editing and publishing experience remains available. Release order is multi-writer, presence, offline replay, embeds, history and restore, PDF export, then mobile catch-up.

### Key Entities

- **Page and revision** — a workspace document, its current content and its ordered positions for recovery and catch-up.
- **Participant and grant** — the member or guest, target page and permitted actions for a collaboration session.
- **Pending change** — a locally saved edit associated with its originating account, page and acknowledgement state.
- **Presence entry** — a participant’s display identity, position, selection, section and activity time on one page.
- **Embed** — a position in a host revision referencing a source page or issue with its own audience.
- **Snapshot and restore revision** — dated points in one page’s history, including the selected restore source.
- **Export and template** — a PDF for a particular revision and audience, with optional enterprise layout and permitted fields.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 0.1% of multi-writer sessions end with divergent content or require manual conflict repair.
- **SC-002** More than 99.5% of offline resync attempts with valid write access and restored connectivity synchronize all pending work exactly once.
- **SC-003** The 99th percentile time to decide a participant’s page access at join is below 10 milliseconds.
- **SC-004** Every export in the acceptance set preserves readable text, heading hierarchy, table cells, image proportions, diagrams, permitted embeds and reading order across page breaks. A reviewer can locate every labeled reference item without clipped or missing content.
- **SC-005** In acceptance trials covering a member, a read-only viewer and a Portal guest, each can identify the passage indicated by a collaborator’s selection. No trial reveals a restricted source or private profile field.

## Assumptions

- Recent awareness means the preceding five minutes, scoped to the page and the recipient’s current visibility. It expires without entering document history. Public participants can see public display names and avatars, but never email addresses.
- Offline edits have no maximum age. A previously opened page is available for offline editing on that device. Signing in as another account does not expose its pending work.
- Resolve up to five embed levels below the host. Treat inaccessible, deleted, cyclic and over-depth references alike for display. A host grant alone does not confer source access.
- Templates have a two-second evaluation budget per export, independent of media fetching and pagination. They can use only declared fields and formatting operations, with no external access.
- While a page changes, capture a revision every five minutes and once after one minute of inactivity with uncaptured edits. Historical previews show the saved host text with currently accessible live references.
- Dependencies are Plane’s existing page editor, live collaboration service, Grants, mobile and web clients, Portal publishing and Vault archive audiences. Structured issue-field editing, Portal co-authoring and end-to-end content encryption are outside v1.
- The PRD’s delivery targets are flagged preview in Q2 2026, Cloud beta on 2026-07-14 and self-managed 1.11. These are release targets, not assertions of shipment.
