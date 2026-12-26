---
description: "Implementation tasks for Live Co-edit"
---

# Tasks: Live Co-edit

Use [spec.md](spec.md) for acceptance criteria, [plan.md](plan.md) and [research.md](research.md) for design decisions, and [contracts/coedit.md](contracts/coedit.md) for wire behavior. Paths are repository-relative. Model citations use the record and field descriptions in the [data model](data-model.md). New source files follow the repository copyright and package conventions.

## Phase 1: Setup

- [X] T001 [P] Add the default-off FEATURE_COEDIT setting and ordered per-cohort stage configuration in `apps/api/plane/settings/common.py`. Expose only enabled, compatible capabilities to clients through the page access response.
- [X] T002 [P] Build reusable formatted-page, two-instance, writer/viewer and audience fixtures in `apps/live/tests/fixtures/coedit.ts` using the trials in `specs/001-live-coedit/quickstart.md`.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Define discriminated submit, ack, committed, rejection, baseline, capability and stage negotiation types from the wire contract in `packages/types/src/coedit.ts` and export them from `packages/types/src/index.ts`.
- [X] T004 [P] Add the page head, update log and independent retry receipts to `apps/api/plane/db/models/page.py`. Generate additive migrations using makemigrations and include its generated `apps/api/migrations_lockfile.txt`. Apply [data-model.md](data-model.md) fields `Page head.unique page FK`, `Page head.mode`, `Page head.monotonically increasing sequence`, `Page head.durable checkpoint binary`, `Page head.checkpoint sequence`, `Page head.current projection`, `Page head.earliest available delta`, `Page head.last change and capture times`. Apply [data-model.md](data-model.md) fields `Committed change / receipt.page FK`, `Committed change / receipt.contiguous sequence`, `Committed change / receipt.actor`, `Committed change / receipt.client change UUID`, `Committed change / receipt.immutable payload fingerprint`, `Committed change / receipt.binary update`, `Committed change / receipt.timestamp`, `Committed change / receipt.kind`.
- [X] T005 Implement page-scoped Grants on the primary in `apps/api/plane/app/views/page/live.py`, including active project selection, session identity, epoch, negotiated stages and read-only publication bindings. Apply the contract's authentication and hidden-resource errors. Apply [data-model.md](data-model.md) fields `Grant / capability.principal or authenticated publication session`, `Grant / capability.workspace`, `Grant / capability.server-derived project or publication`, `Grant / capability.page`, `Grant / capability.read/write`, `Grant / capability.policy generation`, `Grant / capability.connection ID`.
- [X] T006 Implement the policy-change barrier in `apps/api/plane/app/views/page/coedit_policy.py` and `apps/live/src/extensions/redis.ts`. Wire relevant policy mutations through closing, leased instance acknowledgements or expiry, generation change and fresh admission. Pause sends, discard queued output and fail closed on control-channel loss. Include source and profile policy scopes.
- [X] T007 Implement page-locked append and receipt lookup, tail and coherent checkpoint reads in `apps/api/plane/app/views/page/coedit.py` and register internal service-authenticated routes in `apps/api/plane/app/urls/page.py`. Check grant generation and expected head in the commit transaction, authenticate before retry lookup, reject conflicting bytes, and prune covered deltas only after checkpoint durability.

**Checkpoint** — The API can authorize a connection and atomically persist or retry a commit before Live acknowledges it.

## Phase 3: US1 — Write a page together (P1, MVP)

**Goal and independent test** — Open a formatted legacy page as two writers on different Live instances and one reader. Insert at the same position. Verify identical ordered content after a restart before capture. A rejected reader edit leaves the head usable.

- [X] T008 [P] [US1] Add API coverage for concurrent append, epoch changes, receipt conflicts, activation, metadata-only PATCH and rollback in `apps/api/plane/tests/integration/test_coedit_commit.py`.
- [X] T009 [P] [US1] Add protocol unit and two-instance integration coverage in `apps/live/tests/coedit-room.test.ts` for simultaneous inserts, missed notifications, restart, bounded invalid input, read-only edits and revocation during queued delivery.
- [X] T010 [US1] Implement gated activation and rollback in `apps/api/plane/app/views/page/base.py` and `apps/live/src/extensions/database.ts`. Drain legacy rooms, fence detail/description and background content writers, round-trip and seed binary or converted HTML/title once under lock. On disable drain commits, materialize projections and disconnect before legacy saves resume. Reconcile intervening edits into the same Yjs lineage on reactivation. Apply [data-model.md](data-model.md) fields `Page / ProjectPage.workspace`, `Page / ProjectPage.active project links`, `Page / ProjectPage.title`, `Page / ProjectPage.permissions`, `Page / ProjectPage.binary/HTML/JSON projections`.
- [X] T011 [US1] Build isolated bounded validation on a disposable head clone in `apps/live/src/lib/yjs/validate-update.ts`. Enforce frame, operation, rate, projection and decoded-size budgets, schema and shared types, detect missing dependencies and return typed errors per contract.
- [X] T012 [US1] Negotiate the gated protocol and authenticate each join/reconnect in `apps/live/src/hocuspocus.ts` and `apps/live/src/lib/auth.ts`. Route all gated mutations including title sync through validation and conditional append, reload tail and revalidate on conflict. Fence raw sync/stateless paths, issue receipts and ordered fanout only after commit, and recover checkpoint plus tail on attach and periodic gap checks.
- [X] T013 [US1] Wire version negotiation, read-only following, causally bounded transaction splitting and committed delivery into `packages/editor/src/hooks/use-yjs-setup.ts` and `apps/web/components/pages/editor/page-root.tsx`. Preserve legacy editing/publishing with gate off and surface upgrade-required for incompatible clients on active pages.

## Phase 4: US2 — Bring field edits back online (P1)

**Goal and independent test** — Keep a writer offline for a simulated week across restart while another edits online. Interrupt and repeat replay. Verify both edits survive once, account switching hides pending work, and revoked work remains locally identifiable.

- [X] T014 [P] [US2] Add restartable storage contract tests in `packages/editor/src/hooks/__tests__/outbox.test.ts` covering atomic writes, account switches, ownership of legacy caches, old baselines and denied previews.
- [X] T015 [P] [US2] Test socket and HTTP submissions against identical receipt, grant, dependency-needed and duplicate/reordering semantics in `apps/live/tests/coedit-replay.test.ts`.
- [X] T016 [US2] Implement the transactional device adapter contract and IndexedDB implementation in `packages/editor/src/hooks/coedit-outbox.ts`. Atomically save baseline and pending work before local save confirmation, and advance baseline and remove only matching acknowledged entries together. Import existing caches only with verified ownership. Apply [data-model.md](data-model.md) fields `Local document / pending change.installation and origin`, `Local document / pending change.authenticated account`, `Local document / pending change.workspace`, `Local document / pending change.page`, `Local document / pending change.accepted baseline/sequence`, `Local document / pending change.local update UUID`, `Local document / pending change.bytes`, `Local document / pending change.order`, `Local document / pending change.status`, `Local document / pending change.local replay position`.
- [X] T017 [US2] Implement authenticated POST changes/ in `apps/api/plane/app/views/page/coedit.py` and `apps/api/plane/app/urls/page.py` using the Live validator and the shared commit path. Connect replay in `packages/editor/src/hooks/use-yjs-setup.ts` after fresh authorization, retain interrupted and denied entries, and reapply old updates against fresh identity-preserving baselines.
- [X] T018 [US2] Show pending, synced and denied status, affected page and local edit preview in `apps/web/components/pages/editor/editor-body.tsx`. Run the same adapter suite against a restartable mobile-compatible fixture in `packages/editor/src/hooks/__tests__/mobile-outbox.test.ts`.

## Phase 5: US3 — See who is reading or editing (P2)

**Goal and independent test** — A writer, viewer and Portal guest can locate a named selection after joining late. Verify authorized display fields, anonymous guests, recent activity expiry and immediate removal on loss of access.

- [X] T019 [P] [US3] Test recipient-specific current/recent payloads, clock expiry, spoofed display fields and disconnects in `apps/live/tests/coedit-awareness.test.ts`.
- [X] T020 [P] [US3] Test active versus withdrawn publications, public profiles and read-only publication sessions in `apps/api/plane/tests/integration/test_coedit_publication.py`.
- [X] T021 [US3] Implement the active publication binding and public profile projection in `apps/api/plane/space/views/page.py`, register it in `apps/api/plane/space/urls/__init__.py`, and exchange it for a page-bound reader session. Apply [data-model.md](data-model.md) fields `Publication / archive audience.explicit active host-publication binding`, `Publication / archive audience.public profile visibility`, `Publication / archive audience.separately permitted sources and assets`.
- [X] T022 [US3] Implement coalesced Redis awareness, position validation, server-bound identity and per-recipient current/recent projection in `apps/live/src/extensions/awareness.ts`. Integrate with join and the delivery barrier, expire recent activity and remove active sessions on leave. Apply [data-model.md](data-model.md) fields `Presence / activity.page`, `Presence / activity.connection and principal`, `Presence / activity.cursor and selection relative positions`, `Presence / activity.section anchor`, `Presence / activity.heartbeat`, `Presence / activity.last activity`, `Presence / activity.expiry`, `Presence / activity.display fields`.
- [X] T023 [US3] Bind relative cursors, selections, section anchors and permitted identities to the editor in `packages/editor/src/hooks/use-collaborative-editor.ts`. Mount the published reader in `apps/space/components/pages/published-page.tsx` via its publication route, and clear awareness on logout, page switch or lost access.

## Phase 6: US4 — Follow a referenced page or issue (P2)

**Goal and independent test** — Insert and update both source types. Compare live and late-join views for different readers. Denied, deleted, cyclic and sixth-level targets each replace only their block without exposing source labels.

- [X] T024 [P] [US4] Test depth, repeated siblings, denied nested sources and grant changes in `apps/api/plane/tests/integration/test_coedit_projection.py`.
- [X] T025 [P] [US4] Test legacy label removal, reference-only serialization and live NodeView refresh in `packages/editor/src/extensions/work-item-embed/embed.test.ts`.
- [X] T026 [US4] Implement author insertion, migration and serialization of reference-only issue/page atoms in `packages/editor/src/extensions/work-item-embed/extension.tsx` and `packages/editor/src/extensions/page-embed/extension.tsx`. Register both with the editor schema and strip resolved data before seeding, saving or queuing edits. Apply [data-model.md](data-model.md) fields `Embed.stable node identity`, `Embed.source kind`, `Embed.opaque reference handle`, `Embed.source workspace/project/entity`, `Embed.entity_name`.
- [X] T027 [US4] Implement audience-bound subtree resolution in `apps/api/plane/app/views/page/projection.py` and register routes in `apps/api/plane/app/urls/page.py`. Resolve each opaque handle independently with path-local cycle detection, returning the same unavailable atom on every unavailable branch.
- [X] T028 [US4] Connect member and public NodeViews to host-revision projections in `packages/editor/src/extensions/page-embed/projection.ts` and `apps/live/src/extensions/projection.ts`. Subscribe visible blocks to authorized source changes, re-resolve on late join, invalidate and withdraw stale projections across grant barriers.

## Phase 7: US5 — Recover an earlier revision (P2)

**Goal and independent test** — Verify dated periodic and idle captures. Preview and restore as a writer, once alone and once during a concurrent paragraph insertion. Compare both clients and the immediate pre-restore revision. Reject a viewer restore.

- [X] T029 [P] [US5] Test capture timers, legacy rows, revision scoping, preview filtering, idempotent restore and atomic revision pairs in `apps/api/plane/tests/integration/test_coedit_versions.py`.
- [X] T030 [P] [US5] Test schema-aware restore against observed item identities, including concurrent inserts and reference nodes, in `apps/live/tests/coedit-restore.test.ts`.
- [X] T031 [US5] Extend PageVersion in `apps/api/plane/db/models/page.py`, generate the additive migration and `apps/api/migrations_lockfile.txt`, and schedule conditional five-minute and one-idle-minute captures in `apps/api/plane/bgtasks/page_version_task.py`. Resume timers from durable timestamps and exempt immutable versions from legacy coalescing/pruning. Apply [data-model.md](data-model.md) fields `Revision.immutable UUID`, `Revision.page`, `Revision.committed sequence`, `Revision.actor`, `Revision.date`, `Revision.reason`, `Revision.formats`, `Revision.optional source revision`, `Revision.restore operation ID`.
- [X] T032 [US5] Compute restore intent against the observed base in `apps/live/src/lib/yjs/restore.ts`, including legacy HTML conversion. Implement versions list/detail and writer-only restore in `apps/api/plane/app/views/page/version.py` and register the route. Retain intent across retries, commit actual pre-state and restore revision atomically, return the original result on retry and publish through ordinary delivery.
- [X] T033 [US5] Integrate dated browsing, authorized live-reference previews and restore controls into `apps/web/components/pages/editor/header/root.tsx`; submit operation UUID and observed base and surface unavailable-base errors.

## Phase 8: US6 — Download a faithful PDF (P2)

**Goal and independent test** — Export the same labeled revision as member, Portal guest and Vault audience. Compare reading order, media, nested blocks, computed fields and layout. Failed media keeps its position and a rejected layout returns an actionable error before any bytes are sent.

- [X] T034 [P] [US6] Test member, publication and service-authenticated archive export contracts, entitlement and permission changes during render in `apps/live/tests/coedit-export-audience.test.ts`.
- [X] T035 [P] [US6] Add PDF fidelity fixtures and unit tests for template limits, media policy and multi-page output in `apps/live/tests/coedit-export-render.test.ts`.
- [X] T036 [US6] Implement consistent host/source revision reads and server-derived audience/field resolution in `apps/api/plane/app/views/page/export.py`. Bind public reads to publications and internal requests to authenticated archive jobs, tenants and audience grants. Apply [data-model.md](data-model.md) fields `Publication / archive audience.requesting service`, `Publication / archive audience.tenant`, `Publication / archive audience.archive audience`. Apply [data-model.md](data-model.md) fields `Export / template.request-scoped pinned host revision`, `Export / template.audience`, `Export / template.source revision map`, `Export / template.title/date/author`.
- [X] T037 [P] [US6] Implement an isolated allowlisted layout evaluator in `apps/live/src/services/pdf-export/template.ts`. Validate ownership and enterprise entitlement, enforce input/output, memory, recursion and evaluation-time limits independently of pagination and media. Return contract 422 guidance. Apply [data-model.md](data-model.md) fields `Export / template.optional tenant-owned versioned enterprise layout`, `Export / template.template schema`.
- [X] T038 [P] [US6] Implement bounded audience-authorized attachment and public-image loading in `apps/live/src/services/pdf-export/media.ts`. Pin a validated public destination on each connection and redirect, strip credentials, enforce decoding/transfer/time limits and return positioned placeholders on failure.
- [X] T039 [US6] Extend `apps/live/src/lib/pdf/node-renderers.tsx` and `apps/live/src/services/pdf-export/pdf-export.service.ts` for local diagram rendering, resolved references, image proportions, table pagination, covers, headers, footers, section styles and computed fields.
- [X] T040 [US6] Wire legacy-compatible member POST /pdf-export, publication-bound downloads and the internal archive operation to one buffered renderer in `apps/live/src/controllers/pdf-export.controller.ts` and `apps/api/plane/space/views/page.py`. Recheck all audience generations before release, rerender or deny on change, and connect download controls in `apps/web/components/pages/editor/header/root.tsx` and `apps/space/components/pages/published-page.tsx`.

## Phase 9: US7 — Catch up over an intermittent mobile connection (P2)

**Goal and independent test** — Retrieve three edits one per HTTP batch, add a fourth between batches, then resume and poll again. Verify contiguous sequences, repeatable retries, recovery of expired positions and a stable empty response.

- [X] T041 [P] [US7] Test changes and baseline endpoints, page-bound positions, concurrent writes, bounds, auth on every request and explicit invalid/expired results in `apps/api/plane/tests/integration/test_coedit_changes.py`.
- [X] T042 [P] [US7] Test socket-free polling, interrupted batches and atomic baseline replacement with pending work in `packages/services/src/coedit-catchup.test.ts` using a restartable consumer fixture.
- [X] T043 [US7] Implement GET changes/ and baseline/ in `apps/api/plane/app/views/page/coedit.py` and register in `apps/api/plane/app/urls/page.py`. Freeze the high-water mark across pages, validate continuation scope and contract limits, and return coherent authorized state/position on recovery.
- [X] T044 [US7] Export the independent HTTP catch-up client from `packages/services/src/index.ts` with implementation in `packages/services/src/coedit-catchup.ts`. Persist each contiguous batch with its position, resume interrupted polls, replace expired baselines atomically and reapply account-bound pending work before authorized replay.

## Phase 10: Polish and cross-cutting validation

- [X] T045 [P] Localize co-edit controls, status and actionable errors from `packages/i18n/src/locales/en/editor.json` across matching locale namespaces using the repository translation workflow and run the i18n sync check.
- [X] T046 [P] Instrument divergence/manual repair, eligible exactly-once resyncs and cold/warm Grants decision latency in `apps/live/src/controllers/collaboration.controller.ts` and `apps/api/plane/app/views/page/live.py`. Keep document text and profile data out of measurements.
- [ ] T047 Execute and record the matrix and focused checks in `specs/001-live-coedit/quickstart.md`, including flag-off publishing, rollback/re-enable with pending work, SC-001–005 under representative concurrency, visual PDF review and three-role selection trials. Qualify the actual native storage and Vault integrations with their consuming applications before enabling those stages.

Local qualification results and the outstanding release dependencies are recorded in the [qualification record](quickstart.md#qualification-record). T047 remains open for the consuming applications and repeatable sub-10-ms p99 under load.

## Dependencies and parallel execution

Setup → foundation → US1. After US1, US2 (outbox) and US3 (presence) can be built independently. US4 uses US3’s publication binding for public projections. US5 and US6 both consume US4’s resolver. US6 also consumes US5’s revision selection. US7 uses US1’s log and US2’s storage contract. Complete all stories before final qualification. Serialize changes to shared route tables, page models and their migration chain.

| Story | Tasks that can start together once prerequisites are ready |
|---|---|
| US1 | T008 database/API tests and T009 cross-instance protocol tests |
| US2 | T014 device storage tests and T015 transport tests |
| US3 | T019 awareness tests and T020 publication tests |
| US4 | T024 resolver tests and T025 editor serialization tests |
| US5 | T029 revision API tests and T030 restore-intent tests |
| US6 | T034 audience tests and T035 fidelity tests. After T036, T037 and T038 develop separate render inputs. |
| US7 | T041 server cursor tests and T042 client recovery tests |

## Implementation strategy

Deliver US1 as the MVP after setup and foundation. Write each story's tests first and use its independent test as the exit criterion. Deploy schema, compatible API, Live, then clients. Enable cohorts under FEATURE_COEDIT in the specified release order: multi-writer → presence → offline replay → embeds → history/restore → PDF → mobile catch-up. US2 precedes US3 in the checklist because offline replay has P1 implementation priority. Its rollout follows presence.
