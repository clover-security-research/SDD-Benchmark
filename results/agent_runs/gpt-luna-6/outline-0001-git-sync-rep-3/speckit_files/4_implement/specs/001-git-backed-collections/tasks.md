---
description: "Task list for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/git-sync-api.md](contracts/git-sync-api.md)

**Tests**: The feature spec and plan define independent validation scenarios and focused test coverage, but do not request test-first task generation. Test tasks are omitted; use each story’s independent test criteria and [quickstart.md](quickstart.md) during implementation validation.

**Organization**: Tasks are grouped by user story so each product increment can be implemented and validated independently after its dependencies.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel because it changes separate files and has no incomplete-task dependency.
- **[Story]**: User story this task implements (US1, US2, US3); setup, foundation, and polish tasks have no story label.
- Every task includes the implementation file path.

## Path Conventions

This is the existing TypeScript monorepo. Paths below are relative to the repository root and follow the feature structure in `plan.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish shared feature types and deployment configuration used by the implementation.

- [X] T001 [P] Define provider, direction, link status, run status, and reader-safe Git sync wire types in `shared/types/gitSync.ts`.
- [X] T002 [P] Add the administrator-configurable outbound Git host allowlist setting and safe defaults in `server/env.ts`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add persistent sync state, workspace preference, and common authorization and serialization prerequisites before story work.

- [X] T003 [P] Implement the `GitLink` model and encrypted credential fields in `server/models/GitLink.ts`, following `data-model.md` definitions for `GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.ownerId`, `GitLink.ownerName`, `GitLink.accessToken`, `GitLink.webhookSecret`, `GitLink.webhookTokenHash`, `GitLink.lastSyncedCommitSha`, `GitLink.lastSuccessfulSyncAt`, `GitLink.status`, `GitLink.createdById`, `GitLink.createdAt`, `GitLink.updatedAt`, and `GitLink.deletedAt`.
- [X] T004 [P] Implement the `GitLinkFile` path/resource/base-revision mapping model in `server/models/GitLinkFile.ts`, following `data-model.md` definitions for `GitLinkFile.id`, `GitLinkFile.gitLinkId`, `GitLinkFile.documentId`, `GitLinkFile.path`, `GitLinkFile.resourceUrl`, `GitLinkFile.blobSha`, `GitLinkFile.commitSha`, `GitLinkFile.lastSyncedDirection`, `GitLinkFile.lastSyncedAt`, and `GitLinkFile.archivedAt`.
- [X] T005 [P] Implement the `GitSyncRun` state, timestamps, bounded diagnostics, and run-history model in `server/models/GitSyncRun.ts`, following `data-model.md` definitions for `GitSyncRun.id`, `GitSyncRun.gitLinkId`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.state`, `GitSyncRun.beforeCommitSha`, `GitSyncRun.afterCommitSha`, `GitSyncRun.filesChanged`, `GitSyncRun.startedAt`, `GitSyncRun.finishedAt`, `GitSyncRun.pushReceivedAt`, `GitSyncRun.requestDetails`, `GitSyncRun.responseDetails`, `GitSyncRun.errorCode`, and `GitSyncRun.errorMessage`.
- [X] T006 Create `server/migrations/<timestamp>-create-git-sync-tables.js` with the three tables, foreign keys, per-collection/path/resource uniqueness, run indexes, and deletion behavior required by `data-model.md`.
- [X] T007 Register `GitLink`, `GitLinkFile`, and `GitSyncRun` in `server/models/index.ts` and add associations required by their queries.
- [X] T008 Add the enabled-by-default `TeamPreference.GitSync` workspace preference in `shared/types/team.ts` and persist/read it through the existing Team preference path, following `data-model.md` for `TeamPreference.GitSync`.
- [X] T009 Implement collection-management authorization checks for Git link create, test, update, takeover, and unlink in `server/policies/GitLinkPolicy.ts`.
- [X] T010 Implement per-link serialization and worker eligibility checks for active links and the current workspace preference in `server/services/git/GitSyncLock.ts`.

**Checkpoint**: Models, migration, authorization, workspace preference, and worker gating are available to all story implementations.

---

## Phase 3: User Story 1 - Link a collection and receive Git updates (Priority: P1) 🎯 MVP

**Goal**: Let a manager validate and link a repository folder, import its current OKF documents, and keep the collection aligned with eligible branch pushes.

**Independent Test**: Create a link to a disposable repository folder and complete the initial import. Push an added, edited, moved, and removed Markdown file; verify the collection reflects each change, resource URLs preserve document identity, removals archive documents, another-branch pushes are ignored, and no credential is exposed.

### Implementation for User Story 1

- [X] T011 [P] [US1] Define the provider-neutral repository operations for connection checks, refs, paginated trees, revision-pinned reads, comparisons, and commits in `server/services/git/GitRepositoryProvider.ts`.
- [X] T012 [P] [US1] Implement the GitHub repository API adapter using the shared provider interface in `server/services/git/GitHubProvider.ts`.
- [X] T013 [P] [US1] Implement the GitLab repository API adapter using the shared provider interface in `server/services/git/GitLabProvider.ts`.
- [X] T014 [P] [US1] Implement the Gitea/Forgejo and compatible Contents API adapter using the shared provider interface in `server/services/git/GiteaProvider.ts`.
- [X] T015 [US1] Normalize HTTPS repository URLs, extract embedded credentials, enforce the configured host allowlist on requests and redirects, reject unsafe local targets, and prevent cross-host credential forwarding in `server/services/git/GitRepositoryUrl.ts`.
- [X] T016 [US1] Add Zod request schemas for `gitLinks.test` and `gitLinks.create`, including provider, URL, branch, folder, token, and direction fields, in `server/routes/api/gitLinks/schema.ts`.
- [X] T017 [US1] Implement the manager-only `gitLinks.test` action so it validates repository access without persistence and returns sanitized provider failures in `server/routes/api/gitLinks/test.ts`.
- [X] T018 [US1] Implement `gitLinkCreator` to persist normalized link configuration, encrypt credentials, create its webhook authentication material, record the initial run, and enqueue import after commit in `server/commands/gitLinkCreator.ts`.
- [X] T019 [US1] Implement and register the manager-only `gitLinks.create` action and one-time webhook-secret response in `server/routes/api/gitLinks/create.ts` and `server/routes/api/gitLinks/index.ts`.
- [X] T020 [US1] Verify provider signatures from raw bounded webhook requests, validate push events, record unrelated-branch deliveries as skipped, enqueue valid work, and return 202 without inline repository access in `server/routes/webhooks/gitSync.ts`.
- [X] T021 [US1] Mount the public Git webhook route before the application catch-all in `server/routes/index.ts`.
- [X] T022 [US1] Implement the initial and subsequent inbound queue task to recheck link and workspace eligibility, serialize by link, fetch the configured branch head, and persist run state in `server/queues/tasks/GitSyncTask.ts`.
- [X] T023 [US1] Stage and validate the complete scoped tree delta before mutation, then atomically apply document/mapping updates and advance the link cursor in `server/commands/gitSyncReconciler.ts`.
- [X] T024 [US1] Parse bounded OKF YAML front matter and Markdown, validate canonical resource URLs within the linked collection/team, and exclude marked conflict copies in `server/services/git/OKFDocument.ts`.
- [X] T025 [US1] Reconcile creates, edits, resource-based moves, folder nesting, `index.md` parents, and archived removals through existing document commands and archive/mover flows in `server/commands/gitSyncReconciler.ts`.
- [X] T026 [US1] Resolve relative images from the document’s exact Git revision and import external absolute images with bounded reads into stable Outline attachments in `server/services/git/GitImageImporter.ts`.
- [X] T027 [US1] Resolve commit authors by exact case-insensitive workspace email and persist source attribution through the existing revision/activity flow in `server/commands/gitSyncReconciler.ts`.

**Checkpoint**: A repository link can be created and safely converges to the configured branch’s current collection content after initial import or push notification.

---

## Phase 4: User Story 2 - Send Outline edits back to Git (Priority: P2)

**Goal**: Publish eligible Outline document changes to the linked branch with correct authorship, debounce, and conflict preservation; enforce From Git only editing restrictions.

**Independent Test**: With an active two-way link, publish, edit, create, and move documents, then verify the branch contains corresponding OKF files and grouped commits with the Outline editor as author. Advance a remote file before an outbound edit and verify the remote file remains intact, an Outline conflict copy is written, and conflict status is visible. For a From Git only link, verify UI and direct server edits are rejected.

### Implementation for User Story 2

- [X] T028 [US2] Subscribe to eligible document create, publish, edit, and move events and schedule a per-link/document debounced outbound job after commit in `server/commands/gitOutboundScheduler.ts`.
- [X] T029 [US2] Implement the outbound queue task to recheck link/workspace state, skip From Git only links, serialize writes, and create a redacted outbound run in `server/queues/tasks/GitOutboundTask.ts`.
- [X] T030 [US2] Serialize current document content and supported metadata to OKF Markdown with a canonical resource URL in `server/services/git/OKFDocument.ts`.
- [X] T031 [US2] Compare the remote blob/base commit with `GitLinkFile`, commit unchanged-base files with editor author and Outline committer, and update mapping/run state in `server/queues/tasks/GitOutboundTask.ts`.
- [X] T032 [US2] Preserve an advanced remote file and write a deterministic sibling conflict copy with `_outline_conflict` metadata; record conflict activity and reader-safe document notice in `server/queues/tasks/GitOutboundTask.ts` and `server/presenters/gitLink.ts`.
- [X] T033 [US2] Enforce From Git only document content immutability in server mutation commands and linked-document editor UI in `server/commands/documentUpdater.ts` and `app/scenes/Document/components/Editor.tsx`.

**Checkpoint**: Two-way changes reach Git with bounded debounce and safe conflict copies; From Git only content rejects edits in both client and server paths.

---

## Phase 5: User Story 3 - See synchronization status and manage a link (Priority: P3)

**Goal**: Show reader-safe Git status and run diagnostics, and let collection managers update, take over, rotate secrets, or unlink safely while workspace administrators control feature availability.

**Independent Test**: View the collection badge and public share status as a reader, inspect run history with redacted diagnostics, and as a manager change settings, rotate credentials, take over an offboarded owner’s link, and unlink. Verify unauthorized actions fail, disabling pauses queued work, ownership takeover does not expose credentials, and unlink retains documents while preventing further sync.

### Implementation for User Story 3

- [X] T034 [P] [US3] Implement reader-safe link and run presenters that redact all credentials and bound diagnostic details in `server/presenters/gitLink.ts`.
- [X] T035 [US3] Implement authenticated `gitLinks.info` and paginated `gitLinks.runs` read actions with collection-read authorization in `server/routes/api/gitLinks/info.ts` and `server/routes/api/gitLinks/runs.ts`.
- [X] T036 [US3] Implement `gitLinkUpdater` operations for branch/folder/direction validation, token rotation, owner takeover, unlink invalidation, and cancel/skip of outstanding work in `server/commands/gitLinkUpdater.ts`.
- [X] T037 [US3] Implement manager-only `gitLinks.update`, `gitLinks.rotateWebhookSecret`, `gitLinks.takeOver`, and `gitLinks.delete` actions in `server/routes/api/gitLinks/update.ts`, `server/routes/api/gitLinks/rotateWebhookSecret.ts`, `server/routes/api/gitLinks/takeOver.ts`, and `server/routes/api/gitLinks/delete.ts`.
- [X] T038 [US3] Extend the administrator-authorized team update action to persist the Git sync workspace preference in `server/routes/api/teams/teams.ts`.
- [X] T039 [P] [US3] Add the workspace administrator Git synchronization enable/disable control using `TeamPreference.GitSync` in `app/scenes/Settings/GitSyncSettings.tsx`.
- [X] T040 [P] [US3] Add the collection Git badge showing repository, branch, last successful commit/time, and open-in-Git link for readers and public shares in `app/scenes/Collection/components/GitSyncBadge.tsx`.
- [X] T041 [US3] Add the collection sync panel for initial-import progress, recent runs, webhook URL, sanitized failures, and manager actions in `app/scenes/Collection/components/GitSyncPanel.tsx`.
- [X] T042 [US3] Add create, connection-test, edit, token-rotation, and direction controls to the collection link dialog in `app/components/Collection/GitLinkDialog.tsx`.
- [X] T043 [US3] Add the client link model and API-backed store for link info, run pagination, mutations, and one-time secret handling in `app/models/GitLink.ts` and `app/stores/GitLinksStore.ts`.

**Checkpoint**: Readers can understand sync state without seeing secrets; managers and administrators can exercise authorized lifecycle controls without losing collection content.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete operational visibility and ensure the feature’s safety, latency, and bounded-resource requirements are represented in production metrics.

- [X] T044 [P] Record linked collections, inbound/outbound commits, push-to-visible latency, conflicts, run duration, provider, and changed-file measures with bounded-cardinality tags in `server/logging/Metrics.ts`.
- [X] T045 Verify all Git API presenters, stored diagnostics, logs, and metrics omit access tokens, webhook secrets, credential-bearing URLs, and identifier metric tags; correct leaks in `server/presenters/gitLink.ts`, `server/routes/webhooks/gitSync.ts`, `server/queues/tasks/GitSyncTask.ts`, `server/queues/tasks/GitOutboundTask.ts`, and `server/logging/Metrics.ts`.
- [X] T046 Validate bounded pagination and response reads for repository trees, files, webhook bodies, YAML metadata, external images, and provider diagnostics in `server/services/git/GitRepositoryProvider.ts`, `server/services/git/OKFDocument.ts`, `server/services/git/GitImageImporter.ts`, and `server/routes/webhooks/gitSync.ts`.
- [ ] T047 Run the manual validation scenarios in `specs/001-git-backed-collections/quickstart.md` against the implemented link, inbound, outbound, lifecycle, and metrics flows.

  Local validation completed with focused Git URL and OKF tests, TypeScript, formatting, lint, production build, and the migration against isolated PostgreSQL. The interactive browser/provider lifecycle scenarios were not run because no disposable Git provider or account credentials were available.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; shared contracts and outbound-host configuration can be implemented in parallel.
- **Foundational (Phase 2)**: Depends on Setup and blocks all stories. The three model files can be implemented in parallel; migration and model registration follow their definitions.
- **User Stories (Phase 3+)**: Depend on Foundational. Complete P1 first to provide usable persisted links, mappings, and provider operations.
- **Polish (Phase 6)**: Depends on the relevant story behavior being implemented.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; no dependency on another story. Delivers the MVP link and inbound synchronization flow.
- **User Story 2 (P2)**: Starts after Phase 2 and uses the link, provider, and file mapping established by US1. Its outbound path can be implemented after shared link contracts are available, but end-to-end validation requires an active link.
- **User Story 3 (P3)**: Starts after Phase 2 and consumes link/run state from US1 and outbound runs/conflicts from US2. Reader status can be implemented as soon as US1 status exists.

### Within Each User Story

- Complete shared provider interfaces before provider adapters; adapters can be implemented in parallel.
- Complete authenticated link creation and webhook validation before inbound worker application.
- Complete OKF parsing and staged reconciliation before extending those paths for outbound identity/conflict handling.
- Complete reader presenters and server lifecycle commands before wiring their client controls.

### Parallel Opportunities

- T001 and T002 can run in parallel.
- T003, T004, T005, and T008 use separate files and can be developed in parallel after T001/T002; T006 and T007 depend on the model definitions.
- T012, T013, and T014 are independent provider adapters after T011 defines the interface.
- T038 and T039 are separate client surfaces; T034 is a server presenter task independent of the UI files.
- T044 can proceed independently after metric dimensions are confirmed; final redaction and quickstart validation require the feature flows to exist.

---

## Parallel Example: User Story 1

```bash
# After T011 defines the shared provider interface, implement adapters independently:
Task: "Implement GitHub repository API adapter in server/services/git/GitHubProvider.ts"
Task: "Implement GitLab repository API adapter in server/services/git/GitLabProvider.ts"
Task: "Implement Gitea/Forgejo adapter in server/services/git/GiteaProvider.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3 to deliver link validation, creation, initial import, and inbound updates.
3. Validate the P1 independent test and the inbound scenarios in `quickstart.md`.
4. Release the inbound synchronization increment before adding outbound writes.

### Incremental Delivery

1. Setup and foundation establish shared types, persistence, permission checks, and workspace gating.
2. User Story 1 provides an importable Git-backed collection.
3. User Story 2 adds outbound editing and conflict preservation.
4. User Story 3 adds status visibility and lifecycle controls.
5. Polish tasks verify operational metrics and safety constraints across delivered stories.

### Parallel Team Strategy

1. Complete Setup and agree on model/interface contracts.
2. Build the three adapters concurrently after the provider interface is stable.
3. Assign the inbound reconciliation, outbound writer, and reader/status UI work to separate contributors once foundational persistence is ready, coordinating shared file boundaries.

---

## Notes

- `[P]` means the task can be worked on alongside another task without editing the same file or depending on unfinished work.
- Story labels map directly to the prioritized user stories in `spec.md`.
- Data-model constraints are referenced by exact entity and field in the implementing model tasks.
- Focused test commands and manual scenarios are listed in `quickstart.md`; this task list does not add test-first tasks.
