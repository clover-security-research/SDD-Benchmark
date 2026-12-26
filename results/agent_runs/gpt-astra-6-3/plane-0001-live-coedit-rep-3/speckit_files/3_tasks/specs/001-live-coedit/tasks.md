# Tasks: Live Co-edit

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [records](data-model.md), [interfaces](contracts/coedit.md) and [validation](quickstart.md).

Paths start at repository root. [P] marks independent tasks within a batch. Record citations use the model's prose record names and field labels, with spaces preserved. Apply record-wide invariants and composite keys together. Use COPYRIGHT.txt for new Python and TypeScript files. Include unit coverage with each implementation per the repository guide and use the contract checks below for the specified trials.


## Phase 1: Setup

Prepare the feature environment and shared fixtures.

- [ ] T001 Check tool versions and bootstrap the disposable two-instance stack from specs/001-live-coedit/quickstart.md using docker-compose-local.yml and separate Live ports.
- [ ] T002 [P] Prepare allow, deny and unavailable Grants, Portal and Vault fixtures with scoped users and pages in apps/api/plane/tests/coedit/conftest.py.
- [ ] T003 [P] Build reusable two-instance Yjs fixtures with delayed delivery, duplicate messages and process interruption in apps/live/src/test/coedit-fixtures.ts.

## Phase 2: Foundational prerequisites

Complete before any story. Keep disabled installations on the legacy path.

- [ ] T004 [P] Define coedit-v1 frames, capabilities, cursor and error types from contracts/coedit.md in packages/types/src/coedit.ts and expose via packages/types/src/index.ts.
- [ ] T005 [P] Read FEATURE_COEDIT and the ordered release stage in apps/api/plane/app/views/page/live.py and apps/live/src/hocuspocus.ts, defaulting off and negotiating only mutually enabled capabilities.
- [ ] T006 [P] Add nullable rollout fields and due index to apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `Collaborative page.Page UUID`, `Collaborative page.active ProjectPage`, `Collaborative page.workspace`, `Collaborative page.generation`, `Collaborative page.head revision`, `Collaborative page.checkpoint revision`, `Collaborative page.last change time`, `Collaborative page.next save deadline`, `Collaborative page.binary`, `Collaborative page.title`, `Collaborative page.JSON`, `Collaborative page.HTML`, `Collaborative page.stripped projections`.
- [ ] T007 Add journal constraints and ordered replay index in apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `Accepted change.Page FK`, `Accepted change.revision`, `Accepted change.author`, `Accepted change.client operation UUID`, `Accepted change.payload digest`, `Accepted change.Yjs bytes`, `Accepted change.commit time`, `Accepted change.kind`.
- [ ] T008 Generate additive migrations under apps/api/plane/db/migrations/ with uv 0.12.21 and manage.py makemigrations db -n coedit_stream from apps/api, reviewing generated apps/api/migrations_lockfile.txt and testing legacy rows. Repeat this generation procedure for subsequent model changes with distinct names.
- [ ] T009 Implement shared current-scope Grants and publication checks, HTTP status mapping, CSRF and private cache policy in apps/api/plane/app/views/page/coedit_access.py and register scoped routes as added in apps/api/plane/app/urls/page.py.

## Phase 3: User Story 1 - Edit a page together (Priority: P1) — MVP

**Goal** Converge concurrent edits and recover acknowledged work.

**Independent test** Route two writers and a reader through two instances. Race first open and same-paragraph edits, reject invalid and reader input, interrupt Redis and restart before checkpoint. Both words must survive once. Reconnect after changing rights.


### Contract checks

- [ ] T010 [P] [US1] Cover generation fencing, duplicate receipts, stale heads, atomic failures and scoped state reads in apps/api/plane/tests/coedit/test_stream.py.
- [ ] T011 [P] [US1] Cover join races, warm-room denial, reordered delivery, block deletion races, malformed and oversized frames and crash recovery in apps/live/src/test/stream.test.ts.

### Implementation

- [ ] T012 [US1] Bind fresh verified page grants before room load in apps/api/plane/app/views/page/live.py and apps/live/src/lib/auth.ts, checking origins and service credentials and denying unknown decisions.
- [ ] T013 [US1] Drain rooms and finish saves on transitions in apps/live/src/hocuspocus.ts and apps/live/src/extensions/database.ts. Fence old generations and bypass legacy content, title and version writes for migrated pages in apps/api/plane/app/views/page/base.py and apps/api/plane/bgtasks/page_version_task.py while retaining metadata updates.
- [ ] T014 [US1] Seed once under lock from binary or converted title and HTML with stable block IDs in apps/live/src/extensions/coedit.ts and apps/api/plane/app/views/page/coedit.py. Serve authorized GET coedit/state/ with page-bound cursor and internal checkpoint plus contiguous tail reads.
- [ ] T015 [US1] Implement authenticated append in apps/api/plane/app/views/page/coedit.py with locked scope and generation checks, duplicate digest comparison before head check, atomic journal and projections, dirty deadlines and postcommit Redis notification.
- [ ] T016 [US1] Intercept frames before Hocuspocus sync in apps/live/src/hocuspocus.ts and apps/live/src/extensions/coedit.ts. Suppress default awareness and writes, validate writer scope, size, roots, dependencies, schema and references on a clone, retry stale heads and isolate sender errors. Ack only durable commits.
- [ ] T017 [US1] Subscribe before snapshot in apps/live/src/extensions/coedit.ts, verify checkpoint or seed replay against binary, reconcile joins, poll for missed notifications and broadcast contiguous deduplicated commits with capability-aware joined payloads.
- [ ] T018 [US1] Wire title and body editing, reader mode, sequential operation IDs, durable receipts, gap recovery and rejected-state rebuilding with retained unsent edits in packages/editor/src/hooks/use-yjs-setup.ts and apps/web/components/pages/editor/editor-body.tsx.
- [ ] T019 [US1] Exercise rollback in apps/api/plane/app/views/page/coedit.py and apps/live/src/extensions/coedit.ts by draining, serving compatible projections and reconciling legacy changes into existing lineage on reactivation without losing receipts or pending work.

## Phase 4: User Story 3 - Finish work offline (Priority: P1)

**Goal** Retain and merge disconnected work on desktop and mobile web.

**Independent test** Restart offline after editing a saved page, simulate a week and interrupt replay after commit. Retry twice and verify both authors’ edits once. Switch accounts and simulate denial and deletion to verify isolation and retained work.


### Contract checks

- [ ] T020 [P] [US3] Test local transaction interruption, stale mirror recovery, account isolation and receipt replay in packages/editor/src/hooks/outbox.test.ts.
- [ ] T021 [P] [US3] Test offline shell restart, unlock and status transitions in apps/web/store/coedit-offline.test.ts.

### Implementation

- [ ] T022 [US3] Implement transactional IndexedDB storage in packages/editor/src/hooks/outbox.ts per [data-model.md](data-model.md) `Pending change.installation`, `Pending change.account`, `Pending change.workspace`, `Pending change.page`, `Pending change.operation UUID`, `Pending change.ordered bytes`, `Pending change.base cursor`, `Pending change.local sequence`, `Pending change.state`, `Pending change.reason`. Commit local user edits with recoverable state before reporting saved and rebuild from confirmed base plus queue.
- [ ] T023 [US3] Scope mirrors in packages/editor/src/hooks/use-yjs-setup.ts, exclude unverified legacy caches, close handles and clear memory on logout and restore only the last authenticated account after local unlock.
- [ ] T024 [US3] Cache versioned static assets only in apps/web/public/coedit-sw.js and register offline startup for previously saved pages in apps/web/components/pages/editor/editor-body.tsx.
- [ ] T025 [US3] Implement fresh-authorized ordered replay of any age, matching receipt removal, interruption backoff and stopped retries with retained copies until access returns in apps/web/store/coedit-offline.ts and packages/editor/src/hooks/use-yjs-setup.ts.
- [ ] T026 [US3] Display offline, syncing, synced and failed states with actionable denial and deletion explanations in apps/web/components/pages/editor/editor-body.tsx and localize via packages/i18n/src/locales/en/coedit.json and matching locales.

## Phase 5: User Story 2 - See who is present (Priority: P2)

**Goal** Show permitted active and recent presence.

**Independent test** Join late as reader and guest during a selection. Check masking and section mapping, close tabs individually and expire leases. Confirm departure and five-minute recent expiry.


### Contract checks

- [ ] T027 [P] [US2] Test joined roster, filtered deltas, session expiry and multi-tab leases across instances in apps/live/src/test/presence.test.ts.
- [ ] T028 [P] [US2] Test relative cursor and selection movement through edits in packages/editor/src/hooks/presence.test.ts.

### Implementation

- [ ] T029 [US2] Implement validated Redis presence, 15-second heartbeats, 45-second leases, disconnect cleanup and identity aggregation in apps/live/src/extensions/presence.ts per [data-model.md](data-model.md) `Participant.page`, `Participant.connection`, `Participant.server identity`, `Participant.guest alias`, `Participant.immutable grant`, `Participant.relative anchor`, `Participant.head`, `Participant.viewed section`, `Participant.heartbeat`, `Participant.last activity`.
- [ ] T030 [US2] Filter name, avatar, email and positions per viewer for initial roster and deltas in apps/live/src/hocuspocus.ts and apps/live/src/extensions/presence.ts. Send guests only sanitized published content and mapped sections with anonymous identities.
- [ ] T031 [US2] Render active and recent lists, cursors, selections and viewed sections and publish reader movement in packages/editor/src/hooks/presence.ts, apps/web/components/pages/editor/editor-body.tsx and apps/space/components/coedit-presence.tsx. Mount the guest component in the published page view under apps/space/.

## Phase 6: User Story 4 - Follow a live reference (Priority: P2)

**Goal** Keep nested page and issue references current for each audience.

**Independent test** Change a nested issue and compare open and late views for permitted and restricted readers and guests. Inspect responses for hidden metadata and verify readable siblings survive cycles, deletion and hop six.


### Contract checks

- [ ] T032 [P] [US4] Cover reachable-key authorization, insertion and visibility changes in apps/api/plane/tests/coedit/test_references.py.
- [ ] T033 [P] [US4] Cover path-local depth, cycles, sibling reuse, stale subscriptions and audience separation in apps/live/src/test/references.test.ts.

### Implementation

- [ ] T034 [US4] Store scoped mappings in apps/api/plane/db/models/page.py and generate coedit_references migration following T008. Validate writer insertion, preserve existing keys and implement GET coedit/references/{key}/ in apps/api/plane/app/views/page/references.py per [data-model.md](data-model.md) `Embed.stable node ID`, `Embed.source kind`, `Embed.opaque reference key`.
- [ ] T035 [US4] Implement shared audience resolver in apps/live/src/services/references.ts with authoritative issue reads, per-hop checks, path-local recursion, request-local memoization and uniform neutral placeholders. Connect scoped HTTP and published projections in apps/api/plane/space/views/coedit.py and apps/api/plane/app/views/page/references.py.
- [ ] T036 [US4] Add writer insertion and read-only atomic node round trips without expanded content in packages/editor/src/extensions/coedit-reference.ts and register in packages/editor/src/hooks/use-yjs-setup.ts. Require valid mappings during admission in apps/live/src/extensions/coedit.ts.
- [ ] T037 [US4] Publish postcommit page, issue, deletion and visibility invalidations through apps/api/plane/bgtasks/coedit_references.py wired to source mutations. Maintain reverse subscriptions in apps/live/src/extensions/references.ts, refresh affected branches, rebuild on reconnect and periodically reconcile web and Space views through packages/editor/src/extensions/coedit-reference.ts.

## Phase 7: User Story 5 - Recover an earlier version (Priority: P2)

**Goal** Browse, compare and restore retained versions.

**Independent test** Race checkpoint workers after continuous and idle edits. Restore alone for exact content and again during a concurrent note and offline return. Verify convergence, actor, time, prior history and reader denial.


### Contract checks

- [ ] T038 [P] [US5] Test timer races, writer-only list, detail and restore, retention and request retries in apps/api/plane/tests/coedit/test_history.py.
- [ ] T039 [P] [US5] Test stable identities, identical restores, surviving insertions, deleted blocks and offline replay in apps/live/src/test/restore.test.ts.

### Implementation

- [ ] T040 [US5] Extend PageVersion in apps/api/plane/db/models/page.py and generate coedit_versions migration following T008 per [data-model.md](data-model.md) `Saved version.full projections`, `Saved version.revision`, `Saved version.server timestamp`, `Saved version.actor`, `Saved version.restored-from version identifier`.
- [ ] T041 [US5] Schedule Celery scans in apps/api/plane/bgtasks/page_version_task.py, taking the earlier dirty or idle deadline from data-model.md. Lock and recheck before saving once, preserve receipts and apply workspace retention.
- [ ] T042 [US5] Expose writer-only dated versions/ and versions/{id}/ with current authorized projections in apps/api/plane/app/views/page/version.py.
- [ ] T043 [US5] Compute structural Yjs restore against the observed head in apps/live/src/services/restore.ts, preserving unchanged identities and reference keys. Reapply the same transaction on contention following data-model.md deletion and sibling rules.
- [ ] T044 [US5] Implement POST versions/{id}/restore/ in apps/api/plane/app/views/page/version.py with current writer checks, operation deduplication, locked outstanding checkpoint, restore append and result checkpoint even for identical content. Return revision and version ID and broadcast after commit.
- [ ] T045 [US5] Connect history browsing, preview, comparison and restore to the editor in packages/services/src/coedit.ts and apps/web/components/pages/editor/editor-body.tsx.

## Phase 8: User Story 6 - Share a faithful PDF (Priority: P2)

**Goal** Produce audience-correct default and enterprise PDFs.

**Independent test** Compare multi-page exports for page, Portal and Vault recipients against their views. Verify reading order, branding, missing media, restricted sources, revocation and default retry after invalid or timed-out layouts.


### Contract checks

- [ ] T046 [P] [US6] Test create, status, delivery, expiry, entitlement and recipient denial in apps/api/plane/tests/coedit/test_exports.py.
- [ ] T047 [P] [US6] Build visual fixtures and test isolated layout failures, media limits and rendering in apps/live/src/services/pdf-export/coedit.test.ts.

### Implementation

- [ ] T048 [US6] Persist export lifecycle and generate coedit_exports migration following T008 in apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `Export.Job ID`, `Export.page revision`, `Export.requesting identity`, `Export.recipient scope`, `Export.layout version`, `Export.pinned source revisions`, `Export.status`, `Export.private object key`, `Export.expiry`.
- [ ] T049 [US6] Implement POST coedit/exports/ and GET coedit/exports/{id}/ in apps/api/plane/app/views/page/exports.py, queue accepted jobs, verify reader, enabled Portal or trusted Vault audience, deny unknown policies and recheck all visibility before private delivery. Discard unauthorized results.
- [ ] T050 [US6] Pin root and each permitted source once per job using the shared resolver in apps/live/src/services/pdf-export/pdf-export.service.ts. Update job state, store private results and clean expired objects through apps/api/plane/bgtasks/coedit_exports.py.
- [ ] T051 [P] [US6] Implement bounded public retrieval with destination and redirect checks, authorized Plane asset IDs, Sharp decode limits and inline omissions in apps/live/src/lib/pdf/media.ts.
- [ ] T052 [P] [US6] Validate entitled closed Zod layouts in apps/live/src/schema/coedit-layout.ts and evaluate permitted substitutions in apps/live/src/lib/pdf/layout-worker.ts with memory isolation, no file or network access and two-second computation cutoff.
- [ ] T053 [US6] Integrate media and layout into apps/live/src/services/pdf-export/pdf-export.service.ts with React PDF styles, proportional images, offline diagrams, repeated table headers, pagination, covers, headers, footers and section styles.
- [ ] T054 [US6] Wire layout selection, polling, downloads, invalid_layout and layout_timeout explanations and default retry in packages/services/src/coedit.ts and apps/web/components/pages/editor/editor-body.tsx. Connect published downloads and archive requests in apps/api/plane/space/views/coedit.py and apps/api/plane/app/views/page/exports.py.

## Phase 9: User Story 7 - Catch up over intermittent connections (Priority: P3)

**Goal** Refresh mobile pages without a persistent socket.

**Independent test** Commit three changes after saving a cursor. Refresh twice for three then zero changes. Interrupt application, revoke read access and try invalid cursors. Confirm unchanged position on failure and preserved pending edits on reload.


### Contract checks

- [ ] T055 [P] [US7] Test access before cursor validation, concurrent commits, current ranges and reload_required responses in apps/api/plane/tests/coedit/test_refresh.py.
- [ ] T056 [P] [US7] Test partial streams, gaps, staging failure and pending overlays in packages/editor/src/hooks/refresh.test.ts.

### Implementation

- [ ] T057 [US7] Implement GET coedit/changes/ in apps/api/plane/app/views/page/coedit.py with fresh read checks, 409 reload_required for malformed, unknown, future or foreign cursors and ordered streaming after cursor through captured latest inclusive, including empty results.
- [ ] T058 [US7] Expose state and changes in packages/services/src/coedit.ts and stage contiguous updates in packages/editor/src/hooks/refresh.ts. Atomically persist confirmed state and cursor only on complete success, reload invalid bases separately and overlay the original account’s queue.
- [ ] T059 [US7] Connect socket-free mobile refresh, access errors and current audience reference resolution in apps/web/components/pages/editor/editor-body.tsx.

## Phase 10: Polish & cross-cutting concerns

Apply relevant gates before promoting each stage.

- [ ] T060 [P] Instrument access, commit, movement, retry, failure and convergence metrics by stage in apps/live/src/hocuspocus.ts and apps/web/store/coedit-offline.ts without document or profile data.
- [ ] T061 [P] Measure journal growth and projection write amplification in apps/api/plane/app/views/page/coedit.py and verify checkpoint retention leaves long-offline replay intact.
- [ ] T062 Audit UI strings with the translate skill across packages/i18n/src/locales/en/coedit.json and every locale, register the namespace and run pnpm --filter=@plane/i18n sync:check.
- [ ] T063 Run automated checks and all trials in specs/001-live-coedit/quickstart.md including disabled behavior, rollback and two-instance recovery. Record denominators, distributions, visual comparisons, ten-writer restore results and audience matrix for SC-001 through SC-007. Block promotion on any failure.

## Dependencies & Execution Order

Setup → foundation → US1 → {US3, US2} → US4 → US5 → US6 → US7 → final verification.

US2 and US3 can use separate fixtures after US1. Serialize shared editor changes. US4 integrates published and offline views. US5 and US6 consume US4 projections. US7 reuses US1 cursors, US3 storage and US4 display. The US5 → US6 → US7 sequence follows release policy. Run each phase's checks first, implement in listed order outside parallel batches, then repeat its independent test.

## Parallel examples by user story

| Story | Independent work |
|---|---|
| US1 | T010 API ordering alongside T011 Live recovery |
| US2 | T027 leases alongside T028 cursor mapping |
| US3 | T020 storage alongside T021 offline startup |
| US4 | T032 authorization alongside T033 recursive rendering |
| US5 | T038 history API alongside T039 structural restore |
| US6 | T046 jobs alongside T047 visual fixtures, then T051 media alongside T052 layouts after T050 |
| US7 | T055 ranges alongside T056 staged application |

## Implementation Strategy

Deliver T001–T019 as the shared-editing MVP behind the flag. Run applicable T060–T063 checks before enabling it. Develop offline work early because it is P1. Keep it gated until presence ships. Promote only in FR-001 order, US1 → US2 → US3 → US4 → US5 → US6 → US7. Repeat earlier trials after each increment and rehearse rollback before widening access.
