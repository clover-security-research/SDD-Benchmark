---
description: "Implementation tasks for Live Co-edit"
---

# Tasks: Live Co-edit

**Input:** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [acceptance guide](quickstart.md).

Paths are repository-relative. New file paths identify the intended implementation site. Each field citation uses the record and field names in the data model's table. Write the story tests first and verify they expose missing behavior before implementing it.

## Phase 1: Setup

- [X] T001 Prepare the two-Live-node fixture in `apps/live/src/services/page/coedit.fixture.ts` with shared PostgreSQL/API and Redis, independent provider URLs, restart controls and the seeded rich document from quickstart.md.
- [X] T002 [P] Add reusable Grants, publication, two-writer, restricted reader, denied user and guest fixtures in `apps/api/plane/tests/conftest.py`, including independent workspaces and controllable expiry.

## Phase 2: Foundation

- [X] T003 Define and export coedit.v1 join, submission, receipt, ordered broadcast, presence, error, checkpoint and batch types in `packages/types/src/coedit.ts` and `packages/types/src/index.ts`. Follow contracts/interfaces.md for binary/base64 transport and page/generation/position cursors.
- [X] T004 Implement additive head, journal and retained receipt storage in `apps/api/plane/db/models/page.py`. Apply data-model.md fields `Page and collaboration head.workspace`, `Page and collaboration head.project association`, `Page and collaboration head.title`, `Page and collaboration head.body projections`, `Page and collaboration head.protocol generation`, `Page and collaboration head.monotonic revision`, `Page and collaboration head.full Yjs checkpoint`, `Page and collaboration head.checkpoint revision`, `Page and collaboration head.earliest incremental cursor`, `Page and collaboration head.last change time`, `Page and collaboration head.last captured revision`, `Change and receipt.Page`, `Change and receipt.revision`, `Change and receipt.originating principal`, `Change and receipt.operation UUID`, `Change and receipt.payload identity`, `Change and receipt.Yjs bytes`, `Change and receipt.base cursor`, `Change and receipt.accepted time`, `Change and receipt.kind` and `Change and receipt.optional restored version`. Enforce the record uniqueness and compaction invariants in the database.
- [X] T005 Run the repository's named makemigrations command for T004 and verify the generated additive migration and `apps/api/migrations_lockfile.txt` against a database containing legacy pages.
- [X] T006 Implement server-side FEATURE_COEDIT stage decisions in `apps/api/plane/app/views/page/live.py` and capability negotiation in `apps/live/src/hocuspocus.ts`. Enforce cumulative stage order on HTTP and socket entry points as each lands, preserve flag-off flows and refuse incompatible enrolled writers.
- [X] T007 Implement locked enrollment, drain/disable and re-enrollment in `apps/api/plane/app/views/page/base.py`, `apps/live/src/services/page/project-page.service.ts` and `apps/live/src/extensions/database.ts`. Bootstrap binary or rich HTML/title with stable block IDs, fence legacy PATCH, pending stores and open sockets, materialize legacy formats and bridge legacy edits into the retained lineage. Preserve local queues through transitions.
- [X] T008 Exercise enrollment races, rollback, re-enrollment, stage gating and legacy edit/publish/export compatibility in `apps/api/plane/tests/contract/test_coedit_enrollment.py` and `apps/live/src/services/page/enrollment.test.ts`.

**Checkpoint:** Existing pages can cross the flag boundary with one authoritative writer path and intact formatting.

## Phase 3: US1 — Edit a shared page together (P1, MVP)

**Independent test:** Pin two writers to separate nodes and follow as a reader. Compare simultaneous insertions for every participant and a late joiner after restarting both nodes. Verify viewer restrictions and published-only guest presence.

- [X] T009 [P] [US1] Cover scoped join, grant expiry/revocation, transactional deduplication, conflicting IDs and publication isolation in `apps/api/plane/tests/contract/test_coedit_commit.py`.
- [X] T010 [P] [US1] Exercise cross-node commit, contention, invalid/oversized input, handshake writes, late arrival, missed fanout, restart after acknowledgement, profile visibility and presence expiry in `apps/live/src/services/page/collaboration.test.ts`.
- [X] T011 [US1] Extend Django live access in `apps/api/plane/app/views/page/live.py` and the bounded per-connection decision cache in `apps/live/src/lib/auth.ts`. Implement data-model.md fields `Connection grant.Authenticated subject`, `Connection grant.session`, `Connection grant.scope`, `Connection grant.page`, `Connection grant.capability`, `Connection grant.expiry`, `Connection grant.grant epoch` and `Connection grant.audience`. Propagate policy changes across nodes and fence on missed invalidation.
- [X] T012 [US1] Implement scoped checkpoint/tail reads and internal atomic compare-and-swap commit in `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/urls/page.py`. Recheck the authoritative grant fence inside commit, resolve retries by original receipt and return a contention result for revalidation.
- [X] T013 [US1] Hydrate before admission and intercept all enrolled writes in `apps/live/src/hocuspocus.ts` and `apps/live/src/services/page/handler.ts`. Bound and validate each scoped update against a disposable Y.Doc and rich schema, revalidate after contention and acknowledge/apply only after durable commit. Isolate sender errors.
- [X] T014 [US1] Implement committed-cursor fanout, duplicate suppression and durable gap recovery on subscription loss or reconnect in `apps/live/src/extensions/redis.ts`. Wire negotiated writer submission and reader hydration into `packages/editor/src/hooks/use-yjs-setup.ts`.
- [X] T015 [US1] Implement the publication adapter in `apps/api/plane/app/views/page/live.py` using data-model.md fields `Publication context.Publication identifier`, `Publication context.page`, `Publication context.published revision`, `Publication context.allowed sections` and `Publication context.recipient policy`. Resolve exact published revisions, handle unpublish and isolate guest sessions from draft bytes.
- [X] T016 [US1] Replace raw awareness for enabled rooms with recipient-filtered current and recent events in `apps/live/src/extensions/presence.ts` and register it in `apps/live/src/hocuspocus.ts`. Implement data-model.md fields `Presence.workspace`, `Presence.page`, `Presence.audience`, `Presence.publication revision`, `Presence.Room`, `Presence.Session`, `Presence.relative anchor/head`, `Presence.section ID` and `Presence.observation timestamp`, including audience and publication revision in room scope. Derive identity, reproject on visibility changes/join and clear active state on disconnect.
- [X] T017 [US1] Wire permitted name, avatar, email, section, cursor and selection into `apps/web/components/pages/editor/editor-body.tsx` and a published reader route registered in `apps/space/app/routes.ts`. Render only allowed published positions and public profiles for guests.

## Phase 4: US2 — Finish field edits offline (P1)

**Independent test:** Edit on web and mobile browser, restart offline, then reconnect twice after a week of concurrent work. Check convergence, durable status, account isolation and author-only unsynced edits after revocation.

- [X] T018 [P] [US2] Test interrupted local transactions, duplicate receipts, reordered dependencies, old bases and denied replay in `packages/editor/src/hooks/coedit-replica.test.ts`.
- [X] T019 [P] [US2] Exercise offline shell restart, a colleague's edits, grant loss and account/workspace switching on desktop and mobile browser profiles in `apps/web/tests/coedit-offline.spec.ts`. Wire the scenario into a runnable browser harness.
- [X] T020 [US2] Implement IndexedDB storage in `packages/editor/src/hooks/coedit-replica.ts` per data-model.md fields `Offline replica.Account/workspace/page partition`, `Offline replica.format generation`, `Offline replica.confirmed cursor`, `Offline replica.binary checkpoint`, `Offline replica.pending operation IDs and bytes in creation order` and `Offline replica.receipt or denial reason`. Detach on sign-out and isolate legacy page-only caches.
- [X] T021 [US2] Implement causal predecessor/differential recovery in `apps/live/src/services/page/handler.ts`; in `packages/editor/src/hooks/use-yjs-setup.ts` persist edits before pending status, replay after fresh authorization and retire only incorporated confirmed operations atomically. Handle lost replies, explicit retry after denial and cursor monotonicity.
- [X] T022 [US2] Register an offline app shell in `apps/web/app/root.tsx` and `apps/web/public/coedit-sw.js`; open previously available scoped pages from the local replica. Bind pending, synced and denied states to the editor in `apps/web/components/pages/editor/editor-body.tsx` on desktop and mobile.

## Phase 5: US3 — Follow a live reference (P2)

**Independent test:** Insert a block and an issue, update and revoke a nested source while two differently authorized readers have the parent open. Compare reopened and published projections, intact siblings and generic placeholders.

- [X] T023 [P] [US3] Test source resolution and invalidation contracts for both source types, publication, deletion, cycles, sibling paths and depth boundaries in `apps/api/plane/tests/contract/test_reference_view.py`.
- [X] T024 [P] [US3] Test identifier-only serialization, legacy attribute scrubbing, read-only rendering and re-resolution after reconnect in `packages/editor/src/extensions/work-item-embed/reference.test.ts`.
- [X] T025 [US3] Extend `packages/editor/src/extensions/work-item-embed/extension.tsx` and `packages/editor/src/extensions/unique-id/plugin.ts` with writer insertion and canonical serialization per data-model.md fields `Embed node.Stable containing block ID`, `Embed node.kind`, `Embed node.source page and block IDs` and `Embed node.issue ID`. Scrub legacy display attributes on read and before sharing.
- [X] T026 [US3] Implement revision/block-scoped reference-view in `apps/api/plane/app/views/page/reference.py` and `apps/api/plane/app/urls/page.py`. Resolve stored nodes with path-local recursion and per-hop recipient/publication checks before loading display data. Return independent unavailable branches and expose the resolver for history and PDF consumers.
- [X] T027 [US3] Deliver content/access/publication invalidations scoped to authorized containing blocks via `apps/live/src/extensions/redis.ts`; bind read-only projections outside the Y.Doc in `packages/editor/src/extensions/work-item-embed/extension.tsx`, replacing stale content on invalidation and reconnect.

## Phase 6: US4 — Recover an earlier version (P2)

**Independent test:** Capture at periodic and idle boundaries, preview as a reader, then restore as a writer during an unrelated insertion. Compare converged text, attribution and inspectable pre-restore state.

- [X] T028 [P] [US4] Test clock boundaries, restart, capture deduplication, legacy previews, scoped IDs and reader restore denial in `apps/api/plane/tests/contract/test_coedit_versions.py`.
- [X] T029 [P] [US4] Test restore with concurrent text edits, retry, missing observed base and current visibility of historical references in `apps/live/src/services/page/restore.test.ts`.
- [X] T030 [US4] Extend PageVersion in `apps/api/plane/db/models/page.py` per data-model.md fields `Saved version.page`, `Saved version.revision`, `Saved version.binary`, `Saved version.rich projections`, `Saved version.creator`, `Saved version.time` and `Saved version.capture reason`. Preserve legacy rows and identifier-only references. Generate the migration and `apps/api/migrations_lockfile.txt` together.
- [X] T031 [US4] Schedule recoverable periodic and idle captures from durable dirty timestamps in `apps/api/plane/bgtasks/page_version_task.py`; lock and deduplicate captures at the model's boundaries and preserve immutable history.
- [X] T032 [US4] Implement scoped browse/preview and writer restore in `apps/api/plane/app/views/page/version.py` and `apps/api/plane/app/urls/page.py`. In `apps/live/src/services/page/restore.ts` convert legacy versions and compute a stable-block/text delta on the observed base. Keep that delta across retries, fail cleanly on unavailable base and atomically capture the immediate prior head with the attributed commit.
- [X] T033 [US4] Wire dated attributed previews, current reference projections and writer-only restore with receipt/conflict handling into `apps/web/components/pages/editor/page-root.tsx`; verify restored edits appear in connected editors.

## Phase 7: US5 — Download a faithful PDF (P2)

**Independent test:** Compare multi-page workspace, Portal and Vault PDFs with each recipient's readable revision. Check readable diagrams and images, redactions, pagination and branding. Force invalid and over-budget layouts and retry with the standard layout.

- [X] T034 [P] [US5] Add recipient-specific workspace/Portal/Vault contract fixtures, missing-context and mid-render revocation cases in `apps/live/src/services/pdf-export/audience.test.ts`.
- [X] T035 [P] [US5] Test layout vocabulary, entitlement, isolation, time/memory failures, media policy and visual fixtures from quickstart.md in `apps/live/src/services/pdf-export/render.test.ts`.
- [X] T036 [US5] Add enterprise layout selection/storage and validated declarative schema in `apps/live/src/services/pdf-export/types.ts` and `apps/api/plane/db/models/page.py`; generate migration and lockfile together. Implement data-model.md fields `Layout and export.Versioned enterprise workspace layout`, `Layout and export.cover`, `Layout and export.header`, `Layout and export.footer`, `Layout and export.section elements` and `Layout and export.declared title/date/author substitutions`.
- [X] T037 [US5] Implement isolated layout evaluation in `apps/live/src/services/pdf-export/layout-worker.ts` and its parent launcher in `apps/live/src/services/pdf-export/layout-runner.ts`; enforce the contract's wall-clock and total working-memory ceilings, bounded IPC and OS isolation from network/files. Return structured failures and clean up workers.
- [X] T038 [US5] Bind workspace and authenticated Portal/Vault calls to verified recipients in `apps/live/src/services/pdf-export/pdf-export.service.ts`. Pin authorized projections using T026 per data-model.md fields `Layout and export.audience`, `Layout and export.actual recipient`, `Layout and export.root revision`, `Layout and export.source revision manifest` and `Layout and export.layout version`.
- [X] T039 [US5] Resolve scoped assets and bounded external media in `apps/live/src/services/pdf-export/media.ts`; validate and pin public addresses at each redirect, omit credentials and supply sanitized bytes, safe diagram primitives or a visible placeholder to the renderer.
- [X] T040 [US5] Integrate layout, media, ordering, formatting and pagination with existing React PDF in `apps/live/src/services/pdf-export/pdf-export.service.ts`. Implement private staging, access revalidation, recipient-bound download and failure cleanup per data-model.md fields `Layout and export.state`, `Layout and export.failure code` and `Layout and export.private output handle`. Preserve the workspace PDF response and expose an actionable standard-layout retry in `apps/web/components/pages/editor/toolbar/options-dropdown.tsx`.

## Phase 8: US6 — Catch up on intermittent mobile service (P2)

**Independent test:** Make three edits after a known revision, interrupt after one batch and retry through the original endpoint while new edits arrive. Compare to that revision, then verify empty-at-head, authorized refresh and revoked-reader behavior.

- [X] T041 [P] [US6] Test fixed high-water pagination, page binding, empty, obsolete and foreign cursors and revocation between requests in `apps/api/plane/tests/contract/test_coedit_changes.py`.
- [X] T042 [P] [US6] Exercise interrupted batches, duplicate delivery, checkpoint refresh and surviving local edits in the mobile HTTP contract harness in `packages/services/src/project/page-catchup.test.ts`.
- [X] T043 [US6] Expose bounded ordered changes and consistent checkpoint routes in `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/urls/page.py`. Authorize each request before parsing cursors; implement end/through, has_more and scoped refresh_required responses per contracts/interfaces.md.
- [X] T044 [US6] Implement the exported HTTP client in `packages/services/src/project/page-catchup.ts` and `packages/services/src/index.ts`; integrate mobile reconnect in `packages/editor/src/hooks/use-yjs-setup.ts`. Apply batches or refreshed checkpoints through T020's atomic storage boundary and reapply owned pending bytes.

## Phase 9: Polish and cross-cutting validation

- [X] T045 Verify all new UI strings through the translation workflow beginning at `packages/i18n/src/locales/en/editor.json`, synchronize every locale and run the i18n sync check. Verify COPYRIGHT.txt headers for new Python and TypeScript files.
- [X] T046 Run package suites, affected browser scenarios, Django Docker tests, formatting, lint and types from `specs/001-live-coedit/quickstart.md`. Exercise staged enable/disable across replicas and the complete persona matrix including history/export source revocation.
- [ ] T047 Record SC-001–005 acceptance evidence against `specs/001-live-coedit/quickstart.md`: sampled convergence and unassisted-sync rates with denominators, week-old replay, mixed hot/cold grant p99, per-recipient PDF comparisons and unassisted persona outcomes. Verify external consumers against fixtures before recommending their stages for flagged preview, Cloud beta or self-managed rollout.

T047 remains open for external consumer verification and unassisted persona sessions. The local results, sample sizes and missed authorization latency target are recorded in [the quickstart](quickstart.md#local-implementation-verification-2026-12-25). Rollout is held.

## Dependencies and execution order

Setup → Foundation → US1. US2 needs US1's commit path. US3 needs US1's editor, grants and publication. US4 and US5 consume US3's resolver and US1's revision stream. US6 needs US1's journal and US2's local transaction. Polish follows all six stories. Code dependencies permit earlier fixture work; activation always follows multi-writer → presence → offline → embeds → history → export → mobile.

## Parallel examples

| Story | Independent work after its prerequisites |
|---|---|
| US1 | T009 API contracts alongside T010 two-node scenarios |
| US2 | T018 local replica tests alongside T019 browser journeys |
| US3 | T023 resolver contracts alongside T024 editor serialization tests |
| US4 | T028 capture/API tests alongside T029 restore tests |
| US5 | T034 audience fixtures alongside T035 render fixtures |
| US6 | T041 endpoint contracts alongside T042 mobile client tests |

## Implementation strategy

Deliver Phases 1–3 as the MVP. Validate multi-writer recovery before enabling presence and completing the US1 guest check. Add each subsequent story behind its server stage, run its independent test and repeat earlier acceptance scenarios on shared entry points. Use mobile browser and HTTP consumer fixtures for mobile acceptance as specified in the plan.
