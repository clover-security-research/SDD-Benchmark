---
description: "Implementation tasks for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents in `specs/001-git-backed-collections/`

**Prerequisites**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), and [contracts](contracts/)

**Tests**: Use the targeted Vitest suites, provider fixtures, and manual scenarios specified in the plan and [quickstart.md](quickstart.md). Write story tests before the corresponding implementation and confirm the expected failures.

**Format**: `[ID] [P?] [Story?] Description`. Paths are relative to the repository root. [P] marks tasks that can run concurrently once their listed prerequisites are met.

## Phase 1: Setup

- [X] T001 [P] Define shared provider, direction, status and safe projection types in `shared/types/gitSync.ts` from `contracts/outline.md` and `contracts/provider.md`.
- [X] T002 [P] Create a controlled HTTPS fixture in `server/utils/gitSync/__mocks__/repository.ts` with immutable trees, paginated deltas, ref races and interrupted writes to evaluate a TypeScript transport with injectable HTTP and bounded bare storage before adding any selected dependency via Yarn.

## Phase 2: Foundational

- [X] T003 [P] Generate `server/migrations/*-create-git-sync-tables.js` via Sequelize CLI with foreign keys, active uniqueness, durable operation/effect uniqueness and runnable/recent/reporting indexes per `data-model.md`; specifically cover Git link.collection, Sync run.link/generation, Sync run.delivery or operation key, Synced document.normalized Markdown path, Synced document.document UUID, Outbound intent.link/generation and document, Conflict copy.operation, Conflict copy.conflict paths, Applied effect.stable unit identity, and Lifecycle audit.team, Lifecycle audit.time, Lifecycle audit.safe details.
- [X] T004 [P] Implement purpose-specific approved HTTPS scopes in `server/utils/gitSync/transport.ts` and deployment settings in `server/env.ts`; bind resolved address validation to connections, reauthorize redirects, isolate credentials by origin and purpose, bound streams and deadlines, and sanitize allowlisted diagnostic objects.
- [X] T005 Implement `server/models/GitLink.ts`, `server/models/GitSyncRun.ts`, `server/models/GitSyncedDocument.ts`, `server/models/GitAppliedEffect.ts` and register them in `server/models/index.ts`. Implement these canonical fields in [data-model.md](data-model.md):
  - Git link.UUID, Git link.team, Git link.unique active collection, Git link.owner, Git link.provider and canonical credential-free HTTPS URL, Git link.branch, Git link.normalized folder, Git link.direction, Git link.encrypted authentication and hook credentials, Git link.generation, Git link.status, Git link.pause reason, Git link.last successful commit/time, Git link.inbound cursor.
  - Sync run.UUID, Sync run.link/generation, Sync run.kind, Sync run.delivery or operation key, Sync run.before/after/receipt commit IDs, Sync run.timestamps, Sync run.progress and changed-file counters, Sync run.result, Sync run.safe summary, Sync run.manager diagnostics.
  - Synced document.link, Synced document.document UUID, Synced document.normalized Markdown path, Synced document.last observed Git blob/base, Synced document.last applied commit, Synced document.tracking state.
  - Applied effect.run, Applied effect.stable unit identity, Applied effect.resulting document/revision and attachment references.
- [X] T006 Implement durable acceptance, per-link execution, generation fencing and current owner/workspace revalidation in `server/commands/gitSync/work.ts` and `server/queues/tasks/GitSyncTask.ts`; use Redis wakeups after commit and hold the database authority fence through local effects and bounded remote publication.
- [ ] T007 Implement provider dispatch and capability-gated transports in `server/utils/gitSync/providers.ts` and `server/utils/gitSync/objectTransport.ts` using T002 and T004; require exact-ref compare-and-swap and ambiguous receipt recovery, and exclude LFS and submodules.

## Phase 3: User Story 1 — Link a collection and import documentation (P1)

**Goal**: Managers validate a connection, obtain webhook setup details, and track the first import.

**Independent test**: Link a private repository containing nested Markdown and images. Verify inline failure for invalid credentials, manager-only configuration, and a completed initial import with progress.

- [X] T008 [P] [US1] Add connection/create/webhook setup RPC and import fixture coverage in `server/routes/api/gitLinks.test.ts`, including access denial, safe diagnostics, progress and attachment warnings.
- [X] T009 [P] [US1] Exercise capability, immutable tree/blob and conditional commit contracts for GitHub, GitLab, Gitea and companion v1 in `server/utils/gitSync/providers.test.ts`.
- [X] T010 [P] [US1] Implement workspace admin preference and beta gating in `server/models/Team.ts`, `server/routes/api/teams/teams.ts` and `app/scenes/Settings/Features.tsx`, citing [data-model.md](data-model.md) Workspace setting.Team preference for Git sync, with beta rollout eligibility; preserve explicit settings when switching the default at GA.
- [ ] T011 [US1] Implement native and companion adapters in `server/utils/gitSync/github.ts`, `server/utils/gitSync/gitlab.ts`, `server/utils/gitSync/gitea.ts` and `server/utils/gitSync/companion.ts` per `contracts/provider.md`; use complete comparisons or explicit failures and test capabilities without creating commits.
- [X] T012 [US1] Implement manager authorization, clone URL credential extraction and test/create/webhookSetup schemas, RPC and projections in `server/policies/gitLink.ts`, `server/routes/api/gitLinks/schema.ts`, `server/routes/api/gitLinks/gitLinks.ts`, `server/routes/api/index.ts` and `server/presenters/gitLink.ts`. Revalidate on save and atomically persist initializing link and pending run before scheduling. Restrict webhook credentials to setup and explicit rotation.
- [X] T013 [US1] Implement reusable initial/reconcile planning in `server/commands/gitSync/planImport.ts` using `server/models/helpers/OKFHelper.ts`; stream and paginate verified head reads, validate all path and resource claims before mutations, resolve existing collection identities locally, and plan hierarchy from folders and index.md.
- [ ] T014 [US1] Implement resumable application in `server/commands/gitSync/applyImport.ts` and `server/queues/tasks/GitSyncTask.ts`; reuse document commands, record each effect transactionally, lock before updating collaborative state, import images from the same commit or approved origins, count image warnings, and activate/advance only after required effects complete.
- [X] T015 [US1] Build connection form, inline results, setup and progress in `app/components/Collection/GitSettings.tsx`, `app/components/Collection/CollectionEdit.tsx` and `app/stores/GitLinksStore.ts` using the Outline RPC contract.

## Phase 4: User Story 2 — Publish documentation from Git (P1)

**Goal**: Verified pushes apply in order and retain document identity and attribution.

**Independent test**: Deliver successive verified pushes with an addition, resource-preserving move and tracked removal. Confirm live changes, ordered history, replay safety and no out-of-scope writes.

- [X] T016 [P] [US2] Cover bounded push intake, signature validation, duplicates, wrong ref and durable acknowledgment in `server/routes/webhooks/git.test.ts` per `contracts/outline.md`.
- [ ] T017 [P] [US2] Cover ordered/late pushes, incomplete ranges, retry after a committed unit, malformed claims, rename/archive, images and live state in `server/commands/gitSync/applyPush.test.ts`.
- [X] T018 [US2] Implement `POST /webhooks/git/:linkId` in `server/routes/webhooks/git.ts` and register in `server/routes/index.ts`; use `server/middlewares/validateWebhook.ts` conventions and provider-native or link-bound raw-body verification before durable acceptance. Acknowledge duplicates and irrelevant authenticated events and return retryable errors for failed persistence.
- [X] T019 [US2] Implement `server/commands/gitSync/applyPush.ts` and dispatch in `server/queues/tasks/GitSyncTask.ts`; bind verified repository/ref and ancestry, order by before→after with bounded predecessor waits, read final immutable states for changed scoped files only, match moves before tracked archives, and retain the checkpoint on gaps or unsafe force updates.
- [X] T020 [US2] Carry Git provenance through `server/commands/gitSync/applyImport.ts`, `server/models/Revision.ts`, `server/models/Event.ts` and `server/presenters/document.ts`, with schema changes via `server/migrations/*-add-git-attribution.js`. Update revision, last-edit, activity and notification projections using [data-model.md](data-model.md) Git attribution.Source, Git attribution.verified member ID if eligible, Git attribution.display author and commit on revision/event and last-edit projection. Use provider-verified exact case-insensitive workspace email matching and owner authority with “via Git” fallback.

## Phase 5: User Story 3 — Publish Outline edits to Git (P1)

**Goal**: Eligible Outline edits reach Git in batches and both versions survive concurrent edits.

**Independent test**: Publish, repeatedly edit and move on a two-way link, then race an edit to the target file. Verify attribution, batching, conflict notice and preservation. Switch an open session to From Git only and verify content editing stops while reading and commenting work.

- [X] T021 [P] [US3] Cover outbound intent coalescing, claimed snapshot races, CAS retry, ambiguous receipts and repeated conflicts in `server/commands/gitSync/publish.test.ts`.
- [X] T022 [P] [US3] Cover policy revalidation for active editors and transactional intent capture in `server/commands/documentCollaborativeUpdater.test.ts` and `server/routes/api/documents/documents.test.ts`.
- [X] T023 [US3] Implement `server/models/GitOutboundIntent.ts` and `server/models/GitConflictCopy.ts` and register in `server/models/index.ts`, using [data-model.md](data-model.md) Outbound intent.link/generation and document, Outbound intent.latest eligible editor/revision, Outbound intent.first pending and earliest flush times, Outbound intent.claimed snapshot, Outbound intent.source and target paths/base blobs, Outbound intent.expected ref, Outbound intent.stable operation key, Outbound intent.receipt and result, Conflict copy.operation, Conflict copy.linked document, Conflict copy.original and conflict paths, Conflict copy.Git receipt, Conflict copy.originating Outline revision, and Conflict copy.notice lifecycle.
- [X] T024 [US3] Enforce From Git only in `server/policies/document.ts`, `server/commands/documentUpdater.ts`, `server/commands/documentMover.ts` and `server/commands/documentCollaborativeUpdater.ts`; reauthorize active connections and record eligible publish/edit/move intents transactionally without echoing Git provenance.
- [X] T025 [US3] Implement outbound scheduling and publication in `server/commands/gitSync/publish.ts`, `server/queues/tasks/GitSyncTask.ts` and `server/models/helpers/OKFHelper.ts`; preserve newer edits during a claim, schedule early within the first-pending window and enforce 60-second successful-commit spacing per document. Export resource URL and editor/committer attribution, atomically update move paths, reclassify path bases on ref races, and recover reachable operation receipts without advancing the inbound cursor.
- [X] T026 [US3] Persist unique conflict copies and safe editor notices in `server/commands/gitSync/publish.ts`, `server/commands/gitSync/planImport.ts` and `app/scenes/Document/components/GitConflictNotice.tsx`; retain original Git content and earlier copies and exclude reserved copies from normal ingestion.

## Phase 6: User Story 4 — See sync status and manage ownership (P2)

**Goal**: Readers see sync status and managers restore or stop a link under current authority.

**Independent test**: Compare manager, reader and public views of a failed run, revoke the owner while work is queued and active, then validate takeover, retry and retention after unlink.

- [X] T027 [P] [US4] Add status, pagination, retry, update, takeover and unlink contract coverage in `server/routes/api/gitLinks/lifecycle.test.ts`, including concurrent owner revocation and credential redaction.
- [X] T028 [P] [US4] Cover public share projection and safe Open in Git behavior in `app/scenes/Shared/Collection.test.tsx`.
- [X] T029 [US4] Implement lifecycle commands in `server/commands/gitSync/lifecycle.ts`, durable recovery in `server/queues/tasks/GitSyncTask.ts` and RPCs in `server/routes/api/gitLinks/gitLinks.ts`; fence invalidating changes, reconcile verified head, pause on disablement or owner loss, validate credentials and capability on rotation/takeover, and tombstone and erase credentials on unlink while retaining documents and safe audit. Reconcile already accepted receipts without issuing another write.
- [X] T030 [US4] Add paginated reader and manager status plus authorized public share projection in `server/presenters/gitLink.ts`, `server/routes/api/gitLinks/gitLinks.ts` and `server/routes/api/shares/shares.ts`; include safe URL, branch, last success and failures, and restrict owner/configuration/diagnostics to managers as specified.
- [X] T031 [US4] Render “Synced with Git”, Open in Git, recent runs and manager recovery controls in `app/scenes/Collection/components/Header.tsx`, `app/scenes/Shared/Collection.tsx`, `app/components/Collection/GitSettings.tsx` and `app/stores/GitLinksStore.ts`.
- [X] T032 [US4] Implement audit and workspace reporting in `server/models/GitLifecycleAudit.ts`, `server/models/index.ts` and `server/commands/gitSync/reporting.ts`; record link lifecycle and run outcomes, and aggregate linked collections, directional daily commits, timing and conflicts. Implement [data-model.md](data-model.md) Lifecycle audit.Team, Lifecycle audit.actor, Lifecycle audit.link UUID, Lifecycle audit.action and time, and Lifecycle audit.safe details.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T033 [P] Run targeted Vitest regressions in `server/commands/documentUpdater.test.ts`, `server/commands/documentMover.test.ts`, `server/models/decorators/Encrypted.test.ts` and `server/utils/fetch.test.ts`, plus the story suites and repository TypeScript/lint checks from `package.json`.
- [ ] T034 [P] Execute `specs/001-git-backed-collections/quickstart.md` against a disposable deployment and fixture; record local latency, recovery, access and conflict acceptance results, and verify reporting can measure design-partner setup completion and conflict frequency against SC-001–004.
- [X] T035 Validate beta eligibility and GA defaults for existing and new workspaces in `server/models/Team.ts` and `app/scenes/Settings/Features.tsx` across cloud and self-hosted configurations; check existing Git unfurls and collection sharing through the quickstart acceptance run.

## Dependencies & Execution Order

- Setup → Foundational → US1.
- US1 import and link foundation → US2 push execution and US3 outbound implementation. US3 can build against an initial import fixture while US2 is in progress. Integrate shared worker, import and collaboration edits sequentially.
- US1 link foundation → US4 status and lifecycle implementation. Complete integration against US2 and US3 before validating revocation and receipt recovery.
- US1–US4 → Polish. Within each story, start tests first, then implement persistence, commands, contracts and UI in dependency order.

## Parallel Execution Examples

| Story | Tasks with separate files |
|---|---|
| US1 | T008 RPC/import coverage, T009 provider coverage, T010 rollout controls |
| US2 | T016 webhook contract coverage and T017 inbound worker coverage |
| US3 | T021 outbound worker coverage and T022 edit entry-point coverage |
| US4 | T027 lifecycle contract coverage and T028 share UI coverage |

## Implementation Strategy

1. Deliver setup, foundation and US1 as the first import MVP. Verify initial setup, access and progress with a private repository fixture.
2. Add US2 for continuous inbound publishing and US3 for outbound publishing. Run each independent scenario, then exercise both directions on the same link.
3. Add US4 for public status and lifecycle recovery, then complete cross-cutting acceptance before the design-partner rollout.
