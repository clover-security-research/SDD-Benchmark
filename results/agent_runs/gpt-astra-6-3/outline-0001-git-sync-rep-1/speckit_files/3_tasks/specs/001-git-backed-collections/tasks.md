# Tasks: Git-Backed Collections

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [contracts/git-sync.md](contracts/git-sync.md) and [quickstart.md](quickstart.md). Paths are repository-relative. [P] marks independent work within the indicated batch. Write the acceptance suites before implementing each story. Use collocated Vitest files and disposable HTTPS fixtures.

## Phase 1 — Setup

- [ ] T001 [P] Install Git in the Dockerfile runner and document native web and worker prerequisites in specs/001-git-backed-collections/quickstart.md.
- [ ] T002 [P] Define provider, direction, probe, lifecycle, run and audience-specific RPC types in shared/types/gitSync.ts and export through shared/types/index.ts.

## Phase 2 — Foundational prerequisites

Complete before starting any story. Field references below use the record names from [data-model.md](data-model.md). For prose-only fields, camelCase names identify the corresponding phrases in row order. Revision and Event share the final metadata row.

- [ ] T003 Generate server/migrations/<timestamp>-add-git-sync.js with yarn sequelize migration:create --name=add-git-sync. Implement reversible schema for T004–T009 with UUIDs, timestamps, scoped foreign keys, uniqueness, partial and lookup indexes, retained history and safe owner deletion per data-model.md.
- [ ] T004 [P] Register preference in shared/schema.ts and shared/types/team.ts and implement beta eligibility, GA fallback respecting opt-outs and availability fencing in server/models/Team.ts per data-model.md Team.gitSync and Team.availabilityEpoch.
- [ ] T005 [P] Implement encrypted configuration, owner snapshot and independent success tracking in server/models/GitLink.ts per data-model.md GitLink.collectionId, GitLink.teamId, GitLink.provider, GitLink.origin, GitLink.repositoryPath, GitLink.branch, GitLink.folder, GitLink.mode, GitLink.ownerId, GitLink.ownerSnapshot, GitLink.deployUsername, GitLink.token, GitLink.hookSecret, GitLink.hookId, GitLink.generation, GitLink.state, GitLink.inboundCursor, GitLink.lastSuccessfulCommit, GitLink.lastSuccessfulAt and GitLink.latestRunId.
- [ ] T006 [P] Implement identity, dependency and baseline storage in server/models/GitMapping.ts per data-model.md GitMapping.linkId, GitMapping.selectionGeneration, GitMapping.documentId, GitMapping.resource, GitMapping.path, GitMapping.kind, GitMapping.sharedBlob, GitMapping.sharedPath, GitMapping.sharedRevision, GitMapping.contentFingerprint, GitMapping.imagePaths, GitMapping.imageBlobs, GitMapping.archived and GitMapping.lastOutboundCommitAt.
- [ ] T007 [P] Implement durable ordering, deduplication and delivery recovery in server/models/GitWork.ts per data-model.md GitWork.linkId, GitWork.generation, GitWork.teamEpoch, GitWork.sequence, GitWork.kind, GitWork.deliveryKey, GitWork.tip, GitWork.documentId, GitWork.latestLocalVersion, GitWork.editorId, GitWork.dueAt, GitWork.leaseExpiry, GitWork.attempt, GitWork.proposedCommit and GitWork.includedVersion.
- [ ] T008 [P] Implement run history and replay results in server/models/GitRun.ts per data-model.md GitRun.linkId, GitRun.teamId, GitRun.collectionId, GitRun.generation, GitRun.ownerSnapshot, GitRun.direction, GitRun.trigger, GitRun.before, GitRun.tip, GitRun.receivedAt, GitRun.startedAt, GitRun.endedAt, GitRun.visibleAt, GitRun.processed, GitRun.total, GitRun.changedCount, GitRun.outcome, GitRun.provider, GitRun.diagnostics, GitRun.pathResults (run/path key), GitRun.appliedBlob and GitRun.revision.
- [ ] T009 [P] Implement divergence deduplication and recovery state in server/models/GitConflict.ts per data-model.md GitConflict.linkId, GitConflict.documentId, GitConflict.localRevision, GitConflict.remoteBlob, GitConflict.siblingPath, GitConflict.commit, GitConflict.createdAt and GitConflict.resolvedAt.
- [ ] T010 Register models in server/models/index.ts and implement active manager, reader and independent collection grant checks in server/policies/gitSync.ts. Scope by team, canonical collection and current generation.
- [ ] T011 Implement transactional enqueue, nonfatal afterCommit delivery, oldest eligible claim, lease renewal, stale attempt rejection and per-link execution locking in server/commands/gitWork.ts. Recheck epoch, generation and grant before mutations and support draining dispatched writes.
- [ ] T012 Wire BaseTask dispatch and periodic due/expired recovery in server/queues/tasks/GitSyncTask.ts and server/queues/index.ts. Parallelize distinct links, record outcomes and keep last success on failure.

## Phase 3 — US1 Publish a repository folder in Outline (P1, MVP)

**Goal and independent test** — Start with an unlinked collection. Test bad and valid credentials, save a link and verify scoped nested pages, images, webhook details and progress in both views. Denied requests produce no network traffic.

### Acceptance tests

- [ ] T013 [P] [US1] Cover test/create/info/imports envelopes, slug IDs, duplicate creation, disclosure, role and availability checks, safe probe failures and credential retention boundaries in server/routes/api/gitSync/gitSync.test.ts.
- [ ] T014 [P] [US1] Cover private HTTPS, forbidden destinations, DNS changes, redirects, bounded reads, credential isolation and nonmutating probes in server/utils/git/transport.test.ts.
- [ ] T015 [P] [US1] Exercise initial scope, index parents, malformed metadata, resource collisions, image failure, partial retry, lease races and restart against PostgreSQL and Redis in server/queues/tasks/GitSyncTask.test.ts.

### Implementation

- [ ] T016 [P] [US1] Validate clone credentials, ref, folder, object IDs and segment-safe paths in server/utils/git/selection.ts. Reject competing tokens, ambiguous encodings and escapes.
- [ ] T017 [P] [US1] Allowlist bounded diagnostic fields and recognized excerpts in server/utils/git/diagnostics.ts. Suppress credential bodies and raw errors across logging and tracing in server/routes/index.ts.
- [ ] T018 [US1] Implement isolated temporary bare Git operations in server/utils/git/transport.ts and server/utils/git/askpass.ts per transport contract. Pin approved addresses, restrict service paths, isolate config and secrets via private IPC, cap time, disk, bytes and concurrency and clean up on exit.
- [ ] T019 [US1] Probe exact branch/tree and conditional receive-pack advertisement and dry run in server/utils/git/probe.ts. Distinguish inconclusive access, ambiguous provider failures and connectivity errors without writing.
- [ ] T020 [US1] Authenticate, rate limit, apply CSRF and validate test/create/info/imports in server/routes/api/gitSync/schema.ts and server/routes/api/gitSync/gitSync.ts. Register in server/routes/api/index.ts and authorize before probing.
- [ ] T021 [US1] Reprobe and recheck rights at save in server/commands/gitLinkCreate.ts. Atomically persist delegation, random webhook credentials, creation audit, initial run and work.
- [ ] T022 [P] [US1] Stream the selected snapshot and parse bounded scalar OKF front matter with js-yaml and server/models/helpers/OKFHelper.ts in server/utils/git/tree.ts. Reject aliases, duplicate keys, symlinks and unsupported entries safely. Humanize missing titles and exclude reserved siblings.
- [ ] T023 [P] [US1] Stage same-tip relative assets and separately fetch public web images in server/utils/git/images.ts. Revalidate DNS and redirects, enforce type and streaming limits, store durable attachment redirects and clean failed staging.
- [ ] T024 [US1] Batch resolve trusted resource IDs and fallback paths in server/commands/gitImport.ts. Enforce published collection scope, reject competing claims, build parents top down and preserve unmatched local pages.
- [ ] T025 [US1] Apply each page, attachments, mapping and replay result atomically in server/commands/gitApply.ts. Lock with NO_KEY_UPDATE, reject dirty replacements, normalize with withTrailingNode and merge via DocumentHelper.applyToState. Keep network operations outside transactions.
- [ ] T026 [US1] Connect initial import to server/queues/tasks/GitSyncTask.ts. Persist per-file progress and safe failures, skip successful replay and advance cursor and last success only on complete success.
- [ ] T027 [US1] Project manager-only setup details, named-provider secret and failed paths in server/presenters/gitSync.ts. Paginate authorized initial runs separately from ordinary imports in server/routes/api/gitSync/gitSync.ts.
- [ ] T028 [US1] Register collection-scoped MobX state, coalesced reads, actions and bounded progress refresh in app/stores/GitSyncStore.ts and app/stores/RootStore.ts. Keep submitted credentials out of cached responses.
- [ ] T029 [P] [US1] Mount responsive Settings → Git in app/scenes/Collection/index.tsx and app/scenes/Collection/components/GitSettings.tsx with four providers, docs/ and Two-way defaults, inline testing, disclosure, webhook setup and progress.
- [ ] T030 [P] [US1] Render paginated initial runs and outcomes in app/scenes/Settings/Import.tsx under collection authorization.

## Phase 4 — US2 Maintain pages through Git (P1)

**Goal and independent test** — On a seeded link push additions, edits, a resource move and removal with a page open. Verify live identity, relationships, attribution and archival. Replay invalid and late deliveries without mutations.

### Acceptance tests

- [ ] T031 [P] [US2] Test raw proofs, mixed headers, empty generic JSON, exact repository/ref, limits, obsolete IDs and contract status codes in server/routes/gitSyncHook.test.ts.
- [ ] T032 [P] [US2] Test reversed and truncated pushes, transient files, force pushes, missing branch, image-only edits, identity, live state and member/external credit across all surfaces in server/queues/tasks/GitInbound.test.ts.

### Implementation

- [ ] T033 [P] [US2] Add credit snapshots to server/models/Revision.ts and server/models/Event.ts per data-model.md Revision.origin, Revision.commit, Revision.linkId, Revision.creditId, Revision.creditSnapshot, Revision.externalAuthorName, Revision.viaGit, Revision.actorId, Event.origin, Event.commit, Event.linkId, Event.creditId, Event.creditSnapshot, Event.externalAuthorName, Event.viaGit and Event.actorId.
- [ ] T034 [P] [US2] Mount bounded raw hook before parsers in server/routes/index.ts and server/routes/gitSyncHook.ts. Rate limit sender/link, verify provider-specific proofs in constant time, reject partial markers and queue deduplicated prompts. Ignore unsigned payload instructions.
- [ ] T035 [US2] Fetch configured head independently in server/utils/git/diff.ts. Order reachable tips, fill gaps, skip ancestors, compare unioned paths against final trees and reconcile complete snapshots on lost history. Fail closed on missing branch or incomplete reads.
- [ ] T036 [US2] Resolve last-touch author by unique active exact case-insensitive team email in server/commands/gitCredit.ts. Fall back to owner snapshot via Git with external name, keeping grant authority separate.
- [ ] T037 [US2] Extend server/commands/gitImport.ts for dependency changes, index promotion and demotion, child reparenting, moves, restoration and confirmed unmatched archives after all claims resolve. Suppress dependent removals on failure.
- [ ] T038 [US2] Integrate incremental and initial credit, revision and event paths, documentUpdater and documentMover in server/commands/gitApply.ts and live updates via server/collaboration/APIUpdateExtension.ts. Recheck locked versions and preserve relationships.
- [ ] T039 [US2] Carry consistent credit and Git reference through server/presenters/revision.ts, server/presenters/document.ts, server/presenters/event.ts and server/queues/processors/NotificationsProcessor.ts. Exclude raw author email.
- [ ] T040 [US2] Dispatch ordered inbound work in server/queues/tasks/GitSyncTask.ts with replay-safe progress, visible timestamps and independent inbound cursor. Leave dirty pages pending until US3.

## Phase 5 — US3 Send an incident edit back to Git (P1)

**Goal and independent test** — Publish, continuously edit and move a page on a seeded link. Inspect author, spacing, path and returning push. Induce divergence twice in either order and verify both copies. Switch to inbound only and verify comments still work.

### Acceptance tests

- [ ] T041 [P] [US3] Test timed edits, racing saves, paths, assets, exclusions, rejected and uncertain pushes, repeated conflicts, remote deletion and no echo in server/queues/tasks/GitExport.test.ts.
- [ ] T042 [P] [US3] Test mapped content and subtree restrictions through UI-facing policies, API and connected apps with comment and unmapped controls in server/policies/gitSync.test.ts.
- [ ] T043 [P] [US3] Test mode changes with open sockets, admission, persistence and concurrent first-editor initialization by decoding reloaded state in server/collaboration/AuthenticationExtension.test.ts.

### Implementation

- [ ] T044 [US3] Capture eligible local publish, edit and subtree move intent in server/models/Document.ts and server/collaboration/PersistenceExtension.ts within save transactions. Exclude Git origin, drafts, setup inventory, deletions and cross-collection moves.
- [ ] T045 [US3] Coalesce latest editor/version without sliding deadlines in server/commands/gitWork.ts per data-model.md timing invariants. Prepare early, retain racing edits for the next window and recover overdue work.
- [ ] T046 [P] [US3] Serialize stable resource OKF, safe metadata and image references in server/utils/git/export.ts. Stage sibling assets, preserve names, handle slug collisions and plan atomic parent promotion and descendant moves.
- [ ] T047 [P] [US3] Enforce mapped read-only content and subtree guards in server/policies/document.ts, server/commands/documentUpdater.ts and server/commands/documentMover.ts across API and connected apps. Preserve ordinary comment and unmapped permissions.
- [ ] T048 [US3] Enforce admission and persistence in server/collaboration/AuthenticationExtension.ts and server/collaboration/PersistenceExtension.ts and invalidate active editors across nodes when mode changes.
- [ ] T049 [US3] Compare source and destination baselines on fetched head in server/utils/git/publish.ts. Build one tree with latest editor author and Outline committer, persist proposal before conditional fast-forward, recompare rejection and verify reachability after uncertain delivery.
- [ ] T050 [US3] Protect both directions in server/commands/gitConflict.ts and server/commands/gitApply.ts. Publish local divergence to unused .outline-conflict.md or numbered sibling before replacement or archive. Recheck local revision, retain failed work and never baseline a sibling.
- [ ] T051 [US3] Dispatch eligible exports in server/queues/tasks/GitSyncTask.ts. Update confirmed mappings and included versions, suppress recorded commits without skipping external changes and prohibit inbound-only sends.
- [ ] T052 [US3] Expose authorized document state in server/presenters/document.ts and render persistent conflict or read-only explanation with Open in Git in app/scenes/Document/components/GitNotice.tsx and app/scenes/Document/index.tsx. Disable restricted controls.

## Phase 6 — US4 Inspect and manage a link (P2)

**Goal and independent test** — Inspect a failed run anonymously, offboard the owner, verify continued sync, take over, pause with dirty work, resume and unlink. Confirm old jobs and hooks are inert and both sides retain content.

### Acceptance tests

- [ ] T053 [P] [US4] Test management RPC, stale generations, admin-only preference, paused unlink, rotation, retry, selection and in-flight disable races in server/routes/api/gitSync/gitSync.test.ts.
- [ ] T054 [P] [US4] Test reader and manager projections, live collection versus document-only or revoked shares and safe diagnostics in server/presenters/gitSync.test.ts.
- [ ] T055 [P] [US4] Test suspension and removal across sessions, keys, OAuth and sockets on multiple nodes alongside valid delegation and revoked repository access in server/collaboration/GitOffboarding.test.ts.

### Implementation

- [ ] T056 [US4] Enforce immediate personal revocation on suspension and removal in server/middlewares/authentication.ts and server/collaboration/AuthenticationExtension.ts. Disconnect existing sockets across nodes without revoking independent grants.
- [ ] T057 [US4] Implement admin-only preference updates in server/routes/api/teams/teams.ts and server/commands/gitAvailability.ts. Fence ingress and dispatch, drain writes, retain dirty state and reconcile head before resuming exports.
- [ ] T058 [US4] Implement revalidated update, rotation, takeover, retry and unlink in server/commands/gitLinkManage.ts. Serialize changes, check expected generation, retain omitted credentials only for unchanged repository, rebuild valid work and audit actions. On unlink drain writes, invalidate hooks and remove secrets and bindings while retaining history.
- [ ] T059 [US4] Reconcile changed selections in server/commands/gitImport.ts without archiving retired bindings. Flag old unsent edits, freeze inbound-only pending versions and clear notices only after manager confirmation of reconciled copies.
- [ ] T060 [US4] Expose management actions with current manager checks and validated recovery confirmation on retry in server/routes/api/gitSync/schema.ts and server/routes/api/gitSync/gitSync.ts. Permit local unlink while paused.
- [ ] T061 [US4] Implement reader status precedence, nullable success, clean source, owner, webhook URL, recent summaries and safe failure in server/presenters/gitSync.ts. Integrate live public collection scope in server/routes/api/shares/shares.ts and exclude document-only shares.
- [ ] T062 [US4] Add management actions, event refresh, share-scoped state and pending polling cleanup in app/stores/GitSyncStore.ts.
- [ ] T063 [P] [US4] Reuse keyboard-accessible Synced with Git panel in authenticated and shared headers through app/scenes/Collection/components/Header.tsx and app/components/GitSyncBadge.tsx. Show freshness, run details and Open in Git.
- [ ] T064 [P] [US4] Add edit, rotation, takeover, retry, explicit recovery and unlink controls with stale-state feedback in app/scenes/Collection/components/GitSettings.tsx.
- [ ] T065 [P] [US4] Wire the admin Features toggle and paused explanation into app/scenes/Settings/Features.tsx and app/hooks/useSettingsConfig.ts.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T066 [P] Complete lifecycle and run audit in server/queues/tasks/GitSyncTask.ts and server/commands/gitLinkManage.ts with direction, link, provider, commit, changed count, duration, outcome and sanitized failure context. Review log and trace redaction.
- [ ] T067 [P] Aggregate active links per team, distinct daily commits per link/direction, trusted push-to-visible median, separate receipt latency and copies per 1,000 completed syncs in server/queues/tasks/GitSyncMetricsTask.ts. Register in server/queues/index.ts.
- [ ] T068 Run migration and focused Vitest suites from T013–T015, T031–T032, T041–T043 and T053–T055 plus yarn tsc and yarn lint per specs/001-git-backed-collections/quickstart.md. Verify rollback and reapply on disposable data.
- [ ] T069 Execute specs/001-git-backed-collections/quickstart.md across all providers, private HTTPS, mobile and public views. Record SC-001 through SC-006 evidence, separate outages and initial loads, verify beta gating, GA defaults and rollback preserving work. Track production conflict rate separately.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3 → US4 → polish. Each independent test can start from fixtures representing the preceding checkpoint. Finish each story’s tests before its implementation and run them again at its checkpoint. Serialize edits to shared files.

### Parallel examples

- Foundation — T001 and T002 together, then T004–T009 together after T003.
- US1 — T013–T015 together, then T016 with T017, T022 with T023 and T029 with T030 after the store.
- US2 — T031 with T032, then T033 with T034.
- US3 — T041–T043 together, then T046 with T047 after capture and scheduling.
- US4 — T053–T055 together, then T063–T065 after T062.
- Finish T066 and T067 together before validation.

## Implementation strategy

Use US1 as an isolated initial-import MVP on disposable repositories. Add verified inbound changes in US2. Keep continuous sync out of rollout until US3 protects dirty pages and enforces direction. Complete management and public visibility in US4 before design-partner beta. Gate GA on the walkthrough and operational measurements. The contract has no separate recovery action, so T060 uses explicit confirmation on retry. T003 uses the CLI-generated timestamp.
