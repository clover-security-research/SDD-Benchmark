---
description: "Implementation tasks for Live Co-edit"
---

# Tasks — Live Co-edit

**Input** — `specs/001-live-coedit/`

**Prerequisites** — `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/live-coedit.md`, and `quickstart.md` under the feature directory.

**Tests** — The repository requires unit tests for every capability. Write and run each story's unit and contract tests before implementing that story, then run the corresponding quickstart scenario.

**Format** — Sequential checklist IDs identify tasks. `[P]` marks independent work on separate files. `[USn]` identifies the owning story. Paths are repository-relative unless explicitly relative to the feature directory. Field citations use the exact data-model table labels, including grouped field labels.

## Phase 1 — Setup

- [ ] T001 Provision the existing API, Redis, Live, web, and Space stack using `setup.sh`, `docker-compose-local.yml`, and `specs/001-live-coedit/quickstart.md`; prepare separate editor, viewer, guest, and enterprise test contexts.
- [ ] T002 [P] Verify the targeted test runners and baseline using `apps/live/package.json`, `packages/editor/package.json`, and `docker-compose-test.yml`.

## Phase 2 — Foundation

- [ ] T003 [P] Define shared capability phases, canonical page scope, permission revision, and typed wire primitives in `packages/types/src/page/live-coedit.ts`.
- [ ] T004 Implement the cumulative workspace/audience phase policy at the Django application configuration boundary in `apps/api/plane/app/views/page/live_rollout.py`; default to the existing workflow and allow phase rollback.
- [ ] T005 Extend Grants-backed decisions, contextual principal binding, and revocation fences in `apps/api/plane/app/views/page/live.py`; propagate permission invalidation across replicas and fail closed at authorization boundaries.
- [ ] T006 [P] Add web and published capability consumers in `apps/web/hooks/use-live-coedit-phase.ts` and `apps/space/hooks/use-live-coedit-phase.ts`; preserve legacy entry paths when gated off.

## Phase 3 — US1 Edit a page together (P1, MVP)

**Goal** — Provide durable concurrent editing with read-only live delivery and active revocation.

**Independent test** — Use two editors and a viewer for concurrent edits, downgrade and revoke an editor on another replica, and reopen after restart to verify committed changes.

- [ ] T007 [P] [US1] Write Django session and durable-write contract tests for phase gating, read/write decisions, malformed updates, retry receipts, duplicate ID conflicts, and persisted projections in `apps/api/plane/tests/contract/app/test_live_coedit_session.py`.
- [ ] T008 [P] [US1] Write Live unit tests for mutation gating, write downgrade, read loss with queued delivery, post-commit broadcast, and sequence-gap recovery in `apps/live/tests/live-coedit-session.test.ts`.
- [ ] T009 [US1] Extend `apps/api/plane/db/models/page.py` and create `apps/api/plane/db/models/page_update.py` for canonical state, stream ordering, idempotency and transactional fan-out. Implement the definitions in `data-model.md` for `Collaborative page.Existing workspace, project and page IDs`, `Collaborative page.permission and publication metadata`, `Collaborative page.canonical Yjs binary`, `Collaborative page.head sequence`, `Collaborative page.HTML and JSON projections`, `Page update.Page FK`, `Page update.sequence`, `Page update.principal ID`, `Page update.client update UUID`, `Page update.update bytes`, `Page update.payload digest`, `Page update.commit time`, and `Page update.operation kind`.
- [ ] T010 [US1] Add receipt identity and retained stream boundaries in `apps/api/plane/db/models/page_update.py` per `data-model.md` definitions `Receipt and retention.Page and principal`, `Receipt and retention.update UUID`, `Receipt and retention.digest`, `Receipt and retention.original sequence`, and `Receipt and retention.Oldest catch-up boundary and baseline state on the page stream`; register models and generate migrations with `manage.py makemigrations db` and its generated `apps/api/migrations_lockfile.txt`.
- [ ] T011 [US1] Implement the locked writer, lazy legacy bootstrap, projection updates, authorization recheck, and retry receipt in `apps/api/plane/app/views/page/live_commit.py`; route legacy body writes through the same lock in `apps/api/plane/app/views/page/base.py` and register internal commit and replay endpoints in `apps/api/plane/app/urls/page.py`.
- [ ] T012 [US1] Publish committed sequences from the durable fan-out record with retry in `apps/api/plane/bgtasks/page_live_delivery.py`; support ordered replay and retain receipt identity through log compaction in `apps/api/plane/app/views/page/live_commit.py`.
- [ ] T013 [US1] Integrate the scoped socket and typed update envelope in `apps/live/src/hocuspocus.ts` and `apps/live/src/controllers/collaboration.controller.ts`; gate before shared mutation and initial or subsequent delivery, acknowledge committed writes, fill sequence gaps, and drain invalidated sessions.
- [ ] T014 [US1] Wire member writer/viewer modes and durable receipt handling to the web page entry in `apps/web/hooks/use-collaborative-page-actions.tsx` and `packages/editor/src/hooks/use-collaborative-editor.ts`; verify overlapping and disjoint edits and restart behavior using `specs/001-live-coedit/quickstart.md`.

## Phase 4 — US2 See who is present (P1)

**Goal** — Expose current member awareness and recent activity, plus a guest-safe count.

**Independent test** — Join as two members and a published guest, check member positions and recent events, then drop a member connection and check expiry and guest privacy.

- [ ] T015 [P] [US2] Write awareness contract and unit tests covering cross-replica expiry, trusted identity, downgrades, event retention and count-only published responses in `apps/live/tests/live-coedit-awareness.test.ts`.
- [ ] T016 [P] [US2] Write editor awareness UI unit tests for participant rendering and stale cursor removal in `packages/editor/src/contexts/collaboration-awareness.test.tsx`.
- [ ] T017 [US2] Implement Redis leases, activity, server-derived identity, validated positions and separate guest count in `apps/live/src/services/page-awareness.ts` and connect them in `apps/live/src/hocuspocus.ts`. Apply `data-model.md` definitions `Presence.Page scope`, `Presence.participant session`, `Presence.server-derived display name/avatar`, `Presence.optional relative cursor/selection or viewing section`, and `Presence.heartbeat and join/leave times`.
- [ ] T018 [US2] Render authorized awareness in `packages/editor/src/contexts/collaboration-context.tsx` and surface the phase-gated published count through `apps/space/hooks/use-published-page-presence.ts` and `apps/live/src/controllers/collaboration.controller.ts`.

## Phase 5 — US3 Write offline and merge on reconnect (P1)

**Goal** — Persist local edits and merge them once on authorized reconnect.

**Independent test** — Restart with offline edits, reconnect after online changes, interrupt a receipt and retry, then verify an expired or revoked session retains its queue.

- [ ] T019 [P] [US3] Write offline adapter unit and socket synchronization contract tests for restart, account switching, lost receipt, week-old replay, and blocked states in `packages/editor/src/hooks/use-collaborative-editor.offline.test.ts` and `apps/live/tests/live-coedit-reconnect.test.ts`.
- [ ] T020 [US3] Build a durable queue and confirmed baseline adapter in `packages/editor/src/lib/local-page-editing.ts`, using IndexedDB on web and a durable host storage interface for supported mobile. Implement `data-model.md` definitions `Local editing state.Origin account`, `Local editing state.workspace`, `Local editing state.page`, `Local editing state.confirmed baseline/checkpoint`, and `Local editing state.pending update UUIDs and bytes`.
- [ ] T021 [US3] Wire reconnect authorization, refresh and CRDT replay, receipt-based dequeue, pending/synced/blocked states and phase gating into `packages/editor/src/hooks/use-collaborative-editor.ts` and `apps/web/hooks/use-collaborative-page-actions.tsx`. Record eligible confirmation outcomes without content or tokens.

## Phase 6 — US4 Show live references (P2)

**Goal** — Render fresh page block and issue references with contextual source access.

**Independent test** — Change two referenced sources while a page is open, then exercise source denial, deletion, a cycle and a fourth hop and verify the surrounding page still renders.

- [ ] T022 [P] [US4] Write resolver unit and projection contract tests in `apps/api/plane/tests/contract/app/test_live_coedit_embeds.py` for per-hop authorization, updates, revocation, published revision and uniform placeholder cases.
- [ ] T023 [P] [US4] Write editor unit tests for stable node serialization and invalidation-driven rendering in `packages/editor/src/extensions/page-reference.test.ts`.
- [ ] T024 [US4] Implement the reference graph and per-reader resolver in `apps/api/plane/app/views/page/embed.py` and `apps/api/plane/db/models/page_embed.py`; maintain reverse dependencies and invalidate open readers on source or access changes. Apply `data-model.md` definitions `Embed reference.Containing page node` and `Embed reference.target kind and stable page/block or issue ID`. Generate schema changes and `apps/api/migrations_lockfile.txt` via Django.
- [ ] T025 [US4] Add the typed reference node, stable block IDs, and insertion controls in `packages/editor/src/extensions/page-reference.ts` and `apps/web/hooks/use-collaborative-page-actions.tsx`; preserve raw identifiers in stored content.
- [ ] T026 [US4] Integrate contextual resolution, invalidation refetch, fallback rendering and gating in `apps/api/plane/app/urls/page.py`, `apps/live/src/controllers/collaboration.controller.ts`, and `apps/space/hooks/use-published-page-references.ts`.

## Phase 7 — US5 Review and restore a version (P2)

**Goal** — Capture versions automatically and restore the body through the shared commit stream.

**Independent test** — Verify active and idle captures and read-only preview, then restore during concurrent editing and recover the pre-restore state from history.

- [ ] T027 [P] [US5] Write schedule, preview and restore contract tests covering read/write separation, idempotency, atomic history, current embed access and concurrent convergence in `apps/api/plane/tests/contract/app/test_live_coedit_versions.py`.
- [ ] T028 [P] [US5] Write unit tests for scoped Yjs restore diffs preserving unaffected edits and lineage in `apps/live/tests/live-coedit-restore.test.ts`.
- [ ] T029 [US5] Extend version records and durable dirty/saved markers in `apps/api/plane/db/models/page.py`; generate schema changes and `apps/api/migrations_lockfile.txt` via Django. Apply `data-model.md` definitions `Page version.Existing page FK and version identity`, `Page version.source sequence`, `Page version.author`, `Page version.capture time`, `Page version.body snapshot`, `Page version.capture reason and optional restore source FK`.
- [ ] T030 [US5] Extend active and idle capture in `apps/api/plane/bgtasks/page_version_task.py` using committed dirty/saved markers and phase checks; serialize with the shared writer in `apps/api/plane/app/views/page/live_commit.py`.
- [ ] T031 [US5] Add scoped CRDT body diff generation in `apps/live/src/services/page-restore.ts` and implement authorized, idempotent restore with atomic pre-restore and new-version capture in `apps/api/plane/app/views/page/version.py` and `apps/api/plane/app/urls/page.py`; resolve preview embeds under current access.
- [ ] T032 [US5] Add preview and restore actions in `apps/web/services/page/project-page-version.service.ts` and `apps/web/components/pages/version/root.tsx`; respect rollout and write permissions and display the resulting version.

## Phase 8 — US6 Export a page to PDF (P2)

**Goal** — Render authorized page content and bounded enterprise layouts through the existing server renderer.

**Independent test** — Compare default and enterprise PDFs with the rich-content corpus, exercise Portal and Vault access, and verify default-layout retry and media placeholders.

- [ ] T033 [P] [US6] Write PDF contract and renderer unit tests for contexts, delivery-time access, fidelity, rejected and timed-out layouts, media restrictions, and fallback in `apps/live/tests/live-coedit-pdf.test.ts`.
- [ ] T034 [P] [US6] Write unit tests for client export errors and default-layout retry in `apps/web/hooks/use-page-pdf-export.test.ts`.
- [ ] T035 [US6] Extend `apps/live/src/schema/pdf-export.ts` and `apps/live/src/lib/pdf/plane-pdf-exporter.tsx` for entitled, declarative layout operations with bounded evaluation. Apply the `data-model.md` definitions `Export and layout.optional enterprise template revision` and `Export and layout.effective title/date/author fields`.
- [ ] T036 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` and `apps/live/src/services/pdf-export/pdf-export.service.ts` to derive authorized contexts and pin revisions, recheck page/source/asset access before delivery, and return typed errors or PDF bytes with existing headers. Apply `data-model.md` definitions `Export and layout.Page and selected revision` and `Export and layout.server-derived member/Portal/Vault context`; use `apps/api/plane/app/views/page/embed.py` and approved media retrieval with redirect checks and placeholders.
- [ ] T037 [US6] Wire member download and default-layout retry in `apps/web/hooks/use-page-pdf-export.ts`, published downloads in `apps/space/hooks/use-published-page-export.ts`, and the trusted archive adapter in `apps/live/src/services/pdf-export/archive-context.ts`.

## Phase 9 — US7 Catch up on a limited mobile connection (P3)

**Goal** — Return authorized ordered deltas and recover from unusable checkpoints over HTTP.

**Independent test** — Disable sockets, catch up across multiple bounded responses, then verify denied access and refresh recovery with queued local edits intact.

- [ ] T038 [P] [US7] Write checkpoint, bounded paging, authorization and baseline contract tests in `apps/api/plane/tests/contract/app/test_live_coedit_catch_up.py`.
- [ ] T039 [P] [US7] Write socket-free host adapter unit tests for multi-page catch-up, checkpoint persistence and refresh with retained pending updates in `packages/editor/src/lib/mobile-page-sync.test.ts`.
- [ ] T040 [US7] Implement signed exclusive checkpoints, fixed target head, bounded paging, typed refresh and atomic baseline in `apps/api/plane/app/views/page/catch_up.py` and `apps/api/plane/app/urls/page.py`. Authorize before interpreting tokens and apply `data-model.md` definition `Checkpoint.Opaque signed token backed by page identity, stream epoch and confirmed sequence`.
- [ ] T041 [US7] Wire the HTTP sync and recovery adapter for supported mobile hosts in `packages/editor/src/lib/mobile-page-sync.ts` using `packages/editor/src/lib/local-page-editing.ts`; persist confirmed checkpoints, refresh the baseline and reapply pending edits via the existing queue.

## Phase 10 — Polish and cross-cutting validation

- [ ] T042 [P] Instrument join decision latency and overlapping sessions requiring manual recovery in `apps/api/plane/app/views/page/live.py` and `apps/live/src/hocuspocus.ts`; record duration and outcome without content, identities or tokens.
- [ ] T043 [P] Run targeted API, Live and editor tests and formatting, lint and type checks using `docker-compose-test.yml` and `package.json`; check generated migrations, repository copyright headers and locale parity where applicable.
- [ ] T044 Run the seven scenarios and flag-off/rollback checks in `specs/001-live-coedit/quickstart.md` and record evidence there against SC-001–SC-005 as rollout cohorts and the moderated beta become available. Verify the agreed PDF corpus and use preview, Cloud beta and self-managed 1.11 as rollout references.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → US5 → US6 → US7 → final validation is the rollout order. Within the foundation, T004 follows T003, and T005 follows T004. T006 can proceed alongside T005 after phase contracts and policy are defined. Story tests can be authored independently once the foundation is ready.

US2 and US3 build on US1's session and commit contracts. US4 uses US1's live delivery path. US5 uses US1's writer and US4's reference resolver. US6 uses US4's resolver. US7 uses US1's durable log and US3's local persistence. Implementations can overlap after those dependencies are ready, while capability enablement follows the cumulative rollout. Within each story run tests first, then implement storage, services, entry points and integration in task order.

### Parallel examples

| Story | Independent tasks |
| --- | --- |
| US1 | T007 Django session tests and T008 Live session tests |
| US2 | T015 Live awareness tests and T016 editor awareness tests |
| US3 | Within T019, editor offline tests and Live reconnect tests |
| US4 | T022 source projection tests and T023 editor node tests |
| US5 | T027 Django history tests and T028 Live restore tests |
| US6 | T033 Live PDF tests and T034 web retry tests |
| US7 | T038 Django checkpoint tests and T039 mobile adapter tests |

## Implementation strategy

Deliver US1 as the MVP after setup and foundation. Validate two writers and a viewer, active revocation, restart durability, and flag-off compatibility. Add and verify each remaining capability in rollout order. Supported mobile work uses the documented protocol and host adapter because this checkout contains no standalone native app.
