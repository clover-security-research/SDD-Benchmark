# Tasks: Git-Backed Collections

Use [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [contracts/git.md](contracts/git.md) and [quickstart.md](quickstart.md). Paths are repository-relative. [P] marks independent work within each indicated group. Field references preserve the record and column descriptions in data-model.md, including prose names.

## Phase 1: Setup

- [ ] T001 Qualify injectable smart HTTPS reads and expected-head pushes against four host fixtures in server/utils/git/transport.test.ts per research.md. Pin the passing dependency with Yarn in package.json and yarn.lock.
- [ ] T002 [P] Define shared configuration, safe role-specific DTOs, provider, direction and Git import types in shared/types/git.ts and shared/types/index.ts per contracts/git.md.

## Phase 2: Foundational prerequisites

Complete before starting any story. Generate migrations with Yarn Sequelize CLI, retaining its actual timestamp in place of the example below.

- [ ] T003 Create UUID tables, timestamps, foreign keys, opaque object IDs, uniqueness, partial and recovery indexes for all data-model.md records in server/migrations/20261223000000-create-git-sync.js. Verify migration and rollback against disposable PostgreSQL.
- [ ] T004 [P] Implement preference persistence and independent beta gating in server/models/Team.ts and server/policies/gitSync.ts with live manager, owner and team eligibility checks. Implement the definitions in [data-model.md](data-model.md) for `Team preference.gitSyncEnabled`, `Team preference.disable generation`.
- [ ] T005 [P] Implement encrypted link storage, secret-free scopes and lease metadata in server/models/GitLink.ts. Implement the definitions in [data-model.md](data-model.md) for `GitLink.collectionId`, `GitLink.teamId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repository`, `GitLink.username`, `GitLink.token`, `GitLink.webhook secret`, `GitLink.hook ID`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.generation`, `GitLink.state`, `GitLink.last successful inbound SHA`, `GitLink.last success SHA`, `GitLink.last success time`, `GitLink.last success direction`, `GitLink.active lease epoch`, `GitLink.expiry`.
- [ ] T006 [P] Implement active identity lookups and reverse image lookup in server/models/GitMapping.ts. Implement the definitions in [data-model.md](data-model.md) for `GitMapping.linkId`, `GitMapping.documentId`, `GitMapping.scope generation`, `GitMapping.path`, `GitMapping.kind`, `GitMapping.canonical resource`, `GitMapping.shared blob ID`, `GitMapping.shared document content/tree digest`, `GitMapping.source commit`, `GitMapping.image dependencies`, `GitMapping.last outbound time`, `GitMapping.state`.
- [ ] T007 [P] Implement ordered delivery persistence in server/models/GitRun.ts. Implement the definitions in [data-model.md](data-model.md) for `GitRun.linkId`, `GitRun.sequence`, `GitRun.generation pair`, `GitRun.direction`, `GitRun.trigger`, `GitRun.delivery key`, `GitRun.before SHA`, `GitRun.target SHA`, `GitRun.result SHA`, `GitRun.importId`, `GitRun.received time`, `GitRun.start time`, `GitRun.finish time`, `GitRun.changed count`, `GitRun.outcome`, `GitRun.safe error category`, `GitRun.manager diagnostics`, `GitRun.progress cursor`, `GitRun.retry count`, `GitRun.due time`.
- [ ] T008 [P] Implement resumable operations and push intent in server/models/GitWork.ts. Implement the definitions in [data-model.md](data-model.md) for `GitWork.runId`, `GitWork.path`, `GitWork.operation`, `GitWork.source blob`, `GitWork.expected document digest`, `GitWork.result digest`, `GitWork.state`, `GitWork.attachment references`, `GitWork.expected head`, `GitWork.proposed commit ID`, `GitWork.intended file hashes`.
- [ ] T009 Register associations in server/models/index.ts and implement team/collection-scoped run allocation, row-locked lease claim, renewal, expiry recovery and epoch/generation checks on transactions and dispatch in server/commands/gitRun.ts.
- [ ] T010 Register Bull wakeups and periodic indexed recovery in server/queues/tasks/GitSyncTask.ts and server/queues/tasks/GitRecoveryTask.ts. Persist intent transactionally, enqueue non-fatally after commit, resume earliest incomplete work and recheck permissions before effects.
- [ ] T011 Implement bounded cancellable Git HTTP via server/utils/fetch.ts in server/utils/git/http.ts. Enforce private-network policy, TLS, proxy, destination confinement and no redirects. Apply contract error limits and redact inputs, logs and traces.

## Phase 3: User Story 1 - Connect a collection (Priority: P1) — MVP

Connect one authorized collection and import the selected tree (FR-001–005, 008–010).

**Independent test** — Connect private GitLab with a deploy token. Compare nested pages and both progress views. Verify expired credentials leave links untouched and forbidden attempts make zero network calls.

### Tests

- [ ] T012 [P] [US1] Cover teams.update, gitSync.test/create, slug UUIDs, stale access, duplicate links and one-time secret responses in server/routes/api/gitSync.test.ts.
- [ ] T013 [P] [US1] Exercise adapter contract methods, read-only tokens, private hosts, inconclusive writes, nonmutating probes and bounded failures across four providers in server/utils/git/adapter.test.ts.
- [ ] T014 [P] [US1] Cover missing metadata, malformed YAML, reserved copies, index and synthetic parents, foreign resources and batch collisions in server/utils/git/okf.test.ts.
- [ ] T015 [P] [US1] Verify empty and paged imports, canceled attempts, concurrent claims, stale leases, missed wakeups and late failures by reloading persisted outcomes in server/queues/tasks/GitSyncTask.test.ts.

### Implementation

- [ ] T016 [US1] Implement the full contracts/git.md repository interface in server/utils/git/adapter.ts with GitHub, GitLab, Gitea and Other strategies, immutable paginated reads, verified permissions, smart HTTPS fallback and conditional tree commits.
- [ ] T017 [US1] Validate configuration and extract credentials once in shared/schema/gitSync.ts. Implement admin toggle and disable fencing in server/routes/api/teams/teams.ts and expose it in app/scenes/Settings/GitSyncFeature.tsx through Settings → Features.
- [ ] T018 [US1] Implement bounded JSON-schema YAML parsing, title fallback, canonical local resource resolution, stable normalized digests and in-scope regular Markdown selection in server/utils/git/okf.ts.
- [ ] T019 [US1] Preflight complete batches in server/utils/git/tree.ts. Resolve eligible resources before paths, reject ambiguity and occupied destinations, order parents first, handle root index and reuse synthetic parents.
- [ ] T020 [US1] Apply authorized initial pages via document commands in server/commands/gitApply.ts. Save mappings, both baselines and work atomically, guard existing local differences and skip completed operations on retry.
- [ ] T021 [US1] Register Git import service and dedicated processor in server/queues/tasks/GitImportTask.ts and server/models/Import.ts. Pin head, page the tree, lock and reload Import and ImportTask on progress and terminal callbacks, preserve cancellation and checkpoint only complete work.
- [ ] T022 [US1] Mount authenticated, validated, CSRF-protected and rate-limited test/create RPCs in server/routes/api/gitSync.ts and server/routes/api/index.ts. Resolve slugs, gate before probing, repeat probe on save and atomically create link, hook, run and first import even for empty folders.
- [ ] T023 [US1] Register app/stores/GitSyncStore.ts in app/stores/RootStore.ts and wire app/scenes/Collection/GitSettings.tsx into app/scenes/Collection/index.tsx. Provide manager form defaults, audience, writer and email disclosures, inline results, one-time hook instructions and progress. Show Git outcomes in app/scenes/Settings/Import.tsx.

## Phase 4: User Story 2 - Publish reviewed changes from Git (Priority: P1)

Apply verified incremental changes with live updates and accurate credit (FR-006–012).

**Independent test** — Push nested Markdown with images as an accountless author. Observe an open editor, rename by resource, replay and delete on alternate then linked branch. Expect intact UUID, history, comments, stars and links, no duplicate revisions and one archive.

### Tests

- [ ] T024 [P] [US2] Cover all webhook status codes, exact-byte authentication, provider mismatch, generic prompts, duplicates and forged removals in server/routes/api/gitWebhook.test.ts.
- [ ] T025 [P] [US2] Cover reordered pushes, divergence, incomplete reads, protected children, identity moves, image-only changes and retry after partial success in server/queues/tasks/GitInboundTask.test.ts.
- [ ] T026 [P] [US2] Verify live Yjs replacement racing initialization, persisted trailing paragraph, viewer versus unverified author credit and notification provenance in server/commands/gitApply.test.ts.

### Implementation

- [ ] T027 [US2] Mount bounded raw ingress before JSON parsing in server/routes/api/gitWebhook.ts and server/routes/api/index.ts. Rate-limit hook and source, verify provider HMAC or constant-time GitLab token and event/repo/ref, coalesce headerless Other prompts and acknowledge only durable enqueue per contract.
- [ ] T028 [US2] Dispatch inbound work from server/queues/tasks/GitSyncTask.ts to server/queues/tasks/GitInboundTask.ts. Verify ancestry, skip applied ancestors, union contiguous paths at final revision, compare gaps or generic prompts and rescan on divergence. Fail closed on missing refs or incomplete reads.
- [ ] T029 [US2] Resolve relative same-revision and isolated absolute images into bounded durable attachments in server/utils/git/images.ts. Drain started operations, preserve failed references with warnings and durable retries, and expand reverse dependencies for both first import and incremental processing.
- [ ] T030 [US2] Resolve last path author using verified active exact case-insensitive team email or owner via Git in server/utils/git/author.ts. Propagate credit separately from owner authority through server/models/Revision.ts, server/models/Event.ts, last editor and notification presentation for both import paths. Implement the definitions in [data-model.md](data-model.md) for `Activity.source SHA`, `Activity.provider`, `Activity.sanitized author label`, `Activity.credited user ID`, `Activity.executing owner`, `Activity.safe audit snapshots`.
- [ ] T031 [US2] Extend server/commands/gitApply.ts for permission-checked moves and live replacements under document lock through save with withTrailingNode, DocumentHelper.applyToState and APIUpdateExtension. Download first and block divergent local changes until preserved.
- [ ] T032 [US2] Implement verified deepest-first archival in server/utils/git/tree.ts after moving survivors. Protect unrelated children and synthetic parents, retain tombstones, reauthorize restorations and advance server/queues/tasks/GitInboundTask.ts checkpoints only after durable outcomes.

## Phase 5: User Story 3 - Send edits back safely (Priority: P1)

Publish grouped edits and preserve divergent versions in either execution order (FR-013–015).

**Independent test** — Publish, continuously edit and move a page. Inspect spacing, authorship and resource. Force both conflict orders and retry after lost acknowledgment. Switch to From Git only and verify edits fail while comments and reactions work.

### Tests

- [ ] T033 [P] [US3] Cover conditional commit, atomic moves, fake-clock grouping, exclusion rules, stale heads, crash recovery, concurrent deletion and numbered conflicts in server/queues/tasks/GitOutboundTask.test.ts.
- [ ] T034 [P] [US3] Verify fresh and connected read-only sessions, API/MCP moves and edits, permitted discussion and unrelated pages in server/collaboration/AuthenticationExtension.test.ts and server/commands/documentCollaborativeUpdater.test.ts.

### Implementation

- [ ] T035 [P] [US3] Implement versioned dirty records in server/models/GitPending.ts. Implement the definitions in [data-model.md](data-model.md) for `GitPending.link`, `GitPending.document`, `GitPending.firstDirtyAt`, `GitPending.dueAt`, `GitPending.latest editor ID`, `GitPending.version`, `GitPending.generation pair`.
- [ ] T036 [P] [US3] Implement retry-stable conflict records in server/models/GitConflict.ts. Implement the definitions in [data-model.md](data-model.md) for `GitConflict.mappingId`, `GitConflict.source blob`, `GitConflict.captured Outline digest`, `GitConflict.copy path`, `GitConflict.commit`, `GitConflict.opened time`, `GitConflict.resolved time`.
- [ ] T037 [US3] Register models in server/models/index.ts and capture publication, collaborative saves and in-scope moves including descendants transactionally in server/commands/gitDirty.ts and server/queues/processors/GitSyncProcessor.ts. Ignore Git echoes, unchanged content, deletes and cross-collection operations.
- [ ] T038 [US3] Serialize OKF v0.2 without generated actor email in server/utils/git/okf.ts. Preserve first resource and filenames on retitle, sanitize new paths, reserve index.md and reject occupied moves without changing ZIP exports.
- [ ] T039 [US3] Implement shared decision logic in server/utils/git/reconcile.ts and integrate server/commands/gitApply.ts. Compare both baselines, converge equal content, route one-sided changes, preserve divergence including removal with numbered sibling commits in Two-way, suspend until agreement and retain unsent From Git only differences locally.
- [ ] T040 [US3] Wire server/queues/tasks/GitOutboundTask.ts into server/queues/tasks/GitSyncTask.ts and server/queues/tasks/GitRecoveryTask.ts. Schedule from first edit plus five seconds and prior send plus 60 seconds, prepare ahead, recheck owner, scope, direction, publication and restrictions, and never bulk export on link.
- [ ] T041 [US3] Persist intent before conditional atomic push in server/queues/tasks/GitOutboundTask.ts with latest editor author and Outline committer. Recompute stale heads, verify ancestry and hashes after uncertain success, clear only sent versions and preserve unseen inbound changes.
- [ ] T042 [US3] Enforce mapped read-only content and move rules through server/policies/document.ts, server/commands/documentCollaborativeUpdater.ts and server/collaboration/AuthenticationExtension.ts including existing sessions and API/MCP commands. Preserve discussion permissions.
- [ ] T043 [US3] Expose authorized warnings in server/presenters/document.ts and mount app/components/GitSyncNotice.tsx in the document view for conflict, failed image and read-only states with Open in Git and agreement refresh.

## Phase 6: User Story 4 - Inspect and manage a link (Priority: P2)

Expose safe freshness and support suspension, recovery and unlink (FR-016–020).

**Independent test** — Compare a failed run as manager, reader and public visitor. Revoke share and owner access, transfer with new credentials, reconcile missed changes and unlink with work queued. Verify stale hooks and jobs fail while pages and credit survive.

### Tests

- [ ] T044 [P] [US4] Cover info pagination, update, rotation, takeOver and unlink contracts including stale generations and revoked shares in server/routes/api/gitSync.test.ts.
- [ ] T045 [P] [US4] Race owner departure, group access loss, disable/re-enable, takeover and unlink against active operations using independent transactions in server/commands/gitLifecycle.test.ts.

### Implementation

- [ ] T046 [US4] Observe team, membership, group, user and collection changes in server/queues/processors/GitAccessProcessor.ts. Invalidate leases and generations transactionally in server/commands/gitLifecycle.ts, abort active requests, disconnect stale writers and reconcile eligible re-enabled links.
- [ ] T047 [US4] Implement validated rotation, scope retirement with resource rematching and reset base, direction cancellation, fresh-credential takeover and paused unlink in server/commands/gitLifecycle.ts. Preserve owner on ordinary updates, purge secrets and operational mappings on unlink and retain pages, imports and audit history.
- [ ] T048 [US4] Add generation-checked management and cursor info RPCs in server/routes/api/gitSync.ts. Require unlink for repository changes, restrict credential reuse to unchanged destinations and return newest 20 runs per page.
- [ ] T049 [US4] Build contract reader and manager projections in server/presenters/gitSync.ts, server/presenters/collection.ts and server/presenters/share.ts. Reauthorize active share scope on refresh and isolate manager paths and bounded diagnostics.
- [ ] T050 [US4] Add update, rotation, takeover, unlink and recovery controls to app/scenes/Collection/GitSettings.tsx and scoped refresh with bounded public polling and eviction on revocation to app/stores/GitSyncStore.ts.
- [ ] T051 [US4] Mount accessible “Synced with Git” header and run details in authenticated and public collection views via app/components/GitSyncBadge.tsx and app/scenes/Collection/index.tsx. Include clean source, branch, Open in Git, owner, hook, last success or empty state, pending, paused and safe failures.
- [ ] T052 [US4] Emit durable sanitized creation, modification, transfer, deletion and run snapshots in server/commands/gitLifecycle.ts and server/commands/gitRun.ts. Include FR-020 fields, preserve document activity and aggregate workspace links, distinct daily commits by direction, latency and conflict rates in server/utils/git/metrics.ts.

## Phase 7: Polish & cross-cutting concerns

- [ ] T053 Run focused collocated Vitest suites, Yarn type, lint and build checks from specs/001-git-backed-collections/quickstart.md. Verify responsive keyboard flows, redaction across logs and shares, migration compatibility and unchanged provider previews.
- [ ] T054 Execute the four-host and partner matrix in specs/001-git-backed-collections/quickstart.md. Record SC-001–005 evidence including every timing miss from first edit, ordinary versus induced conflicts and replay counts. Keep rolling spacing even on misses.
- [ ] T055 Verify entitlement gating in server/policies/gitSync.ts for January 5, 2027 beta and evidence-gated March 16, 2027 cloud and self-hosted GA with opt-outs preserved. Rehearse disabling ingress and execution before worker removal without losing checkpoints.

## Dependencies & Execution Order

Setup T001–T002 → foundation T003–T011 → US1 T012–T023 → US2 T024–T032 → US3 T033–T043 → US4 T044–T052 → polish T053–T055.

US2 reuses US1’s import pipeline. US3 needs US2’s verified remote comparison and live update path. US4 reader and management work can start after US1 with seeded runs, but complete lifecycle verification needs both directions. Keep delivery gated until protections and acceptance checks pass.

Within each story, write failing checks first, then implement in order except for independent groups below. Run each focused suite and the independent scenario before advancing. Use isolated server tests for module mocks or resets.

## Parallel examples

- **Setup and foundation** — Run T001 with T002, then after T003 split T004–T008 by model.
- **US1** — Split T012–T015 across RPC, provider, parser and worker fixtures.
- **US2** — Run T024–T026 concurrently against separate webhook, reconciliation and collaboration fixtures.
- **US3** — Pair T033 with T034, then implement T035 and T036 independently before association registration.
- **US4** — Pair T044 contract coverage with T045 transaction races using separate test records.

## Implementation Strategy

Demonstrate the MVP after US1 using a disposable private repository and a nested first import. Treat this as an internal checkpoint. Add verified push delivery next, then enable grouped publication only with conflict preservation and read-only enforcement. Finish public visibility and management before the release checks. Use the independent scenarios as regression checks at each increment.
