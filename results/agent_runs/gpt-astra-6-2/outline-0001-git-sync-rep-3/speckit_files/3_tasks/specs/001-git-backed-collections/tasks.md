---
description: "Implementation tasks for Git-backed collections"
---

# Tasks: Git-Backed Collections

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [product contract](contracts/product.md), [transport contract](contracts/transport.md) and [validation guide](quickstart.md).

Paths are repository-relative. Each phase starts after its prerequisites below. Within a phase, execute in order except for the identified parallel groups. Run story contract checks against the normal entry points. Use collocated Vitest coverage for new business logic and the quickstart for end-to-end acceptance.

## Phase 1 · Setup

Prepare the runtime and shared contract types.

- [ ] T001 [P] Install native Git and trusted CA certificates in the final worker stage of `Dockerfile`. Verify both are available as the runtime user and document the non-container prerequisites in `docs/SERVICES.md`.

- [ ] T002 [P] Define provider, direction, run outcome, safe diagnostic and separate viewer/settings RPC types in `shared/types/gitSync.ts` from the two contracts. Add the Git import service discriminator in `shared/types/fileOperations.ts`.

## Phase 2 · Foundation

Establish durable state, worker authority and a single transfer ordering protocol before enabling any story.

- [ ] T003 [P] Define tenant and owner associations, historical identity, encrypted secret attributes and safe default selection in `server/models/GitSyncLink.ts`. Implement the fields and indexes defined in [data-model.md](data-model.md) for `GitSyncLink.teamId`, `GitSyncLink.collectionId`, `GitSyncLink.ownerId`, `GitSyncLink.ownerDisplayName`, `GitSyncLink.provider`, `GitSyncLink.repositoryUrl`, `GitSyncLink.branch`, `GitSyncLink.folder`, `GitSyncLink.direction`, `GitSyncLink.credentials`, `GitSyncLink.webhookSecret`, `GitSyncLink.webhookId`, `GitSyncLink.generation`, `GitSyncLink.lastSuccessfulInboundCommit`, `GitSyncLink.lastSuccessfulInboundAt`, `GitSyncLink.latestCompletedSyncCommit`, `GitSyncLink.latestCompletedSyncAt`.

- [ ] T004 [P] Define active identity and case-sensitive path mappings with archival history in `server/models/GitSyncMapping.ts`. Implement the fields and indexes defined in [data-model.md](data-model.md) for `GitSyncMapping.linkId`, `GitSyncMapping.documentId`, `GitSyncMapping.path`, `GitSyncMapping.kind`, `GitSyncMapping.lastAppliedCommit`, `GitSyncMapping.baseBlobId`, `GitSyncMapping.syncedRevision`, `GitSyncMapping.lastOutboundCommitAt`.

- [ ] T005 [P] Define ordered recoverable runs with bounded delivery metadata and sanitized diagnostics in `server/models/GitSyncRun.ts`. Implement the fields and indexes defined in [data-model.md](data-model.md) for `GitSyncRun.linkId`, `GitSyncRun.generation`, `GitSyncRun.sequence`, `GitSyncRun.kind`, `GitSyncRun.deduplicationKey`, `GitSyncRun.before`, `GitSyncRun.after`, `GitSyncRun.deliveredAt`, `GitSyncRun.changedPaths`, `GitSyncRun.reconciliationMarker`, `GitSyncRun.ownerSnapshot`, `GitSyncRun.state`, `GitSyncRun.attempts`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.nextAttemptAt`, `GitSyncRun.affectedCount`, `GitSyncRun.diagnostic`, `GitSyncRun.importId`.

- [ ] T006 [P] Define due edits and durable immutable write intent, including source version, expected ref, result commit, author and intended mapping or conflict path in `server/models/GitSyncPendingEdit.ts`. Implement the fields and indexes defined in [data-model.md](data-model.md) for `GitSyncPendingEdit.linkId`, `GitSyncPendingEdit.generation`, `GitSyncPendingEdit.documentId`, `GitSyncPendingEdit.version`, `GitSyncPendingEdit.lastEditorId`, `GitSyncPendingEdit.targetPath`, `GitSyncPendingEdit.firstEligibleAt`, `GitSyncPendingEdit.nextEligibleAt`, `GitSyncPendingEdit.preparedWriteIntent`.

- [ ] T007 [P] Define conflict reservations, run-generation association and document lookup in `server/models/GitSyncConflict.ts`. Implement the fields and indexes defined in [data-model.md](data-model.md) for `GitSyncConflict.linkId`, `GitSyncConflict.generation`, `GitSyncConflict.documentId`, `GitSyncConflict.sourceRevision`, `GitSyncConflict.runId`, `GitSyncConflict.canonicalPath`, `GitSyncConflict.siblingPath`, `GitSyncConflict.observedBlobId`, `GitSyncConflict.preservedCommit`.

- [ ] T008 Register the five models in `server/models/index.ts`. Generate the additive Sequelize migration (target `server/migrations/20261223000000-create-git-sync-tables.js`, retain the CLI timestamp) with foreign keys, active unique indexes, history/due-work indexes and reverse-order rollback matching the records table in data-model.md.

- [ ] T009 Implement shared workspace-then-exclusive-link transaction fencing in `server/commands/gitSyncFence.ts`. Recheck preference, active generation, direction and collection-scoped delegation at final writes. Drain admitted writes and resolve uncertain remote outcomes before acknowledging configuration changes.

- [ ] T010 Claim durable work in sequence and recover missed after-commit scheduling, interrupted runs and due edits in `server/queues/tasks/GitSyncDispatchTask.ts`. Register periodic recovery, bound worker concurrency and pass IDs and generation only to Bull.

- [ ] T011 Implement the isolated bare smart-HTTPS transport in `server/models/helpers/GitSyncTransport.ts` per contracts/transport.md, including exact-origin credential helper, DNS pinning, private-host rules, disabled redirects/hooks/ambient config, streamed budgets, bounded execution and cleanup on every exit.

- [ ] T012 Implement the allowlisted, bounded diagnostic constructor in `server/models/helpers/GitSyncDiagnostic.ts`. Share it across probes, persisted runs, logging and public responses.

## Phase 3 · US1 — Bring runbooks into Outline (P1, MVP)

**Independent test** — A manager links a private GitLab branch. A reader opens its nested runbook with the expected title, parent and stored image. A reader cannot test or change the link.

- [ ] T013 [P] [US1] Exercise test/create/settings RPC shapes, slug resolution, manager and reader permissions, duplicate creates, direction-specific probes, secret isolation and pending progress in `server/routes/api/gitSync/gitSync.test.ts`.

- [ ] T014 [P] [US1] Cover root manifest versus authored index, absent titles, synthetic parents, duplicate and foreign claims, broken images, replay and preserved local pages in `server/commands/gitSyncImport.test.ts`.

- [ ] T015 [US1] Add the gitSync preference to `shared/types/team.ts`, its admin-only validation and fenced disable/re-enable behavior to `server/routes/api/teams/teams.ts`, and the Features toggle to `app/scenes/Settings/Application.tsx`. Preserve explicit opt-outs and reconcile missed work on re-enable.

- [ ] T016 [US1] Validate HTTPS clone input, split credentials, reject conflicting sources and unsafe refs/paths, and apply folder/direction defaults in `server/routes/api/gitSync/schema.ts`. Implement exact-branch read and non-mutating write probes with branch restrictions in `server/models/helpers/GitSyncProbe.ts`.

- [ ] T017 [US1] Implement and register test/create/settings RPCs in `server/routes/api/gitSync/gitSync.ts`. Authorize direct/group collection managers before I/O, use the loaded UUID, rate-limit probes and secret reads, require personal settings sessions and no-store secret responses. Verify access and atomically create link, provider-specific setup secret and pending initial run.

- [ ] T018 [US1] Build the pinned-tree OKF identity and placement plan in `server/commands/gitSyncImport.ts` using `server/models/helpers/OKFHelper.ts`. Validate claims across the whole selection before mutation, prefer in-collection resource then resource-less path, handle indexes, title fallback and synthetic parent promotion.

- [ ] T019 [US1] Stage revision-pinned relative images and bounded unauthenticated absolute image reads in `server/commands/gitSyncImages.ts`. Revalidate each external redirect, reuse storage helpers, persist stable attachment URLs and expire orphan uploads.

- [ ] T020 [US1] Apply parent-first chunks in `server/commands/gitSyncApply.ts` using normal document commands, targeted row locks, withTrailingNode and DocumentHelper.applyToState. Commit document, mapping, attachment references, revision and scoped event together, broadcast after commit and skip identical content/placement.

- [ ] T021 [US1] Run initial imports in `server/queues/tasks/GitSyncImportTask.ts`. Retry occupied Import slots, report progress and failing paths, respect locked Import terminal states and advance checkpoint only after all chunks succeed.

- [ ] T022 [US1] Enforce From Git only across document commands, batch/MCP paths and active collaborative writes using `server/models/helpers/GitSyncWritePolicy.ts` and `server/collaboration/PersistenceExtension.ts`. Check mapped descendants on moves/deletes and preserve ordinary commenting, unrelated pages and delegated inbound writes.

- [ ] T023 [US1] Wire the collection Git form into `app/components/Collection/CollectionEdit.tsx` with a typed `app/stores/GitSyncStore.ts`. Display inline probe detail, webhook setup and pending/import progress. Mirror progress in `app/scenes/Settings/Import.tsx` under existing listing permissions and reflect read-only mappings in `app/scenes/Document/index.tsx`.

## Phase 4 · US2 — Publish a reviewed Git change (P1)

**Independent test** — Push edits, a resource-preserving rename and a deletion. Observe final content in an open editor, preserved links, stars, comments and history, correct authorship and an archived deletion.

- [ ] T024 [P] [US2] Cover raw provider authentication, Gitea compatibility headers, headerless hints, no downgrade, limits, duplicates and every transport-contract response in `server/routes/api/gitSync/webhook.test.ts`.

- [ ] T025 [P] [US2] Exercise reordered deliveries, truncated paths, rewritten history, path swaps, partial retries, repaired heads and final per-file author selection in `server/commands/gitSyncReconcile.test.ts`.

- [ ] T026 [US2] Register POST /api/gitSync.webhook/:linkId in `server/routes/api/gitSync/webhook.ts`. Limit source/link traffic and raw bytes before parsing, verify the stored provider against original bytes per transport contract, persist deduplicated minimal delivery or wakeup before acknowledgment and suppress suspended work.

- [ ] T027 [US2] Reconcile verified branch commits in `server/commands/gitSyncReconcile.ts`. Union provider paths and supplement from trees, derive generic changes independently, skip ancestors, bridge missing commits, handle rewritten/deleted branches and supersede repaired failures from the last successful checkpoint.

- [ ] T028 [US2] Extend `server/commands/gitSyncApply.ts` to stage identity moves as a set before removals, preserve unrelated children, archive mapped removals with context and apply each final change once. Ignore reserved conflict siblings and acknowledged own effects while retaining intervening independent changes.

- [ ] T029 [US2] Resolve the responsible commit for each final change including deletion in `server/commands/gitSyncAttribution.ts`. Match literal case-insensitive workspace email, persist matched actor or historical owner plus external author on revisions/events and set trusted inbound origin independently of authorization.

- [ ] T030 [US2] Propagate provenance through `server/presenters/revision.ts`, `server/presenters/document.ts` and activity/notification presenters and renderers so revision history, last editor, activity and notifications consistently show matched members or the external name via Git.

## Phase 5 · US3 — Send an Outline edit back to Git (P1)

**Independent test** — Publish, repeatedly edit and move a page. Inspect resource, final text, paths, timing and author/committer. Induce divergence twice and verify the original and both conflict copies survive with a page notice.

- [ ] T031 [P] [US3] Exercise conditional ref updates, concurrent Git changes, protected branch rejection and lost acknowledgment against the transport contract in `server/models/helpers/GitSyncPush.test.ts`.

- [ ] T032 [P] [US3] Cover coalescing across restart, trailing edits during dispatch, subtree moves, conflict-name collisions, self-delivery and read-only suppression in `server/queues/tasks/GitSyncOutboundTask.test.ts`.

- [ ] T033 [US3] Capture eligible publish, edit and hierarchy events durably with the document transaction in `server/commands/gitSyncCapture.ts` and document command call sites. Coalesce newest version/editor per document, include moved descendants, ignore trusted inbound activity and wake dispatch after commit.

- [ ] T034 [US3] Build OKF and fresh ancestry-based paths in `server/commands/gitSyncExport.ts`. Include canonical resource, compare source and destination against stored bases, preserve remote changes and reserve first free .outline-conflict.md or numbered sibling under serialization.

- [ ] T035 [US3] Prepare reproducible commit objects and persist intent before bounded conditional fast-forward in `server/models/helpers/GitSyncPush.ts`. Credit latest editor as author and Outline as committer. Refetch and reassess on rejection, confirm prepared commit after uncertain replies.

- [ ] T036 [US3] Dispatch and finalize eligible intents in `server/queues/tasks/GitSyncOutboundTask.ts` under mutation fences, honoring the 60-second window and trailing version. Update mappings or conflict record conditionally and retain the inbound checkpoint for independent reconciliation.

- [ ] T037 [US3] Expose document-scoped conflict status in `server/presenters/document.ts` and render an accessible conflict notice on the affected page in `app/scenes/Document/index.tsx`.

## Phase 6 · US4 — Understand and manage a link (P2)

**Independent test** — Compare manager, reader and public-share diagnostics after a failure. Suspend the owner, transfer the link and unlink during pending work. Check personal access, continued automation before unlink, drained writes and retained pages.

- [ ] T038 [P] [US4] Cover info/update/takeover/delete response contracts, generation races, credential rotation, disable and unlink drainage in `server/routes/api/gitSync/gitSync.test.ts`.

- [ ] T039 [P] [US4] Verify public collection, document-only and revoked shares plus reader-safe diagnostics at the response boundary in `server/routes/api/shares/gitSync.test.ts`.

- [ ] T040 [US4] Implement update/takeover/delete in `server/routes/api/gitSync/gitSync.ts`. Validate resulting settings, require new credentials on origin change, conflict on stale generation, fence old work, reconcile new selection or resume transferred work. Allow disabled unlink, revoke webhook and erase secrets while preserving pages.

- [ ] T041 [US4] Verify and enforce active-user checks for former owners across sessions, API keys and connected apps in `server/middlewares/authentication.ts` and its credential resolvers. Keep automated collection delegation independent from personal access.

- [ ] T042 [US4] Build the viewer projection and info RPC in `server/presenters/gitSync.ts` and `server/routes/api/gitSync/gitSync.ts`. Extend `server/routes/api/shares/shares.ts` from the resolved public collection share only. Apply contract field allowlist, safe diagnostics and Other-host browser fallback.

- [ ] T043 [US4] Render the shared keyboard-accessible Synced with Git badge/panel in `app/scenes/Collection/index.tsx` and `app/scenes/Shared/Collection.tsx`. Include source, branch, owner, webhook address, Open in Git, pending/last success, recent runs and safe failures. Extend `app/components/Collection/CollectionEdit.tsx` for reconfiguration, rotation, takeover and unlink.

- [ ] T044 [US4] Emit committed gitSync.created, gitSync.updated, gitSync.deleted and gitSync.run activity through `server/commands/gitSyncAudit.ts`. Include workspace, collection, link, commit, count and duration. Aggregate workspace link totals, distinct daily commits by direction, push latency and conflicts separately from initial imports.

## Phase 7 · Polish and cross-cutting validation

Verify all four stories through the supported clients, hosts and worker runtime.

- [ ] T045 Run focused Vitest suites and the provider, permissions, collaboration, recovery and offboarding matrix in `specs/001-git-backed-collections/quickstart.md`. Check attachment share permissions, active editor direction changes and zero late writes after fencing.

- [ ] T046 Measure the quickstart steady-state scenarios in `specs/001-git-backed-collections/quickstart.md`: healthy transfers within 60 seconds, median inbound below 15 seconds, at most one conflict copy per 1,000 completed syncs and both versions retained in every induced conflict. Cross-check metrics against run history.

- [ ] T047 Verify rollout defaults in `shared/constants.ts` and `shared/types/team.ts` for internal GitHub use, January 5 design-partner beta and targeted March 16, 2027 cloud/self-hosted 1.14 GA. Validate existing and new workspace defaults plus explicit opt-out preservation.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3 → US4 → final validation is the incremental delivery order. US2 reuses the US1 importer. US3 can start after US1 using seeded mappings and the trusted event-origin contract, then validate echo handling with US2. US4 lifecycle and projection work can start after US1. Complete its drainage scenarios with both transfer directions available. Serialize changes to shared RPC, document presenter and collection settings files.

| Phase | Tasks that can run together once prerequisites are complete |
| --- | --- |
| Setup | T001 runtime and T002 shared types |
| Foundation | T003–T007 model definitions, then integrate in T008 |
| US1 | T013 RPC checks and T014 import checks |
| US2 | T024 webhook checks and T025 reconciliation checks |
| US3 | T031 transport checks and T032 outbound worker checks |
| US4 | T038 manager RPC checks and T039 public-share checks |

## Implementation strategy

Deliver phases 1–3 as the first-import MVP. Demonstrate the private GitLab runbook scenario before enabling ongoing transfers. Add reviewed inbound changes, then outbound publication and conflict preservation. Complete lifecycle and public status acceptance before the rollout gates. Use each phase’s independent test as its checkpoint.
