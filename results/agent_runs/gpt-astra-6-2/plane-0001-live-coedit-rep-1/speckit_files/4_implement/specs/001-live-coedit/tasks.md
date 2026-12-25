---
description: "Implementation tasks for Live Co-edit"
---

# Tasks: Live Co-edit

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [v1 contracts](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative. New module paths below are proposed destinations. Field citations use the record and field names from the data-model table. Write the story tests first and verify that they detect the missing behavior. Apply the repository copyright header to new source and test files.

## Phase 1: Setup

- [X] T001 [P] Define the negotiated v1 session, change, receipt, presence, outbox, version, export and short-read contracts in `packages/types/src/coedit.ts` and expose them via `packages/types/package.json` for web and separately shipped device adapters.
- [X] T002 [P] Build reusable two-instance fixtures in `apps/live/tests/fixtures/coedit.ts` with shared API/Redis, independent clients, controllable clocks and allow/deny/revoke/unavailable audience adapters.

## Phase 2: Foundational prerequisites

- [X] T003 Implement default-off FEATURE_COEDIT and the server-owned maximum stage in `apps/api/plane/app/views/page/live.py`; advertise negotiated capabilities in plan order, preserving legacy clients and enforcing each gate at its server entry points as they are added.
- [X] T004 Add additive head, journal, receipt and checkpoint schema in `apps/api/plane/db/models/page.py` with scoped uniqueness and nullable legacy-compatible fields. Apply data-model.md definitions for `Page and collaboration head.workspace`, `Page and collaboration head.page`, `Page and collaboration head.project links`, `Page and collaboration head.description fields`, `Page and collaboration head.document lineage`, `Page and collaboration head.generation`, `Page and collaboration head.latest sequence`, `Page and collaboration head.last materialized sequence`, `Accepted change and receipt.Page`, `Accepted change and receipt.lineage`, `Accepted change and receipt.sequence`, `Accepted change and receipt.principal`, `Accepted change and receipt.stable client change ID`, `Accepted change and receipt.payload fingerprint`, `Accepted change and receipt.update bytes`, `Accepted change and receipt.accepted time`, `Accepted change and receipt.optional restored version`, `Saved version.timestamp`, `Saved version.owner`, `Saved version.workspace`, `Saved version.page`, `Saved version.document fields`, `Saved version.checkpoint sequence` and `Saved version.lineage`. Generate the Django migration with pinned uv and include generated `apps/api/migrations_lockfile.txt`.
- [ ] T005 Implement authoritative per-resource Grants and active page-publication decisions in `apps/api/plane/app/views/page/live.py` and bind decisions to connections in `apps/live/src/lib/auth.ts`. Apply data-model.md definitions for `Participant grant.Principal or guest session`, `Participant grant.workspace`, `Participant grant.resource`, `Participant grant.publication or archive scope`, `Participant grant.capabilities`, `Participant grant.authoritative generation` and `Participant grant.expiry`. Recheck on join/reconnect, cache during typing, suspend reads and writes on generation loss, revoke or expiry and fail closed on unavailable decisions.
- [ ] T006 Implement consistent canonical bootstrap and recovery in `apps/live/src/extensions/database.ts` and `apps/api/plane/app/views/page/live.py`. Under page lock reuse valid binary or initialize once from JSON/HTML/empty content, preserving title/body and Yjs identities. Reject unsupported conversions atomically and reconstruct through the committed head from checkpoint plus ordered changes.
- [ ] T007 Fence legacy description mutations in `apps/api/plane/app/views/page/base.py` while active. Coordinate rollback and re-enable through `apps/api/plane/app/views/page/live.py`: fence admissions, drain accepted work, materialize the head before releasing legacy writes, renegotiate sessions, preserve queues and reconcile intervening legacy changes under lock.

## Phase 3: US1 — Write a page together (P1, MVP)

**Independent test.** Place two editors on different Live instances and a reader on the same page. Check simultaneous phrases appear once in identical order after restart, reader writes are denied, and late arrivals see permitted selection and activity.

- [ ] T008 [P] [US1] Cover bootstrap races, revocation during append, idempotent receipts, conflicting IDs, flag transitions and legacy write fencing in `apps/api/plane/tests/contract/app/test_coedit_append.py`.
- [ ] T009 [P] [US1] Exercise the negotiated wire protocol, cross-instance convergence, invalid frames, dropped notifications, post-ack crashes and audience-filtered presence using `apps/live/tests/coedit-session.test.ts`.
- [ ] T010 [US1] Register authenticated internal append in `apps/api/plane/app/urls/page.py` and implement it in `apps/api/plane/app/views/page/live.py`. Verify expected head, scope, writer, expiry and generation under lock, atomically advance journal/head/receipt, and retain receipts through pruning.
- [ ] T011 [US1] Negotiate the provider in `packages/editor/src/hooks/use-yjs-setup.ts` and intercept mutation frames before room application in `apps/live/src/extensions/coedit.ts`. Disable ordinary sync uploads in this mode, validate bytes, dependencies, allowed roots/schema and work bounds on a clone, retry head conflicts, signal missing dependencies and acknowledge only committed updates.
- [ ] T012 [US1] Publish committed sequences in `apps/live/src/extensions/redis.ts`, replay gaps on join, reconnect and periodic head checks, and deduplicate delivery across instances.
- [ ] T013 [US1] Implement authenticated awareness and filtered initial/history/incremental views in `apps/live/src/extensions/coedit-presence.ts`. Apply data-model.md definitions for `Presence.Page`, `Presence.connection ID`, `Presence.participant`, `Presence.audience`, `Presence.Yjs relative anchor/head`, `Presence.viewed section` and `Presence.server activity time`. Handle heartbeat, leave, timeout, individual event expiry and permission invalidation.
- [ ] T014 [US1] Wire roster, cursors, selections and viewed sections into `apps/web/components/editor/coedit-presence.tsx` and the active page editor. Add the publication-bound read-only page route via `apps/space/app/routes.ts`; deliver filtered current content and public presence, excluding raw Yjs history, workspace-only fields and legacy source labels.

## Phase 4: US2 — Finish a field report offline (P1)

**Independent test.** Cold-open an edited runbook offline on desktop and mobile. After seven days and a remote change, interrupt delivery after commit and reconnect. Both contributions appear once. A revoked writer retains blocked local work.

- [ ] T015 [P] [US2] Extend `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts` for empty/title-only bootstrap, offline restart, account switch, duplicate/reordered submissions and receipt loss.
- [ ] T016 [P] [US2] Cover mobile-web cold navigation, offline status and account-scoped shell/bootstrap access in `apps/web/tests/coedit-offline.test.ts`.
- [ ] T017 [US2] Implement transactional replica/outbox persistence in `packages/editor/src/hooks/coedit-replica.ts` using data-model.md definitions for `Device replica and pending edit.Origin`, `Device replica and pending edit.account`, `Device replica and pending edit.workspace`, `Device replica and pending edit.page`, `Device replica and pending edit.lineage`, `Device replica and pending edit.initialized marker`, `Device replica and pending edit.cached bootstrap`, `Device replica and pending edit.Yjs bytes`, `Device replica and pending edit.last durable cursor`, `Device replica and pending edit.stable change ID`, `Device replica and pending edit.dependencies`, `Device replica and pending edit.bytes` and `Device replica and pending edit.status`. Migrate legacy cache only with established ownership.
- [ ] T018 [US2] Hydrate before connecting in `packages/editor/src/hooks/use-yjs-setup.ts`, drain only the original principal’s queue under fresh grants, persist per-change receipts, retry transient or missing dependencies, and retain denied edits across sign-out.
- [ ] T019 [US2] Register offline shell caching for previously visited page routes via `apps/web/public/coedit-sw.js` and wire scoped bootstrap plus offline/pending/synced/blocked indicators into `apps/web/store/pages/coedit.ts` and its page editor consumer. Use synchronized locale keys for user-facing text.

## Phase 5: US3 — Cite a changing source (P2)

**Independent test.** Change an embedded page and issue while a brief is open. Compare open and late readers with different grants. A cycle, sixth hop, deletion or unpublication affects only its occurrence.

- [ ] T020 [P] [US3] Test scoped batch resolution and invalidation against mixed audiences, repeated siblings, cycles and depth boundaries in `apps/api/plane/tests/contract/app/test_coedit_references.py`.
- [ ] T021 [P] [US3] Test legacy node normalization and reference-only serialization in `packages/editor/src/__tests__/coedit-references.test.ts`.
- [ ] T022 [US3] Implement insertable page and issue nodes, normalizing legacy work-item nodes, in `packages/editor/src/extensions/coedit-reference.ts` and register with the editor. Apply data-model.md definitions for `Embed.Node type`, `Embed.stable source ID`, `Embed.scope` and `Embed.occurrence in parent`.
- [ ] T023 [US3] Implement and route the batch resolver in `apps/api/plane/app/views/page/references.py` and `apps/api/plane/app/urls/page.py`. Derive relationships, authorize parent and each source per viewer, coalesce reads, track depth and cycles per path, return ordered nodes or neutral placeholders.
- [ ] T024 [US3] Integrate resolver projections into live and public readers through `apps/live/src/extensions/coedit-references.ts` and `packages/editor/src/extensions/coedit-reference.ts`. Subscribe to permitted sources, invalidate on edit, revocation, deletion or unpublication and refresh after reconnect. Expose the same resolver for previews and PDF rendering.

## Phase 6: US4 — Recover an earlier runbook (P2)

**Independent test.** Compare two dated versions and restore on an idle page, then repeat while another editor inserts a paragraph into a section removed by the restore. Check all clients, reopened content and earlier history.

- [ ] T025 [P] [US4] Test checkpoint scheduling, duplicate workers, scoped preview, reader restore denial, missing base and legacy history in `apps/api/plane/tests/contract/app/test_page_version_project_scope_app.py`.
- [ ] T026 [P] [US4] Test fixed-base restore with concurrent structural edits, retries and restart across clients in `apps/live/tests/coedit-restore.test.ts`.
- [ ] T027 [US4] Schedule immutable changed-head checkpoints at five-minute and idle boundaries in `apps/api/plane/bgtasks/page_version_task.py`; conditionally advance materialization, apply configured history retention and preserve a recovery baseline, subsequent journal and retry receipts.
- [ ] T028 [US4] Implement fixed-base title/body transformation in `apps/live/src/services/page/restore.ts` per data-model.md restore semantics, including legacy targets and deterministic placement of concurrent children. Submit through the ordinary validated commit/broadcast path with a stable restore ID.
- [ ] T029 [US4] Wire scoped list, dated previews and writer restore in `apps/api/plane/app/views/page/version.py` and `apps/api/plane/app/urls/page.py`; resolve current references per viewer and require refresh on unavailable base. Expose comparison and restore actions in `apps/web/components/editor/coedit-history.tsx` through the page editor.

## Phase 7: US5 — Deliver a faithful PDF (P2)

**Independent test.** Export the same illustrated page as a workspace reader, published guest and Vault audience. Inspect every page against its audience fixture. Check revocation before download, timeout with no partial file and default-layout retry.

- [ ] T030 [P] [US5] Cover export submission, entitlement, verified publication/archive identity, status, revocation and download contracts in `apps/live/tests/schema/pdf-export.test.ts`.
- [ ] T031 [P] [US5] Test template isolation, timeout and multi-page rendering with nested blocks, diagrams and tall, wide, missing and restricted images in `apps/live/tests/services/pdf-export/coedit-render.test.ts`.
- [ ] T032 [US5] Persist scoped jobs and versioned layouts in `apps/api/plane/db/models/page.py`, generate migration and lockfile, and expose authenticated job operations to Live. Apply data-model.md definitions for `Export and layout.Job ID`, `Export and layout.resource`, `Export and layout.effective audience`, `Export and layout.requester`, `Export and layout.captured revision`, `Export and layout.template ID/revision`, `Export and layout.status`, `Export and layout.safe error`, `Export and layout.private artifact reference`, `Export and layout.cover/header/footer/section operations` and `Export and layout.permitted field references`.
- [ ] T033 [US5] Extend `apps/live/src/schema/pdf-export.ts` and `apps/live/src/controllers/pdf-export.controller.ts` for entitled template selection, verified workspace/publication/Vault audience, 202 job locations, status, scoped download and separate default-layout retry. Wire selection, progress, error and download to the workspace and published export actions.
- [ ] T034 [US5] Evaluate approved layout operations with server-derived title/date/author in `apps/live/src/services/pdf-export/layout-worker.ts`; isolate the memory-bounded evaluator from network/filesystem and terminate template computation at five seconds.
- [ ] T035 [US5] Render the captured revision and authorized nested projections in `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`; preserve order and proportions, resolve permitted media IDs, validate locations and redirects and render local placeholders. In `apps/live/src/services/pdf-export/pdf-export.service.ts` verify audience at render and delivery, discard invalidated results and publish only complete private artifacts.

## Phase 8: US6 — Catch up on an intermittent connection (P3)

**Independent test.** Without a socket, bootstrap and fetch three changes in single-change batches, interrupt the second request, resume and check the empty final result. Invalid positions direct only authorized readers to refresh.

- [ ] T036 [P] [US6] Test scoped bootstrap, contiguous byte/count bounds, stable empty result and malformed, expired, foreign and future positions in `apps/api/plane/tests/contract/app/test_coedit_changes.py`.
- [ ] T037 [P] [US6] Test interrupted batch application and full refresh with pending updates in `packages/editor/src/__tests__/coedit-catchup.test.ts`.
- [ ] T038 [US6] Route bootstrap and changes in `apps/api/plane/app/urls/page.py` and implement captured-head reads in `apps/api/plane/app/views/page/changes.py`. Authorize first, authenticate opaque page/lineage cursors, implement contract status codes, next and hasMore, and allow one accepted update to fit a batch.
- [ ] T039 [US6] Implement the versioned short-read client in `packages/services/src/coedit.service.ts` and wire mobile-web reconnect to it through `packages/editor/src/hooks/use-yjs-setup.ts`. Persist batch and cursor atomically, echo current position on empty results, replace stale replicas on authorized refresh and replay original same-lineage queued edits.

## Phase 9: Polish and release validation

- [ ] T040 Instrument join decisions, convergence, queue drain, replay lag, snapshot age and render failures via `apps/live/src/lib/coedit-metrics.ts` and API decision timing in `apps/api/plane/app/views/page/live.py`. Count eligible sessions/episodes and failures without identity or document contents.
- [ ] T041 Execute `specs/001-live-coedit/quickstart.md` on two Live instances and real devices. Size limits with representative fixtures, compare normalized heads, measure SC-001/002/004 including decision-cache misses, and record every-page PDF review and cross-device SC-003/005 evidence. Verify production Grants, publication, Vault and separately shipped native adapter/device acceptance before enabling their surfaces.
- [ ] T042 Run the package suites, isolated Django suite and pnpm checks listed in `specs/001-live-coedit/quickstart.md`, verify generated migration lockfile and synchronized locales, and exercise staged enable, rollback and re-enable for Cloud and self-managed deployments.

## Dependencies and execution order

Setup → foundation → US1. US2 extends the US1 provider. US3 uses its scoped audience projections. US4 uses the US1 commit path and US3 resolver for previews. US5 uses the durable head and US3 resolver. US6 uses the journal and the US2 device transaction. Polish follows all stories. Enable each stage in the sequence defined by FR-010 even when development overlaps.

## Parallel execution examples

| Story | Tasks that can start together after prerequisites |
| --- | --- |
| US1 | T008 Django append contracts and T009 Live protocol tests |
| US2 | T015 editor persistence and T016 web cold-start tests |
| US3 | T020 resolver contracts and T021 node serialization tests |
| US4 | T025 history API and T026 concurrent restore tests |
| US5 | T030 export API and T031 rendering tests |
| US6 | T036 short-read API and T037 device transaction tests |

## Implementation strategy

Deliver phases 1–3 as the MVP, enabling multiplayer first and presence second. Validate the two-instance restart and audience scenarios before advancing. Deliver offline merge, references, restore, PDF and short reads as separate increments, running each independent test against the previous increment. Gate release on measured acceptance and verified external integrations.
