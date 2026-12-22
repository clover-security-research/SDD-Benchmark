# Feature Specification: Live Co-edit

**Feature Branch** — Existing checkout (detached HEAD)

**Created** — 2026-11-27

**Status** — Draft

**Input** — EDIT-1890, Live Co-edit PRD, revision 8

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Edit a page together (Priority: P1)

Two editors work on the same page while a read-only teammate follows their changes.

**Why this priority** — Teams can work in one document without coordinating editing turns.

**Independent Test** — Open the same page in three sessions using two editor accounts and one viewer account.

**Acceptance Scenarios**

1. **Given** two users with write access and one with read access, **when** the editors change different sections concurrently, **then** all three see both changes and the viewer cannot publish an edit.
2. **Given** an editor with an active session, **when** their write access is revoked, **then** subsequent edits are refused while any remaining read access still applies. If read access is also revoked, subsequent content and presence delivery stop.
3. **Given** a page with acknowledged edits, **when** all users leave and the page is later reopened, **then** those edits remain visible, including after a service restart.

### User Story 2 - See who is present (Priority: P1)

Editors and viewers can see teammates' presence and follow their activity on the page.

**Why this priority** — Teammates can coordinate their work while editing the same document.

**Independent Test** — Join a page from two member sessions and open its published view as a guest.

**Acceptance Scenarios**

1. **Given** an editor moving their cursor or selecting text, **when** a member with read access joins, **then** they see current participants and their latest shared positions and can see recent join and leave activity within the retention window.
2. **Given** a published page, **when** a guest opens it, **then** they can read the published content and see an aggregate guest-safe presence indicator. Member identities, activity history, and positions are private to authorized member sessions.

### User Story 3 - Write offline and merge on reconnect (Priority: P1)

An engineer edits a runbook offline while colleagues continue to work on it.

**Why this priority** — Field teams need to keep writing through long connectivity gaps.

**Independent Test** — Take an opened page offline, edit it, restart the client, and reconnect after a separate editor has made changes.

**Acceptance Scenarios**

1. **Given** saved offline edits and separate online changes, **when** an authorized client reconnects, **then** both sets of changes appear in the shared page and the client confirms sync.
2. **Given** an interrupted synchronization followed by a retry, **when** the same edits are submitted again, **then** they appear only once.
3. **Given** queued edits and expired credentials or revoked write access, **when** the client attempts to reconnect, **then** it keeps the pending changes locally and shows why they could not sync.

### User Story 4 - Show live references (Priority: P2)

An editor embeds a page block or issue content so readers can see the current information in context.

**Why this priority** — Teams can maintain shared information at its source.

**Independent Test** — Embed a page block and an issue, then update the sources and open the containing page under different permissions.

**Acceptance Scenarios**

1. **Given** a reader with access to the containing page and the sources, **when** a referenced source changes, **then** its current content appears in the open page and for new readers.
2. **Given** a source that the reader cannot access, a deleted reference, a cycle, or an over-depth branch, **when** the reader views the page, **then** the affected embed shows a neutral placeholder and the rest of the page renders.

### User Story 5 - Review and restore a version (Priority: P2)

An authorized editor restores a known good version of a page after an unwanted change.

**Why this priority** — Teams can recover shared documents without losing the record of what happened.

**Independent Test** — Open the version history for a page with two recorded versions and restore the older one while another editor is connected.

**Acceptance Scenarios**

1. **Given** a page with saved versions, **when** an editor selects and restores one, **then** connected readers see the restored body, the earlier history remains available, and the restore appears as a new version.
2. **Given** a restore alongside concurrent edits, **when** the edits have synchronized, **then** all participants see the same result and the editor can recover the pre-restore state from history.

### User Story 6 - Export a page to PDF (Priority: P2)

A PM exports a shared page with readable diagrams, images, and current embed content.

**Why this priority** — Teams can share or archive documents with their layout and content intact.

**Independent Test** — Export a representative page using the default layout and an enterprise layout, then compare the PDFs with the equivalent page view.

**Acceptance Scenarios**

1. **Given** a page with supported rich content, **when** an authorized user requests a PDF, **then** the resulting PDF includes formatted text, tables, diagrams, accessible images, and authorized embeds.
2. **Given** a Portal download or Vault archive request, **when** the page is rendered, **then** the output reflects the content access of the applicable published or archive context.
3. **Given** invalid template input or unavailable media, **when** export is requested, **then** the user sees a clear explanation and can obtain an export with the default layout or media placeholders as applicable.

### User Story 7 - Catch up on a limited mobile connection (Priority: P3)

A mobile client retrieves missed changes when a continuous live connection is impractical.

**Why this priority** — Users can resume reading current content over intermittent connections.

**Independent Test** — Save a mobile client's last confirmed version, make another edit, and catch up with live connectivity disabled.

**Acceptance Scenarios**

1. **Given** an authorized mobile client with a valid saved version, **when** it requests catch-up for that page, **then** it receives all changes after that version through a confirmed new version.
2. **Given** an invalid or expired version or a version from another page, **when** the client requests catch-up, **then** it receives an explicit recovery response. An authorized client can reload the current page and retain pending local edits.

### Edge Cases

- With the feature flag off, opening and editing a page follows the existing workflow. Enabling a rollout phase exposes its capability only to the enabled audience.
- A read-only member can preview an automatically saved version but is denied a restore. Verify version creation after five minutes of continuous changes and after two minutes of inactivity with pending changes.
- A mobile catch-up request without page read access returns no changes or checkpoint.
- Concurrent edits to overlapping text yield one shared result. Changes requiring manual recovery count toward the merge conflict metric.
- Local edits survive ordinary app restarts. Interrupted or repeated synchronization preserves pending edits until confirmation.
- Permission changes apply to active sessions, reconnects, catch-up, history, and document output. A shared cache or reusable artifact must preserve the reader's access boundary.
- Unavailable media or embeds degrade to placeholders. The outer document remains readable.
- If one editor disconnects unexpectedly, their presence expires and no stale cursor remains on the page.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Plane MUST let people with Grants page write access edit the same page concurrently and let people with page read access receive live content. All authorized readers MUST converge on the same page content after edits settle. (Story 1)
- **FR-002** — Plane MUST authorize the principal for the specific page at session entry and reconnect, distinguish read from write, and enforce applicable permission changes for active sessions and other feature surfaces. (Stories 1, 3–7)
- **FR-003** — Plane MUST preserve acknowledged edits across idle periods and service restarts and make them available to newly connected users. (Story 1)
- **FR-004** — Plane MUST show authorized members current participant names, avatars, and applicable cursors, selections, and viewing sections. A joining member MUST be able to see recent join and leave activity for the page. Presence MUST expire after disconnect and MUST exclude email addresses. Published views MUST expose only an aggregate presence indicator. (Story 2)
- **FR-005** — Web and supported mobile clients MUST let editors continue editing previously opened pages offline, persist pending edits per account and page, and display pending, synced, and blocked states. (Story 3)
- **FR-006** — On authorized reconnect, Plane MUST merge pending and shared edits with duplicate deliveries applied only once. Age alone MUST never prevent synchronization. Failed authorization MUST leave queued changes pending and local. (Story 3)
- **FR-007** — Editors MUST be able to insert references to a page block or issue. Displayed references MUST reflect current source content, including nested references within the supported depth. (Story 4)
- **FR-008** — Plane MUST enforce source access at every embed level for each reader or rendering context, including published views, PDF, archived output, and historical views. Stored versions MUST preserve the reference so past access does not grant later access to source content. Inaccessible, invalid, cyclic, or over-depth embeds MUST use the same neutral placeholder. (Stories 4–6)
- **FR-009** — Plane MUST record versions of changed pages periodically and when editing goes idle. Users with page read access MUST be able to browse and preview recorded versions. Users with page write access MUST be able to restore a version as a new shared change. (Story 5)
- **FR-010** — Plane MUST preserve the pre-restore state, publish restores to current participants, and reconcile concurrent editing to a single shared result. Concurrent edits outside the changed portions MUST remain intact. (Story 5)
- **FR-011** — Plane MUST generate server-rendered PDFs for authorized page readers, Portal downloads and Vault archives. Supported media and embeds MUST appear when available and authorized in the requesting context. Media retrieval MUST be limited to approved public or Plane-managed sources and MUST respect media access restrictions. (Story 6)
- **FR-012** — Enterprise workspaces MUST be able to use custom cover, header, footer, and section styling, with fields for title, date, and author. Templates MUST be restricted to approved layout and field operations within bounded execution. Invalid or over-budget templates MUST return an actionable error and permit retry with the default layout. (Story 6)
- **FR-013** — Plane MUST provide an authorized mobile catch-up path without a persistent connection. Given a valid checkpoint, it MUST return page changes strictly after it through a new checkpoint, or direct the authorized client to refresh the current page when the checkpoint cannot be used. (Story 7)
- **FR-014** — Plane MUST gate rollout behind the Live Co-edit feature flag in this order: multiplayer, awareness, offline sync, embeds, history and restore, PDF export, and mobile catch-up. When a capability is disabled, users retain their existing page workflow and the gated capability is unavailable. (Stories 1–7)

### Key Entities *(include if feature involves data)*

- **Collaborative page** — Shared current content and page identity, governed by Grants and existing publication settings.
- **Page edit** — An incremental change to a page that can be pending locally or confirmed by the service.
- **Presence** — Current participant display information and editor position, with short-lived join and leave events.
- **Embed reference** — A relationship from a containing page to a page block or issue.
- **Page version** — A saved point in the page's history that readers can preview and editors can restore.
- **Sync checkpoint** — A point in one page's change history confirmed to a mobile client.
- **Export request** — A page, an authorized rendering context, and an optional workspace layout template that together determine the rendered artifact.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Fewer than 0.1% of collaborative sessions with overlapping edits require manual recovery to resolve lost or divergent content.
- **SC-002** — More than 99.5% of offline resync attempts that reconnect with valid write access and stable connectivity preserve and confirm every pending edit, including attempts following a week offline.
- **SC-003** — The 99th-percentile access decision time when joining a live page is under 10 ms, measured from submission of the access check to the decision, excluding client network transit.
- **SC-004** — All pages in the agreed export acceptance set preserve the client view's readable text, content order, headings, lists, tables, diagrams, supported images, and authorized embed content. PDF pagination may differ.
- **SC-005** — At least 90% of design-partner editors complete a first collaborative edit and identify another participant without assistance in a moderated beta test.

## Assumptions

- Scope is collaborative page content for supported web and mobile clients. Issue fields can be displayed in embeds. Issue-field co-editing, guest editing, and end-to-end encryption are outside v1 scope.
- Grants is a dependency for page access and revocation. Portal supplies the published access context and Vault supplies the archive access context. Permission enforcement on those surfaces uses the same source access rules as page viewing.
- Active sessions honor permission changes without waiting for reconnect. Per-reader source checks, member-only presence details, and email exclusion resolve access and privacy gaps in the PRD's containing-page and broadcast descriptions.
- Recent awareness history covers join and leave events for the last five minutes. Abruptly disconnected participants expire within 30 seconds. Public guests can see a count of active viewers with no identifying details.
- Offline edits have no age cutoff. A user must regain write access before pending edits can sync. Pending edits remain associated with the originating account and page.
- Nested embeds support up to three reference hops from the containing page. The fourth hop and any branch revisiting a source show a placeholder.
- Changed pages get a version at least every five minutes of active editing and after two minutes of inactivity when changes remain unsaved to history. Restore affects the page body and leaves page permissions and publication settings in place.
- Export templates use bounded, declarative formatting with no external I/O. Template evaluation is limited to one second per export. Missing or disallowed media appears as a placeholder.
- The rollout uses the PRD's preview, Cloud beta, and self-managed 1.11 milestones as release references. Each phase is evaluated before enabling the next. The first-attempt completion threshold is a beta validation target.
