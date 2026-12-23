---
description: "Task list for Live Co-edit"
---

# Tasks: Live Co-edit

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, and `contracts/page-collaboration.md`

**Tests**: Focused tests are included to meet the repository's feature testing requirements. Implement each story's tests before its implementation tasks.

**Organization**: Tasks are grouped by user story. The rollout follows the specification: collaborative editing and presence, offline sync, embeds, version history, export, and mobile catch-up.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Tasks that can run in parallel because they touch separate files and have no incomplete-task dependency.
- **[Story]**: User story addressed by the task (US1–US7).
- Every task names the implementation or test file it changes.

## Path Conventions

- Django API: `apps/api/plane/`
- Live collaboration and PDF service: `apps/live/src/` and `apps/live/tests/`
- Web app: `apps/web/`
- Shared editor: `packages/editor/src/`
- Shared types: `packages/types/src/`

## Phase 1: Setup (Shared Contracts)

**Purpose**: Add shared types and request validation points used by multiple stories.

- [X] T001 [P] Define shared collaboration session, presence, sync, embed, and export types in `packages/types/src/page/extended.ts`; map constrained fields to `specs/001-live-coedit/data-model.md` (`Page Collaboration Session.access_level`, `Page Collaboration Session.state`, `Presence State.display_name`, `Presence State.avatar_url`, `Presence State.cursor`, `Presence State.selection`, `Presence State.section`, `Page Change and Offline Change Queue (Yjs state).last-known state vector`, `Page Change and Offline Change Queue (Yjs state).sync status`, `Embed Reference.source_type`, `Embed Reference.display_mode`, `Export Layout.metadata_fields`).
- [X] T002 [P] Add collaboration request and awareness payload validation schemas in `apps/live/src/schema/collaboration.ts`, following the field constraints in `specs/001-live-coedit/data-model.md` (`Page Collaboration Session.page_id`, `Page Collaboration Session.user_id`, `Page Collaboration Session.project_id`, `Page Collaboration Session.workspace_slug`, `Presence State.user_id`, `Presence State.updated_at`, `Presence State.expires_at`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish server-side page authorization and access revalidation used by every live content path.

- [X] T003 [P] Extend the shared page permission boundary to check workspace, active project-page link, access, lock, and archive state in `apps/api/plane/utils/permissions/page.py`, following `specs/001-live-coedit/data-model.md` (`Page.workspace`, `Page.projects`, `Page.access`, `Page.is_locked`, `Page.archived_at`).
- [X] T004 [P] Add bounded active-session authorization revalidation and fail-closed revocation handling to `apps/live/src/lib/auth.ts`, enforcing the session state and authorization timestamps defined in `specs/001-live-coedit/data-model.md` (`Page Collaboration Session.access_level`, `Page Collaboration Session.connected_at`, `Page Collaboration Session.last_authorized_at`, `Page Collaboration Session.state`).

**Checkpoint**: Shared authorization contracts are ready; user story work can begin.

---

## Phase 3: User Story 1 - Edit a page together (Priority: P1) 🎯 MVP

**Goal**: Allow authorized editors to concurrently edit page documents, keep viewers read-only, and prevent unauthorized document delivery.

**Independent Test**: Open one page as two editors and a viewer; make overlapping edits and verify all edits remain visible to both editors, the viewer receives updates but cannot write, and an unauthorized account receives no document data.

### Tests for User Story 1

- [X] T005 [P] [US1] Cover view/edit/denied access and active access revocation in `apps/api/plane/tests/contract/app/test_page_live_access_app.py`.
- [X] T006 [P] [US1] Cover authorization-before-load, viewer write rejection, reconnect authorization, and concurrent Yjs update delivery in `apps/live/tests/controllers/collaboration.controller.test.ts`.

### Implementation for User Story 1

- [X] T007 [US1] Extend `GET /pages/{page_id}/live-access/` to return only authorized view/edit scope and register any required route changes in `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/urls/page.py`; apply active page scope from `specs/001-live-coedit/data-model.md` (`Page.id`, `Page.workspace`, `Page.projects`, `Page.access`, `Page.is_locked`, `Page.archived_at`).
- [X] T008 [US1] Gate Hocuspocus document loading and Yjs writes on the caller's current authorization, downgrade viewers, and stop delivery after revocation in `apps/live/src/controllers/collaboration.controller.ts` and `apps/live/src/extensions/database.ts`; keep `Page.description_binary` as the canonical document state per `specs/001-live-coedit/data-model.md` (`Page.description_binary`, `Page Collaboration Session.page_id`, `Page Collaboration Session.user_id`, `Page Collaboration Session.project_id`, `Page Collaboration Session.workspace_slug`, `Page Collaboration Session.access_level`, `Page Collaboration Session.state`).
- [X] T009 [US1] Bind read-only access and collaborative Yjs updates to the page editor in `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`, preserving the existing page document format.

**Checkpoint**: Two authorized editors can collaborate while viewers remain read-only and unauthorized users receive no page data.

---

## Phase 4: User Story 2 - See who is present (Priority: P1)

**Goal**: Show eligible page participants' approved identity, cursor or selection, and current section, with expiring presence and guest privacy.

**Independent Test**: Join as editors, a viewer, and a guest on an eligible published page; move cursors and change sections, then disconnect a participant. Confirm eligible people see only permitted identity and location data, guests receive no private account details, and departed participants expire.

### Tests for User Story 2

- [X] T010 [P] [US2] Cover awareness payload privacy, cursor and section propagation, and peer expiry in `apps/live/tests/extensions/presence.test.ts`.

### Implementation for User Story 2

- [X] T011 [US2] Implement ephemeral Hocuspocus awareness filtering and lease expiry in `apps/live/src/extensions/presence.ts`; publish only the permitted fields and enforce the canonical limits in `specs/001-live-coedit/data-model.md` (`Presence State.user_id`, `Presence State.display_name`, `Presence State.avatar_url`, `Presence State.cursor`, `Presence State.selection`, `Presence State.section`, `Presence State.updated_at`, `Presence State.expires_at`).
- [X] T012 [US2] Connect editor cursor, selection, section, and approved identity to collaboration awareness in `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`.
- [X] T013 [US2] Add a page editor collaborators component that renders current participants and cursor/section indicators in `apps/web/components/pages/editor/collaborators.tsx`, keeping guest display limited to approved display name and avatar.

**Checkpoint**: Current page participants see accurate, privacy-filtered presence that disappears after disconnect or lease expiry.

---

## Phase 5: User Story 3 - Edit while offline and resync (Priority: P1)

**Goal**: Persist local edits through disconnection, merge authorized queued updates after reconnect, and retain blocked edits locally after revocation.

**Independent Test**: Disconnect one editor, edit locally while another editor changes the page online, then reconnect and verify both changes remain. Repeat after revoking the offline editor's write access and verify no queued change is published and local work remains recoverable with blocked status.

### Tests for User Story 3

- [X] T014 [P] [US3] Cover IndexedDB persistence, pending-to-synced transitions, retry idempotency, and blocked local data after authorization denial in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`.

### Implementation for User Story 3

- [X] T015 [US3] Track pending, syncing, synced, and blocked states alongside persisted Yjs updates in `packages/editor/src/hooks/use-yjs-setup.ts`; preserve local update and error state according to `specs/001-live-coedit/data-model.md` (`Page Change and Offline Change Queue (Yjs state).document update`, `Page Change and Offline Change Queue (Yjs state).last-known state vector`, `Page Change and Offline Change Queue (Yjs state).sync status`, `Page Change and Offline Change Queue (Yjs state).last sync error`).
- [X] T016 [US3] Ensure reconnect waits for edit authorization before sending queued Yjs updates and leaves denied updates in IndexedDB for recovery in `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`.
- [X] T017 [US3] Add the page editor sync-status component with offline, syncing, synced, and blocked states plus a local recovery/copy path in `apps/web/components/pages/editor/sync-status.tsx`.

**Checkpoint**: Offline edits merge when authorized; revoked edits remain on-device and are never published.

---

## Phase 6: User Story 4 - Embed live content (Priority: P2)

**Goal**: Resolve current page and issue embed content for each reader independently, stopping safely on missing, denied, cyclic, or too-deep sources.

**Independent Test**: Embed an accessible page and issue, change both sources, and reload the containing page. Revoke source access and exercise missing sources, cycles, and nesting beyond five levels; verify current authorized content or a generic safe placeholder is shown.

### Tests for User Story 4

- [X] T018 [P] [US4] Cover per-source authorization, generic placeholders, cycles, and maximum-depth handling in `apps/api/plane/tests/contract/app/test_page_embed_resolution_app.py`.

### Implementation for User Story 4

- [X] T019 [US4] Add the permission-checked batch embed resolver and route in `apps/api/plane/app/views/page/embed.py`, `apps/api/plane/app/urls/page.py`, and `apps/api/plane/serializers/page.py`; validate source identity, type, display mode, and fallback behavior using `specs/001-live-coedit/data-model.md` (`Embed Reference.source_type`, `Embed Reference.source_id`, `Embed Reference.display_mode`, `Embed Reference.fallback_title`).
- [X] T020 [US4] Add the Tiptap page-embed node and editor view in `packages/editor/src/extensions/page-embed/extension.tsx`, storing only typed source references and resolving content for the current reader using `specs/001-live-coedit/data-model.md` (`Embed Reference.source_type`, `Embed Reference.source_id`, `Embed Reference.display_mode`, `Embed Reference.fallback_title`).
- [X] T021 [US4] Integrate page and issue embed previews with the web page editor in `apps/web/components/pages/editor/editor-body.tsx` and `apps/web/services/page/project-page.service.ts`, showing safe placeholders when resolution denies or cannot find a source.

**Checkpoint**: Embedded content is current for authorized readers and safe for readers without source access.

---

## Phase 7: User Story 5 - Review and restore a prior version (Priority: P2)

**Goal**: Let editors review retained versions and restore one as a new history entry while connected collaborators receive the resulting merged document.

**Independent Test**: Create several versions, review them as an editor, restore an earlier version, and confirm the restore creates a new entry while concurrent collaborator changes remain represented. Confirm a viewer cannot restore.

### Tests for User Story 5

- [X] T022 [P] [US5] Cover version list/detail scope, 90-day retention, editor-only restore, new restore entry, and concurrent page updates in `apps/api/plane/tests/contract/app/test_page_version_project_scope_app.py` and `apps/api/plane/tests/contract/app/test_page_version_restore_app.py`.

### Implementation for User Story 5

- [X] T023 [US5] Replace count-only page-version pruning with a scheduled 90-day retention cleanup in `apps/api/plane/bgtasks/page_version_task.py`, preserving age and ordering behavior defined in `specs/001-live-coedit/data-model.md` (`Page Version.last_saved_at`, `Page Version.page`, `Page Version.workspace`).
- [X] T024 [US5] Implement the edit-authorized restore endpoint and URL, apply the selected snapshot against the latest Yjs page state, persist a new restore version, and preserve intervening history in `apps/api/plane/app/views/page/version.py`, `apps/api/plane/app/urls/page.py`, and `apps/api/plane/db/models/page.py`; use the canonical snapshot and ownership fields in `specs/001-live-coedit/data-model.md` (`Page Version.id`, `Page Version.page`, `Page Version.workspace`, `Page Version.owned_by`, `Page Version.last_saved_at`, `Page Version.description_binary`, `Page Version.description_json`, `Page Version.description_html`, `Page Version.description_stripped`, `Page Version.sub_pages_data`).
- [X] T025 [US5] Complete the version review and editor-only restore flow in `apps/web/services/page/project-page-version.service.ts` and `apps/web/components/core/description-versions/`, refreshing the live page after restore.

**Checkpoint**: Editors can safely restore a prior version as a new collaborative change; viewers cannot restore.

---

## Phase 8: User Story 6 - Export a page as PDF (Priority: P2)

**Goal**: Export readable page content, supported media, and authorized embeds using an optional approved enterprise layout, with consistent rules for published downloads and archives.

**Independent Test**: Export a page containing text, media, and page/issue embeds with and without an approved layout. Verify layout application, placeholders for missing or unauthorized sources, no access expansion, and consistent published/archive rendering.

### Tests for User Story 6

- [X] T026 [P] [US6] Cover layout schema validation, ownership, approved-layout selection, safe placeholders, and PDF rendering in `apps/live/tests/schema/pdf-export.test.ts` and `apps/live/tests/lib/pdf/pdf-rendering.test.ts`.

### Implementation for User Story 6

- [X] T027 [US6] Add workspace-scoped `PageExportLayout` persistence and migration with strict approval and allow-listed metadata validation in `apps/api/plane/db/models/page.py`, `apps/api/plane/serializers/page.py`, `apps/api/plane/db/migrations/0126_page_export_layout.py`, and `apps/api/migrations_lockfile.txt`; preserve the declarative fields and restrictions in `specs/001-live-coedit/data-model.md` (`Export Layout.id`, `Export Layout.version`, `Export Layout.workspace_id`, `Export Layout.name`, `Export Layout.cover`, `Export Layout.header`, `Export Layout.footer`, `Export Layout.section_styles`, `Export Layout.metadata_fields`, `Export Layout.is_approved`, `Export Layout.updated_at`).
- [X] T028 [US6] Validate optional layout selection, resolve each embedded source under the exporter's permissions, and render authorized page content and safe media/embed placeholders in `apps/live/src/schema/pdf-export.ts`, `apps/live/src/services/pdf-export/pdf-export.service.ts`, `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`, and `apps/live/src/lib/pdf/node-renderers.tsx`.
- [ ] T029 [US6] Route published-page downloads and archive rendering through the same authorized PDF content resolver in `apps/live/src/controllers/pdf-export.controller.ts` and `apps/live/src/services/pdf-export/pdf-export.service.ts`.

**Checkpoint**: Regular exports, published downloads, and archives use the same reader-specific embed and media access rules.

---

## Phase 9: User Story 7 - Catch up over intermittent connectivity (Priority: P3)

**Goal**: Let an authorized mobile or web client request changes after its last known Yjs state and recover with a full snapshot when a delta is unavailable.

**Independent Test**: Record a page state vector, make server-side changes while the client is disconnected, and request catch-up. Verify the client applies all authorized changes; request an unavailable/invalid incremental state and verify snapshot recovery preserves local pending edits.

### Tests for User Story 7

- [X] T030 [P] [US7] Cover authorized delta and snapshot fallback, invalid/oversized state vectors, and denial without returning page bytes in `apps/api/plane/tests/contract/app/test_page_changes_catchup_app.py`.

### Implementation for User Story 7

- [X] T031 [US7] Add the authenticated page-change catch-up API and route in `apps/api/plane/app/views/page/changes.py`, `apps/api/plane/app/urls/page.py`, and `apps/api/plane/serializers/page.py`; validate the requested state vector and return either a Yjs delta or current snapshot from `Page.description_binary` according to `specs/001-live-coedit/data-model.md` (`Page.id`, `Page.workspace`, `Page.projects`, `Page.description_binary`, `Page Change and Offline Change Queue (Yjs state).document update`, `Page Change and Offline Change Queue (Yjs state).last-known state vector`).
- [X] T032 [US7] Add the client catch-up request and merge flow in `apps/web/services/page/project-page.service.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`, retaining pending IndexedDB updates while applying the authorized response.

**Checkpoint**: Authorized clients catch up by delta or snapshot without losing local queued work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Validate end-to-end behavior across access, sync, embeds, history, and export.

- [X] T033 [P] Update `specs/001-live-coedit/quickstart.md` with final focused validation commands and any implementation-specific setup required for the seven acceptance flows.
- [X] T034 Run the focused live, editor, and API validation scenarios documented in `specs/001-live-coedit/quickstart.md`; record any remaining limitations or operational sizing notes in `specs/001-live-coedit/quickstart.md`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared types and validation contracts can start immediately.
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories because every live data path requires current server-side page authorization.
- **User Stories (Phases 3–9)**: Begin after Phase 2. Work proceeds in specification rollout order where shared live/editor surfaces require it.
- **Polish (Phase 10)**: Depends on all selected stories being implemented.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2; no dependency on another story. MVP capability.
- **US2 (P1)**: Starts after US1's authorized live connection and editor awareness binding are available.
- **US3 (P1)**: Starts after US1's authorized reconnect and Yjs update flow are available; can proceed independently of US2.
- **US4 (P2)**: Starts after Phase 2; independent of other stories.
- **US5 (P2)**: Starts after Phase 2; restore uses the live page document path from US1.
- **US6 (P2)**: Starts after US4's permission-aware embed resolver; can proceed independently of US5.
- **US7 (P3)**: Starts after US3's local persistence and sync state are available.

### Within Each User Story

- Complete the story's focused tests before its implementation tasks.
- Implement server authorization and data handling before client integration.
- Keep each story's feature independently verifiable using its stated test criteria.

### Parallel Opportunities

- T001 and T002 can run in parallel; T003 and T004 can run in parallel after setup.
- In US1, T005 and T006 can run in parallel; API access implementation and live-service authorization integration can be split after the shared foundation.
- US3 work can run alongside US2 after US1, subject to coordinating the shared editor hooks.
- US4 and US5 can proceed in parallel after Phase 2.
- US6 can begin after the US4 resolver is available; its layout persistence and renderer changes can be implemented in parallel across API and live-service files.
- US7 begins after US3; API catch-up and client merge work can be split once the response contract is fixed.

## Parallel Example: User Story 1

```text
Task: T005 Add API live-access contract coverage in apps/api/plane/tests/contract/app/test_page_live_access_app.py
Task: T006 Add live collaboration authorization coverage in apps/live/tests/controllers/collaboration.controller.test.ts
```

## Parallel Example: User Story 4

```text
Task: T018 Add API embed authorization and traversal coverage in apps/api/plane/tests/contract/app/test_page_embed_resolution_app.py
Task: T020 Add the page-embed editor node in packages/editor/src/extensions/page-embed/
```

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Setup and Foundational phases.
2. Complete US1 and validate concurrent edits, viewer read-only behavior, and denied access.
3. Add US2 presence for the P1 collaboration release, then US3 offline sync as the next independently verifiable increment.

### Incremental Delivery

1. Deliver authorized multiplayer editing (US1), then presence (US2) and offline sync (US3).
2. Add live page and issue embeds (US4), followed by version review/restore (US5).
3. Add permission-aware PDF and published/archive rendering (US6).
4. Add mobile catch-up (US7) after offline persistence and sync status are established.
5. Complete Phase 10 validation against `quickstart.md`.

## Notes

- Every constrained field implemented from the data model is cited in its implementing task using `specs/001-live-coedit/data-model.md` and its exact `Entity.field` name.
- [P] marks tasks that can be done concurrently without editing the same implementation file or waiting on an incomplete dependency.
- Tests are placed before implementation within each story to match repository feature testing requirements.
