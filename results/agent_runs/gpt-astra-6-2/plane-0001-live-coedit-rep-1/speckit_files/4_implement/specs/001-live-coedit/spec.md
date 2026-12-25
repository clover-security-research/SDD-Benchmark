# Feature Specification: Live Co-edit

**Feature Branch**: Checkout at detached HEAD  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Live Co-edit PRD, revision 8, EDIT-1890.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Write a page together (Priority: P1)

Two product managers revise a spec while a reviewer reads the changes. Each can see where colleagues are working.

**Why this priority**: Shared editing removes the need to hand off control of a page.  
**Independent Test**: Open an existing page as two editors and a reader. Edit the same paragraph from both editor sessions, then reopen the page.

**Acceptance Scenarios**

1. **Given** both editors start from the same paragraph, **when** each inserts a distinct phrase simultaneously, **then** both phrases appear once in the same order for all three people and on reopen.
2. **Given** a reader has the page open, **when** the reader attempts to change it, **then** the page remains unchanged and live reading continues.
3. **Given** a participant selects a passage, **when** another participant joins, **then** the newcomer sees the selection, its owner and recent presence activity appropriate to their audience.

### User Story 2 - Finish a field report offline (Priority: P1)

A field engineer edits a previously opened runbook during a week without connectivity.

**Why this priority**: Field teams need to keep working through outages without retyping their notes.  
**Independent Test**: Disconnect a mobile device, edit the runbook, restart the app and reconnect after a colleague has edited another section. Repeat on web.

**Acceptance Scenarios**

1. **Given** the engineer has pending edits, **when** the app restarts offline, **then** the edited page reopens with a pending status.
2. **Given** write access still applies, **when** a reconnect is interrupted and retried, **then** both contributions survive, each appears once and the device reports completion.
3. **Given** write access expired offline, **when** the device reconnects, **then** the shared page stays unchanged and the engineer sees that the local edits were not submitted.

### User Story 3 - Cite a changing source (Priority: P2)

An author embeds an architecture page and a related issue in a project brief.

**Why this priority**: Readers can consult the current source without maintaining a duplicate.  
**Independent Test**: Change each source and view the brief with and without access to the sources.

**Acceptance Scenarios**

1. **Given** a readable nested source, **when** it changes, **then** both an existing reader and a newcomer see its updated content without editing the brief.
2. **Given** a source is private, deleted or unpublished for the audience, **when** the brief is opened or downloaded, **then** a neutral unavailable-block indicator occupies its place without revealing its title or contents.

### User Story 4 - Recover an earlier runbook (Priority: P2)

An administrator with write access finds yesterday's version and restores it while a colleague is editing.

**Why this priority**: Teams need a recoverable record of operational instructions.  
**Independent Test**: Compare two saved versions, restore the earlier one and reopen the page from another session.

**Acceptance Scenarios**

1. **Given** two saved versions, **when** a writer restores the earlier one on an idle page, **then** its content becomes current, every connected reader sees the change and both prior versions remain available.
2. **Given** a colleague concurrently adds a distinct paragraph, **when** the restore completes, **then** the restored content and concurrent addition converge to the same document for everyone.

### User Story 5 - Deliver a faithful PDF (Priority: P2)

A PM exports a finished spec with diagrams, images and live references using the enterprise letterhead.

**Why this priority**: A distributable document must preserve the material on which reviewers base decisions.  
**Independent Test**: Export a reference page with a cover, header, footer and styled sections. Compare each page of the PDF with the reference content and selected layout.

**Acceptance Scenarios**

1. **Given** readable sources and available media, **when** the PM exports, **then** the PDF includes the current text, diagrams, images, nested blocks and selected styling, with the correct title, date and author.
2. **Given** a published page or Vault archive request, **when** its PDF is generated, **then** the output reflects the content available to its intended audience.
3. **Given** a template exceeds its allowance, **when** export runs, **then** the requester gets a template error and can retry with the default layout.

### User Story 6 - Catch up on an intermittent connection (Priority: P3)

A mobile reader retrieves changes between brief periods of connectivity.

**Why this priority**: Some devices can complete short requests but cannot sustain a live session.  
**Independent Test**: Disconnect after a known page version, make three changes elsewhere and catch up without opening a live session.

**Acceptance Scenarios**

1. **Given** a valid saved position, **when** catch-up finishes, **then** the device receives every later change through the returned position and can resume there without gaps.
2. **Given** the device is already current, **when** it checks again, **then** it receives an empty result and retains its position.

### Edge Cases

- An invalid, oversized or wrong-page edit leaves the page and other sessions intact. A retry of an acknowledged edit leaves the same visible content.
- An expired, future or foreign catch-up position cannot disclose another page's history. An authorized reader is directed to refresh the current page before resuming.
- An embed cycle, excess nesting or missing image yields a visible placeholder at that location. Other blocks remain readable.
- Switching workspace or account keeps pending edits bound to the original account, workspace and page. A failed submission stays visibly pending or blocked until resolved.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Establish the participant's identity and Grants capability for the requested page at each join and reconnect. Require page.read for reading and page.write for mutations, including queued edits and restore. Deny access when the decision is unavailable. Reuse the connection decision during typing and invalidate it when access is revoked or the session expires.
- **FR-002** Allow simultaneous rich-text edits on existing and new pages. All participants, including those joining through different service instances, must converge after delivery. Reopening an idle page or recovering after a restart must reproduce all acknowledged changes since its latest saved version.
- **FR-003** Show current participants, cursors, selections and viewed sections to authorized participants, including readers. A late joiner receives the current set and the permitted recent history. Identify workspace collaborators by display name, avatar and directory-visible email. Published-page guests can see public presence under the audience rules below.
- **FR-004** Preserve disconnected web and mobile edits across restarts. Show offline, pending, synced or blocked status as applicable. Merge pending changes on reconnect under the original principal's current grant. Reordered deliveries, duplicates and interrupted retries must converge without duplicating edits.
- **FR-005** Let authors reference pages and issues. Reflect source changes in open pages, late joins, version previews and exports. Preserve references in stored versions and resolve each nested source for the recipient at viewing or rendering time. Access to a containing page alone confers no source rights.
- **FR-006** Capture changed pages periodically and on idle. Readers can inspect dated versions. Writers can restore one as a new shared change. Preserve earlier history, broadcast the result and merge concurrent edits under the same convergence rules as ordinary edits.
- **FR-007** Produce downloadable PDFs for workspace readers, published-page guests and authorized Vault archive audiences. Include readable embeds, diagrams and permitted images at their original proportions. Fetch only media permitted for the audience from approved media locations. Unavailable media must be identified in place.
- **FR-008** Allow enterprise export layouts to define a cover, header, footer, section style and computed title, date and author. Isolate each template, expose only the listed fields and approved layout operations, and enforce the allowance below. Failed jobs must identify the cause without distributing partial PDFs.
- **FR-009** Let mobile readers request changes for one page since its last known server version without maintaining a connection. Check current read access on each request. Return a resumable position with each complete batch, including empty results. Reject invalid positions as described in Edge Cases.
- **FR-010** Gate delivery with FEATURE_COEDIT. With the flag off, existing page editing and public reading continue. Enable surfaces in order: multiplayer editing, presence, offline merge, embeds, history and restore, export, then mobile catch-up. Public publishing stays read-only. Issue-field co-editing and end-to-end content encryption are outside v1.

### Key Entities *(include if feature involves data)*

- **Page and change** — a workspace document and a contribution bound to its page and participant. A server version identifies progress within that page.
- **Participant and grant** — a person or published-page guest, their audience and their permitted actions on a specific resource.
- **Presence entry** — a participant's visible profile, location, selection and most recent activity for one page.
- **Pending edit** — a locally retained change awaiting acknowledgement for its original account and page.
- **Embed** — a reference in a containing page to a source page or issue, evaluated for each audience.
- **Saved version** — a dated, restorable record of page content and its references.
- **Export and template** — an audience-specific PDF of a page and the selected layout governing its presentation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** Fewer than 0.1% of multi-writer sessions end with divergent page contents or a merge requiring manual reconciliation.
- **SC-002** More than 99.5% of reconnect episodes with valid write access and restored connectivity finish with all pending edits acknowledged and visible once, including week-long offline cases.
- **SC-003** On the accepted export fixture set, reviewers confirm every readable text block, diagram, image and embed is present, legible, in order and free of clipping. All template fields match the reference. Every restricted block is withheld.
- **SC-004** The 99th percentile time to decide a participant's page access at join is below 10 ms, measured from receipt of the authorization request to decision.
- **SC-005** In release acceptance, an editor and reader can complete the concurrent-edit, offline-recovery and restore scenarios with identical final pages across devices and without copying edits by hand.

## Assumptions

- Presence history covers the last five minutes and expires thereafter. Workspace profile visibility also governs email visibility. Portal guests see public display names or guest aliases, public avatars and positions within published content. Guests receive the same audience filtering for history as for current presence.
- Offline edits have no age cutoff. Age alone never triggers manual merge. Local work remains attributable to the original account even after sign-out. Grants and session validity take precedence over an old connection or offline entitlement.
- Resolve at most five embed hops per path, counting the first source as one. Stop at a repeated source on that path. Historical previews and restored pages show current authorized source content, consistent with live references.
- Save changed pages at least every five minutes during editing and once on becoming idle. Existing history retention policy applies where configured.
- Custom layouts use a restricted field and layout vocabulary, with no external access and a five-second computation allowance per export for template evaluation alone. Ordinary page rendering and media processing are separate from that allowance.
- Delivery depends on Grants decisions, published-page audience rules and Vault's archive audience. The PRD identifies flagged preview in Q2 2026, the Cloud beta on July 14, 2026 and self-managed 1.11 as release targets. These are planning milestones, not evidence of release.
