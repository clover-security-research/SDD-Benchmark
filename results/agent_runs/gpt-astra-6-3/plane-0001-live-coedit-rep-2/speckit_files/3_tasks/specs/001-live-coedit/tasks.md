# Tasks: Live Co-edit

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [sync](contracts/sync.md), [delivery](contracts/delivery.md) and [quickstart](quickstart.md).

## Format and path conventions

Paths are repository-relative and include proposed new modules. [P] marks independent work within a group. Use Vitest and Docker pytest. Write the listed tests first, confirm failure and require passing results plus the independent check before closing each story.

## Phase 1: Setup (shared infrastructure)
- [ ] T001 [P] Verify Node and pnpm prerequisites, declare missing ws, Yjs, PDF, Sharp and Vitest dependencies using catalog and workspace references and refresh the lock in `apps/live/package.json`, `packages/editor/package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`
- [ ] T002 [P] Configure two Live instances sharing Redis and Django, disabled defaults and test authority endpoints following quickstart.md in `docker-compose-local.yml`, `apps/api/.env.example`

## Phase 2: Foundational (blocking prerequisites)
- [ ] T003 [P] Define stage capabilities, versioned frames, decimal positions, base64 updates and typed failures from contracts/sync.md in `packages/types/src/coedit.ts`
- [ ] T004 [P] Seed control and staged workspaces, role matrix, publication and archive doubles with controllable invalidation in `apps/api/plane/tests/fixtures/coedit.py`
- [ ] T005 Expose server-owned cumulative FEATURE_COEDIT negotiation and reusable stage guards for every new endpoint, denying missing integrations in `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/urls/page.py`
- [ ] T006 Bind Grants and publication decisions to stored page metadata per data-model.md Participant.connection, Participant.principal, Participant.guest session, Participant.workspace, Participant.page, Participant.read/write scopes, Participant.profile visibility, Participant.publication, Participant.generation, Participant.decision epoch and Participant.expiry in `apps/api/plane/app/services/coedit_access.py`
- [ ] T007 Implement authenticated decision exchange and before-change barrier across replicas, fencing writes, dropping queued sends, terminating unreachable streams and suspending on lost continuity. Check epoch and expiry locally per action and delivery in `apps/live/src/services/authority.ts`, `apps/api/plane/app/services/coedit_access.py`
- [ ] T008 Verify stage isolation, spoofed identities, missing authority, downgrade, session expiry and publication withdrawal under queued traffic in `apps/api/plane/tests/test_coedit_access.py`

## Phase 3: User Story 1 - Edit a shared page together (Priority: P1)

**Goal** Converge rich text and titles across replicas with durable confirmation.

**Independent test** Open one page as two writers and a reader, edit overlapping passages and reopen after everyone leaves.

### Tests
- [ ] T009 [P] [US1] Cover sync append contract, simultaneous activation, stale generations, duplicate IDs, conflicting retries, rollback and crash boundaries in `apps/api/plane/tests/test_coedit_commit.py`
- [ ] T010 [P] [US1] Exercise join races, malformed and oversized frames, missing dependencies, gaps, dropped final hints and restart after ack in `apps/live/src/services/sync.test.ts`
- [ ] T011 [P] [US1] Verify two writers and reader converge on formatted same-offset inserts, moved blocks and delete/edit races with read-only downgrade in `packages/editor/src/hooks/coedit.test.ts`

### Implementation
- [ ] T012 [US1] Add additive schema, receipts, indexes and uniqueness per data-model.md Page.workspace, Page.project relationships, Page.name, Page.description_binary, Page.description_json, Page.description_html, Page.stripped text, Page.activation generation, Page.head, Page.last snapshot position, Page.dirty_since, Page.last_edit_at, PageChange.page, PageChange.position, PageChange.authenticated actor, PageChange.client change UUID, PageChange.payload digest, PageChange.binary delta, PageChange.kind, PageChange.source version and PageChange.commit time in `apps/api/plane/db/models/page.py`
- [ ] T013 [US1] Generate and apply the additive migration with pinned uv makemigrations db -n coedit_journal and verify generated graph in `apps/api/migrations_lockfile.txt`
- [ ] T014 [US1] Drain legacy rooms, fence delayed stores and initialize binary including title from existing state or JSON/HTML via generation compare-and-set in `apps/live/src/services/activation.ts`, `apps/live/src/extensions/database.ts`, `apps/live/src/extensions/title-sync.ts`
- [ ] T015 [US1] Gate legacy REST and title writes and expose service-only activation, coherent head, journal and append routes in `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/views/page/base.py`
- [ ] T016 [US1] Lock Page, check generation and authority, resolve receipt before base, atomically advance journal, projections and dirty times, notify after commit and serve only complete replay or full head in `apps/api/plane/app/services/coedit_commit.py`
- [ ] T017 [US1] Bound frames and decoded updates (initially 1 MiB), validate disposable Yjs clones against schema, roots, attributes, handles and permitted fields, derive projections and classify unresolved dependencies in `apps/live/src/lib/coedit-worker.ts`
- [ ] T018 [US1] Subscribe before head read, revalidate stale edits, ack only committed writes, drain ordered changes including sender and repair lost Redis hints via polling and reload in `apps/live/src/services/sync.ts`
- [ ] T019 [US1] Mount versioned ws route with join/reconnect authorization, stage checks, typed errors, reader downgrade, read-loss closure and sanitized publication refresh in `apps/live/src/controllers/coedit.ts`, `apps/live/src/server.ts`
- [ ] T020 [US1] Negotiate legacy or v1 provider, bind title and body, apply authorized state and ordered updates, track stable IDs and surface rejection in `packages/editor/src/hooks/use-yjs-setup.ts`, `packages/editor/src/hooks/coedit-provider.ts`
- [ ] T021 [US1] Wire provider into page editor and publication viewer entry points with capability-based controls and guest projections in `apps/web/components/pages/coedit.tsx`, `apps/space/components/coedit.tsx`
- [ ] T022 [US1] Implement rollback drain, generation bump and socket close, retain journal and reconcile subsequent legacy saves against retained lineage before reactivation with inert mirror placeholders in `apps/live/src/services/activation.ts`, `apps/api/plane/app/services/coedit_commit.py`

**Parallel example** Run T009 and T010 and T011 together before implementation.

## Phase 4: User Story 3 - Keep working offline (Priority: P1)

**Goal** Keep private drafts through offline restarts and merge after reauthorization.

**Independent test** Disconnect a prepared device, edit, restart it and interrupt the first reconnection.

### Tests
- [ ] T023 [P] [US3] Test ordered replay, predecessor retries, lost ack, remote origins, account isolation, read loss and quota failures in `packages/editor/src/hooks/outbox.test.ts`
- [ ] T024 [P] [US3] Exercise desktop and mobile offline reload after seven days, concurrent online edits, rollback and reactivation, denied replay and private recovery in `apps/web/tests/coedit-offline.spec.ts`

### Implementation
- [ ] T025 [US3] Implement portable IndexedDB transactions per data-model.md Local replica.account, Local replica.workspace, Local replica.page, Local replica.initial-sync marker, Local replica.confirmed binary, Local replica.position, Pending draft.UUID, Pending draft.causal order, Pending draft.delta, Pending draft.author-only recovery fragment, Pending draft.status and Pending draft.reason in `packages/editor/src/hooks/replica.ts`
- [ ] T026 [US3] Persist local origins before sending, reauthorize and merge without age cutoff, retry predecessors and transient failures with jitter, atomically retire confirmed effects and freeze edits on storage failure in `packages/editor/src/hooks/use-yjs-setup.ts`, `packages/editor/src/hooks/coedit-provider.ts`
- [ ] T027 [US3] Register staged mobile and desktop shell caching for previously synced pages, detach on logout and purge shared copies on read loss while isolating author drafts in `apps/web/public/coedit-sw.js`, `apps/web/hooks/use-coedit-shell.ts`
- [ ] T028 [US3] Bind MobX offline, syncing, saved and blocked states to editor with retry, unsaved warning and author-only copy or download in `apps/web/store/coedit.ts`, `apps/web/components/pages/coedit.tsx`

**Parallel example** Run T023 and T024 together before implementation.

## Phase 5: User Story 2 - See who is present (Priority: P2)

**Goal** Show live selections and recent visits within recipient permissions.

**Independent test** Join a published page as a member and a guest during and after a colleague's visit.

### Tests
- [ ] T029 [P] [US2] Test multi-connection leases, disconnect, event expiry, visible ranges and profile filtering on join and revocation in `apps/live/src/services/presence.test.ts`
- [ ] T030 [P] [US2] Verify cursor removal, relative selection movement and separation of recent events in `packages/editor/src/extensions/presence.test.ts`

### Implementation
- [ ] T031 [US2] Implement Redis leases and event expiry per data-model.md Presence.connection, Presence.page, Presence.audience, Presence.anchor, Presence.focus, Presence.section, Presence.heartbeat lease, Presence.arrival, Presence.departure and Presence.section events in `apps/live/src/services/presence.ts`
- [ ] T032 [US2] Validate reader positions and deliver separate current and recent streams with anonymous published coordinates, member profile and contact masks, immediate departure and barrier cleanup in `apps/live/src/controllers/coedit.ts`
- [ ] T033 [US2] Publish relative selections and viewing section, render cursors, participant list and recent activity on authorized surfaces in `packages/editor/src/extensions/presence.ts`, `apps/web/components/pages/coedit.tsx`, `apps/space/components/coedit.tsx`

**Parallel example** Run T029 and T030 together before implementation.

## Phase 6: User Story 4 - Mirror a page or issue (Priority: P2)

**Goal** Resolve live read-only references separately for each audience.

**Independent test** Change the issue and compare the brief for readers with different source permissions.

### Tests
- [ ] T034 [P] [US4] Verify creation and lookup contract, binding, denied and deleted equivalence and publication restrictions in `apps/api/plane/tests/test_mirrors.py`
- [ ] T035 [P] [US4] Exercise repeated siblings, typed cycles, hops five and six, nested issue updates and missed invalidations in `apps/live/src/services/mirrors.test.ts`

### Implementation
- [ ] T036 [US4] Add indexed bindings with generated migration per data-model.md Mirror.handle, Mirror.containing page, Mirror.target type and Mirror.target ID in `apps/api/plane/db/models/page.py`, `apps/api/migrations_lockfile.txt`
- [ ] T037 [US4] Register stage-gated POST and GET with writer and source checks, opaque handle allocation, immutable historical binding and uniform unavailable response in `apps/api/plane/app/views/page/mirrors.py`, `apps/api/plane/app/urls/page.py`
- [ ] T038 [US4] Resolve sanitized trees outside Yjs with per-edge authorization, path-local ancestry and depth checks, revision repair on reconnect and page, issue and policy subscriptions in `apps/live/src/services/mirrors.ts`
- [ ] T039 [US4] Register noneditable atom in browser and server schemas, validate page binding and preserve only handles in projections in `packages/editor/src/extensions/mirror.ts`, `apps/live/src/lib/coedit-worker.ts`
- [ ] T040 [US4] Wire writer insertion and live branch refresh into member and published views with metadata-free placeholders in `apps/web/components/pages/coedit.tsx`, `apps/space/components/coedit.tsx`

**Parallel example** Run T034 and T035 together before implementation.

## Phase 7: User Story 5 - Restore a previous version (Priority: P2)

**Goal** Compare snapshots and restore without losing concurrent edits.

**Independent test** Compare two saved versions and restore the earlier one with another writer present.

### Tests
- [ ] T041 [P] [US5] Test delivery history contract, cursor ties, foreign IDs, legacy rows, timer races, retention, stale base and duplicate restore in `apps/api/plane/tests/test_coedit_versions.py`
- [ ] T042 [P] [US5] Verify concurrent additions survive removed containers, references remain live and all readers converge in `apps/live/src/services/restore.test.ts`

### Implementation
- [ ] T043 [US5] Generate indexed snapshot migration per data-model.md PageVersion.page, PageVersion.position, PageVersion.title, PageVersion.trigger, PageVersion.timestamps, PageVersion.ID and PageVersion.full projections in `apps/api/plane/db/models/page.py`, `apps/api/migrations_lockfile.txt`
- [ ] T044 [US5] Schedule dirty scans at five minutes or one idle minute, replace competing writers, recheck locked head, clear matching dirtiness and prune only safe checkpointed payloads retaining receipts and causal state in `apps/api/plane/bgtasks/page_version_task.py`
- [ ] T045 [US5] Compute one observed-base Yjs diff using stable blocks and relative ranges, preserve atoms and uncaptured fields, rebase same delta and rescue concurrent additions before validation in `apps/live/src/services/restore.ts`
- [ ] T046 [US5] Implement authorized newest-first paging, current-audience preview and UUID restore with 409 on missing base, atomic pre-state snapshot and journal broadcast in `apps/api/plane/app/views/page/version.py`, `apps/api/plane/app/urls/page.py`
- [ ] T047 [US5] Wire side-by-side comparison, live mirror resolution, writer restore and conflict refresh into page history in `apps/web/components/pages/history.tsx`

**Parallel example** Run T041 and T042 together before implementation.

## Phase 8: User Story 6 - Share a faithful PDF (Priority: P2)

**Goal** Deliver consistent authorized PDFs with bounded media and enterprise styling.

**Independent test** Compare a branded PDF, a Portal download and a Vault rendering with their respective authorized views.

### Tests
- [ ] T048 [P] [US6] Test delivery job, status and file contracts across members, Portal and Vault including changed rights and dependency revisions in `apps/api/plane/tests/test_coedit_exports.py`
- [ ] T049 [P] [US6] Cover visual fixtures, redirects, media budgets, forbidden directives, layout isolation and explicit standard retry in `apps/live/src/lib/pdf/coedit.test.ts`

### Implementation
- [ ] T050 [US6] Generate job and layout migration per data-model.md Export.job ID, Export.requester, Export.intended audience, Export.page, Export.position, Export.layout revision, Export.source revision manifest, Export.status, Export.private artifact key, Layout.workspace, Layout.revision, Layout.cover, Layout.header, Layout.footer, Layout.section rules and Layout.field tokens in `apps/api/plane/db/models/page.py`, `apps/api/migrations_lockfile.txt`
- [ ] T051 [US6] Register staged job, status and private streaming endpoints with verified Portal entitlement and service-only Vault adapter, recheck dependencies before delivery and invalidate and regenerate narrowed output in `apps/api/plane/app/views/page/exports.py`, `apps/api/plane/app/urls/page.py`
- [ ] T052 [US6] Implement scoped attachments and approved HTTPS retrieval with pinned public destinations per redirect, isolated credential-free egress, type and pixel checks, aggregate time and byte limits and labeled omissions in `apps/live/src/lib/pdf/media.ts`
- [ ] T053 [US6] Validate enterprise styles and substitutions, isolate evaluation without file or network access under delivery budgets and return field-specific 422 or actionable runtime failure in `apps/live/src/lib/pdf/layout.ts`
- [ ] T054 [US6] Queue rendering, pin consistent root and mirror revisions with retry, render paginated selectable React PDF text, proportional Sharp images and isolated diagrams, persist private artifact and job transitions in `apps/live/src/controllers/coedit-pdf.ts`, `apps/api/plane/bgtasks/coedit_export.py`
- [ ] T055 [US6] Connect member layout selection and permitted published downloads to job progress, failure details and explicit standard retry in `apps/web/components/pages/export.tsx`, `apps/space/components/export.tsx`

**Parallel example** Run T048 and T049 together before implementation.

## Phase 9: User Story 7 - Catch up over intermittent mobile connectivity (Priority: P3)

**Goal** Catch up over HTTP without skipping committed changes.

**Independent test** Save a page position in its change history, make three changes elsewhere and request catch-up twice.

### Tests
- [ ] T056 [P] [US7] Verify sync state and changes contract, three then zero results, 100-entry boundaries under writes, authentication, foreign, future, invalid, pruned and discontinuous cursors in `apps/api/plane/tests/test_coedit_mobile.py`
- [ ] T057 [P] [US7] Test interrupted batches and fresh-copy recovery with outstanding drafts in `packages/services/src/coedit.test.ts`

### Implementation
- [ ] T058 [US7] Register staged workspace-reader state and ascending exclusive changes routes with nonexpiring signed page cursors, bounded contiguous batches, unchanged empty cursor, 401, uniform 404 and nonadvancing 409 fresh_copy_required in `apps/api/plane/app/views/page/mobile.py`, `apps/api/plane/app/urls/page.py`
- [ ] T059 [US7] Expose typed state and changes calls, pagination and fresh-copy outcomes for intermittent clients in `packages/services/src/coedit.ts`, `packages/types/src/coedit.ts`
- [ ] T060 [US7] Integrate mobile catch-up, persist each batch and cursor atomically, rebuild on 409 and reapply pending work through authorized writer protocol in `packages/editor/src/hooks/replica.ts`, `apps/web/hooks/use-coedit-shell.ts`

**Parallel example** Run T056 and T057 together before implementation.

## Phase 10: Polish and cross-cutting concerns
- [ ] T061 [P] Localize new controls, statuses and errors with translate workflow, synchronize all locale counterparts and run sync:check in `packages/i18n/src/locales/en/common.json`
- [ ] T062 [P] Instrument redacted decision and remote-display histograms, divergence and repair counts and eligible offline batches counting retries once in `apps/live/src/services/coedit-metrics.ts`, `apps/web/store/coedit.ts`
- [ ] T063 Run listed suites, formatting, lint, types, migration and copyright checks, then all seven staged scenarios including disabled controls and rollback. Record results and verify production authority handshakes before activation in `specs/001-live-coedit/quickstart.md`
- [ ] T064 Record SC-001–006 evidence including beta denominators, week-old batches, ten-person latency, zero disclosure matrix and reviewer signoff for every PDF fixture. Keep unmet release gates open in `specs/001-live-coedit/quickstart.md`

## Dependencies & Execution Order

Setup → foundation → US1. After US1, US3, US2, US4 and US7 can develop against the shared protocol. US7 browser recovery requires US3. US5 and US6 reuse US4 resolution and can proceed independently after it. Serialize shared controller, editor and model changes, generating each migration against the latest graph. Finish all stories before final validation.

## Implementation Strategy

### MVP first

Validate US1 alone in a flagged workspace through T022, including restart and rollback. Keep later capabilities disabled.

### Incremental delivery

Phase order follows story priority. Activation follows FR-001 strictly, US1 → US2 → US3 → US4 → US5 → US6 → US7. Test each increment with earlier stages enabled and later routes denied. Exercise offline rollback with a retained draft once US3 lands.

### Parallel team strategy

Use the parallel examples above for independent fixtures and tests. Coordinate API and Live interfaces before wiring clients. Use session and CSRF protection for browser mutations, service authentication internally, typed errors and redacted logs. Apply repository copyright headers, Propel and Blocks conventions throughout.
