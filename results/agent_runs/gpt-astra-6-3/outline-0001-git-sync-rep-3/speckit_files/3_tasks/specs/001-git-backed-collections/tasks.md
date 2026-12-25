---
description: "Implementation tasks for Git-backed collections"
---

# Tasks: Git-Backed Collections

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [persistence](data-model.md), [interfaces](contracts/git-sync.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] identifies independent work within each indicated batch. Field citations use the descriptive field names in the persistence table. Run the story tests against disposable fixtures before implementation and again at each checkpoint.

## Phase 1: Setup

- [ ] T001 Confirm Node and Yarn requirements in package.json, run yarn install --immutable and verify js-yaml, PostgreSQL, Redis and attachment storage per specs/001-git-backed-collections/quickstart.md.
- [ ] T002 [P] Package native Git in the final runtime stage of Dockerfile and verify the worker user can run it.
- [ ] T003 [P] Define provider, direction, configuration, safe status, manager diagnostics and RPC DTOs in shared/types/gitSync.ts following specs/001-git-backed-collections/contracts/git-sync.md.

## Phase 2: Foundational prerequisites

- [ ] T004 Generate the schema via yarn sequelize migration:create --name=git-sync and implement reversible DDL in server/migrations/<timestamp>-git-sync.js using the generated timestamp. Include all seven data-model.md records, associations, uniqueness, lookup indexes, lease fencing and audit retention.
- [ ] T005 [P] Implement workspace gating in server/models/Team.ts per data-model.md Team.Git sync preference and Team.monotonic enablement epoch.
- [ ] T006 [P] Implement scoped validation, encrypted storage and secret-free default queries in server/models/GitCollectionLink.ts per data-model.md GitCollectionLink.collectionId, GitCollectionLink.teamId, GitCollectionLink.ownerId, GitCollectionLink.provider, GitCollectionLink.clean repository URL, GitCollectionLink.branch, GitCollectionLink.canonical folder, GitCollectionLink.direction, GitCollectionLink.encrypted credential and webhook secret BLOBs, GitCollectionLink.hook ID, GitCollectionLink.generation, GitCollectionLink.state, GitCollectionLink.pause reason, GitCollectionLink.checkpoint SHA, GitCollectionLink.last success time and GitCollectionLink.latest run ID.
- [ ] T007 [P] Implement mapping lookups in server/models/GitPageMapping.ts per data-model.md GitPageMapping.Link, GitPageMapping.document, GitPageMapping.canonical resource identity by stable URL ID, GitPageMapping.relative path, GitPageMapping.parent mapping, GitPageMapping.synthetic flag, GitPageMapping.base commit/blob, GitPageMapping.shared document version, GitPageMapping.last export time and GitPageMapping.image dependency paths and hashes.
- [ ] T008 [P] Implement run transitions in server/models/GitSyncRun.ts per data-model.md GitSyncRun.Link identity, GitSyncRun.team, GitSyncRun.generation, GitSyncRun.direction, GitSyncRun.trigger, GitSyncRun.sequence, GitSyncRun.starting/ending SHA, GitSyncRun.actor evidence, GitSyncRun.timestamps, GitSyncRun.duration, GitSyncRun.changed count, GitSyncRun.progress, GitSyncRun.outcome, GitSyncRun.safe code, GitSyncRun.manager-only sanitized context and GitSyncRun.Import ID.
- [ ] T009 [P] Implement durable receipts in server/models/GitSyncChange.ts per data-model.md GitSyncChange.Link, GitSyncChange.generation, GitSyncChange.target commit, GitSyncChange.path, GitSyncChange.operation, GitSyncChange.blob, GitSyncChange.document/version, GitSyncChange.actor and GitSyncChange.result.
- [ ] T010 Register foundation models and relationships in server/models/index.ts and verify migration up, down and yarn db:migrate on a disposable database.
- [ ] T011 Implement shared HTTPS input, pasted credentials, ref and canonical path validation in shared/validations.ts and shared/schema.ts including collision and traversal rejection.
- [ ] T012 Implement APP manager checks and locked generation, epoch, owner membership, Manage and document authorization in server/policies/gitSync.ts. Serialize final writes and dispatch with revocation.
- [ ] T013 Implement ordered database claims, renewable fenced worker leases, bounded cross-link concurrency and transaction afterCommit wakeups in server/queues/tasks/GitSyncTask.ts. Recover missed scheduling and expired claims in server/queues/tasks/RecoverGitSyncTask.ts.
- [ ] T014 Filter configuration and raw hooks before tracing in server/middlewares/gitSyncPrivacy.ts and map bounded sanitized upstream failures in server/errors.ts per contract.

**Checkpoint** — Require working persistence, authorization and scheduling before story work.

## Phase 3: User Story 1 - Connect a collection (P1, MVP)

Connect a scoped repository and complete a Git-first import. Independently connect the private GitLab fixture, check both progress views and nested pages, exclude siblings and pre-existing exports, reject editors before network access and distinguish read-only credentials by direction.

### Tests

- [ ] T015 [P] [US1] Cover test/save, slug UUID persistence, admin gating, revoked and app credentials, stale generations, secret rotation and redacted diagnostics in server/routes/api/gitSync/gitSync.test.ts.
- [ ] T016 [P] [US1] Exercise adapter probe, resolveHead, listTree and readBlob for four hosts, private routing, unsafe addresses, redirects, bounded streams and capability failures in server/utils/gitRepository.test.ts.
- [ ] T017 [P] [US1] Cover initial scope, indexes, invalid resources, malformed YAML, images, cancellation races and late failures in server/queues/tasks/GitImportTask.test.ts.

### Implementation

- [ ] T018 [US1] Add Git service and typed run/link progress in shared/types/gitSync.ts and server/models/Import.ts. Exclude Git from ZIP dispatch in server/queues/tasks/APIImportTask.ts.
- [ ] T019 [US1] Implement fixed repository endpoints, DNS pinning, TLS hostname checks, private host policy, proxy isolation and streaming limits from research.md in server/utils/gitTransport.ts.
- [ ] T020 [US1] Build the pipe broker and sandboxed bare partial cache in server/utils/gitSmartHttp.ts with explicit object reads, process and disk budgets, safe eviction and no inherited hooks, helpers or automatic fetches.
- [ ] T021 [US1] Implement four provider adapters in server/utils/gitRepository.ts with paginated metadata, scoped blob reads, named API fallback and nonmutating branch/read/write probes. Surface generic protection uncertainty and reject missing capabilities.
- [ ] T022 [US1] Parse bounded safe UTF-8 YAML and OKF in server/models/helpers/GitPageHelper.ts. Reject duplicate keys, excessive nesting, unsafe entries and ambiguous paths. Derive fallback titles.
- [ ] T023 [US1] Resolve all eligible collection-scoped resource claims before path fallback in server/commands/gitTreePlan.ts. Freeze conflicting groups, plan virtual root, root index, reusable synthetic parents and parent-first creation.
- [ ] T024 [US1] Stage same-commit scoped images and public-only web images in server/commands/gitImages.ts with isolated credentials, media and decoded size checks, stable redirects, dependency hashes and cleanup on failure.
- [ ] T025 [US1] Apply initial plans through document commands in server/commands/gitSync.ts. Preserve access and unrelated pages, save mappings, origin and receipts transactionally and isolate path failures without advancing incomplete checkpoints.
- [ ] T026 [US1] Implement head-bound full import in server/queues/tasks/GitImportTask.ts via GitSyncTask. Reload Import under lock for progress and terminal callbacks, preserve terminal outcomes and pause on cancellation.
- [ ] T027 [US1] Enforce admin-only feature changes in server/routes/api/teams/teams.ts and render the Features toggle in app/scenes/Settings/Features.tsx and register it in app/routes/index.tsx. Invalidate work on disable and freeze pending data.
- [ ] T028 [US1] Implement server/commands/gitLinkSave.ts with revalidation, creator ownership, scoped credential reuse, rotation, hook provisioning and atomic link, Import and run creation. Invalidate obsolete generations and detach old scope safely on replacement.
- [ ] T029 [US1] Register validated test/save and manager info RPCs in server/routes/api/gitSync/gitSync.ts and server/routes/api/index.ts with ephemeral rate limits and one-time secret presentation in server/presenters/gitSync.ts.
- [ ] T030 [US1] Register app/stores/GitSyncStore.ts in app/stores/RootStore.ts with coalesced status reads, test/save actions and progress refresh. Keep transient secrets out of cached status.
- [ ] T031 [US1] Wire Collection Settings Git in app/scenes/Collection/components/Header.tsx and app/components/GitSyncSettings.tsx with manager gating, defaults, clean paste handling, scope and exposure warning, inline probes, hook instructions, rotation and progress.
- [ ] T032 [US1] Display Git import progress, failure, completion and cancellation in app/scenes/Settings/Import.tsx.

## Phase 4: User Story 2 - Publish through Git (P1)

Update live pages from verified pushes. Independently move and edit an open resource-backed page, verify old links, comments, stars, history and attribution, replay deletion twice and confirm one archive and no foreign access.

### Tests

- [ ] T033 [P] [US2] Exercise every hook response in contracts/git-sync.md including raw signatures, wrong repository/ref, generic hints and duplicate deliveries in server/routes/api/gitSync/hook.test.ts.
- [ ] T034 [P] [US2] Cover ancestry and diff contracts, gaps, reversals, net no-ops, moves, image-only edits, partial retries, foreign resources and attribution in server/commands/gitSync.test.ts.
- [ ] T035 [P] [US2] Verify live updates, concurrent first initialization and decoded trailing paragraph after reload in server/commands/documentCollaborativeUpdater.test.ts.

### Implementation

- [ ] T036 [US2] Mount bounded raw POST intake before parsing in server/routes/api/gitSync/hook.ts and server/routes/api/index.ts. Implement provider proofs, event and identity checks, generic wakeups, throttling, durable deduplication and contract responses.
- [ ] T037 [US2] Add paginated ancestry, per-commit diffs and touching-author evidence in server/utils/gitRepository.ts. Resolve actual branch head independently of notices.
- [ ] T038 [US2] Implement ordered catch-up in server/queues/tasks/GitSyncTask.ts. Retry unresolved targets first, ignore covered ancestors, pause on missing or divergent history and compare verified generic endpoints.
- [ ] T039 [US2] Union touched paths and move endpoints in server/commands/gitTreePlan.ts. Compare final state to base, skip net no-ops, fetch changed blobs and image dependents only and exclude conflict copies.
- [ ] T040 [US2] Resolve verified commit evidence against exact case-insensitive active verified workspace email in server/commands/gitActor.ts. Otherwise credit owner with plain-text via Git attribution without provisioning accounts.
- [ ] T041 [US2] Extend server/commands/gitSync.ts for initial and incremental attribution across revisions, editor, activity and notifications. Keep authorization separate, move before contextual archive, protect descendants and retain populated containers on index removal.
- [ ] T042 [US2] Integrate locked withTrailingNode and DocumentHelper.applyToState saves with active session propagation in server/commands/documentCollaborativeUpdater.ts and server/commands/gitSync.ts. Commit receipts with writes and advance only fully accounted checkpoints.

## Phase 5: User Story 3 - Send Outline edits safely (P1)

Publish eligible edits and preserve competing versions. Independently batch two saves, inspect author and resource, replay the hook without a revision, force numbered conflicts and verify mapped From Git only pages allow comments but no local writes.

### Tests

- [ ] T043 [P] [US3] Test conditional commit contract, head races, atomic moves, ambiguous acceptance and create-only copies in server/utils/gitRepository.test.ts.
- [ ] T044 [P] [US3] Use fake timers and separate transactions for batching, overlapping snapshots, delayed hooks, competing deletion, restricted pages and echo suppression in server/commands/gitExport.test.ts.
- [ ] T045 [P] [US3] Cover direct, ancestor, bulk, live and delayed writes, comments and unmapped edits across direction changes in server/policies/document.test.ts and server/commands/documentCollaborativeUpdater.test.ts.

### Implementation

- [ ] T046 [P] [US3] Implement protected snapshots in server/models/GitPendingChange.ts per data-model.md GitPendingChange.link, GitPendingChange.document, GitPendingChange.generation, GitPendingChange.first edit, GitPendingChange.due time, GitPendingChange.latest editor ID, GitPendingChange.immutable version snapshot reference, GitPendingChange.source and desired paths, GitPendingChange.expected blob or absence, GitPendingChange.attempt ID and GitPendingChange.proposed commit.
- [ ] T047 [P] [US3] Implement durable notices in server/models/GitConflict.ts per data-model.md GitConflict.Mapping, GitConflict.pending version, GitConflict.competing SHA/blob, GitConflict.copy path, GitConflict.resulting SHA and GitConflict.time. Apply data-model.md GitConflict.link and copy path uniqueness.
- [ ] T048 [US3] Register both models in server/models/index.ts and enforce From Git only across mapped and ancestor operations in server/policies/document.ts including bulk actions while paused or disabled.
- [ ] T049 [US3] Reauthorize active collaboration on direction changes, join and delayed persistence in server/commands/documentCollaborativeUpdater.ts and server/services/collaboration.ts. Reflect read-only abilities in app/scenes/Document/index.tsx while preserving comments.
- [ ] T050 [US3] Capture publication, save, collaborative and move snapshots inside source transactions in server/models/Document.ts and server/commands/gitPending.ts. Filter origin/version echoes and ineligible moves, retain in-flight versions and schedule fixed first-edit windows with minimum successful commit spacing.
- [ ] T051 [US3] Serialize frozen OKF, stable resource, relative eligible images, safe slug/ID paths and mapped subtree moves in server/commands/gitExport.ts. Preserve unmoved paths and use latest editor author and Outline committer.
- [ ] T052 [US3] Implement atomic expected-head commit in server/utils/gitRepository.ts for all adapters. Compare source and destination bases again on races and recover uncertain attempts from history before retry.
- [ ] T053 [US3] Preserve pending versions before inbound application in server/commands/gitSync.ts and server/commands/gitConflict.ts. Create numbered sibling copies conditionally for competing edits, moves or deletions and retain original base until reconciliation.
- [ ] T054 [US3] Dispatch due work from server/queues/tasks/GitSyncTask.ts after rechecking publication, inherited readership, direction and authority. Persist SHA and exact path hashes, suppress only own changes and reconcile unseen inbound history.
- [ ] T055 [US3] Present authorized conflict links in server/presenters/gitSync.ts and app/scenes/Document/index.tsx until reconciliation supersedes the notice.

## Phase 6: User Story 4 - Understand status and recover ownership (P2)

Expose safe provenance and restore interrupted links. Independently compare failed public and manager views, revoke the share, suspend the owner with work queued, take over and catch up, then unlink before another push and check both sides remain intact.

### Tests

- [ ] T056 [P] [US4] Test info, retry, takeOver and unlink contracts for reader, manager, public and revoked access including synthetic secret markers in server/routes/api/gitSync/gitSync.test.ts.
- [ ] T057 [P] [US4] Race owner and group revocation, disablement, takeover, configuration replacement and unlink against queued and running work in server/commands/gitLinkLifecycle.test.ts.

### Implementation

- [ ] T058 [US4] Integrate membership, group, collection and team mutations with the authorization fence in server/commands/gitLinkLifecycle.ts and server/queues/processors/GitSyncProcessor.ts. Pause immediately and invalidate stale workers before asynchronous cleanup.
- [ ] T059 [US4] Implement fresh-credential takeover, re-enable catch-up before rescheduling valid snapshots, confirmed current-head baseline retry and disabled-safe unlink in server/commands/gitLinkLifecycle.ts. Revoke hooks, secrets and pending data while retaining pages, files and safe audit IDs.
- [ ] T060 [US4] Add generation-checked recovery RPCs and per-request collection or live matching public share checks for uncached info in server/routes/api/gitSync/gitSync.ts.
- [ ] T061 [US4] Return contract-specific status, ten safe runs and encoded provider links with Other fallback in server/presenters/gitSync.ts. Restrict sanitized path and operation details to managers.
- [ ] T062 [US4] Add recovery actions and share-scoped status invalidation on access loss in app/stores/GitSyncStore.ts. Discard stale responses after revocation.
- [ ] T063 [US4] Render responsive accessible Synced with Git badge and panel in app/scenes/Collection/components/Header.tsx and app/components/GitSyncStatus.tsx for authenticated and public collections including source, SHA/time, Open in Git, state, owner, hook and outcomes.
- [ ] T064 [US4] Add manager diagnostics, takeover, retry, explicit baseline confirmation and unlink controls in app/components/GitSyncSettings.tsx.

## Phase 7: Polish and cross-cutting concerns

- [ ] T065 Implement sanitized lifecycle and run events and FR-020 aggregates in server/queues/processors/GitSyncProcessor.ts and server/utils/gitSyncMetrics.ts. Count distinct daily commits by direction, active links per team, latency and conflict ratio without paths or emails.
- [ ] T066 [P] Execute four-provider fixtures and secret, access, identity, duplicate and conflict checks in specs/001-git-backed-collections/quickstart.md. Record SC-001–004 measurements including queue and batching misses.
- [ ] T067 [P] Run focused Vitest suites and TypeScript, Oxlint and formatting checks listed in specs/001-git-backed-collections/quickstart.md plus all new collocated suites.
- [ ] T068 Validate SC-005 with five managers and five readers per specs/001-git-backed-collections/quickstart.md. Review beta metrics and provider qualification before switching server/models/Team.ts from January 2027 limited beta to March 16 version 1.14 defaults for cloud and self-hosted teams. Verify preference rollback.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. US2 reuses initial reconciliation. US3 needs ordered inbound receipts to prevent echoes. US4 status can start against US1 fixtures, but recovery requires both queues. Run each phase’s test batch first, then implement in order except for the parallel groups below. Use seeded links and mocked provider responses to exercise each checkpoint independently.

## Parallel examples

- US1 — T015, T016 and T017 cover RPC, repository and import independently.
- US2 — T033, T034 and T035 cover intake, reconciliation and collaboration.
- US3 — T043–T045 run together, followed by concurrent model work T046 and T047.
- US4 — T056 and T057 split role checks from lifecycle races.

## Implementation strategy

Demonstrate US1 on disposable repositories behind the beta gate. Keep the MVP internal until live delivery, outbound handling, direction enforcement and recovery pass their checkpoints. Add each story incrementally and repeat prior checkpoints. Split setup T002–T003, foundation T005–T009 and final checks T066–T067 across independent workers.

Follow research.md on the fixed 60-second window. Report every end-to-end miss for product review because dispatch adds time after batching. Do not mark SC-001 satisfied on batching evidence alone.
