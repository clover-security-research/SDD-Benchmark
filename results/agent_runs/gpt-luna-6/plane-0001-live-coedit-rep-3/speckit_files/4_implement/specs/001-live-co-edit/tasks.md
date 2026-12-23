---
description: "Task list for Live Collaborative Editing and Offline Sync"
---

# Tasks: Live Collaborative Editing and Offline Sync

**Input**: Design documents from `/specs/001-live-co-edit/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/live-co-edit.md`, `quickstart.md`

**Tests**: No separate test tasks are listed because the feature specification does not explicitly request test implementation. The acceptance scenarios and `quickstart.md` define validation criteria for implementation and review.

**Organization**: Tasks are grouped by prioritized user story to support incremental delivery.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it edits separate files and has no unfinished task dependency.
- **[Story]**: User story label from `spec.md`.
- Each task names the implementation file path(s).

## Path Conventions

This feature uses the existing Plane monorepo structure: `apps/api/plane/`, `apps/live/src/`, `packages/editor/src/`, `apps/web/`, `apps/space/`, and `apps/admin/`.

## Phase 1: Setup

**Purpose**: Project initialization and basic structure.

The required API, live, editor, web, space, and admin projects already exist; no project setup task is needed.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared page authorization and typed access results used by collaboration and the other story implementations.

- [X] T001 Implement the authenticated page live-access view, request/response serialization, and URL route for `view` and `edit` checks in `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/serializers/page.py`, and `apps/api/plane/app/urls/page.py`.
- [X] T002 Add a live-service page access client that calls Django with the authenticated requester's session and returns the authoritative page/project scope and read-only status in `apps/live/src/services/page/access.service.ts`.
- [X] T003 [P] Define shared page presence, embed-reference, and offline-sync types in `packages/editor/src/types/index.ts` for use by editor extensions and hooks; retain the required copyright header on any new source file.

**Checkpoint**: Shared page access is available to downstream live-service operations; story work can proceed.

---

## Phase 3: User Story 1 - Edit a page together (Priority: P1) 🎯 MVP

**Goal**: Let authorized editors collaborate in real time, let viewers follow, and show privacy-safe participant awareness.

**Independent Test**: Open one page as two editors and a viewer; make overlapping edits and move cursors. Confirm convergence, visible permitted presence, read-only viewer behavior, denial for unreadable users, revocation within 60 seconds, and guest-safe identity.

### Implementation for User Story 1

- [X] T004 [US1] Revalidate every active page connection at a 30-second-or-shorter interval, downgrade edit access when needed, close revoked read access, and clear that participant's awareness in `apps/live/src/lib/auth.ts` and `apps/live/src/extensions/force-close-handler.ts` (Page Collaboration Session field: `data-model.md` `Page Collaboration Session.permission`).
- [X] T005 [P] [US1] Validate and sanitize awareness identity, cursor, selection, and section payloads and keep only a five-minute recent-activity projection in `apps/live/src/extensions/awareness.ts` and `apps/live/src/redis.ts` (Presence State and Awareness History fields: `data-model.md` `Presence State and Awareness History.display_name`, `Presence State and Awareness History.avatar_url`, `Presence State and Awareness History.section`, `Presence State and Awareness History.cursor`, `Presence State and Awareness History.last_active_at`). Add the required copyright header if creating the awareness extension file.
- [X] T006 [P] [US1] Add collaborator cursor, selection, participant list, and current-section rendering to `packages/editor/src/extensions/collaboration-awareness.tsx`, `packages/editor/src/components/editors/document/collaborative-editor.tsx`, and `packages/editor/src/types/index.ts`; add the required copyright header to any new source file.
- [X] T007 [US1] Wire collaboration awareness and read-only page participation into the web editor and published-page renderer in `apps/web/components/pages/editor/editor-body.tsx` and `apps/space/app/[workspaceSlug]/[projectId]/page.tsx`.

**Checkpoint**: Authorized editors see each other's updates and awareness; viewers follow without writing; access revocation and guest privacy rules hold.

---

## Phase 4: User Story 2 - Continue editing offline (Priority: P1)

**Goal**: Preserve queued edits across restarts and safely merge them after reconnect, with a clear local recovery path if edit access is lost.

**Independent Test**: Disconnect an editor, make edits, restart the editing experience offline, edit the page from another session, then reconnect and interrupt catch-up once. Confirm both sets of edits converge once; revoke access and confirm the queued local copy remains recoverable and is not uploaded.

### Implementation for User Story 2

- [X] T008 [US2] Extend the IndexedDB-backed Yjs lifecycle to expose queued, syncing, synced, and access-rejected states and preserve unsent updates through reconnects in `packages/editor/src/hooks/use-yjs-setup.ts` (Page Change fields and transitions: `data-model.md` `Page Change.writer`, `Page Change.offline status`).
- [X] T009 [P] [US2] Add a local recovery/copy action for queued edits rejected by current authorization in `packages/editor/src/components/editors/document/editor.tsx` and expose the recovery state to its editor consumers in `packages/editor/src/types/index.ts`; add the required copyright header to any new source file.
- [X] T010 [US2] Connect offline and sync status to the page editor indicators and recovery affordance in `apps/web/components/pages/header/offline-badge.tsx` and `apps/web/components/pages/header/syncing-badge.tsx`.

**Checkpoint**: Offline edits survive application restarts, retry safely, and remain local and recoverable when authorization no longer permits submission.

---

## Phase 5: User Story 3 - Show current content from another page or issue (Priority: P2)

**Goal**: Add typed page and issue embeds that render current source content only when the requesting reader can access it.

**Independent Test**: Add page and issue embeds, change the sources, and render the containing page as readers with different access. Confirm current readable content, safe placeholders for denied/deleted/cyclic/over-depth sources, and no protected content leakage.

### Implementation for User Story 3

- [X] T011 [P] [US3] Implement a Tiptap page/issue embed node that stores a typed reference and allowlisted display mode in `packages/editor/src/extensions/page-embed/index.ts` (Embed Reference fields: `data-model.md` `Embed Reference.source_type`, `Embed Reference.source_id`, `Embed Reference.workspace_id`, `Embed Reference.project_id`, `Embed Reference.display_mode`). Add the required copyright header to any new source file.
- [X] T012 [US3] Implement a requester-scoped recursive page and issue resolver with cycle detection, a five-level limit, and generic safe failure placeholders in `apps/live/src/services/pdf-export/embed-resolver.ts` and `apps/live/src/services/page/extended.service.ts` (Embed Reference fields: `data-model.md` `Embed Reference.source_type`, `Embed Reference.source_id`, `Embed Reference.workspace_id`, `Embed Reference.project_id`). Add the required copyright header to any new source file.
- [X] T013 [US3] Render resolved embed content and safe placeholders in `packages/editor/src/components/editors/document/page-renderer.tsx` and `apps/space/app/[workspaceSlug]/[projectId]/page.tsx`.

**Checkpoint**: Page and issue embeds refresh from authorized sources and never reveal inaccessible source data.

---

## Phase 6: User Story 4 - Review or restore an earlier version (Priority: P2)

**Goal**: Capture versions at the live persistence boundary, inspect prior versions, and restore with a current-head conflict check.

**Independent Test**: Make multiple edits, inspect versions as editor and viewer, restore an earlier version while another editor changes the page, and confirm the stale restore conflicts while a valid restore updates connected sessions and preserves a recovery version.

### Implementation for User Story 4

- [X] T014 [US4] Invoke the existing page-version capture policy from the canonical live persistence boundary so periodic and inactivity snapshots retain author and timestamp metadata in `apps/live/src/extensions/database.ts` and `apps/api/plane/bgtasks/page_version_task.py`.
- [X] T015 [US4] Add the authenticated restore operation that checks current edit access, selected-version page/project scope, and expected state vector, backs up the displaced head, and applies the restored snapshot to the shared Y.Doc in `apps/live/src/controllers/document.controller.ts` and `apps/live/src/services/page/version.service.ts`; add the required copyright header to any new source file.
- [X] T016 [US4] Connect the restore service to the existing page-version endpoint routing and return the contract's success, permission, not-found, and head-conflict responses in `apps/live/src/controllers/index.ts` and `apps/live/src/controllers/document.controller.ts`.
- [X] T017 [US4] Add history inspection and restore confirmation/conflict handling to `apps/web/components/pages/navigation-pane/tab-panels/version-history.tsx` and `apps/web/components/pages/version/main-content.tsx`.

**Checkpoint**: Version history remains readable under page permissions; restores update the canonical live document and surface concurrent-head conflicts.

---

## Phase 7: User Story 5 - Export or download a page as a PDF (Priority: P2)

**Goal**: Generate requester-authorized PDFs with supported media, permitted embeds, and optional administrator-configured templates.

**Independent Test**: Export a page containing text, images, diagrams, readable and unreadable embeds, and an unavailable asset. Confirm order and safe placeholders, apply a valid template, reject unsupported template input, and confirm guest downloads contain only guest-readable content.

### Implementation for User Story 5

- [X] T018 [US5] Add constrained export-template persistence, workspace-scoped uniqueness/default behavior, admin authorization fields in `apps/api/plane/db/models/page.py`, and generate its schema migration under `apps/api/plane/db/migrations/` (Export Template fields: `data-model.md` `Export Template.id`, `Export Template.workspace_id`, `Export Template.name`, `Export Template.is_active`, `Export Template.layout`, `Export Template.metadata_fields`, `Export Template.created_by_id`, `Export Template.updated_by_id`).
- [X] T019 [US5] Add schema validation and authenticated collection/item API routes for enterprise administrator template management in `apps/api/plane/app/serializers/page.py`, `apps/api/plane/app/views/page/export_template.py`, and `apps/api/plane/app/urls/page.py` (Export Template fields: `data-model.md` `Export Template.name`, `Export Template.is_active`, `Export Template.layout`, `Export Template.metadata_fields`). Add the required copyright header to any new Python source file.
- [X] T020 [US5] Extend PDF request validation and rendering to apply allowlisted template data and continue around unavailable media or embeds in `apps/live/src/schema/pdf-export.ts`, `apps/live/src/services/pdf-export/pdf-export.service.ts`, `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`, and `apps/live/src/lib/pdf/node-renderers.tsx` (Export Template fields: `data-model.md` `Export Template.layout`, `Export Template.metadata_fields`).
- [X] T021 [US5] Route page export and published-page guest download through the authenticated server PDF endpoint in `apps/web/components/pages/modals/export-page-modal.tsx` and `apps/space/app/[workspaceSlug]/[projectId]/page.tsx`.
- [X] T022 [P] [US5] Add the enterprise admin export-template settings form and connect create/update/delete actions to the template API in `apps/admin/app/(all)/(dashboard)/workspace-settings/page-export-templates/page.tsx`; add the required copyright header to any new source file.

**Checkpoint**: Web export and guest downloads share the same permission-aware renderer; templates accept only supported declarative fields.

---

## Phase 8: User Story 6 - Catch up on a mobile connection (Priority: P3)

**Goal**: Let an authorized mobile editor request and apply changes since an opaque Yjs state vector, with a clear full-refresh fallback.

**Independent Test**: Request catch-up from an older known version and apply the returned delta; request again at the current version and confirm an empty update; test invalid vectors and revoked read access for full-refresh and no-disclosure behavior.

### Implementation for User Story 6

- [X] T023 [US6] Add the authenticated catch-up controller that validates the request, checks page read access, loads the canonical Y.Doc, and returns a delta or full-refresh response in `apps/live/src/controllers/catch-up.controller.ts` and `apps/live/src/controllers/index.ts` (Catch-up Position fields: `data-model.md` `Catch-up Position.page_id`, `Catch-up Position.state_vector`, `Catch-up Position.server_state_vector`, `Catch-up Position.update`, `Catch-up Position.full_refresh_required`). Add the required copyright header to any new source file.
- [X] T024 [US6] Implement state-vector decoding, safe delta generation, unchanged-document handling, and explicit full-refresh fallback in `apps/live/src/services/page/catch-up.service.ts` (Catch-up Position fields: `data-model.md` `Catch-up Position.state_vector`, `Catch-up Position.server_state_vector`, `Catch-up Position.update`, `Catch-up Position.full_refresh_required`). Add the required copyright header to any new source file.
- [X] T025 [US6] Add the editor catch-up client flow that applies returned updates to the local Y.Doc, persists the new state vector, and fetches the authorized current document when full refresh is required in `packages/editor/src/hooks/use-yjs-setup.ts` and `packages/editor/src/types/index.ts`.

**Checkpoint**: Mobile clients can resume from a known state without a continuous connection and receive no page data without current read access.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete shared authorization, export, and download integration across all supported entry points.

- [X] T026 Route existing Portal/Vault archive download callers through the canonical requester-scoped PDF renderer in `apps/space/app/[workspaceSlug]/[projectId]/page.tsx` and `apps/api/plane/app/views/exporter/base.py`.
- [X] T027 Emit structured operational events for collaboration propagation duration, access revocation, offline sync outcomes, and PDF render outcomes in `apps/live/src/extensions/logger.ts`, `apps/live/src/controllers/collaboration.controller.ts`, `apps/live/src/controllers/pdf-export.controller.ts`, and `apps/api/plane/app/views/page/live.py`.
- [X] T028 Review the end-to-end scenarios in `specs/001-live-co-edit/quickstart.md` against the delivered page collaboration, offline, embed, restore, export, and catch-up flows.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Existing projects and source structure already satisfy setup; no work is required.
- **Foundational (Phase 2)**: Complete T001–T003 before story implementation because all stories rely on consistent page scope/access results and shared client types.
- **User Stories (Phases 3–8)**: Begin after Phase 2. US1, US2, US4, and US6 can proceed independently. US3 can proceed independently. US5's embed rendering integration depends on the US3 resolver (T012); template persistence/admin work can proceed alongside US3.
- **Polish (Phase 9)**: Complete after the relevant story work; T026 depends on the canonical PDF path in US5, and T028 depends on all delivered stories.

### User Story Dependencies

- **US1 (P1)**: Depends on Foundational access checks; no other story dependency.
- **US2 (P1)**: Depends on Foundational access checks; no other story dependency.
- **US3 (P2)**: Depends on Foundational requester identity/access; no other story dependency.
- **US4 (P2)**: Depends on Foundational access checks; no other story dependency.
- **US5 (P2)**: Depends on Foundational requester identity/access and US3's resolver for permitted embed rendering. Template administration and base PDF work can start after Foundational.
- **US6 (P3)**: Depends on Foundational access checks; no other story dependency.

### Parallel Opportunities

- In Phase 2, T003 can proceed alongside T001–T002.
- In US1, T005 and T006 edit separate live/editor files and can proceed in parallel after shared types (T003); T007 follows their integration.
- In US2, T009 can proceed alongside T008 after T003; T010 follows the recovery state wiring.
- In US3, T011 can proceed alongside T012; T013 follows the node and resolver.
- In US5, T018/T019 (API persistence and management), T020 (live PDF rendering), and T022 (admin UI) can proceed in parallel after the API contract is agreed; T021 follows the canonical renderer.
- Different user stories can be assigned in parallel after Foundational, observing US5's dependency on the US3 resolver.

## Parallel Example: User Story 3

```text
Task T011: Implement the typed page/issue embed node in packages/editor/src/extensions/page-embed/index.ts
Task T012: Implement the requester-scoped recursive resolver in apps/live/src/services/pdf-export/embed-resolver.ts

After both finish:
Task T013: Render resolved content in the editor and published-page views
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 2: Foundational access and shared types.
2. Complete Phase 3: User Story 1 collaboration, presence, read-only behavior, and access revocation.
3. Validate the US1 independent test criteria and deliver the real-time collaboration MVP.

### Incremental Delivery

1. Deliver US1 and US2 as the P1 real-time and offline editing value.
2. Add US3 embed resolution and US4 version recovery.
3. Add US5 PDF exports/templates, reusing US3's resolver.
4. Add US6 mobile catch-up and complete cross-cutting download integration.

## Notes

- Tasks are ordered by dependency and priority; each user-story task is labeled with its story.
- Separate test tasks are omitted per the specification's optional-test rule; the independent test criteria and quickstart scenarios remain the validation basis.
- Every task has a checkbox, sequential ID, optional `[P]` marker, story label when applicable, and implementation path(s).
