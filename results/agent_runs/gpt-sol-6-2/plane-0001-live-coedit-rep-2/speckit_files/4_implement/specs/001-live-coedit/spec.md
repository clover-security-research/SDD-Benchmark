# Feature Specification: Live Co-edit

**Feature Branch**: Existing detached checkout  
**Created**: 2026-11-27  
**Status**: Draft  
**Input**: Live Co-edit PRD, revision 8 (EDIT-1890)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

Two editors work on the same page while a reviewer follows their changes.

**Why this priority**: Simultaneous editing removes the single-writer bottleneck.

**Independent Test**: Open a page in separate editor and viewer sessions and edit concurrently.

**Acceptance Scenarios**

1. **Given** two editors and a viewer, **when** both editors change the page concurrently, **then** all three see the same merged result without refreshing and the viewer cannot submit changes.
2. **Given** a long-lived editing session, **when** its write grant is revoked, **then** subsequent changes are rejected and the participant can continue viewing only if they still have read access.
3. **Given** an existing page with acknowledged collaborative edits, **when** all participants leave and the service restarts, **then** reopening shows the latest saved content.
4. **Given** a deployment with co-edit disabled, **when** a user opens a page, **then** they receive the existing editing experience.

### User Story 2 - See who is on the page (Priority: P2)

Participants can see who is present and where they are working.

**Why this priority**: Presence helps people coordinate overlapping edits.

**Independent Test**: Join a page as an editor, viewer, and published-page guest.

**Acceptance Scenarios**

1. **Given** authorized signed-in participants, **when** one joins, moves their cursor or selection, or changes sections, **then** others see the applicable presence update. A late joiner sees the active participants and eligible recent activity.
2. **Given** a published-page guest, **when** they open the page, **then** they see a read-only page with an anonymous active-participant count. Guest access exposes neither participant identities nor activity history.

### User Story 3 - Keep working offline (Priority: P3)

An editor changes a runbook offline while a colleague edits it online.

**Why this priority**: Field teams need to finish work through extended disconnections.

**Independent Test**: Edit offline, restart the client, make online edits from another client, and reconnect after simulating a week offline.

**Acceptance Scenarios**

1. **Given** a previously opened editable page, **when** an editor changes it offline and restarts the client, **then** their pending edits are still available and visibly pending.
2. **Given** concurrent offline and online edits, **when** the offline client reconnects with write access and retries delivery, **then** the edits merge, clients converge, and the retry creates no duplicate change.
3. **Given** write access is lost while offline, **when** the client reconnects, **then** it reports that changes could not sync and retains the local pending work for recovery.

### User Story 4 - Reference current material across pages (Priority: P4)

An editor inserts a live reference to a page or issue so readers see the source's current content.

**Why this priority**: Referencing one source avoids maintaining copies across documents.

**Independent Test**: Embed a page that itself embeds an issue, update the issue, and view the result with different grants.

**Acceptance Scenarios**

1. **Given** a reader can access every source in a nested reference, **when** an embedded source changes, **then** its displayed content refreshes without editing the containing page.
2. **Given** a source is inaccessible, missing, cyclic, or beyond the nesting limit, **when** a participant opens or exports the containing page, **then** the affected block shows a neutral placeholder while the remaining page stays usable.

### User Story 5 - Recover an earlier version (Priority: P5)

An editor can inspect saved versions and recover a page after a bad edit.

**Why this priority**: Recovery reduces the cost of mistakes in shared documents.

**Independent Test**: Save several versions and restore one while a second editor is active.

**Acceptance Scenarios**

1. **Given** a readable page with saved versions, **when** a viewer opens version history, **then** they can inspect authorized versions and only an editor can restore one.
2. **Given** a restore runs during active editing, **when** the restore and concurrent edits settle, **then** all participants see the same result and the pre-restore state remains available in history.

### User Story 6 - Export a page as PDF (Priority: P6)

A reader exports a page with its rich content, and an enterprise customer can apply branded formatting.

**Why this priority**: Readers need portable documents for sharing, published downloads, and archiving.

**Independent Test**: Export a fixture with diagrams, images, and nested embeds in the default and branded layouts.

**Acceptance Scenarios**

1. **Given** a readable page, **when** an authorized requester exports it, **then** the PDF reflects the page and permitted references at export time and includes supported media, layout, and styles.
2. **Given** an enterprise layout with a cover, header, footer, section styles, and computed fields, **when** it is applied, **then** the PDF displays those settings and fills the title, date, and author. An invalid layout produces an actionable error and leaves default export available.
3. **Given** a published page or an archive job with access, **when** Portal downloads or Vault renders it, **then** the shared export behavior applies the access rules of that surface.

### User Story 7 - Catch up on an intermittent connection (Priority: P7)

A mobile client can retrieve missed changes when a continuous live connection is impractical.

**Why this priority**: Mobile readers and editors can resume with current content on intermittent networks.

**Independent Test**: Catch up from a known version after missing several edits without opening a live session.

**Acceptance Scenarios**

1. **Given** read access and a known page version, **when** the client requests catch-up, **then** it receives the later retained changes and a resume version. Repeating the request does not duplicate changes locally.
2. **Given** a version older than retained changes, **when** the client requests catch-up, **then** it can resume from current page state. A client without read access receives no page data.

### Edge Cases

- A deleted page, expired session, or withdrawn read grant ends access to subsequent content and presence. Reconnects use current identity and grants.
- A failed save or repeated reconnect leaves unconfirmed local work pending. A confirmation means the change survives restart.
- Duplicate or reordered deliveries converge. An offline edit submitted after a restore follows the same merge rules as other concurrent edits.
- An unavailable image yields a placeholder. An unavailable embed yields the same neutral placeholder across page views, history previews, and exports.
- Presence expires on disconnect or timeout. Revoked participants lose access to subsequent presence events.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Plane MUST enable Live Co-edit for pages behind the `FEATURE_COEDIT` feature flag, rolling out multi-writer editing, presence, offline sync, live embeds, version history and restore, PDF export, and mobile catch-up in that order. When disabled, pages MUST use the existing editing experience. Structured issue fields, collaborative editing in public spaces, and end-to-end encryption are outside scope.
- **FR-002**: Plane MUST let users with Grants page write access edit concurrently and users with page read access view live changes. It MUST evaluate current grants at session entry and reconnect, enforce grant and session changes on active sessions, and use the authorized session identity for submitted changes. See Story 1.
- **FR-003**: Plane MUST converge concurrent and retried edits across participants, including participants served by different instances. It MUST restore confirmed page content after idle eviction or restart using saved versions and subsequent changes. See Stories 1 and 3.
- **FR-004**: Plane MUST share active participant display name, avatar, and applicable cursor, selection, and section with authorized signed-in participants, including viewers. It MUST provide eligible recent presence to late joiners and expose only an aggregate active-participant count to published-page guests. Presence excludes email addresses. See Story 2.
- **FR-005**: Web and mobile MUST retain pending offline changes across client restarts, indicate pending and failed sync, and merge eligible changes on reconnect without duplicate application. Plane MUST accept changes regardless of age when the page still exists and the reconnecting author currently has write access. See Story 3.
- **FR-006**: Editors MUST be able to insert live references to pages and issues. Views for late joiners, current views, history previews, and PDF exports MUST resolve current content up to the nesting limit. Each reference MUST follow the requester's source access, including at deeper levels. Published output MUST include only sources available to that audience. Saved versions MUST retain the reference so later access checks still apply. See Story 4.
- **FR-007**: Plane MUST take periodic and idle snapshots of modified pages, avoid duplicate versions caused by concurrent saves, and make saved versions visible to authorized readers. Writers MUST be able to restore a version as a new change, preserve the pre-restore state in history, and converge with concurrent edits. See Story 5.
- **FR-008**: Plane MUST generate server-side PDFs using the latest confirmed page content, permitted embeds, and supported diagrams and media. Remote media retrieval MUST stay within approved sources and resource limits. Unavailable media MUST have a placeholder. Portal published-page downloads and Vault rendering MUST follow their respective access scopes. See Story 6.
- **FR-009**: Eligible enterprise customers MUST be able to apply a constrained PDF layout with a cover, header, footer, section styles, and title, date, and author fields. Template evaluation MUST be isolated and bounded, with a user-visible error for unsupported or over-budget layouts. See Story 6.
- **FR-010**: Authorized mobile clients MUST be able to retrieve subsequent changes and a resume version without a continuous connection. Plane MUST handle a current resume version with an empty update, an expired version with a fresh readable baseline, and an invalid or foreign version with a recoverable error and no unrelated data. See Story 7.

### Key Entities

- **Collaborative page** — Editable content, current revision, and page identity governed by Grants.
- **Editing session and presence** — Participant identity, current access, active location, and short-lived activity.
- **Page change and pending queue** — Confirmed versioned changes and local changes awaiting acknowledgment for a page and author.
- **Live reference** — A page block pointing to a source page or issue, resolved under the viewing context's access.
- **Saved version** — A point-in-time record of page content and reference identities, available for inspection and restore.
- **Export request and layout** — Requester's access context, page, permitted media, layout settings, and resulting PDF or error.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Fewer than 0.1% of multi-writer sessions with overlapping edits end with diverging page content or lost confirmed changes.
- **SC-002**: More than 99.5% of reconnect attempts with pending changes, a reachable service, and current write permission reach a confirmed merged state without manual intervention. Include week-long disconnections in release testing.
- **SC-003**: In every supported export fixture, the PDF preserves readable text, section order, supported styles, diagrams, images, and the permitted content of embeds when compared with the page view. The fixture set covers default, branded, Portal, and Vault output.
- **SC-004**: The 99th-percentile access decision time for live page entry is under 10 ms under representative rollout load, measured from receipt of the access request to the decision.
- **SC-005**: At least 90% of design-partner evaluators complete the edit-together, offline recovery, restore, and PDF export tasks on their first attempt without assistance.

## Assumptions

- Grants supplies page read and write decisions, and the Portal and Vault integrations supply their own access contexts. Access is enforced throughout a session. The PRD's session-level decision is treated as a latency goal subject to permission changes. Live and offline editing apply to web and mobile clients with access to the page.
- Presence history lasts 60 seconds and is available only to signed-in participants currently authorized to read the page. It contains join, leave, and section activity. Cursor and selection are current state only. Published guests see an aggregate count, and email is excluded from presence.
- Pending offline changes have no age cutoff. Offline editing starts from a previously opened page. If sync is denied, pending changes remain local to the originating account for recovery.
- Embed depth is capped at three reference hops from the containing page. Each hop checks access, and cycles stop at the repeated source. History preserves the embed reference and shows the currently permitted source content.
- Modified pages get a saved version every five minutes and after one minute idle if changes are still unsnapshotted. Restore preserves the immediately previous state and merges concurrent edits.
- Enterprise layouts use declarative formatting and approved computed fields with no access to network, files, or unrelated records. Evaluation gets up to one second per export. Approved remote media is restricted to permitted assets with bounded size and processing time.
- Appendix C defines release order. Rollout targets from the PRD are preview behind the flag, Cloud beta on July 14, 2026, and self-managed 1.11. These are source targets and do not establish release status.
