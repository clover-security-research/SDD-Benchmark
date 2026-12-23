---

description: "Implementation tasks for Git-Backed Collections"
---

# Tasks: Git-Backed Collections

**Input**: Design documents from `/specs/001-git-backed-collections/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/git-sync.md, quickstart.md

**Tests**: Add the focused collocated Vitest coverage requested by the feature quickstart, using the local Git HTTP fixture and provider-shaped webhook deliveries.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Full-stack monorepo paths are relative to repository root.
- Server commands, models, routes, and workers live under `server/`; React scenes and stores live under `app/`; client-shared preference types live under `shared/`.

---

## Phase 1: Setup

**Purpose**: Add the provider-neutral Git transport dependency required by the implementation.

- [X] T001 Add `isomorphic-git` as a production dependency in `package.json` and update `yarn.lock` with `yarn install`.

---

## Phase 2: Foundational

**Purpose**: Create the durable records, bounded Git transport, and ordered worker foundation required by all user stories.

- [X] T002 [P] Define the `GitLink` Sequelize model and indexes in `server/models/GitLink.ts`, implementing the canonical field rules for `GitLink.id`, `GitLink.teamId`, `GitLink.collectionId`, `GitLink.ownerId`, `GitLink.provider`, `GitLink.repositoryUrl`, `GitLink.branch`, `GitLink.folder`, `GitLink.direction`, `GitLink.accessToken`, `GitLink.webhookSecret`, `GitLink.webhookTokenHash`, `GitLink.lastSuccessfulCommit`, `GitLink.lastSyncedAt`, `GitLink.lastError`, `GitLink.deletedAt`, `GitLink.createdAt`, and `GitLink.updatedAt` from `specs/001-git-backed-collections/data-model.md`.
- [X] T003 [P] Define the `GitSyncRun` Sequelize model and indexes in `server/models/GitSyncRun.ts`, implementing the canonical field rules for `GitSyncRun.id`, `GitSyncRun.gitLinkId`, `GitSyncRun.sequence`, `GitSyncRun.direction`, `GitSyncRun.trigger`, `GitSyncRun.deliveryId`, `GitSyncRun.beforeCommit`, `GitSyncRun.afterCommit`, `GitSyncRun.state`, `GitSyncRun.operation`, `GitSyncRun.changedFiles`, `GitSyncRun.error`, `GitSyncRun.startedAt`, `GitSyncRun.completedAt`, `GitSyncRun.createdAt`, and `GitSyncRun.updatedAt` from `specs/001-git-backed-collections/data-model.md`.
- [X] T004 [P] Define the `GitDocumentLink` Sequelize model and indexes in `server/models/GitDocumentLink.ts`, implementing the canonical field rules for `GitDocumentLink.id`, `GitDocumentLink.gitLinkId`, `GitDocumentLink.documentId`, `GitDocumentLink.repositoryPath`, `GitDocumentLink.resourceReference`, `GitDocumentLink.baseBlobSha`, `GitDocumentLink.baseCommit`, `GitDocumentLink.baseRevisionId`, `GitDocumentLink.lastSyncedAt`, `GitDocumentLink.createdAt`, and `GitDocumentLink.updatedAt` from `specs/001-git-backed-collections/data-model.md`.
- [X] T005 Create the Git link, sync run, and document link tables, foreign keys, partial active-link uniqueness, delivery idempotency, sequence uniqueness, path uniqueness, and lookup indexes in a Sequelize migration under `server/migrations/` matching `specs/001-git-backed-collections/data-model.md`.
- [X] T006 Implement the server-only smart HTTP adapter in `server/commands/GitRepository.ts` for remote validation, fetch, branch/head lookup, tree/blob reads, diff discovery, commit, and push; enforce URL/redirect validation and bounded object, tree, file, response, and temporary-directory handling from `specs/001-git-backed-collections/research.md`.
- [X] T007 Implement shared per-link run allocation, idempotency, row-lock ordering, worker scheduling after transaction commit, retry sequencing, and active-link checks in `server/commands/gitSyncer.ts` and `server/queues/tasks/GitSyncTask.ts`, persisting safe run state in `server/models/GitSyncRun.ts`.

**Checkpoint**: The shared persistence and Git execution foundation is ready for story work.

---

## Phase 3: User Story 1 - Link a collection to a repository (Priority: P1) 🎯 MVP

**Goal**: Let collection managers test and save a repository link, import its current Markdown tree, and let workspace admins control whether new links can be created.

**Independent Test**: Connect a collection to the local Git HTTP fixture with Markdown, nested folders, `index.md`, and an image; save the link and verify imported documents and hierarchy, safe connection diagnostics, and admin disablement of new links.

### Tests for User Story 1

- [X] T008 [P] [US1] Add connection test and initial-import coverage for URL credentials, branch/folder validation, safe diagnostics, OKF titles, hierarchy, `index.md`, and same-commit images in `server/commands/gitLinkCreator.test.ts`.

### Implementation for User Story 1

- [X] T009 [US1] Implement connection validation and link creation commands in `server/commands/gitLinkCreator.ts`; test connections without persistence, normalize credential-free HTTPS URLs, encrypt supplied credentials, apply `docs` and `twoWay` defaults, enforce manager permission and workspace preference, and queue the initial head import after commit.
- [X] T010 [US1] Add validated `gitLinks.test` and `gitLinks.create` request schemas and RPC handlers in `server/routes/api/gitLinks.ts`, then mount them in `server/routes/api/index.ts` with collection authorization before protected access.
- [X] T011 [US1] Implement initial repository-tree import and `GitDocumentLink` creation in `server/commands/gitSyncer.ts`, reusing `server/models/helpers/OKFHelper.ts` and existing document commands to apply front matter titles, folder hierarchy, folder `index.md` parent documents, stable resource references, and commit-relative images.
- [X] T012 [US1] Add the `GitSyncEnabled` preference with default `true` to `shared/types/team.ts` and `shared/constants.ts`, and validate it in the team update schema and `server/commands/teamUpdater.ts` as specified by `specs/001-git-backed-collections/data-model.md`.
- [X] T013 [US1] Add the workspace-admin Git sync enablement control to `app/scenes/Settings/Security.tsx`, wired through the existing team store and preference API.
- [X] T014 [US1] Add collection manager controls to connect a repository, choose provider/branch/folder/direction, test the connection, and save the link in `app/scenes/Collection/components/GitLinkDialog.tsx`; add the client model in `app/models/GitLink.ts` and API state/actions in `app/stores/GitLinksStore.ts` for the `gitLinks.test` and `gitLinks.create` operations.

**Checkpoint**: A manager can link a collection, import its current repository documents, and workspace admins can disable new links.

---

## Phase 4: User Story 2 - Receive repository changes in Outline (Priority: P1)

**Goal**: Validate provider pushes and apply ordered additions, edits, moves, and removals while preserving document identity, history, authorship, and safe failure behavior.

**Independent Test**: Send valid fixture pushes containing additions, edits, moves, and removals; verify wrong-branch and invalid-signature deliveries do not mutate content, matching resources retain document identity, and run history records outcomes in order.

### Tests for User Story 2

- [X] T015 [P] [US2] Add provider webhook validation, raw-body signature, generic Other delivery, duplicate delivery, wrong-branch, and ordered-run scenarios in `server/routes/gitWebhooks.test.ts`.
- [X] T016 [P] [US2] Add inbound diff, resource-reference move, removal conflict, author attribution, revision/activity, malformed Markdown, and image handling scenarios in `server/commands/gitSyncer.test.ts`.

### Implementation for User Story 2

- [X] T017 [US2] Add the bounded raw-body `POST /webhooks/git/{webhookToken}` receiver in `server/routes/gitWebhooks.ts` and mount it before the application catch-all in `server/routes/index.ts`; redact the bearer token from request tracing and logs.
- [X] T018 [US2] Implement provider event selection and constant-time raw-body authentication for GitHub, GitLab, Gitea, and Other in `server/commands/gitWebhookVerifier.ts`, validating payload shape, repository identity, branch, commit reachability, and configured generic secrets before enqueueing.
- [X] T019 [US2] Connect validated deliveries to durable run enqueueing in `server/commands/gitSyncer.ts`, using delivery IDs for deduplication, ignoring unrelated branches/events, and preserving per-link sequence order.
- [X] T020 [US2] Implement inbound commit diff application in `server/commands/gitSyncer.ts` and content conversion in `server/models/helpers/OKFHelper.ts`: update or move mapped documents by resource reference, create unmapped Markdown documents, archive clean removals, preserve local edits as conflicts, and ignore unsupported non-image files.
- [X] T021 [US2] Resolve relative images from the imported commit and copy absolute external images through bounded attachment handling in `server/commands/gitSyncer.ts`, then update document mappings and successful run metadata only after document mutations complete.
- [X] T022 [US2] Apply inbound edits through existing context-aware document commands in `server/commands/gitSyncer.ts` so matching member emails receive authorship/activity credit and unmatched authors retain Git-origin metadata while the link owner is the Outline actor.

**Checkpoint**: Valid repository pushes update the linked collection in order, with safe idempotency, preserved document identity, and visible run outcomes.

---

## Phase 5: User Story 3 - Send Outline changes to Git (Priority: P1)

**Goal**: Publish Two-way collection changes as attributed OKF commits, preserve concurrent remote edits, and enforce From Git only read-only behavior.

**Independent Test**: Create, edit, and move documents in Two-way mode and verify remote paths, stable references, authorship, committer, and debounce; introduce a concurrent remote edit and verify both versions remain; verify From Git only writes are denied.

### Tests for User Story 3

- [X] T023 [P] [US3] Add outbound create/edit/move, author and committer attribution, debounce, concurrent remote edit conflict-copy, and From Git only authorization scenarios in `server/commands/gitSyncer.test.ts` and `server/policies/collection.test.ts`.

### Implementation for User Story 3

- [X] T024 [US3] Implement document-change scheduling for active Two-way links in `server/commands/gitSyncer.ts` and `server/queues/tasks/GitSyncTask.ts`, coalescing changes per document until the 60-second quiet window ends and suppressing outbound work for From Git only links.
- [X] T025 [US3] Export changed documents to OKF and implement repository path creation/moves, stable resource references, editor-as-author and Outline-as-committer commits in `server/commands/gitSyncer.ts` using `server/commands/GitRepository.ts`.
- [X] T026 [US3] Compare the remote blob with each document mapping base before push; preserve concurrent Git content, commit the Outline version as an adjacent `.outline-conflict.md` file, update the conflict notice, and advance base fields only on successful sync in `server/commands/gitSyncer.ts` and `server/models/GitDocumentLink.ts`.
- [X] T027 [US3] Enforce From Git only read-only behavior in `server/policies/collection.ts` for document create, update, move, and delete paths; expose link direction through `app/models/Collection.ts` and include it in the read-only calculation in `app/scenes/Document/components/DataLoader.tsx`.

**Checkpoint**: Two-way changes publish with correct identity and conflict preservation; From Git only collections reject Outline writes.

---

## Phase 6: User Story 4 - See sync status and manage a link (Priority: P2)

**Goal**: Show safe Git source/status to readers and public-share visitors, provide managers with run details and link controls, and let managers take over or unlink a connection.

**Independent Test**: Inspect status as a reader and through a public share, then as a manager update settings, take over an inactive owner's link, retry a failed run, and unlink while confirming documents remain and queued work cannot apply.

### Tests for User Story 4

- [X] T028 [P] [US4] Add reader/manager permissions, safe run diagnostics, update/takeover/retry/unlink, workspace-disabled inspection, and queued-work invalidation coverage in `server/commands/gitLinkManager.test.ts`.
- [X] T029 [P] [US4] Add authenticated panel and public-share projection coverage, including secret exclusion and status visibility, in `app/scenes/Collection/components/GitSyncPanel.test.tsx` and `server/presenters/collection.test.ts`.

### Implementation for User Story 4

- [X] T030 [US4] Implement `gitLinks.info`, `gitLinks.update`, `gitLinks.takeover`, `gitLinks.retry`, and `gitLinks.delete` schemas and handlers in `server/routes/api/gitLinks.ts` and lifecycle logic in `server/commands/gitLinkManager.ts`; retain run history, revalidate changed connections, and enqueue reconciliation after commit.
- [X] T031 [US4] Add safe link and bounded run presenters in `server/presenters/gitLink.ts` and `server/presenters/gitSyncRun.ts`, exposing manager-only webhook URLs and sanitized diagnostics while excluding tokens, raw payloads, and secrets.
- [X] T032 [US4] Extend authenticated and public collection projections in `server/presenters/collection.ts` and `server/presenters/sharedCollection.ts` with only canonical repository URL, branch, successful commit/time, and validated Open in Git URL for public readers.
- [X] T033 [US4] Implement the reader status badge and manager sync panel in `app/scenes/Collection/components/GitSyncPanel.tsx`, including recent runs, safe error details, copyable manager webhook URL, update/takeover/retry/unlink actions, and accessible loading/empty/error states.
- [X] T034 [US4] Render the safe Git status projection on public collection shares in `app/scenes/Shared/Collection.tsx` without exposing runs, webhook URL, owner, credential configuration, or diagnostics.
- [X] T035 [US4] Ensure unlinking soft-deletes the link, invalidates its webhook token, and prevents queued workers from repository access or document writes while retaining collection documents and historical runs in `server/commands/gitLinkManager.ts` and `server/queues/tasks/GitSyncTask.ts`.

**Checkpoint**: Readers can identify the Git source and sync state; managers can maintain the link; public shares expose only the approved safe projection.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Close security, operational, and end-to-end gaps across the stories.

- [X] T036 [P] Add safe diagnostic redaction and bounded run metadata handling across `server/commands/gitSyncer.ts`, `server/routes/gitWebhooks.ts`, `server/presenters/gitLink.ts`, and `server/presenters/gitSyncRun.ts`, ensuring repository credentials, webhook tokens/secrets, raw payloads, and unbounded response/file data never reach logs or client projections.
- [X] T037 Review all Git link and document operations in `server/policies/collection.ts` and `server/routes/api/gitLinks.ts` against `specs/001-git-backed-collections/contracts/git-sync.md`, ensuring permission checks precede protected reads and writes and team preference restrictions apply only to link creation/update.
- [X] T038 Validate the completed flow against `specs/001-git-backed-collections/quickstart.md`, including private-network smart HTTP reachability, unsafe destination/redirect rejection, the 15-second inbound target, and the 60-second routine sync/debounce targets.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; add the Git transport library before implementation.
- **Foundational (Phase 2)**: Depends on Setup; models, migration, adapter, and per-link scheduler block story work.
- **User Stories (Phase 3+)**: Depend on the Foundational phase. Work can proceed by story after that shared foundation is complete, with the shared sync command and collocated test file coordinated where noted.
- **Polish (Phase 7)**: Depends on the desired user stories being complete.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2. Delivers initial links and imports and is the suggested MVP.
- **User Story 2 (P1)**: Starts after Phase 2; can be exercised against a fixture link, though end-to-end validation benefits from US1's link creation and mapping setup.
- **User Story 3 (P1)**: Starts after Phase 2; can be exercised against fixture mappings. It shares `server/commands/gitSyncer.ts` and its test file with US2, so coordinate edits to those files.
- **User Story 4 (P2)**: Starts after Phase 2; authenticated and public status can be tested with fixture links. Its lifecycle operations use the records and scheduler from Phase 2.

### Within Each User Story

- Story test tasks precede their implementation tasks.
- Connection validation precedes initial import; webhook authentication precedes enqueueing and inbound mutation; outbound scheduling precedes commits; safe presenters precede UI consumption.
- Keep Git operations behind `server/commands/GitRepository.ts` and persist successful bases only after the corresponding work completes.

### Parallel Opportunities

- T002, T003, and T004 define separate model files and can proceed in parallel; T006 can proceed alongside those model definitions.
- Within US1, the preference/shared type work and the collection connection UI can proceed independently after the contracts are established; server link creation and initial import are sequential dependencies.
- Within US2, webhook receiver/verifier work can proceed alongside inbound mapping logic in separate files after the run scheduler exists.
- Within US4, manager lifecycle commands, presenter projections, and UI work can proceed in parallel after the API shape is agreed; the shared/public projection tests should follow their presenter implementation if using the same test files.
- US2 and US3 can proceed in parallel for separate files, but coordinate changes to `server/commands/gitSyncer.ts` and `server/commands/gitSyncer.test.ts`.

## Parallel Example: User Story 2

```bash
Task: "Implement the raw-body receiver in server/routes/gitWebhooks.ts"
Task: "Implement provider verification in server/commands/gitWebhookVerifier.ts"
Task: "Implement inbound resource mapping and content conversion in server/commands/gitSyncer.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: User Story 1.
3. Validate connection testing, initial import, document hierarchy, image resolution, and workspace disablement with the quickstart scenarios.
4. Deliver the link-and-import workflow as the first usable increment.

### Incremental Delivery

1. Add User Story 2 for ordered inbound push processing.
2. Add User Story 3 for outbound commits, conflict copies, and read-only enforcement.
3. Add User Story 4 for status visibility, link maintenance, and public-share status.
4. Complete Phase 7 cross-cutting validation after the desired stories are integrated.

### Parallel Team Strategy

1. Complete the shared persistence and run scheduler foundation.
2. Assign inbound webhook and outbound sync work to separate owners, coordinating changes to the shared sync command and test file.
3. Develop status presenters and the collection panel alongside sync processing after the API and projection shapes are stable.

## Notes

- `[P]` tasks touch separate files and have no dependency on incomplete tasks.
- `[US#]` labels map tasks to the four user stories in `specs/001-git-backed-collections/spec.md`.
- Every constrained Git record field is cited with its canonical `data-model.md` entity and field in its model task.
- Tests use collocated Vitest files named by the plan and quickstart; no new test directories are introduced.
