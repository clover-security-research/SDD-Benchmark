---
description: "Implementation tasks for Live Co-edit"
---

# Tasks for Live Co-edit

**Design inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** — `[ID] [P?] [Story] Description`. `[P]` marks work that can run alongside the named peer after shared prerequisites. Paths are repository-relative. New paths name proposed files. Use existing test harnesses and repository conventions for headers, migrations, dependencies and locale parity. Unit coverage follows the repository guide, and contract and multi-instance coverage follow the design verification plan.

## Phase 1 — Setup

- [ ] T001 Verify the existing local API, Redis, live, Web and Space setup and baseline test commands in `specs/001-live-coedit/quickstart.md`.
- [ ] T002 Define the default-off flag and ordered rollout capabilities in `apps/api/plane/app/views/page/coedit_capabilities.py` and `apps/live/src/env.ts`. Make the seven stages cumulative and server-controlled.

## Phase 2 — Foundation

- [ ] T003 [P] Define shared protocol types and fixtures for flagged handshake, binary envelopes, receipts, committed broadcasts and errors in `packages/editor/src/collaboration/protocol.ts` and `packages/editor/src/collaboration/protocol-fixtures.json` using `specs/001-live-coedit/contracts/interfaces.md`.
- [ ] T004 [P] Implement the authoritative live access decision and permission-mutation ordering boundary in `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/permissions/page.py`. Apply canonical page and project scope, fail closed and publish invalidations for grant, session and page changes. Implement `Session and presence.session principal`, `Session and presence.current grants and session validity`, and `Session and presence.canonical page` from `data-model.md`.
- [ ] T005 Implement locked co-edit state, journal and retained receipts in `apps/api/plane/db/models/page.py` and `apps/api/plane/app/views/page/coedit_store.py`. Generate the migration under `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt` with Django tooling. Implement `Collaborative page.Existing Page and project links`, `Collaborative page.one co-edit state per page`, `Collaborative page.head revision`, `Collaborative page.checkpoint revision and binary Yjs state`, `Collaborative page.compatible HTML/JSON projections`, `Collaborative page.activity timestamps`, and `Confirmed change.Page`, `Confirmed change.revision`, `Confirmed change.authenticated actor`, `Confirmed change.stable submission ID`, `Confirmed change.payload digest`, `Confirmed change.Yjs update bytes`, `Confirmed change.committed time`, and `Confirmed change.kind` from `data-model.md`.

## Phase 3 — US1 Edit a page together (P1, MVP)

**Goal** — Authorize concurrent editing and live reading with durable confirmation.

**Independent test** — Edit the same existing page on two live instances with a third read-only session. Verify convergence, write and read revocation, gap repair, restart durability, and flag-off fallback.

- [ ] T006 [P] [US1] Add access and append contract and persistence unit cases for scoped grants, active revocation, seed races, duplicate/conflicting submissions, rollback and commit failures in `apps/api/plane/tests/contract/app/test_page_live_access_app.py` and `apps/api/plane/tests/unit/test_coedit_store.py`.
- [ ] T007 [P] [US1] Add protocol unit and two-instance collaboration tests for viewer writes, spoofed identity, invalid/oversized updates, failed commits, dropped final notification, duplicate/reordered delivery, eviction/restart and flag-off in `apps/live/tests/lib/auth.test.ts` and `apps/live/tests/integration/hocuspocus-v3.test.ts`.
- [ ] T008 [US1] Wire flagged baseline, append, and bounded replay with a consistent high-water mark through `apps/api/plane/app/urls/page.py`, `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/views/page/coedit_store.py`. Recheck current write authority in the commit boundary and publish receipts only after commit.
- [ ] T009 [US1] Fence legacy content mutations, route supported internal edits through append, and keep legacy projections compatible through flag rollback in `apps/api/plane/app/views/page/base.py` and `apps/api/plane/bgtasks/page_transaction_task.py`. Audit other Page body writers before enabling the stage.
- [ ] T010 [US1] Gate mutation-bearing Hocuspocus frames on validated Yjs updates and durable append, including shared-field checks. Bind `Session and presence.connection ID` from `data-model.md` and enforce current authorization at entry, reconnect and protected delivery in `apps/live/src/lib/auth.ts`, `apps/live/src/hocuspocus.ts` and `apps/live/src/extensions/database.ts`.
- [ ] T011 [US1] Fan out only committed revisions and repair missing Redis notifications through periodic durable-head checks and replay in `apps/live/src/extensions/redis.ts`. Recover from checkpoints and journal after eviction or restart.
- [ ] T012 [US1] Select the flagged client handshake from page capabilities, apply baseline and committed broadcasts idempotently, reconcile revision gaps, and keep retryable submissions pending until receipt in `packages/editor/src/hooks/use-yjs-setup.ts` and `apps/web/components/pages/editor/editor-body.tsx`.

## Phase 4 — US2 See who is on the page (P2)

**Goal** — Share authorized presence and give published guests an anonymous count.

**Independent test** — Join as an editor, viewer, late reader and signed-out guest. Verify location updates, history expiry, timeout, revocation and guest payload isolation.

- [ ] T013 [P] [US2] Add authenticated presence contract and unit cases for server identity, location validation, deduplicated principals, expiry and revocation in `apps/live/tests/collaboration/presence.test.ts`.
- [ ] T014 [P] [US2] Add a published response contract test for verified audience, aggregate-only count and unpublished denial in `apps/api/plane/tests/contract/app/test_coedit_published_presence.py`.
- [ ] T015 [US2] Store active presence and recent events in Redis and authorize each delivery through the live session boundary in `apps/live/src/collaboration/presence.ts` and `apps/live/src/hocuspocus.ts`. Implement `Session and presence.display name`, `Session and presence.avatar`, `Session and presence.cursor`, `Session and presence.selection`, `Session and presence.section`, and `Session and presence.Recent events` including event kind and timestamp from `data-model.md`. Exclude email and send only location from clients.
- [ ] T016 [US2] Render participant and cursor/selection state and eligible recent section and join/leave activity in `apps/web/components/pages/editor/presence.tsx` and `apps/web/components/pages/editor/editor-body.tsx`.
- [ ] T017 [US2] Expose the distinct authorized principal count through the verified published read adapter in `apps/api/plane/app/views/page/coedit_published.py` and surface it in `apps/space/app/[workspaceSlug]/[projectId]/published-page-presence.tsx`. Keep guests outside authenticated awareness.

## Phase 5 — US3 Keep working offline (P3)

**Goal** — Retain and reconcile work across restarts, with recovery after denial.

**Independent test** — Restart after offline edits, simulate a week offline with intervening online edits, replay submissions and repeat after write revocation.

- [ ] T018 [P] [US3] Add editor outbox unit cases for account isolation, durable-before-retained status, restart, retry, duplicate receipt and denial recovery in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`.
- [ ] T019 [P] [US3] Add week-long outage and replay integration cases for the submission contract in `apps/live/tests/integration/coedit-offline.test.ts`.
- [ ] T020 [US3] Implement the IndexedDB outbox and receipt-driven transitions in `packages/editor/src/collaboration/pending-queue.ts` and `packages/editor/src/hooks/use-yjs-setup.ts`. Implement `Pending queue.Client workspace, account and page partition`, `Pending queue.local baseline`, `Pending queue.ordered submission IDs and update bytes`, `Pending queue.status`, and `Pending queue.confirmed resume token` from `data-model.md`. Retain failed work for account-local recovery and separate legacy page-only cache data.
- [ ] T021 [US3] Surface pending and failed status and recovery actions in `apps/web/components/pages/editor/offline-status.tsx` and mount them in `apps/web/components/pages/editor/editor-body.tsx`. Add localized labels under `packages/i18n/src/locales/en/common.json` and matching locale namespaces.
- [ ] T022 [US3] Publish mobile restart, retry, denial and account-local recovery fixtures and handoff in `specs/001-live-coedit/contracts/mobile-offline.md`, with the wire format in `packages/editor/src/collaboration/protocol-fixtures.json`.

## Phase 6 — US4 Reference current material across pages (P4)

**Goal** — Render current nested page and issue references under the active audience.

**Independent test** — Update an issue referenced through another page. Verify refresh and neutral placeholders for denied, missing, cyclic and fourth-hop targets. Reuse the same fixtures for history and PDF as those surfaces land.

- [ ] T023 [P] [US4] Add resolver contract and unit cases for audience scope, each hop, branch-local cycles, depth and conditional reauthorization in `apps/api/plane/tests/contract/app/test_coedit_embeds.py` and `apps/api/plane/tests/unit/test_coedit_embeds.py`.
- [ ] T024 [P] [US4] Add schema and renderer unit cases for insertion, identity-only serialization, freshness and placeholder rendering in `packages/editor/src/extensions/work-item-embed/__tests__/live-reference.test.ts`.
- [ ] T025 [US4] Implement current-source resolution and opaque freshness markers for signed-in, published and pinned-version callers in `apps/api/plane/app/views/page/coedit_embeds.py` and route the scoped read in `apps/api/plane/app/urls/page.py`. Implement the resolution invariants for `Live reference.source type and ID` from `data-model.md`.
- [ ] T026 [US4] Register reference-only page and issue nodes and insertion controls, and integrate conditional scoped refetch and the shared placeholder in `packages/editor/src/extensions/work-item-embed/extension.tsx` and `packages/editor/src/components/editors/document/page-renderer.tsx`. Implement the persisted shape of `Live reference.source type and ID` from `data-model.md`.

## Phase 7 — US5 Recover an earlier version (P5)

**Goal** — Save immutable versions and restore within the same confirmed revision stream.

**Independent test** — Run overlapping idle and periodic saves, inspect history as a reader, then restore as an editor during concurrent edits and verify the pre-restore state remains readable.

- [ ] T027 [P] [US5] Add list/detail/restore contract and snapshot unit tests for scoping, reader denial, retry deduplication, attribution and overlapping workers in `apps/api/plane/tests/contract/app/test_page_version_project_scope_app.py` and `apps/api/plane/tests/unit/test_coedit_versions.py`.
- [ ] T028 [P] [US5] Add live restore integration coverage for concurrent edits and pre-restore offline submissions using `apps/live/tests/integration/coedit-restore.test.ts`.
- [ ] T029 [US5] Extend PageVersion in `apps/api/plane/db/models/page.py` and schedule dirty-only five-minute and one-minute idle snapshots in `apps/api/plane/bgtasks/page_version_task.py`. Generate the migration under `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt`. Implement `Saved version.confirmed revision`, `Saved version.immutable binary and compatible content`, `Saved version.owner/provenance` and `Saved version.timestamp` from `data-model.md`.
- [ ] T030 [US5] Add scoped restore and receipt replay in `apps/api/plane/app/views/page/version.py`, `apps/api/plane/app/urls/page.py` and `apps/api/plane/app/views/page/coedit_store.py`. Preserve the prior head atomically, append a same-lineage restore update with restoring actor, and fan out as a committed revision. Adapt older versions from compatible content.
- [ ] T031 [US5] Wire history inspection and writer restore through `apps/web/store/pages/base-page.ts` and `apps/web/components/pages/editor/history.tsx`. Resolve historical reference identities through the US4 renderer using current access.

## Phase 8 — US6 Export a page as PDF (P6)

**Goal** — Render a confirmed page cut with permitted embeds, media and optional branded layout across all three audiences.

**Independent test** — Export the same rich fixture as default, branded, published and archive output. Compare content and styles, check placeholders, and verify default export after invalid and over-budget layouts.

- [ ] T032 [P] [US6] Add PDF request and layout contract and unit cases for entitlement, error fallback, deadlines and asset limits in `apps/live/tests/schema/pdf-export.test.ts` and `apps/live/tests/services/pdf-export/coedit-layout.test.ts`.
- [ ] T033 [P] [US6] Add default, branded, Portal and Vault render fixtures and scope checks in `apps/live/tests/integration/coedit-pdf.test.ts` and `specs/001-live-coedit/contracts/pdf-fixtures.json`.
- [ ] T034 [US6] Verify page, publication or archive-job authority at render time, pin the latest confirmed cut and resolve embeds under that same audience in `apps/api/plane/app/views/page/coedit_export.py` and `apps/live/src/controllers/pdf-export.controller.ts`. Implement `Export request and layout.Scoped requester`, `Export request and layout.page` and `Export request and layout.pinned confirmed revision` from `data-model.md`; keep output out of shared cross-scope caches.
- [ ] T035 [US6] Validate tenant-scoped entitlement and declarative layouts with an isolated one-second evaluation limit in `apps/live/src/schema/pdf-export.ts` and `apps/live/src/services/pdf-export/layout.ts`. Implement `Export request and layout.optional tenant/entitlement-scoped layout` from `data-model.md` and return actionable errors for unsupported fields and over-budget evaluation.
- [ ] T036 [US6] Mediate approved asset retrieval, including host, redirects, transfer, decode and time limits. Normalize images and diagrams and render authorized references, branded sections and placeholders in `apps/live/src/services/pdf-export/pdf-export.service.ts` and `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`. Implement `Export request and layout.resolved assets` from `data-model.md`.
- [ ] T037 [US6] Wire authenticated export and default fallback in `apps/web/components/pages/editor/toolbar/options-dropdown.tsx`. Connect the verified published download in `apps/space/app/[workspaceSlug]/[projectId]/published-page-download.tsx` and document the Portal and Vault adapters in `specs/001-live-coedit/contracts/pdf-integrations.md`.

## Phase 9 — US7 Catch up on an intermittent connection (P7)

**Goal** — Resume authorized mobile state through bounded HTTP replay or a fresh baseline.

**Independent test** — Catch up without a live session using current, retained, expired, missing, malformed and foreign tokens, replay a response twice, then repeat after read revocation.

- [ ] T038 [P] [US7] Add HTTP contract and token/replay unit cases covering pagination, exact token coverage, compaction boundaries, denial and token scope in `apps/api/plane/tests/contract/app/test_coedit_changes.py` and `apps/api/plane/tests/unit/test_coedit_resume.py`.
- [ ] T039 [P] [US7] Add client merge fixtures and unit cases for base64 replay, repeated batches and baseline merge with a pending outbox in `packages/editor/src/collaboration/__tests__/catch-up.test.ts`.
- [ ] T040 [US7] Implement the signed page-bound resume token and authorized changes endpoint in `apps/api/plane/app/views/page/coedit_changes.py` and `apps/api/plane/app/urls/page.py`. Return exact continuation state and consistent replay bounds, and use the contract response for each token class.
- [ ] T041 [US7] Schedule transactional checkpoint compaction for the seven-day journal retention target in `apps/api/plane/bgtasks/coedit_compaction_task.py` and `apps/api/plane/app/views/page/coedit_store.py`. Persist the covering checkpoint before deleting replay rows, retaining submission receipts and same-document merge metadata.
- [ ] T042 [US7] Publish the HTTP and WebSocket interoperability fixtures and harness directions in `specs/001-live-coedit/contracts/mobile-catch-up.md` and `packages/editor/src/collaboration/catch-up-fixtures.json`.

## Phase 10 — Polish and rollout validation

- [ ] T043 Add aggregate entry latency, convergence/loss and reconnect instrumentation without page payload or participant identity in `apps/live/src/collaboration/metrics.ts`, `apps/api/plane/app/views/page/live.py` and `packages/editor/src/hooks/use-yjs-setup.ts`.
- [ ] T044 Run targeted unit, contract and integration suites, repository checks, and the seven stage gates in order. Record SC-001 through SC-005 evidence, including representative load, week-long reconnects, all four export classes and first-attempt design-partner exercises in `specs/001-live-coedit/quickstart.md`.

## Dependencies and execution order

- Setup → Foundation → US1 → US2 → US3 → US4 → US5 → US6 → US7 → Polish is the rollout order. Within each story, write tests before the behavior they cover and follow implementation task order except for marked parallel work.
- US2 and US3 use the US1 session and commit flow. US4 consumes established audience and editor boundaries. US5 uses US1 durability and US4 resolution. US6 consumes US1 confirmed state, US2 published audience and US4 resolution. US7 uses US1 journal semantics and US3 client merge behavior. The US5 snapshot and restore flow shares the transaction boundary with US7 compaction.
- Complete each independent scenario at its stage. Run US4 history and export fixture cases when US5 and US6 expose those surfaces.

## Parallel execution examples

- Foundation — T003 protocol types and T004 API authorization after setup.
- US1 — T006 API tests and T007 live tests after foundation.
- US2 — T013 awareness tests and T014 published response tests.
- US3 — T018 editor outbox tests and T019 service replay tests.
- US4 — T023 resolver tests and T024 editor node tests.
- US5 — T027 API version tests and T028 live restore tests.
- US6 — T032 validation tests and T033 fixture and scope tests.
- US7 — T038 HTTP tests and T039 client merge tests.

## Implementation strategy

1. Deliver Setup, Foundation and US1 as the MVP behind the default-off flag. Verify two-instance convergence, active revocation, durable recovery and flag rollback.
2. Enable each subsequent stage only after its quickstart scenario passes. Run earlier scenarios again when a new stage shares their storage, authorization or rendering path.
3. Use the server contracts and conformance fixtures as the mobile and Vault handoff. This checkout contains the Web and Space integration points.
