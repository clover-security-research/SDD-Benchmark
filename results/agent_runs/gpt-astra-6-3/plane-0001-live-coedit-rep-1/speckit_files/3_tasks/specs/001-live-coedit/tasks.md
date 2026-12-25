# Tasks: Live Co-edit and Offline Sync

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [v1 interfaces](contracts/coedit.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths start at repository root. [P] marks independent work within a ready group. Story labels retain specification numbering. Field citations use the model's prose names. Run the independent acceptance checks with quickstart fixtures at each stage.

## Phase 1 — Setup

Prepare the existing workspaces for staged deployment.

- [ ] T001 [P] Declare default-off FEATURE_COEDIT and cumulative COEDIT_STAGE in apps/api/.env.example and apps/live/.env.example and parse Live limits in apps/live/src/env.ts
- [ ] T002 [P] Audit ws, Yjs and editor schema imports in apps/live/package.json and packages/editor/package.json, declare missing direct dependencies via pnpm-workspace.yaml catalogs or workspace:* and refresh pnpm-lock.yaml

## Phase 2 — Foundational prerequisites

Block story integration until authority, storage and protocol boundaries are available.

- [ ] T003 [P] Define scoped socket frames, capability stages, HTTP envelopes and error codes from contracts/coedit.md in packages/types/src/coedit.ts and export via packages/types/src/index.ts
- [ ] T004 [P] Implement Django capability discovery and stage guards for routes and workers in apps/api/plane/app/views/page/capabilities.py and apps/api/plane/app/urls/page.py with server settings in apps/api/plane/settings/common.py
- [ ] T005 [P] Implement Grants, Portal and Vault adapters in apps/api/plane/app/views/page/access.py with page-scoped read/write decisions, expiry and authoritative revisions advanced before logout, membership, grant or publication changes take effect
- [ ] T006 [P] Add page-scoped head constraints and locking keys in apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `CoeditHead.page`, `CoeditHead.generation`, `CoeditHead.position`, `CoeditHead.snapshot position`, `CoeditHead.earliest resumable position`, `CoeditHead.dirty_since`, `CoeditHead.last_edit_at`, `CoeditHead.mode`
- [ ] T007 Add ordered journal, uniqueness and permanent replay receipts in apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `Change.head`, `Change.page`, `Change.position`, `Change.change UUID`, `Change.authenticated actor`, `Change.accepted time`, `Change.kind`, `Change.base position`, `Change.original payload digest`, `Change.canonical Yjs delta`
- [ ] T008 Add compatible managed snapshots and uniqueness to PageVersion in apps/api/plane/db/models/page.py per [data-model.md](data-model.md) `Version.page`, `Version.position`, `Version.generation`, `Version.reason`, `Version.actor`, `Version.timestamp`, `Version.restore source`, `Version.full binary`, `Version.JSON`, `Version.HTML`, `Version.stripped body`
- [ ] T009 Generate additive schema via uv run python manage.py makemigrations db -n coedit_core from apps/api and include generated apps/api/migrations_lockfile.txt alongside apps/api/plane/db/migrations/
- [ ] T010 Implement session/CSRF handling and signed scoped position validation in apps/api/plane/app/views/page/protocol.py with v1 error mapping
- [ ] T011 Enforce Django stage ceilings and fresh join/reconnect authority in apps/live/src/lib/auth.ts, reuse valid decisions with revision checks before every outbound batch, discard stale buffers and downgrade or disconnect on changes, suspending on uncertainty

## Phase 3 — User Story 1 — Edit a page together (P1, MVP)

Merge authorized body edits durably across instances. **Independent check** Run quickstart 1 with two writers and a reader. Require identical formatted bodies after replay and restart, uninterrupted valid reads and no unauthorized writes.

### Implementation for User Story 1

- [ ] T012 [P] [US1] Implement verified snapshot plus continuous journal recovery, gap suspension and safe compaction retaining receipts and ancestry in apps/api/plane/app/views/page/recovery.py
- [ ] T013 [P] [US1] Build GC-disabled disposable Yjs candidates in apps/live/src/services/page/candidate.ts using TipTap schema, registered replica IDs and page roots. Reject invalid or foreign updates and stage missing dependencies without acknowledgement
- [ ] T014 [US1] Implement internal authenticated append in apps/api/plane/app/views/page/journal.py locking policy and head, checking mode and receipts before expected position, rejecting conflicting reuse and committing journal, dirty times and projections together before notification
- [ ] T015 [US1] Expose matching state/ and internal recovery/append routes in apps/api/plane/app/urls/page.py and apps/api/plane/app/views/page/live.py, restricting raw state to workspace readers
- [ ] T016 [US1] Drain legacy writes and seed once under lock from binary or validated JSON/HTML in apps/api/plane/app/views/page/base.py and apps/live/src/hocuspocus.ts. Fence legacy PATCH, provider and worker body saves while preserving metadata per [data-model.md](data-model.md) `Page.workspace`, `Page.project links`, `Page.publication`, `Page.description`
- [ ] T017 [US1] Mount origin-checked single-room /coedit/v1 in apps/live/src/server.ts and apps/live/src/controllers/coedit.ts. Authorize join, restrict guests to projections, reject viewer changes, retry stale candidates and confirm only durable commits
- [ ] T018 [US1] Implement Redis wakeups, ordered deduplication, missed-position repair and periodic head polling in apps/live/src/services/page/room.ts including restart and rightsChanged handling
- [ ] T019 [US1] Bind enabled web editors to authorized ready/applied frames and read-only controls in packages/editor/src/hooks/use-yjs-setup.ts and apps/web/components/pages/coedit.tsx, retaining legacy routing when disabled
- [ ] T020 [US1] Implement disable drain, head flush, room closure and legacy handoff in apps/api/plane/app/views/page/live.py and apps/live/src/services/page/room.ts. Preserve journals and reconcile intervening legacy edits as a tracked diff before resuming

## Phase 4 — User Story 3 — Work offline (P1)

Keep pending work on web and mobile browsers. **Independent check** Quickstart 3 must survive a week offline and restart, isolate switched accounts, merge once after lost receipts and retain blocked or volatile work with warnings.

### Implementation for User Story 3

- [ ] T021 [P] [US3] Implement protected account storage and atomic local edit/outbox persistence in packages/editor/src/coedit/device.ts per [data-model.md](data-model.md) `Device replica.authenticated account`, `Device replica.workspace`, `Device replica.page`, `Device replica.confirmed binary`, `Device replica.position`, `Device replica.generation`, `Device replica.ordered outbox`, `Device replica.UUID`, `Device replica.base`, `Device replica.dependencies`, `Device replica.update bytes`
- [ ] T022 [P] [US3] Model simultaneous offline/pending, synchronized, blocked and volatile counts in apps/web/store/coedit.ts with reason and close warning state
- [ ] T023 [US3] Restore cached editable bodies offline and replay dependencies via the original account socket after fresh authorization and catch-up in packages/editor/src/coedit/replay.ts. Retry indefinitely with bounded jitter, clear receipts individually and reconcile head before sync
- [ ] T024 [US3] Wire device lifecycle in packages/editor/src/hooks/use-yjs-setup.ts including logout key release, provider shutdown, account isolation, rollback retention, quota recovery and private branches for deletion or denied writes
- [ ] T025 [US3] Display accessible status, blocked reasons and volatile close warnings in apps/web/components/pages/coedit.tsx and mobile editor bindings in packages/editor/src/coedit/status.tsx

## Phase 5 — User Story 2 — See who is present (P2)

Show safe live and recent activity. **Independent check** Quickstart 2 must show relative selections, anonymized guests and immediate departure, expire recent entries at five minutes and stop delivery on unpublish.

### Implementation for User Story 2

- [ ] T026 [P] [US2] Build validated Redis leases, heartbeat expiry, disconnect cleanup and filtered recent reads in apps/live/src/services/page/presence.ts per [data-model.md](data-model.md) `Participant.connection`, `Participant.session`, `Participant.person or anonymous guest`, `Participant.page`, `Participant.rights`, `Participant.policy revision`, `Participant.expiry`, `Participant.section`, `Participant.relative anchor/head`, `Participant.visibility-safe identity key`, `Participant.heartbeat`, `Participant.server departure time`
- [ ] T027 [P] [US2] Build relative cursor and selection decorations and section tracking in packages/editor/src/coedit/presence.ts without writing awareness to content
- [ ] T028 [US2] Integrate join roster, presence and per-recipient updates in apps/live/src/controllers/coedit.ts with server-derived guest labels and visibility checks for name, avatar and email. Suppress raw awareness
- [ ] T029 [US2] Connect active and recent lists and viewer selections in apps/web/components/pages/coedit.tsx and apps/space/components/coedit.tsx using published projections only for guests

## Phase 6 — User Story 4 — Follow live references (P2)

Keep embedded content current and audience-specific. **Independent check** Quickstart 4 must refresh nested sources on open and fresh views, preserve siblings and show identical neutral blocks at cycles, denial, depth six and occurrence 101 without saved or guest leaks.

### Implementation for User Story 4

- [ ] T030 [P] [US4] Add durable historical mappings and reverse indexes in apps/api/plane/db/models/page.py and generate coedit_references migration with apps/api/migrations_lockfile.txt per [data-model.md](data-model.md) `Reference.stable node UUID`, `Reference.opaque handle`, `Reference.containing page`, `Reference.handle`, `Reference.source kind`, `Reference.source ID`, `Reference.section anchor`
- [ ] T031 [P] [US4] Define atomic read-only TipTap nodes and neutral legacy round-trip serialization in packages/editor/src/coedit/reference.ts
- [ ] T032 [US4] Register writer-only POST references/ with page, issue and section authorization in apps/api/plane/app/views/page/live.py and apps/api/plane/app/urls/page.py. Reject foreign handles at append in apps/api/plane/app/views/page/journal.py
- [ ] T033 [US4] Implement shared depth-first path-cycle and global occurrence traversal in apps/live/src/services/page/projection.ts per contracts/coedit.md with fresh audience checks and uniform Content unavailable blocks
- [ ] T034 [US4] Validate saves without persisting expansions in apps/live/src/services/page/candidate.ts and subscribe rooms to nested source and policy revisions in apps/live/src/services/page/room.ts. Reproject on join or invalidation and unsubscribe on close
- [ ] T035 [US4] Wire writer insertion and reader projection replacement in apps/web/components/pages/coedit.tsx and apps/space/components/coedit.tsx without exposing source identifiers

## Phase 7 — User Story 5 — Recover a version (P2)

Provide dated history and shared restore. **Independent check** Quickstart 5 must yield unique timed saves under worker races, reader preview only, attributed restore with pre-image and preserved concurrent and late additions.

### Implementation for User Story 5

- [ ] T036 [P] [US5] Schedule the earlier dirty or idle deadline in apps/api/plane/bgtasks/page_version_task.py and apps/api/plane/celery.py. Verify full snapshots, lock and compare captured head, retry stale work, reuse duplicates and exempt managed rows from legacy pruning
- [ ] T037 [P] [US5] Implement observed-base schema diff and shared late-update remapping in apps/live/src/services/page/restore.ts using stable blocks, relative anchors and deterministic surviving predecessors per data-model.md
- [ ] T038 [US5] Add paged newest-first versions/ and same-page detail routes in apps/api/plane/app/views/page/version.py and apps/api/plane/app/urls/page.py for workspace readers with current source projection
- [ ] T039 [US5] Implement writer restore POST in apps/api/plane/app/views/page/version.py via journal transaction, preserving original base across retries, operation receipts, immutable pre/post images, anchor mappings and attribution. Return both IDs and committed position
- [ ] T040 [US5] Route restore through ordered room delivery and apply persisted mappings to offline candidates in apps/live/src/services/page/candidate.ts and apps/live/src/services/page/room.ts
- [ ] T041 [US5] Expose dated browse, preview and writer restore with observed token and stable operation UUID in packages/services/src/coedit.ts and apps/web/components/pages/history.tsx

## Phase 8 — User Story 6 — Export a finished page (P2)

Deliver authorized point-in-time PDFs. **Independent check** Quickstart 6 requires all 20 comparisons to pass across audiences and no downloadable output after revocation or either evaluator limit.

### Implementation for User Story 6

- [ ] T042 [P] [US6] Persist private job lifecycle in apps/api/plane/db/models/page.py and generate coedit_exports migration with apps/api/migrations_lockfile.txt per [data-model.md](data-model.md) `Export.job ID`, `Export.requester`, `Export.audience binding`, `Export.page and source revisions`, `Export.policy revisions`, `Export.permitted layout ID`, `Export.status`, `Export.private object key`, `Export.expiry`
- [ ] T043 [P] [US6] Implement closed layout grammar and isolated evaluator in apps/live/src/lib/pdf/layout.ts and apps/live/src/lib/pdf/evaluator.ts per contracts/coedit.md, restricting computed fields and resources and killing on either budget breach
- [ ] T044 [P] [US6] Render frozen permitted trees via React PDF and Sharp in apps/live/src/services/pdf-export/coedit.ts with formatted diagrams, proportional media, approved destinations checked across redirects, attachment authorization and inline missing markers
- [ ] T045 [US6] Register exports/ POST and requester-bound exports/{id}/ status and download in apps/api/plane/app/urls/page.py and apps/api/plane/app/views/page/export.py for workspace, verified Portal and Vault audiences. Freeze authorized revisions and return 202
- [ ] T046 [US6] Run staged jobs in apps/api/plane/bgtasks/coedit_export.py using shared projection and approved layouts, excluding presence. Report failures, revoke stale results and clean expired or partial private objects
- [ ] T047 [US6] Reauthorize requester, publication, dependencies and attachments before private streaming in apps/api/plane/app/views/page/export.py and close legacy bypasses in apps/live/src/services/pdf-export/coedit.ts
- [ ] T048 [US6] Wire job submission, layout selection, polling, errors and authenticated downloads in packages/services/src/coedit.ts, apps/web/components/pages/export.tsx and apps/space/components/export.tsx

## Phase 9 — User Story 7 — Catch up on mobile (P3)

Resume short read sessions. **Independent check** Quickstart 7 must resume an interrupted batch without gaps or repeats, retain the current token on empty reads and preserve pending writes through refresh.

### Implementation for User Story 7

- [ ] T049 [P] [US7] Expose changes/ in apps/api/plane/app/urls/page.py and apps/api/plane/app/views/page/live.py with fresh access per request, strict ascending after pagination, next token and has_more, 400 for invalid scope or future and 410 refresh_required for unavailable history
- [ ] T050 [P] [US7] Implement typed state and changes clients in packages/services/src/coedit.ts with limit, cancellation and explicit v1 errors
- [ ] T051 [US7] Persist deltas and tokens atomically in packages/editor/src/coedit/device.ts and resume mobile reads in packages/editor/src/coedit/replay.ts. Deduplicate retries, refresh only confirmed state on 410 and keep pending writes on socket replay

## Phase 10 — Polish and cross-cutting concerns

Apply these checks to each affected increment before promotion.

- [ ] T052 [P] Localize states, placeholders and errors starting in packages/i18n/src/locales/en/coedit.json using the translate skill, register the namespace and ensure locale parity with sync:check
- [ ] T053 [P] Instrument anonymous decision latency, fanout, journal bytes, snapshot latency, queue age and convergence counters in apps/live/src/services/page/metrics.ts and apps/web/store/coedit.ts without logging identity or content
- [ ] T054 Verify headers, generated migration locks and package checks using specs/001-live-coedit/quickstart.md. Record stage evidence for disabled routing, rollback, access changes and SC-001–007 including separate latency percentiles, pilot counts and rolling 30-day denominators. Leave unmeasured gates pending

## Dependencies & Execution Order

Setup → foundation → US1 → {US3, US2}. US4 integrates both clients after US2 and US3. US5 requires US4 projections and US3 replay. US6 requires US4 projections. US7 requires US1 journal and US3 storage. All stories feed final verification.

Implement P1 offline support behind its gate. FR-001 requires promotion in the order US1 → US2 → US3 → US4 → US5 → US6 → US7. Run each numbered quickstart exercise and access checks before raising the ceiling. Keep the feature disabled by default.

Within each phase finish the opening parallel group before sequential integration. Serialize shared routes, migrations, editor hooks and service client edits across branches. Include repository-required unit coverage with each change using Django pytest or Vitest. Use fixture adapters only in tests. Generate migrations with the repository uv command and commit the generated lockfile with each migration.

## Parallel examples by story

| Story | Concurrent tasks after prerequisites |
| --- | --- |
| US1 | T012 recovery and T013 candidate validation |
| US3 | T021 device transactions and T022 status model |
| US2 | T026 leases and T027 decorations |
| US4 | T030 mappings and T031 nodes |
| US5 | T036 checkpoints and T037 restore diff |
| US6 | T042 jobs, T043 evaluator and T044 rendering |
| US7 | T049 HTTP route and T050 client against the contract |

## Implementation Strategy

Deliver T001–T020 as the shared editing MVP with applicable localization and metrics. Demonstrate cross-instance convergence and restart recovery before expanding access. Integrate one gated increment at a time. Apply T052–T054 throughout delivery and consolidate release evidence at the end. On rollback complete T020's drain before switching routes and retain schema and pending work.
