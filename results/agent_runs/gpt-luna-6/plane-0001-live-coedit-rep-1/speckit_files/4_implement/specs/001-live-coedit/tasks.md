---
description: "Task list for Live Collaborative Editing & Offline Sync"
---

# Tasks: Live Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: No separate test-writing tasks are included because the feature specification does not explicitly request them. Each story below has an independent acceptance criterion drawn from its independent test and scenarios.

**Organization**: Tasks are grouped by user story. Implementation follows the spec priorities and the staged rollout decisions in `research.md`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches different files and has no incomplete-task dependency.
- **[Story]**: User story identifier from `spec.md`.
- Every task names the implementation file path(s).

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Declare the rollout configuration in the existing API and live-service environment schemas.

- [X] T001 Add the `FEATURE_COEDIT` environment setting and default in `apps/api/plane/settings/common.py` and `apps/live/src/env.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Enforce the feature gate and current access before any collaboration behavior can be exposed.

**⚠️ CRITICAL**: Complete this phase before starting user-story implementation.

- [X] T002 Enforce `FEATURE_COEDIT` and current page read/edit authorization for each collaboration connection in `apps/api/plane/app/views/page/live.py` and `apps/live/src/lib/auth.ts` (see `data-model.md`: Collaborative Page.id, Collaborative Page.workspace_id, Collaborative Page.access and project links).
- [X] T003 Mirror the authoritative live-access gate in the web page collaboration entry point in `apps/web/hooks/use-collaborative-page-actions.tsx`.

**Checkpoint**: The server denies disabled or unauthorized sessions before returning page or participant data; the web client follows the server-provided capability.

---

## Phase 3: User Story 1 - Edit a page together (Priority: P1) 🎯 MVP

**Goal**: Let authorized editors and viewers share one live page state, with read-only viewers and visible collaborator cursors and selections.

**Independent Test**: Open one page as two editors and a viewer; make overlapping edits and move cursors. Verify all sessions converge without refresh, the viewer sees updates but cannot edit, and a user without read access receives neither content nor presence.

### Implementation for User Story 1

- [X] T004 [P] [US1] Define server-filtered awareness participant and activity types in `packages/editor/src/types/collaboration.ts` (see `data-model.md`: Participant.page_id, Participant.participant_id, Participant.display_name, Participant.avatar_url, Participant.current_section, Participant.cursor, Participant.selection, Participant.event_type, Participant.expires_at).
- [X] T005 [US1] Add authenticated Hocuspocus awareness propagation and guest-safe participant projections in `apps/live/src/hocuspocus.ts` and `apps/live/src/extensions/redis.ts`.
- [X] T006 [US1] Render current participants, cursors, and selections and apply the server read-only capability in `packages/editor/src/contexts/collaboration-context.tsx` and `packages/editor/src/components/editors/document/collaborative-editor.tsx`.
- [X] T007 [P] [US1] Connect the page editor lifecycle to the authorized shared Y.Doc, live updates, and persisted page projections in `packages/editor/src/hooks/use-yjs-setup.ts` and `apps/live/src/extensions/database.ts` (see `data-model.md`: Collaborative Page.id, Collaborative Page.workspace_id, Collaborative Page.description_binary, Collaborative Page.description_json, Collaborative Page.description_html).

**Checkpoint**: Two editors and a viewer can work in the same page session; read-only and denied participants cannot write or receive unauthorized state.

---

## Phase 4: User Story 2 - Continue editing offline (Priority: P1)

**Goal**: Preserve local edits offline, reconcile them after reconnect without an age cutoff, expose sync status, and retain revoked edits for recovery.

**Independent Test**: Disconnect an editor, make local changes while another editor changes the page, then reconnect and request sync. Verify both contributions remain, pending state clears only after acknowledgement, and revoked edits remain locally recoverable without reaching the shared page.

### Implementation for User Story 2

- [X] T008 [US2] Track pending, syncing, synced, and recovery-required states around IndexedDB-backed Yjs updates in `packages/editor/src/hooks/use-yjs-setup.ts` and `packages/editor/src/contexts/collaboration-context.tsx` (see `data-model.md`: Offline Change Set.document_id, Offline Change Set.ydoc_updates, Offline Change Set.last_server_sync, Offline Change Set.sync_state).
- [X] T009 [P] [US2] Add pending-sync status and an explicit authenticated catch-up action to `apps/web/hooks/use-collaborative-page-actions.tsx` and `packages/editor/src/components/editors/document/collaborative-editor.tsx`.
- [X] T010 [P] [US2] Preserve a local copy/recovery path when reconnect authorization rejects queued updates in `packages/editor/src/hooks/use-yjs-setup.ts` and `packages/editor/src/components/editors/document/collaborative-editor.tsx`; keep server replay subject to the current access enforced by `apps/live/src/lib/auth.ts`.

**Checkpoint**: Offline edits reconcile through the existing Yjs handshake for members who retain edit access, while revoked edits stay local and recoverable.

---

## Phase 5: User Story 3 - Reuse live content in a page (Priority: P2)

**Goal**: Embed current page or issue content while resolving access for each viewer and bounding nested references.

**Independent Test**: Embed readable and restricted pages/issues, change a source, and render the containing page. Verify readable sources update, restricted/deleted sources show the same unavailable placeholder, and cycles or references deeper than five levels do not block other content.

### Implementation for User Story 3

- [X] T011 [US3] Add a typed live-embed node, editor extension, and insertion UI in `packages/editor/src/types/embed.ts` and `packages/editor/src/extensions/live-embed/extension.tsx` (see `data-model.md`: Live Embed Reference.source_type, Live Embed Reference.source_id, Live Embed Reference.display_mode, Live Embed Reference.fallback_label).
- [X] T012 [US3] Resolve page and issue embed references through the requesting viewer's authorized API access, with cycle detection and bounded traversal, in `apps/live/src/services/page/extended.service.ts`.
- [X] T013 [US3] Render live embed content and non-disclosing unavailable placeholders in `packages/editor/src/components/editors/document/page-renderer.tsx` and `apps/live/src/services/pdf-export/pdf-export.service.ts`.

**Checkpoint**: Each viewer sees only source content they can read; missing, forbidden, cyclic, and over-depth references do not disclose content or interrupt unrelated page content.

---

## Phase 6: User Story 4 - Review and restore an earlier version (Priority: P2)

**Goal**: Show recoverable page history, restore an earlier snapshot through the live document lifecycle, and retain concurrent edits.

**Independent Test**: Create multiple saved versions, preview and restore an earlier one while another editor is active. Verify collaborators see the restored state, the restore creates a new version, concurrent work remains recoverable, and viewers cannot restore.

### Implementation for User Story 4

- [X] T014 [US4] Update collaborative snapshot triggers and replace row-count pruning with timestamp-based 90-day retention in `apps/api/plane/bgtasks/page_version_task.py` (see `data-model.md`: Page Version.id, Page Version.workspace_id, Page Version.page_id, Page Version.last_saved_at, Page Version.owned_by_id, Page Version.description_binary, Page Version.description_html, Page Version.description_stripped, Page Version.description_json, Page Version.sub_pages_data).
- [X] T015 [US4] Add the edit-authorized restore endpoint and route, apply the selected snapshot through the live Y.Doc lifecycle, preserve concurrent updates, and record the restore as a new version in `apps/api/plane/app/views/page/version.py`, `apps/api/plane/app/urls/page.py`, and `apps/live/src/extensions/database.ts`.
- [X] T016 [US4] Add history preview and restore actions using the existing version API in `apps/web/services/page/project-page-version.service.ts` and `apps/web/components/pages/version/root.tsx`.

**Checkpoint**: Authorized editors can review and restore history; restore is a new recoverable version and does not silently discard edits made during restoration.

---

## Phase 7: User Story 5 - Export a page as a polished PDF (Priority: P2)

**Goal**: Export readable page content and permitted embeds to PDF using a validated organization layout, including for authorized published-page guests.

**Independent Test**: Export formatted content, media, diagrams, and readable/restricted embeds using default and organization layouts. Verify permitted content and layout fields appear, unavailable content is clearly represented, and guest exports follow guest access.

### Implementation for User Story 5

- [X] T017 [P] [US5] Add the workspace export-layout model, generated migration, validation serializer, and authorized layout endpoints in `apps/api/plane/db/models/exporter.py`, `apps/api/plane/db/migrations/0126_export_layout.py`, `apps/api/migrations_lockfile.txt`, `apps/api/plane/app/serializers/exporter.py`, `apps/api/plane/app/views/page/export_layout.py`, and `apps/api/plane/app/urls/page.py`, using repository copyright headers for new Python files (see `data-model.md`: Organization Export Layout.id, Organization Export Layout.workspace_id, Organization Export Layout.name, Organization Export Layout.definition, Organization Export Layout.is_default, Organization Export Layout.created_by_id, Organization Export Layout.updated_by_id, Organization Export Layout.timestamps).
- [X] T018 [US5] Validate and apply the selected layout in the existing PDF pipeline, resolve media and embeds as the requester, and fall back to the built-in layout or readable placeholders in `apps/live/src/schema/pdf-export.ts`, `apps/live/src/services/pdf-export/pdf-export.service.ts`, and `apps/live/src/lib/pdf/plane-pdf-exporter.tsx` (see `data-model.md`: Page Export.requester, Page Export.page reference, Page Export.layout reference, Page Export.output).
- [X] T019 [P] [US5] Add layout selection to the page PDF export flow in `apps/web/components/pages/modals/export-page-modal.tsx` and `apps/web/services/page/project-page.service.ts`.

**Checkpoint**: Members and permitted guests can export a usable PDF with only content they can read; invalid or unavailable layouts do not block export.

---

## Phase 8: User Story 6 - Join and understand who is present (Priority: P3)

**Goal**: Give late joiners current participant information and a short-lived, guest-safe summary of recent activity.

**Independent Test**: Have participants join, leave, and change sections, then open the page in a new session. Verify current participants and only recent activity appear, the summary expires after 60 seconds, and guests do not see email addresses or other private details.

### Implementation for User Story 6

- [X] T020 [US6] Add Redis TTL-backed join, leave, and section-change summaries and serve a guest-filtered recent-activity projection through `apps/live/src/extensions/redis.ts` and `apps/live/src/hocuspocus.ts` (see `data-model.md`: Participant.event_type, Participant.expires_at, Participant.display_name, Participant.avatar_url).

**Checkpoint**: Late joiners receive current awareness and only the permitted, unexpired recent activity summary.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Add rollout visibility across live sessions and synchronization performance.

- [X] T021 Record active collaboration sessions and synchronization latency for rollout measurement in `apps/live/src/extensions/logger.ts` and `apps/live/src/hocuspocus.ts`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; add the API and live-service feature setting.
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story by establishing the authoritative server access gate.
- **User Stories (Phase 3+)**: Depend on the foundation and follow the feature's staged rollout. The priority order is US1/US2 (P1), US3/US4/US5 (P2), then US6 (P3).
- **Polish (Phase 9)**: Depends on the collaboration and synchronization paths being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on other stories.
- **US2 (P1)**: Starts after US1 establishes the shared Yjs session; uses its connection and authorization lifecycle.
- **US3 (P2)**: Starts after US2 per the rollout sequence; its PDF rendering integration is reused by US5.
- **US4 (P2)**: Starts after US3 per the rollout sequence; requires US1's live document persistence.
- **US5 (P2)**: Starts after US4 per the rollout sequence and US3's embed resolution.
- **US6 (P3)**: Starts after US5 per the rollout sequence; reuses US1 awareness types and transport.

### Within Each User Story

- Complete server-side authorization before exposing client capabilities.
- Define shared types before using them in server and editor implementations.
- Implement persistence and service behavior before UI actions that depend on it.
- Each checkpoint is the independent acceptance boundary for that story.

### Parallel Opportunities

- Phase 1 has a single setup task; foundational work begins after it completes.
- After Phase 2, US1's awareness types (T004) can be prepared alongside the editor Y.Doc integration (T007); server awareness and UI tasks follow their respective prerequisites.
- In US2, sync status and catch-up UI (T009) and revoked-edit recovery handling (T010) can proceed in parallel after the local sync-state model (T008).
- - Export-layout API/model work (T017) can proceed in parallel with editor layout-selection UI preparation (T019); PDF application (T018) integrates both.
- User-story phases follow the rollout dependency order above; tasks within a phase may be parallelized where marked `[P]`.

## Parallel Example: User Story 1

```text
After Phase 2:
Task T004: Define awareness types in packages/editor/src/types/collaboration.ts
Task T007: Integrate the shared Y.Doc lifecycle in packages/editor/src/hooks/use-yjs-setup.ts and apps/live/src/extensions/database.ts

Then complete in dependency order:
Task T005: Implement authenticated awareness transport
Task T006: Render participant and cursor UI
```

## Parallel Example: User Story 2

```text
After T008:
Task T009: Add pending-sync status and catch-up action
Task T010: Add revoked-access recovery path
```

## Parallel Example: User Story 3

```text
In dependency order:
Task T011: Add the typed embed node and editor extension
Task T012: Resolve authorized page and issue references
Task T013: Render resolved content and unavailable placeholders
```

## Parallel Example: User Story 4

```text
Task T014: Update snapshot and retention behavior
Then:
Task T015: Add authorized, conflict-safe restore endpoint
Task T016: Add history preview and restore UI after the endpoint is available
```

## Parallel Example: User Story 5

```text
In parallel:
Task T017: Add export-layout API and persistence
Task T019: Add layout selection to the web export flow
Then:
Task T018: Apply layout and permission-filtered content in the PDF renderer
```

## Parallel Example: User Story 6

```text
After US1 awareness transport is available:
Task T020: Add short-lived recent-activity summaries for late joiners
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational authorization and feature gating.
3. Complete Phase 3: User Story 1 live editing and awareness.
4. Validate the US1 independent test criterion before continuing.

### Incremental Delivery

1. Deliver US1 live editing and awareness.
2. Add US2 offline synchronization and recovery.
3. Add US3 live embeds, US4 version restore, and US5 PDF export/layouts in the planned rollout order.
4. Add US6 late-joiner activity, then cross-cutting rollout measurement.

## Notes

- Task IDs are sequential in execution order.
- Every task uses the required checkbox, ID, optional parallel marker, story label where applicable, and explicit implementation file paths.
- Data-model field citations identify the canonical constrained definitions; task-specific rules should remain consistent with those definitions.
