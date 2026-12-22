---
description: "Implementation tasks for Git-backed collections"
---

# Tasks for Git-backed collections

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/git-sync.md), and [quickstart](quickstart.md).

Each checklist item names its implementation or verification files. [P] identifies tasks that can run alongside another named task once their shared prerequisites are ready. US1 and US2 are P1, and US3 is P2. File names for new modules are implementation choices. Verification follows the specification’s acceptance scenarios and provider fixtures.

## Phase 1 — Setup

- [X] T001 [P] Package Git in the worker runtime through `Dockerfile.base` and `Dockerfile`. Confirm the runtime can invoke Git and create disposable object stores.
- [X] T002 [P] Define shared provider, direction, run outcome, progress and audience-specific API types in `shared/types/gitSync.ts` using `contracts/git-sync.md`.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Add the workspace setting and beta enrollment check in `shared/types/team.ts` and `server/models/Team.ts`. Apply the default and rollout rules from `data-model.md` for `Workspace preference.Workspace` and `Workspace preference.Git sync enabled`.
- [X] T004 [P] Generate the Git sync migration with Sequelize CLI, using `server/migrations/20261208000000-create-git-sync.js` as the planned path with the CLI timestamp. Register the models in `server/models/index.ts`. Use canonical UUID foreign keys, UTC timestamps and validated text object IDs per `data-model.md`.
  - In `server/models/GitSyncLink.ts`, implement the canonical definitions in `data-model.md` for `Git link.UUID`, `Git link.collection FK`, `Git link.owner FK`, `Git link.provider`, `Git link.sanitized repository URL`, `Git link.branch`, `Git link.normalized folder`, `Git link.direction`, `Git link.encrypted token and webhook secret`, `Git link.visibility`, `Git link.generation`, `Git link.status and pause reason`, and `Git link.last successful inbound head and time`. Use the existing encrypted field decorator.
  - In `server/models/GitSyncMapping.ts`, implement the canonical definitions in `data-model.md` for `Document mapping.Link FK`, `Document mapping.document FK`, `Document mapping.active repository-relative path`, `Document mapping.stable resource URL derived from document identity`, `Document mapping.shared blob ID or absent marker`, `Document mapping.last applied Git snapshot`, and `Document mapping.optional conflict state`. Enforce live uniqueness and retain baselines for pending work.
  - In `server/models/GitSyncRun.ts`, implement the canonical definitions in `data-model.md` for `Sync run.Link and generation`, `Sync run.initiating event`, `Sync run.direction`, `Sync run.base/head or resulting commit`, `Sync run.timestamps`, `Sync run.changed-file count`, `Sync run.result`, `Sync run.progress`, and `Sync run.redacted diagnostic code and safe message`. Index and bound recent history, with distinct reader and manager diagnostic fields.
  - In `server/models/GitSyncWork.ts`, implement the canonical definitions in `data-model.md` for `Pending sync work.Link and generation`, `Pending sync work.work kind`, `Pending sync work.desired branch reconciliation or document/revision and editor`, `Pending sync work.due time`, `Pending sync work.next attempt`, `Pending sync work.prepared commit and expected remote head`, and `Pending sync work.outcome`. Enforce outstanding-work uniqueness, index due work and acknowledge by revision.
  - In `server/models/GitSyncConflict.ts`, implement the canonical definitions in `data-model.md` for `Conflict record.Link`, `Conflict record.mapping`, `Conflict record.source version`, `Conflict record.competing Git version`, `Conflict record.prepared copy path and commit`, and `Conflict record.timestamp`. Persist the deduplication identity across retries.
- [X] T005 [P] Implement HTTPS destination validation, pinned egress, deployment-approved private host and port rules and connection-scoped credentials in `server/services/gitSync/egress.ts`. Reject redirects and unrelated internal destinations, and give image requests independent destination rules.
- [X] T006 Implement bounded smart-HTTPS Git operations in `server/services/gitSync/transport.ts` using T005. Isolate and clean up disposable object stores, cap execution, disk and object reads, validate object IDs, and use a scoped credential helper. Support branch discovery, immutable tree/blob reads and expected-head writes. Check prospective write access where available, use authenticated receive-pack discovery for generic servers, and enforce branch rules on writes. Verify public visibility by anonymous repository and ref access.
- [X] T007 Implement per-link serialization and admission in `server/services/gitSync/admission.ts` and `server/policies/collection.ts` after T003–T004. Resolve canonical collection IDs, recheck generation, feature state and current owner authority at mutation boundaries, and expose a drain operation for workspace disable and unlink. Record a visible pause when the owner loses authority. Keep locks scoped to mutations and bounded admitted writes.
- [X] T008 Implement durable enqueue, claim, retry and revision-aware acknowledgment in `server/services/gitSync/work.ts`, `server/queues/tasks/GitSyncTask.ts`, `server/queues/index.ts` and `server/services/cron.ts` after T007. Dispatch bounded job payloads after commit with non-fatal enqueue and periodic recovery. Record run transitions, progress and retryable outcomes. Reject stale generations before side effects.

## Phase 3 — User Story 1 · Link a collection and receive Git changes (P1, MVP)

**Independent test** — As a manager, test credentials, save a link and follow its initial import from the setup panel. Push nested changes as a contributor without an Outline account and observe them in an open editor. Verify identity survives a rename, only confirmed removals archive pages, and verified and unverified authors display correctly.

### Acceptance coverage

- [X] T009 [P] [US1] Add test, initial save and status contract cases in `server/routes/api/gitSync/setup.test.ts`, covering manager access, credential forms, sanitized errors, stale generation and durable baseline import.
- [X] T010 [P] [US1] Add push contract and transport cases in `server/routes/gitSyncWebhook.test.ts` and `server/services/gitSync/transport.test.ts` for the four provider choices, including an approved private HTTPS fixture, exact refs, rejected authentication, bounded reads and blocked redirects.
- [X] T011 [P] [US1] Add inbound integration cases in `server/services/gitSync/reconcile.test.ts` for incomplete, delayed and repeated pushes, force pushes, hierarchy and synthetic parents, ambiguous resource references, confirmed removals, image retries, verified attribution and persisted collaborative state.

### Implementation

- [X] T012 [P] [US1] Implement candidate validation, defaults, credential extraction, connection testing and initial save in `server/commands/gitSyncLinkCreator.ts` and `server/routes/api/gitSync/setupSchema.ts`. Reject ambiguous credentials, validate access by direction, and save encrypted config and durable first import atomically.
- [X] T013 [P] [US1] Implement provider-specific constant-time authentication and bounded push admission in `server/services/gitSync/push.ts`, `server/routes/gitSyncWebhook.ts` and `server/routes/index.ts`. Acknowledge irrelevant or duplicate verified events without repeating effects. Persist eligible reconciliation intent before returning accepted.
- [X] T014 [P] [US1] Plan changes from verified commit trees in `server/services/gitSync/inboundPlan.ts`. Compare the last applied and current linked head, including after force pushes. Resolve existing mappings and unique OKF resource URLs across the target snapshot before planning moves and deletions. Exclude paths outside the folder and reserved conflict copies.
- [X] T015 [P] [US1] Implement bounded relative and absolute image imports in `server/services/gitSync/images.ts`. Read relative assets from the same commit and folder, reuse attachment storage and request filtering, and retain failed references with retry work tied to the source and document version.
- [X] T016 [P] [US1] Implement trusted provider identity resolution and provenance in `server/services/gitSync/attribution.ts`, `server/models/Revision.ts` and `server/models/Event.ts`. Apply `data-model.md` definitions for `Git attribution.Existing revision and event records carry Git origin`, `Git attribution.commit provenance`, and `Git attribution.safe display name and optional verified member ID`. Authorize writes through the current owner, resolve only independently verified active members, and use a safe “via Git” display for other authors.
- [X] T017 [US1] Implement transactional document apply in `server/commands/gitSyncDocumentApplier.ts` and `server/commands/documentCollaborativeUpdater.ts` after T014–T016. Reuse `server/models/helpers/OKFHelper.ts`, document commands, revision/activity/notification paths and collaborative broadcasts. Apply title, hierarchy and moves before removals, bind arriving index files to synthetic parents, and update mappings in the same transaction. Use a document row lock, trailing-node normalization and `DocumentHelper.applyToState`.
- [X] T018 [US1] Implement the inbound worker in `server/services/gitSync/reconcile.ts` and connect it in `server/queues/tasks/GitSyncTask.ts` after T017. Apply checkpoints idempotently in link order, advance the successful head only after the snapshot is applied, and record image warnings and retryable failures without losing progress.
- [X] T019 [US1] Register `gitSync.test`, initial `gitSync.save` and policy-projected `gitSync.info` in `server/routes/api/gitSync/gitSync.ts` and `server/routes/api/index.ts` after T012. Add webhook setup and import progress presentation in `server/presenters/gitSync.ts`, while keeping tokens and restricted diagnostics out of reader output.
- [X] T020 [US1] Integrate the manager setup flow, inline test status, webhook instructions and import progress in `app/stores/GitSyncStore.ts`, `app/scenes/Collection/components/GitSyncSettings.tsx` and `app/scenes/Collection/index.tsx` after T019.

## Phase 4 — User Story 2 · Publish Outline edits back to Git (P1)

**Independent test** — Start with an imported two-way link. Publish, rapidly edit and move a page. Check the latest OKF and commit attribution. Repeat with a competing destination change and an occupied conflict filename. Switch to inbound-only while an editor is open and verify writes are rejected while reading still works.

### Acceptance coverage

- [X] T021 [P] [US2] Add real Git export cases in `server/services/gitSync/export.test.ts` covering publications, latest revision coalescing, descendant moves, author/committer, conflicts, no-op echoes and a crash after remote acceptance.
- [X] T022 [P] [US2] Add inbound-only boundary cases in `server/policies/gitSyncDocument.test.ts` and `server/collaboration/GitSync.test.ts` covering API and command writes, already-open sessions and existing read/share access.

### Implementation

- [X] T023 [P] [US2] Implement deterministic OKF and path planning in `server/services/gitSync/outboundPlan.ts` using `server/models/helpers/OKFHelper.ts`. Include stable resource URLs, editor attribution, descendant path changes and shared blob or absent markers at source and destination.
- [X] T024 [P] [US2] Implement reusable inbound-only enforcement in `server/services/gitSync/readOnly.ts`, `server/policies/document.ts`, `server/collaboration/AuthenticationExtension.ts` and `server/collaboration/PersistenceExtension.ts`. Check current mapping and direction for content writes and reevaluate existing sessions before persistence.
- [X] T025 [US2] Wire command enforcement and durable outbound intent into `server/commands/documentCreator.ts`, `server/commands/documentUpdater.ts`, `server/commands/documentMover.ts` and `server/collaboration/PersistenceExtension.ts` after T024. Persist intent in the mutation transaction, exclude Git-originated updates, dispatch the first eligible edit promptly and retain the latest revision during the per-document 60-second window.
- [X] T026 [US2] Implement the export worker in `server/services/gitSync/export.ts` and `server/queues/tasks/GitSyncTask.ts` after T023 and T025. Compare blobs at both source and destination, commit with expected-head admission and recover ambiguous outcomes from the stored prepared commit. Advance shared baselines on success. Preserve competing Git paths, deduplicate deterministic conflict copies with collision-safe variants, and keep local edits recoverable during inbound races.
- [X] T027 [US2] Present mapped read-only state and audience-safe conflict notices through `server/presenters/document.ts`, `app/models/Document.ts` and `app/scenes/Document/index.tsx` after T026. Apply read-only state in the editor and preserve normal reading and sharing behavior.

## Phase 5 — User Story 3 · Inspect and manage a link (P2)

**Independent test** — View a failed private-repository link as a manager, signed-in reader and public visitor. Suspend the owner, verify the paused reason, then take over and retry as an eligible manager. Disable or unlink with pending work and check both sides for blocked writes and preserved documents.

### Acceptance coverage

- [X] T028 [P] [US3] Add management contract and lifecycle scenarios in `server/routes/api/gitSync/lifecycle.test.ts` covering retry, takeover, reconfiguration, rotation, generation mismatch and draining before disable or unlink returns.
- [X] T029 [P] [US3] Add visibility scenarios in `server/presenters/gitSync.test.ts` and `server/routes/api/shares/gitSync.test.ts` comparing manager, authorized reader, public share and unauthorized views. Seed credentials and verify their exclusion from reader responses and operational errors.

### Implementation

- [X] T030 [P] [US3] Implement retry, reconfigure, rotate, takeover and unlink commands in `server/commands/gitSyncLinkManager.ts` using live connection checks, owner authorization and generation fencing. Establish fresh scope baselines, keep old-scope documents, preserve pending revisions safely when changing generations, and drain admitted writes before unlink returns.
- [X] T031 [P] [US3] Wire admin enable/disable through `server/routes/api/teams/schema.ts`, `server/commands/teamUpdater.ts` and `app/scenes/Settings/Features.tsx`, registering the Features view through the Settings navigation. Close workspace write admission and drain admitted writes before disable returns.
- [X] T032 [US3] Extend the RPC schema and handlers in `server/routes/api/gitSync/setupSchema.ts` and `server/routes/api/gitSync/gitSync.ts` after T030. Support save updates and register retry, takeover and unlink, with expected generations, policy checks and rate limits. Wire manager controls into `app/scenes/Collection/components/GitSyncSettings.tsx` and `app/stores/GitSyncStore.ts`.
- [X] T033 [P] [US3] Extend projections in `server/presenters/gitSync.ts`, `server/presenters/collection.ts`, `server/presenters/share.ts` and `server/routes/api/shares/shares.ts`. Reuse existing lookup permissions. Show source details only for managers or verified public repositories. Give managers owner, webhook, last success and allowlisted diagnostics, and give authorized readers bounded, safe outcomes and errors.
- [X] T034 [US3] Build the badge, Open in Git link and status panel in `app/scenes/Collection/components/GitSyncStatus.tsx`, `app/scenes/Collection/index.tsx` and `app/scenes/Shared/index.tsx` after T033. Display the same scope-appropriate status for authorized public visitors.
- [X] T035 [US3] Add lifecycle auditing, operational redaction and rollout measurements in `server/services/gitSync/observability.ts`, `server/commands/gitSyncLinkCreator.ts`, `server/commands/gitSyncLinkManager.ts` and `server/queues/tasks/GitSyncTask.ts` after T030. Record creation, changes, ownership transfer and unlink, plus direction, commit, file count, duration, outcome and document activity. Capture setup completion, linked collection counts, daily commits, visibility latency and conflict frequency.

## Phase 6 — Polish and cross-cutting verification

- [ ] T036 Run focused Vitest suites, migration checks, `yarn tsc` and `yarn lint`, then exercise the browser and repository scenarios in `specs/001-git-backed-collections/quickstart.md`. Verify permission boundaries and credential filtering across all provider fixtures, and assess SC-001–SC-004 using the specified fixture, latency and beta measures.

The local verification used a disposable smart-HTTPS Git repository, PostgreSQL, Redis and a headless Chromium session. Thirteen local inbound runs measured 0.54 seconds median and 1.27 seconds p95 from run start to finish. Hosted-provider write verification, counterpart visibility latency, and live rollout measurements remain open under T036.

## Dependencies and parallel examples

- Setup → Foundation → US1 → US2 → US3 → cross-cutting verification. US3 lifecycle and projection work can start once US1 establishes the link and status interfaces. Validate the US3 conflict projection and disable behavior with US2 integrated.
- Foundation — T003, T004 and T005 can run together. T006 follows T005. T007 follows T003 and T004, then T008 follows T007.
- US1 — Run T009–T011 alongside one another before implementation. Once foundations are ready, T012–T016 can proceed on distinct files. T017 integrates the inbound plan, images and attribution. T018 wires worker execution. T019 and T020 deliver the setup path once configuration can be saved.
- US2 — Run T021 and T022 together before implementation. T023 and T024 can proceed independently. T025 follows T024 because both touch persistence. T026 joins path planning and intent persistence, and T027 consumes the resulting state.
- US3 — Run T028 and T029 together before implementation. T030, T031 and T033 can proceed independently. T032 follows lifecycle commands and T034 follows the projections. Apply T035 after lifecycle commands and the US2 worker changes to avoid overlapping edits.

## Implementation strategy

Deliver US1 first as the MVP. Verify a manager can link a repository, see import progress and receive external contributor changes with preserved document identity. Add US2 and verify outbound publication, conflict preservation and inbound-only enforcement. Finish US3 with lifecycle recovery and reader-facing status, then run the full quickstart validation.
