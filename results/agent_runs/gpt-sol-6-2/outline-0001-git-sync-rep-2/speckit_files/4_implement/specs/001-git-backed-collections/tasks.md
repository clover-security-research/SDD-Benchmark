---
description: Implementation tasks for Git-Backed Collections
---

# Tasks for Git-Backed Collections

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [contracts](contracts/git-sync.md), and [quickstart](quickstart.md).

**Format** — Sequential task IDs, optional [P] for independent work, and story labels for story tasks. Paths are repository-relative. Proposed new source filenames follow the plan's repository structure. Model citations use exact entity names and camelCase field names for the data model's prose definitions.

## Phase 1 | Setup

Prepare the worker runtime and shared feature types.

- [X] T001 [P] Add system Git to supported worker images in Dockerfile and Dockerfile.base and verify availability in the worker runtime.
- [X] T002 [P] Define provider, direction, run states and separate reader and manager response types in shared/types/gitSync.ts from contracts/git-sync.md.

## Phase 2 | Foundational prerequisites

Establish durable state, transport and mutation authority before connecting a collection.

- [X] T003 [P] Add workspace-scoped Sequelize migrations with foreign keys, active uniqueness, tombstone support and recent-run indexes under server/migrations/ using the repository migration generator.
- [X] T004 [P] Implement encrypted link persistence in server/models/GitSyncLink.ts using data-model.md fields `Git link.collectionId`, `Git link.workspaceId`, `Git link.ownerId`, `Git link.provider`, `Git link.repositoryUrl`, `Git link.branch`, `Git link.folder`, `Git link.direction`, `Git link.repositoryCredential`, `Git link.webhookCredential`, `Git link.generation`, `Git link.state`, `Git link.lastSuccessfulInboundCommit`, `Git link.lastSuccessfulInboundAt`, `Git link.lastSuccessfulSyncCommit` and `Git link.lastSuccessfulSyncAt`.
- [X] T005 [P] Add workspace preferences and operator-controlled beta eligibility in server/models/Team.ts and server/env.ts using data-model.md fields `Workspace settings.syncEnabled`, `Workspace settings.betaEligibility`, `Workspace settings.approvedDestinations`, `Workspace settings.approvedDestinations.origin` and `Workspace settings.approvedDestinations.privateRanges`.
- [X] T006 [P] Implement mapping, run and reconciliation intent persistence in server/models/GitSyncMapping.ts, server/models/GitSyncRun.ts and server/models/GitSyncReconciliationIntent.ts using data-model.md fields `Document mapping.linkId`, `Document mapping.documentId`, `Document mapping.gitPath`, `Document mapping.lastCommonBlob`, `Document mapping.lastCommonCommit`, `Document mapping.lastSynchronizedRevision`, `Document mapping.lastObservedRemoteBlob`, `Document mapping.state`, `Document mapping.retryMarker`, `Sync run.linkId`, `Sync run.generation`, `Sync run.kind`, `Sync run.state`, `Sync run.verifiedCommit`, `Sync run.processedFileCount`, `Sync run.totalFileCount`, `Sync run.failedFileCount`, `Sync run.notificationAt`, `Sync run.startedAt`, `Sync run.endedAt`, `Sync run.failureCode`, `Sync run.managerSummary`, `Sync run.createdAt`, `Reconciliation intent.linkId`, `Reconciliation intent.generation`, `Reconciliation intent.path`, `Reconciliation intent.scanScope`, `Reconciliation intent.observedCommit`, `Reconciliation intent.desiredAction`, `Reconciliation intent.failureCode` and `Reconciliation intent.retryAt`.
- [X] T007 Implement destination validation and address-pinned HTTPS egress in server/services/gitSync/egress.ts and server/utils/fetch.ts, including redirects, TLS hostname verification, origin-bound credentials and separate bounded image reads.
- [X] T008 Implement trusted branch resolution, access probes and bounded temporary bare-repository fetch and object inspection in server/services/gitSync/transport.ts. Isolate Git configuration, credentials, helpers and proxy settings. Disable hooks, LFS and submodules and clean up temporary storage.
- [X] T009 Implement current workspace, owner and generation checks with transactional fences in server/services/gitSync/authority.ts and server/policies/gitSync.ts. Add renewable per-link Redis coordination, transactional scheduling, non-fatal post-commit dispatch and recovery sweeping in server/queues/tasks/GitSyncTask.ts and server/queues/tasks/index.ts.

## Phase 3 | User Story 1 — Publish repository documentation in Outline (P1, MVP)

**Goal** — Connect an import-only repository folder and keep Outline current.

**Independent test** — Link nested docs, then push add, rename, update and removal as a contributor without an Outline account. Check progress, stable identity and open-editor refresh. Reject invalid signatures and ignore wrong-branch signals without changing the cursor.

- [X] T010 [P] [US1] Cover gitSync.test, gitSync.save and signed webhook contracts for GitHub, GitLab, Gitea and generic HTTPS in server/routes/api/gitSync/gitSync.test.ts, including wrong ref, invalid credentials, rate and body limits, stale generation and canonical collection IDs.
- [X] T011 [P] [US1] Cover duplicate and delayed notifications, missing history, partial progress, rename and restoration identity, malformed content, images and persisted collaboration state in server/services/gitSync/inbound.test.ts.
- [X] T012 [US1] Implement OKF title and front matter parsing, final-tree identity validation, path fallback, deterministic nesting and index handling in server/models/helpers/OKFHelper.ts and server/services/gitSync/tree.ts. Exclude reserved conflict paths and preserve unmatched documents.
- [X] T013 [US1] Implement bounded same-commit image resolution and eligible absolute image attachment imports in server/services/gitSync/images.ts. Retain inaccessible references and record scoped errors.
- [X] T014 [US1] Integrate inbound create, move, archive, restore and revision updates in server/commands/gitSyncApply.ts and server/collaboration/GitSyncExtension.ts using existing commands, locked Yjs replacement, trailing-node normalization and stale editor invalidation. Implement data-model.md `Attribution and audit.sourceCommit`, `Attribution and audit.displayAuthor` and `Attribution and audit.verifiedActor` across revisions, activity and notifications.
- [X] T015 [US1] Implement incremental or full trusted-head reconciliation, per-file checkpoints, durable partial-path retries and newer-head follow-up in server/services/gitSync/inbound.ts. Recheck authority before mutations and update scan and successful-sync markers separately.
- [X] T016 [US1] Implement tracked-document content and placement restrictions for From Git only in server/policies/document.ts and applicable command, collaboration, API and MCP mutation entry points reached through that policy. Preserve normal read, comment and share rights.
- [X] T017 [US1] Implement provider signature/token verification and delivery deduplication in server/services/gitSync/providers.ts and bounded raw-body webhook dispatch in server/routes/api/gitSync/webhook.ts. Authenticate before scheduling trusted-head work.
- [X] T018 [US1] Implement test and save schemas, route registration and management presentation in server/routes/api/gitSync/schema.ts, server/routes/api/gitSync/gitSync.ts, server/routes/api/index.ts and server/presenters/gitSync.ts. Probe required read/write capability, normalize defaults and embedded credentials, use fresh credentials on origin change, and queue initial or reconfiguration reconciliation.
- [X] T019 [US1] Implement connection form, inline results, webhook setup, import progress and read-only editing and placement controls in app/scenes/Collection/GitSyncSettings.tsx, app/stores/GitSyncStore.ts and app/scenes/Document/components/GitSyncReadOnlyNotice.tsx. Connect the form and notice to existing collection settings and document actions.

## Phase 4 | User Story 2 — Send Outline edits to Git (P2)

**Goal** — Export authorized batched changes and retain both sides of simultaneous edits.

**Independent test** — Edit and move a two-way page within one window. Verify the latest Markdown, path and attribution in Git. Then change both sides and verify the Git primary file, distinct Outline conflict copy and notice.

- [X] T020 [P] [US2] Cover batching, successor work, revoked editor, lease rejection, ambiguous push recovery, feedback suppression and conflicts including remote deletion and occupied conflict paths in server/services/gitSync/outbound.test.ts.
- [X] T021 [P] [US2] Cover conflict notice presentation and credential-free URL behavior in app/scenes/Document/components/GitSyncConflictNotice.test.tsx.
- [X] T022 [US2] Add migrations and models in server/migrations/, server/models/GitSyncExportIntent.ts and server/models/GitSyncConflict.ts implementing data-model.md fields `Export intent.linkId`, `Export intent.documentId`, `Export intent.generation`, `Export intent.firstPendingEditAt`, `Export intent.dueAt`, `Export intent.latestAuthorizedRevision`, `Export intent.editorId`, `Export intent.sourcePath`, `Export intent.destinationPath`, `Export intent.conflictSnapshotRevision`, `Export intent.candidateCommit`, `Export intent.candidateParent`, `Export intent.state`, `Conflict record.mappingId`, `Conflict record.sourceOutlineRevision`, `Conflict record.upstreamBlob`, `Conflict record.upstreamDeletion`, `Conflict record.conflictCopyPath`, `Conflict record.pushCommit` and `Conflict record.createdAt`.
- [X] T023 [US2] Capture durable authorized publish, edit and move intents in the mutation transaction through server/commands/gitSyncScheduleExport.ts and server/queues/processors/GitSyncProcessor.ts. Anchor debounce to the first pending edit, retain a successor and suppress inbound feedback.
- [X] T024 [US2] Implement OKF export, stable URLs, deterministic path moves and captured author plus service committer in server/services/gitSync/exportTree.ts. Add bounded expected-head push and candidate recovery to server/services/gitSync/transport.ts.
- [X] T025 [US2] Implement outbound authority rechecks, durable candidate recording before push, retry on rejection, and recognition of own commits without skipping unrelated changes in server/services/gitSync/outbound.ts and server/services/gitSync/inbound.ts.
- [X] T026 [US2] Implement common-baseline conflict detection, snapshot-before-import and collision-safe copy handling in server/services/gitSync/conflicts.ts. Persist confirmed copies and expose notices through server/presenters/document.ts and app/scenes/Document/components/GitSyncConflictNotice.tsx.

## Phase 5 | User Story 3 — Inspect and manage a link (P3)

**Goal** — Expose provenance to readers and give managers recovery and lifecycle controls.

**Independent test** — Compare private reader, manager and public share views after a failure. Revoke the owner during work, take over and reconcile, then disable or unlink with pending work and verify existing documents remain available.

- [X] T027 [P] [US3] Cover gitSync.info, gitSync.takeover, gitSync.unlink, credential rotation and stale generation in server/routes/api/gitSync/lifecycle.test.ts. Exercise a queued mutation and in-flight push across lifecycle transitions.
- [X] T028 [P] [US3] Cover workspace toggle and approved destinations in server/routes/api/teams/teams.test.ts and public credential-free provenance in server/routes/api/shares/shares.test.ts.
- [X] T029 [US3] Implement lifecycle and fencing in server/services/gitSync/lifecycle.ts and server/queues/processors/GitSyncProcessor.ts. Pause on authority loss, rotate credentials, honor generation changes, reconcile trusted head on resume, reset changed branch/folder baselines, and remove secrets on unlink. Serialize disable, unlink and takeover with bounded in-flight pushes.
- [X] T030 [US3] Implement takeover, unlink, rotation and info contracts in server/routes/api/gitSync/gitSync.ts and server/presenters/gitSync.ts. Limit webhook secret issuance to authenticated uncached management responses and sanitize failures.
- [X] T031 [US3] Implement admin-only toggle and destination approval updates in server/routes/api/teams/teams.ts and server/routes/api/teams/schema.ts and connect controls in app/scenes/Settings/GitSync.tsx. Cancel affected work and preserve documents.
- [X] T032 [US3] Expose reader-safe provenance on private collection and public share paths in server/presenters/collection.ts, server/routes/api/shares/shares.ts, app/scenes/Collection/GitSyncBadge.tsx and app/scenes/Shared/GitSyncBadge.tsx.
- [X] T033 [US3] Implement manager history, owner details, sanitized diagnostics, confirm-credential takeover, edit, rotation and unlink controls in app/scenes/Collection/GitSyncSettings.tsx and app/stores/GitSyncStore.ts.

## Phase 6 | Polish and cross-cutting validation

Verify release behavior and measure outcomes.

- [X] T034 Record sanitized lifecycle and run diagnostics and measure linked collections, inbound/outbound commits, changed files, duration, push-to-visible latency and conflict frequency in server/services/gitSync/telemetry.ts using data-model.md `Attribution and audit.lifecycleEvent`, `Attribution and audit.runEvent` and `Attribution and audit.diagnosticCode`.
- [ ] T035 Execute specs/001-git-backed-collections/quickstart.md across supported worker deployments and provider fixtures. Verify SC-001 through SC-005, including separate initial/recovery timing, beta setup and conflict measurement, and existing Git unfurl behavior. Run the collocated suites, TypeScript and lint using package.json.

Local validation covered the HTTPS Git fixture, signed requests for all four provider modes, database migrations, and the HTTPS fixture in both Docker images. T035 still needs live-provider and design-partner measurements for the release criteria.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → Polish. US2 builds on trusted inbound reconciliation and can be verified with a seeded two-way link. US3 builds on US1 link state and uses US2 to verify cancellation of in-flight pushes. Within each story, write the listed tests before implementation, then implement state and services before wiring routes and UI.

## Parallel examples

- US1 — Write the RPC and provider contract tests alongside the inbound reconciliation tests.
- US2 — Write outbound worker tests alongside document conflict notice tests.
- US3 — Write lifecycle RPC and fence tests alongside workspace settings and public share tests.

## Implementation strategy

Complete setup, foundation and US1 for the MVP. Validate an import-only link end to end before adding two-way export and conflict handling. Then deliver management recovery and public provenance, followed by quickstart and beta measurement.
